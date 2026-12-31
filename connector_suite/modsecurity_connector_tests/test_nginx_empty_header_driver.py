"""Real loopback HTTP controls for the NGINX case request driver."""
from modsecurity_test_framework.connector_context import connector_root, source_path, test_root

import json
import os
from pathlib import Path
import sys
import unittest

if __package__:
    from . import header_driver_test_support
else:
    import modsecurity_connector_tests.header_driver_test_support as header_driver_test_support


HARNESS = source_path("connectors/nginx/harness/run_nginx_smoke.sh", root=connector_root())
CASE = test_root() / "tests/cases/no-crs-baseline/empty_header_value.yaml"


class NginxEmptyHeaderDriverTest(header_driver_test_support.RealHeaderDriverCase):
    harness = HARNESS
    shell_helpers = "validate_nginx_request_output_path() { :; }\n"
    environment_options = {"NGINX_DOWNSTREAM_PROTOCOL": "http1", "SEND_CASE_MAX_TIME_SECONDS": "2",
                           "PYTHON_BIN": sys.executable, "CASE_CLI": str(test_root() / "tests/runners/case_cli.py"),
                           "TEST_CASE": str(CASE), "RESULT_RUN_ID": "header-driver-1",
                           "CONNECTOR_REVISION": os.environ["CONNECTOR_REVISION"],
                           "PYTHONPATH": str(test_root()), "PYTHONSAFEPATH": "1", "PYTHONDONTWRITEBYTECODE": "1"}

    def after_request(self, attempt: Path) -> None:
        # The real driver brackets this one request with the real case CLI.
        window = json.loads((attempt / "request-window.json").read_text(encoding="utf-8"))
        self.assertEqual(window["state"], "completed")
        self.assertEqual((window["run_id"], window["source_revision"]),
                         ("header-driver-1", os.environ["CONNECTOR_REVISION"]))
        self.assertEqual(window["event_log"], str(attempt / "phase4.log"))



# Parent default discovery uses the one admitted active-case inventory.
if __import__("os").environ.get("ON_DEMAND_TESTS") != "1":
    def load_tests(loader, standard_tests, pattern):
        from modsecurity_connector_ci.lib.active_test_inventory import module_load_tests
        return module_load_tests(loader, standard_tests, pattern)

if __name__ == "__main__":
    unittest.main()
