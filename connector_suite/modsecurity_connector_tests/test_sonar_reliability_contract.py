#!/usr/bin/env python3
"""Focused source contracts for current Sonar reliability repairs."""

from __future__ import annotations
from modsecurity_test_framework.connector_context import connector_root, source_path

import unittest

ROOT = connector_root()


class SonarReliabilityContractTests(unittest.TestCase):
    def test_oracle_handles_a_missing_optional_json_string_without_dereference(self) -> None:
        source = (source_path('ci/tools/native_modsecurity_oracle.c', root=ROOT)).read_text(
            encoding="utf-8"
        )
        self.assertIn("if (value == NULL)", source)
        self.assertIn('fputs("\\\"\\\"", out);', source)
        self.assertIn("cursor = (const unsigned char *)value;", source)
        self.assertIn("json_string(out, result->whoami);", source)
        self.assertNotIn('json_string(out, result->whoami ? result->whoami : "");', source)

    def test_oracle_result_context_keeps_phase_processing_out_of_main(self) -> None:
        source = (source_path('ci/tools/native_modsecurity_oracle.c', root=ROOT)).read_text(
            encoding="utf-8"
        )
        main = source[source.index("int main(int argc, char **argv)") :]

        self.assertIn("struct result_context {", source)
        self.assertIn("static void write_result(const struct result_context *result,", source)
        self.assertNotIn("static void write_result(const char *path", source)
        self.assertIn("static const char *process_request(Transaction *transaction,", source)
        self.assertIn("request_error = process_request(transaction, &request, &observed, &body);", main)
        self.assertNotIn("msc_process_connection(transaction", main)
        self.assertNotIn("msc_process_uri(transaction", main)
        self.assertNotIn("msc_process_request_headers(transaction", main)
        self.assertNotIn("msc_process_request_body(transaction", main)

    def test_common_error_descriptions_are_private_and_keyed(self) -> None:
        source = (source_path('common/src/error.c', root=ROOT)).read_text(encoding="utf-8")
        descriptions = source[
            source.index("const char *msconnector_error_code_name") : source.index(
                "int msconnector_error_http_status"
            )
        ]

        self.assertIn("typedef struct msconnector_error_description", source)
        self.assertIn(
            "static const msconnector_error_description msconnector_error_descriptions[]",
            source,
        )
        self.assertIn(
            "msconnector_error_descriptions[index].code == code",
            source,
        )
        self.assertIn("return &msconnector_error_descriptions[index];", source)
        self.assertNotIn("msconnector_error_descriptions[code]", source)
        self.assertNotIn("switch (code)", descriptions)
        self.assertIn("msconnector_error_description_for_code(code)", descriptions)
        self.assertIn("return description->name;", descriptions)
        self.assertIn("return description->default_message;", descriptions)
        self.assertIn('return "internal";', descriptions)
        self.assertIn('return "Internal connector error";', descriptions)


# Parent default discovery uses the one admitted active-case inventory.
if __import__("os").environ.get("ON_DEMAND_TESTS") != "1":
    def load_tests(loader, standard_tests, pattern):
        from modsecurity_connector_ci.lib.active_test_inventory import module_load_tests
        return module_load_tests(loader, standard_tests, pattern)

if __name__ == "__main__":
    unittest.main()
