# 插件

插件在进程启动后由 `terminatorlib/plugin.py` 按配置里的 `enabled_plugins` 加载。每个插件一个文件，放在本目录。新建终端不会把已加载的插件卸掉再装一遍。URL 匹配由终端的 `update_url_matches` 补上。插件要在此后创建的终端上接信号时，实现 `attach_terminal(terminal)`，并且对同一个终端重复调用必须无效果。

本 fork 的会话保存不走插件。`save_last_session_layout.py` 和 `save_user_session_layout.py` 是上游留下的布局插件，不负责 `session.json`。会话的读写在 `terminatorlib/session.py`，见 [架构](../../docs/design/architecture.md)。

改插件的启用、卸载和 URL 处理器时，看 `tests/test_plugins_r11.py`、`tests/test_r14_plugin_enable.py` 和 `tests/test_startup_log.py`。不要在插件里再写一份会话恢复。

`command_notify.py` 依赖的 `notification-received` 没有进入上游 VTE，所以在上游 VTE 上这个插件不加载。这里不改写成 termprop，也不删除。
