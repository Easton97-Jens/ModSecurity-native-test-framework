"""Loopback HTTP/2 witness for a rule match after the response has started.

The client acknowledges the first part of the response before the backend
sends the marker, so the response is committed when the rule matches. Strict
and Off must end that stream only, with RST_STREAM. Safe must deliver the
whole body. In every mode a known in-flight neighbour stream and a follow-up
have to finish on the same connection.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import socket
import threading
import time

PREFIX = b"first part of the response;"
MARKER = b"MSC_LATE_P4_RULE_MARKER"
ORDINARY = b"healthy original response"


def frame(kind, flags, stream, payload=b""):
    return (len(payload).to_bytes(3, "big") + bytes((kind, flags))
            + stream.to_bytes(4, "big") + payload)


def headers(stream, path):
    target, authority = path.encode("ascii"), b"127.0.0.1"
    if len(target) >= 127:
        raise ValueError("test path exceeds the literal HPACK length")
    block = b"\x82\x86\x04" + bytes((len(target),)) + target
    block += b"\x01" + bytes((len(authority),)) + authority
    return frame(1, 5, stream, block)


def read_exact(client, count, *, allow_boundary_close=False):
    data = b""
    while len(data) < count:
        try:
            part = client.recv(count - len(data))
        except ConnectionResetError as error:
            if data or not allow_boundary_close:
                raise ValueError("reset inside an HTTP/2 frame") from error
            raise
        if not part:
            if data or not allow_boundary_close:
                raise ValueError("EOF inside an HTTP/2 frame")
            raise EOFError("physical connection closed at a frame boundary")
        data += part
    return data


def read_frame(client):
    head = read_exact(client, 9, allow_boundary_close=True)
    size = int.from_bytes(head[:3], "big")
    if size > 65536:
        raise ValueError("oversized HTTP/2 test frame")
    kind, flags = head[3], head[4]
    stream = int.from_bytes(head[5:], "big") & 0x7fffffff
    payload = read_exact(client, size)
    if kind == 4 and not flags & 1:
        client.sendall(frame(4, 1, 0))
    if kind == 6 and not flags & 1:
        client.sendall(frame(6, 1, 0, payload))
    if kind == 0 and flags & 8:
        if not payload or payload[0] >= len(payload):
            raise ValueError("invalid padded DATA frame")
        padding = payload[0]
        payload = payload[1:len(payload) - padding] if padding else payload[1:]
    return kind, flags, stream, payload


@dataclass
class Gates:
    """Events that order the client and the backend."""

    neighbour_seen: threading.Event = field(default_factory=threading.Event)
    release_neighbour: threading.Event = field(default_factory=threading.Event)
    prefix_seen: threading.Event = field(default_factory=threading.Event)

    def reset(self):
        for event in (self.neighbour_seen, self.release_neighbour, self.prefix_seen):
            event.clear()

    def release(self):
        self.release_neighbour.set()
        self.prefix_seen.set()


def check(port, mode, gates):
    if mode not in ("safe", "strict", "off"):
        raise ValueError("neighbour witness requires Safe, Strict or Off")
    gates.reset()
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=4) as client:
            client.sendall(b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n" + frame(4, 0, 0)
                           + headers(1, "/wait"))
            if not gates.neighbour_seen.wait(4):
                raise AssertionError("H2 neighbour did not reach backend")
            client.sendall(headers(3, "/deny"))
            data, ended, reset = {1: b"", 3: b"", 5: b""}, set(), set()
            follow_sent = False
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                try:
                    kind, flags, stream, payload = read_frame(client)
                except (EOFError, ConnectionResetError) as error:
                    raise AssertionError("the physical connection did not survive") from error
                if kind == 0:
                    data[stream] = data.get(stream, b"") + payload
                if kind == 3:
                    reset.add(stream)
                if kind in (0, 1) and flags & 1:
                    ended.add(stream)
                if data[3] == PREFIX:
                    gates.prefix_seen.set()
                if not follow_sent and 3 in ended | reset:
                    check_denied_stream(mode, data[3], 3 in ended, 3 in reset)
                    if 1 in ended | reset:
                        raise AssertionError("the in-flight neighbour finished early")
                    gates.release_neighbour.set()
                    client.sendall(headers(5, "/allow"))
                    follow_sent = True
                if follow_sent and {1, 5} <= ended | reset:
                    break
            if (not follow_sent or not {1, 5} <= ended or {1, 5} & reset
                    or data[1] != ORDINARY or data[5] != ORDINARY):
                raise AssertionError("neighbour or follow-up did not finish on the physical connection")
            return {"case": "h2-neighbour-" + mode, "stream_reset": 3 in reset,
                    "deny_original_bytes": len(data[3]), "pass": True}
    finally:
        gates.release()


def check_denied_stream(mode, body, ended, reset):
    """Safe delivers the whole body; Strict and Off reset after the prefix."""
    if mode == "safe":
        if not ended or body != PREFIX + MARKER:
            raise AssertionError("Safe did not deliver the original response")
    elif ended or not reset or body != PREFIX:
        raise AssertionError("the committed stream was not cut off after the first part")
