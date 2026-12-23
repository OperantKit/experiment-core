"""The schedule runs on the time since the start, whatever the clock reads then."""

from __future__ import annotations

from collections.abc import Callable

import pytest
from contingency import Outcome, Reinforcer, ScheduleBuilder

from experiment_core import ReinforcerStartEvent, Session, TimeLimitExit


def _fi() -> object:
    return ScheduleBuilder.fi(10.0)


def _vi() -> object:
    return ScheduleBuilder.vi(10.0, seed=3)


def _ri() -> object:
    return ScheduleBuilder.ri(10.0, seed=3)


def _ft() -> object:
    return ScheduleBuilder.ft(10.0)


def _fr() -> object:
    return ScheduleBuilder.fr(5)


def _run(build: Callable[[], object], start: float, *, respond: bool = True) -> list[float]:
    """Reinforcer times since the start, with a response or tick every 0.5 s."""
    session = Session(build(), exit_condition=TimeLimitExit(120.0))
    session.start(start)
    responses = 0
    for i in range(1, 260):
        now = start + 0.5 * i
        responses += respond
        session.update(now, responses)
        session.end_reinforcement(now)
    return _times(session, start)


def _run_concurrent(build: Callable[[], object], start: float) -> list[float]:
    session = Session(build(), exit_condition=TimeLimitExit(120.0))
    session.start(start)
    for i in range(1, 260):
        now = start + 0.5 * i
        session.handle_response_on(i // 4 % 2, now)
        session.end_reinforcement(now)
    return _times(session, start)


def _times(session: Session, start: float) -> list[float]:
    return [e.timestamp - start for e in session.events if isinstance(e, ReinforcerStartEvent)]


# 60 s, and a value that a monotonic clock may read; both keep steps of 0.5 s exact.
STARTS = [60.0, 86400.5]


@pytest.mark.parametrize("start", STARTS)
@pytest.mark.parametrize("build", [_fi, _vi, _ri, _fr])
def test_response_schedules_do_not_depend_on_the_start_time(build, start: float) -> None:
    expected = _run(build, 0.0)
    assert len(expected) > 3
    assert _run(build, start) == expected


@pytest.mark.parametrize("start", STARTS)
def test_time_schedules_do_not_depend_on_the_start_time(start: float) -> None:
    expected = _run(_ft, 0.0, respond=False)
    assert len(expected) > 3
    assert _run(_ft, start, respond=False) == expected


@pytest.mark.parametrize("start", STARTS)
@pytest.mark.parametrize("component", [_fi, _vi, _ri])
def test_concurrent_schedules_do_not_depend_on_the_start_time(component, start: float) -> None:
    def build() -> object:
        return ScheduleBuilder.concurrent({"left": component(), "right": _vi()})

    expected = _run_concurrent(build, 0.0)
    assert len(expected) > 3
    assert _run_concurrent(build, start) == expected


def test_the_first_interval_is_timed_from_the_start() -> None:
    session = Session(_fi())
    session.start(60.0)
    session.update(69.5, 1)
    assert session.reinforcement_count == 0
    session.update(70.0, 2)
    assert session.reinforcement_count == 1


def test_the_schedule_sees_elapsed_time_and_the_log_the_clock() -> None:
    seen = []

    class Recording:
        def step(self, now, event=None):
            seen.append((now, None if event is None else event.time))
            if event is None:
                return Outcome(reinforced=False)
            return Outcome(reinforced=True, reinforcer=Reinforcer(time=now))

        def reset(self) -> None:
            pass

    session = Session(Recording())
    session.start(60.0)
    session.update(61.0, 0)
    session.update(62.5, 1)
    assert seen == [(1.0, None), (2.5, 2.5)]
    assert [e.timestamp for e in session.events] == [60.0, 62.5, 62.5]
