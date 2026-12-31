#!/usr/bin/env python3
"""Check that a running host activates a changed rule without a failed request.

This is the host-neutral driver of the catalog case
``config_reload_under_traffic``. The caller starts the host with a rules file
that lets the marker request pass, and supplies the command that reloads it.
The driver keeps sending allowed requests, replaces the rules file, runs the
reload command and waits until the marker request is denied.

Every request uses a new connection. A host may close an idle keep-alive
connection at a reload, and such a close is not a failed request.

The JSON summary describes one local run. It is not a canonical case record.
"""

from __future__ import annotations

import argparse
from collections import Counter
import http.client
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time


CASE_ID = "config_reload_under_traffic"
MARKER_HEADER = ("X-Modsec-Smoke", "block")
RULE_ID = 1100001
ALLOWED_STATUS = 200
DENIED_STATUS = 403


def request_outcome(
    host: str, port: int, path: str, timeout: float, headers: dict[str, str] | None = None,
) -> int | str:
    """Return the status of a complete response, or the name of the error."""
    connection = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        connection.request("GET", path, headers={"Connection": "close", **(headers or {})})
        response = connection.getresponse()
        response.read()
        return response.status
    except (OSError, http.client.HTTPException) as error:
        return type(error).__name__
    finally:
        connection.close()


class Traffic:
    """Send allowed requests from several threads and count each outcome."""

    def __init__(self, host: str, port: int, path: str, timeout: float, workers: int) -> None:
        self._target = (host, port, path, timeout)
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._outcomes: Counter[int | str] = Counter()
        self._threads = [threading.Thread(target=self._run, daemon=True) for _ in range(workers)]

    def _run(self) -> None:
        while not self._stop.is_set():
            outcome = request_outcome(*self._target)
            with self._lock:
                self._outcomes[outcome] += 1

    def start(self) -> None:
        for thread in self._threads:
            thread.start()

    def stop(self) -> None:
        self._stop.set()
        for thread in self._threads:
            thread.join()

    def outcomes(self) -> Counter[int | str]:
        with self._lock:
            return Counter(self._outcomes)


def replace_file(source: Path, target: Path) -> None:
    """Replace the target at once, so that no reader sees a partial file."""
    descriptor, name = tempfile.mkstemp(prefix=f".{target.name}.", dir=target.parent)
    os.close(descriptor)
    try:
        shutil.copyfile(source, name)
        shutil.copymode(target, name)
        os.replace(name, target)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise


def wait_for_denial(
    host: str, port: int, path: str, timeout: float, limit: float,
) -> tuple[bool, list[int | str]]:
    """Wait for the changed rule and collect outcomes no reload may cause."""
    unexpected: list[int | str] = []
    deadline = time.monotonic() + limit
    while time.monotonic() < deadline:
        outcome = request_outcome(host, port, path, timeout, dict([MARKER_HEADER]))
        if outcome == DENIED_STATUS:
            return True, unexpected
        if outcome != ALLOWED_STATUS:
            unexpected.append(outcome)
        time.sleep(0.02)
    return False, unexpected


def run_case(args: argparse.Namespace) -> dict[str, object]:
    target = (args.host, args.port, args.path, args.timeout)
    failures: list[str] = []
    marker_before = request_outcome(*target, dict([MARKER_HEADER]))
    if marker_before != ALLOWED_STATUS:
        failures.append(f"marker request before the reload returned {marker_before}")

    traffic = Traffic(*target, args.workers)
    reload_exit: int | None = None
    activated = False
    traffic.start()
    try:
        time.sleep(args.settle)
        before = traffic.outcomes()
        replace_file(args.rules_after, args.rules_file)
        try:
            reload_exit = subprocess.run(
                args.reload_command, check=False, stdout=sys.stderr, timeout=args.reload_timeout,
            ).returncode
        except (OSError, subprocess.TimeoutExpired) as error:
            failures.append(f"reload command did not complete: {type(error).__name__}")
        activated, unexpected = wait_for_denial(*target, args.reload_timeout)
        at_activation = traffic.outcomes()
        time.sleep(args.settle)
    finally:
        traffic.stop()
    total = traffic.outcomes()

    if reload_exit:
        failures.append(f"reload command returned {reload_exit}")
    if not activated:
        failures.append("the changed rule did not become active")
    if unexpected:
        failures.append(f"marker requests failed during the reload: {unexpected[:5]}")
    failed = {str(key): count for key, count in total.items() if key != ALLOWED_STATUS}
    if failed:
        failures.append(f"allowed requests failed: {failed}")
    counts = {
        "before_reload": before.total(),
        "during_reload": at_activation.total() - before.total(),
        "after_activation": total.total() - at_activation.total(),
    }
    failures.extend(f"no traffic {name}" for name, count in counts.items() if count == 0)
    return {
        "case_id": CASE_ID,
        "status": "FAIL" if failures else "PASS",
        "rule_id": RULE_ID,
        "marker_status_before": marker_before,
        "marker_denied_after": activated,
        "requests": counts,
        "failed_requests": sum(failed.values()),
        "failures": failures,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--path", default="/")
    parser.add_argument("--rules-file", type=Path, required=True, help="file that the host loads")
    parser.add_argument("--rules-after", type=Path, required=True,
                        help=f"rules with rule {RULE_ID}, copied over the rules file")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--settle", type=float, default=2.0, help="seconds of traffic on each side")
    parser.add_argument("--timeout", type=float, default=5.0, help="seconds for one request")
    parser.add_argument("--reload-timeout", type=float, default=15.0)
    parser.add_argument("reload_command", nargs="+", help="reload command, after --")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    summary = run_case(parse_args(argv))
    print(json.dumps(summary, sort_keys=True))
    return 0 if summary["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
