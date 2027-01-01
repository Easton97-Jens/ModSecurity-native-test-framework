#!/bin/sh
# Resolve test infrastructure only from the explicitly selected Framework.
: "${TEST_ROOT:?TEST_ROOT is required explicitly}"
: "${CONNECTOR_ROOT:?CONNECTOR_ROOT is required explicitly}"
: "${CONNECTOR_REVISION:?CONNECTOR_REVISION is required explicitly}"
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
. "$TEST_ROOT/ci/lib/path-bootstrap.sh"
: "${TEST_ROOT:?TEST_ROOT is required explicitly}"
set -eu

SCRIPT_DIR=$(CDPATH= cd "$(dirname "$0")" && pwd)
REPO_ROOT=${CONNECTOR_ROOT:?CONNECTOR_ROOT is required explicitly}
FRAMEWORK_COMMON="$TEST_ROOT/connector_suite/common"
for required_helper in \
    "$FRAMEWORK_COMMON/include/msconnector/test_result.h" \
    "$FRAMEWORK_COMMON/include/msconnector/test_result_json.h" \
    "$FRAMEWORK_COMMON/src/test_result.c" \
    "$FRAMEWORK_COMMON/src/test_result_json.c"; do
    [ -f "$required_helper" ] && [ ! -L "$required_helper" ] || {
        echo "common_helper_smoke: required Framework helper is missing or symlinked: $required_helper" >&2
        exit 1
    }
done
VERIFIED_RUN_ROOT="${VERIFIED_RUN_ROOT:-${RUNNER_TEMP:-${TMPDIR:-/var/tmp}}/ModSecurity-conector-verified}"
VERIFIED_BUILD_ROOT="${VERIFIED_BUILD_ROOT:-$VERIFIED_RUN_ROOT/build}"
BUILD_ROOT="${BUILD_ROOT:-$VERIFIED_BUILD_ROOT}"

CC_BIN="${CC:-cc}"
MSCONNECTOR_C_STD="${MSCONNECTOR_C_STD:-c17}"
MSCONNECTOR_CFLAGS="${MSCONNECTOR_CFLAGS:--std=$MSCONNECTOR_C_STD -Wall -Wextra -Werror}"
OUT_DIR="$BUILD_ROOT/common-helper-smoke"
SMOKE_C="$OUT_DIR/common_helper_smoke.c"
SMOKE_BIN="$OUT_DIR/common_helper_smoke"
INTERVENTION_NORMALIZATION_BIN="$OUT_DIR/intervention_normalization_test"

case "$BUILD_ROOT" in
    /*) ;;
    *) echo "common_helper_smoke: BUILD_ROOT must be absolute: $BUILD_ROOT"; exit 77 ;;
esac

case "$(CDPATH= cd "$BUILD_ROOT" 2>/dev/null && pwd 2>/dev/null || printf '%s' "$BUILD_ROOT")" in
    "$REPO_ROOT"|"$REPO_ROOT"/*)
        echo "common_helper_smoke: BUILD_ROOT must not be inside the checkout: $BUILD_ROOT"
        exit 77
        ;;
    *) ;;
esac

command -v "$CC_BIN" >/dev/null 2>&1 || {
    echo "common_helper_smoke: missing C compiler: $CC_BIN"
    exit 77
}

mkdir -p "$OUT_DIR"
cat > "$SMOKE_C" <<'EOF'
#include "msconnector/block_statuses.h"
#include "msconnector/intervention.h"
#include "msconnector/rule_load_stats.h"
#include "msconnector/status.h"
#include "msconnector/body_policy.h"
#include "msconnector/config_parser.h"
#include "msconnector/limits.h"
#include "msconnector/log_sanitize.h"
#include "msconnector/request_helpers.h"
#include "msconnector/response_helpers.h"
#include "msconnector/rule_id.h"
#include "msconnector/test_result_json.h"
#include "msconnector/config.h"
#include "msconnector/decision_action.h"
#include "msconnector/directive_spec.h"
#include "msconnector/directive_adapter.h"
#include "msconnector/request_mapper_contract.h"
#include "msconnector/response_mapper_contract.h"
#include "msconnector/directives.h"
#include "msconnector/decision.h"
#include "msconnector/error.h"
#include "msconnector/event.h"
#include "msconnector/event_jsonl.h"
#include "msconnector/headers.h"
#include "msconnector/http_status.h"
#include "msconnector/json_escape.h"
#include "msconnector/late_intervention.h"
#include "msconnector/modsecurity_engine.h"
#include "msconnector/path_policy.h"
#include "msconnector/rule_loader.h"
#include "msconnector/test_result.h"
#include "msconnector/transaction_id.h"
#include "msconnector/transaction_state.h"
#include "msconnector/resource_limits.h"
#include "msconnector/memory.h"
#include "msconnector/flow_guard.h"
#include "msconnector/integrity_event.h"
#include "msconnector/dos_guard.h"
#include "msconnector/generic_mapper.h"

#include <assert.h>
#include <limits.h>
#include <string.h>

static void set_disruptive_kind(msconnector_decision *decision, msconnector_decision_kind kind, const char *rule_id, const char *reason) {
    msconnector_decision_init(decision);
    decision->kind = kind;
    decision->status = MSCONNECTOR_STATUS_BLOCKED;
    decision->rule_id = rule_id;
    decision->reason = reason;
    decision->disruptive = 1;
}

/* A rule matched in phase 4 after the host had already sent HTTP 200. */
static void fill_phase4_abort_event(msconnector_event *event, const char *connector, const char *transaction_id, const char *rule_id, const char *reason) {
    msconnector_event_init(event);
    event->meta.level = msconnector_event_default_level(MSCONN_EVENT_PHASE4_HARD_ABORT_AFTER_200);
    event->meta.message_id = MSCONN_EVENT_PHASE4_HARD_ABORT_AFTER_200;
    event->meta.message = msconnector_event_default_message(MSCONN_EVENT_PHASE4_HARD_ABORT_AFTER_200);
    event->meta.event = "phase4_hard_abort_after_200";
    event->meta.connector = connector;
    event->meta.transaction_id = transaction_id;
    event->decision.phase = MSCONNECTOR_PHASE_RESPONSE_BODY;
    event->decision.status = MSCONNECTOR_STATUS_BLOCKED;
    event->decision.action = "abort_connection";
    event->decision.requested_action = "deny";
    event->decision.actual_action = "abort_connection";
    event->decision.rule_id = rule_id;
    event->decision.reason = reason;
    event->http.http_status = 403;
    event->http.original_http_status = 200;
    event->http.visible_http_status = 200;
    event->http.transport_result = "connection_aborted";
    event->http.http_reason_phrase = msconnector_http_status_reason_phrase(403);
    event->http.http_default_message = msconnector_http_status_default_message(403);
    event->flags.late_intervention = 1;
    event->flags.late_intervention_mode = "strict";
    event->flags.connection_aborted = 1;
}

typedef struct fake_backend_state {
    int inline_calls;
    int file_calls;
    int remote_calls;
    int init_calls;
    int cleanup_calls;
    int create_rules_calls;
    int destroy_rules_calls;
    int fail_create_rules;
    int new_transaction_calls;
    int request_headers_calls;
    int response_headers_calls;
    int response_body_calls;
    int request_body_append_calls;
    int request_body_finish_calls;
    int response_body_append_calls;
    int response_body_finish_calls;
    int logging_calls;
    int fail_next;
} fake_backend_state;

static int fake_add_inline(void *userdata, void *rules_set, const char *rules, msconnector_error *error) {
    fake_backend_state *state = (fake_backend_state *)userdata;
    (void)rules_set;
    (void)rules;
    (void)error;
    if (state->fail_next) { state->fail_next = 0; return 0; }
    ++state->inline_calls;
    return 1;
}

static int fake_add_file(void *userdata, void *rules_set, const char *path, msconnector_error *error) {
    fake_backend_state *state = (fake_backend_state *)userdata;
    (void)rules_set;
    (void)path;
    (void)error;
    if (state->fail_next) { state->fail_next = 0; return 0; }
    ++state->file_calls;
    return 1;
}

static int fake_add_remote(void *userdata, void *rules_set, const char *key, const char *url, msconnector_error *error) {
    fake_backend_state *state = (fake_backend_state *)userdata;
    (void)rules_set;
    (void)key;
    (void)url;
    (void)error;
    if (state->fail_next) { state->fail_next = 0; return 0; }
    ++state->remote_calls;
    return 1;
}

static int fake_engine_init(void *userdata, msconnector_error *error) {
    fake_backend_state *state = (fake_backend_state *)userdata;
    (void)error;
    ++state->init_calls;
    return 1;
}

static void fake_engine_cleanup(void *userdata) {
    fake_backend_state *state = (fake_backend_state *)userdata;
    ++state->cleanup_calls;
}

static void *fake_create_rules(void *userdata, msconnector_error *error) {
    fake_backend_state *state = (fake_backend_state *)userdata;
    (void)error;
    ++state->create_rules_calls;
    if (state->fail_create_rules) { state->fail_create_rules = 0; return 0; }
    return (void *)(state + state->create_rules_calls);
}

static void fake_destroy_rules(void *userdata, void *rules_set) {
    fake_backend_state *state = (fake_backend_state *)userdata;
    (void)rules_set;
    ++state->destroy_rules_calls;
}

static void *fake_new_transaction(void *userdata, void *rules_set, const char *transaction_id, msconnector_error *error) {
    fake_backend_state *state = (fake_backend_state *)userdata;
    (void)rules_set;
    (void)transaction_id;
    (void)error;
    ++state->new_transaction_calls;
    return state;
}

static void fake_free_transaction(void *userdata, void *transaction) {
    (void)userdata;
    (void)transaction;
}

static int fake_process_request_headers(void *userdata, void *transaction, const msconnector_request *request, msconnector_decision *decision, msconnector_error *error) {
    fake_backend_state *state = (fake_backend_state *)userdata;
    (void)transaction;
    (void)request;
    (void)error;
    ++state->request_headers_calls;
    if (decision != 0) { msconnector_decision_set_allow(decision); }
    return 1;
}

static int fake_process_response_headers(void *userdata, void *transaction, const msconnector_response *response, msconnector_decision *decision, msconnector_error *error) {
    fake_backend_state *state = (fake_backend_state *)userdata;
    (void)transaction;
    (void)response;
    (void)error;
    ++state->response_headers_calls;
    if (decision != 0) { msconnector_decision_set_allow(decision); }
    return 1;
}

static int fake_process_response_body(void *userdata, void *transaction, const msconnector_response *response, msconnector_decision *decision, msconnector_error *error) {
    fake_backend_state *state = (fake_backend_state *)userdata;
    (void)transaction;
    (void)response;
    (void)error;
    ++state->response_body_calls;
    if (decision != 0) { set_disruptive_kind(decision, MSCONNECTOR_DECISION_KIND_CONNECTION_ABORT, "900", "phase4"); }
    return 1;
}

static int fake_append_request_body(void *userdata, void *transaction, const unsigned char *data, size_t size, msconnector_error *error) {
    fake_backend_state *state = (fake_backend_state *)userdata;
    (void)transaction;
    (void)data;
    (void)size;
    (void)error;
    ++state->request_body_append_calls;
    return 1;
}

static int fake_finish_request_body(void *userdata, void *transaction, msconnector_decision *decision, msconnector_error *error) {
    fake_backend_state *state = (fake_backend_state *)userdata;
    (void)transaction;
    (void)error;
    ++state->request_body_finish_calls;
    if (decision != 0) { msconnector_decision_set_allow(decision); }
    return 1;
}

static int fake_append_response_body(void *userdata, void *transaction, const unsigned char *data, size_t size, msconnector_error *error) {
    fake_backend_state *state = (fake_backend_state *)userdata;
    (void)transaction;
    (void)data;
    (void)size;
    (void)error;
    ++state->response_body_append_calls;
    return 1;
}

static int fake_finish_response_body(void *userdata, void *transaction, msconnector_decision *decision, msconnector_error *error) {
    fake_backend_state *state = (fake_backend_state *)userdata;
    (void)transaction;
    (void)error;
    ++state->response_body_finish_calls;
    if (decision != 0) { msconnector_decision_set_allow(decision); }
    return 1;
}

static int fake_process_logging(void *userdata, void *transaction, msconnector_error *error) {
    fake_backend_state *state = (fake_backend_state *)userdata;
    (void)transaction;
    (void)error;
    ++state->logging_calls;
    return 1;
}

static int fake_expr_eval(void *userdata, const msconnector_request *request, char *out, size_t out_len) {
    (void)userdata;
    (void)request;
    if (out_len < 8U) { return 0; }
    strcpy(out, "expr-id");
    return 1;
}

static int fake_expr_full_no_nul(void *userdata, const msconnector_request *request, char *out, size_t out_len) {
    (void)userdata;
    (void)request;
    memset(out, 'A', out_len);
    return 1;
}

static int fake_expr_non_ascii(void *userdata, const msconnector_request *request, char *out, size_t out_len) {
    (void)userdata;
    (void)request;
    if (out_len < 3U) { return 0; }
    out[0] = (char)0xc3;
    out[1] = (char)0xa9;
    out[2] = '\0';
    return 1;
}

typedef struct error_expectation {
    msconnector_error_code code;
    const char *name;
    const char *default_message;
    int http_status;
} error_expectation;

static const error_expectation error_expectations[] = {
    {MSCONNECTOR_ERROR_NONE, "none", "No error", 0},
    {MSCONNECTOR_ERROR_INVALID_CONFIG, "invalid_config", "Invalid connector configuration", 500},
    {MSCONNECTOR_ERROR_RULE_PARSE_FAILED, "rule_parse_failed", "ModSecurity rule parsing failed", 500},
    {MSCONNECTOR_ERROR_RULE_LOAD_FAILED, "rule_load_failed", "ModSecurity rule loading failed", 500},
    {MSCONNECTOR_ERROR_RUNTIME_UNAVAILABLE, "runtime_unavailable", "Runtime is unavailable", 503},
    {MSCONNECTOR_ERROR_UNSUPPORTED_PHASE, "unsupported_phase", "Unsupported transaction phase", 501},
    {MSCONNECTOR_ERROR_UNSUPPORTED_CAPABILITY, "unsupported_capability", "Requested capability is not implemented", 501},
    {MSCONNECTOR_ERROR_BODY_TOO_LARGE, "body_too_large", "Body is too large", 413},
    {MSCONNECTOR_ERROR_HEADER_TOO_LARGE, "header_too_large", "Header data is too large", 413},
    {MSCONNECTOR_ERROR_EVENT_TOO_LARGE, "event_too_large", "Event JSON is too large", 413},
    {MSCONNECTOR_ERROR_LOG_MESSAGE_TOO_LARGE, "log_message_too_large", "Log message is too large", 413},
    {MSCONNECTOR_ERROR_HOST_API_FAILURE, "host_api_failure", "Host API failure", 500},
    {MSCONNECTOR_ERROR_MODSECURITY_FAILURE, "modsecurity_failure", "ModSecurity failure", 500},
    {MSCONNECTOR_ERROR_TIMEOUT, "timeout", "Operation timed out", 504},
    {MSCONNECTOR_ERROR_IO, "io", "I/O error", 500},
    {MSCONNECTOR_ERROR_INTERNAL, "internal", "Internal connector error", 500}
};

static void assert_error_contract(void) {
    size_t index;

    for (index = 0U; index < sizeof(error_expectations) / sizeof(error_expectations[0]); ++index) {
        const error_expectation *expected = &error_expectations[index];

        assert(strcmp(msconnector_error_code_name(expected->code), expected->name) == 0);
        assert(strcmp(msconnector_error_default_message(expected->code), expected->default_message) == 0);
        assert(msconnector_error_http_status(expected->code) == expected->http_status);
    }

    {
        const msconnector_error_code unknown_codes[] = {
            (msconnector_error_code)-1,
            (msconnector_error_code)(MSCONNECTOR_ERROR_INTERNAL + 1),
            (msconnector_error_code)INT_MAX
        };

        for (index = 0U; index < sizeof(unknown_codes) / sizeof(unknown_codes[0]); ++index) {
            assert(strcmp(msconnector_error_code_name(unknown_codes[index]), "internal") == 0);
            assert(strcmp(msconnector_error_default_message(unknown_codes[index]), "Internal connector error") == 0);
            assert(msconnector_error_http_status(unknown_codes[index]) == 500);
        }
    }
}

int main(void) {
    msconnector_intervention intervention;
    msconnector_rule_load_stats rule_stats = {1, 2, 3};
    msconnector_rule_load_stats added_stats = {4, 5, 6};

    assert(strcmp(msconnector_status_name(MSCONNECTOR_STATUS_OK), "ok") == 0);
    assert(strcmp(msconnector_status_name(MSCONNECTOR_STATUS_ERROR), "error") == 0);
    assert(strcmp(msconnector_status_name(MSCONNECTOR_STATUS_BLOCKED), "blocked") == 0);
    assert(strcmp(msconnector_status_name(MSCONNECTOR_STATUS_UNSUPPORTED), "unsupported") == 0);
    assert_error_contract();

    assert(MSCONNECTOR_DEFAULT_BLOCK_STATUS == 403);
    assert(MSCONNECTOR_DEFAULT_ERROR_STATUS == 500);
    assert(MSCONNECTOR_DEFAULT_UNSUPPORTED_STATUS == 501);
    assert(msconnector_http_status_is_valid(100));
    assert(msconnector_http_status_is_valid(599));
    assert(!msconnector_http_status_is_valid(99));
    assert(!msconnector_http_status_is_valid(600));
    assert(msconnector_block_status_is_allowed(403));
    assert(msconnector_block_status_is_allowed(501));
    assert(!msconnector_block_status_is_allowed(200));
    assert(msconnector_block_status_normalize(0) == 403);
    assert(msconnector_block_status_normalize(406) == 406);
    assert(msconnector_block_status_normalize(99) == 500);
    assert(msconnector_block_status_normalize(200) == 500);
    {
        const struct {
            int status;
            const char *reason;
        } status_reasons[] = {
            {400, "Bad Request"},
            {401, "Unauthorized"},
            {403, "Forbidden"},
            {404, "Not Found"},
            {405, "Method Not Allowed"},
            {406, "Not Acceptable"},
            {408, "Request Timeout"},
            {409, "Conflict"},
            {410, "Gone"},
            {413, "Payload Too Large"},
            {415, "Unsupported Media Type"},
            {418, "I'm a teapot"},
            {422, "Unprocessable Content"},
            {425, "Too Early"},
            {429, "Too Many Requests"},
            {451, "Unavailable For Legal Reasons"},
            {500, "Internal Server Error"},
            {501, "Not Implemented"},
            {502, "Bad Gateway"},
            {503, "Service Unavailable"},
            {504, "Gateway Timeout"}
        };
        size_t index;

        for (index = 0; index < sizeof(status_reasons) / sizeof(status_reasons[0]); ++index) {
            assert(strcmp(msconnector_http_status_reason_phrase(status_reasons[index].status),
                status_reasons[index].reason) == 0);
            assert(msconnector_http_status_is_block_response(status_reasons[index].status));
        }
    }
    assert(strcmp(msconnector_http_status_default_message(403), "Request blocked") == 0);
    assert(strcmp(msconnector_http_status_default_message(500), "Internal error") == 0);
    assert(strcmp(msconnector_http_status_default_message(501), "Requested capability is not implemented") == 0);
    assert(strcmp(msconnector_http_status_default_message(503), "Service unavailable") == 0);
    assert(!msconnector_http_status_is_valid(99));
    assert(!msconnector_http_status_is_valid(600));
    assert(strcmp(msconnector_http_status_reason_phrase(99), "Invalid Status") == 0);
    assert(strcmp(msconnector_http_status_default_message(99), "Invalid HTTP status") == 0);
    assert(strcmp(msconnector_http_status_reason_phrase(299), "Unknown Status") == 0);
    assert(strcmp(msconnector_http_status_default_message(299), "HTTP status") == 0);
    assert(msconnector_http_status_classify(403) == MSCONNECTOR_HTTP_STATUS_CLASS_CLIENT_ERROR);
    assert(msconnector_http_status_classify(500) == MSCONNECTOR_HTTP_STATUS_CLASS_SERVER_ERROR);
    assert(msconnector_http_status_classify(302) == MSCONNECTOR_HTTP_STATUS_CLASS_REDIRECTION);
    assert(msconnector_http_status_classify(599) == MSCONNECTOR_HTTP_STATUS_CLASS_SERVER_ERROR);
    assert(msconnector_http_status_classify(99) == MSCONNECTOR_HTTP_STATUS_CLASS_UNKNOWN);
    assert(msconnector_http_status_classify(600) == MSCONNECTOR_HTTP_STATUS_CLASS_UNKNOWN);
    {
        msconnector_resource_limits limits;
        msconnector_header headers[2] = {{"x", 1U, "v", 1U}, {"y", 1U, "value", 5U}};
        msconnector_request request;
        msconnector_response response;
        msconnector_error error;
        msconnector_allocator allocator;
        msconnector_flow_guard guard;
        msconnector_event event;
        char json[2048];
        void *allocation = 0;
        uint64_t hash;
        unsigned long sequence;
        int truncated = 0;

        msconnector_resource_limits_init(&limits);
        limits.max_header_count = 1U;
        assert(!msconnector_resource_limits_headers_ok(headers, 2U, &limits));
        limits.max_header_count = 2U;
        limits.max_header_value_size = 2U;
        assert(!msconnector_resource_limits_headers_ok(headers, 2U, &limits));
        limits.max_header_value_size = 8U;
        assert(msconnector_resource_limits_headers_ok(headers, 2U, &limits));

        msconnector_request_init(&request);
        request.method = "GET";
        request.uri = "/";
        request.headers = headers;
        request.header_count = 2U;
        request.body.size = 9U;
        assert(msconnector_dos_guard_check_request(&request, &limits, &error));
        request.body.size = 0U;
        assert(msconnector_dos_guard_check_request(&request, &limits, &error));

        msconnector_response_init(&response);
        response.headers = headers;
        response.header_count = 2U;
        response.body.size = 9U;
        assert(msconnector_dos_guard_check_response(&response, &limits, &error));

        msconnector_allocator_init(&allocator, 8U);
        assert(!msconnector_alloc_checked(&allocator, 9U, &allocation));
        assert(msconnector_alloc_checked(&allocator, 4U, &allocation));
        assert(allocator.bytes_allocated == 4U);
        msconnector_free_checked(&allocator, &allocation, 4U);
        assert(allocation == 0);
        assert(allocator.bytes_allocated == 0U);
        msconnector_free_checked(&allocator, &allocation, 4U);
        assert(allocation == 0);
        assert(allocator.bytes_allocated == 0U);


        {
            msconnector_generic_request_source generic_request;
            msconnector_generic_response_source generic_response;
            msconnector_request mapped_request;
            msconnector_response mapped_response;
            msconnector_request_mapper_contract request_contract;
            msconnector_response_mapper_contract response_contract;

            memset(&generic_request, 0, sizeof(generic_request));
            memset(&generic_response, 0, sizeof(generic_response));
            msconnector_request_mapper_contract_init(&request_contract);
            msconnector_response_mapper_contract_init(&response_contract);
            generic_request.method = "POST";
            generic_request.uri = "/";
            generic_request.header_count = 1U;
            assert(!msconnector_generic_map_request(&generic_request, &request_contract, &mapped_request, 0, 0));
            generic_request.header_count = 0U;
            generic_request.body.size = 1U;
            assert(!msconnector_generic_map_request(&generic_request, &request_contract, &mapped_request, 0, 0));
            generic_response.status = 200;
            generic_response.header_count = 1U;
            assert(!msconnector_generic_map_response(&generic_response, &response_contract, &mapped_response, 0, 0));
            generic_response.header_count = 0U;
            generic_response.body.size = 1U;
            assert(!msconnector_generic_map_response(&generic_response, &response_contract, &mapped_response, 0, 0));
        }

        msconnector_flow_guard_init(&guard, "tx-1");
        assert(msconnector_flow_guard_mark_validated(&guard, MSCONNECTOR_PHASE_CONNECTION) == MSCONNECTOR_FLOW_GUARD_OK);
        assert(msconnector_flow_guard_mark_validated(&guard, MSCONNECTOR_PHASE_REQUEST_HEADERS) == MSCONNECTOR_FLOW_GUARD_PHASE_ORDER);
        assert(msconnector_flow_guard_mark_validated(&guard, MSCONNECTOR_PHASE_URI) == MSCONNECTOR_FLOW_GUARD_OK);
        assert(msconnector_flow_guard_mark_validated(&guard, MSCONNECTOR_PHASE_URI) == MSCONNECTOR_FLOW_GUARD_DUPLICATE_MUTATION);
        assert(msconnector_flow_guard_next_sequence(&guard, &sequence) == MSCONNECTOR_FLOW_GUARD_OK);
        assert(sequence == 1UL);

        msconnector_event_init(&event);
        event.meta.transaction_id = "tx-1";
        event.decision.phase = MSCONNECTOR_PHASE_URI;
        event.request.uri = "/safe";
        event.integrity.sequence = sequence;
        event.integrity.previous_hash = 0U;
        event.integrity.event_hash = msconnector_integrity_event_hash(&event, event.integrity.previous_hash);
        hash = event.integrity.event_hash;
        assert(msconnector_integrity_event_hash(&event, 0U) == hash);
        event.request.uri = "/tampered";
        assert(msconnector_integrity_event_hash(&event, 0U) != hash);
        event.request.uri = "/safe";
        assert(msconnector_event_write_jsonl_line(&event, json, sizeof(json), &truncated));
        assert(strstr(json, "request_body") == 0);
        assert(strstr(json, "response_body") == 0);
        assert(strstr(json, "body_payload") == 0);
    }

    assert(msconnector_http_status_is_error(500));
    assert(!msconnector_http_status_is_block_response(299));
    assert(!msconnector_http_status_is_block_response(99));
    assert(!msconnector_http_status_is_block_response(200));

    intervention = msconnector_intervention_make(1, 403, 0, "blocked");
    assert(msconnector_intervention_is_disruptive(&intervention));
    assert(intervention.status == 403);
    intervention = msconnector_intervention_none();
    assert(!msconnector_intervention_is_disruptive(&intervention));
    assert(intervention.status == 0);
    assert(rule_stats.inline_rules == 1);
    assert(rule_stats.file_rules == 2);
    assert(rule_stats.remote_rules == 3);
    msconnector_rule_load_stats_init(&rule_stats);
    assert(rule_stats.inline_rules == 0);
    assert(rule_stats.file_rules == 0);
    assert(rule_stats.remote_rules == 0);
    msconnector_rule_load_stats_add_inline(&rule_stats, 7);
    msconnector_rule_load_stats_add_file(&rule_stats, 8);
    msconnector_rule_load_stats_add_remote(&rule_stats, 9);
    assert(rule_stats.inline_rules == 7);
    assert(rule_stats.file_rules == 8);
    assert(rule_stats.remote_rules == 9);
    msconnector_rule_load_stats_add(&rule_stats, &added_stats);
    assert(rule_stats.inline_rules == 11);
    assert(rule_stats.file_rules == 13);
    assert(rule_stats.remote_rules == 15);


    {
        msconnector_config parent_config;
        msconnector_config child_config;
        msconnector_config merged_config;
        char error[64];
        msconnector_config_init(&parent_config);
        msconnector_config_init(&child_config);
        parent_config.enable = MSCONNECTOR_BOOL_OFF;
        parent_config.late_intervention_timeout_ms = 250U;
        child_config.enable = MSCONNECTOR_BOOL_ON;
        child_config.late_intervention_timeout_ms = 0U;
        assert(msconnector_config_merge(&merged_config, &parent_config, &child_config));
        assert(merged_config.enable == MSCONNECTOR_BOOL_ON);
        assert(merged_config.default_block_status == MSCONNECTOR_DEFAULT_BLOCK_STATUS);
        assert(merged_config.late_intervention_timeout_ms == 0U);
        assert(msconnector_config_validate(&merged_config, error, sizeof(error)));

        merged_config.default_block_status = 403;
        assert(msconnector_config_validate(&merged_config, error, sizeof(error)));
        merged_config.default_block_status = 200;
        error[0] = '\0';
        assert(!msconnector_config_validate(&merged_config, error, sizeof(error)));
        assert(error[0] != '\0');
        merged_config.default_block_status = 99;
        assert(!msconnector_config_validate(&merged_config, error, sizeof(error)));
        merged_config.default_block_status = 600;
        assert(!msconnector_config_validate(&merged_config, error, sizeof(error)));
        merged_config.default_block_status = 403;
        merged_config.default_error_status = 500;
        assert(msconnector_config_validate(&merged_config, error, sizeof(error)));
        merged_config.default_error_status = 503;
        assert(msconnector_config_validate(&merged_config, error, sizeof(error)));
        merged_config.default_error_status = 200;
        assert(!msconnector_config_validate(&merged_config, error, sizeof(error)));
        merged_config.default_error_status = 302;
        assert(!msconnector_config_validate(&merged_config, error, sizeof(error)));
        merged_config.default_error_status = 500;
        merged_config.unsupported_status = 501;
        assert(msconnector_config_validate(&merged_config, error, sizeof(error)));
        merged_config.unsupported_status = 500;
        assert(msconnector_config_validate(&merged_config, error, sizeof(error)));
        merged_config.unsupported_status = 200;
        assert(!msconnector_config_validate(&merged_config, error, sizeof(error)));
        merged_config.unsupported_status = 302;
        assert(!msconnector_config_validate(&merged_config, error, sizeof(error)));
        merged_config.unsupported_status = 501;
        merged_config.rules_remote_key = "";
        merged_config.rules_remote_url = "";
        assert(msconnector_config_validate(&merged_config, error, sizeof(error)));
        merged_config.rules_remote_key = "";
        merged_config.rules_remote_url = "https://example.test/rules.conf";
        assert(!msconnector_config_validate(&merged_config, error, sizeof(error)));
        merged_config.rules_remote_key = "key";
        merged_config.rules_remote_url = "";
        assert(!msconnector_config_validate(&merged_config, error, sizeof(error)));
        merged_config.rules_remote_key = 0;
        merged_config.rules_remote_url = "https://example.test/rules.conf";
        assert(!msconnector_config_validate(&merged_config, error, sizeof(error)));
        merged_config.rules_remote_key = "key";
        merged_config.rules_remote_url = 0;
        assert(!msconnector_config_validate(&merged_config, error, sizeof(error)));
        merged_config.rules_remote_key = "key";
        merged_config.rules_remote_url = "https://example.test/rules.conf";
        error[0] = '\0';
        assert(!msconnector_config_validate(&merged_config, error, sizeof(error)));
        assert(strcmp(error, "remote rule loading is disabled by security policy") == 0);

        msconnector_config_init(&parent_config);
        msconnector_config_init(&child_config);
        parent_config.rules_remote_key = "parent-key";
        parent_config.rules_remote_url = "https://example.test/parent-rules.conf";
        child_config.rules_remote_key = "";
        assert(!msconnector_config_merge(&merged_config, &parent_config, &child_config));

        msconnector_config_init(&child_config);
        child_config.rules_remote_url = "";
        assert(!msconnector_config_merge(&merged_config, &parent_config, &child_config));

        msconnector_config_init(&child_config);
        child_config.rules_remote_key = "";
        child_config.rules_remote_url = "";
        assert(!msconnector_config_merge(&merged_config, &parent_config, &child_config));

        msconnector_config_init(&child_config);
        child_config.rules_remote_key = "";
        child_config.rules_remote_url = "https://example.invalid/rules.conf";
        assert(!msconnector_config_merge(&merged_config, &parent_config, &child_config));

        msconnector_config_init(&child_config);
        child_config.rules_remote_key = "child-key";
        child_config.rules_remote_url = "";
        assert(!msconnector_config_merge(&merged_config, &parent_config, &child_config));

        msconnector_config_init(&parent_config);
        msconnector_config_init(&child_config);
        parent_config.transaction_id = "parent-id";
        child_config.transaction_id_expr = "child-expr";
        assert(msconnector_config_merge(&merged_config, &parent_config, &child_config));
        assert(merged_config.transaction_id == 0);
        assert(strcmp(merged_config.transaction_id_expr, "child-expr") == 0);

        msconnector_config_init(&parent_config);
        msconnector_config_init(&child_config);
        parent_config.transaction_id_expr = "parent-expr";
        child_config.transaction_id = "child-id";
        assert(msconnector_config_merge(&merged_config, &parent_config, &child_config));
        assert(strcmp(merged_config.transaction_id, "child-id") == 0);
        assert(merged_config.transaction_id_expr == 0);
    }
    assert(msconnector_directive_spec_find(MSCONNECTOR_DIRECTIVE_MODSECURITY) != 0);
    assert(msconnector_directive_adapter_find("modsecurity_request_body_limit") == 0);
    assert(msconnector_directive_adapter_find("modsecurity_body_limit_action") == 0);
    assert(msconnector_directive_spec_find(MSCONNECTOR_DIRECTIVE_LATE_INTERVENTION_TIMEOUT) != 0);
    assert(msconnector_directive_spec_count() > 0);
    assert(msconnector_directive_adapter_count() > 0);
    assert(msconnector_directive_adapter_find(MSCONNECTOR_DIRECTIVE_MODSECURITY) != 0);
    assert(msconnector_directive_adapter_validate_all(0, 0));
    {
        char mapper_error[64];
        msconnector_request_mapper_contract request_contract;
        msconnector_request mapped_request = {0};
        msconnector_response_mapper_contract response_contract;
        msconnector_response mapped_response = {0};
        msconnector_request_mapper_contract_init(&request_contract);
        assert(msconnector_request_mapper_contract_validate(&request_contract, mapper_error, sizeof(mapper_error)));
        mapped_request.method = "GET";
        mapped_request.uri = "/";
        mapped_request.client.address = "127.0.0.1";
        mapped_request.server.address = "127.0.0.1";
        assert(msconnector_request_mapper_validate_output(&request_contract, &mapped_request, mapper_error, sizeof(mapper_error)));
        msconnector_response_mapper_contract_init(&response_contract);
        assert(msconnector_response_mapper_contract_validate(&response_contract, mapper_error, sizeof(mapper_error)));
        mapped_response.status = 200;
        assert(msconnector_response_mapper_validate_output(&response_contract, &mapped_response, mapper_error, sizeof(mapper_error)));
        mapped_response.status = 99;
        assert(!msconnector_response_mapper_validate_output(&response_contract, &mapped_response, mapper_error, sizeof(mapper_error)));
    }
    {
        const msconnector_header headers[] = {{"Content-Type", 12, "application/json; charset=utf-8", 31}};
        assert(msconnector_header_name_equals(&headers[0], "content-type"));
        assert(msconnector_headers_find(headers, 1, "CONTENT-TYPE") == &headers[0]);
    }
    {
        msconnector_body_policy policy;
        msconnector_body_policy_init(&policy);
        assert(msconnector_body_mode_is_supported(policy.request_body_mode));
        assert(!msconnector_body_mode_is_supported((msconnector_body_mode)42));
        assert(strcmp(msconnector_body_limit_outcome_name(MSCONNECTOR_BODY_LIMIT_OUTCOME_PROCESS_PARTIAL),
            "process_partial") == 0);
    }
    {
        msconnector_transaction_state state;
        msconnector_transaction_state_init(&state, "tx1");
        assert(msconnector_transaction_state_mark_phase(&state, MSCONNECTOR_PHASE_REQUEST_HEADERS));
        assert(msconnector_transaction_state_phase_processed(&state, MSCONNECTOR_PHASE_REQUEST_HEADERS));
        assert(strcmp(msconnector_phase_name(MSCONNECTOR_PHASE_LOGGING), "logging") == 0);
    }
    assert(strcmp(msconnector_decision_action_name(MSCONNECTOR_DECISION_ACTION_DENY), "deny") == 0);
    assert(msconnector_decision_action_is_disruptive(MSCONNECTOR_DECISION_ACTION_DENY));
    assert(strcmp(msconnector_late_intervention_action_name(MSCONNECTOR_LATE_INTERVENTION_LOG_ONLY), "log_only") == 0);
    {
        msconnector_late_intervention_policy late_policy;
        msconnector_late_intervention_policy_init(&late_policy);
        assert(msconnector_late_intervention_resolve(&late_policy, 0, 0, 1) == MSCONNECTOR_LATE_INTERVENTION_DENY_IF_POSSIBLE);
        assert(msconnector_late_intervention_resolve(&late_policy, 1, 0, 1) == MSCONNECTOR_LATE_INTERVENTION_ABORT_CONNECTION);
        assert(msconnector_late_intervention_resolve(&late_policy, 0, 1, 1) == MSCONNECTOR_LATE_INTERVENTION_ABORT_CONNECTION);
        assert(msconnector_late_intervention_resolve(&late_policy, 0, 0, 0) == MSCONNECTOR_LATE_INTERVENTION_DENY_IF_POSSIBLE);
        assert(msconnector_late_intervention_resolve(&late_policy, 1, 0, 0) == MSCONNECTOR_LATE_INTERVENTION_LOG_ONLY);
        late_policy.strict_action = MSCONNECTOR_LATE_INTERVENTION_STREAM_RESET;
        assert(msconnector_late_intervention_resolve(&late_policy, 1, 0, 1) ==
            MSCONNECTOR_LATE_INTERVENTION_LOG_ONLY);
    }
    {
        char escaped[32];
        char tiny_escape[2];
        char partial_escape[3];
        assert(msconnector_json_escape("a\"b", escaped, sizeof(escaped)) == 4);
        assert(strcmp(escaped, "a\\\"b") == 0);
        assert(msconnector_json_escape("\"", tiny_escape, sizeof(tiny_escape)) == 2);
        assert(strcmp(tiny_escape, "") == 0);
        assert(msconnector_json_escape("a\"", partial_escape, sizeof(partial_escape)) == 3);
        assert(strcmp(partial_escape, "a") == 0);
        assert(msconnector_json_escape("\001", tiny_escape, sizeof(tiny_escape)) == 6);
        assert(strcmp(tiny_escape, "") == 0);
    }
    {
        msconnector_test_result result;
        msconnector_test_result_init(&result);
        assert(!msconnector_test_result_passed(&result));
        result.status = MSCONNECTOR_STATUS_OK;
        result.expected_http_status = 200;
        result.actual_http_status = 200;
        assert(msconnector_test_result_passed(&result));
    }
    assert(msconnector_path_has_parent_reference("../secret"));
    assert(msconnector_path_has_parent_reference("a/../secret"));
    assert(msconnector_path_has_parent_reference("..\\secret"));
    assert(msconnector_path_has_parent_reference("a\\..\\secret"));
    assert(msconnector_path_has_parent_reference("a\\../secret"));
    assert(msconnector_path_has_parent_reference("a/..\\secret"));
    assert(!msconnector_path_has_parent_reference("abc..def"));
    assert(!msconnector_path_has_parent_reference("folder..name/file"));
    assert(!msconnector_path_has_parent_reference("safe/path"));
    assert(!msconnector_path_has_parent_reference("safe\\path"));
    {
        const msconnector_header headers[] = {
            {"Host", 4, "example.test", 12},
            {"X-Test", 6, "first", 5},
            {"x-test", 6, "last", 4}
        };
        assert(msconnector_headers_find_first(headers, 3, "x-test") == &headers[1]);
        {
            const msconnector_header sliced[] = {{"Content-Type", 12, "application/jsonXXX", 16}};
            const char *slice = 0;
            size_t slice_size = 0;
            assert(msconnector_headers_find_value_slice(sliced, 1, "content-type", &slice, &slice_size));
            assert(slice_size == 16U);
            assert(memcmp(slice, "application/json", 16U) == 0);
        }
    }
    {
        msconnector_event event;
        char json[2048];
        msconnector_decision model_decision;
        msconnector_decision_set_allow(&model_decision);
        assert(!msconnector_decision_is_disruptive(&model_decision));
        msconnector_decision_set_deny(&model_decision, 0, "1", "deny");
        assert(model_decision.kind == MSCONNECTOR_DECISION_KIND_DENY);
        assert(model_decision.http_status == 403);
        msconnector_decision_set_deny(&model_decision, 406, "1", "deny");
        assert(model_decision.http_status == 406);
        msconnector_decision_set_deny(&model_decision, 429, "1", "deny");
        assert(model_decision.http_status == 429);
        msconnector_decision_set_deny(&model_decision, 200, "1", "deny");
        assert(model_decision.http_status == 500);
        msconnector_decision_set_redirect(&model_decision, 302, "https://example.test/", "2", "redirect");
        assert(msconnector_decision_is_redirect(&model_decision));
        assert(strcmp(model_decision.redirect_url, "https://example.test/") == 0);
        assert(msconnector_decision_to_event(&model_decision, &event, "common", "tx-decision"));
        assert(strcmp(event.http.http_reason_phrase, "Found") == 0);
        assert(strcmp(event.http.http_default_message, "Redirect response") == 0);
        msconnector_decision_set_allow(&model_decision);
        assert(!msconnector_decision_to_event(&model_decision, &event, "common", "tx-decision"));
        assert(event.meta.message_id == 0);
        model_decision.kind = MSCONNECTOR_DECISION_KIND_LOG_ONLY;
        assert(!msconnector_decision_to_event(&model_decision, &event, "common", "tx-decision"));
        assert(event.meta.message_id == 0);
        msconnector_decision_set_deny(&model_decision, 403, "1", "deny");
        assert(msconnector_decision_to_event(&model_decision, &event, "common", "tx-decision"));
        assert(strcmp(event.meta.message_id, MSCONN_EVENT_REQUEST_BLOCKED) == 0);
        model_decision.phase = MSCONNECTOR_PHASE_REQUEST_BODY;
        assert(msconnector_decision_to_event(&model_decision, &event, "common", "tx-decision"));
        assert(strcmp(event.meta.message_id, MSCONN_EVENT_REQUEST_BLOCKED) == 0);
        model_decision.phase = MSCONNECTOR_PHASE_RESPONSE_HEADERS;
        assert(msconnector_decision_to_event(&model_decision, &event, "common", "tx-decision"));
        assert(strcmp(event.meta.message_id, MSCONN_EVENT_RESPONSE_BLOCKED) == 0);
        model_decision.phase = MSCONNECTOR_PHASE_RESPONSE_BODY;
        assert(msconnector_decision_to_event(&model_decision, &event, "common", "tx-decision"));
        assert(strcmp(event.meta.message_id, MSCONN_EVENT_RESPONSE_BLOCKED) == 0);
        assert(strcmp(event.meta.message_id, MSCONN_EVENT_REQUEST_BLOCKED) != 0);
        assert(msconnector_decision_action_from_decision(&model_decision) == MSCONNECTOR_DECISION_ACTION_DENY);
        set_disruptive_kind(&model_decision, MSCONNECTOR_DECISION_KIND_DROP, "3", "drop");
        assert(msconnector_decision_action_from_decision(&model_decision) == MSCONNECTOR_DECISION_ACTION_DROP);
        set_disruptive_kind(&model_decision, MSCONNECTOR_DECISION_KIND_CONNECTION_ABORT, "4", "abort");
        assert(msconnector_decision_to_event(&model_decision, &event, "common", "tx-decision"));
        assert(strcmp(event.decision.action, "abort_connection") == 0);
        assert(msconnector_decision_action_from_decision(&model_decision) == MSCONNECTOR_DECISION_ACTION_ABORT_CONNECTION);
        msconnector_decision_set_allow(&model_decision);
        model_decision.kind = MSCONNECTOR_DECISION_KIND_LOG_ONLY;
        assert(msconnector_decision_action_from_decision(&model_decision) == MSCONNECTOR_DECISION_ACTION_LOG_ONLY);
        msconnector_decision_set_redirect(&model_decision, 302, "https://example.test/", "2", "redirect");
        assert(msconnector_decision_action_from_decision(&model_decision) == MSCONNECTOR_DECISION_ACTION_REDIRECT);
        msconnector_decision_set_error(&model_decision, 0, "error");
        assert(model_decision.http_status == 500);
        assert(msconnector_decision_to_event(&model_decision, &event, "common", "tx-decision"));
        assert(msconnector_event_write_json_ex(&event, json, sizeof(json), 0));
        assert(strstr(json, "\"message_id\":") != 0);
        assert(strstr(json, "\"action\":\"error\"") != 0);
        assert(strstr(json, "\"request_body\":") == 0);
        assert(strstr(json, "\"response_body\":") == 0);
    }
    {
        msconnector_error error;
        msconnector_error_init(&error);
        assert(error.code == MSCONNECTOR_ERROR_NONE);
        msconnector_error_set(&error, MSCONNECTOR_ERROR_INTERNAL, "internal", "smoke");
        assert(error.code == MSCONNECTOR_ERROR_INTERNAL);
        assert(strcmp(error.message, "internal") == 0);
    }
    {
        fake_backend_state state = {0};
        msconnector_rule_loader_backend backend = {&state, fake_add_inline, fake_add_file, fake_add_remote};
        msconnector_rule_loader loader;
        msconnector_error error;
        msconnector_config config;
        const msconnector_rule_load_stats *stats;
        msconnector_rule_loader_init(&loader, &state, &backend);
        assert(msconnector_rule_loader_add_inline(&loader, "SecRule ARGS x", &error));
        assert(msconnector_rule_loader_add_file(&loader, "rules.conf", &error));
        stats = &loader.stats;
        assert(stats->inline_rules == 1);
        assert(stats->file_rules == 1);
        assert(stats->remote_rules == 0);
        assert(!msconnector_rule_loader_add_file(&loader, "../rules.conf", &error));
        state.fail_next = 1;
        assert(!msconnector_rule_loader_add_inline(&loader, "fail", &error));
        assert(stats->inline_rules == 1);
        msconnector_config_init(&config);
        config.rules_inline = "inline";
        config.rules_file = "rules.conf";
        assert(msconnector_rule_loader_load_config(&loader, &config, &error));
        assert(state.inline_calls >= 2);
        assert(state.file_calls >= 2);
        assert(state.remote_calls == 0);

        msconnector_rule_loader_init(&loader, &state, &backend);
        state.inline_calls = 0;
        state.file_calls = 0;
        state.remote_calls = 0;
        msconnector_config_init(&config);
        config.rules_inline = "inline";
        config.rules_file = "rules.conf";
        config.rules_remote_key = "key";
        config.rules_remote_url = "url";
        assert(!msconnector_rule_loader_load_config(&loader, &config, &error));
        assert(error.code == MSCONNECTOR_ERROR_UNSUPPORTED_CAPABILITY);
        stats = &loader.stats;
        assert(stats->inline_rules == 0);
        assert(stats->file_rules == 0);
        assert(stats->remote_rules == 0);
        assert(state.inline_calls == 0);
        assert(state.file_calls == 0);
        assert(state.remote_calls == 0);
        msconnector_rule_loader_init(&loader, &state, &backend);
        state.inline_calls = 0;
        state.file_calls = 0;
        state.remote_calls = 0;
        msconnector_config_init(&config);
        config.rules_inline = "inline";
        config.rules_file = "rules.conf";
        config.rules_remote_key = "";
        config.rules_remote_url = "url";
        assert(!msconnector_rule_loader_load_config(&loader, &config, &error));
        stats = &loader.stats;
        assert(stats->inline_rules == 0);
        assert(stats->file_rules == 0);
        assert(stats->remote_rules == 0);
        assert(state.inline_calls == 0);
        assert(state.file_calls == 0);
        assert(state.remote_calls == 0);
    }
    {
        fake_backend_state state = {0};
        msconnector_modsecurity_engine_ops ops;
        msconnector_modsecurity_engine engine;
        msconnector_modsecurity_transaction tx;
        msconnector_modsecurity_transaction direct_tx;
        msconnector_decision engine_decision;
        msconnector_error error;
        msconnector_response response;
        memset(&ops, 0, sizeof(ops));
        ops.userdata = &state;
        ops.init = fake_engine_init;
        ops.cleanup = fake_engine_cleanup;
        ops.create_rules_set = fake_create_rules;
        ops.destroy_rules_set = fake_destroy_rules;
        ops.new_transaction = fake_new_transaction;
        ops.free_transaction = fake_free_transaction;
        ops.process_request_headers = fake_process_request_headers;
        ops.process_response_headers = fake_process_response_headers;
        ops.process_response_body = fake_process_response_body;
        ops.append_request_body = fake_append_request_body;
        ops.finish_request_body = fake_finish_request_body;
        ops.append_response_body = fake_append_response_body;
        ops.finish_response_body = fake_finish_response_body;
        ops.process_logging = fake_process_logging;
        msconnector_modsecurity_engine_init(&engine, &ops);
        assert(msconnector_modsecurity_engine_start(&engine, &error));
        assert(msconnector_modsecurity_engine_create_rules(&engine, &error));
        assert(state.create_rules_calls == 1);
        assert(state.destroy_rules_calls == 0);
        {
            void *old_rules = engine.rules_set;
            assert(msconnector_modsecurity_engine_create_rules(&engine, &error));
            assert(state.create_rules_calls == 2);
            assert(state.destroy_rules_calls == 1);
            assert(engine.rules_set != old_rules);
            old_rules = engine.rules_set;
            state.fail_create_rules = 1;
            assert(!msconnector_modsecurity_engine_create_rules(&engine, &error));
            assert(engine.rules_set == old_rules);
            assert(state.destroy_rules_calls == 1);
        }
        assert(msconnector_modsecurity_transaction_init(&tx, &engine, "tx-engine", &error));
        memset(&response, 0, sizeof(response));
        response.status = 200;
        response.http_version = "HTTP/1.1";
        assert(msconnector_modsecurity_process_request_headers(&tx, 0, &engine_decision, &error));
        assert(msconnector_transaction_state_phase_processed(&tx.state, MSCONNECTOR_PHASE_REQUEST_HEADERS));
        assert(!msconnector_modsecurity_process_response_body(&tx, &response, &engine_decision, &error));
        assert(error.code == MSCONNECTOR_ERROR_PHASE_SEQUENCE);
        assert(state.response_body_calls == 0);
        msconnector_error_init(&error);
        assert(!msconnector_modsecurity_process_response_body(&tx, 0, &engine_decision, &error));
        assert(error.code == MSCONNECTOR_ERROR_INTERNAL);
        assert(state.response_body_calls == 0);
        msconnector_error_init(&error);
        {
            const unsigned char chunk[] = {'o', 'k'};
            assert(msconnector_modsecurity_append_request_body(&tx, chunk, sizeof(chunk), &error));
            assert(msconnector_modsecurity_finish_request_body(&tx, &engine_decision, &error));
            assert(state.request_body_append_calls == 1);
            assert(state.request_body_finish_calls == 1);
            assert(msconnector_transaction_state_phase_processed(&tx.state, MSCONNECTOR_PHASE_REQUEST_BODY));
            assert(!msconnector_modsecurity_append_request_body(&tx, 0, 1U, &error));
            msconnector_error_init(&error);
            assert(msconnector_modsecurity_process_response_headers(&tx, &response, &engine_decision, &error));
            assert(state.response_headers_calls == 1);
            assert(msconnector_transaction_state_phase_processed(&tx.state, MSCONNECTOR_PHASE_RESPONSE_HEADERS));
            assert(msconnector_modsecurity_append_response_body(&tx, chunk, sizeof(chunk), &error));
            assert(msconnector_modsecurity_finish_response_body(&tx, &engine_decision, &error));
            assert(state.response_body_append_calls == 1);
            assert(state.response_body_finish_calls == 1);
            assert(msconnector_transaction_state_phase_processed(&tx.state, MSCONNECTOR_PHASE_RESPONSE_BODY));
        }
        assert(msconnector_modsecurity_process_logging(&tx, &error));
        assert(msconnector_transaction_state_phase_processed(&tx.state, MSCONNECTOR_PHASE_LOGGING));
        msconnector_modsecurity_transaction_cleanup(&tx);
        assert(tx.native_transaction == 0);
        assert(!msconnector_modsecurity_process_request_headers(&tx, 0, &engine_decision, &error));
        assert(msconnector_modsecurity_transaction_init(&direct_tx, &engine, "tx-engine-direct", &error));
        assert(msconnector_modsecurity_process_request_headers(&direct_tx, 0, &engine_decision, &error));
        assert(msconnector_modsecurity_append_request_body(&direct_tx, (const unsigned char *)"ok", 2U, &error));
        assert(msconnector_modsecurity_finish_request_body(&direct_tx, &engine_decision, &error));
        assert(msconnector_modsecurity_process_response_headers(&direct_tx, &response, &engine_decision, &error));
        assert(msconnector_modsecurity_process_response_body(&direct_tx, &response, &engine_decision, &error));
        assert(engine_decision.kind == MSCONNECTOR_DECISION_KIND_CONNECTION_ABORT);
        assert(state.response_body_calls == 1);
        assert(msconnector_modsecurity_process_logging(&direct_tx, &error));
        msconnector_modsecurity_transaction_cleanup(&direct_tx);
        assert(direct_tx.native_transaction == 0);
        assert(msconnector_modsecurity_transaction_init(&tx, &engine, "tx-engine-no-free", &error));
        ops.free_transaction = 0;
        engine.ops.free_transaction = 0;
        msconnector_modsecurity_transaction_cleanup(&tx);
        assert(tx.native_transaction == 0);
        assert(!msconnector_modsecurity_process_request_headers(&tx, 0, &engine_decision, &error));
        msconnector_modsecurity_transaction_cleanup(&tx);
        msconnector_modsecurity_engine_cleanup(&engine);
        msconnector_modsecurity_engine_cleanup(&engine);
        memset(&ops, 0, sizeof(ops));
        msconnector_modsecurity_engine_init(&engine, &ops);
        assert(!msconnector_modsecurity_engine_start(&engine, &error));
    }
    {
        msconnector_config config;
        msconnector_request request;
        msconnector_header headers[] = {{"X-Request-ID", 12, "header-id", 9}};
        msconnector_transaction_id_context ctx;
        msconnector_transaction_id_result result;
        msconnector_error error;
        memset(&request, 0, sizeof(request));
        request.headers = headers;
        request.header_count = 1;
        msconnector_config_init(&config);
        memset(&ctx, 0, sizeof(ctx));
        ctx.config = &config;
        ctx.request = &request;
        ctx.header_name = "X-Request-ID";
        ctx.host_request_id = "host-id";
        ctx.fallback_id = "fallback-id";
        config.transaction_id = "static-id";
        assert(msconnector_transaction_id_resolve(&ctx, &result, &error));
        assert(result.source == MSCONNECTOR_TRANSACTION_ID_SOURCE_STATIC);
        config.transaction_id = "abc_DEF-123.:";
        assert(msconnector_transaction_id_resolve(&ctx, &result, &error));
        config.transaction_id = "badid";
        assert(!msconnector_transaction_id_resolve(&ctx, &result, &error));
        config.transaction_id = "badÃ©id";
        assert(!msconnector_transaction_id_resolve(&ctx, &result, &error));
        config.transaction_id = 0;
        config.transaction_id_expr = "expr";
        ctx.expr_eval = fake_expr_eval;
        assert(msconnector_transaction_id_resolve(&ctx, &result, &error));
        assert(strcmp(result.value, "expr-id") == 0);
        ctx.expr_eval = fake_expr_full_no_nul;
        assert(!msconnector_transaction_id_resolve(&ctx, &result, &error));
        ctx.expr_eval = fake_expr_non_ascii;
        assert(!msconnector_transaction_id_resolve(&ctx, &result, &error));
        ctx.expr_eval = 0;
        assert(!msconnector_transaction_id_resolve(&ctx, &result, &error));
        config.transaction_id_expr = 0;
        assert(msconnector_transaction_id_resolve(&ctx, &result, &error));
        assert(result.source == MSCONNECTOR_TRANSACTION_ID_SOURCE_HOST);
        ctx.host_request_id = 0;
        assert(msconnector_transaction_id_resolve(&ctx, &result, &error));
        assert(result.source == MSCONNECTOR_TRANSACTION_ID_SOURCE_HEADER);
        assert(strcmp(result.value, "header-id") == 0);
        {
            char raw_value[] = {'t','x','-','1','2','3','X','X','X','\0'};
            headers[0].value = raw_value;
            headers[0].value_size = 6;
            assert(msconnector_transaction_id_resolve(&ctx, &result, &error));
            assert(strcmp(result.value, "tx-123") == 0);
            raw_value[2] = '\n';
            assert(!msconnector_transaction_id_resolve(&ctx, &result, &error));
            headers[0].value = 0;
            headers[0].value_size = 1;
            assert(!msconnector_transaction_id_resolve(&ctx, &result, &error));
            headers[0].value = "header-id";
            headers[0].value_size = 9;
        }
        ctx.header_name = 0;
        assert(msconnector_transaction_id_resolve(&ctx, &result, &error));
        assert(result.source == MSCONNECTOR_TRANSACTION_ID_SOURCE_FALLBACK);
        assert(!msconnector_transaction_id_copy("01234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567", result.value, sizeof(result.value)));
    }
    {
        msconnector_event event;
        char json[4096];
        char small_json[64];
        int truncated = 0;
        msconnector_event_init(&event);
        event.meta.event = "smoke";
        event.meta.integration_mode = "native-smoke";
        assert(msconnector_event_write_json_ex(&event, json, sizeof(json), 0));
        assert(strstr(json, "\"integration_mode\":\"native-smoke\"") != 0);
        assert(strstr(json, "\"body_limit_outcome\"") == 0);
        assert(strstr(json, "\"requested_protocol\":") == 0);
        assert(strstr(json, "\"connection_reused\":") == 0);
        event.meta.run_id = "protocol-smoke";
        event.meta.transport_case_id = "case-h3-negotiated";
        event.protocol.requested_protocol = "h3";
        event.protocol.downstream_protocol = "h3";
        event.protocol.upstream_protocol = "http1";
        event.protocol.negotiated_protocol = "h3";
        event.protocol.transport = "quic_udp";
        event.protocol.alpn = "h3";
        event.protocol.stream_id = "0";
        event.protocol.connection_id = "sha256:0123456789abcdef";
        event.protocol.quic_version = "1";
        event.protocol.quic_connection_id_present = 1;
        event.protocol.fallback_used = 0;
        event.protocol.stream_reset = 1;
        event.protocol.stream_reset_code = "H3_REQUEST_CANCELLED";
        event.protocol.reset_by = "connector";
        event.protocol.reset_code = "H3_REQUEST_CANCELLED";
        event.flags.client_disconnected = 1;
        event.flags.upstream_disconnected = 1;
        event.flags.cancelled = 1;
        event.flags.eos_seen = 1;
        event.flags.timeout_stage = "response_body";
        event.flags.write_result = "short_write";
        event.flags.cleanup_reason = "abort";
        assert(msconnector_event_write_json_ex(&event, json, sizeof(json), 0));
        assert(strstr(json, "\"run_id\":\"protocol-smoke\"") != 0);
        assert(strstr(json, "\"transport_case_id\":\"case-h3-negotiated\"") != 0);
        assert(strstr(json, "\"requested_protocol\":\"h3\"") != 0);
        assert(strstr(json, "\"downstream_protocol\":\"h3\"") != 0);
        assert(strstr(json, "\"upstream_protocol\":\"http1\"") != 0);
        assert(strstr(json, "\"negotiated_protocol\":\"h3\"") != 0);
        assert(strstr(json, "\"transport\":\"quic_udp\"") != 0);
        assert(strstr(json, "\"alpn\":\"h3\"") != 0);
        assert(strstr(json, "\"stream_id\":\"0\"") != 0);
        assert(strstr(json, "\"connection_id\":\"sha256:0123456789abcdef\"") != 0);
        assert(strstr(json, "\"quic_version\":\"1\"") != 0);
        assert(strstr(json, "\"stream_reset_code\":\"H3_REQUEST_CANCELLED\"") != 0);
        assert(strstr(json, "\"connection_reused\":false") != 0);
        assert(strstr(json, "\"quic_connection_id_present\":true") != 0);
        assert(strstr(json, "\"fallback_used\":false") != 0);
        assert(strstr(json, "\"stream_reset\":true") != 0);
        assert(strstr(json, "\"reset_by\":\"connector\"") != 0);
        assert(strstr(json, "\"reset_code\":\"H3_REQUEST_CANCELLED\"") != 0);
        assert(strstr(json, "\"client_disconnected\":true") != 0);
        assert(strstr(json, "\"upstream_disconnected\":true") != 0);
        assert(strstr(json, "\"cancelled\":true") != 0);
        assert(strstr(json, "\"eos_seen\":true") != 0);
        assert(strstr(json, "\"timeout_stage\":\"response_body\"") != 0);
        assert(strstr(json, "\"write_result\":\"short_write\"") != 0);
        assert(strstr(json, "\"cleanup_reason\":\"abort\"") != 0);
        event.protocol.connection_id = "raw-quic-cid";
        assert(msconnector_event_write_json_ex(&event, json, sizeof(json), 0));
        assert(strstr(json, "raw-quic-cid") == 0);
        event.meta.transport_case_id = "request body must not persist";
        assert(!msconnector_event_write_json_ex(&event, json, sizeof(json), 0));
        assert(strstr(json, "request body must not persist") == 0);
        msconnector_event_init(&event);
        event.meta.event = "smoke";
        event.protocol.reset_by = "invalid reset actor";
        event.protocol.reset_code = "valid-code";
        assert(!msconnector_event_write_json_ex(&event, json, sizeof(json), &truncated));
        assert(truncated);
        assert(json[0] == '\0');
        assert(strstr(json, "\"reset_by\":") == 0);
        assert(strstr(json, "\"reset_code\":") == 0);
        assert(strstr(json, "invalid reset actor") == 0);
        msconnector_event_init(&event);
        event.meta.event = "smoke";
        event.protocol.reset_by = "peer";
        event.protocol.reset_code = "valid-code";
        assert(msconnector_event_write_json_ex(&event, json, sizeof(json), &truncated));
        assert(!truncated);
        assert(strstr(json, "\"reset_by\":\"peer\"") != 0);
        assert(strstr(json, "\"reset_code\":\"valid-code\"") != 0);
        assert(strstr(json, "\"truncated\":false") != 0);
        assert(strcmp(msconnector_decision_action_name(
            MSCONNECTOR_DECISION_ACTION_STREAM_RESET), "stream_reset") == 0);
        assert(msconnector_decision_action_is_disruptive(
            MSCONNECTOR_DECISION_ACTION_STREAM_RESET));
        msconnector_event_init(&event);
        event.meta.event = "smoke";
        event.meta.integration_mode = "native-smoke";
        event.body.limit_outcome = "process_partial";
        event.body.bytes_seen = 17U;
        event.body.bytes_inspected = 16U;
        event.flags.body_truncated = 1;
        event.flags.late_intervention = 1;
        event.flags.late_intervention_mode = "safe";
        assert(msconnector_event_write_json_ex(&event, json, sizeof(json), 0));
        assert(strstr(json, "\"body_limit_outcome\":\"process_partial\"") != 0);
        assert(strstr(json, "\"body_bytes_seen\":17") != 0);
        assert(strstr(json, "\"body_bytes_inspected\":16") != 0);
        assert(strstr(json, "\"late_intervention_mode\":\"safe\"") != 0);
        assert(strstr(json, "body_payload") == 0);

        fill_phase4_abort_event(
            &event,
            "nginx",
            "tx-1",
            "1001",
            "phase4 rule matched");
        assert(strcmp(event.meta.message_id, MSCONN_EVENT_PHASE4_HARD_ABORT_AFTER_200) == 0);
        assert(strcmp(event.meta.message, "Response already started with HTTP 200; Phase 4 requested a block; connection was aborted.") == 0);
        assert(strcmp(msconnector_http_status_reason_phrase(403), "Forbidden") == 0);
        assert(strcmp(msconnector_http_status_default_message(403), "Request blocked") == 0);
        assert(!msconnector_http_status_is_block_response(200));
        assert(strcmp(msconnector_http_status_reason_phrase(302), "Found") == 0);
        assert(strcmp(msconnector_http_status_default_message(302), "Redirect response") == 0);
        assert(!msconnector_http_status_is_error(302));
        assert(!msconnector_http_status_is_block_response(302));
        assert(msconnector_event_write_json_ex(&event, json, sizeof(json), &truncated));
        assert(!truncated);
        assert(strstr(json, "\"message_id\":\"MSCONN_EVENT_PHASE4_HARD_ABORT_AFTER_200\"") != 0);
        assert(strstr(json, "Response already started with HTTP 200; Phase 4 requested a block; connection was aborted.") != 0);
        assert(strstr(json, "\"http_status\":403") != 0);
        assert(strstr(json, "\"original_http_status\":200") != 0);
        assert(strstr(json, "\"visible_http_status\":200") != 0);
        assert(strstr(json, "\"http_reason_phrase\":\"Forbidden\"") != 0);
        assert(strstr(json, "\"http_default_message\":\"Request blocked\"") != 0);
        assert(strstr(json, "\"requested_action\":\"deny\"") != 0);
        assert(strstr(json, "\"actual_action\":\"abort_connection\"") != 0);
        assert(strstr(json, "\"transport_result\":\"connection_aborted\"") != 0);
        assert(strstr(json, "\"late_intervention\":true") != 0);
        assert(strstr(json, "\"connection_aborted\":true") != 0);
        assert(strstr(json, "body_payload") == 0);
        assert(strstr(json, "\"request_body\":") == 0);
        assert(strstr(json, "\"response_body\":") == 0);
        event.decision.reason = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";
        assert(!msconnector_event_write_json_ex(&event, json, sizeof(json), &truncated));
        assert(truncated);
        assert(json[0] == '\0');
        assert(!msconnector_event_write_json_ex(&event, json, sizeof(json), 0));
        assert(!msconnector_event_write_json_ex(&event, small_json, sizeof(small_json), &truncated));
        assert(truncated);
        assert(small_json[sizeof(small_json) - 1U] == '\0' || strlen(small_json) < sizeof(small_json));
    }
    {
        msconnector_event event;
        char line[4096];
        int truncated = 0;
        fill_phase4_abort_event(&event, "common", "tx-jsonl", "1", "jsonl");
        assert(msconnector_event_write_jsonl_line(&event, line, sizeof(line), &truncated));
        assert(!truncated);
        assert(line[strlen(line) - 1U] == '\n');
        assert(strstr(line, "request_body") == 0);
        assert(!msconnector_event_write_jsonl_line(&event, line, 16, &truncated));
        assert(truncated);
    }

    {
        enum msconnector_bool_option bool_value;
        enum msconnector_phase4_mode mode_value;
        size_t parsed_size = 0;
        int parsed_status = 0;
        assert(msconnector_parse_bool("ON", &bool_value) && bool_value == MSCONNECTOR_BOOL_ON);
        assert(msconnector_parse_bool("no", &bool_value) && bool_value == MSCONNECTOR_BOOL_OFF);
        assert(!msconnector_parse_bool("on garbage", &bool_value));
        assert(msconnector_parse_phase4_mode("strict", &mode_value) && mode_value == MSCONNECTOR_PHASE4_MODE_STRICT);
        assert(!msconnector_parse_phase4_mode("unsafe", &mode_value));
        assert(msconnector_parse_size("128", &parsed_size) && parsed_size == 128U);
        assert(!msconnector_parse_size("0", &parsed_size));
        assert(msconnector_parse_nonnegative_size("0", &parsed_size) && parsed_size == 0U);
        assert(msconnector_parse_nonnegative_size("128", &parsed_size) && parsed_size == 128U);
        assert(!msconnector_parse_nonnegative_size("-1", &parsed_size));
        assert(!msconnector_parse_size("1.5", &parsed_size));
        assert(msconnector_parse_http_status("403", &parsed_status) && parsed_status == 403);
        assert(!msconnector_parse_http_status("99", &parsed_status));
        assert(!msconnector_parse_http_status("600", &parsed_status));
    }
    {
        msconnector_request request;
        msconnector_response response;
        msconnector_header headers[] = {{"Content-Type", 12, "application/json", 16}, {"Content-Length", 14, "123", 3}};
        msconnector_request_init(&request);
        assert(!msconnector_request_validate(&request));
        request.method = "GET"; request.uri = "/"; request.headers = headers; request.header_count = 2;
        assert(msconnector_request_validate(&request));
        {
            const msconnector_header invalid_space_name[] = {{"bad name", 8U, "x", 1U}};
            const msconnector_header invalid_colon_name[] = {{"bad:name", 8U, "x", 1U}};
            const msconnector_header invalid_value[] = {{"X-Test", 6U, NULL, 1U}};
            const msconnector_header empty_value[] = {{"X-Empty", 7U, NULL, 0U}};

            request.headers = invalid_space_name;
            request.header_count = 1;
            assert(!msconnector_request_validate(&request));
            request.headers = invalid_colon_name;
            assert(!msconnector_request_validate(&request));
            request.headers = invalid_value;
            assert(!msconnector_request_validate(&request));
            request.headers = empty_value;
            assert(msconnector_request_validate(&request));
            request.headers = headers;
            request.header_count = 2;
        }
        request.headers = 0; request.header_count = 1;
        assert(!msconnector_request_validate(&request));
        msconnector_response_init(&response);
        assert(msconnector_response_validate(&response));
        response.status = 200; response.headers = headers; response.header_count = 2;
        assert(msconnector_response_validate(&response));
        response.status = 99;
        assert(!msconnector_response_validate(&response));
    }
    {
        msconnector_test_result json_result;
        char json[1024];
        int truncated = 0;
        msconnector_test_result_init(&json_result);
        json_result.connector = "common"; json_result.case_name = "json"; json_result.status = MSCONNECTOR_STATUS_OK; json_result.expected_http_status = 200; json_result.actual_http_status = 200; json_result.reason = "escaped \"reason\"";
        assert(msconnector_test_result_write_json(&json_result, json, sizeof(json), &truncated));
        assert(!truncated);
        assert(strstr(json, "\"case\"") != 0);
        assert(!msconnector_test_result_write_json(&json_result, json, 8, &truncated));
        assert(truncated);
    }
    {
        char out[128];
        int truncated = 0;
        assert(msconnector_rule_id_validate("123"));
        assert(msconnector_rule_id_extract_from_message(
            "matched id \"1\" [id \"2\"] [file \"rules.conf\"] [line \"1\"] "
            "[id \"123\"] [rev \"\"] [msg \"test\"] [data \"test\"] "
            "[severity \"0\"] [ver \"\"] [maturity \"0\"] [accuracy \"0\"] "
            "[hostname \"localhost\"] [uri \"/\"] [unique_id \"tx\"] [ref \"\"]",
            out, sizeof(out)) == 1);
        assert(strcmp(out, "123") == 0);
        assert(msconnector_rule_id_extract_from_message("[id \"1\"]", out, sizeof(out)) == 0);
        assert(out[0] == '\0');
        assert(msconnector_rule_id_extract_from_message("no id", out, sizeof(out)) == 0);
        assert(!msconnector_rule_id_validate("bad\nid"));
        assert(msconnector_sanitize_log_message("a\r\nb", 4, out, sizeof(out), &truncated) == 4U);
        assert(strcmp(out, "a  b") == 0);
    }

    return 0;
}
EOF

"$CC_BIN" $MSCONNECTOR_CFLAGS \
    -I "$REPO_ROOT/common/include" \
    -I "$FRAMEWORK_COMMON/include" \
    "$SMOKE_C" \
    "$REPO_ROOT"/common/src/*.c \
    "$FRAMEWORK_COMMON/src/test_result.c" \
    "$FRAMEWORK_COMMON/src/test_result_json.c" \
    -o "$SMOKE_BIN"

"$SMOKE_BIN"

"$CC_BIN" $MSCONNECTOR_CFLAGS \
    -I "$REPO_ROOT/common/include" \
    "$TEST_ROOT/connector_suite/modsecurity_connector_tests/intervention_normalization_test.c" \
    "$REPO_ROOT/common/src/intervention.c" \
    "$REPO_ROOT/common/src/block_statuses.c" \
    "$REPO_ROOT/common/src/http_status.c" \
    -o "$INTERVENTION_NORMALIZATION_BIN"
"$INTERVENTION_NORMALIZATION_BIN"

. "$TEST_ROOT/connector_suite/modsecurity_connector_ci/runtime/common/common-harness.sh"
msconnector_harness_require_under_root /tmp/run /tmp/run/logs/result.json
! msconnector_harness_require_under_root /tmp/run /tmp/run/../outside/file
! msconnector_harness_require_under_root /tmp/run /tmp/run\..\outside\file
msconnector_harness_require_relative_artifact logs/result.json
msconnector_harness_require_relative_artifact folder..name/file
! msconnector_harness_require_relative_artifact ..
! msconnector_harness_require_relative_artifact logs/..
! msconnector_harness_require_relative_artifact logs\..\secret

echo "common_helper_smoke: pass output=$OUT_DIR"
