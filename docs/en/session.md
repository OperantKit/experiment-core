# How a session goes, and the modules

:jp: [日本語版](../ja/session.md)

- **Reinforcer delivery takes time.** The session enters a reinforcing state with a start event and leaves it with an end event; responses during delivery do not advance the schedule, and the response requirement counts again from the end of delivery. `Session` does not record responses; [session-runner](https://github.com/OperantKit/session-runner) writes a `ResponseEvent` for each response into the same event log and sinks, so a response during delivery sits between the start and end events.
- **A reinforcer's start event is final once recorded.** Advancing the clock during delivery (`update` with no new response) changes neither its `timestamp` nor its `potency`. There is no way yet for the caller to pass in a delay between a response and the delivery of its reinforcer.
- **Exit conditions** (a number of reinforcers, or a time limit) are checked on every update.
- **The session may start at any clock reading.** Events keep the times you pass in, and the schedule is stepped with the seconds since `start`, so an FI, VI or RI interval is timed from the start of the session.
- **Every event is plain data** that can be written to a file, sent to a viewer, or checked in a test.

The log above has no `ResponseEvent`: `Session.events` holds only state changes and reinforcer starts and ends. To record each response as well, and to send the events to a file or a live viewer as they happen, drive the session with [session-runner](https://github.com/OperantKit/session-runner) and pass the sink to it, as in `SessionRunner(config, sink=InMemorySink())` (see its [session-runner](https://github.com/OperantKit/session-runner)). `Session` itself takes no sink.

## Modules

| Module | What it does | Exports |
|---|---|---|
| `session` | The session: states IDLE → RUNNING → REINFORCING → FINISHED, the event log, per-operandum counts under concurrent schedules (`handle_response_on(index, timestamp)`), reinforcers recorded with the operandum whose component produced them, which need not be the one responded on last, reinforcement rate, and behavioral momentum as reinforcement rate raised to a sensitivity exponent (Nevin, 1992) | `Session` |
| `delay` | The potency of a delayed reinforcer, `exp(-k * delay)`, with a smaller `k` when the delay is signaled. Each `ReinforcerStartEvent` records the unsignaled value for the time from the last response to the start of the reinforcer, so it is 1.0 when a response produces the reinforcer. Responses during delivery are not used, and before any response the time is counted from 0 | `DelayFunction` |
| `exit_condition` | When the session ends | `ExitCondition`, `ReinforcementCountExit`, `TimeLimitExit` |
| `events` | Session states and events (defined in [session-recorder](https://github.com/OperantKit/session-recorder) and re-exported here; the same objects) | `SessionState`, `ResponseEvent`, `ReinforcerStartEvent`, `ReinforcerEndEvent`, `StateChangeEvent`, `SessionEvent` |
| `sink` | Anything with `emit(event)` can receive events; pass it to session-runner's `SessionRunner(config, sink=...)`. `event_to_dict` gives a JSON-ready dict | `EventSink`, `InMemorySink`, `event_to_dict` |
| `context` | An experimental context: the background stimuli as named feature intensities, compared by cosine similarity | `ExperimentContext` |
| `renewal` | ABA, AAB, and ABC renewal designs (Bouton & Bolles, 1979; Bouton, 2004) | `RenewalParadigm`, `ContextualSession`, `RenewalExperiment`, `PhaseRecord`, `PhaseResult`, `renewal_index` |
| `clock` | A virtual clock for simulations and a real-time clock | `Clock`, `VirtualClock`, `RealtimeClock` |
| `observation` | A snapshot of the session state (response counts, times since the last reinforcer) passed to schedule predicates | `Observation` |
| `protocols` | The schedule interface, an alias of `contingency.Schedule` | `Schedule` |

experiment-core does not implement schedules (they come from contingency-py), write log files (session-recorder), or talk to hardware ([experiment-io](https://github.com/OperantKit/experiment-io)).

## Renewal indices

`renewal_index` and `RenewalExperiment.predict_renewal` are computed from the similarity of the context feature vectors alone: `sim(test, acquisition) - sim(test, extinction)`. They are a model of the design, not a measure computed from response data.

## References

- Bouton, M. E. (2004). Context and behavioral processes in extinction. *Learning & Memory*, 11(5), 485–494. https://doi.org/10.1101/lm.78804
- Bouton, M. E., & Bolles, R. C. (1979). Contextual control of the extinction of conditioned fear. *Learning and Motivation*, 10(4), 445–466. https://doi.org/10.1016/0023-9690(79)90057-2
- Nevin, J. A. (1992). An integrative model for the study of behavioral momentum. *Journal of the Experimental Analysis of Behavior*, 57(3), 301–316. https://doi.org/10.1901/jeab.1992.57-301
