"""The action's named commands: what each runs, in what order, and what is refused.

Four sites call the action with ``command: all``, so its sequence is pinned exactly.
"""

from __future__ import annotations

import subprocess

import pytest
import yaml

from textbook import action, plan
from textbook.roots import engine_root, root


class Recorder(list):
    """The ``textbook.<module>`` argv tails the action runs, recorded instead of run."""

    def __init__(self) -> None:
        super().__init__()
        self.failing: set[str] = set()

    def __call__(self, command, check=False):
        module = command[2].removeprefix("textbook.")
        self.append([module, *command[5:]])
        return subprocess.CompletedProcess(command, 1 if module in self.failing else 0)


@pytest.fixture
def ran(monkeypatch) -> Recorder:
    recorder = Recorder()
    monkeypatch.setattr(action.subprocess, "run", recorder)
    return recorder


def builds() -> list[list[str]]:
    return [["pipeline", "--book", r["book"], "--profile", r["profile"]] for r in plan.rows()]


def test_all_runs_the_whole_sequence_in_order(ran):
    assert action.main(["--root", str(root())]) == 0
    assert builds(), "the fixture site has no book to build"
    assert ran == [
        ["plan"],
        ["scaffold"],
        ["booklet"],
        *builds(),
        ["portal"],
        ["search"],
        ["verify"],
        ["lint"],
    ]


def test_build_stops_before_the_gates_and_check_is_only_the_gates(ran):
    assert action.run("build", root()) == 0
    assert [call[0] for call in ran] == [
        "plan", "scaffold", "booklet", *["pipeline"] * len(builds()), "portal", "search",
    ]
    ran.clear()
    assert action.run("check", root()) == 0
    assert ran == [["verify"], ["lint"]]


def test_every_single_step_is_still_a_command():
    """A caller that passed one step name before this set existed still works."""
    for step in action.STEPS:
        assert action.COMMANDS[step].steps == (step,)
    assert {step for command in action.COMMANDS.values() for step in command.steps} <= set(
        action.STEPS
    )


def test_a_failing_step_stops_the_run_with_its_code(ran):
    ran.failing.add("booklet")
    assert action.run("all", root()) == 1
    assert ran == [["plan"], ["scaffold"], ["booklet"]]


@pytest.mark.parametrize("name", ["deploy", "All", ""])
def test_an_unknown_command_is_refused(ran, capsys, name):
    with pytest.raises(SystemExit) as refused:
        action.main(["--root", str(root()), "--command", name])
    assert refused.value.code == 2
    assert "invalid choice" in capsys.readouterr().err
    assert ran == []


def test_the_action_and_the_contract_document_every_command():
    described = yaml.safe_load((engine_root() / "action.yml").read_text(encoding="utf-8"))
    command_input = described["inputs"]["command"]
    contract = (engine_root() / "docs" / "site-contract.md").read_text(encoding="utf-8")
    assert command_input["default"] == "all"
    for name in action.COMMANDS:
        assert f"`{name}`" in command_input["description"], f"action.yml omits {name}"
        assert f"| `{name}` |" in contract, f"docs/site-contract.md omits {name}"
