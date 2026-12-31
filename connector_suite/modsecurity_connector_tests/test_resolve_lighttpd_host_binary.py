from __future__ import annotations
from modsecurity_test_framework.connector_context import connector_root, source_path, load_source, test_root
from modsecurity_test_framework.workflow_sources import read_composite_action_source

import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest

import yaml


ROOT = connector_root()
resolver = load_source(source_path('ci/runtime/lifecycle/resolve-lighttpd-host-binary.py', root=ROOT))


class ResolveLighttpdHostBinaryTest(unittest.TestCase):
    def test_legacy_minimal_runtime_explicitly_allows_private_lighttpd_provisioning(self) -> None:
        # The Framework owns the job contract and its steps; the native Connector
        # repository does not call this diagnostics action at present.
        entrypoints = json.loads(
            (test_root() / "connector_suite/config/workflow-entrypoints.json").read_text(
                encoding="utf-8"
            )
        )["entrypoints"]
        selected = [item for item in entrypoints if item["job"] == "open-connectors-smoke"]
        self.assertEqual(len(selected), 1)
        job_environment = selected[0]["original_job_contract"]["env"]
        self.assertEqual(job_environment["ALLOW_RUNTIME_DOWNLOADS"], "1")
        self.assertNotIn("ALLOW_RUNTIME_BUILDS", job_environment)
        action = yaml.safe_load(read_composite_action_source(test_root(), selected[0]["action"]))
        steps = {step["name"]: step for step in action["runs"]["steps"]}
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name)
            capture = directory / "make-env.txt"
            fake_make = directory / "make"
            fake_make.write_text(
                "#!/bin/sh\n"
                'printf "%s|%s|%s\\n" "${ALLOW_RUNTIME_DOWNLOADS:-0}" '
                '"${ALLOW_RUNTIME_BUILDS:-0}" "$*" > "$MAKE_ENV_CAPTURE"\n',
                encoding="utf-8",
            )
            fake_make.chmod(0o700)
            environment = dict(os.environ)
            environment.pop("ALLOW_RUNTIME_BUILDS", None)
            environment.update(job_environment)
            environment["PATH"] = str(directory) + os.pathsep + os.defpath
            environment["MAKE_ENV_CAPTURE"] = str(capture)
            for step_name, expected in (
                ("Native connector build diagnostics", "1|0|build-remaining-connectors"),
                ("Native request-free host start diagnostics", "1|0|start-smoke-remaining-connectors"),
                ("Native minimal runtime diagnostics", "1|1|runtime-smoke-remaining-connectors"),
            ):
                with self.subTest(step=step_name):
                    subprocess.run(
                        ["/bin/sh", "-c", steps[step_name]["run"]],
                        env=environment,
                        check=True,
                        capture_output=True,
                        timeout=10,
                    )
                    self.assertEqual(capture.read_text().strip(), expected)

    def executable(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IXUSR)
        return path

    def test_accepts_regular_executable_below_current_build_root(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            build_root = Path(name) / "build"
            binary = self.executable(build_root / "lighttpd-connector/bin/lighttpd")
            self.assertEqual(
                resolver.resolve_lighttpd_host_binary(build_root), binary
            )

    def test_rejects_missing_staged_binary_or_relative_build_root(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            build_root = Path(name) / "build"
            build_root.mkdir()
            with self.assertRaises(ValueError):
                resolver.resolve_lighttpd_host_binary(build_root)
            with self.assertRaises(ValueError):
                resolver.resolve_lighttpd_host_binary(Path("relative-build-root"))

    def test_does_not_accept_an_arbitrary_in_tree_executable(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            build_root = Path(name) / "build"
            self.executable(build_root / "other-tool")
            with self.assertRaises(ValueError):
                resolver.resolve_lighttpd_host_binary(build_root)

    def test_rejects_symlink_directory_and_non_executable_staged_path(self) -> None:
        for kind in ("symlink", "directory", "non_executable"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as name:
                build_root = Path(name) / "build"
                expected = build_root / "lighttpd-connector/bin/lighttpd"
                expected.parent.mkdir(parents=True)
                if kind == "symlink":
                    expected.symlink_to(self.executable(build_root / "real-lighttpd"))
                elif kind == "directory":
                    expected.mkdir()
                else:
                    expected.write_text("data\n", encoding="utf-8")
                with self.assertRaises(ValueError):
                    resolver.resolve_lighttpd_host_binary(build_root)

    def test_runner_uses_only_the_fixed_staged_path_for_generic_lighttpd(self) -> None:
        runner = (source_path('ci/runtime/lifecycle/run-no-crs-baseline.sh', root=ROOT)).read_text(
            encoding="utf-8"
        )
        # The runner starts the patched host, so its version inventory must name
        # exactly that run-owned binary and never an inherited or cached one.
        self.assertNotIn("LIGHTTPD_BIN}", runner)
        self.assertNotIn("$LIGHTTPD_BIN", runner)
        self.assertEqual(runner.count("HOST_RUNTIME_ROOT=$CONNECTOR_RUN_ROOT/host-runtime\n"), 1)
        self.assertIn('LIGHTTPD_PATCHED_ROOT="$HOST_RUNTIME_ROOT/lighttpd-patched" \\\n', runner)
        start = 'case "$connector" in\n    apache) host_binary='
        end = '[ -n "$host_version" ] || host_version=unknown\n'
        self.assertEqual((runner.count(start), runner.count(end)), (1, 1))
        inventory = start + runner.split(start, 1)[1].split(end, 1)[0] + end
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            staged = root / "run/host-runtime/lighttpd-patched/stage/bin/lighttpd"
            decoys = [
                root / "inherited/lighttpd",
                root / "cache/lighttpd/bin/lighttpd",
                root / "build/lighttpd-connector/bin/lighttpd",
                root / "path/lighttpd",
            ]
            for path in decoys:
                self.executable(path).write_text("#!/bin/sh\necho decoy\n", encoding="utf-8")

            def observed() -> list[str]:
                return subprocess.run(
                    ["/bin/sh", "-euc", inventory
                     + 'printf "%s\\n%s\\n" "$host_binary" "$host_version"\n'],
                    env={
                        "PATH": f"{root / 'path'}:/usr/bin:/bin",
                        "connector": "lighttpd",
                        "host_version": "",
                        "BUILD_ROOT": str(root / "build"),
                        "HOST_RUNTIME_ROOT": str(root / "run/host-runtime"),
                        "CONNECTOR_COMPONENT_CACHE": str(root / "cache"),
                        "LIGHTTPD_BIN": str(decoys[0]),
                        "FIRST_NONEMPTY_OUTPUT_LINE_SED_SCRIPT": "/./{p;q;}",
                    },
                    check=True, capture_output=True, text=True, timeout=10,
                ).stdout.splitlines()

            # Without the staged host the version stays unknown: no fallback.
            self.assertEqual(observed(), [str(staged), "unknown"])
            self.executable(staged).write_text(
                "#!/bin/sh\necho staged-host\n", encoding="utf-8"
            )
            self.assertEqual(observed(), [str(staged), "staged-host"])



# Parent default discovery uses the one admitted active-case inventory.
if __import__("os").environ.get("ON_DEMAND_TESTS") != "1":
    def load_tests(loader, standard_tests, pattern):
        from modsecurity_connector_ci.lib.active_test_inventory import module_load_tests
        return module_load_tests(loader, standard_tests, pattern)

if __name__ == "__main__":
    unittest.main()
