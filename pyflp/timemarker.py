# PyFLP - An FL Studio project file (.flp) parser
# Copyright (C) 2022 demberto
#
# This program is free software: you can redistribute it and/or modify it
# under the terms of the GNU General Public License as published by the Free
# Software Foundation, either version 3 of the License, or (at your option)
# any later version. This program is distributed in the hope that it will be
# useful, but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General
# Public License for more details. You should have received a copy of the
# GNU General Public License along with this program. If not, see
# <https://www.gnu.org/licenses/>.

"""Contains the types required for pattern and playlist timemarkers."""

from __future__ import annotations

import enum

from pyflp._descriptors import EventProp
from pyflp._events import DWORD, TEXT, WORD, EventEnum, U8Event, U16Event, U32Event
from pyflp._models import EventModel, ModelReprMixin

__all__ = ["TimeMarkerID", "TimeMarkerType", "TimeMarker"]

_TYPE_MASK = 0xFF000000
_POSITION_MASK = 0x00FFFFFF
_NOTE_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


@enum.unique
class TimeMarkerID(EventEnum):
    Numerator = (33, U8Event)
    Denominator = (34, U8Event)
    ScaleRoot = (46, U8Event)
    """Root of a key/scale marker, C = 0. *New in FL Studio v21.2 or later*."""

    ScaleHelper = (WORD + 37, U16Event)
    """Notes of a key/scale marker: 12 bits, C in bit 11, a set bit is out of scale."""

    Position = (DWORD + 20, U32Event)
    Name = TEXT + 13


class TimeMarkerType(enum.IntEnum):
    """The action of a time marker, stored in the top byte of its position.

    Values are the masked flag (action << 24). The names follow FL Studio's own
    list (``Marker.mode`` in the piano roll scripting API).
    """

    Marker = 0
    """Normal text marker."""

    MarkerLoop = 1 << 24
    MarkerSkip = 2 << 24
    Pause = 3 << 24
    Loop = 4 << 24
    Start = 5 << 24
    PatternLength = 6 << 24

    Signature = 134217728
    """Used for time signature markers."""

    StartRecording = 9 << 24
    """Called *Punch in* in older versions."""

    StopRecording = 10 << 24
    """Called *Punch out* in older versions."""

    LoopLength = 11 << 24

    KeyScale = 12 << 24
    """Key / scale marker, see :attr:`TimeMarker.scale_root` and :attr:`TimeMarker.scale`."""


class TimeMarker(EventModel, ModelReprMixin):
    """A marker in the timeline of an :class:`Arrangement` or a :class:`Pattern`.

    ![](https://bit.ly/3gltKbt)
    """

    def __str__(self) -> str:
        where = f"@ {self.position!r}"
        name = f" {self.name!r}" if self.name else ""
        if self.type == TimeMarkerType.Marker:
            return f"Marker{name} {where}" if self.name else f"Unnamed marker {where}"

        if self.type == TimeMarkerType.Signature:
            time_sig = f"{self.numerator}/{self.denominator}"
            if self.name:
                return f"Signature {self.name!r} ({time_sig}) {where}"
            return f"Unnamed {time_sig} signature {where}"

        if self.type == TimeMarkerType.KeyScale and self.scale_root is not None:
            return f"Key/scale {_NOTE_NAMES[self.scale_root % 12]}{name} {where}"

        kind = self.type.name if self.type is not None else "Unknown"
        return f"{kind} marker{name} {where}"

    denominator: EventProp[int] = EventProp[int](TimeMarkerID.Denominator)
    name = EventProp[str](TimeMarkerID.Name)
    numerator = EventProp[int](TimeMarkerID.Numerator)
    scale_root = EventProp[int](TimeMarkerID.ScaleRoot)
    """Root note of a key/scale marker, C = 0."""

    scale_helper = EventProp[int](TimeMarkerID.ScaleHelper)
    """Raw 12-bit mask of a key/scale marker, C in bit 11, set bits are out of scale."""

    @property
    def scale(self) -> tuple[bool, ...] | None:
        """For each of the 12 notes from C, whether it belongs to the scale.

        Same order as ``scale_helper`` in FL Studio's piano roll scripting API.
        """
        mask = self.scale_helper
        if mask is None:
            return None
        return tuple(not (mask >> (11 - note)) & 1 for note in range(12))

    @property
    def position(self) -> int | None:
        """Position in ticks; the top byte of the event holds the :attr:`type`."""
        if TimeMarkerID.Position in self.events.ids:
            return self.events.first(TimeMarkerID.Position).value & _POSITION_MASK

    @property
    def type(self) -> TimeMarkerType | None:
        """The action with which a time marker is associated.

        Returns None for an action this version of PyFLP doesn't know.

        [![](https://bit.ly/3RDM1yn)]()
        """
        if TimeMarkerID.Position in self.events.ids:
            flag = self.events.first(TimeMarkerID.Position).value & _TYPE_MASK
            try:
                return TimeMarkerType(flag)
            except ValueError:
                return None
