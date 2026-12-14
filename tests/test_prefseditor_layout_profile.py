"""r02-1: preserve layout profiles and saved pane settings on refresh."""
import copy

import gi

gi.require_version('Gtk', '3.0')
gi.require_version('Vte', '2.91')

from types import SimpleNamespace

import pytest

from terminatorlib.borg import Borg


@pytest.fixture
def pe(tmp_path, monkeypatch):
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path / 'config'))
    monkeypatch.setenv('XDG_STATE_HOME', str(tmp_path / 'state'))
    monkeypatch.setenv('XDG_CACHE_HOME', str(tmp_path / 'cache'))
    from terminatorlib import optionparse
    state = Borg._Borg__shared_state
    saved = state.get('ConfigBase')
    state.pop('ConfigBase', None)
    old = optionparse.options
    optionparse.options = SimpleNamespace(
        config=str(tmp_path / 'config-file'), profile=None, layout=None,
        command=None, execute=None, working_directory=None,
        forcedtitle=None, forcedicon=None, role=None, geometry=None)
    from terminatorlib import terminal, prefseditor
    editor = None
    try:
        term = terminal.Terminal()
        editor = prefseditor.PrefsEditor(term=term)
        yield editor
    finally:
        if editor is not None and editor.window is not None:
            editor.window.destroy()
        optionparse.options = old
        state.pop('ConfigBase', None)
        if saved is not None:
            state['ConfigBase'] = saved


def _chooser_texts(chooser):
    model = chooser.get_model()
    texts = []
    row = model.get_iter_first()
    while row is not None:
        texts.append(model.get_value(row, 0))
        row = model.iter_next(row)
    return texts


def _terminal_name(layout):
    for name, section in layout.items():
        if section.get('type') == 'Terminal':
            return name
    raise AssertionError('no terminal in layout')


def test_update_profiles_replaces_model(pe):
    editor = pe.layouteditor
    editor.update_profiles()
    editor.update_profiles()
    chooser = pe.builder.get_object('layout_profile_chooser')
    profiles = sorted(pe.config.list_profiles())
    assert _chooser_texts(chooser) == profiles


def test_set_layout_item_selects_saved_profile(pe):
    assert pe.config.add_profile('zeta', None)
    layout = pe.config.layout_get_config('default')
    term_name = _terminal_name(layout)
    layout[term_name]['profile'] = 'zeta'
    editor = pe.layouteditor
    editor.layout_item = None
    editor.update_profiles()
    editor.layout_name = 'default'
    editor.layout_item = term_name
    before = layout[term_name]['profile']
    editor.set_layout_item(term_name)
    chooser = pe.builder.get_object('layout_profile_chooser')
    assert chooser.get_active_text() == 'zeta'
    assert layout[term_name]['profile'] == before == 'zeta'


def test_update_profiles_does_not_clobber_saved_profile(pe):
    assert pe.config.add_profile('zeta', None)
    layout = pe.config.layout_get_config('default')
    term_name = _terminal_name(layout)
    layout[term_name]['profile'] = 'zeta'
    editor = pe.layouteditor
    editor.layout_name = 'default'
    editor.layout_item = term_name
    editor.update_profiles()
    chooser = pe.builder.get_object('layout_profile_chooser')
    assert chooser.get_active_text() == 'zeta'
    assert layout[term_name]['profile'] == 'zeta'
    editor.update_profiles()
    assert layout[term_name]['profile'] == 'zeta'
    assert chooser.get_active_text() == 'zeta'


def test_update_profiles_missing_name_does_not_raise(pe):
    layout = pe.config.layout_get_config('default')
    term_name = _terminal_name(layout)
    layout[term_name]['profile'] = 'gone'
    editor = pe.layouteditor
    editor.layout_name = 'default'
    editor.layout_item = term_name
    editor.update_profiles()
    assert layout[term_name]['profile'] == 'gone'


_RUNTIME_ID_KEYS = ('uuid', 'last_active_term', 'last_maximised_term',
                    'maximised_pane')


def _install_layout(pe, name, layout):
    """Select a named layout, then store a clean copy of its template."""
    placeholder = {
        'window0': {'type': 'Window', 'parent': ''},
        'child1': {'type': 'Terminal', 'parent': 'window0'},
    }
    assert pe.config.add_layout(name, placeholder)
    tree = pe.builder.get_object('layoutlist')
    row = tree.get_model().append([name, True])
    tree.get_selection().select_iter(row)
    assert pe.config.replace_layout(name, copy.deepcopy(layout))


def _refresh(pe, live, repeats=2):
    from terminatorlib.terminator import Terminator

    def describe(*_args, **_kwargs):
        return copy.deepcopy(live)

    Terminator().describe_layout = describe
    try:
        for _count in range(repeats):
            pe.on_layoutrefreshbutton_clicked(None)
    finally:
        del Terminator().describe_layout


def _assert_no_runtime_ids(layout):
    for section in layout.values():
        if isinstance(section, dict):
            for key in _RUNTIME_ID_KEYS:
                assert key not in section


def test_layout_refresh_same_topology_keeps_pane_settings(pe):
    """UUID-free string orders round-trip; runtime ids are not saved."""
    assert pe.config.add_profile('zeta', None)
    assert pe.config.add_profile('other', None)
    pe.layouteditor.update_profiles()
    saved = {
        'child0': {'type': 'Window', 'parent': '', 'order': '0'},
        'terminal1': {
            'type': 'Terminal', 'parent': 'child0', 'order': '0',
            'command': 'vim', 'directory': '/src', 'profile': 'zeta',
        },
        'child2': {'type': 'Window', 'parent': '', 'order': '0'},
        'child3': {
            'type': 'Notebook', 'parent': 'child2', 'order': '0',
            'labels': ['a', 'b'],
        },
        'terminal4': {
            'type': 'Terminal', 'parent': 'child3', 'order': '0',
            'command': '', 'directory': '', 'profile': '',
        },
        'terminal5': {
            'type': 'Terminal', 'parent': 'child3', 'order': '1',
            'command': 'htop', 'directory': '/var', 'profile': 'other',
        },
    }
    live = {
        'child0': {
            'type': 'Window', 'parent': '', 'order': 0,
            'size': [111, 222], 'last_active_term': 'uuid-win',
        },
        'terminal1': {
            'type': 'Terminal', 'parent': 'child0', 'order': 0,
            'uuid': 'uuid-a', 'profile': 'other',
        },
        'child2': {'type': 'Window', 'parent': '', 'order': 0},
        'child3': {
            'type': 'Notebook', 'parent': 'child2', 'order': 0,
            'labels': ['a', 'b'], 'last_active_term': ['uuid-b', 'uuid-c'],
        },
        'terminal4': {
            'type': 'Terminal', 'parent': 'child3', 'order': 0,
            'uuid': 'uuid-b', 'profile': 'zeta', 'maximised_pane': 'True',
        },
        'terminal5': {
            'type': 'Terminal', 'parent': 'child3', 'order': 1,
            'uuid': 'uuid-c',
        },
    }
    _install_layout(pe, 'roundtrip', saved)
    _refresh(pe, live)
    got = pe.config.layout_get_config('roundtrip')
    _assert_no_runtime_ids(got)
    assert got['child0']['size'] == [111, 222]
    assert got['terminal1']['order'] == 0
    assert isinstance(got['terminal1']['order'], int)
    assert got['terminal5']['order'] == 1
    assert got['terminal1']['command'] == 'vim'
    assert got['terminal1']['directory'] == '/src'
    assert got['terminal1']['profile'] == 'zeta'
    assert got['terminal4']['command'] == ''
    assert got['terminal4']['directory'] == ''
    assert got['terminal4']['profile'] == ''
    assert got['terminal5']['command'] == 'htop'
    assert got['terminal5']['directory'] == '/var'
    assert got['terminal5']['profile'] == 'other'


def test_layout_refresh_changed_topology_does_not_move_command(pe):
    """A new pane does not inherit a command; a unique live uuid may."""
    assert pe.config.add_profile('zeta', None)
    assert pe.config.add_profile('from-live', None)
    pe.layouteditor.update_profiles()
    saved = {
        'child0': {'type': 'Window', 'parent': '', 'order': '0'},
        'terminal1': {
            'type': 'Terminal', 'parent': 'child0', 'order': '0',
            'uuid': 'legacy-1',
            'command': 'vim', 'directory': '/src', 'profile': 'zeta',
        },
    }
    live = {
        'child0': {'type': 'Window', 'parent': '', 'order': 0},
        'child1': {'type': 'HPaned', 'parent': 'child0', 'order': 0},
        'terminal1': {
            'type': 'Terminal', 'parent': 'child1', 'order': 0,
            'uuid': 'brand-new', 'profile': 'from-live',
        },
        'terminal2': {
            'type': 'Terminal', 'parent': 'child1', 'order': 1,
            'uuid': 'legacy-1',
        },
    }
    _install_layout(pe, 'changed', saved)
    _refresh(pe, live)
    got = pe.config.layout_get_config('changed')
    _assert_no_runtime_ids(got)
    assert got['child1']['type'] == 'HPaned'
    assert got['terminal1']['profile'] == 'from-live'
    assert 'command' not in got['terminal1']
    assert 'directory' not in got['terminal1']
    assert got['terminal2']['command'] == 'vim'
    assert got['terminal2']['directory'] == '/src'
    assert got['terminal2']['profile'] == 'zeta'


def test_layout_refresh_same_shape_swap_follows_uuid(pe):
    """Swapped slots keep each saved uuid's command, not the old key."""
    assert pe.config.add_profile('zeta', None)
    assert pe.config.add_profile('other', None)
    pe.layouteditor.update_profiles()
    saved = {
        'child0': {'type': 'Window', 'parent': '', 'order': '0'},
        'child1': {'type': 'HPaned', 'parent': 'child0', 'order': '0'},
        'terminal2': {
            'type': 'Terminal', 'parent': 'child1', 'order': '0',
            'uuid': 'u-vim', 'command': 'vim', 'directory': '/src',
            'profile': 'zeta',
        },
        'terminal3': {
            'type': 'Terminal', 'parent': 'child1', 'order': '1',
            'uuid': 'u-htop', 'command': 'htop', 'directory': '/var',
            'profile': 'other',
        },
    }
    live = {
        'child0': {'type': 'Window', 'parent': '', 'order': 0},
        'child1': {'type': 'HPaned', 'parent': 'child0', 'order': 0},
        'terminal2': {
            'type': 'Terminal', 'parent': 'child1', 'order': 0,
            'uuid': 'u-htop',
        },
        'terminal3': {
            'type': 'Terminal', 'parent': 'child1', 'order': 1,
            'uuid': 'u-vim',
        },
    }
    _install_layout(pe, 'swapped', saved)
    _refresh(pe, live)
    got = pe.config.layout_get_config('swapped')
    _assert_no_runtime_ids(got)
    assert got['terminal2']['command'] == 'htop'
    assert got['terminal2']['directory'] == '/var'
    assert got['terminal2']['profile'] == 'other'
    assert got['terminal3']['command'] == 'vim'
    assert got['terminal3']['directory'] == '/src'
    assert got['terminal3']['profile'] == 'zeta'


def test_layout_refresh_bad_order_still_matches_uuid(pe):
    """A superscript order is not a slot, and does not block a uuid."""
    assert pe.config.add_profile('zeta', None)
    pe.layouteditor.update_profiles()
    saved = {
        'child0': {'type': 'Window', 'parent': '', 'order': '0'},
        'terminal1': {
            'type': 'Terminal', 'parent': 'child0', 'order': '²',
            'uuid': 'legacy-1', 'command': 'vim', 'directory': '/src',
            'profile': 'zeta',
        },
    }
    live = {
        'child0': {'type': 'Window', 'parent': '', 'order': 0},
        'terminal1': {
            'type': 'Terminal', 'parent': 'child0', 'order': '²',
            'uuid': 'legacy-1',
        },
    }
    _install_layout(pe, 'badorder', saved)
    _refresh(pe, live, repeats=1)
    got = pe.config.layout_get_config('badorder')
    _assert_no_runtime_ids(got)
    assert got['terminal1']['command'] == 'vim'
    assert got['terminal1']['directory'] == '/src'
    assert got['terminal1']['profile'] == 'zeta'
