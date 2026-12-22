"""Tests for mouse button handling in the terminal."""

import os
import sys

import gi
import pytest

sys.path.insert(0, os.path.realpath(os.path.join(os.path.dirname(__file__), "..")))
gi.require_version("Gtk", "3.0")
gi.require_version("Vte", "2.91")

from gi.repository import Gdk, Vte

from terminatorlib.terminal import Terminal

PRESS = Gdk.EventType.BUTTON_PRESS
DOUBLE = Gdk.EventType._2BUTTON_PRESS
TRIPLE = Gdk.EventType._3BUTTON_PRESS


class FakeEvent:
    """Button event with the fields used by on_buttonpress."""

    def __init__(self, button, event_type, state=0):
        self.button = button
        self.type = event_type
        self.state = state

    def get_state(self):
        return self.state


class FakeWidget:
    """Widget receiving the click."""

    def grab_focus(self):
        pass


class FakeTerminal:
    """Terminal recording pastes and menu popups."""

    MOUSEBUTTON_LEFT = Terminal.MOUSEBUTTON_LEFT
    MOUSEBUTTON_MIDDLE = Terminal.MOUSEBUTTON_MIDDLE
    MOUSEBUTTON_RIGHT = Terminal.MOUSEBUTTON_RIGHT

    def __init__(self, putty_paste_style=False):
        self.config = {
            "putty_paste_style": putty_paste_style,
            "putty_paste_style_source_clipboard": False,
            "link_single_click": False,
        }
        self.vte = object()
        self.pastes = 0
        self.popups = 0

    def paste_clipboard(self, primary=False, mouse=False):
        self.pastes += 1

    def popup_menu(self, widget, event):
        self.popups += 1


@pytest.fixture(autouse=True)
def vte_ignores_clicks(monkeypatch):
    """Act as if no application asked for mouse events."""
    monkeypatch.setattr(Vte.Terminal, "do_button_press_event", lambda vte, event: False)


def click(terminal, button, event_types, state=0):
    for event_type in event_types:
        Terminal.on_buttonpress(terminal, FakeWidget(), FakeEvent(button, event_type, state))


@pytest.mark.parametrize("state", [0, Gdk.ModifierType.SHIFT_MASK], ids=["plain", "shift"])
@pytest.mark.parametrize("event_types, expected", [
    ([PRESS], 1),
    ([PRESS, PRESS, DOUBLE], 2),
    ([PRESS, PRESS, DOUBLE, PRESS, TRIPLE], 3),
], ids=["single", "double", "triple"])
def test_middle_click_pastes_once_per_press(event_types, expected, state):
    """A quick double or triple middle click pastes once per click."""
    terminal = FakeTerminal()

    click(terminal, Terminal.MOUSEBUTTON_MIDDLE, event_types, state)

    assert terminal.pastes == expected


def test_putty_style_right_click_pastes_once_per_press():
    """With PuTTY style paste, a quick double right click pastes twice."""
    terminal = FakeTerminal(putty_paste_style=True)

    click(terminal, Terminal.MOUSEBUTTON_RIGHT, [PRESS, PRESS, DOUBLE])

    assert terminal.pastes == 2
    assert terminal.popups == 0


def test_right_click_opens_menu_once_per_press():
    """A quick double right click shows the menu once per click."""
    terminal = FakeTerminal()

    click(terminal, Terminal.MOUSEBUTTON_RIGHT, [PRESS, PRESS, DOUBLE])

    assert terminal.popups == 2
    assert terminal.pastes == 0
