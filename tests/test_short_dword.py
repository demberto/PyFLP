from __future__ import annotations

import pathlib
import struct

import pyflp
from pyflp._events import SHORT_DWORD_IDS
from pyflp.project import ProjectID

# A minimal FL 2024+ style stream: the version string, then ID 172 with a
# 3-byte payload, then an event whose value is only readable if 172 consumed
# exactly 3 bytes. Read as a DWORD, 172 swallows the next event's ID and every
# event after it is garbage.
SHORT_ID = SHORT_DWORD_IDS[0]


def _flp(events: bytes) -> bytes:
    header = struct.pack("<4sIHHH", b"FLhd", 6, 0, 1, 96)
    return header + struct.pack("<4sI", b"FLdt", len(events)) + events


def _version_event(version: bytes = b"24.1.1.4285\0") -> bytes:
    return bytes([ProjectID.FLVersion]) + bytes([len(version)]) + version


def test_short_dword_event_consumes_three_bytes(tmp_path: pathlib.Path):
    events = _version_event()
    events += bytes([SHORT_ID]) + b"\x01\x01\x00"
    events += bytes([ProjectID.Tempo]) + struct.pack("<I", 140000)

    flp = tmp_path / "short-dword.flp"
    flp.write_bytes(_flp(events))

    project = pyflp.parse(flp)
    assert project.tempo == 140.0  # only correct if 172 consumed 3 bytes


def test_short_dword_event_round_trips(tmp_path: pathlib.Path):
    events = _version_event()
    events += bytes([SHORT_ID]) + b"\x01\x01\x00"
    events += bytes([ProjectID.Tempo]) + struct.pack("<I", 140000)

    src = tmp_path / "short-dword.flp"
    src.write_bytes(_flp(events))

    project = pyflp.parse(src)

    # The event is unknown, so it must be re-emitted byte for byte.
    assert b"".join(bytes(event) for event in project.events) == events
