"""Security contracts for HAProxy in the with-CRS/no-MRTS evidence workflow.

HAProxy left this workflow when it was limited to the qualified native
connectors (Framework PR #306).  The former boundary, projection, verification
and upload steps no longer exist, so these tests prove that HAProxy is refused
and that the remaining privileged step keeps the same privilege boundary.
"""

from __future__ import annotations
from modsecurity_test_framework.connector_context import connector_root, source_path

import argparse
import hashlib
from pathlib import Path
import re
import runpy
import subprocess
import tempfile
import textwrap
import unittest
from modsecurity_test_framework.workflow_sources import read_connector_workflow


ROOT = connector_root()
WORKFLOW = source_path('.github/workflows/test-connectors-with-crs-no-mrts.yml', root=ROOT)
UPLOAD_PIN = "actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2"


class HaproxyEvidenceWorkflowContractTests(unittest.TestCase):
    @staticmethod
    def source() -> str:
        return read_connector_workflow(WORKFLOW)

    @classmethod
    def step_script(cls, name: str) -> str:
        """Return the literal Bash body of one connector-mode step."""

        job = cls.source().split("  aggregate-with-crs-no-mrts:\n", 1)[0]
        marker = f"      - name: {name}\n"
        if job.count(marker) != 1:
            raise AssertionError(f"connector-mode does not own exactly one step: {name}")
        step = job.split(marker, 1)[1].split("\n      - name: ", 1)[0]
        return textwrap.dedent(step.split("        run: |\n", 1)[1])

    def run_step(self, script: str, connector: str, **environment: str) -> tuple[int, str, str]:
        with tempfile.TemporaryDirectory(prefix="haproxy-crs-admission-") as temporary:
            root = Path(temporary)
            commands = root / "bin"
            commands.mkdir()
            python = commands / "python3"
            python.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$PYTHON_CALLS"\n', encoding="utf-8")
            python.chmod(0o755)
            calls = root / "python-calls"
            calls.touch()
            completed = subprocess.run(
                ["/bin/bash", "-e", "-c", script],
                cwd=root,
                env={
                    "PATH": f"{commands}:/usr/bin:/bin",
                    "PYTHON_CALLS": str(calls),
                    "CONNECTOR": connector,
                    "CRS": "with-crs",
                    "MRTS": "no-mrts",
                    "VERIFIED_RUN_ROOT": str(root),
                    "CRS_RUNTIME_RUN_ID": f"crs-1-1-{connector}",
                    "GITHUB_RUN_ID": "1",
                    "GITHUB_RUN_ATTEMPT": "1",
                    **environment,
                },
                check=False,
                capture_output=True,
                text=True,
            )
            return completed.returncode, completed.stderr, calls.read_text(encoding="utf-8")

    def test_matrix_and_uploads_never_claim_unqualified_haproxy_evidence(self) -> None:
        source = self.source()
        job = source.split("  aggregate-with-crs-no-mrts:\n", 1)[0]
        self.assertEqual(
            re.findall(r"^          - connector: ([a-z]+)$", job, re.MULTILINE),
            ["apache", "lighttpd"],
        )
        uploads = [
            step for step in job.split("\n      - name: ")[1:]
            if "uses: actions/upload-artifact@" in step
        ]
        self.assertEqual(len(uploads), 4)
        for upload in uploads:
            with self.subTest(upload=upload.splitlines()[0]):
                self.assertIn(UPLOAD_PIN, upload)
                self.assertRegex(
                    upload,
                    r"\n        if: always\(\) && matrix\.connector == '(?:apache|lighttpd)' && ",
                )
                self.assertNotIn("continue-on-error:", upload)
        # A HAProxy producer or selector must not return without its own
        # qualification and the matching privilege-separation contracts.
        for step in job.split("\n      - name: ")[1:]:
            self.assertNotIn("haproxy", step.lower(), step.splitlines()[0])

    def test_cell_and_runtime_steps_reject_haproxy_before_starting_a_runtime(self) -> None:
        cell = self.step_script("Verify exact real-runtime cell")
        runtime = self.step_script("Run selected real with-CRS no-MRTS runtime")
        for connector in ("apache", "lighttpd"):
            with self.subTest(connector=connector):
                self.assertEqual(self.run_step(cell, connector)[0], 0)
                status, stderr, calls = self.run_step(runtime, connector)
                self.assertEqual(status, 0, stderr)
                self.assertEqual(len(calls.splitlines()), 1)
                self.assertTrue(calls.endswith(f"--group runtime-crs-{connector}\n"), calls)
        for name, script in (("cell", cell), ("runtime", runtime)):
            with self.subTest(step=name):
                status, stderr, calls = self.run_step(script, "haproxy")
                self.assertEqual(status, 2, stderr)
                self.assertIn("haproxy", stderr)
                self.assertEqual(calls, "")
        self.assertEqual(self.run_step(cell, "apache", CRS="no-crs")[0], 2)

    def test_profile_tool_keeps_haproxy_unqualified(self) -> None:
        profile = runpy.run_path(
            str(source_path("ci/runtime/lifecycle/with-crs-no-mrts-profile.py", root=ROOT))
        )
        self.assertIn("haproxy", profile["UNQUALIFIED_NATIVE_CONNECTORS"])
        # A listed name alone proves nothing: the receipt producer must refuse it.
        for connector, reason in (("haproxy", "no verified host target"), ("other", "outside the qualified")):
            with self.subTest(connector=connector), self.assertRaisesRegex(profile["ProfileError"], reason):
                profile["produce"](argparse.Namespace(connector=connector))

    def test_only_privileged_step_drops_to_the_runner_before_checkout_python(self) -> None:
        overview = self.step_script("Write connector runtime overview")
        self.assertEqual(self.source().count("sudo -n"), 1)
        self.assertEqual(overview.count("/usr/bin/sudo -n /usr/bin/env -i"), 1)
        privileged = overview.split("/usr/bin/sudo -n /usr/bin/env -i", 1)[1]
        root_launch, dropped = privileged.split("-- /usr/bin/env -i", 1)
        for required in (
            "/usr/bin/unshare", "--mount ", "--pid ", "--fork ", "--kill-child=SIGKILL",
            "--mount-proc=/proc", "--propagation private", "/usr/bin/setpriv",
            '--reuid="$summary_uid"', '--regid="$summary_gid"', "--clear-groups",
            "--no-new-privs", "--inh-caps=-all", "--ambient-caps=-all", "--bounding-set=-all",
        ):
            self.assertIn(required, root_launch)
        self.assertNotIn("python", root_launch)
        self.assertNotIn("$GITHUB_WORKSPACE", root_launch)
        self.assertLess(dropped.index("/usr/bin/python3 -I -c"), dropped.index("exec(compile(source"))
        for forbidden in ("GITHUB_ENV", "GITHUB_OUTPUT", "GITHUB_PATH", "GITHUB_STATE", "|| true"):
            self.assertNotIn(forbidden, dropped)

    def test_haproxy_privileged_operations_do_not_resolve_sudo_from_path(self) -> None:
        source = self.source()
        self.assertIn("/usr/bin/sudo -n", source)
        self.assertIsNone(re.search(r"(?<!/usr/bin/)sudo -n", source))

    def test_projector_seals_the_upload_reader_path_without_other_traversal(self) -> None:
        projector = (
            source_path('ci/runtime/lifecycle/project-haproxy-runtime-evidence.py', root=ROOT)
        ).read_text(encoding="utf-8")
        self.assertIn("os.fchmod(descriptor, 0o550)", projector)
        self.assertNotIn("os.fchmod(descriptor, 0o555)", projector)

    def test_immutable_git_blob_verifiers_use_the_git_nul_delimiter(self) -> None:
        source = self.source()
        verifier = (
            'hashlib.sha1(b"blob " + str(len(source)).encode("ascii") + '
            'b"\\0" + source).hexdigest() != blob'
        )
        malformed_verifier = (
            'hashlib.sha1(b"blob " + str(len(source)).encode("ascii") + '
            'b"\\\\0" + source).hexdigest() != blob'
        )
        self.assertEqual(source.count(verifier), 1)
        self.assertNotIn(malformed_verifier, source)

        path = source_path("ci/runtime/lifecycle/summarize-with-crs-no-mrts-workflow.py", root=ROOT)
        blob_source = path.read_bytes()
        blob = subprocess.check_output(
            ["git", "hash-object", "-t", "blob", "--stdin"], cwd=ROOT, input=blob_source
        ).decode().strip()
        git_digest = hashlib.sha1(
            b"blob " + str(len(blob_source)).encode("ascii") + b"\0" + blob_source
        ).hexdigest()
        self.assertEqual(git_digest, blob)


# Parent default discovery uses the one admitted active-case inventory.
if __import__("os").environ.get("ON_DEMAND_TESTS") != "1":
    def load_tests(loader, standard_tests, pattern):
        from modsecurity_connector_ci.lib.active_test_inventory import module_load_tests
        return module_load_tests(loader, standard_tests, pattern)

if __name__ == "__main__":
    unittest.main()
