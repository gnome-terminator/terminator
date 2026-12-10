"""Tests for the custom URL handler."""

import os
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

sys.path.insert(0, os.path.realpath(os.path.join(os.path.dirname(__file__), "..")))

from terminatorlib import terminal


@pytest.mark.parametrize("prepare", [False, True])
def test_custom_url_handler_gets_directory_of_its_terminal(monkeypatch, tmp_path, prepare):
    launch = Mock()
    monkeypatch.setattr(terminal.subprocess, "Popen", launch)
    url = "https://example.org/?a=1&b=2"
    pane = SimpleNamespace(
        config={"use_custom_url_handler": True, "custom_url_handler": "/bin/open-link"},
        prepare_url=lambda match: match[0],
    )

    for directory in (tmp_path / "first pane", tmp_path / "second pane"):
        pane.get_cwd = lambda: str(directory)
        terminal.Terminal.open_url(pane, (url, 0) if prepare else url, prepare=prepare)

        args, kwargs = launch.call_args
        assert args == (["/bin/open-link", url],)
        assert kwargs["env"]["TERMINATOR_CWD"] == str(directory)


@pytest.mark.parametrize("get_cwd", [Mock(return_value=None), Mock(side_effect=OSError)])
def test_custom_url_handler_still_runs_when_directory_is_unknown(monkeypatch, get_cwd):
    monkeypatch.setenv("TERMINATOR_CWD", "/inherited")
    launch = Mock()
    monkeypatch.setattr(terminal.subprocess, "Popen", launch)
    pane = SimpleNamespace(
        config={"use_custom_url_handler": True, "custom_url_handler": "/bin/open-link"},
        get_cwd=get_cwd,
    )

    terminal.Terminal.open_url(pane, "https://example.org/")

    launch.assert_called_once()
    assert "TERMINATOR_CWD" not in launch.call_args.kwargs["env"]
    assert os.environ["TERMINATOR_CWD"] == "/inherited"
