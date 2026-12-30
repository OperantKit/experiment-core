"""Execute every ```python block in the READMEs and compare what it prints with its comments.

Blocks of one README run in order in a shared namespace inside a temporary
directory.
"""

from __future__ import annotations

import contextlib
import io
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
READMES = ("README.md", "README.ja.md")
_BLOCK = re.compile(r"```python\n(.*?)```", re.DOTALL)


def _blocks(name: str) -> list[str]:
    return _BLOCK.findall((ROOT / name).read_text(encoding="utf-8"))


def _documented_output(code: str) -> list[str]:
    """Output lines a README block documents in the comments of its ``print`` lines."""

    def clean(comment: str) -> str:
        return comment.split(" — ")[0].rstrip()  # drop a trailing " — note"

    expected: list[str] = []
    lines = code.splitlines()
    for i, line in enumerate(lines):
        if not line.lstrip().startswith("print("):
            continue
        _, same_line, comment = line.partition("  # ")
        if same_line:  # print(x)  # X
            expected.append(clean(comment))
            continue
        for nxt in lines[i + 1 :]:  # comment lines directly below the print
            if nxt.startswith("#  ") and expected:  # "#" + 2 spaces: continues the line above
                expected[-1] += " " + clean(nxt[1:].strip())
            elif nxt.startswith("# "):
                expected.append(clean(nxt[2:]))
            else:
                break
    return expected


@pytest.mark.parametrize("name", READMES)
def test_readme_examples_run(name: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    blocks = _blocks(name)
    assert blocks
    expected = [line for block in blocks for line in _documented_output(block)]
    assert expected, f"{name} documents no output"
    monkeypatch.chdir(tmp_path)
    namespace: dict[str, object] = {}
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        for index, block in enumerate(blocks):
            exec(compile(block, f"{name}#{index}", "exec"), namespace)
    assert out.getvalue().splitlines() == expected


@pytest.mark.parametrize("name", READMES)
def test_readme_example_session_events_hold_no_responses(
    name: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The README says ``Session.events`` holds state changes and reinforcer starts
    and ends only; response lines are written by session-runner."""
    from experiment_core import (
        ReinforcerEndEvent,
        ReinforcerStartEvent,
        Session,
        StateChangeEvent,
    )

    monkeypatch.chdir(tmp_path)
    namespace: dict[str, object] = {}
    with contextlib.redirect_stdout(io.StringIO()):
        for index, block in enumerate(_blocks(name)):
            exec(compile(block, f"{name}#{index}", "exec"), namespace)
    session = namespace["session"]
    assert isinstance(session, Session)
    assert session.events
    assert {type(e) for e in session.events} == {
        StateChangeEvent,
        ReinforcerStartEvent,
        ReinforcerEndEvent,
    }


_START_EVENT_RULE = {
    "docs/en/session.md": "Advancing the clock during delivery (`update` with no new response) changes neither its `timestamp` nor its `potency`.",
    "docs/ja/session.md": "提示中に時刻だけを進めても (新しい反応の無い `update`)、`timestamp` と `potency` は変わりません。",
}


@pytest.mark.parametrize("name", list(_START_EVENT_RULE))
def test_docs_rule_for_the_start_event_during_delivery(name: str) -> None:
    """The page states the rule in one sentence, and ``Session`` follows it."""
    from contingency import from_dsl
    from contingency_dsl import parse

    from experiment_core import ReinforcerStartEvent, Session

    assert _START_EVENT_RULE[name] in (ROOT / name).read_text(encoding="utf-8")

    session = Session(from_dsl(parse("FR 2")))
    session.start(0.0)
    session.update(1.0, 1)
    session.update(2.0, 2)
    session.update(2.5, 2)
    session.update(2.9, 2)
    (event,) = [e for e in session.events if isinstance(e, ReinforcerStartEvent)]
    assert (event.timestamp, event.potency) == (2.0, 1.0)
