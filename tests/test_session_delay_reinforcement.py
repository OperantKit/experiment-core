"""When the time and potency of a ``ReinforcerStartEvent`` are decided.

Both are computed once, when the reinforcer starts. Advancing the clock while
the reinforcer is being delivered changes neither.
"""

import math

import pytest
from contingency import ScheduleBuilder

from experiment_core import (
    DelayFunction,
    ReinforcerEndEvent,
    ReinforcerStartEvent,
    Session,
    SessionState,
    event_to_dict,
)

ABS_TOL = 1e-9


def _start_events(session: Session) -> list[ReinforcerStartEvent]:
    return [e for e in session.events if isinstance(e, ReinforcerStartEvent)]


@pytest.mark.unit
def test_potency_is_full_when_a_response_produces_the_reinforcer() -> None:
    session = Session(schedule=ScheduleBuilder.fr(1))
    session.start(timestamp=0.0)

    session.update(timestamp=1.0, total_responses=1)

    (event,) = _start_events(session)
    assert event.potency == 1.0
    assert event.timestamp == 1.0
    assert session.state == SessionState.REINFORCING


@pytest.mark.unit
def test_potency_of_a_response_independent_reinforcer_uses_time_since_last_response() -> None:
    """FT 5 s with one response at 3 s: the reinforcer starts 2 s after it."""
    session = Session(schedule=ScheduleBuilder.ft(5.0))
    session.start(timestamp=0.0)
    session.update(timestamp=0.0, total_responses=0)  # the first step starts the FT clock
    session.update(timestamp=3.0, total_responses=1)

    session.update(timestamp=5.0, total_responses=1)
    session.update(timestamp=5.5, total_responses=1)  # tick during delivery

    (event,) = _start_events(session)
    expected = DelayFunction().calculate_potency(delay_duration=2.0, is_signaled=False)
    assert event.timestamp == 5.0
    assert math.isclose(event.potency, expected, abs_tol=ABS_TOL)


@pytest.mark.unit
@pytest.mark.parametrize(
    "ticks",
    [
        (),
        (1.0,),
        (1.1,),
        (1.5,),
        (2.0,),
        (3.0,),
        tuple(1.0 + i / 10 for i in range(1, 20)),
    ],
)
def test_ticks_during_delivery_do_not_change_the_start_event(ticks: tuple[float, ...]) -> None:
    session = Session(schedule=ScheduleBuilder.fr(1))
    session.start(timestamp=0.0)
    session.update(timestamp=1.0, total_responses=1)

    for tick in ticks:
        session.update(timestamp=tick, total_responses=1)

    (event,) = _start_events(session)
    assert (event.timestamp, event.potency) == (1.0, 1.0)
    assert session.reinforcement_history == [(1.0, 1)]
    assert session.state == SessionState.REINFORCING


@pytest.mark.unit
def test_ticks_during_delivery_do_not_change_events_or_rates() -> None:
    """FR 2, reinforcer from 2.0 to 3.0, clock advanced at 2.5 and 2.9."""

    def run(ticks: tuple[float, ...]) -> tuple[list[dict[str, object]], list[float]]:
        session = Session(schedule=ScheduleBuilder.fr(2))
        session.start(timestamp=0.0)
        session.update(timestamp=1.0, total_responses=1)
        session.update(timestamp=2.0, total_responses=2)
        for tick in ticks:
            session.update(timestamp=tick, total_responses=2)
        session.end_reinforcement(timestamp=3.0)

        timestamps = [e.timestamp for e in session.events]
        assert timestamps == sorted(timestamps)
        rates = [
            session.get_reinforcement_rate(2.4),
            session.get_reinforcement_rate(3.0),
            session.get_effective_reinforcement_rate(3.0),
            session.get_effective_reinforcement_rate(3.0, window=2.0),
            session.get_effective_reinforcement_rate(2.4, window=2.0),
        ]
        return [event_to_dict(e) for e in session.events], rates

    without_ticks = run(())
    assert run((2.5, 2.9)) == without_ticks
    assert without_ticks[1] == pytest.approx([25.0, 20.0, 20.0, 30.0, 30.0])


@pytest.mark.unit
def test_each_reinforcer_keeps_its_own_start_time_and_potency() -> None:
    session = Session(schedule=ScheduleBuilder.fr(1))
    session.start(timestamp=0.0)

    deliveries = [(1.0, 1.0), (2.0, 2.5), (3.0, 4.0)]  # (response, end of delivery)
    for total, (response_time, end_time) in enumerate(deliveries, start=1):
        session.update(timestamp=response_time, total_responses=total)
        session.update(timestamp=end_time, total_responses=total)
        session.end_reinforcement(timestamp=end_time)

    assert [(e.timestamp, e.potency) for e in _start_events(session)] == [
        (1.0, 1.0),
        (2.0, 1.0),
        (3.0, 1.0),
    ]
    ends = [e.timestamp for e in session.events if isinstance(e, ReinforcerEndEvent)]
    assert ends == [1.0, 2.5, 4.0]


@pytest.mark.unit
def test_ticks_during_delivery_do_not_change_the_start_event_on_a_concurrent_schedule() -> None:
    schedule = ScheduleBuilder.concurrent({"c0": ScheduleBuilder.fr(1), "c1": ScheduleBuilder.fr(2)})
    session = Session(schedule=schedule)
    session.start(timestamp=0.0)
    session.handle_response_on(0, timestamp=1.0)

    session.update(timestamp=1.5, total_responses=1)
    session.handle_response_on(1, timestamp=1.7)
    session.update(timestamp=1.9, total_responses=2)

    (event,) = _start_events(session)
    assert (event.timestamp, event.potency, event.operandum) == (1.0, 1.0, 0)
    assert session.reinforcement_history == [(1.0, 1)]


@pytest.mark.unit
@pytest.mark.parametrize(
    ("responses", "expected_time"),
    [((), 5.0), ((3.0, 6.0), 9.0)],
    ids=["no response yet: from 0", "response at 6 s is during delivery: from 3 s"],
)
def test_potency_ignores_responses_during_delivery(
    responses: tuple[float, ...], expected_time: float
) -> None:
    """FT 5 s; the time behind ``potency`` as docs/en/session.md describes it."""
    session = Session(schedule=ScheduleBuilder.ft(5.0))
    session.start(timestamp=0.0)
    session.update(timestamp=0.0, total_responses=0)
    total = 0
    for t in (3.0, 5.0, 6.0):
        total += t in responses
        session.update(timestamp=t, total_responses=total)
    if responses:
        session.end_reinforcement(timestamp=7.0)
        session.update(timestamp=12.0, total_responses=total)

    expected = DelayFunction().calculate_potency(expected_time, is_signaled=False)
    assert _start_events(session)[-1].potency == pytest.approx(expected)
