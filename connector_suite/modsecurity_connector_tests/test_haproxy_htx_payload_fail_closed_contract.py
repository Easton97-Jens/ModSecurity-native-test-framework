"""Regression contract for native HAProxy HTX payload-failure handling."""

from __future__ import annotations
from modsecurity_test_framework.connector_context import connector_root, source_path

import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest
from modsecurity_connector_tests.c_source_contract import function_definition, holds_responses


ROOT = connector_root()
SOURCE = (source_path('connectors/haproxy/htx-overlay/haproxy_modsecurity_htx_filter.c', root=ROOT)).read_text(
    encoding="utf-8",
)


RESPONSE_PAYLOAD_FIXTURE = r'''
#include "haproxy_modsecurity_binding.h"
#include <assert.h>
#include <string.h>
#include <sys/resource.h>
struct stream { int unused; };
struct http_msg { int unused; };
struct haproxy_modsecurity_htx_filter_context {
 haproxy_modsecurity_transaction *transaction;
 struct { int disabled; haproxy_modsecurity_decision error; } lifecycle;
 struct { int headers_seen, headers_committed, body_started; } response;
};
struct filter { struct haproxy_modsecurity_htx_filter_context *ctx; };
static int append_result, native_limit, appended, aborted;
static const char *stage;
static int haproxy_modsecurity_htx_append_response_payload(struct filter *filter,
  const struct http_msg *msg, unsigned int offset, unsigned int len) {
 assert(msg && offset == 2 && len == 7);
 ++appended;
 if (native_limit) {
  filter->ctx->lifecycle.error.phase = 4;
  filter->ctx->lifecycle.error.body_limit = 1;
  filter->ctx->lifecycle.error.error_class = MSCONNECTOR_TRANSACTION_ERROR_BODY_LIMIT;
 }
 return append_result;
}
__attribute__((unused)) static void haproxy_modsecurity_htx_fail_closed_postcommit(struct stream *s,
  struct haproxy_modsecurity_htx_filter_context *ctx, const char *why) {
 assert(s && ctx);
 ++aborted;
 stage = why;
}
/* ACTUAL CALLBACK */
int main(void) {
 struct rlimit no_core = {0, 0};
 assert(setrlimit(RLIMIT_CORE, &no_core) == 0);
 for (int scenario = 0; scenario < 6; ++scenario) {
  struct haproxy_modsecurity_htx_filter_context ctx = {0};
  struct filter filter = {&ctx};
  struct stream stream = {0};
  struct http_msg msg = {0};
  ctx.transaction = scenario == 3 ? NULL : (void *)1;
  ctx.response.headers_seen = scenario != 4;
  ctx.lifecycle.disabled = scenario == 5;
  append_result = scenario == 1 || scenario == 2 ? -1 : 0;
  native_limit = scenario == 2;
  appended = aborted = 0;
  stage = NULL;
  int result = haproxy_modsecurity_htx_filter_response_payload(&stream, &filter, &msg, 2, 7);
  if (scenario == 0) {
   assert(result == 7 && appended == 1 && aborted == 0);
   assert(ctx.response.headers_committed && ctx.response.body_started);
   continue;
  }
  /* No failure forwards or commits a byte of this chunk. */
  assert(result == -1);
  assert(!ctx.response.headers_committed && !ctx.response.body_started);
  assert(appended == (scenario <= 2));
  assert(aborted == (scenario != 5));
  if (scenario != 5)
   assert(strcmp(stage, scenario == 2 ? "native response body failure" : "response body") == 0);
 }
 return 0;
}
'''


class HAProxyHTXPayloadFailClosedContractTest(unittest.TestCase):
    def test_request_append_failure_closes_the_affected_stream_before_forwarding(self) -> None:
        request_branch = SOURCE.split(
            "static int haproxy_modsecurity_htx_filter_request_payload(", 1
        )[1].split("static int haproxy_modsecurity_htx_filter_response_payload(", 1)[0]
        precommit = function_definition(SOURCE, "haproxy_modsecurity_htx_fail_closed_precommit")

        self.assertIn("haproxy_modsecurity_htx_append_request_payload", request_branch)
        self.assertIn(
            'haproxy_modsecurity_htx_fail_closed_request_phase(s, ctx, "request body");',
            request_branch,
        )
        self.assertIn("return (int)len;", request_branch)
        self.assertIn("haproxy_modsecurity_htx_abort_context(ctx);", precommit)
        # An internal failure answers 500 on every connector; a Parent without
        # the response hold still answers 503 on HAProxy.
        self.assertIn(f"int status = {500 if holds_responses(ROOT) else 503};", precommit)
        self.assertIn("s->txn->status = (short)status;", precommit)
        self.assertIn("http_reply_and_close(s, (short)status, http_error_message(s));", precommit)

    def test_response_append_failure_stops_only_affected_stream(self) -> None:
        postcommit = SOURCE.split(
            "static void haproxy_modsecurity_htx_fail_closed_postcommit(", 1
        )[1].split(
            "static void haproxy_modsecurity_htx_fail_closed_request_phase(", 1
        )[0]

        self.assertIn("haproxy_modsecurity_htx_abort_context(ctx);", postcommit)
        self.assertIn("haproxy_modsecurity_htx_abort_response_stream(s);", postcommit)
        abort = SOURCE.split(
            "static void haproxy_modsecurity_htx_abort_response_stream(", 1
        )[1].split("static void haproxy_modsecurity_htx_fail_closed_postcommit(", 1)[0]
        self.assertIn("channel_htx_erase(&s->res, htxbuf(&s->res.buf));", abort)
        self.assertIn("stream_abort(s);", abort)
        self.assertIn("sc_abort(s->scf);", abort)
        self.assertIn("sc_shutdown(s->scf);", abort)
        self.assertIn("stream_shutdown(s, SF_ERR_KILLED);", abort)
        # Buffered response bytes are dropped before the stream is closed.
        self.assertLess(abort.index("channel_htx_erase("), abort.index("stream_abort(s);"))
        self.assertLess(abort.index("stream_abort(s);"), abort.index("stream_shutdown("))

    def run_response_callback(self, callback: str) -> int:
        with tempfile.TemporaryDirectory(prefix="htx-response-payload-") as temporary:
            directory = Path(temporary)
            fixture = directory / "fixture.c"
            fixture.write_text(
                RESPONSE_PAYLOAD_FIXTURE.replace("/* ACTUAL CALLBACK */", callback), encoding="utf-8"
            )
            binary = directory / "fixture"
            built = subprocess.run(
                [
                    *shlex.split(os.environ.get("CC", "cc")),
                    "-std=c17", "-Wall", "-Wextra", "-Werror",
                    "-I", str(ROOT / "common/include"),
                    "-I", str(ROOT / "connectors/haproxy/src"),
                    str(fixture), "-o", str(binary),
                ],
                capture_output=True, text=True, timeout=30, check=False,
            )
            self.assertEqual(built.returncode, 0, built.stderr)
            return subprocess.run(
                [str(binary)], cwd=directory, capture_output=True, timeout=5, check=False
            ).returncode

    def test_response_callback_aborts_every_append_failure_before_forwarding(self) -> None:
        callback = function_definition(SOURCE, "haproxy_modsecurity_htx_filter_response_payload")
        self.assertEqual(self.run_response_callback(callback), 0)
        abort = "        haproxy_modsecurity_htx_fail_closed_postcommit(s, ctx, failure_stage);\n"
        for name, fragment, replacement in (
            ("missing abort", abort, "        (void)s; (void)failure_stage;\n"),
            ("forwarded failure", abort + "        return -1;", abort + "        return (int)len;"),
            ("missing headers", "|| !ctx->response.headers_seen ||", "||"),
        ):
            with self.subTest(negative_control=name):
                self.assertEqual(callback.count(fragment), 1)
                self.assertNotEqual(
                    self.run_response_callback(callback.replace(fragment, replacement)), 0
                )



# Parent default discovery uses the one admitted active-case inventory.
if __import__("os").environ.get("ON_DEMAND_TESTS") != "1":
    def load_tests(loader, standard_tests, pattern):
        from modsecurity_connector_ci.lib.active_test_inventory import module_load_tests
        return module_load_tests(loader, standard_tests, pattern)

if __name__ == "__main__":
    unittest.main()
