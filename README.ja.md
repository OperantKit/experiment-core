# experiment-core

:gb: [English README](README.md)

**強化のセッションの状態機械。**

スケジュールの判定に、セッションの始まり・強化子の提示・終わりを与える。強化子の提示を時間の幅を持つ状態として扱い、起きた変化を出来事の列として残す。

```text
IDLE → RUNNING ⇄ REINFORCING
          ↓
       FINISHED
```

## 保証

| 性質 | 内容 |
|---|---|
| **提示中の隔離** | 強化子の提示中の反応は、スケジュールに渡さない。反応の要件は、提示の終わりから数え直す。 |
| **出来事の確定** | 記録した強化子の開始は、その後に時刻が進んでも変わらない。 |
| **始点からの独立** | スケジュールには、セッションの始まりからの秒数を渡す。時計がどの値で始まっても、判定は変わらない。 |
| **終了の即時性** | 終了条件は、更新のたびと、強化子の提示が終わった時に評価する。 |
| **時刻の外在性** | セッションは時計を読まない。時刻は入力である。 |

状態の遷移の全文は[セッションの進み方](docs/ja/session.md)に定める。

## インタフェース

```python
from contingency_dsl import parse
from contingency import from_dsl
from experiment_core import ReinforcementCountExit, Session, SessionState, StateChangeEvent

session = Session(from_dsl(parse("FR 3")), exit_condition=ReinforcementCountExit(count=2))
session.start(0.0)
responses = 0
for t in range(1, 11):  # 1 秒に 1 反応
    if session.state is SessionState.REINFORCING:
        session.end_reinforcement(float(t))  # 1 秒間の強化子の提示が終わる
        continue
    responses += 1
    session.update(float(t), responses)

print(session.state.name, session.reinforcement_count)  # FINISHED 2
print([(type(e).__name__, e.timestamp) for e in session.events if not isinstance(e, StateChangeEvent)])
# [('ReinforcerStartEvent', 3.0), ('ReinforcerEndEvent', 4.0),
#  ('ReinforcerStartEvent', 7.0), ('ReinforcerEndEvent', 8.0)]
```

`Session` が残すのは、状態の変化と強化子の開始・終了である。反応を 1 件ずつ残す進行は [session-runner](https://github.com/OperantKit/session-runner) が担う。

| 要素 | 役割 |
|---|---|
| `ReinforcementCountExit`、`TimeLimitExit` | 終了条件 |
| `EventSink`、`InMemorySink` | 出来事の受け手の契約と、その実装の 1 つ |
| `VirtualClock`、`RealtimeClock` | 模擬の時計と実時間の時計 |
| `ExperimentContext` | 背景刺激の強さで表した実験の文脈 |
| `RenewalExperiment` | ABA・AAB・ABC の復元の計画 |

[公開する名前の一覧](docs/ja/session.md#モジュール)

## 導入

Python 3.11 以上を要する。

```bash
pip install operantkit-experiment-core
```

import 名は `experiment_core` である。PyPI の `experiment-core` は別のプロジェクトを指す。

## 境界

- スケジュールの判定、装置の入出力、ファイルへの記録を扱わない。
- 1 つの `Session` は、1 個体の 1 セッションに対応する。渡す時刻は減少してはならない。
- 復元の指標は文脈の類似度から計算する。反応のデータは用いない。[計算](docs/ja/session.md#復元の指標)
- API は安定していない。

## 位置

| 層 | パッケージ |
|---|---|
| 強化の判定 | [contingency-py](https://github.com/OperantKit/contingency-py) |
| **セッションの状態** | **experiment-core** |
| セッションの駆動 | [session-runner](https://github.com/OperantKit/session-runner) |
| 装置の入出力 | [experiment-io](https://github.com/OperantKit/experiment-io) |
| 記録 | [session-recorder](https://github.com/OperantKit/session-recorder) |

## 検証

```bash
pip install -e ".[test]"
pytest
```

## 文書

- [セッションの進み方とモジュール](docs/ja/session.md)
- [AI のコーディングエージェント向けの案内](AGENTS.md)

MIT ライセンス。[LICENSE](LICENSE)
