"""A NUL byte in the command must be a tool error, not a raised exception.

THE FAILURE
-----------
``exec_bash`` validates its ``cwd`` and returns a structured
``{"ok": False, "error": ...}`` for a bad one.  A command carrying a NUL
byte skipped that boundary: ``subprocess.run(..., shell=True,
executable="/bin/bash")`` raised ``ValueError: embedded null byte`` from
``_fork_exec``, and the exception escaped the tool.  The model got a
traceback instead of a message it could act on, and the audit log
recorded an exception rather than an ``error`` outcome.

PR #16 made NUL bytes impossible to persist and decoded tool OUTPUT
leniently; the command INPUT side is the other half of the same
boundary rule.
"""
import asyncio

from app.agent.tools import exec_bash as exec_bash_mod


def _fake_ctx():
    class Ctx:
        user_id = 1
        conversation_id = "00000000-0000-0000-0000-000000000000"
        agent_name = "testbot"

    return Ctx()


def test_a_nul_in_the_command_returns_a_structured_error(monkeypatch):
    """The command never reaches subprocess.run; the caller gets an error."""
    called = []

    def fake_run(*args, **kwargs):  # pragma: no cover - must not run
        called.append(args)
        raise AssertionError("subprocess.run must not be called for a NUL command")

    monkeypatch.setattr(exec_bash_mod.subprocess, "run", fake_run)
    result = asyncio.run(
        exec_bash_mod.run({"command": "printf 'a\x00b'"}, _fake_ctx())
    )

    assert called == []
    assert result["ok"] is False
    assert "NUL" in result["error"]


def test_a_launch_value_error_is_also_a_structured_error(monkeypatch):
    """Any ValueError from the launch path is returned, never raised."""

    def fake_run(*args, **kwargs):
        raise ValueError("embedded null byte")

    monkeypatch.setattr(exec_bash_mod.subprocess, "run", fake_run)
    result = asyncio.run(exec_bash_mod.run({"command": "true"}, _fake_ctx()))

    assert result["ok"] is False
    assert "error" in result


def test_an_ordinary_command_still_runs():
    result = asyncio.run(exec_bash_mod.run({"command": "printf hello"}, _fake_ctx()))

    assert result["ok"] is True
    assert result["stdout"] == "hello"
