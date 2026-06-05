# Claude Code 状态红绿灯悬浮窗

桌面悬浮窗，实时显示 Claude Code 工作状态：
- 🟢 绿灯 = 正在运行
- 🟡 黄灯 = 等待权限/询问
- 🔴 红灯 = 任务完成 / 空闲

## 安装

### 1. 安装 hooks（一次）

```
python install_hooks.py
```

会自动把 hook 配置合并进 `~/.claude/settings.json`，不会覆盖你已有的配置。

### 2. (可选) 安装 psutil 启用进程兜底检测

```
pip install psutil
```

不装也能用，只是 hook 漏事件时不会自动恢复红灯。

### 3. 启动悬浮窗

双击 `launch.bat`，或：

```
pythonw floating_window.pyw
```

### 4. (可选) 开机自启

双击 `install_autostart.bat`。取消用 `uninstall_autostart.bat`。

## 使用

- **拖动**：按住任意位置拖到顺眼的地方，关闭后会记住
- **右键**：暂停监测 / 重置位置 / 查看最近事件 / 退出
- **状态切换**：当前灯会闪烁 3 次后稳定

## 文件说明

| 文件 | 用途 |
|---|---|
| `floating_window.pyw` | 悬浮窗主程序 |
| `hook_writer.py` | Claude Code hook 调用入口 |
| `light_renderer.py` | 重新生成灯图（运行 `python light_renderer.py`） |
| `install_hooks.py` | 把 hooks 合并进 settings.json |
| `status.json` | 当前状态（自动生成） |
| `config.json` | 窗口位置（自动生成） |
| `assets/` | PIL 渲染的灯图（自动生成） |

## 卸载

1. 双击 `uninstall_autostart.bat`（如果安装了自启）
2. 手动编辑 `~/.claude/settings.json`，删除带 `red_yellow_green` 的 hook 项
3. 删除整个 `red_yellow_green` 文件夹
