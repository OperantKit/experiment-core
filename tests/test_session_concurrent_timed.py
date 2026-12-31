"""Concurrent schedules whose reinforcer is completed by time.

The reinforcer is of the component that produced it, not of the operandum
that was responded on last.
"""

from __future__ import annotations

from typing import Any

import pytest
from contingency.entities import Outcome, Reinforcer, ResponseEvent
from contingency.schedules import FR, FT, Concurrent, Tandem

from experiment_core import ReinforcerEndEvent, ReinforcerStartEvent, Session

pytestmark = pytest.mark.unit


def _names_the_operandum() -> bool:
    """Whether the installed contingency says whose reinforcer it is."""
    schedule = Concurrent({"a": FR(1), "b": FR(1)})
    return "operandum" in schedule.step(1.0, ResponseEvent(1.0, operandum="a")).meta


needs_operandum = pytest.mark.skipif(
    not _names_the_operandum(), reason="this contingency does not name the operandum"
)


def _delayed() -> Any:
    return Tandem([FR(1), FT(5.0)])


def _operanda(session: Session) -> list[tuple[str, float, int | None]]:
    return [
        ("start" if isinstance(e, ReinforcerStartEvent) else "end", e.timestamp, e.operandum)
        for e in session.events
        if isinstance(e, (ReinforcerStartEvent, ReinforcerEndEvent))
    ]


@needs_operandum
@pytest.mark.parametrize("producing", [0, 1])
def test_a_delayed_reinforcer_is_of_the_operandum_that_produced_it(producing: int) -> None:
    components = {"left": FR(5), "right": FR(5), ("left", "right")[producing]: _delayed()}
    session = Session(schedule=Concurrent(components))
    session.start(0.0)
    session.handle_response_on(producing, 1.0)
    session.handle_response_on(1 - producing, 3.0)
    session.update(6.0, 2)
    session.end_reinforcement(7.0)
    assert _operanda(session) == [("start", 6.0, producing), ("end", 7.0, producing)]
    # The requirement of the producing operandum starts again; the response on
    # the other still counts.
    assert session._last_reinforcement_responses_per == [1 - producing, producing]
    assert session._last_reinforcement_time_per[producing] == 7.0
    assert session._last_reinforcement_time_per[1 - producing] == 0.0


@needs_operandum
def test_without_a_response_on_the_other_operandum() -> None:
    session = Session(schedule=Concurrent({"left": _delayed(), "right": FR(5)}))
    session.start(0.0)
    session.handle_response_on(0, 1.0)
    session.update(6.0, 1)
    assert _operanda(session) == [("start", 6.0, 0)]


@needs_operandum
def test_a_reinforcer_before_any_response_is_delivered() -> None:
    session = Session(schedule=Concurrent({"left": FR(5), "right": FT(5.0)}))
    session.start(0.0)
    session.update(0.0, 0)
    session.update(5.0, 0)
    assert _operanda(session) == [("start", 5.0, 1)]


class _Unnamed:
    """A concurrent schedule whose outcomes do not name the operandum."""

    components = {"left": None, "right": None}

    def step(self, now: float, event: Any = None) -> Outcome:
        if now < 5.0:
            return Outcome(reinforced=False)
        return Outcome(reinforced=True, reinforcer=Reinforcer(time=now))

    def reset(self) -> None:
        pass


def test_without_a_name_the_reinforcer_goes_to_the_last_response() -> None:
    session = Session(schedule=_Unnamed())
    session.start(0.0)
    session.handle_response_on(1, 1.0)
    session.update(5.0, 1)
    assert _operanda(session) == [("start", 5.0, 1)]
