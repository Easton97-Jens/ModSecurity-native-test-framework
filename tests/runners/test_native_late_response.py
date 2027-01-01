"""Negative controls for the opt-in late-response acceptance route."""
import http.client
import unittest
from types import SimpleNamespace
from unittest import mock

from modsecurity_test_framework.runners import native_late_response_run as run
from modsecurity_test_framework.runners import native_late_wire as wire
from modsecurity_test_framework.runners import native_request_spool_run as spool


# One complete exchange: first part, then the end of the denied stream, then
# the neighbour and the follow-up on the same connection.
PREFIX_FRAME = (0, 0, 3, wire.PREFIX)
RESET_FRAME = (3, 0, 3, b"\0\0\0\2")
SAFE_END = (0, 1, 3, wire.MARKER)
NEIGHBOURS = [(0, 1, 1, wire.ORDINARY), (0, 1, 5, wire.ORDINARY)]


class LateStreamWitnessTests(unittest.TestCase):
    def invoke(self, mode, frames):
        gates = wire.Gates()
        gates.reset = mock.Mock()
        gates.neighbour_seen.set()
        client = mock.MagicMock()
        with mock.patch.object(wire.socket, "create_connection", return_value=client), \
                mock.patch.object(wire, "read_frame", side_effect=frames):
            try:
                return wire.check(12345, mode, gates)
            finally:
                self.assertTrue(gates.release_neighbour.is_set())
                self.assertTrue(gates.prefix_seen.is_set())

    def test_strict_and_off_accept_a_reset_of_the_denied_stream_only(self):
        for mode in ("strict", "off"):
            with self.subTest(mode=mode):
                result = self.invoke(mode, [PREFIX_FRAME, RESET_FRAME, *NEIGHBOURS])
                self.assertTrue(result["stream_reset"])

    def test_closing_the_whole_connection_is_rejected(self):
        for frames in ([PREFIX_FRAME, EOFError()], [PREFIX_FRAME, RESET_FRAME, EOFError()]):
            with self.assertRaisesRegex(AssertionError, "did not survive"):
                self.invoke("strict", frames)

    def test_complete_or_leaking_denied_stream_is_rejected(self):
        for frames in ([PREFIX_FRAME, (0, 1, 3, b"")], [PREFIX_FRAME, (0, 0, 3, wire.MARKER), RESET_FRAME]):
            with self.subTest(frames=len(frames)), self.assertRaisesRegex(AssertionError, "not cut off"):
                self.invoke("strict", [*frames, *NEIGHBOURS])

    def test_a_response_without_its_first_part_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "not cut off"):
            self.invoke("off", [RESET_FRAME, *NEIGHBOURS])

    def test_safe_requires_the_original_body_neighbour_and_followup(self):
        result = self.invoke("safe", [PREFIX_FRAME, SAFE_END, *NEIGHBOURS])
        self.assertEqual(result["deny_original_bytes"], len(wire.PREFIX + wire.MARKER))

    def test_safe_wrong_body_or_already_completed_neighbour_is_rejected(self):
        frames = ([(0, 1, 3, b"changed")], [PREFIX_FRAME, NEIGHBOURS[0], SAFE_END])
        for values in frames:
            with self.subTest(values=len(values)), self.assertRaises(AssertionError):
                self.invoke("safe", values)

    def test_neighbour_and_followup_have_to_end_their_streams(self):
        frames = [PREFIX_FRAME, SAFE_END, (0, 0, 1, wire.ORDINARY), (0, 0, 5, wire.ORDINARY)]
        with mock.patch.object(wire.time, 'monotonic', side_effect=[0, 1, 2, 3, 4, 6]), \
                self.assertRaisesRegex(AssertionError, 'physical connection'):
            self.invoke('safe', frames)

    def test_truncated_frame_eof_or_reset_cannot_certify_a_cut_off(self):
        head = wire.frame(1, 0, 3, b'ab')[:9]
        variants = ([b'abc', b''], [head, b'a', b''], [head, ConnectionResetError()])
        for chunks in variants:
            client = mock.Mock()
            client.recv.side_effect = chunks
            with self.subTest(chunks=chunks), self.assertRaises(ValueError):
                wire.read_frame(client)

    def test_safe_cannot_compare_absent_or_retired_sockets_as_same(self):
        retired = mock.Mock()
        retired.fileno.return_value = -1
        for sock in (None, retired):
            with self.assertRaises(AssertionError):
                run.live_socket(mock.Mock(sock=sock))


class LateHttp1WitnessTests(unittest.TestCase):
    def invoke(self, mode, first, rest):
        reply = mock.Mock(status=200)
        reply.read.side_effect = [first, rest]
        gates = wire.Gates()
        return run.h1_late_response(mock.Mock(getresponse=mock.Mock(return_value=reply)), mode, gates)

    def test_each_mode_accepts_only_its_own_ending(self):
        cut = http.client.IncompleteRead(b"")
        for modes, good, bad in ((("safe",), wire.MARKER, cut), (("strict", "off"), cut, wire.MARKER)):
            with self.subTest(modes=modes):
                for mode in modes:
                    self.assertTrue(self.invoke(mode, wire.PREFIX, good)["pass"])
                    with self.assertRaises(AssertionError):
                        self.invoke(mode, wire.PREFIX, bad)

    def test_a_response_that_did_not_start_is_rejected(self):
        with self.assertRaisesRegex(AssertionError, "did not start"):
            self.invoke("strict", b"", http.client.IncompleteRead(b""))


class LateEventWitnessTests(unittest.TestCase):
    def event(self, mode, identity="tx-a"):
        return {"transaction_id": identity, "phase": "response_body", "rule_id": run.RULE_ID, "eos_seen": True,
                "headers_sent": True, "response_committed": True, "late_intervention": True,
                "actual_action": "log_only" if mode == "safe" else "abort_connection",
                "transport_result": "log_only" if mode == "safe" else "connection_aborted",
                "visible_http_status": 200, "connection_aborted": mode != "safe"}

    def test_wrong_or_missing_host_event_is_rejected(self):
        for values in ([self.event("strict")], [self.event("safe"), self.event("safe", "tx-b")]):
            with self.subTest(values=len(values)):
                self.assertTrue(run.event_problems(values, "strict"))

    def test_events_before_commitment_cannot_certify_the_late_policy(self):
        for changes in ({"eos_seen": False},
                        {"response_committed": False, "headers_sent": False, "late_intervention": False},
                        {"visible_http_status": 403, "connection_aborted": False}):
            with self.subTest(changes=changes):
                for key, value in changes.items():
                    events = [self.event("strict"), self.event("strict", "tx-b")]
                    events[0][key] = value
                    self.assertTrue(run.event_problems(events, "strict"), key)

    def test_every_mode_requires_two_matching_real_rule_actions(self):
        for mode in ("safe", "strict", "off"):
            with self.subTest(mode=mode):
                self.assertEqual(run.event_problems([self.event(mode), self.event(mode, "tx-b")], mode), [])

    def test_engine_decision_may_not_claim_a_host_action(self):
        unobserved = {"actual_action": "", "transport_result": "not_observable",
                      "visible_http_status": 0, "connection_aborted": False}
        events = [self.event("strict") | unobserved, self.event("strict", "tx-b") | unobserved]
        self.assertEqual(run.event_problems(events, "strict"), [])
        events[0]["actual_action"] = "abort_connection"
        self.assertTrue(run.event_problems(events, "strict"))

    def test_duplicate_or_unmapped_transactions_cannot_replace_h2_witness(self):
        variants = (([self.event('strict'), self.event('strict')], 'tx-a'),
                    ([self.event('strict'), self.event('strict', 'tx-b')], 'missing-h1'))
        for values, identity in variants:
            with self.subTest(values=values):
                self.assertTrue(run.event_problems(values, 'strict', identity))

    def test_interim_continue_eof_is_terminal(self):
        variants = (([b'HTTP/1.1 100 Continue\r\n\r\n'], True),
                    ([b''], False), ([b'HTTP/1.1 100 Continue\r\n', b''], False))
        for chunks, valid in variants:
            client = mock.Mock()
            client.recv.side_effect = chunks
            with self.subTest(valid=valid, chunks=chunks):
                if valid:
                    self.assertTrue(spool.interim_continue(client))
                else:
                    with self.assertRaises(EOFError):
                        spool.interim_continue(client)

    def test_backend_fence_waits_for_own_accepted_connection(self):
        for variant in ('only-fence', 'forbidden-host-before-fence', 'stale-ack'):
            backend = SimpleNamespace(server_port=1234, accepted=5, fence_path='/framework-fence/current')
            client = mock.Mock()
            reply = mock.Mock(status=204)
            reply.getheader.return_value = backend.fence_path if variant != 'stale-ack' else '/framework-fence/old'
            reply.read.return_value = b''

            def acknowledge():
                backend.accepted += 1
                if variant == 'forbidden-host-before-fence':
                    backend.accepted += 1
                return reply

            client.getresponse.side_effect = acknowledge
            with self.subTest(variant=variant), \
                    mock.patch.object(spool.http.client, 'HTTPConnection', return_value=client):
                if variant == 'stale-ack':
                    with self.assertRaises(AssertionError):
                        spool.backend_fence(backend, 5)
                else:
                    self.assertEqual(spool.backend_fence(backend, 5), variant == 'only-fence')
                client.close.assert_called_once()


    def test_phase2_engine_event_cannot_be_used_as_host_action(self):
        event = {"event": "engine_decision", "phase": "request_body", "rule_id": "1998801",
                 "requested_action": "deny", "http_status": 403, "actual_action": "",
                 "visible_http_status": 0, "transport_result": "not_observable", "eos_seen": True}
        self.assertTrue(spool.phase2_event_valid(event))
        for key, value in (("rule_id", "wrong"), ("eos_seen", False), ("actual_action", "deny"),
                           ("visible_http_status", 403), ("transport_result", "http_response")):
            with self.subTest(key=key):
                self.assertFalse(spool.phase2_event_valid({**event, key: value}))


if __name__ == "__main__":
    unittest.main()
