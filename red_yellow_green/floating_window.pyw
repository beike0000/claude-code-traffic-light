"""Red-Yellow-Green floating window for Claude Code status."""
import json
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from PIL import Image, ImageTk
import pystray


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)
    return Path(__file__).parent


def _app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).parent


BASE_DIR = _base_dir()
APP_DIR = _app_dir()
ASSETS_DIR = BASE_DIR / "assets"
STATUS_FILE = APP_DIR / "status.json"
CONFIG_FILE = APP_DIR / "config.json"

WIN_W, WIN_H = 64, 168
LIGHT_SIZE = 36
LIGHT_CANVAS = int(LIGHT_SIZE * 1.6)

# Light centers within the frame (36 + 12 gap = 48 stride)
LIGHT_CENTERS = {
    "red":    (WIN_W // 2, 20 + LIGHT_CANVAS // 2),
    "yellow": (WIN_W // 2, 20 + LIGHT_CANVAS // 2 + LIGHT_SIZE + 12),
    "green":  (WIN_W // 2, 20 + LIGHT_CANVAS // 2 + 2 * (LIGHT_SIZE + 12)),
}

STATUS_COLOR = {"running": "green", "waiting": "yellow", "done": "red"}
DEFAULT_STATUS = "done"

POLL_INTERVAL_MS = 500
FLASH_INTERVAL_MS = 200
FLASH_COUNT = 3
STALE_RUNNING_THRESHOLD_S = 30


def ensure_assets():
    if ASSETS_DIR.exists() and (ASSETS_DIR / "frame.png").exists():
        return
    if getattr(sys, "frozen", False):
        raise FileNotFoundError(f"Assets not found next to executable: {ASSETS_DIR}")
    sys.path.insert(0, str(BASE_DIR))
    from light_renderer import generate_all
    generate_all(str(ASSETS_DIR))


def load_config() -> dict:
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"window": {"x": None, "y": None}}


def save_config(cfg: dict):
    try:
        CONFIG_FILE.write_text(
            json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    except Exception as e:
        print(f"[ryg] config save failed: {e}", file=sys.stderr)


def compose_image(active_color: str = ""):
    frame = Image.open(ASSETS_DIR / "frame.png").copy()
    for color, (cx, cy) in LIGHT_CENTERS.items():
        state = "on" if color == active_color else "off"
        light = Image.open(ASSETS_DIR / f"light_{color}_{state}.png")
        x = cx - light.width // 2
        y = cy - light.height // 2
        frame.paste(light, (x, y), light)
    return frame


class FloatingWindow:
    def __init__(self, root: tk.Tk, tray_icon=None):
        self.root = root
        self.tray_icon = tray_icon
        self.config = load_config()
        self.current_status = DEFAULT_STATUS
        self._monitoring = True
        self._last_mtime = 0.0
        self._flashing = False
        self._setup_window()
        self._build_canvas()
        self._bind_drag()
        self._render(DEFAULT_STATUS)
        self._poll_status()

    def _setup_window(self):
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", "magenta")
        self.root.configure(bg="magenta")
        self._place_window()

    def _place_window(self):
        x = self.config["window"].get("x")
        y = self.config["window"].get("y")
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        if x is None or not (0 <= x <= sw - WIN_W):
            x = sw - WIN_W - 24
        if y is None or not (0 <= y <= sh - WIN_H):
            y = 80
        self.root.geometry(f"{WIN_W}x{WIN_H}+{x}+{y}")

    def _build_canvas(self):
        self.canvas = tk.Canvas(
            self.root, width=WIN_W, height=WIN_H,
            highlightthickness=0, bg="magenta",
        )
        self.canvas.pack()
        self.canvas.create_image(0, 0, anchor="nw", tags="bg")

    def _render(self, status: str, flash: bool = False):
        self._flashing = False
        if flash:
            self._flashing = True
            self._flash_step(status, remaining=FLASH_COUNT * 2)
        else:
            self._show_image(status)

    def _show_image(self, status: str):
        on_color = STATUS_COLOR.get(status, "")
        self._current_photo = ImageTk.PhotoImage(compose_image(on_color))
        self.canvas.itemconfig("bg", image=self._current_photo)

    def _flash_step(self, status: str, remaining: int):
        on_color = STATUS_COLOR.get(status, "")
        if remaining % 2 == 1:
            self._show_image(status)
        else:
            self._show_image("")
        if remaining > 1:
            self.root.after(FLASH_INTERVAL_MS, self._flash_step, status, remaining - 1)
        else:
            self._show_image(status)
            self._flashing = False

    # --- Drag ---
    def _bind_drag(self):
        self._drag_offset = (0, 0)
        self.canvas.bind("<ButtonPress-1>", self._on_drag_start)
        self.canvas.bind("<B1-Motion>", self._on_drag_move)
        self.canvas.bind("<ButtonRelease-1>", self._on_drag_end)
        self.canvas.bind("<ButtonPress-3>", self._show_menu)

    def _on_drag_start(self, event):
        self._drag_offset = (
            event.x_root - self.root.winfo_x(),
            event.y_root - self.root.winfo_y(),
        )

    def _on_drag_move(self, event):
        x = event.x_root - self._drag_offset[0]
        y = event.y_root - self._drag_offset[1]
        self.root.geometry(f"+{x}+{y}")

    def _on_drag_end(self, event):
        self.config["window"]["x"] = self.root.winfo_x()
        self.config["window"]["y"] = self.root.winfo_y()
        save_config(self.config)

    # --- Menu ---
    def _show_menu(self, event):
        menu = tk.Menu(self.root, tearoff=0)
        label = "暂停监测" if self._monitoring else "恢复监测"
        menu.add_command(label=label, command=self._toggle_monitoring)
        menu.add_command(label="重置窗口位置", command=self._reset_position)
        menu.add_command(label="查看最近事件", command=self._show_last_event)
        menu.add_separator()
        menu.add_command(label="隐藏到托盘", command=self.hide_to_tray)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _toggle_monitoring(self):
        self._monitoring = not self._monitoring

    def hide_to_tray(self):
        self.root.withdraw()

    def show_from_tray(self):
        self.root.deiconify()
        self.root.attributes("-topmost", True)
        self._place_window()

    def _reset_position(self):
        sw = self.root.winfo_screenwidth()
        self.root.geometry(f"+{sw - WIN_W - 24}+80")
        self.config["window"]["x"] = self.root.winfo_x()
        self.config["window"]["y"] = self.root.winfo_y()
        save_config(self.config)

    def _show_last_event(self):
        try:
            data = json.loads(STATUS_FILE.read_text(encoding="utf-8")) if STATUS_FILE.exists() else {"status": "(no events yet)"}
        except Exception as e:
            data = {"error": str(e)}
        text = "\n".join(f"{k}: {v}" for k, v in data.items())
        top = tk.Toplevel(self.root)
        top.title("最近事件")
        top.attributes("-topmost", True)
        tk.Label(top, text=text, justify="left", padx=12, pady=8).pack()
        tk.Button(top, text="关闭", command=top.destroy).pack(pady=(0, 8))

    # --- Polling ---
    def _poll_status(self):
        if self._monitoring and not self._flashing:
            try:
                if STATUS_FILE.exists():
                    mtime = STATUS_FILE.stat().st_mtime
                    if mtime != self._last_mtime:
                        self._last_mtime = mtime
                        data = json.loads(STATUS_FILE.read_text(encoding="utf-8"))
                        status = data.get("status", DEFAULT_STATUS)
                        if status in STATUS_COLOR and status != self.current_status:
                            self.current_status = status
                            self._render(status, flash=True)
                self._check_stale_running()
            except Exception as e:
                print(f"[ryg] poll error: {e}", file=sys.stderr)
        self.root.after(POLL_INTERVAL_MS, self._poll_status)

    def _check_stale_running(self):
        if self.current_status != "running":
            return
        if not STATUS_FILE.exists():
            return
        age = time.time() - STATUS_FILE.stat().st_mtime
        if age < STALE_RUNNING_THRESHOLD_S:
            return
        try:
            import psutil
        except ImportError:
            return
        for p in psutil.process_iter(attrs=["name"]):
            try:
                name = (p.info.get("name") or "").lower()
                if "claude" in name:
                    return
            except Exception:
                continue
        self.current_status = DEFAULT_STATUS
        self._render(DEFAULT_STATUS, flash=True)


def _load_tray_icon() -> Image.Image:
    ico_path = ASSETS_DIR / "tray_icon.ico"
    if ico_path.exists():
        return Image.open(ico_path)
    # Fallback: generate a simple icon
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([6, 6, 58, 58], radius=8, fill=(40, 40, 42, 255))
    for i, color in enumerate([(200, 50, 50), (220, 190, 40), (50, 190, 70)]):
        cy = 18 + i * 16
        d.ellipse([26, cy, 38, cy + 12], fill=color)
    return img


def main():
    ensure_assets()

    root = tk.Tk()
    window = FloatingWindow(root)

    icon_image = _load_tray_icon()

    def _tray_show(icon, item):
        root.after(0, window.show_from_tray)

    def _tray_toggle(icon, item):
        root.after(0, window._toggle_monitoring)

    def _tray_reset(icon, item):
        root.after(0, window._reset_position)

    def _tray_quit(icon, item):
        icon.stop()
        root.after(0, root.destroy)

    monitoring_label = lambda item: "暂停监测" if window._monitoring else "恢复监测"

    tray_menu = pystray.Menu(
        pystray.MenuItem("显示窗口", _tray_show, default=True),
        pystray.MenuItem(monitoring_label, _tray_toggle),
        pystray.MenuItem("重置位置", _tray_reset),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("退出", _tray_quit),
    )

    tray_icon = pystray.Icon("RYG_Status", icon_image, "Claude Code 状态", tray_menu)
    window.tray_icon = tray_icon

    threading.Thread(target=tray_icon.run, daemon=True).start()
    root.mainloop()


if __name__ == "__main__":
    main()
