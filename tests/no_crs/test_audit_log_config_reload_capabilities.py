"""Contract of the capabilities ``audit_log`` and ``config_reload``."""

from __future__ import annotations

import contextlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest


ROOT = Path(__file__).resolve().parents[2]


def load(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CORE = load("audit_reload_baseline", "ci/checks/catalog/no_crs_baseline.py")
DRIVER = load("audit_reload_driver", "tests/runners/config_reload_under_traffic.py")
NEW = ("audit_log", "config_reload")


def manifest(connector: str = "haproxy") -> dict:
    return {
        "schema_version": 1,
        "connector": connector,
        "host_name": connector,
        "integration_mode": "native",
        "capabilities": {
            name: {"state": "implemented_not_asserted", "reason": "contract test"}
            for name in CORE.CAPABILITIES
        },
        "evidence_stages": {
            name: {"status": "not_executed", "reason": "contract test"}
            for name in CORE.EVIDENCE_STAGES
        },
        "host_model_constraints": [],
    }


class CapabilityContractTests(unittest.TestCase):
    def select(self, payload: dict) -> dict:
        plan = CORE.select_cases(payload["connector"], payload, CORE.load_catalog())
        return {case["case_id"]: case for case in plan["cases"]}

    def test_declared_capabilities_are_accepted_and_select_their_case(self) -> None:
        payload = manifest()
        self.assertEqual(CORE.validate_capability_manifest(payload), [])
        cases = self.select(payload)
        for case_id in ("audit_log_contains_rule_id", "config_reload_under_traffic"):
            self.assertEqual(cases[case_id]["selection_status"], "SELECTED")

    def test_undeclared_capability_is_accepted_but_never_executable(self) -> None:
        payload = manifest()
        for name in NEW:
            del payload["capabilities"][name]
        self.assertEqual(CORE.validate_capability_manifest(payload), [])
        cases = self.select(payload)
        for case_id in ("audit_log_contains_rule_id", "config_reload_under_traffic"):
            self.assertEqual(cases[case_id]["selection_status"], "NOT_EXECUTED")

    def test_only_the_new_names_may_be_absent(self) -> None:
        self.assertEqual(CORE.TRANSITIONAL_CAPABILITIES, NEW)
        payload = manifest()
        del payload["capabilities"]["event_jsonl"]
        self.assertTrue(CORE.validate_capability_manifest(payload))

    def test_declared_capability_needs_a_valid_state_and_reason(self) -> None:
        for name in NEW:
            for entry in ({"state": "works", "reason": "x"}, {"state": "verified", "reason": ""}):
                with self.subTest(name=name, entry=entry):
                    payload = manifest()
                    payload["capabilities"][name] = entry
                    self.assertTrue(CORE.validate_capability_manifest(payload))

    def test_reload_case_is_not_applicable_on_nginx(self) -> None:
        # The closed NGINX executor contract has no reload operation yet.
        case = self.select(manifest("nginx"))["config_reload_under_traffic"]
        self.assertEqual(case["selection_status"], "NOT_APPLICABLE")


class FakeHost(ThreadingHTTPServer):
    """Deny the marker once the "reloaded" flag file exists."""

    daemon_threads = True

    def __init__(self, flag: Path, drop_after_reload: bool) -> None:
        super().__init__(("127.0.0.1", 0), FakeHandler)
        self.flag = flag
        self.drop_after_reload = drop_after_reload


class FakeHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        reloaded = self.server.flag.exists()
        marker = self.headers.get("X-Modsec-Smoke") == "block"
        if reloaded and self.server.drop_after_reload and not marker:
            self.close_connection = True
            return
        self.send_response(403 if reloaded and marker else 200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *_args: object) -> None:
        """Keep the test output free of request lines."""


class ReloadDriverTests(unittest.TestCase):
    def drive(self, reload_code: str, drop_after_reload: bool = False) -> tuple[int, dict, str]:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rules, after = root / "rules.conf", root / "after.conf"
            rules.write_text("before\n", encoding="utf-8")
            after.write_text("after\n", encoding="utf-8")
            flag = root / "reloaded"
            server = FakeHost(flag, drop_after_reload)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            output = io.StringIO()
            try:
                with contextlib.redirect_stdout(output):
                    code = DRIVER.main([
                        "--port", str(server.server_port), "--rules-file", str(rules),
                        "--rules-after", str(after), "--settle", "0.1", "--reload-timeout", "2",
                        "--", sys.executable, "-c", reload_code, str(flag),
                    ])
            finally:
                server.shutdown()
                server.server_close()
            return code, json.loads(output.getvalue()), rules.read_text(encoding="utf-8")

    TOUCH = "import pathlib, sys; pathlib.Path(sys.argv[1]).touch()"

    def test_activated_rule_without_failed_request_passes(self) -> None:
        code, summary, rules = self.drive(self.TOUCH)
        self.assertEqual((code, summary["status"], summary["failures"]), (0, "PASS", []))
        self.assertEqual(rules, "after\n")
        self.assertTrue(all(summary["requests"].values()))

    def test_failed_requests_after_the_reload_fail(self) -> None:
        code, summary, _rules = self.drive(self.TOUCH, drop_after_reload=True)
        self.assertEqual((code, summary["status"]), (1, "FAIL"))
        self.assertGreater(summary["failed_requests"], 0)

    def test_reload_without_effect_fails(self) -> None:
        code, summary, _rules = self.drive("pass")
        self.assertEqual(code, 1)
        self.assertIn("the changed rule did not become active", summary["failures"])

    def test_failing_reload_command_fails(self) -> None:
        code, summary, _rules = self.drive(self.TOUCH + "; sys.exit(3)")
        self.assertEqual(code, 1)
        self.assertIn("reload command returned 3", summary["failures"])


if __name__ == "__main__":
    unittest.main()
