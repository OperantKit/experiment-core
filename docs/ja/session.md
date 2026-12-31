# セッションの進み方とモジュール

:gb: [English](../en/session.md)

- **強化子の提示には時間がかかります。** セッションは開始イベントとともに強化中の状態に入り、終了イベントとともにそこを出ます。提示中の反応ではスケジュールは進まず、反応の要件は提示が終わってから数え直します。`Session` 自身は反応を記録しません。[session-runner](https://github.com/OperantKit/session-runner) が反応ごとの `ResponseEvent` を同じイベントの記録と sink に書くので、提示中の反応は開始イベントと終了イベントのあいだに並びます。
- **強化子の開始イベントは、記録した時点で確定します。** 提示中に時刻だけを進めても (新しい反応の無い `update`)、`timestamp` と `potency` は変わりません。反応から強化子の提示までの遅れを、呼ぶ側から渡して記録する口はまだありません。
- **終了条件**(強化子の回数、または制限時間) を更新のたびに確かめます。
- **セッションは時計がどの値のときに始めてもかまいません。** イベントには渡した時刻がそのまま残り、スケジュールには `start` からの秒数を渡します。FI、VI、RI の最初の間隔は、セッションの開始から数えます。
- **イベントはすべて素のデータです。** ファイルに書く、表示器に送る、テストで確かめる、のいずれにも使えます。

上の記録に `ResponseEvent` はありません。`Session.events` に入るのは、状態の変化と強化子の開始・終了だけです。反応も 1 件ずつ記録し、イベントを起きたそばからファイルや実時間の表示器に送るには、[session-runner](https://github.com/OperantKit/session-runner) でセッションを動かし、sink はそちらに渡します (`SessionRunner(config, sink=InMemorySink())` の形。[session-runner](https://github.com/OperantKit/session-runner) を参照)。`Session` 自身は sink を受け取りません。

## モジュール

| モジュール | 役目 | 公開する名前 |
|---|---|---|
| `session` | セッション本体。状態 IDLE → RUNNING → REINFORCING → FINISHED、イベントの記録、並立スケジュールでのオペランダムごとの反応数 (`handle_response_on(index, timestamp)`)、強化子を生んだ成分のオペランダムでの強化の記録（最後に反応したオペランダムとは限らない）、強化率、強化率を感度の指数で累乗した行動モメンタム (Nevin, 1992) | `Session` |
| `delay` | 遅延した強化子の効力 `exp(-k * delay)`。遅延に信号があるときは `k` を小さくします。各 `ReinforcerStartEvent` には、最後の反応から強化子の開始までの時間を信号なしの遅延として計算した値が記録されます。反応が強化子を生じさせたときは 1.0 です。提示中の反応は使わず、まだ反応が無いときは時刻 0 から数えます | `DelayFunction` |
| `exit_condition` | セッションをいつ終えるか | `ExitCondition`、`ReinforcementCountExit`、`TimeLimitExit` |
| `events` | セッションの状態とイベント ([session-recorder](https://github.com/OperantKit/session-recorder) が定め、ここから同じものを出し直します) | `SessionState`、`ResponseEvent`、`ReinforcerStartEvent`、`ReinforcerEndEvent`、`StateChangeEvent`、`SessionEvent` |
| `sink` | `emit(event)` を持つものなら何でもイベントを受け取れます。session-runner の `SessionRunner(config, sink=...)` に渡します。`event_to_dict` は JSON にできる dict を返します | `EventSink`、`InMemorySink`、`event_to_dict` |
| `context` | 実験文脈。背景刺激を名前つきの特徴の強さで表し、コサイン類似度で比べます | `ExperimentContext` |
| `renewal` | ABA・AAB・ABC の復元の実験計画 (Bouton & Bolles, 1979; Bouton, 2004) | `RenewalParadigm`、`ContextualSession`、`RenewalExperiment`、`PhaseRecord`、`PhaseResult`、`renewal_index` |
| `clock` | シミュレーション用の仮想の時計と、実時間の時計 | `Clock`、`VirtualClock`、`RealtimeClock` |
| `observation` | スケジュールの判定に渡すセッションの状態のスナップショット (反応数、直前の強化子からの時間) | `Observation` |
| `protocols` | スケジュールのインタフェース。`contingency.Schedule` の別名です | `Schedule` |

experiment-core はスケジュールを実装しません (contingency-py が持ちます)。ログファイルも書きません (session-recorder)。ハードウェアともやりとりしません ([experiment-io](https://github.com/OperantKit/experiment-io))。

## 復元の指標

`renewal_index` と `RenewalExperiment.predict_renewal` は、文脈の特徴ベクトルの類似度だけから `sim(test, acquisition) - sim(test, extinction)` として計算します。実験計画のモデルであって、反応のデータから計算する指標ではありません。

## 参考文献

- Bouton, M. E. (2004). Context and behavioral processes in extinction. *Learning & Memory*, 11(5), 485–494. https://doi.org/10.1101/lm.78804
- Bouton, M. E., & Bolles, R. C. (1979). Contextual control of the extinction of conditioned fear. *Learning and Motivation*, 10(4), 445–466. https://doi.org/10.1016/0023-9690(79)90057-2
- Nevin, J. A. (1992). An integrative model for the study of behavioral momentum. *Journal of the Experimental Analysis of Behavior*, 57(3), 301–316. https://doi.org/10.1901/jeab.1992.57-301
