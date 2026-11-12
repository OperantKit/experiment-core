"""Responses emitted while a reinforcer is being delivered (REINFORCING).

They are part of the record (the runner appends ``ResponseEvent`` regardless of
state) but they do not count toward the schedule: the response requirement and
the IRT clock start again from the end of reinforcer access.
"""

from __future__ import annotations

import pytest
from contingency import ScheduleBuilder

from experiment_core import ReinforcerStartEvent, Session, SessionState


@pytest.mark.unit
def test_crf_responses_during_access_do_not_produce_another_reinforcer() -> None:
    session = Session(schedule=ScheduleBuilder.fr(1))
    session.start(0.0)
    session.update(1.0, 1)
    assert session.state == SessionState.REINFORCING

    session.update(1.1, 2)
    session.update(1.2, 3)
    session.end_reinforcement(1.5)
    session.update(2.0, 3)  # tick with no new response

    assert session.state == SessionState.RUNNING
    assert session.reinforcement_count == 1
    assert session.observation.total_responses == 3
    assert session.observation.responses_since_last_reinforcement == 0


@pytest.mark.unit
def test_fr3_responses_during_access_are_outside_the_requirement() -> None:
    session = Session(schedule=ScheduleBuilder.fr(3))
    session.start(0.0)
    for i, t in enumerate((1.0, 1.1, 1.2), start=1):
        session.update(t, i)
    assert session.reinforcement_count == 1

    for total, t in ((4, 1.3), (5, 1.4), (6, 1.5)):
        session.update(t, total)
    session.end_reinforcement(2.0)
    session.update(4.0, 6)

    session.update(5.0, 7)
    session.update(6.0, 8)
    assert session.state == SessionState.RUNNING
    assert session.reinforcement_count == 1

    session.update(7.0, 9)
    assert session.state == SessionState.REINFORCING
    assert session.reinforcement_count == 2


@pytest.mark.unit
def test_drl_response_during_access_does_not_reset_the_irt() -> None:
    session = Session(schedule=ScheduleBuilder.drl(1.0))
    session.start(0.0)
    session.update(2.0, 1)
    assert session.state == SessionState.REINFORCING

    session.update(2.5, 2)
    session.end_reinforcement(3.0)
    session.update(3.3, 3)  # IRT from 2.0 is 1.3 s

    assert session.state == SessionState.REINFORCING
    assert session.reinforcement_count == 2


@pytest.mark.unit
def test_response_during_access_does_not_move_reinforcer_start() -> None:
    session = Session(schedule=ScheduleBuilder.fr(1))
    session.start(0.0)
    session.update(1.0, 1)
    session.update(1.3, 2)

    starts = [e for e in session.events if isinstance(e, ReinforcerStartEvent)]
    assert [e.timestamp for e in starts] == [1.0]


@pytest.mark.unit
def test_concurrent_response_on_other_operandum_during_access() -> None:
    schedule = ScheduleBuilder.concurrent(
        {"c0": ScheduleBuilder.fr(1), "c1": ScheduleBuilder.fr(1)}
    )
    session = Session(schedule=schedule)
    session.start(0.0)
    session.handle_response_on(0, 1.0)
    assert session.state == SessionState.REINFORCING

    session.handle_response_on(1, 1.2)
    session.end_reinforcement(1.5)
    session.update(2.0, 2)

    assert session.state == SessionState.RUNNING
    assert session.reinforcement_count == 1
    assert session.observation.component_responses == [0, 0]

    # The next response on c1 is the first one that counts.
    session.handle_response_on(1, 2.5)
    assert session.state == SessionState.REINFORCING
    assert session.reinforcement_count == 2


@pytest.mark.unit
def test_concurrent_other_operandum_keeps_responses_made_before_access() -> None:
    schedule = ScheduleBuilder.concurrent(
        {"c0": ScheduleBuilder.fr(1), "c1": ScheduleBuilder.fr(3)}
    )
    session = Session(schedule=schedule)
    session.start(0.0)
    session.handle_response_on(1, 0.5)
    session.handle_response_on(1, 0.6)
    session.handle_response_on(0, 1.0)
    assert session.state == SessionState.REINFORCING

    session.handle_response_on(1, 1.2)  # during access: not counted
    session.end_reinforcement(1.5)
    session.update(2.0, 4)
    assert session.observation.component_responses == [0, 2]

    session.handle_response_on(1, 2.5)  # third counted response on c1
    assert session.state == SessionState.REINFORCING
    assert session.reinforcement_count == 2
