"""
IKUN 像素风桌面宠物 v2 — 对标专业桌宠体验
架构：
- 常驻独立进程（pythonw 无窗口运行，开机可自启）
- 常驻音频播放器（PowerShell 子进程，stdin 指令控制，即点即响）
- 可靠交互（Label 渲染，点击/拖拽自动区分，拖拽时暂停走动）
- 系统托盘图标（显示/隐藏/说话/退出）
- 右键菜单 + 单实例保护
"""

import os
import sys
import queue
import socket
import random
import threading
import ctypes
import tkinter as tk
from PIL import Image, ImageTk, ImageDraw

try:
    import pystray
    from pystray import MenuItem, Menu
    HAVE_TRAY = True
except ImportError:
    HAVE_TRAY = False

ASSETS_DIR = os.path.dirname(os.path.abspath(__file__))
SPRITE_FILE = os.path.join(ASSETS_DIR, "ikun_pixel.png")
AUDIO_FILE = os.path.join(ASSETS_DIR, "ikun_voice.mp3")
LOCK_PORT = 52777  # 单实例端口

winmm = ctypes.windll.winmm

FRAME_DELAY = 30       # ms，动画 tick（30ms = 33fps，流畅）
STEP_SIZE = 2          # 每 tick 移动像素（小步流畅）
TURN_CHANCE = 0.002    # 每 tick 随机转向概率
DRAG_THRESHOLD = 6     # 超过这个像素算拖拽，否则算点击
BOUNCE_CHANCE = 0.001

SPEECH_LINES = [
    "你干嘛~哎哟，哈哈！",
    "小黑子，露出鸡脚了吧！",
    "鸡你太美~",
    "唱跳RAP篮球！",
]


# ── 单实例保护 ─────────────────────────────────────────
def acquire_single_instance() -> socket.socket | None:
    """成功返回 socket（持有锁），已有实例则返回 None"""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", LOCK_PORT))
        s.listen(1)
        return s
    except OSError:
        s.close()
        return None


# ── MCI 音频播放器（可靠、即时、不卡 UI） ────────────────
class AudioPlayer:
    """基于 Windows MCI API 的音效播放器，后台线程播放"""

    def __init__(self, audio_path: str):
        self.path = os.path.abspath(audio_path)
        self._lock = threading.Lock()
        self.alias = "ikun_pet_sfx"
        if not os.path.exists(audio_path):
            print(f"音频不存在: {audio_path}", file=sys.stderr)

    def play(self):
        """立即播放（后台线程，不阻塞 UI，连点防重叠）"""
        threading.Thread(target=self._play_sync, daemon=True).start()

    def _play_sync(self):
        if not os.path.exists(self.path):
            return
        with self._lock:
            # 防重入：关掉上一次未播完的
            winmm.mciSendStringW(f"close {self.alias}", None, 0, None)
            if winmm.mciSendStringW(
                f'open "{self.path}" type mpegvideo alias {self.alias}', None, 0, None
            ) == 0:
                winmm.mciSendStringW(f"play {self.alias} wait", None, 0, None)
                winmm.mciSendStringW(f"close {self.alias}", None, 0, None)

    def stop(self):
        try:
            winmm.mciSendStringW(f"close {self.alias}", None, 0, None)
        except Exception:
            pass


# ── 对话气泡（独立窗口，不遮挡宠物） ────────────────────
class SpeechBubble:
    def __init__(self):
        self.win = None
        self.after_id = None

    def show(self, x: int, y: int, text: str):
        self.hide()
        self.win = tk.Toplevel()
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-transparentcolor", "black")

        w = max(len(text) * 16 + 30, 120)
        img = Image.new("RGBA", (w, 52), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([3, 2, w - 3, 34], radius=12,
                            fill=(255, 255, 255, 240), outline=(255, 90, 90, 255))
        d.polygon([(w // 2 - 8, 34), (w // 2 + 8, 34), (w // 2, 48)],
                  fill=(255, 255, 255, 240))
        d.text((12, 8), text, fill=(60, 60, 60))

        self.photo = ImageTk.PhotoImage(img)
        tk.Label(self.win, image=self.photo, bg="black").pack()
        self.win.geometry(f"+{x - w // 2}+{y - 55}")

        self.after_id = self.win.after(3000, self.hide)

    def hide(self):
        if self.after_id:
            try:
                self.win.after_cancel(self.after_id)
            except Exception:
                pass
            self.after_id = None
        if self.win:
            try:
                self.win.destroy()
            except Exception:
                pass
            self.win = None


# ── 桌面宠物主程序 ─────────────────────────────────────
class IkunPet:
    def __init__(self):
        # 单实例检查
        self.lock = acquire_single_instance()
        if self.lock is None:
            print("已有桌宠实例在运行", file=sys.stderr)
            sys.exit(0)

        # 主窗口
        self.root = tk.Tk()
        self.root.title("IKUN 桌宠")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", "black")

        # 精灵图
        sprite = Image.open(SPRITE_FILE).convert("RGBA")
        self.img_w, self.img_h = sprite.size
        self.photo_right = ImageTk.PhotoImage(sprite)
        self.photo_left = ImageTk.PhotoImage(sprite.transpose(Image.FLIP_LEFT_RIGHT))

        # Label 渲染（事件可靠，无重绘闪烁）
        self.label = tk.Label(self.root, image=self.photo_right, bg="black",
                              cursor="hand2")
        self.label.pack()

        # 组件
        self.player = AudioPlayer(AUDIO_FILE)
        self.bubble = SpeechBubble()

        # 状态
        self.facing_right = True
        self.walking = True
        self.x, self.y = self._initial_pos()
        self._apply_pos()
        self.bob = 0
        self.bob_dir = 1

        # 拖拽/点击状态
        self.press_pos = None       # (x, y) 按下时
        self.win_pos_on_press = None
        self.dragging = False

        # 托盘指令队列
        self.tray_queue = queue.Queue()

        # 事件绑定
        self.label.bind("<Button-1>", self._on_press)
        self.label.bind("<B1-Motion>", self._on_motion)
        self.label.bind("<ButtonRelease-1>", self._on_release)
        self.label.bind("<Button-3>", self._on_right_click)

        # 右键菜单
        self.menu = tk.Menu(self.root, tearoff=0)
        self.menu.add_command(label="🎤 说话", command=self._speak)
        self.menu.add_command(label="⏸ 暂停走动", command=self._pause_walk)
        self.menu.add_command(label="▶️ 继续走动", command=self._resume_walk)
        self.menu.add_separator()
        self.menu.add_command(label="❌ 退出桌宠", command=self.quit)

        # 启动托盘 & 动画
        if HAVE_TRAY:
            self._start_tray()
        self.root.after(FRAME_DELAY, self._tick)
        self.root.protocol("WM_DELETE_WINDOW", self.quit)

        # 窗口被销毁时清理
        self.root.wm_attributes("-topmost", True)

    # ── 位置 ──
    def _initial_pos(self):
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        return random.randint(50, max(51, sw - self.img_w - 50)), sh - self.img_h - 56

    def _apply_pos(self, extra_y: int = 0):
        self.root.geometry(f"+{self.x}+{self.y + extra_y}")

    # ── 动画主循环（33fps） ──
    def _tick(self):
        # 处理托盘指令
        try:
            while True:
                cmd = self.tray_queue.get_nowait()
                if cmd == "show":
                    self.root.deiconify()
                    self.root.attributes("-topmost", True)
                elif cmd == "hide":
                    self.root.withdraw()
                elif cmd == "speak":
                    self._speak()
                elif cmd == "quit":
                    self.quit()
                    return
        except queue.Empty:
            pass

        if self.walking and not self.dragging:
            # 移动
            self.x += STEP_SIZE if self.facing_right else -STEP_SIZE

            # 随机转向
            if random.random() < TURN_CHANCE:
                self.facing_right = not self.facing_right
            if random.random() < BOUNCE_CHANCE:
                self.walking = False  # 偶尔停下休息

            # 边界反弹
            sw = self.root.winfo_screenwidth()
            if self.x <= 0:
                self.x = 0
                self.facing_right = True
            elif self.x >= sw - self.img_w:
                self.x = sw - self.img_w
                self.facing_right = False

            # 走路弹跳（±2px）
            self.bob += self.bob_dir
            if self.bob >= 2:
                self.bob_dir = -1
            elif self.bob <= -1:
                self.bob_dir = 1

            self._apply_pos(self.bob)
            self.label.config(image=self.photo_right if self.facing_right else self.photo_left)
        elif not self.walking and random.random() < 0.0015:
            self.walking = True  # 休息够了继续走

        self.root.after(FRAME_DELAY, self._tick)

    # ── 交互：按下 ──
    def _on_press(self, event):
        self.press_pos = (event.x_root, event.y_root)
        self.win_pos_on_press = (self.x, self.y)
        self.dragging = False

    # ── 交互：移动（区分点击/拖拽） ──
    def _on_motion(self, event):
        if self.press_pos is None:
            return
        dx = event.x_root - self.press_pos[0]
        dy = event.y_root - self.press_pos[1]
        if self.dragging or abs(dx) > DRAG_THRESHOLD or abs(dy) > DRAG_THRESHOLD:
            self.dragging = True
            self.x = self.win_pos_on_press[0] + dx
            self.y = self.win_pos_on_press[1] + dy
            self._apply_pos()

    # ── 交互：松开（没拖拽 = 点击） ──
    def _on_release(self, event):
        if self.press_pos is not None and not self.dragging:
            self._speak()
        self.press_pos = None
        self.dragging = False

    # ── 右键菜单 ──
    def _on_right_click(self, event):
        self.menu.post(event.x_root, event.y_root)

    def _pause_walk(self):
        self.walking = False

    def _resume_walk(self):
        self.walking = True

    # ── 说话（音频+气泡） ──
    def _speak(self):
        line = random.choice(SPEECH_LINES)
        self.player.play()
        self.root.attributes("-topmost", True)
        self.bubble.show(self.x + self.img_w // 2, self.y, line)

    # ── 托盘图标 ──
    def _start_tray(self):
        def make_icon():
            # 生成托盘图标（32x32 缩小版宠物）
            sprite = Image.open(SPRITE_FILE).convert("RGBA")
            icon_img = sprite.resize((32, int(32 * sprite.height / sprite.width)))
            menu = Menu(
                MenuItem("显示桌宠", lambda: self.tray_queue.put("show")),
                MenuItem("隐藏桌宠", lambda: self.tray_queue.put("hide")),
                MenuItem("说话", lambda: self.tray_queue.put("speak")),
                Menu.SEPARATOR,
                MenuItem("退出", lambda: self.tray_queue.put("quit")),
            )
            self.icon = pystray.Icon("ikun_pet", icon_img, "IKUN 桌宠（左键点击说话）", menu)
            self.icon.run()

        t = threading.Thread(target=make_icon, daemon=True)
        t.start()

    # ── 退出清理 ──
    def quit(self):
        try:
            if hasattr(self, "icon"):
                self.icon.stop()
        except Exception:
            pass
        self.player.stop()
        self.bubble.hide()
        self.root.destroy()
        if self.lock:
            self.lock.close()
        os._exit(0)  # 确保彻底退出

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    IkunPet().run()
