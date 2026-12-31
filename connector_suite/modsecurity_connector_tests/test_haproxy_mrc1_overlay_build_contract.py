#!/usr/bin/env python3
"""Static contract checks for staging the shared HAProxy HTX MRC1 client."""
from modsecurity_test_framework.connector_context import connector_root, source_path

from pathlib import Path
import re
import runpy
import subprocess
import tempfile
import unittest



ROOT = connector_root()
OVERLAY = source_path('connectors/haproxy/htx-overlay', root=ROOT)
PATCH_CONTEXT_CHECKER = OVERLAY / "verify-makefile-patch-context.py"
HOST_FILES = {"include/haproxy/filters.h", "src/http_ana.c"}


def haproxy_makefile_anchor() -> str:
    lines = ["# preceding line\n"] * 998
    lines.extend(
        (
            "        src/hpack-huff.o src/hpack-enc.o src/ebtree.o src/hash.o\t\\\n",
            "        src/version.o src/ncbmbuf.o\n",
            "\n",
            "ifneq ($(TRACE),)\n",
            "  OBJS += src/calltrace.o\n",
            "endif\n",
        )
    )
    return "".join(lines)


def write_host_anchors(root: Path, *, shifted: str | None = None) -> None:
    """Create the two patched HAProxy host files at their pinned lines."""

    checker = runpy.run_path(str(PATCH_CONTEXT_CHECKER))
    if {relative for relative, _, _ in checker["HOST_ANCHORS"]} != HOST_FILES:
        raise AssertionError("the overlay patches an unreviewed HAProxy host file")
    for relative, line, expected in checker["HOST_ANCHORS"]:
        lines = [f"/* preceding line {number} */" for number in range(1, line)]
        if relative == shifted:
            lines.append("/* shift that would otherwise permit patch offset */")
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join((*lines, *expected, "/* following line */")) + "\n", encoding="utf-8")


class HaproxyMrc1OverlayBuildContractTests(unittest.TestCase):
    def test_overlay_no_longer_stages_the_companion(self) -> None:
        for name in ("build-overlay.sh", "haproxy-makefile.patch",
                     "haproxy_modsecurity_htx_filter.c"):
            text = (OVERLAY / name).read_text(encoding="utf-8").lower()
            self.assertNotIn("response_companion", text, name)
            self.assertNotIn("response-companion", text, name)

    def test_overlay_stages_and_links_the_connector_profile_registry(self) -> None:
        script = (OVERLAY / "build-overlay.sh").read_text(encoding="utf-8")
        patch = (OVERLAY / "haproxy-makefile.patch").read_text(encoding="utf-8")

        self.assertIn('connectors/profile_registry.c', script)
        self.assertIn('connectors/profile_registry.h', script)
        self.assertIn('"$WORKTREE/src/msconnector_profile_registry.c"', script)
        self.assertIn('"$WORKTREE/src/connectors/profile_registry.h"', script)
        self.assertIn('-I$WORKTREE/src/connectors', script)
        self.assertIn('src/msconnector_profile_registry.o', patch)

    def test_makefile_patch_applies_without_offset_or_fuzz(self) -> None:
        patch = OVERLAY / "haproxy-makefile.patch"
        with tempfile.TemporaryDirectory() as directory:
            makefile = Path(directory) / "Makefile"
            makefile.write_text(haproxy_makefile_anchor(), encoding="utf-8")
            write_host_anchors(Path(directory))
            context = subprocess.run(
                ["python3", str(PATCH_CONTEXT_CHECKER), "--makefile", str(makefile)],
                check=False,
                capture_output=True,
                text=True,
            )
            result = subprocess.run(
                [
                    "patch",
                    "--dry-run",
                    "--fuzz=0",
                    "--posix",
                    "-p1",
                    "-i",
                    str(patch),
                ],
                cwd=directory,
                check=False,
                capture_output=True,
                text=True,
            )

        self.assertEqual(context.returncode, 0, context.stdout + context.stderr)
        self.assertEqual(
            result.returncode,
            0,
            result.stdout + result.stderr,
        )
        for forbidden in ("offset", "fuzz"):
            self.assertNotIn(forbidden, result.stdout.lower())
        # Every file that the overlay changes is behind an exact anchor.
        self.assertEqual(
            set(re.findall(r"^\+\+\+ b/(\S+)$", patch.read_text(encoding="utf-8"), re.MULTILINE)),
            HOST_FILES | {"Makefile"},
        )

    def test_context_checker_rejects_missing_or_shifted_host_anchors(self) -> None:
        for relative in sorted(HOST_FILES):
            for missing in (False, True):
                with self.subTest(relative=relative, missing=missing), tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    makefile = root / "Makefile"
                    makefile.write_text(haproxy_makefile_anchor(), encoding="utf-8")
                    write_host_anchors(root, shifted=None if missing else relative)
                    if missing:
                        (root / relative).unlink()
                    result = subprocess.run(
                        ["python3", str(PATCH_CONTEXT_CHECKER), "--makefile", str(makefile)],
                        check=False,
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(relative, result.stderr)

    def test_context_checker_rejects_a_shifted_anchor(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            makefile = Path(directory) / "Makefile"
            makefile.write_text(
                "# shift that would otherwise permit patch offset\n"
                + haproxy_makefile_anchor(),
                encoding="utf-8",
            )
            write_host_anchors(Path(directory))
            result = subprocess.run(
                ["python3", str(PATCH_CONTEXT_CHECKER), "--makefile", str(makefile)],
                check=False,
                capture_output=True,
                text=True,
            )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("refusing offset or fuzzy", result.stderr)



# Parent default discovery uses the one admitted active-case inventory.
if __import__("os").environ.get("ON_DEMAND_TESTS") != "1":
    def load_tests(loader, standard_tests, pattern):
        from modsecurity_connector_ci.lib.active_test_inventory import module_load_tests
        return module_load_tests(loader, standard_tests, pattern)

if __name__ == "__main__":
    unittest.main()
