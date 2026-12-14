#  TerminatorConfig - layered config classes
#  Copyright (C) 2006-2010  cmsj@tenshu.net
#
#  This program is free software; you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation, version 2 only.
#
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU General Public License for more details.
#
#  You should have received a copy of the GNU General Public License
#  along with this program; if not, write to the Free Software
#  Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA 02110-1301 USA

"""Terminator by Chris Jones <cmsj@tenshu.net>

Classes relating to configuration

>>> DEFAULTS['global_config']['focus']
'click'
>>> config = Config()
>>> config['focus'] = 'sloppy'
>>> config['focus']
'sloppy'
>>> DEFAULTS['global_config']['focus']
'click'
>>> config2 = Config()
>>> config2['focus']
'sloppy'
>>> config2['focus'] = 'click'
>>> config2['focus']
'click'
>>> config['focus']
'click'
>>> config['geometry_hinting'].__class__.__name__
'bool'
>>> plugintest = {}
>>> plugintest['foo'] = 'bar'
>>> config.plugin_set_config('testplugin', plugintest)
>>> config.plugin_get_config('testplugin')
{'foo': 'bar'}
>>> config.plugin_get('testplugin', 'foo')
'bar'
>>> config.plugin_get('testplugin', 'foo', 'new')
'bar'
>>> config.plugin_get('testplugin', 'algo')
Traceback (most recent call last):
...
KeyError: 'ConfigBase::get_item: unknown key algo'
>>> config.plugin_get('testplugin', 'algo', 1)
1
>>> config.plugin_get('anothertestplugin', 'algo', 500)
500
>>> config.get_profile()
'default'
>>> config.set_profile('my_first_new_testing_profile')
>>> config.get_profile()
'my_first_new_testing_profile'
>>> config.del_profile('my_first_new_testing_profile')
>>> config.get_profile()
'default'
>>> config.list_profiles().__class__.__name__
'list'
>>> config.options_set({})
>>> config.options_get()
{}
>>> 

"""

import os
import shutil
from copy import copy
from configobj import ConfigObj, flatten_errors
from validate import Validator
from .borg import Borg
from .util import dbg, err, DEBUG, get_system_config_dir, get_config_dir, dict_diff, update_config_to_cell_height

from gi.repository import Gio

DEFAULTS = {
        'global_config':   {
            'dbus'                  : True,
            'focus'                 : 'click',
            'handle_size'           : 1,
            'geometry_hinting'      : False,
            'window_state'          : 'normal',
            'borderless'            : False,
            'extra_styling'         : True,
            'tab_position'          : 'left',
            'broadcast_default'     : 'group',
            'close_button_on_tab'   : True,
            'scroll_tabbar'         : True,
            'homogeneous_tabbar'    : True,
            'hide_from_taskbar'     : False,
            'always_on_top'         : False,
            'hide_on_lose_focus'    : False,
            'sticky'                : False,
            'use_custom_url_handler': False,
            'custom_url_handler'    : '',
            'inactive_color_offset': 0.8,
            'inactive_bg_color_offset': 1.0,
            'enabled_plugins'       : ['LaunchpadBugURLHandler',
                                       'LaunchpadCodeURLHandler',
                                       'APTURLHandler'],
            'ask_before_closing'    : 'multiple_terminals',
            'restore_last_session'  : True,
            'session_save_delay_ms' : 1500,
            'session_file'          : '',
            'close_confirm_ignore'  : ['gitstatusd', 'ssh-agent', 'gpg-agent', 'dbus-daemon'],
            'titlebar_buttons'      : True,
            'titlebar_show_icon'    : False,
            'titlebar_density'      : 'standard',
            'pane_accent_color'     : '#3fb950',
            'pane_overlay_maximise' : True,
            'pane_animation_expand_ms': 200,
            'pane_animation_restore_ms': 160,
            'reduce_motion'         : 'system',
            'auto_font_scale'       : True,
            'auto_font_scale_show_badge': True,
            'auto_font_scale_tiers' : ['1.0', '0.9', '0.8'],
            'reading_measure_min_cols': 60,
            'reading_measure_ideal_cols': 0,
            'auto_font_scale_min_rows': 8,
            'auto_font_scale_hysteresis': 0.08,
            'auto_font_scale_delay_ms': 150,
            'always_split_with_profile': False,
            'balance_on_split'      : True,
            'putty_paste_style'     : False,
            'putty_paste_style_source_clipboard': False,
            'disable_mouse_paste'   : False,
            'smart_copy'            : True,
            'clear_select_on_copy'  : False,
            'cell_width'            : 1.0,
            'cell_height'           : 1.0,
            'case_sensitive'        : False,
            'search_whole_word'     : False,
            'search_regex'          : False,
            'search_wrap'           : True,
            'invert_search'         : False,
            'link_single_click'     : False,
            'title_at_bottom'       : False,
            # Desktop window title: 'focused' follows the last-focused
            # terminal (OSC titles from other panes are ignored);
            # 'fixed' always shows window_title_fixed.
            'window_title_mode'     : 'focused',
            'window_title_fixed'    : 'TerminatorX',
            'detachable_tabs'       : True,

            'new_tab_after_current_tab': False,
            # light: white header bar (traffic-light buttons stay the
            # theme's light set). auto follows the terminal background,
            # which turns the header dark on the deep-teal profile.
            'window_decoration_style': 'light',

            # Scrollback text cache (module B) — defaults ON
            'scrollback_cache'            : True,
            'scrollback_cache_color'      : True,
            'scrollback_cache_lines'      : 2000,
            'scrollback_cache_interval_s' : 20,
            'scrollback_cache_max_kb'     : 512,
            'scrollback_cache_total_mb'   : 20,
            'scrollback_cache_ttl_days'   : 7,
            'scrollback_cache_exclude_profiles': [],
            'scrollback_cache_exclude_commands': [],
        },
        'keybindings': {
            'zoom'             : '',
            'unzoom'           : '',
            'maximise'         : '<Shift><Control>Return',
            'open_debug_tab'   : '',
            'zoom_in'          : '<Control>plus',
            'zoom_out'         : '<Control>minus',
            'zoom_normal'      : '<Control>0',
			'zoom_in_all'	   : '',
			'zoom_out_all'	   : '',
			'zoom_normal_all'  : '',
            'new_tab'          : '<Shift><Control>t',
            'cycle_next'       : '<Control>Tab',
            'cycle_prev'       : '<Shift><Control>Tab',
            'go_next'          : '<Shift><Control>n',
            'go_prev'          : '<Shift><Control>p',
            'go_up'            : '<Alt>Up',
            'go_down'          : '<Alt>Down',
            'go_left'          : '<Alt>Left',
            'go_right'         : '<Alt>Right',
            'rotate_cw'        : '<Super>r',
            'rotate_ccw'       : '<Super><Shift>r',
            'split_auto'      :  '<Shift><Control>a',
            'split_horiz'      : '<Shift><Control>o',
            'split_vert'       : '<Shift><Control>e',
            'balance_panes'    : '<Shift><Control>b',
            'close_term'       : '<Shift><Control>w',
            'copy'             : '<Shift><Control>c',
            'paste'            : '<Shift><Control>v',
            'paste_selection'  : '',
            'send_newline'     : '<Shift>Return',
            'toggle_scrollbar' : '<Shift><Control>s',
            'search'           : '<Shift><Control>f',
            'page_up'          : '',
            'page_down'        : '',
            'page_up_half'     : '',
            'page_down_half'   : '',
            'line_up'          : '',
            'line_down'        : '',
            'close_window'     : '<Shift><Control>q',
            'resize_up'        : '<Shift><Control>Up',
            'resize_down'      : '<Shift><Control>Down',
            'resize_left'      : '<Shift><Control>Left',
            'resize_right'     : '<Shift><Control>Right',
            'move_tab_right'   : '<Shift><Control>Page_Down',
            'move_tab_left'    : '<Shift><Control>Page_Up',
            'toggle_zoom'      : '<Shift><Control>x',
            'scaled_zoom'      : '<Shift><Control>z',
            'restore_maximised': '<Shift>Escape',
            'next_tab'         : '<Control>Page_Down',
            'prev_tab'         : '<Control>Page_Up',
            'switch_to_tab_1'  : '',
            'switch_to_tab_2'  : '',
            'switch_to_tab_3'  : '',
            'switch_to_tab_4'  : '',
            'switch_to_tab_5'  : '',
            'switch_to_tab_6'  : '',
            'switch_to_tab_7'  : '',
            'switch_to_tab_8'  : '',
            'switch_to_tab_9'  : '',
            'switch_to_tab_10' : '',
            'full_screen'      : 'F11',
            'reset'            : '<Shift><Control>r',
            'reset_clear'      : '<Shift><Control>g',
            'hide_window'      : '<Shift><Control><Alt>a',
            'create_group'     : '',
            'group_all'        : '<Super>g',
            'group_all_toggle' : '',
            'ungroup_all'      : '<Shift><Super>g',
            'group_win'        : '',
            'group_win_toggle' : '',
            'ungroup_win'      : '<Shift><Super>w',
            'group_tab'        : '<Super>t',
            'group_tab_toggle' : '',
            'ungroup_tab'      : '<Shift><Super>t',
            'new_window'       : '<Shift><Control>i',
            'new_terminator'   : '<Super>i',
            'broadcast_off'    : '',
            'broadcast_group'  : '',
            'broadcast_all'    : '',
            'insert_number'    : '<Super>1',
            'insert_padded'    : '<Super>0',
            'edit_window_title': '<Control><Alt>w',
            'edit_tab_title'   : '<Control><Alt>a',
            'edit_terminal_title': '<Control><Alt>x',
            'layout_launcher'  : '<Alt>l',
            'next_profile'     : '',
            'previous_profile' : '', 
            'preferences'      : '',
            'preferences_keybindings' : '<Control><Shift>k',
            'help'             : 'F1',
            'detach_tab'       : '<Shift><Control>d'
        },
        'profiles': {
            'default':  {
                'allow_bold'            : True,
                'audible_bell'          : False,
                'visible_bell'          : False,
                'urgent_bell'           : False,
                'icon_bell'             : True,
                'attention_on_bell'     : False,
                'background_color'      : '#163841',
                'background_darkness'   : 0.5,
                'background_type'       : 'solid',
                'background_image'      : '',
                'background_image_mode' : 'stretch_and_fill',
                'background_image_span_window': False,
                'background_image_align_horiz': 'center',
                'background_image_align_vert' : 'middle',
                'background_blur'       : False,
                'backspace_binding'     : 'ascii-del',
                'delete_binding'        : 'escape-sequence',
                'cursor_blink'          : True,
                'cursor_shape'          : 'block',
                'cursor_fg_color'       : '',
                'cursor_bg_color'       : '',
                'cursor_color_default'  : True,
                'term'                  : 'xterm-256color',
                'colorterm'             : 'truecolor',
                'font'                  : 'Mono 10',
                'foreground_color'      : '#c6d3d5',
                'show_titlebar'         : True,
                'scrollbar_position'    : "right",
                'scrollbar_hide_in_alt_screen': True,
                'scroll_on_keystroke'   : True,
                'scroll_on_output'      : False,
                'scrollback_lines'      : 500,
                'scrollback_infinite'   : False,
                'disable_mousewheel_zoom': False,
                'exit_action'           : 'close',
                'palette'               : '#000000:#cc0000:#4e9a06:#c4a000:\
#3465a4:#75507b:#06989a:#d3d7cf:#555753:#ef2929:#8ae234:#fce94f:\
#729fcf:#ad7fa8:#34e2e2:#eeeeec',
                'word_chars'            : '-,./?%&#:_',
                'mouse_autohide'        : True,
                'login_shell'           : False,
                'use_custom_command'    : False,
                'custom_command'        : '',
                'use_system_font'       : True,
                'use_theme_colors'      : False,
                'bold_is_bright'        : False,
                'force_no_bell'         : False,
                'copy_on_selection'     : False,
                'split_to_group'        : False,
                'autoclean_groups'      : True,
                'http_proxy'            : '',
                # Titlebar
                'title_hide_sizetext'     : False,
                # White bars, same as the window header. The focus ring
                # uses this background; the receive (group/broadcast)
                # colour stays distinct.
                'title_transmit_fg_color' : '#1d1d1f',
                'title_transmit_bg_color' : '#ffffff',
                'title_receive_fg_color'  : '#ffffff',
                'title_receive_bg_color'  : '#0076c9',
                'title_inactive_fg_color' : '#6e6e73',
                'title_inactive_bg_color' : '#ffffff',
                'title_use_system_font'   : True,
                'title_font'              : 'Sans 9'
            },
        },
        'layouts': {
                'default': {
                    'window0': {
                        'type': 'Window',
                        'parent': ''
                        },
                    'child1': {
                        'type': 'Terminal',
                        'parent': 'window0'
                        }
                    }
                },
        'plugins': {
        },
}

class Config(object):
    """Class to provide a slightly richer config API above ConfigBase"""
    base = None
    profile = None
    system_mono_font = None
    system_prop_font = None
    system_focus = None
    inhibited = None
    
    def __init__(self, profile='default'):
        self.base = ConfigBase()
        self.set_profile(profile)
        self.inhibited = False
        self.connect_gsetting_callbacks()

    def __getitem__(self, key, default=None):
        """Look up a configuration item"""
        return(self.base.get_item(key, self.profile, default=default))

    def __setitem__(self, key, value):
        """Set a particular configuration item"""
        return(self.base.set_item(key, value, self.profile))

    def get_profile(self):
        """Get our profile"""
        return(self.profile)

    def get_profile_by_name(self, profile):
        """Get the profile with the specified name"""
        return(self.base.profiles[profile])

    def set_profile(self, profile, force=False):
        """Set our profile (which usually means change it)"""
        options = self.options_get()
        if not force and options and options.profile and profile == 'default':
            dbg('overriding default profile to %s' % options.profile)
            profile = options.profile
        dbg('Changing profile to %s' % profile)
        self.profile = profile
        if profile not in self.base.profiles:
            dbg('%s does not exist, creating' % profile)
            self.base.profiles[profile] = copy(DEFAULTS['profiles']['default'])

    def add_profile(self, profile, toclone):
        """Add a new profile"""
        return(self.base.add_profile(profile, toclone))

    def del_profile(self, profile):
        """Delete a profile"""
        if profile == 'default':
            return
        if profile == self.profile:
            # FIXME: We should solve this problem by updating terminals when we
            # remove a profile
            err('Config::del_profile: Deleting in-use profile %s.' % profile)
            self.set_profile('default')
        if profile in self.base.profiles:
            del(self.base.profiles[profile])
        options = self.options_get()
        if options and options.profile == profile:
            options.profile = None
            self.options_set(options)

    def rename_profile(self, profile, newname):
        """Rename a profile. Return False when the rename is refused."""
        if profile not in self.base.profiles:
            return False
        if newname == profile:
            return True
        if profile == 'default':
            return False
        from .configjson import JSON_PROFILE_NAME
        if newname == JSON_PROFILE_NAME or newname in self.base.profiles:
            return False
        self.base.profiles[newname] = self.base.profiles[profile]
        del self.base.profiles[profile]
        if profile == self.profile:
            self.profile = newname
        return True

    def list_profiles(self):
        """List all configured profiles"""
        return(list(self.base.profiles.keys()))

    def add_layout(self, name, layout):
        """Add a new layout"""
        return(self.base.add_layout(name, layout))

    def replace_layout(self, name, layout):
        """Replace an existing layout"""
        return(self.base.replace_layout(name, layout)) 

    def del_layout(self, layout):
        """Delete a layout"""
        if layout in self.base.layouts:
            del(self.base.layouts[layout])

    def rename_layout(self, layout, newname):
        """Rename a layout. Return False when the rename is refused."""
        if layout not in self.base.layouts:
            return False
        if newname == layout:
            return True
        from .configjson import JSON_LAYOUT_NAME
        if (newname in (JSON_LAYOUT_NAME, '__last_session__') or
                newname in self.base.layouts):
            return False
        self.base.layouts[newname] = self.base.layouts[layout]
        del self.base.layouts[layout]
        return True

    def list_layouts(self):
        """List all configured layouts"""
        return([name for name in self.base.layouts.keys()
                if name not in ('__last_session__', '__internal_json_layout__')])

    def connect_gsetting_callbacks(self):
        """Get system settings and create callbacks for changes"""
        dbg("GSetting connects for system changes")
        # Have to preserve these to self, or callbacks don't happen.
        # Gio.Settings.new() aborts the process (g_error) if the schema is
        # not installed, so only connect to schemas that exist.
        source = Gio.SettingsSchemaSource.get_default()
        def _has_schema(schema_id):
            return source is not None and source.lookup(schema_id, True) is not None
        if _has_schema('org.gnome.desktop.interface'):
            self.gsettings_interface=Gio.Settings.new('org.gnome.desktop.interface')
            self.gsettings_interface.connect("changed::font-name", self.on_gsettings_change_event)
            self.gsettings_interface.connect("changed::monospace-font-name", self.on_gsettings_change_event)
        else:
            dbg('gsettings schema org.gnome.desktop.interface missing; skipping')
        if _has_schema('org.gnome.desktop.wm.preferences'):
            self.gsettings_wm=Gio.Settings.new('org.gnome.desktop.wm.preferences')
            self.gsettings_wm.connect("changed::focus-mode", self.on_gsettings_change_event)
        else:
            dbg('gsettings schema org.gnome.desktop.wm.preferences missing; skipping')

    def get_system_prop_font(self):
        """Look up the system font"""
        if self.system_prop_font is not None:
            return(self.system_prop_font)
        elif 'org.gnome.desktop.interface' not in Gio.Settings.list_schemas():
            return
        else:
            gsettings=Gio.Settings.new('org.gnome.desktop.interface')
            value = gsettings.get_value('font-name')
            if value:
                self.system_prop_font = value.get_string()
            else:
                self.system_prop_font = "Sans 10"
            return(self.system_prop_font)

    def get_system_mono_font(self):
        """Look up the system font"""
        if self.system_mono_font is not None:
            return self.system_mono_font

        if os.uname().sysname == 'Darwin':
            self.system_mono_font = "Menlo 11"
            return self.system_mono_font
        elif 'org.gnome.desktop.interface' not in Gio.Settings.list_schemas():
            return None
        else:
            gsettings=Gio.Settings.new('org.gnome.desktop.interface')
            value = gsettings.get_value('monospace-font-name')
            if value:
                self.system_mono_font = value.get_string()
            else:
                self.system_mono_font = "Mono 10"
            return self.system_mono_font

    def get_system_focus(self):
        """Look up the system focus setting"""
        if self.system_focus is not None:
            return(self.system_focus)
        elif 'org.gnome.desktop.wm.preferences' not in Gio.Settings.list_schemas():
            return
        else:
            gsettings=Gio.Settings.new('org.gnome.desktop.wm.preferences')
            value = gsettings.get_value('focus-mode')
            if value:
                self.system_focus = value.get_string()
            return(self.system_focus)

    def on_gsettings_change_event(self, settings, key):
        """Handle a gsetting change event"""
        dbg('GSetting change event received. Invalidating caches')
        self.system_focus = None
        self.system_font = None
        self.system_mono_font = None
        # Need to trigger a reconfigure to change active terminals immediately
        if "Terminator" not in globals():
            from .terminator import Terminator
        Terminator().reconfigure()

    def save(self):
        """Cause ConfigBase to save our config to file"""
        if self.inhibited is True:
            return(True)
        else:
            return(self.base.save())

    def inhibit_save(self):
        """Prevent calls to save() being honoured"""
        self.inhibited = True

    def uninhibit_save(self):
        """Allow calls to save() to be honoured"""
        self.inhibited = False

    def options_set(self, options):
        """Set the command line options"""
        self.base.command_line_options = options

    def options_get(self):
        """Get the command line options"""
        return(self.base.command_line_options)

    def plugin_get(self, pluginname, key, default=None):
        """Get a plugin config value, if doesn't exist
            return default if specified
        """
        return(self.base.get_item(key, plugin=pluginname, default=default))

    def plugin_set(self, pluginname, key, value):
        """Set a plugin config value"""
        return(self.base.set_item(key, value, plugin=pluginname))

    def plugin_get_config(self, plugin):
        """Return a whole config tree for a given plugin"""
        return(self.base.get_plugin(plugin))

    def plugin_set_config(self, plugin, tree):
        """Set a whole config tree for a given plugin"""
        return(self.base.set_plugin(plugin, tree))

    def plugin_del_config(self, plugin):
        """Delete a whole config tree for a given plugin"""
        return(self.base.del_plugin(plugin))

    def layout_get_config(self, layout):
        """Return a layout"""
        return(self.base.get_layout(layout))

    def layout_set_config(self, layout, tree):
        """Set a layout"""
        return(self.base.set_layout(layout, tree))

    def copy_layout_item(self, src_layout, dst_layout, item):
        def uuid_of(section):
            raw = section.get('uuid', None)
            if raw is None:
                return None
            text = str(raw)
            if text == '':
                return None
            return text

        items = {}
        for child in src_layout:
            section = src_layout[child]
            if section.get('type', None) != 'Terminal':
                continue
            uid = uuid_of(section)
            if uid is not None and item in section:
                items[uid] = section[item]

        dbg("items to be copied:%s" % items)
        for child in dst_layout:
            section = dst_layout[child]
            if section.get('type', None) != 'Terminal':
                continue
            uid = uuid_of(section)
            if uid is not None and uid in items:
                dbg("update layout item:(%s) with value:(%s)"
                                            % (item, items[uid]))
                section[item] = items[uid]

    def preserve_layout_pane_settings(self, src_layout, dst_layout):
        """Copy command, directory and profile onto a refreshed layout.

        A uuid present on exactly one terminal on each side is copied
        first, whatever the shape. A pane with no uuid keeps its node key
        only when every key has the same type, parent and integer order
        and that destination was not already taken. A nonempty uuid that
        is missing or duplicated is never placed by key.
        """
        fields = ('command', 'directory', 'profile')

        def parent_of(section):
            parent = section.get('parent', '')
            return '' if parent is None else str(parent)

        def order_int(raw):
            # ASCII digits only. str.isdigit() accepts superscripts such
            # as '²', and int() then raises ValueError.
            if isinstance(raw, bool):
                return None
            if isinstance(raw, int):
                return raw
            if not isinstance(raw, str):
                return None
            text = raw.strip()
            sign = -1 if text.startswith('-') else 1
            body = text[1:] if sign < 0 else text
            if not body or any(ch < '0' or ch > '9' for ch in body):
                return None
            return sign * int(body)

        def uuid_of(section):
            raw = section.get('uuid', None)
            if raw is None:
                return None
            text = str(raw)
            return text or None

        def terminals(layout):
            for key, section in layout.items():
                if (isinstance(section, dict) and
                        section.get('type') == 'Terminal'):
                    yield key, section

        def unique_uuids(layout):
            found, banned = {}, set()
            for key, section in terminals(layout):
                uid = uuid_of(section)
                if not uid:
                    continue
                if uid in found or uid in banned:
                    banned.add(uid)
                    found.pop(uid, None)
                else:
                    found[uid] = (key, section)
            return found

        def signature(layout):
            """node key -> (type, parent, order). Roots are order 0.

            None when a non-root order is not an integer, so positional
            matching is skipped and an exact uuid can still apply.
            """
            if not isinstance(layout, dict):
                return None
            parts = {}
            for key, section in layout.items():
                if not isinstance(section, dict):
                    return None
                parent = parent_of(section)
                if parent == '':
                    order = 0
                else:
                    order = order_int(section.get('order', None))
                    if order is None:
                        return None
                parts[key] = (section.get('type'), parent, order)
            return parts

        def copy_present(src, dst):
            for item in fields:
                if item in src:
                    dst[item] = src[item]

        if not isinstance(src_layout, dict) or not isinstance(dst_layout, dict):
            return
        taken = set()
        dst_ids = unique_uuids(dst_layout)
        for uid, (_src_key, src) in unique_uuids(src_layout).items():
            dst_hit = dst_ids.get(uid)
            if dst_hit is None:
                continue
            dst_key, dst = dst_hit
            copy_present(src, dst)
            taken.add(dst_key)
        src_sig = signature(src_layout)
        dst_sig = signature(dst_layout)
        if src_sig is None or src_sig != dst_sig:
            return
        for key, section in terminals(src_layout):
            if uuid_of(section) or key in taken:
                continue
            dst = dst_layout.get(key)
            if isinstance(dst, dict) and dst.get('type') == 'Terminal':
                copy_present(section, dst)


def atomic_write_config(filename, parser):
    """Write parser to filename atomically (temp file + fsync + os.replace).

    Resolves symlinks first so a dotfiles-managed symlink keeps pointing at
    its target, and preserves the existing file's permission bits.  A crash
    mid-write leaves the old config intact instead of a truncated file.
    """
    import tempfile
    target = os.path.realpath(filename)
    directory = os.path.dirname(target) or '.'
    mode = None
    if os.path.exists(target):
        mode = os.stat(target).st_mode & 0o7777
    else:
        # mkstemp creates 0600; match what open() would give a new file
        umask = os.umask(0); os.umask(umask)
        mode = 0o666 & ~umask
    fd, tmp = tempfile.mkstemp(prefix='.config.', suffix='.tmp', dir=directory)
    try:
        with os.fdopen(fd, 'wb') as fh:
            parser.write(fh)
            fh.flush()
            os.fsync(fh.fileno())
        if mode is not None:
            os.chmod(tmp, mode)
        os.replace(tmp, target)
        try:
            dfd = os.open(directory, os.O_RDONLY)
            try:
                os.fsync(dfd)
            finally:
                os.close(dfd)
        except OSError:
            pass
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise

class ConfigBase(Borg):
    """Class to provide access to our user configuration"""
    loaded = None
    whined = None
    sections = None
    global_config = None
    profiles = None
    keybindings = None
    plugins = None
    layouts = None
    command_line_options = None
    config_file_updated_to_cell_height = False

    def __init__(self):
        """Class initialiser"""

        Borg.__init__(self, self.__class__.__name__)

        self.prepare_attributes()
        from . import optionparse
        self.command_line_options = optionparse.options
        self.load()

    def prepare_attributes(self):
        """Set up our borg environment"""
        if self.loaded is None:
            self.loaded = False
        if self.whined is None:
            self.whined = False
        if self.sections is None:
            self.sections = ['global_config', 'keybindings', 'profiles',
                             'layouts', 'plugins']
        if self.global_config is None:
            self.global_config = copy(DEFAULTS['global_config'])
        if self.profiles is None:
            self.profiles = {}
            self.profiles['default'] = copy(DEFAULTS['profiles']['default'])
        if self.keybindings is None:
            self.keybindings = copy(DEFAULTS['keybindings'])
        if self.plugins is None:
            self.plugins = {}
        if self.layouts is None:
            self.layouts = {}
            for layout in DEFAULTS['layouts']:
                self.layouts[layout] = copy(DEFAULTS['layouts'][layout])

    def defaults_to_configspec(self):
        """Convert our tree of default values into a ConfigObj validation
        specification"""
        configspecdata = {}

        keymap = {
                'int': 'integer',
                'str': 'string',
                'bool': 'boolean',
                'float': 'float',
                }

        section = {}
        for key in DEFAULTS['global_config']:
            keytype = DEFAULTS['global_config'][key].__class__.__name__
            value = DEFAULTS['global_config'][key]
            if keytype in keymap:
                keytype = keymap[keytype]
            elif keytype == 'list':
                value = 'list(%s)' % ','.join(value)

            keytype = '%s(default=%s)' % (keytype, value)

            if key in ('custom_url_handler', 'session_file'):
                keytype = 'string(default="")'

            section[key] = keytype
        configspecdata['global_config'] = section

        section = {}
        for key in DEFAULTS['keybindings']:
            value = DEFAULTS['keybindings'][key]
            if value is None or value == '':
                continue
            section[key] = 'string(default=%s)' % value
        configspecdata['keybindings'] = section

        section = {}
        for key in DEFAULTS['profiles']['default']:
            keytype = DEFAULTS['profiles']['default'][key].__class__.__name__
            value = DEFAULTS['profiles']['default'][key]
            if keytype in keymap:
                keytype = keymap[keytype]
            elif keytype == 'list':
                value = 'list(%s)' % ','.join(value)
            if keytype == 'string':
                value = '"%s"' % value

            keytype = '%s(default=%s)' % (keytype, value)

            section[key] = keytype
        configspecdata['profiles'] = {}
        configspecdata['profiles']['__many__'] = section

        section = {}
        section['type'] = 'string'
        section['parent'] = 'string'
        section['profile'] = 'string(default=default)'
        section['command'] = 'string(default="")'
        section['position'] = 'string(default="")'
        section['size'] = 'list(default=list(-1,-1))'
        configspecdata['layouts'] = {}
        configspecdata['layouts']['__many__'] = {}
        configspecdata['layouts']['__many__']['__many__'] = section

        configspecdata['plugins'] = {}

        configspec = ConfigObj(configspecdata)
        if DEBUG == True:
            # Upstream dumped this to a fixed /tmp path (symlink-followable,
            # leaked fd); log it instead.
            dbg('configspec: %s' % configspecdata)
        return(configspec)

    def load(self):
        """Load configuration data from our various sources"""
        if self.loaded is True:
            dbg('config already loaded')
            return

        filename = self.get_config_filename()
        dbg('looking for config file: %s' % filename)
        try:
            #
            # Make sure we attempt to update the ‘cell_height’ config
            # only once when starting a new instance of Terminator.
            #
            if not self.config_file_updated_to_cell_height:
                update_config_to_cell_height(filename)
                self.config_file_updated_to_cell_height = True

            configfile = open(filename, 'r')
        except Exception as ex:
            if not self.whined:
                err('ConfigBase::load: Unable to open %s (%s)' % (filename, ex))
                self.whined = True
            return
        # If we have successfully loaded a config, allow future whining
        self.whined = False

        try:
            configspec = self.defaults_to_configspec()
            parser = ConfigObj(configfile, configspec=configspec)
            validator = Validator()
            result = parser.validate(validator, preserve_errors=True)
        except Exception as ex:
            err('Unable to load configuration: %s' % ex)
            return

        if result != True:
            err('ConfigBase::load: config format is not valid')
            for (section_list, key, _other) in flatten_errors(parser, result):
                if key is not None:
                    err('[%s]: %s is invalid' % (','.join(section_list), key))
                else:
                    err('[%s] missing' % ','.join(section_list))
        else:
            dbg('config validated successfully')

        for section_name in self.sections:
            dbg('Processing section: %s' % section_name)
            section = getattr(self, section_name)
            if section_name == 'profiles':
                for profile in parser[section_name]:
                    dbg('Processing profile: %s' % profile)
                    if section_name not in section:
                        # FIXME: Should this be outside the loop?
                        section[profile] = copy(DEFAULTS['profiles']['default'])
                    section[profile].update(parser[section_name][profile])
                    # Profile copies of these keys shadow the global values.
                    section[profile].pop('cell_width', None)
                    section[profile].pop('cell_height', None)
            elif section_name == 'plugins':
                if section_name not in parser:
                    continue
                for part in parser[section_name]:
                    dbg('Processing %s: %s' % (section_name, part))
                    section[part] = parser[section_name][part]
            elif section_name == 'layouts':
                for layout in parser[section_name]:
                    dbg('Processing %s: %s' % (section_name, layout))
                    if layout == 'default' and \
                       parser[section_name][layout] == {}:
                           continue
                    section[layout] = parser[section_name][layout]
            elif section_name == 'keybindings':
                if section_name not in parser:
                    continue
                for part in parser[section_name]:
                    dbg('Processing %s: %s' % (section_name, part))
                    if parser[section_name][part] == 'None':
                        section[part] = None
                    else:
                        section[part] = parser[section_name][part]
            else:
                try:
                    section.update(parser[section_name])
                except KeyError as ex:
                    dbg('skipping missing section %s' % section_name)

        self.loaded = True

    def get_config_filename(self):
        filename = ''
        if self.command_line_options and self.command_line_options.config:
            filename = self.command_line_options.config
        else:
            filename = os.path.join(get_config_dir(), 'config')
            if not os.path.exists(filename):
                filename = os.path.join(get_system_config_dir(), 'config')

        return filename

    def save_config_with_suffix(self, suffix):
        try:
            filename = self.get_config_filename()

            #save the current config, to revert any changes make in preferences
            #save the current config to config_dir path which is at least writable
            cfg_filename    = os.path.join(get_config_dir(), 'config')
            cur_loaded_file = cfg_filename + suffix

            if os.path.exists(filename) and cur_loaded_file:
                dbg('copy file:%s to' \
                    ' file:%s' % (filename, cur_loaded_file))
                shutil.copy2(filename, cur_loaded_file)
            elif cur_loaded_file:
                open(cur_loaded_file, 'a').close()
            else:
                err('ConfigBase:: Unable to get filename to save')
        except Exception as ex:
            err('ConfigBase::save_config_with_suffix' \
                    ' Unable to save config: %s' % ex)

    def restore_config_with_suffix(self, suffix):
        try:
            filename = self.get_config_filename()

            cfg_filename    = os.path.join(get_config_dir(), 'config')
            cur_loaded_file = cfg_filename + suffix
            if os.path.exists(cur_loaded_file):
                if not os.access(filename, os.W_OK):
                    dbg('path:%s not writable' \
                        ' restoring to path:%s' % (filename,cfg_filename))
                    filename = cfg_filename

                dbg('restore from file:%s to file:%s'
                        % (cur_loaded_file, filename))
                shutil.copy2(cur_loaded_file, filename)
        except Exception as ex:
            err('ConfigBase::restore_config_with_suffix' \
                    ' Unable to restore config: %s' % ex)

    def remove_config_with_suffix(self, suffix):
        try:
            cfg_filename    = os.path.join(get_config_dir(), 'config')
            cur_loaded_file = cfg_filename + suffix
            if os.path.exists(cur_loaded_file):
                dbg('remove file:%s' % (cur_loaded_file))
                os.remove(cur_loaded_file)
        except Exception as ex:
            err('ConfigBase::remove_config_with_suffix' \
                    ' Unable to remove config: %s' % ex)

    def reload(self):
        """Force a reload of the base config"""
        self.loaded = False
        self.load()

    def save(self):
        """Save the config to a file"""
        dbg('saving config')
        parser = ConfigObj(encoding='utf-8')
        parser.indent_type = '  '

        for section_name in ['global_config', 'keybindings']:
            dbg('Processing section: %s' % section_name)
            section = getattr(self, section_name)
            if section_name == 'keybindings':
                from terminatorlib.plugin import KeyBindUtil
                # for plugin KeyBindUtil assist in plugin_util
                keybindutil = KeyBindUtil();
                keyb_keys   = keybindutil.get_all_act_to_keys()
                # we only need keys as a reference so to match them
                # against new values
                keyb_keys   = dict.fromkeys(keyb_keys, "")

                default_merged_section = {**keyb_keys, **DEFAULTS[section_name]}
                merged_section = {**keyb_keys, **section}
                parser[section_name] = dict_diff(default_merged_section, merged_section)
            else:
                parser[section_name] = dict_diff(DEFAULTS[section_name], section)

        from .configjson import JSON_PROFILE_NAME, JSON_LAYOUT_NAME

        parser['profiles'] = {}
        for profile in self.profiles:
            if profile == JSON_PROFILE_NAME:
                continue
            dbg('Processing profile: %s' % profile)
            parser['profiles'][profile] = dict_diff(
                    DEFAULTS['profiles']['default'], self.profiles[profile])

        parser['layouts'] = {}
        for layout in self.layouts:
            if layout == JSON_LAYOUT_NAME:
                continue
            if layout == '__last_session__':
                continue
            dbg('Processing layout: %s' % layout)
            parser['layouts'][layout] = self.layouts[layout]

        parser['plugins'] = {}
        for plugin in self.plugins:
            dbg('Processing plugin: %s' % plugin)
            parser['plugins'][plugin] = self.plugins[plugin]

        config_dir = get_config_dir()
        if not os.path.isdir(config_dir):
            os.makedirs(config_dir)

        try:
            if self.command_line_options.config:
                filename = self.command_line_options.config
            else: 
                filename = os.path.join(config_dir,'config')

            atomic_write_config(filename, parser)
        except Exception as ex:
            err('ConfigBase::save: Unable to save config: %s' % ex)

    def get_item(self, key, profile='default', plugin=None, default=None):
        """Look up a configuration item"""
        if plugin is not None:
            plugtree = self.plugins.get(plugin)
            if plugtree is not None and key in plugtree:
                dbg('%s found in plugin %s: %s' % (
                        key, plugin, plugtree[key]))
                return(plugtree[key])
            elif default:
                return default
            else:
                raise KeyError('ConfigBase::get_item: unknown key %s' % key)

        if profile not in self.profiles:
            # Hitting this generally implies a bug
            profile = 'default'
        if profile not in self.profiles:
            self.profiles['default'] = copy(DEFAULTS['profiles']['default'])

        if key in self.global_config:
            dbg('%s found in globals: %s' %
                    (key, self.global_config[key]))
            return(self.global_config[key])
        elif key in self.profiles[profile]:
            dbg('%s found in profile %s: %s' % (
                    key, profile, self.profiles[profile][key]))
            return(self.profiles[profile][key])
        elif key == 'keybindings':
            return(self.keybindings)
        elif default:
            return default
        else:
            raise KeyError('ConfigBase::get_item: unknown key %s' % key)

    def set_item(self, key, value, profile='default', plugin=None):
        """Set a configuration item"""
        dbg('Setting %s=%s (profile=%s, plugin=%s)' %
                (key, value, profile, plugin))

        if plugin is not None:
            if plugin not in self.plugins:
                self.plugins[plugin] = {}
            self.plugins[plugin][key] = value
            return(True)

        if profile == 'default' and profile not in self.profiles:
            self.profiles['default'] = copy(DEFAULTS['profiles']['default'])

        if key in self.global_config:
            self.global_config[key] = value
        elif key in self.profiles[profile]:
            self.profiles[profile][key] = value
        elif key == 'keybindings':
            self.keybindings = value
        else:
            raise KeyError('ConfigBase::set_item: unknown key %s' % key)

        return(True)

    def get_plugin(self, plugin):
        """Return a whole tree for a plugin"""
        if plugin in self.plugins:
            return(self.plugins[plugin])

    def set_plugin(self, plugin, tree):
        """Set a whole tree for a plugin"""
        self.plugins[plugin] = tree

    def del_plugin(self, plugin):
        """Delete a whole tree for a plugin"""
        if plugin in self.plugins:
            del self.plugins[plugin]

    def add_profile(self, profile, toclone):
        """Add a new profile"""
        if profile in self.profiles:
            return(False)
        if toclone is not None:
            newprofile = copy(toclone)
        else:
            newprofile = copy(DEFAULTS['profiles']['default'])
        self.profiles[profile] = newprofile
        return(True)

    def add_layout(self, name, layout):
        """Add a new layout"""
        if name in self.layouts:
            return(False)
        self.layouts[name] = layout
        return(True)

    def replace_layout(self, name, layout):
        """Replaces a layout with the given name"""
        if not name in self.layouts:
            return(False)
        self.layouts[name] = layout
        return(True)

    def get_layout(self, layout):
        """Return a layout"""
        if layout in self.layouts:
            return(self.layouts[layout])
        else:
            err('layout does not exist: %s' % layout)

    def set_layout(self, layout, tree):
        """Set a layout"""
        self.layouts[layout] = tree
