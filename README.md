# experiment-core

:jp: [日本語版 README](README.ja.md)

**A state machine for sessions of reinforcement.**

It gives the decisions of a schedule a beginning, reinforcer deliveries, and an end. The delivery of a reinforcer is a state that lasts for a time, and every change is kept as a sequence of events.

```text
IDLE → RUNNING ⇄ REINFORCING
          ↓
       FINISHED
```

## Guarantees

| Property | Statement |
|---|---|
| **Isolated delivery** | Responses during a reinforcer are not passed to the schedule. The response requirement starts again from the end of delivery. |
| **Final events** | The start of a reinforcer, once recorded, does not change as time advances. |
| **Independence of origin** | The schedule receives seconds since the start of the session. Its decisions do not depend on the value at which the clock starts. |
| **Prompt ending** | The exit condition is evaluated at every update and when the delivery of a reinforcer ends. |
| **External time** | A session reads no clock. Time is an input. |

The transitions are set out in full in [How a session goes](docs/en/session.md).

## Interface

```python
from contingency_dsl import parse
from contingency import from_dsl
from experiment_core import ReinforcementCountExit, Session, SessionState, StateChangeEvent

session = Session(from_dsl(parse("FR 3")), exit_condition=ReinforcementCountExit(count=2))
session.start(0.0)
responses = 0
for t in range(1, 11):  # one response per second
    if session.state is SessionState.REINFORCING:
        session.end_reinforcement(float(t))  # 1-s reinforcer access ends
        continue
    responses += 1
    session.update(float(t), responses)

print(session.state.name, session.reinforcement_count)  # FINISHED 2
print([(type(e).__name__, e.timestamp) for e in session.events if not isinstance(e, StateChangeEvent)])
# [('ReinforcerStartEvent', 3.0), ('ReinforcerEndEvent', 4.0),
#  ('ReinforcerStartEvent', 7.0), ('ReinforcerEndEvent', 8.0)]
```

`Session` keeps state changes and the starts and ends of reinforcers. Driving a session so that each response is recorded is the work of [session-runner](https://github.com/OperantKit/session-runner).

| Element | Role |
|---|---|
| `ReinforcementCountExit`, `TimeLimitExit` | Exit conditions |
| `EventSink`, `InMemorySink` | The contract of a receiver of events, and one implementation |
| `VirtualClock`, `RealtimeClock` | A simulated clock and a real-time clock |
| `ExperimentContext` | An experimental context, as strengths of background stimuli |
| `RenewalExperiment` | ABA, AAB, and ABC renewal designs |

[All public names](docs/en/session.md#modules)

## Installation

Python 3.11 or newer is required.

```bash
pip install operantkit-experiment-core
```

The import name is `experiment_core`. The PyPI package `experiment-core` is a different project.

## Scope

- Deciding reinforcement, device input and output, and recording to a file lie outside this package.
- One `Session` corresponds to one session of one subject. The times passed to it must not decrease.
- The renewal index is computed from the similarity of contexts. It uses no response data. [Computation](docs/en/session.md#renewal-indices)
- The API is not stable.

## Position

| Layer | Package |
|---|---|
| Deciding reinforcement | [contingency-py](https://github.com/OperantKit/contingency-py) |
| **State of a session** | **experiment-core** |
| Driving a session | [session-runner](https://github.com/OperantKit/session-runner) |
| Device input and output | [experiment-io](https://github.com/OperantKit/experiment-io) |
| Recording | [session-recorder](https://github.com/OperantKit/session-recorder) |

## Verification

```bash
pip install -e ".[test]"
pytest
```

## Documents

- [How a session goes, and the modules](docs/en/session.md)
- [Notes for AI coding agents](AGENTS.md)

MIT License. [LICENSE](LICENSE)
