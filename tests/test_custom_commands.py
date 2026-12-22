"""Tests for the Custom Commands plugin."""

import os
import sys

import gi
import pytest

sys.path.insert(0, os.path.realpath(os.path.join(os.path.dirname(__file__), "..")))
gi.require_version("Gtk", "3.0")

from terminatorlib.plugins import custom_commands

TMP_FILE = os.path.join(os.sep, "tmp", "term_cmd")


class FakeVte:
    """Terminal widget whose shell writes `answer` to the file, or nothing."""

    def __init__(self, answer=None):
        self.answer = answer
        self.typed = []

    def feed_child(self, data):
        self.typed.append(data)
        if self.answer is not None:
            with open(TMP_FILE, "w") as tmp:
                tmp.write(self.answer)


class FakeTerminal:
    def __init__(self, vte):
        self.vte = vte

    def get_toplevel(self):
        return FakeWindow(self)


class FakeWindow:
    def __init__(self, terminal):
        self.terminal = terminal

    def get_focussed_terminal(self):
        return self.terminal


class FakeTerminator:
    def __init__(self, terminal):
        self.last_focused_term = terminal


class FakeTime:
    """Counts the time slept instead of sleeping, and stops a wait that never ends."""

    def __init__(self):
        self.slept = 0.0

    def sleep(self, seconds):
        self.slept += seconds
        if self.slept > 30:
            raise AssertionError("still waiting for the shell after 30 seconds")


@pytest.fixture
def no_tmp_file():
    if os.path.exists(TMP_FILE):
        os.remove(TMP_FILE)
    yield
    if os.path.exists(TMP_FILE):
        os.remove(TMP_FILE)


@pytest.fixture
def fake_time(monkeypatch):
    clock = FakeTime()
    monkeypatch.setattr(custom_commands, "time", clock)
    return clock


def last_command(monkeypatch, vte):
    terminator = FakeTerminator(FakeTerminal(vte))
    monkeypatch.setattr(custom_commands, "Terminator", lambda: terminator)
    menu = custom_commands.CustomCommandsMenu.__new__(custom_commands.CustomCommandsMenu)
    return menu.get_last_exe_cmd()


def test_last_command_is_read_from_the_shell(monkeypatch, no_tmp_file, fake_time):
    vte = FakeVte(answer="make test\n")

    assert last_command(monkeypatch, vte) == "make test"
    assert len(vte.typed) == 1
    assert not os.path.exists(TMP_FILE)


def test_gives_up_when_the_shell_does_not_answer(monkeypatch, no_tmp_file, fake_time):
    # ssh, vim or any other program in the terminal reads the typed command
    # itself, so the shell never writes the file
    vte = FakeVte(answer=None)

    assert last_command(monkeypatch, vte) == ""
    assert len(vte.typed) == 1
    assert fake_time.slept <= 2.5


def test_ignores_a_file_left_over_from_an_earlier_try(monkeypatch, no_tmp_file, fake_time):
    with open(TMP_FILE, "w") as tmp:
        tmp.write("old command\n")
    vte = FakeVte(answer=None)

    assert last_command(monkeypatch, vte) == ""
