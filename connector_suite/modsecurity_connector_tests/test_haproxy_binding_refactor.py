"""Drive the HAProxy HTX transaction API against controlled engine doubles.

The product binding, its mapper and the real Common implementation are compiled
unchanged. Only the native engine API is replaced; this is not a live
HAProxy/libModSecurity integration test.
"""
from __future__ import annotations
from modsecurity_test_framework.connector_context import connector_root, source_path

import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import unittest

ROOT = connector_root()
SOURCE = source_path('connectors/haproxy/src/haproxy_modsecurity_binding.c', root=ROOT)
MAPPER = source_path('connectors/haproxy/src/haproxy_modsecurity_mapper.c', root=ROOT)
PROFILES = source_path('connectors/profile_registry.c', root=ROOT)
COMMON = source_path('common/src/transaction_state.c', root=ROOT).parent
ENGINE_HEADER = r'''
#ifndef ENGINE_DOUBLE_H
#define ENGINE_DOUBLE_H
#include <stddef.h>
#include <stdint.h>
typedef struct { int unused; } ModSecurity;
typedef struct { int unused; } RulesSet;
typedef struct { int unused; } Transaction;
typedef struct { int status; int pause; char *url; char *log; int disruptive; } ModSecurityIntervention;
ModSecurity *msc_init(void);
void msc_set_connector_info(ModSecurity *value, const char *info);
void msc_cleanup(ModSecurity *value);
RulesSet *msc_create_rules_set(void);
int msc_rules_add(RulesSet *value, const char *text, const char **error);
int msc_rules_add_file(RulesSet *value, const char *path, const char **error);
void msc_rules_error_cleanup(const char *error);
int msc_rules_cleanup(RulesSet *value);
Transaction *msc_new_transaction(ModSecurity *value, RulesSet *rules, void *data);
Transaction *msc_new_transaction_with_id(ModSecurity *value, RulesSet *rules, const char *id, void *data);
int msc_process_connection(Transaction *value, const char *client, int client_port, const char *server, int server_port);
int msc_process_uri(Transaction *value, const char *uri, const char *method, const char *version);
int msc_add_request_header(Transaction *value, const unsigned char *name, const unsigned char *text);
int msc_process_request_headers(Transaction *value);
int msc_append_request_body(Transaction *value, const unsigned char *body, size_t size);
int msc_process_request_body(Transaction *value);
int msc_add_response_header(Transaction *value, const unsigned char *name, const unsigned char *text);
int msc_process_response_headers(Transaction *value, int status, const char *protocol);
int msc_append_response_body(Transaction *value, const unsigned char *body, size_t size);
int msc_process_response_body(Transaction *value);
size_t msc_get_request_body_length(Transaction *value);
size_t msc_get_response_body_length(Transaction *value);
int msc_intervention(Transaction *value, ModSecurityIntervention *intervention);
void msc_intervention_cleanup(ModSecurityIntervention *intervention);
int msc_process_logging(Transaction *value);
void msc_transaction_cleanup(Transaction *value);
#endif
'''
DOUBLES = r'''
static ModSecurity engine_object;
static RulesSet rules_object;
static Transaction transaction_object;
static char trace[64];
static size_t trace_size;
static char fail_at;
static int block_phase;
static int native_phase;
static char native_log[] = "[file \"rules.conf\"] [line \"1\"] [id \"1001\"] [rev \"\"] [msg \"rule match\"] "
    "[data \"\"] [severity \"2\"] [ver \"\"] [maturity \"0\"] [accuracy \"0\"] [hostname \"example.test\"] "
    "[uri \"/public\"] [unique_id \"fixture\"] [ref \"\"]";
static int note(char operation) {
    if (trace_size + 1U >= sizeof(trace)) { abort(); }
    trace[trace_size++] = operation;
    trace[trace_size] = '\0';
    return fail_at != operation;
}
ModSecurity *msc_init(void) { return note('M') ? &engine_object : NULL; }
void msc_set_connector_info(ModSecurity *value, const char *info) { (void)value; (void)info; }
void msc_cleanup(ModSecurity *value) { (void)value; (void)note('m'); }
RulesSet *msc_create_rules_set(void) { return note('R') ? &rules_object : NULL; }
int msc_rules_add(RulesSet *value, const char *text, const char **error) {
    (void)value; (void)text; (void)error; abort();
}
int msc_rules_add_file(RulesSet *value, const char *path, const char **error) {
    (void)value; (void)path; *error = NULL; return note('L') ? 1 : -1;
}
void msc_rules_error_cleanup(const char *error) { (void)error; }
int msc_rules_cleanup(RulesSet *value) { (void)value; (void)note('r'); return 0; }
Transaction *msc_new_transaction(ModSecurity *value, RulesSet *rules, void *data) {
    return msc_new_transaction_with_id(value, rules, "", data);
}
Transaction *msc_new_transaction_with_id(ModSecurity *value, RulesSet *rules, const char *id, void *data) {
    (void)value; (void)rules; (void)id; (void)data; return note('T') ? &transaction_object : NULL;
}
int msc_process_connection(Transaction *value, const char *client, int client_port,
        const char *server, int server_port) {
    (void)value;
    if (strcmp(client, "192.0.2.10") != 0 || client_port != 12345 ||
            strcmp(server, "198.51.100.20") != 0 || server_port != 8080) { abort(); }
    return note('C');
}
int msc_process_uri(Transaction *value, const char *uri, const char *method, const char *version) {
    (void)value;
    if (strcmp(uri, "/public") != 0 || strcmp(method, "POST") != 0 || strcmp(version, "1.1") != 0) { abort(); }
    return note('U');
}
int msc_add_request_header(Transaction *value, const unsigned char *name, const unsigned char *text) {
    (void)value; (void)name; (void)text; return 1;
}
int msc_process_request_headers(Transaction *value) { (void)value; native_phase = 1; return note('H'); }
int msc_append_request_body(Transaction *value, const unsigned char *body, size_t size) {
    (void)value;
    if (size != 4U || memcmp(body, "body", 4U) != 0) { abort(); }
    native_phase = 2; return note('A') ? 1 : -1;
}
int msc_process_request_body(Transaction *value) { (void)value; native_phase = 2; return note('B'); }
int msc_add_response_header(Transaction *value, const unsigned char *name, const unsigned char *text) {
    (void)value; (void)name; (void)text; return 1;
}
int msc_process_response_headers(Transaction *value, int status, const char *protocol) {
    (void)value; (void)protocol; if (status != 200) { abort(); } native_phase = 3; return note('X');
}
int msc_append_response_body(Transaction *value, const unsigned char *body, size_t size) {
    (void)value; (void)body; (void)size; native_phase = 0; return note('Y') ? 1 : -1;
}
int msc_process_response_body(Transaction *value) { (void)value; native_phase = 4; return note('Z'); }
size_t msc_get_request_body_length(Transaction *value) { (void)value; return 4U; }
size_t msc_get_response_body_length(Transaction *value) { (void)value; return 4U; }
int msc_intervention(Transaction *value, ModSecurityIntervention *intervention) {
    (void)value;
    if (!note((char)('0' + native_phase))) { return 2; }
    if (native_phase == 0 || native_phase != block_phase) { return 0; }
    intervention->disruptive = 1;
    intervention->status = 403;
    intervention->log = native_log;
    return 1;
}
void msc_intervention_cleanup(ModSecurityIntervention *intervention) { (void)intervention; }
int msc_process_logging(Transaction *value) { (void)value; return note('G'); }
void msc_transaction_cleanup(Transaction *value) { (void)value; (void)note('t'); }
'''
MAIN = r'''
static int run_phases(haproxy_modsecurity_transaction *transaction,
        const haproxy_modsecurity_request *request, haproxy_modsecurity_decision *decision) {
    static const haproxy_modsecurity_header headers[] = {{"Content-Type", "text/plain"}};
    haproxy_modsecurity_response response = {0};
    response.status = 200;
    response.protocol = "HTTP/1.1";
    response.headers = headers;
    response.header_count = 1U;
    if (decision->disruptive) { return 0; }
    if (haproxy_modsecurity_transaction_append_request_body_chunk(transaction,
            request->body, request->body_len, decision) != 0 ||
        haproxy_modsecurity_transaction_finish_request_body(transaction, decision) != 0) { return 1; }
    if (decision->disruptive) { return 0; }
    if (haproxy_modsecurity_transaction_process_response_headers(transaction, &response, decision) != 0) { return 1; }
    if (decision->disruptive) { return 0; }
    return haproxy_modsecurity_transaction_append_response_body_chunk(transaction,
            (const unsigned char *)"body", 4U, decision) != 0 ||
        haproxy_modsecurity_transaction_finish_response_body(transaction, decision) != 0;
}
static int run_flow(const char *scenario, const char *rules_file, haproxy_modsecurity_decision *decision) {
    static const haproxy_modsecurity_header headers[] = {{"Host", "example.test"}};
    haproxy_modsecurity_engine_config config = {0};
    haproxy_modsecurity_engine *engine = NULL;
    haproxy_modsecurity_transaction *transaction = NULL;
    haproxy_modsecurity_request request = {0};
    int result;
    config.rules_file = rules_file;
    request.client_ip = "192.0.2.10"; request.client_port = 12345;
    request.server_ip = "198.51.100.20"; request.server_port = 8080;
    request.method = "POST"; request.uri = "/public"; request.http_version = "1.1";
    request.headers = headers; request.header_count = 1U;
    request.body = (const unsigned char *)"body"; request.body_len = 4U;
    if (strcmp(scenario, "invalid_request") == 0) { request.http_version = "9.9"; }
    if (haproxy_modsecurity_engine_create(&config, &engine, decision) != 0) { return engine == NULL ? 1 : 3; }
    result = haproxy_modsecurity_transaction_begin_request_with_profile(
        strcmp(scenario, "null_engine") == 0 ? NULL : engine,
        strcmp(scenario, "null_request") == 0 ? NULL : &request, "haproxy-htx", decision,
        strcmp(scenario, "null_output") == 0 ? NULL : &transaction);
    if (result != 0 && transaction != NULL) { return 4; }
    if (result == 0) {
        result = run_phases(transaction, &request, decision);
        if (result == 0) {
            haproxy_modsecurity_decision finished = *decision;
            result = haproxy_modsecurity_transaction_finish_with_decision(transaction, &finished);
        } else {
            haproxy_modsecurity_transaction_abort(transaction);
        }
    }
    haproxy_modsecurity_engine_destroy(engine);
    return result;
}
int main(int argc, char **argv) {
    haproxy_modsecurity_decision decision = {0};
    int result = 0;
    if (argc != 5) { return 2; }
    fail_at = argv[2][0];
    block_phase = atoi(argv[3]);
    if (strcmp(argv[1], "rule") == 0) {
        decision.rule_id = 73;
        capture_log_rule_id(&decision, strcmp(argv[2], "NULL") == 0 ? NULL : argv[2]);
    } else {
        result = run_flow(argv[1], argv[4], &decision);
    }
    printf("{\"result\":%d,\"trace\":\"%s\",\"rule_id\":%d,\"phase\":%d,\"disruptive\":%d,\"status\":%d}\n",
        result, trace, decision.rule_id, decision.phase, decision.disruptive, decision.status);
    return 0;
}
'''


def engine_rule_message(rule_id: str) -> str:
    return ('[file "rules.conf"] [line "1"] [id "' + rule_id +
            '"] [rev ""] [msg "rule match"] [data ""] [severity "2"] '
            '[ver ""] [maturity "0"] [accuracy "0"] [hostname "example.test"] '
            '[uri "/public"] [unique_id "fixture"] [ref ""]')


class HaproxyBindingRefactorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        compiler = shlex.split(os.environ.get("CC", "cc"))
        if not compiler or shutil.which(compiler[0]) is None:
            raise RuntimeError("a C compiler is required for HAProxy helper tests")
        temporary = tempfile.TemporaryDirectory(prefix="haproxy-evaluation-")
        cls.addClassCleanup(temporary.cleanup)
        directory = Path(temporary.name)
        cls.binary = directory / "evaluation"
        cls.rules = directory / "rules.conf"
        cls.rules.write_text("SecRuleEngine On\n", encoding="utf-8")
        headers = directory / "modsecurity"
        headers.mkdir()
        for name in ("modsecurity.h", "rules_set.h", "transaction.h"):
            (headers / name).write_text(ENGINE_HEADER, encoding="utf-8")
        (directory / "fixture.c").write_text(
            f'#include "{SOURCE}"\n' + DOUBLES + MAIN, encoding="utf-8")
        result = subprocess.run(
            compiler + ["-std=c17", "-Wall", "-Wextra", "-Werror", "-I", str(directory), "-I", str(ROOT),
                        "-I", str(source_path('common/include', root=ROOT)), "-I", str(SOURCE.parent),
                        str(directory / "fixture.c"), str(MAPPER), str(PROFILES),
                        *(str(item) for item in sorted(COMMON.glob("*.c"))),
                        "-o", str(cls.binary)], capture_output=True, text=True, timeout=90,
        )
        if result.returncode:
            raise AssertionError("HAProxy fixture compilation failed:\n" + result.stderr)

    def run_case(self, scenario: str, value: str = "-", block: int = 0) -> dict:
        result = subprocess.run([str(self.binary), scenario, value, str(block), str(self.rules)],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def assert_blocked(self, result: dict, phase: int) -> None:
        self.assertEqual(result["result"], 0)
        self.assertEqual((result["disruptive"], result["status"], result["phase"], result["rule_id"]),
                         (1, 403, phase, 1001))

    def test_success_completes_both_phases_and_logs_once_before_cleanup(self):
        result = self.run_case("flow")
        self.assertEqual(result["result"], 0)
        self.assertEqual(result["disruptive"], 0)
        self.assertEqual(result["trace"], "MRLTCUH1A2B2X3Y0Z4Gtrm")

    def test_phase1_intervention_does_not_enter_phase2(self):
        result = self.run_case("flow", block=1)
        self.assert_blocked(result, 1)
        self.assertEqual(result["trace"], "MRLTCUH1Gtrm")

    def test_phase2_intervention_does_not_enter_the_response(self):
        result = self.run_case("flow", block=2)
        self.assert_blocked(result, 2)
        self.assertEqual(result["trace"], "MRLTCUH1A2B2Gtrm")

    def test_response_interventions_preserve_logging_and_cleanup(self):
        for phase, trace in ((3, "MRLTCUH1A2B2X3Gtrm"), (4, "MRLTCUH1A2B2X3Y0Z4Gtrm")):
            with self.subTest(phase=phase):
                result = self.run_case("flow", block=phase)
                self.assert_blocked(result, phase)
                self.assertEqual(result["trace"], trace)

    def test_each_api_failure_stops_and_cleans_only_owned_resources(self):
        expected = {"M": "M", "R": "MRm", "L": "MRLrm", "T": "MRLTrm",
                    "C": "MRLTCtrm", "U": "MRLTCUtrm", "H": "MRLTCUHtrm",
                    "1": "MRLTCUH1trm", "A": "MRLTCUH1Atrm", "2": "MRLTCUH1A2trm",
                    "B": "MRLTCUH1A2Btrm", "X": "MRLTCUH1A2B2Xtrm", "3": "MRLTCUH1A2B2X3trm",
                    "Y": "MRLTCUH1A2B2X3Ytrm", "Z": "MRLTCUH1A2B2X3Y0Ztrm",
                    "4": "MRLTCUH1A2B2X3Y0Z4trm", "G": "MRLTCUH1A2B2X3Y0Z4Gtrm"}
        for failure, trace in expected.items():
            with self.subTest(failure=failure):
                result = self.run_case("flow", failure)
                self.assertEqual(result["result"], 1)
                self.assertEqual(result["trace"], trace)

    def test_invalid_arguments_never_start_a_transaction(self):
        for scenario in ("null_engine", "null_request", "null_output", "invalid_request"):
            with self.subTest(scenario=scenario):
                result = self.run_case(scenario)
                self.assertEqual(result["result"], 1)
                self.assertEqual(result["trace"], "MRLrm")

    def test_rule_id_decoder_accepts_complete_bounded_ids(self):
        for message, expected in ((engine_rule_message("1001"), 1001),
                                  (engine_rule_message("42"), 42),
                                  (engine_rule_message("2147483647"), 2147483647),
                                  (engine_rule_message("0"), 0)):
            with self.subTest(message=message):
                self.assertEqual(self.run_case("rule", message)["rule_id"], expected)

    def test_absent_malformed_or_out_of_range_id_keeps_existing_value(self):
        for message in ("NULL", "no id here", '[id "unterminated',
                        '[id "1001"]', "id:42", '[id "0"]',
                        engine_rule_message("-2"), engine_rule_message("12suffix"),
                        engine_rule_message("2147483648"), engine_rule_message("9" * 128)):
            with self.subTest(message=message):
                self.assertEqual(self.run_case("rule", message)["rule_id"], 73)



# Parent default discovery uses the one admitted active-case inventory.
if __import__("os").environ.get("ON_DEMAND_TESTS") != "1":
    def load_tests(loader, standard_tests, pattern):
        from modsecurity_connector_ci.lib.active_test_inventory import module_load_tests
        return module_load_tests(loader, standard_tests, pattern)

if __name__ == "__main__":
    unittest.main()
