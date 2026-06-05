# Claude Code Traffic Light - 状态指示悬浮窗

桌面悬浮窗，用红绿灯的方式实时显示 [Claude Code](https://docs.anthropic.com/en/docs/claude-code) 的工作状态。搭配系统托盘图标，轻量不打扰。

## 效果预览

```
  ┌──────┐
  │  ●   │   🟢 绿灯 - Claude 正在执行任务
  │      │
  │  ○   │   🟡 黄灯 - 等待用户确认/授权
  │      │
  │  ○   │   🔴 红灯 - 任务完成 / 空闲
  └──────┘
```

状态切换时当前灯会闪烁 3 次，然后稳定亮起。

## 功能特性

- **实时状态监控** - 通过 Claude Code Hooks 自动捕获状态变化
- **系统托盘图标** - 最小化到任务栏通知区域，不占桌面空间
- **拖拽定位** - 按住任意位置拖动，位置自动记忆
- **右键菜单** - 暂停/恢复监测、重置位置、查看最近事件
- **进程兜底检测** - 安装 psutil 后可检测 Claude 进程是否存活，防止状态卡死
- **开机自启** - 可选注册 Windows 启动项
- **零侵入** - 自动合并 hooks 配置，不覆盖已有 settings.json 内容

## 工作原理

```
Claude Code 触发事件 (PreToolUse / PostToolUse / Notification / Stop)
        ↓
settings.json 中配置的 Hook 被调用
        ↓
hook_writer.py 原子写入 status.json
        ↓
floating_window.pyw 每 500ms 轮询 status.json
        ↓
检测到状态变化 → 切换灯 + 闪烁动画
```

| Claude Code 事件 | 状态值 | 显示 |
|---|---|---|
| `PreToolUse` / `PostToolUse` | `running` | 🟢 绿灯 |
| `Notification` (权限请求/确认) | `waiting` | 🟡 黄灯 |
| `Stop` (任务结束) | `done` | 🔴 红灯 |

## 安装

### 方式一：从源码运行（推荐）

**前置条件：** Python 3.8+，Pillow

```bash
# 克隆仓库
git clone https://github.com/beike0000/claude-code-traffic-light.git
cd claude-code-traffic-light

# 安装依赖
pip install pillow pystray

# (可选) 安装 psutil 启用进程检测
pip install psutil

# 安装 Hooks 到 Claude Code（只需一次）
python install_hooks.py

# 启动悬浮窗
pythonw floating_window.pyw
```

### 方式二：使用打包好的 .exe

1. 从 [Releases](../../releases) 下载最新版 `RYG_Status.zip`
2. 解压到任意位置
3. 运行 `install_hooks.py` 安装 Hooks（只需一次）
4. 双击 `RYG_Status.exe` 启动

### 开机自启（可选）

```bash
# 注册开机自启
双击 install_autostart.bat

# 取消开机自启
双击 uninstall_autostart.bat
```

## 使用说明

| 操作 | 方式 |
|---|---|
| 移动窗口 | 按住窗口任意位置拖动 |
| 右键菜单 | 暂停监测 / 重置位置 / 查看事件 / 隐藏到托盘 |
| 托盘图标 | 双击显示窗口，右键弹出菜单 |
| 状态切换 | 自动闪烁 3 次后稳定 |
| 退出程序 | 托盘右键 → 退出 |

## 项目结构

```
claude-code-traffic-light/
├── floating_window.pyw      # 悬浮窗主程序（含托盘图标）
├── hook_writer.py           # Claude Code Hook 回调入口
├── light_renderer.py        # PIL 灯图渲染器
├── install_hooks.py         # Hook 安装工具（合并进 settings.json）
├── generate_icon.py         # 托盘图标生成脚本
├── launch.bat               # Windows 启动脚本
├── build.bat                # PyInstaller 打包脚本
├── install_autostart.bat    # 注册开机自启
├── uninstall_autostart.bat  # 取消开机自启
├── assets/                  # 渲染后的灯图和图标
│   ├── frame.png
│   ├── light_red_on.png
│   ├── light_red_off.png
│   ├── light_yellow_on.png
│   ├── light_yellow_off.png
│   ├── light_green_on.png
│   ├── light_green_off.png
│   └── tray_icon.ico
├── tests/                   # 单元测试
│   ├── test_light_renderer.py
│   ├── test_hook_writer.py
│   └── test_install_hooks.py
├── DESIGN.md                # 设计文档
├── PLAN.md                  # 实施计划
└── README.md
```

## 从源码打包

```bash
# 安装 PyInstaller
pip install pyinstaller

# 运行打包脚本
build.bat

# 输出位置：dist/RYG_Status/RYG_Status.exe
```

## 卸载

1. 退出悬浮窗（托盘右键 → 退出）
2. 取消开机自启：双击 `uninstall_autostart.bat`
3. 删除 Hooks：编辑 `~/.claude/settings.json`，删除 `hooks` 中带 `red_yellow_green/hook_writer.py` 的条目
4. 删除项目文件夹

## 技术栈

| 组件 | 技术 |
|---|---|
| 语言 | Python 3.8+ |
| GUI | tkinter（内置） |
| 图形渲染 | Pillow (PIL) |
| 托盘图标 | pystray |
| 进程检测 | psutil（可选） |
| 状态检测 | Claude Code Hooks |
| 打包 | PyInstaller |

## 常见问题

**Q: 悬浮窗没有反应，一直是红灯？**
A: 确认 `install_hooks.py` 已运行，且已**重启** Claude Code 会话（hooks 在会话启动时加载，中途安装不会立即生效）。

**Q: 黄灯从来没有亮过？**
A: 黄灯在 Claude Code 发出权限请求或需要用户确认时才会触发（对应 `Notification` 事件）。确保使用的是需要确认权限的操作。

**Q: 窗口被其他窗口挡住了？**
A: 窗口默认置顶（topmost），如果仍被挡住，检查是否有其他置顶窗口覆盖。也可在托盘图标右键选择「显示窗口」。

**Q: 如何重新生成灯图？**
A: 运行 `python light_renderer.py`，会重新渲染 `assets/` 目录下的所有 PNG。

## License

MIT
