from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
CHECKER = ROOT / "connector_suite/modsecurity_connector_ci/checks/evidence/check-six-connector-core-completion.py"
spec = importlib.util.spec_from_file_location("native_nginx_core_event_contract", CHECKER)
assert spec is not None
assert spec.loader is not None
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class NativeNginxCoreEventContractTest(unittest.TestCase):
    @staticmethod
    def nginx_native_events() -> tuple[dict[str, object], dict[str, object], dict[str, object]]:
        common = {
            "connector": "nginx", "integration_mode": "native-nginx-http-module",
            "phase": 4, "transaction_id": "safe-1", "eos_seen": True,
            "body_bytes_seen": 70044, "body_bytes_inspected": 70044,
        }
        completion = dict(common, event="phase4_completion", message_id="MSCONN_PHASE4_COMPLETE", status="ok")
        decision = dict(
            common, event="phase4_intervention", message_id="MSCONN_EVENT_PHASE4_LATE_INTERVENTION",
            rule_id=1100301, requested_action="deny", actual_action="log_only",
            late_intervention=True, late_intervention_mode="safe", headers_sent=True,
            body_started=True, response_committed=True, connection_aborted=False,
            http_status=403, original_http_status=200, visible_http_status=200, transport_result="log_only",
        )
        observation = dict(
            common, event="phase4_append", message_id="MSCONN_PHASE4_APPEND", eos_seen=False,
            body_bytes_seen=70017, body_bytes_inspected=70017, response_committed=True,
            client_first_byte_received=True, first_byte_before_response_end=True, first_chunk_size=70017,
            upstream_paused=True, upstream_eos_sent_at_first_byte=False,
            upstream_response_finished_at_first_byte=False, no_full_response_buffering=True,
        )
        return completion, decision, observation


    @staticmethod
    def nginx_barrier_matches(case_id, events):
        errors: list[str] = []
        record = {
            "status": "PASS", "integration_mode": "native-nginx-http-module", "phase": 4,
            "expected_rule_id": 1100301, "transaction_ids": ["safe-1", "unrelated"],
        }
        _, matches = checker.require_case(
            connector="nginx", records={case_id: record}, case_id=case_id, phase=4,
            rule_id=1100301, integration_mode="native-nginx-http-module", events=events, errors=errors,
        )
        return errors, matches


    def test_nginx_barrier_binds_append_observation_to_real_same_transaction_rule(self) -> None:
        _, decision, observation = self.nginx_native_events()
        for case_id in sorted(checker.NGINX_BARRIER_CASES):
            with self.subTest(case=case_id):
                errors, matches = self.nginx_barrier_matches(case_id, [observation, decision])
                self.assertEqual(errors, [])
                self.assertEqual(matches, [decision, observation])
                self.assertTrue(any(checker.barrier_event(event, require_no_buffer=True) for event in matches))
                errors, matches = self.nginx_barrier_matches(case_id, [observation])
                self.assertTrue(errors)
                self.assertEqual(matches, [])
        case_id = "phase4_first_byte_before_response_end"
        bad_observations = (
            ("transaction_id", "unrelated"), ("connector", "apache"),
            ("integration_mode", "compatibility"), ("phase", 3), ("event", "phase4_completion"),
            ("message_id", "MSCONN_PHASE4_COMPLETE"), ("eos_seen", True),
        )
        for field, value in bad_observations:
            with self.subTest(observation_field=field):
                errors, matches = self.nginx_barrier_matches(case_id, [decision, dict(observation, **{field: value})])
                self.assertEqual(errors, [])
                self.assertEqual(matches, [decision])
                self.assertFalse(any(checker.barrier_event(event, require_no_buffer=True) for event in matches))
        for field, value in (("rule_id", 999), ("event", "phase4_append"),
                             ("message_id", "MSCONN_PHASE4_COMPLETE"), ("actual_action", "abort_connection")):
            with self.subTest(decision_field=field):
                errors, matches = self.nginx_barrier_matches(case_id, [dict(decision, **{field: value}), observation])
                self.assertTrue(errors)
                self.assertEqual(matches, [])
        for field, value in (("upstream_paused", False), ("upstream_eos_sent_at_first_byte", True),
                             ("upstream_response_finished_at_first_byte", True), ("response_committed", False),
                             ("first_chunk_size", 0), ("first_chunk_size", True), ("no_full_response_buffering", False)):
            with self.subTest(barrier_field=field, value=value):
                _, matches = self.nginx_barrier_matches(case_id, [decision, dict(observation, **{field: value})])
                self.assertFalse(any(checker.barrier_event(event, require_no_buffer=True) for event in matches))


    def test_nginx_safe_eos_requires_one_completion_one_intervention_and_no_extra_roles(self) -> None:
        completion, decision, observation = self.nginx_native_events()
        self.assertEqual(checker.safe_eos_errors("nginx", [observation, completion, decision], {"safe-1"}), [])
        invalid_sets = (
            [], [completion], [decision], [completion, completion, decision],
            [completion, decision, decision], [completion, decision, dict(observation, eos_seen=True)],
            [dict(completion, message_id="wrong"), decision],
            [dict(completion, connector="apache"), decision],
            [dict(completion, integration_mode="compatibility"), decision],
            [dict(completion, phase=3), decision], [dict(completion, transaction_id="other"), decision],
            [dict(completion, status="error"), decision],
            [completion, dict(decision, event="phase4_append")],
            [completion, dict(decision, message_id="wrong")],
            [completion, dict(decision, rule_id=999)], [completion, dict(decision, eos_seen=False)],
            [completion, dict(decision, actual_action="abort_connection")],
            [completion, dict(decision, visible_http_status=403)],
            [completion, dict(decision, late_intervention_mode="strict")],
        )
        for index, events in enumerate(invalid_sets):
            with self.subTest(invalid_set=index):
                self.assertTrue(checker.safe_eos_errors("nginx", events, {"safe-1"}))


    def test_nginx_eos_counters_and_generic_hosts_keep_exactly_once_guards(self) -> None:
        completion, decision, _ = self.nginx_native_events()
        for field, value in (("body_bytes_seen", 70043), ("body_bytes_inspected", 70043),
                             ("body_bytes_seen", -1), ("body_bytes_inspected", -1),
                             ("body_bytes_seen", True), ("body_bytes_inspected", None)):
            with self.subTest(field=field, value=value):
                self.assertTrue(checker.safe_eos_errors("nginx", [dict(completion, **{field: value}), decision], {"safe-1"}))
                self.assertTrue(checker.safe_eos_errors("nginx", [completion, dict(decision, **{field: value})], {"safe-1"}))
        impossible = [dict(completion, body_bytes_seen=1), dict(decision, body_bytes_seen=1)]
        self.assertTrue(checker.safe_eos_errors("nginx", impossible, {"safe-1"}))
        for connector in ("apache", "haproxy", "lighttpd"):
            event = {"phase": 4, "transaction_id": "legacy-1", "eos_seen": True}
            with self.subTest(connector=connector):
                self.assertEqual(checker.safe_eos_errors(connector, [event], {"legacy-1"}), [])
                self.assertTrue(checker.safe_eos_errors(connector, [], {"legacy-1"}))
                self.assertTrue(checker.safe_eos_errors(connector, [event, dict(event)], {"legacy-1"}))
