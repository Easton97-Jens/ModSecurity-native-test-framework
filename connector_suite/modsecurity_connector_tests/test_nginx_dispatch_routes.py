"""Independent closed route oracle; no native host is executed."""
from modsecurity_test_framework.connector_context import connector_root, source_path, load_source
from pathlib import Path
import unittest


ROOT = connector_root()
DRIVER = load_source(source_path('ci/runtime/lifecycle/run-selected-nginx-native-operations.py', root=ROOT))
ROUTES = {
    "run-nginx-raw-h1.py": (
        "invalid_content_length", "conflicting_content_length", "duplicate_transfer_encoding", "content_length_overflow"),
    "run-nginx-common-input-fault.py": (
        "header_count_nonzero_with_null_headers", "body_size_nonzero_with_null_data"),
    "run-nginx-mime-cases.py": (
        "phase4_in_scope_content_type", "phase4_content_type_with_charset", "phase4_out_of_scope_content_type", "phase4_missing_content_type"),
    "run-nginx-phase4-cases.py": (
        "phase4_safe_local_response",
        "phase4_marker_split_across_chunks", "phase4_end_of_stream_evaluation",
        "phase4_deny_after_commit_log_only_minimal", "phase4_body_at_limit", "phase4_body_over_limit",
        "phase4_body_process_partial", "phase4_body_reject", "full_lifecycle_event_metadata_bounded"),
    "run-nginx-lifecycle-sequences.py": (
        "phase4_deny_after_commit_abort", "phase4_deny_after_commit_abort_strict",
        "single_request_cleanup", "multiple_sequential_requests", "keep_alive_requests_if_supported", "clean_shutdown",
        "keepalive_allow_allow", "keepalive_allow_deny_allow", "early_mapping_failure_cleanup", "transaction_begin_failure_cleanup",
        "phase4_strict_http1_client_abort", "phase4_strict_host_survives", "phase4_strict_followup_request_succeeds",
        "keepalive_after_strict_new_connection", "keepalive_safe_followup", "response_short_write_resume",
        "response_write_would_block_resume", "transport_keep_alive", "transport_sequential_requests", "finish_failure_propagation",
        "engine_timeout_before_commit", "engine_timeout_after_commit", "transport_http11_content_length", "transport_http11_chunked",
        "parallel_requests", "transport_parallel_requests", "parallel_transaction_ids_unique",
        "parallel_events_not_cross_bound", "parallel_mixed_actions", "parallel_cleanup_balanced"),
    "run-nginx-event-boundary-cases.py": ("event_metadata_truncation", "event_json_limit"),
    "run-nginx-h1-header-limit-cases.py": (
        "header_count_at_limit", "header_count_over_limit", "total_header_bytes_at_limit", "total_header_bytes_over_limit"),
    "run-nginx-p2-limit-cases.py": (
        "phase2_at_limit", "phase2_over_limit", "phase2_truncated", "phase2_marker_split_across_chunks"),
    "run-nginx-h1-transport-cases.py": (
        "transport_client_abort",
        "transport_upstream_abort",
        "client_disconnect_before_request_body_eos",
        "client_disconnect_during_request_body",
        "client_disconnect_after_response_headers",
        "client_disconnect_after_first_response_chunk",
        "client_disconnect_before_response_eos",
        "client_cancelled_during_request_body",
        "upstream_reset_before_headers",
        "upstream_reset_after_headers",
        "upstream_reset_during_body",
        "upstream_close_without_eos",
        "upstream_content_length_short",
        "upstream_timeout",
        "client_idle_timeout"),
}


class RouteQualityTests(unittest.TestCase):
    def test_all_actual_script_paths_follow_independent_closed_oracle(self):
        expected_ids = {case for cases in ROUTES.values() for case in cases}
        self.assertEqual(len(expected_ids), sum(len(cases) for cases in ROUTES.values()))
        self.assertEqual(len(expected_ids), 74)
        self.assertEqual(set(DRIVER.CONTRACTS), expected_ids)
        paths = {"prefix": Path("/native"), "framework": Path("/framework"),
                 "output": Path("/owned/output"), "projection": Path("/owned/projection")}
        identities = {key: "a" * 40 for key in ("parent_sha", "framework_sha", "mrts_sha")}
        environment = {key: "/owned/fault.so" for key in DRIVER.FAULT_ENV.values()}
        for script, cases in ROUTES.items():
            for case in cases:
                with self.subTest(case=case):
                    command = DRIVER.command(case, paths, "run", identities, environment)
                    self.assertEqual(Path(command[1]), source_path('ci/runtime/lifecycle', root=ROOT) / script)
                    self.assertTrue(Path(command[1]).is_file())

    def test_relative_required_fault_library_is_rejected(self):
        paths = {"prefix": Path("/native"), "framework": Path("/framework"),
                 "output": Path("/owned/output"), "projection": Path("/owned/projection")}
        identities = {key: "a" * 40 for key in ("parent_sha", "framework_sha", "mrts_sha")}
        for case, key in DRIVER.FAULT_ENV.items():
            with self.subTest(case=case):
                environment = {key: "relative/fault.so"}
                with self.assertRaisesRegex(ValueError, "required native fault library missing"):
                    DRIVER.command(case, paths, "run", identities, environment)

    def test_duplicate_catalog_identity_is_rejected_even_when_not_selected(self):
        row = {"case_id": "single_request_cleanup", "native_invocations": {
            "nginx": DRIVER.CONTRACTS["single_request_cleanup"]}}
        with self.assertRaisesRegex(ValueError, "duplicate catalog case identity"):
            DRIVER.selected_invocations([row, row], [])

    def test_only_selected_cases_with_their_exact_descriptor_are_dispatched(self):
        rows = [{"case_id": case, "native_invocations": {"nginx": contract}}
                for case, contract in DRIVER.CONTRACTS.items()]
        everything = list(DRIVER.CONTRACTS)
        self.assertEqual(DRIVER.selected_invocations(rows, everything), everything)
        self.assertEqual(DRIVER.selected_invocations(rows, everything[:1]), everything[:1])
        self.assertEqual(DRIVER.selected_invocations(rows, []), [])
        first = everything[0]
        with self.assertRaisesRegex(ValueError, "missing from registry"):
            DRIVER.selected_invocations(rows[1:], [first])
        with self.assertRaisesRegex(ValueError, "lacks its required registry descriptor"):
            DRIVER.selected_invocations([{"case_id": first}], [first])
        changed = {"nginx": {**DRIVER.CONTRACTS[first], "operation": "other"}}
        with self.assertRaisesRegex(ValueError, "differs from the closed host contract"):
            DRIVER.selected_invocations([{"case_id": first, "native_invocations": changed}], [first])
        with self.assertRaisesRegex(ValueError, "unknown native case"):
            DRIVER.command("not_a_case", {}, "run", {}, {})

# Parent default discovery uses the one admitted active-case inventory.
if __import__("os").environ.get("ON_DEMAND_TESTS") != "1":
    def load_tests(loader, standard_tests, pattern):
        from modsecurity_connector_ci.lib.active_test_inventory import module_load_tests
        return module_load_tests(loader, standard_tests, pattern)
