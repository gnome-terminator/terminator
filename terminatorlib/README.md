# terminatorlib

这个包实现窗口、标签、分屏和终端。进程入口是仓库根的 `terminator`，不是本目录里的文件。插件另见 [plugins](plugins/README.md)。

跨模块约定在 [架构](../docs/design/architecture.md)。改会话、浮层或配置键之前先读那一页，再改下面的文件。

| 要改的行为 | 源码 | 测试 |
|---|---|---|
| 启动时是否恢复、写哪些标签 | `session.py`，以及仓库根 `terminator` | `tests/test_session.py` |
| 关闭前询问 | `close_confirm.py` | `tests/` 里名字含 `exit_close` 的文件 |
| 回滚缓存 | `scrollback.py`、`scrollback_text.py` | `tests/test_scrollback_*.py` |
| 浮层最大化 | `paneoverlay.py`；父节点用 `util.logical_parent` | `tests/test_paneoverlay.py` |
| 窗格标题栏 | `titlebar.py` | `tests/test_titlebar_chrome.py` |
| 自动字号和带字号放大 | `autofont.py` 选择档位，`terminal.py` 处理字格与终端尺寸 | `tests/test_autofont.py`、`tests/test_scaled_zoom_font.py` |
| 备用屏幕隐藏滚动条 | `altscreen.py`；隐藏期间保留同宽槽，避免 VTE 列数变化 | `tests/test_altscreen.py` |
| 默认值和配置文件 | `config.py`；界面在 `prefseditor.py` | `tests/test_prefs_session_titlebar.py` 等 |
| 刷新命名布局 | `prefseditor.py` 保留可对应窗格的命令、目录和配置文件 | `tests/test_prefseditor_layout_profile.py` |
| 标签树、分屏比例 | `notebook.py`、`paned.py`、`window.py` | `tests/test_notebook_split.py`、`tests/test_paned_ratio.py` |
| 终端和 VTE | `terminal.py` | `tests/` 中对应 `test_*.py` |
| 在文件夹中打开当前目录 | `terminal_popup_menu.py` | `tests/test_terminal_popup_menu.py` |
| 自动分割 | `window.py` 按窗口尺寸显示按钮，`container.py` 按焦点窗格的可用行列检查分割 | `tests/test_window_title.py`、`tests/test_balance_split.py` |
| 回滚顶满后变窄，视口被扔到最旧一行 | `terminal.py` 按离底部的距离放回；判断在 `altscreen.py` 的 `scroll_value_after_reflow` | `tests/test_scroll_reflow.py` |
| TUI 换档后缩在左上角 | `terminal.py` 的 `_Vte.do_size_allocate` 在公布格子前换档；`_tui_holds_the_grid` 挡住定时器 | `tests/test_tui_font_grid.py` |
| 窗格注意标记和 agent 状态 | `agentstate.py`；终端、标题栏、标签和 `ipc.py` | `tests/test_agent_state.py` |

`util.py` 提供配置目录、状态目录、缓存目录和 `logical_parent`。状态目录是会话文件的默认位置，缓存目录是回滚缓存的位置。

全局默认键不要在本页抄一遍。改默认值时改 `config.py`，并核对首选项和 `doc/terminator_config.adoc`。
