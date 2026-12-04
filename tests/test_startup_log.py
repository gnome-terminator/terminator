# 启动时不再把同一条信号接两次，也不为每个新终端重载插件。
"""Journal noise from a restored window: one value-changed handler per
terminal, URL plugins stay loaded, and VTE 0.68's get_text_range warning
is not printed when the scrollback cache reads the old API."""

from gi.repository import Vte

from terminatorlib.plugin import Plugin, PluginRegistry
from terminatorlib.scrollback import export_vte_text
from terminatorlib.terminal import Terminal
from terminatorlib.terminator import Terminator


class _Probe(Plugin):
    __test__ = False
    capabilities = []

    def __init__(self):
        Plugin.__init__(self)
        self.seen = []

    def attach_terminal(self, terminal):
        self.seen.append(terminal)


def _drop(term):
    try:
        term.close()
    except Exception:
        pass
    try:
        if term in term.terminator.terminals:
            term.terminator.deregister_terminal(term)
    except Exception:
        pass


def test_new_terminal_does_not_reload_plugins_or_double_connect(capfd):
    registry = PluginRegistry()
    probe = _Probe()
    registry.instances['__startup_probe__'] = probe
    terms = []
    try:
        first = Terminal()
        terms.append(first)
        bug = registry.instances.get('LaunchpadBugURLHandler')
        assert bug is not None
        second = Terminal()
        terms.append(second)

        assert registry.instances.get('LaunchpadBugURLHandler') is bug
        assert probe.seen.count(first) == 1
        assert probe.seen.count(second) == 1
        for term in terms:
            assert 'launchpad_bug' in term.matches
            assert 'launchpad_code' in term.matches
            assert 'apturl' in term.matches
            bucket = term.cnxids.cnxids[term._vadjustment]
            assert list(bucket).count('value-changed') == 1
            term._scroll_sample = None
            term._debug_last_vadjustment = None
            term._vadjustment.emit('value-changed')
            assert term._debug_last_vadjustment is not None
            assert term._scroll_sample is not None

        err = capfd.readouterr().err
        assert 'Unable to remove non-existent match' not in err
        assert 'already has a handler for value-changed' not in err
        assert 'Refusing to create duplicate match' not in err
    finally:
        registry.instances.pop('__startup_probe__', None)
        for term in terms:
            _drop(term)
        # A probe left on the borg would see terminals other tests create.
        assert '__startup_probe__' not in PluginRegistry().instances


def test_legacy_text_range_warning_is_not_logged(capfd):
    vte = Vte.Terminal()
    text = export_vte_text(vte, 0, 0, 1, 5, color=True)
    assert isinstance(text, str)
    err = capfd.readouterr().err
    assert 'GArray' not in err
    assert 'vte_terminal_get_text_range' not in err


def test_unload_skips_a_terminal_without_the_match(capfd):
    from terminatorlib.plugin import URLHandler

    class _Handler(URLHandler):
        handler_name = 'startup_log_missing'
        match = 'not-installed'

        def __init__(self):
            Plugin.__init__(self)

    class _Bare(object):
        matches = {}

    bare = _Bare()
    Terminator().terminals.append(bare)
    try:
        _Handler().unload()
        err = capfd.readouterr().err
        assert 'Unable to remove non-existent match' not in err
    finally:
        Terminator().terminals.remove(bare)
