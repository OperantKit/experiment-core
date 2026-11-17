"""experiment-core re-exports the record types and EventSink that
session-recorder owns, under the same names and the same objects."""

import session_recorder

import experiment_core
from experiment_core import events, sink

NAMES = [
    "ComponentChangeEvent",
    "ReinforcerEndEvent",
    "ReinforcerStartEvent",
    "ResponseEvent",
    "SessionEvent",
    "SessionMeta",
    "SessionState",
    "StateChangeEvent",
]


def test_events_module_reexports_the_same_objects() -> None:
    for name in NAMES:
        assert getattr(events, name) is getattr(session_recorder, name), name
        assert getattr(experiment_core, name) is getattr(session_recorder, name), name


def test_event_sink_is_the_same_protocol() -> None:
    assert sink.EventSink is session_recorder.EventSink
    assert experiment_core.EventSink is session_recorder.EventSink


def test_in_memory_sink_still_lives_here() -> None:
    assert isinstance(sink.InMemorySink(), session_recorder.EventSink)
