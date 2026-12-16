"""Tiny OSC-over-UDP client for a headless Sonic Pi 3.x server (stdlib only).

The Sonic Pi GUI talks to its Ruby server with plain OSC on 127.0.0.1:4557; the first argument of
every command is a GUI id (any int). This module sends the same messages, so a script can run code
and record the output without the Qt GUI.
"""
import socket
import struct


def _pad(b: bytes) -> bytes:
    return b + b"\0" * (4 - len(b) % 4)


def message(address: str, *args) -> bytes:
    tags, payload = ",", b""
    for a in args:
        if isinstance(a, int):
            tags += "i"
            payload += struct.pack(">i", a)
        elif isinstance(a, float):
            tags += "f"
            payload += struct.pack(">f", a)
        else:
            tags += "s"
            payload += _pad(str(a).encode("utf-8"))
    return _pad(address.encode()) + _pad(tags.encode()) + payload


def send(address: str, *args, port: int = 4557, host: str = "127.0.0.1") -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.sendto(message(address, *args), (host, port))


GUI_ID = 42


def run_code(code: str, **kw) -> None:
    send("/run-code", GUI_ID, code, **kw)


def stop_all(**kw) -> None:
    send("/stop-all-jobs", GUI_ID, **kw)


def start_recording(**kw) -> None:
    send("/start-recording", GUI_ID, **kw)


def stop_recording(**kw) -> None:
    send("/stop-recording", GUI_ID, **kw)


def save_recording(path: str, **kw) -> None:
    send("/save-recording", GUI_ID, path, **kw)
