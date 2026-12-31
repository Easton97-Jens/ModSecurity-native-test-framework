"""Boundary of the root-run NGINX No-CRS smoke."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = (
    ROOT
    / "connector_suite/modsecurity_connector_ci/runtime/lifecycle/run-nginx-no-crs-isolated.sh"
)
ACTION = (
    ROOT
    / ".github/actions/connector-ci/reusable-five-connectors-profile/no-crs/action.yml"
)


class NginxNoCrsIsolatedTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(
            prefix="ModSecurity-conector-nginx-no-crs.", dir="/tmp"
        )
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)

    def run_script(self, verified: Path, evidence: Path):
        return subprocess.run(
            ["/bin/sh", str(SCRIPT)],
            env={
                "PATH": os.environ["PATH"],
                "VERIFIED_RUN_ROOT": str(verified),
                "EVIDENCE_ROOT": str(evidence),
            },
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )

    def test_script_is_posix_shell(self) -> None:
        # The Parent lint parses every lifecycle script with sh.
        for shell in ("/bin/sh", "/bin/bash"):
            result = subprocess.run(
                [shell, "-n", str(SCRIPT)], capture_output=True, text=True, check=False
            )
            self.assertEqual((result.returncode, result.stderr), (0, ""))

    def test_rejects_root_outside_its_namespace(self) -> None:
        root = self.base / "other"
        result = self.run_script(root / "verified", root / "verified/evidence")
        self.assertEqual(result.returncode, 1)
        self.assertIn("outside the NGINX No-CRS /tmp namespace", result.stderr)

    def test_rejects_private_or_unprivileged_root(self) -> None:
        # tempfile creates 0700 and an eight-character suffix; use the exact
        # six-character name shape so only the ownership/mode check can fail.
        with tempfile.TemporaryDirectory(dir="/tmp") as holder:
            link = Path("/tmp/ModSecurity-conector-nginx-no-crs." + os.urandom(3).hex())
            link.symlink_to(holder)
            self.addCleanup(link.unlink)
            result = self.run_script(link / "verified", link / "verified/evidence")
        self.assertEqual(result.returncode, 1)
        self.assertIn("root-owned 0711 directory", result.stderr)

    def test_root_receives_a_closed_environment(self) -> None:
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn('"$SUDO" -n /usr/bin/env -i', source)
        self.assertNotIn("sudo -E", source)
        self.assertNotIn("--preserve-env", source)
        for name in ("GITHUB_ENV", "GITHUB_PATH", "GITHUB_TOKEN", "ACTIONS_"):
            self.assertNotIn(name, source)

    def test_parent_becomes_readable_only_after_the_smoke(self) -> None:
        source = SCRIPT.read_text(encoding="utf-8")
        handover = source.split("return_tree() {", 1)[1].split("\n}\n", 1)[0]
        opened = '/bin/chmod 755 "$root"'
        self.assertEqual(source.count(opened), 1)
        self.assertLess(
            handover.index('/bin/chmod 700 "$verified"'), handover.index(opened)
        )

    def test_only_the_nginx_smoke_uses_root(self) -> None:
        action = ACTION.read_text(encoding="utf-8")
        self.assertEqual(action.count("run-nginx-no-crs-isolated.sh"), 1)
        for line in action.splitlines():
            if "sudo" in line:
                self.assertRegex(line, r"nginx_root|verified_root")


if __name__ == "__main__":
    unittest.main()
