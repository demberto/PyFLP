from __future__ import annotations

from pyflp._events import EventTree, IndexedEvent, U8Event, U16Event, U32Event
from pyflp.arrangement import Arrangements
from pyflp.pattern import Patterns
from pyflp.timemarker import TimeMarker, TimeMarkerID, TimeMarkerType


def test_arrangement_timemarker_actions(arrangements: Arrangements):
    # The action is the top byte of the position; the markers in the test project
    # sit one bar (384 ticks) apart once it is masked off.
    markers = tuple(tuple(arrangements)[1].timemarkers)
    assert [(m.type, m.position) for m in markers] == [
        (TimeMarkerType.Start, 0),
        (TimeMarkerType.Signature, 384),
        (TimeMarkerType.Signature, 768),
        (TimeMarkerType.Marker, 1152),
        (TimeMarkerType.Loop, 1536),
        (TimeMarkerType.Marker, 1920),
        (TimeMarkerType.Pause, 2304),
        (TimeMarkerType.StartRecording, 2688),
        (TimeMarkerType.StopRecording, 3072),
        (TimeMarkerType.MarkerLoop, 3456),
        (TimeMarkerType.MarkerSkip, 3840),
    ]


def test_pattern_timemarker_actions(patterns: Patterns):
    markers = tuple(patterns["Timemarkers"].timemarkers)
    assert [m.type for m in markers] == [
        TimeMarkerType.Signature,
        TimeMarkerType.StartRecording,
        TimeMarkerType.Signature,
        TimeMarkerType.StopRecording,
        TimeMarkerType.PatternLength,
    ]
    assert [m.position for m in markers] == [0, 576, 1056, 1440, 1824]


def _marker(*events: tuple[TimeMarkerID, type, bytes]) -> TimeMarker:
    tree = EventTree(
        init=(IndexedEvent(i, cls(id, data)) for i, (id, cls, data) in enumerate(events))
    )
    return TimeMarker(tree)


def test_key_scale_marker():
    # As written by FL Studio 25 for a "C# Minor Natural (Aeolian)" piano roll scale.
    marker = _marker(
        (TimeMarkerID.Position, U32Event, (0x0C000000 + 96).to_bytes(4, "little")),
        (TimeMarkerID.ScaleRoot, U8Event, bytes([1])),
        (TimeMarkerID.ScaleHelper, U16Event, (0xA52).to_bytes(2, "little")),
    )
    assert marker.type == TimeMarkerType.KeyScale
    assert marker.position == 96
    assert marker.scale_root == 1
    in_scale = [note for note, inside in enumerate(marker.scale or ()) if inside]
    assert in_scale == [1, 3, 4, 6, 8, 9, 11]  # C# D# E F# G# A B
    assert str(marker) == "Key/scale C# @ 96"


def test_unknown_marker_action():
    marker = _marker((TimeMarkerID.Position, U32Event, (0x07000000 + 10).to_bytes(4, "little")))
    assert marker.type is None
    assert marker.position == 10
    assert marker.scale is None
