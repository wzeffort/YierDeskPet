# -*- coding: utf-8 -*-
"""
一二打工人桌宠（和布布一起上班）
================================
角色：白色的是一二，棕色的是布布
素材：PNG 序列帧（8-bit 完整透明，画质无损）

功能：时间表场景、打字联动、点击互动、拖拽记忆、多屏定位、托盘。
右键可开启安静模式；剪贴板内容展示默认关闭，可手动开启。
"""
import sys
from build_version import BUILD_VERSION
import os
import json
import math
import time
import random
import threading
import faulthandler
from datetime import datetime, time as dtime

if sys.stderr is not None:
    faulthandler.enable()

from PyQt5.QtWidgets import (QApplication, QWidget, QLabel, QMenu,
                             QSystemTrayIcon, QAction, QGraphicsOpacityEffect)
from PyQt5.QtCore import (Qt, QTimer, pyqtSignal, QPoint, QSize, QObject,
                          QPropertyAnimation, QEasingCurve)
from PyQt5.QtGui import QPixmap, QIcon, QFont, QImage, QImageReader, QFontDatabase, QFontMetrics

from stories import StoryHistory, StoryDeck, ART_HASHES, PAIR_HASHES, DUET_IDS, CHORE_IDS, STORY_CODAS, BUBU_FIRST_IDS, STORIES
from stories import COMFORT, COMFORT_IDS
from story_art import ART_DIR, BUNDLED_PICTURES, install_pictures, picture_path
from scene_captions import CaptionDeck
from pet_audio import MOODS, CODA_MOODS
from pet_audio import PetAudio
from PIL import Image, ImageChops, ImageDraw
from functools import lru_cache
from companion import ChatWindow, Conversation

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = os.path.join(BASE_DIR, "assets")
META_FILE = os.path.join(ASSET_DIR, "meta.json")
POS_FILE = os.path.join(BASE_DIR, "pet_pos.json")

PET_SIZE = 192          # 窗口固定尺寸（240 的 80%）
FRAME_SIZE = 220        # 帧最大边（素材原始尺寸）

# 打字联动窗口
TYPING_WINDOW = 4.5
WORK_NOTICE_SECONDS = 0.9
# 空闲观察
IDLE_OBSERVE_SEC = 45
IDLE_CHAT_SECONDS = 24
# Each routine starts with bundled scenes; personal animations join when installed.
REST_PERIODS = {"sleep", "stir", "wake"}
IDLE_ROUTINES = {
    "sleep": ("nap", "yier-sleep.gif", "bubu-doze.gif", "pair-sleep.gif", "pair-camp.gif"),
    "stir": ("nap", "yier-cuddle.webp", "bubu-cuddle.webp"),
    "wake": ("bubu", "bubu-scooter.webp", "yier-milktea.gif"),
    "weekend": ("bubu", "observe", "lunch2", "bubu-sweep.png", "bubu-broom.gif", "bubu-vacuum.gif", "yier-game.gif",
                "bubu-read.webp", "pair-grocery.gif", "pair-dance.gif", "pair-picnic.gif", "pair-cart.gif", "pair-wash.gif",
                "pair-camera.gif", "pair-bikes.gif", "pair-swings.gif", "pair-waddle.gif", "bubu-flower.gif", "yier-sing.gif", "bubu-drum.gif", "pair-seesaw.gif"),
    "boot": ("boot", "subway", "offwork", "yier-comb.gif", "yier-milktea.gif", "yier-horn.webp"),
    "work": ("work", "factory", "observe", "wife", "yier-book.gif", "bubu-read.webp", "yier-milktea.gif"),
    "work_break": ("observe", "bubu", "lunch2", "nap", "yier-peek.webp", "yier-rope.gif", "bubu-swing.webp", "bubu-cuddle.webp", "yier-game.gif", "bubu-sweep.png", "bubu-broom.gif"),
    "pre_leave": ("pre_leave", "offwork", "subway", "yier-getoff.gif", "yier-horn.webp"),
    "lunch": ("lunch", "lunch2", "observe", "bubu-melon.webp", "yier-milktea.gif", "bubu-lollipop.gif", "pair-dinner.gif", "pair-ices.gif", "yier-cook.gif"),
    "nap": ("nap", "bubu", "yier-sleep.gif", "bubu-doze.gif", "yier-cuddle.webp"),
    "offwork": ("offwork", "subway", "lunch2", "yier-game.gif", "bubu-read.webp", "bubu-hug.webp", "bubu-sweep.png", "bubu-broom.gif", "pair-vacuum.gif", "pair-dance.gif", "pair-dryer.gif", "bubu-flower.gif"),
}

# 点击一二 = 换心情(表情池,幅度适中:不换大场景,播几秒自动回主图)
MOOD_SCENES = ["work", "typing_small", "work_cry", "work_cry2",
               "bubu", "pre_leave", "lunch2"]


def base_period(now=None):
    """当前时间段类别"""
    now = now or datetime.now()
    t = now.time()
    weekend = now.weekday() >= 5
    wake_hour = 9 if weekend else 7
    if t >= dtime(23) or t < dtime(wake_hour):
        return "sleep"
    if t < dtime(wake_hour, 10):
        return "stir"
    if t < dtime(wake_hour, 30):
        return "wake"
    if weekend and (t < dtime(12) or t >= dtime(14)):
        return "weekend"
    if t < dtime(9, 0):
        return "boot"
    if t < dtime(11, 50):
        return "work"
    if t < dtime(12, 0):
        return "pre_leave"
    if t < dtime(12, 30):
        return "lunch"
    if t < dtime(14, 0):
        return "nap"
    if t < dtime(17, 50):
        return "work"
    return "offwork"


# ---------------------------------------------------------------
# 输入监听共享状态
# ---------------------------------------------------------------
INPUT = {
    "last_key": 0.0,
    "last_mouse": 0.0,
    "last_click": 0.0,       # 最近一次左键点击
    "click_burst": 0,        # 连击计数
    "ok": False,
    "clipboard_enabled": False,
    "text_enabled": True,
    "quiet": False,
}


def key_label(key):
    from pynput.keyboard import Key
    SPECIAL = {
        Key.space: "空格", Key.enter: "回车", Key.backspace: "退格",
        Key.tab: "Tab", Key.esc: "Esc", Key.caps_lock: "大写锁",
        Key.up: "↑", Key.down: "↓", Key.left: "←", Key.right: "→",
        Key.delete: "删除", Key.home: "Home", Key.end: "End",
        Key.page_up: "PgUp", Key.page_down: "PgDn",
        Key.print_screen: "截屏", Key.insert: "Ins",
    }
    def _m(*ks):
        return {k for k in ks if k is not None}
    MODS = {}
    for k in _m(Key.shift, getattr(Key, "shift_l", None), Key.shift_r):
        MODS[k] = "Shift"
    for k in _m(Key.ctrl, getattr(Key, "ctrl_l", None), Key.ctrl_r):
        MODS[k] = "Ctrl"
    for k in _m(Key.alt, getattr(Key, "alt_l", None), Key.alt_gr, getattr(Key, "alt_r", None)):
        MODS[k] = "Alt"
    for k in _m(Key.cmd, getattr(Key, "cmd_l", None), getattr(Key, "cmd_r", None)):
        MODS[k] = "Win"
    if key in MODS:
        return "MOD", MODS[key]
    if key in SPECIAL:
        return "KEY", SPECIAL[key]
    name = getattr(key, "name", "") or ""
    if name.startswith("f") and name[1:].isdigit():
        return "KEY", name.upper()
    # Windows 的 Ctrl+C/X/V 可能上报控制字符，使用虚拟键码识别。
    vk = getattr(key, "vk", None)
    if vk in (67, 86, 88):
        return "KEY", chr(vk)
    ch = getattr(key, "char", None)
    if ch and ch.isprintable():
        return "KEY", ch.upper() if len(ch) == 1 else ch
    return "KEY", name.upper() if name else "键"


class InputBridge(QObject):
    artReady = pyqtSignal(str)
    clipText = pyqtSignal(str)
    typedText = pyqtSignal(str)
    clickSync = pyqtSignal()   # 鼠标左键点击 → 粉色鼠标同步"按下"
    keyTap = pyqtSignal()      # 普通按键 → 布布键盘上随机按键"下沉弹起"


def read_clipboard():
    """Windows 原生剪贴板读取（线程安全）
    64位Python必须显式声明 c_void_p，否则句柄截断"""
    try:
        import ctypes
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        CF_UNICODETEXT = 13
        user32.GetClipboardData.restype = ctypes.c_void_p
        user32.GetClipboardData.argtypes = [ctypes.c_uint]
        kernel32.GlobalLock.restype = ctypes.c_void_p
        kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
        kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
        if not user32.OpenClipboard(None):
            return ""
        try:
            h = user32.GetClipboardData(CF_UNICODETEXT)
            if not h:
                return ""
            p = kernel32.GlobalLock(h)
            if not p:
                return ""
            try:
                return ctypes.wstring_at(p).strip()
            finally:
                kernel32.GlobalUnlock(h)
        finally:
            user32.CloseClipboard()
    except Exception:
        return ""


def start_listeners(bridge):
    try:
        from pynput import keyboard, mouse
    except Exception as e:
        print("[warn] pynput 不可用:", e)
        return

    mods = set()

    def on_press(key):
        kind, name = key_label(key)
        if kind == "MOD":
            mods.add(name)
            return
        INPUT["last_key"] = time.time()
        # Only text-entry keys trigger the work scene; shortcuts still count as activity.
        ch = getattr(key, "char", None)
        if not mods.intersection(("Ctrl", "Alt", "Win")) and (name == "空格" or (ch and ch.isprintable())):
            bridge.keyTap.emit()
        # Ctrl+C/X/V → 读剪贴板显示真实内容（重试机制应对延迟渲染）
        if INPUT["clipboard_enabled"] and "Ctrl" in mods:
            c = (name or "").lower()
            if c in ("c", "v", "x"):
                def _later():
                    last = ""
                    for delay in (0.15, 0.4, 0.8):
                        time.sleep(delay)
                        txt = read_clipboard()
                        if txt and txt != last:
                            break
                        last = txt
                    if txt:
                        if len(txt) > 12:
                            txt = txt[:12] + "…"
                        try:
                            bridge.clipText.emit(txt)
                        except Exception:
                            pass
                threading.Thread(target=_later, daemon=True).start()

    def on_release(key):
        kind, name = key_label(key)
        if kind == "MOD":
            mods.discard(name)

    def on_mouse_move(x, y):
        INPUT["last_mouse"] = time.time()

    def on_click(x, y, button, pressed):
        INPUT["last_mouse"] = time.time()
        if pressed and str(button) == "Button.left":
            now = time.time()
            if now - INPUT["last_click"] < 1.0:
                INPUT["click_burst"] += 1
            else:
                INPUT["click_burst"] = 1
            INPUT["last_click"] = now
            # 通知一二：你点了一下鼠标（同步盖章）
            try:
                bridge.clickSync.emit()
            except Exception:
                pass

    try:
        kl = keyboard.Listener(on_press=on_press, on_release=on_release)
        kl.daemon = True
        kl.start()
        ml = mouse.Listener(on_move=on_mouse_move, on_click=on_click)
        ml.daemon = True
        ml.start()
        INPUT["ok"] = True
        print("[info] 键盘/鼠标全局监听已启动", flush=True)
    except Exception as e:
        print("[warn] 监听启动失败:", e, flush=True)


# ---------------------------------------------------------------
# 帧序列播放器（替代 QMovie，PNG 序列完美透明）
# ---------------------------------------------------------------
@lru_cache(maxsize=2)
def reference_sprite(path):
    # The supplied screenshots include wide, solid margins. Crop them first so
    # the edge fill visits only pixels close to the character, even on first use.
    with Image.open(path) as source:
        rgb = source.convert("RGB")
    background = Image.new("RGB", rgb.size, rgb.getpixel((0, 0)))
    bounds = ImageChops.difference(rgb, background).getbbox()
    if bounds:
        left, top, right, bottom = bounds
        rgb = rgb.crop((max(0, left-1), max(0, top-1), min(rgb.width, right+1), min(rgb.height, bottom+1)))
    rgba = rgb.convert("RGBA")
    ImageDraw.floodfill(rgba, (0, 0), (0, 0, 0, 0), thresh=18)
    return rgba.crop(rgba.getbbox()) if rgba.getbbox() else rgba


class FramePlayer(QObject):
    def __init__(self, label):
        super().__init__()
        self.label = label
        self.timer = QTimer()
        self.timer.timeout.connect(self._next_frame)
        self.frames = []      # QPixmap 列表
        self.durations = []   # 毫秒
        self.idx = 0
        self.scene = None

    def load(self, scene):
        """加载场景帧序列"""
        if scene == self.scene:
            return True
        if scene.startswith("photo:") or scene == "bubu-song":
            name = scene[6:]
            path = (BUNDLED_PICTURES["bubu-sweep.png"].with_name("bubu-song.gif")
                    if scene == "bubu-song" else picture_path(name))
            if path is None:
                return False
            frames, durations = [], []
            target = PET_SIZE - 16
            try:
                with Image.open(path) as im:
                    count = getattr(im, "n_frames", 1)
                    varying = False
                    first_pixels = None
                    for i in range(count):
                        im.seek(i)
                        frame = reference_sprite(path).copy() if path in BUNDLED_PICTURES.values() else im.convert("RGBA")
                        frame.thumbnail((target, target), Image.Resampling.LANCZOS)
                        raw = frame.tobytes()
                        if first_pixels is None:
                            first_pixels = raw
                        elif raw != first_pixels:
                            varying = True
                        qimage = QImage(raw, frame.width, frame.height, frame.width * 4, QImage.Format_RGBA8888)
                        frames.append(QPixmap.fromImage(qimage.copy()))
                        durations.append(max(20, int(im.info.get("duration", 100) or 100)))
                    if not varying:
                        # Keep a fixed transparent canvas while gently rocking the still.
                        frames.clear()
                        durations = [110] * 8
                        frame.thumbnail((target - 16, target - 16), Image.Resampling.LANCZOS)
                        for angle in (0, 2, 4, 2, 0, -2, -4, -2):
                            canvas = Image.new("RGBA", (target, target))
                            canvas.alpha_composite(frame, ((target-frame.width)//2, (target-frame.height)//2))
                            raw = canvas.rotate(angle, Image.Resampling.BICUBIC).tobytes()
                            qimage = QImage(raw, target, target, 4 * target, QImage.Format_RGBA8888)
                            frames.append(QPixmap.fromImage(qimage.copy()))
            except (OSError, ValueError):
                return False
            self.stop()
            self.frames, self.durations = frames, durations
            self.idx, self.scene = 0, scene
            self._show()
            self.timer.start(durations[0])
            return True
        sdir = os.path.join(ASSET_DIR, scene)
        if not os.path.isdir(sdir):
            return
        try:
            with open(META_FILE, encoding="utf-8") as f:
                meta = json.load(f)
            info = meta[scene]
        except Exception:
            return
        frames, durations = [], []
        target = PET_SIZE - 16  # 帧缩放到窗口内安全区
        for i in range(info["count"]):
            pm = QPixmap(os.path.join(sdir, f"f{i:03d}.png"))
            if not pm.isNull():
                # 等比缩放到 target 内
                if max(pm.width(), pm.height()) != target:
                    pm = pm.scaled(target, target, Qt.KeepAspectRatio,
                                   Qt.SmoothTransformation)
                frames.append(pm)
                raw = info.get("durations", [])
                duration = raw[i] if i < len(raw) else 100
                try:
                    duration = max(20, int(duration))
                except (TypeError, ValueError):
                    duration = 100
                durations.append(duration)
        if not frames:
            return
        self.stop()
        self.frames = frames
        self.durations = durations
        self.idx = 0
        self.scene = scene
        self._show()
        if len(self.frames) > 1:
            self.timer.start(self.durations[0])
        return True

    def _show(self):
        if self.frames:
            self.label.setPixmap(self.frames[self.idx])

    def _next_frame(self):
        if not self.frames:
            return
        self.idx = (self.idx + 1) % len(self.frames)
        self._show()
        self.timer.start(self.durations[self.idx])

    def stop(self):
        self.timer.stop()
        self.scene = None
        self.frames = []


# ---------------------------------------------------------------
# 气泡
# ---------------------------------------------------------------
class Bubble(QWidget):
    def __init__(self, pet):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                            | Qt.Tool | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.pet = pet
        self.caption = ()
        self.reply_timer = QTimer(self)
        self.reply_timer.setSingleShot(True)
        self.reply_timer.timeout.connect(self.show_reply)
        self.label = QLabel(self)
        self.label.setTextFormat(Qt.PlainText)
        families = set(QFontDatabase().families())
        family = next((f for f in ("Microsoft YaHei UI", "Microsoft YaHei", "SimHei", "Segoe UI") if f in families), QApplication.font().family())
        font = QFont(family, 11)
        font.setStyleStrategy(QFont.PreferAntialias)
        self.label.setFont(font)
        self.label.setWordWrap(True)
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setStyleSheet("""
            color: white; background-color: rgba(80,60,50,235);
            padding: 7px 16px; border-radius: 14px;
        """)
        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.timeout.connect(self.restore_caption)

    def dismiss(self):
        self.caption = ()
        self.reply_timer.stop()
        self.hide_timer.stop()
        self.hide()

    def set_caption(self, lines, speak=True):
        self.dismiss()
        self.caption = lines
        self.speak_caption = speak
        self.restore_caption()
        if lines and speak:
            self.pet.audio.line(lines[0], self.pet.current_scene)

    def restore_caption(self):
        if not self.caption:
            self.hide()
            return
        self.display(self.caption[0], self.pet.x() + self.pet.width() // 2, self.pet.y() - 6)
        if len(self.caption) > 1:
            self.reply_timer.start(5500)

    def show_reply(self):
        if len(self.caption) > 1:
            if self.pet.audio.finishing_line():
                self.reply_timer.start(180)
                return
            self.display(self.caption[1], self.pet.x() + self.pet.width() // 2, self.pet.y() - 6)
            if self.speak_caption:
                self.pet.audio.line(self.caption[1], self.pet.current_scene)


    def popup(self, text, anchor_x, anchor_y):
        self.reply_timer.stop()
        self.display(text, anchor_x, anchor_y)
        self.hide_timer.start(2800)

    def display(self, text, anchor_x, anchor_y):
        if getattr(self.pet,"invisible",False):return
        text = " ".join(text.split())[:72]
        if not text:
            self.hide()
            return
        screen = QApplication.screenAt(QPoint(anchor_x, anchor_y)) or QApplication.primaryScreen()
        bounds = screen.availableGeometry()
        self.label.setText(text)
        width = min(320, bounds.width() - 16,
                    max(72, QFontMetrics(self.label.font()).horizontalAdvance(text) + 36))
        self.label.setFixedWidth(width)
        self.label.adjustSize()
        self.resize(self.label.size())
        self.reanchor(anchor_x, anchor_y, bounds)
        self.show()

    def reanchor(self, anchor_x, anchor_y, bounds=None):
        if bounds is None:
            screen = QApplication.screenAt(QPoint(anchor_x, anchor_y)) or QApplication.primaryScreen()
            bounds = screen.availableGeometry()
        x = max(bounds.left() + 8, min(anchor_x - self.width() // 2, bounds.right() - self.width() - 7))
        y = anchor_y - self.height()
        if y < bounds.top() + 8:
            y = anchor_y + PET_SIZE + 12
        y = max(bounds.top() + 8, min(y, bounds.bottom() - self.height() - 7))
        self.move(x, y)


# ---------------------------------------------------------------
# 主窗口
# ---------------------------------------------------------------
class PetWindow(QWidget):
    def __init__(self, bridge, period_clock=base_period):
        super().__init__()
        self.setWindowTitle("一二桌宠")
        self.audio = PetAudio(self)
        self.bridge = bridge
        self.conversation = Conversation()
        self.chat = None
        from pathlib import Path
        history = StoryHistory(Path(POS_FILE).with_suffix(".stories.json"))
        self.regular_stories = StoryDeck(history=history, name="tap")
        self.idle_stories = StoryDeck(history=history, name="idle")
        self.duet_stories = StoryDeck(DUET_IDS, history=history, name="duet")
        self.chore_stories = StoryDeck(CHORE_IDS, history=history, name="chore")
        self.stories = self.regular_stories
        self.next_line_at = None
        self.next_idle_story = time.time() + IDLE_CHAT_SECONDS
        self.stories_to_song = 4
        self.installing_art = False
        self.notify_art = False
        self.last_pet_tap = 0.0
        self.was_away = False
        self.next_greeting = 0.0
        self.speech_until = 0.0
        self.last_typing_tap = 0.0
        self.work_notice_until = 0.0
        self.quiet_mode = False
        self.idle_observed = False
        self.started_at = time.time()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                            | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)

        self.pic = QLabel(self)
        self.pic.setAlignment(Qt.AlignCenter)

        # 窗口固定尺寸（杜绝大小跳变）
        self.resize(PET_SIZE, PET_SIZE)
        self.pic.setGeometry(0, 0, PET_SIZE, PET_SIZE)

        # 淡入淡出层：切换场景时旧帧叠在上面淡出，露出下面新动画
        self.fade_top = QLabel(self)
        self.fade_top.setAlignment(Qt.AlignCenter)
        self.fade_top.setGeometry(0, 0, PET_SIZE, PET_SIZE)
        self.fade_effect = QGraphicsOpacityEffect(self.fade_top)
        self.fade_top.setGraphicsEffect(self.fade_effect)
        self.fade_top.hide()
        self.fade_anim = QPropertyAnimation(self.fade_effect, b"opacity")
        self.fade_anim.setDuration(420)
        self.fade_anim.setEasingCurve(QEasingCurve.InOutQuad)
        self.fade_anim.finished.connect(self._reveal_scene)
        self.scene_effect = QGraphicsOpacityEffect(self.pic)
        self.scene_effect.setOpacity(1.0)
        self.pic.setGraphicsEffect(self.scene_effect)
        self.scene_fade = QPropertyAnimation(self.scene_effect, b"opacity", self)
        self.scene_fade.setDuration(420)
        self.scene_fade.setEasingCurve(QEasingCurve.InOutQuad)

        self.player = FramePlayer(self.pic)

        # UI 部件层：鼠标层 + 键盘按键层(按真实帧尺寸精确定位)
        self.mouse_layer = QLabel(self)
        self.mouse_layer.setAlignment(Qt.AlignCenter)
        self._mouse_home = (0, 0)
        self.key_layers = []   # [(QLabel, home_xy), ...]
        self._setup_ui_layers()
        self._set_ui_visible(False)
        self.mouse_pulse_timer = QTimer(self)
        self.mouse_pulse_timer.setSingleShot(True)
        self.mouse_pulse_timer.timeout.connect(self._mouse_release)

        # 状态机
        self.period_clock = period_clock
        self.base_period = period_clock()
        self.current_scene = None     # 当前实际播放的动画
        self.temp_scene = None        # 临时动画(观察/彩蛋/typing/盖章)
        self.temp_until = 0.0
        self.observe_phase = 0        # 0无 1观察中 2布布呢 3地铁 4赚钱
        self.next_observe_at = time.time() + random.uniform(15*60, 30*60)
        self.next_rotate_at = 0.0
        self.idle_period = None
        self.idle_context = None
        self.idle_queue = []
        self.pool_scene = None        # 当前池内选中的场景

        # 浮动
        self.float_angle = 0.0
        self.base_pos = None
        self.float_timer = QTimer(self)
        self.float_timer.timeout.connect(self.on_float)

        # 主循环
        self.tick_timer = QTimer(self)
        self.tick_timer.timeout.connect(self.on_tick)
        self.tick_timer.start(150)

        # 气泡
        self.captions = CaptionDeck()
        self.caption_idle_key = None
        self.bubble = Bubble(self)
        self.bridge.artReady.connect(self.on_art_ready)
        self.bridge.clipText.connect(self.on_clip_text)
        self.bridge.typedText.connect(self.on_typed_text)
        self.bridge.clickSync.connect(self.on_click_sync)
        self.bridge.keyTap.connect(self.on_key_tap)

        # 托盘
        self.invisible = False
        self.setup_tray()
        from daily_chat import DailyChat
        self.daily_chat=DailyChat(self)

        # 拖拽
        self.drag_offset = QPoint()
        self.dragging = False
        self.press_pos = None

        # 开机打卡 + 定位
        self.load_pos()
        self.show_idle(self.base_period, 0, time.time())

    # ---------------- UI 部件层 ----------------
    def _setup_ui_layers(self):
        """加载鼠标/按键部件,按真实帧尺寸+居中偏移精确定位"""
        try:
            with open(META_FILE, encoding="utf-8") as f:
                meta = json.load(f)
            ui = meta["ui"]
            if not ui.get("enabled", True):
                return
        except Exception:
            return
        # 帧实际尺寸(从 main 第一帧探测)
        probe = QImageReader(os.path.join(ASSET_DIR, "main", "f000.png"))
        fs = probe.size()
        if not fs.isValid() or fs.width() == 0:
            return
        fw, fh = fs.width(), fs.height()
        # 帧显示:等比缩放到 PET_SIZE-16 内,在 192 窗口居中
        disp = PET_SIZE - 16
        scale = disp / max(fw, fh)
        dw, dh = int(fw * scale), int(fh * scale)
        ox = (PET_SIZE - dw) // 2   # 居中偏移
        oy = (PET_SIZE - dh) // 2

        def place(layer, rect, img_path):
            x, y, w, h = rect
            lx = ox + x * scale
            ly = oy + y * scale
            lw = max(1, int(w * scale))
            lh = max(1, int(h * scale))
            layer.setGeometry(int(lx), int(ly), lw, lh)
            pm = QPixmap(img_path)
            if not pm.isNull():
                layer.setPixmap(pm.scaled(lw, lh, Qt.KeepAspectRatio,
                                          Qt.SmoothTransformation))
            return (int(lx), int(ly))

        # 鼠标层
        self._mouse_home = place(self.mouse_layer, ui["mouse_rect"],
                                 os.path.join(ASSET_DIR, "ui", "mouse.png"))
        # 按键层
        for i, rect in enumerate(ui.get("key_rects", [])):
            lbl = QLabel(self)
            lbl.setAlignment(Qt.AlignCenter)
            home = place(lbl, rect, os.path.join(ASSET_DIR, "ui", f"key{i}.png"))
            self.key_layers.append((lbl, home))

    def _set_ui_visible(self, v):
        # 底图已经移除了鼠标，禁用额外鼠标叠层。
        self.mouse_layer.hide()
        for l, _ in self.key_layers:
            l.setVisible(v)

    def pulse_mouse(self):
        """粉色鼠标被"按下"：下移2px,120ms后弹回"""
        if not self.mouse_layer.isVisible():
            return
        x, y = self._mouse_home
        self.mouse_layer.move(x, y + 2)
        self.mouse_pulse_timer.start(120)

    def _mouse_release(self):
        x, y = self._mouse_home
        self.mouse_layer.move(x, y)

    def pulse_random_key(self):
        """随机一个键盘按键"下沉-弹起"(你敲键时同步)"""
        if not self.key_layers or not self.key_layers[0][0].isVisible():
            return
        lbl, home = random.choice(self.key_layers)
        lbl.move(home[0], home[1] + 2)
        QTimer.singleShot(120, lambda l=lbl, h=home: l.move(h[0], h[1]))

    def poke(self):
        """被戳一下：窗口轻轻跳一下(不换画面,布布保持姿势)"""
        if self.dragging or self.current_scene == "nap":
            return
        self.pulse_random_key()

    # ---------------- 播放控制 ----------------
    def play_scene(self, name):
        if name == self.current_scene:
            return
        old = self.fade_top.pixmap() if not self.fade_top.isHidden() and self.fade_effect.opacity() > .5 else self.pic.pixmap()
        previous = QPixmap(old) if old is not None else None
        instant = name in ("main", "typing") and self.current_scene in ("main", "typing")
        # 先验证新场景；加载失败时继续播放旧场景。
        if not self.player.load(name):
            return
        if self.base_pos is not None:
            self.move(self.base_pos)
        self.base_pos = self.pos()
        self.fade_anim.stop()
        self.fade_top.hide()
        self.scene_fade.stop()
        self.scene_effect.setOpacity(1.0)
        self.pic.show()
        if previous is not None and not instant and self.isVisible():
            # 两层同步交接，避免旧图消失后闪空一帧。
            self.scene_effect.setOpacity(0.0)
            self.scene_fade.setStartValue(0.0)
            self.scene_fade.setEndValue(1.0)
            self.fade_top.setPixmap(previous)
            self.fade_top.show()
            self.fade_effect.setOpacity(1.0)
            self.fade_anim.setStartValue(1.0)
            self.fade_anim.setEndValue(0.0)
            self.scene_fade.start()
            self.fade_anim.start()
        else:
            self.fade_top.clear()
        self.current_scene = name
        self.bubble.dismiss()
        self.caption_idle_key = None
        # 鼠标/按键部件层只在主图/打字画面显示
        self._set_ui_visible(name in ("main", "typing"))
        # 呼吸浮动：午休幅度大(熟睡),主图/打字轻微浮动(布布"活着",头手微动)
        if name == "nap":
            self._float_amp = 4
            self.float_timer.start(40)
        elif name in ("main", "typing"):
            self._float_amp = 2
            self.float_timer.start(40)
        else:
            self.float_timer.stop()

    def _reveal_scene(self):
        self.fade_top.hide()
        self.fade_top.clear()
        self.scene_effect.setOpacity(1.0)

    def play_temp(self, name, duration=None, caption=True):
        self.last_typing_tap = 0.0
        self.temp_scene = name
        self.temp_until = time.time() + (duration if duration is not None else 6.0)
        self.play_scene(name)
        self.caption_idle_key = None
        if caption and self.current_scene == name and not self.quiet_mode and self.period_clock() not in REST_PERIODS:
            self.bubble.set_caption(self.captions.next(name))

    def moveEvent(self, event):
        super().moveEvent(event)
        if hasattr(self, "bubble") and self.bubble.isVisible():
            self.bubble.reanchor(self.x() + self.width() // 2, self.y() - 6)

    def show_idle(self, period, idle_for, now):
        # Only reconsider activity at a scene boundary, so moving the mouse
        # while reading never makes the pet flicker between routines.
        if self.idle_period != period or now >= self.next_rotate_at:
            context = "work_break" if period == "work" and idle_for >= 12 else period
            if self.idle_context != context or not self.idle_queue:
                choices = []
                for name in IDLE_ROUTINES[context]:
                    if name in ART_HASHES or name in BUNDLED_PICTURES:
                        if picture_path(name):
                            choices.append("photo:" + name)
                    else:
                        choices.append(name)
                random.shuffle(choices)
                if len(choices) > 1 and choices[-1] == self.pool_scene:
                    choices[0], choices[-1] = choices[-1], choices[0]
                self.idle_queue = choices
            self.pool_scene = self.idle_queue.pop()
            self.idle_context, self.idle_period = context, period
            self.next_rotate_at = now + random.uniform(30, 45)
        self.play_scene(self.pool_scene)
        if self.current_scene != self.pool_scene:
            self.pool_scene = IDLE_ROUTINES[period][0]
            self.play_scene(self.pool_scene)

        key = (period, self.current_scene)
        if key != self.caption_idle_key:
            self.caption_idle_key = key
            lines = () if period in REST_PERIODS or self.quiet_mode else self.captions.next(self.current_scene)
            self.bubble.set_caption(lines)

    # ---------------- 主状态机 ----------------
    def on_tick(self):
        if getattr(self,"invisible",False): return
        rest = self.period_clock() in REST_PERIODS
        self.audio.allow(not self.quiet_mode and not rest, "安静模式" if self.quiet_mode else "睡眠或起床时段")
        if self.audio.singing():
            self.play_scene("bubu-song")
            if self.player.scene == "bubu-song":
                self.player.timer.stop()
                self.player.idx = min(len(self.player.frames)-1, self.audio.song.position()*15//1000)
                self.player._show()
            return
        if self.chat is not None:
            inactive = time.time() - max(INPUT["last_key"], INPUT["last_mouse"], self.started_at)
            group = self.chat.group
            group.idle_tick(not self.dragging and not self.quiet_mode and self.period_clock() not in REST_PERIODS
                            and inactive >= 12 and (not self.chat.isVisible() or group.isVisible())
                            and self.next_line_at is None and not group.entry.toPlainText().strip())
        if self.dragging:
            return
        now = time.time()

        if self.quiet_mode:
            self.play_scene("nap")
            self.float_timer.stop()
            return
        period = self.period_clock()
        if self.base_period != period and (period in REST_PERIODS or self.base_period in REST_PERIODS):
            self.end_story()
            self.temp_scene = None
            self.observe_phase = 0
            self.last_typing_tap = 0.0
            self.speech_until = 0.0
            self.bubble.dismiss()
            self.was_away = False
            self.started_at = now
        self.base_period = period
        if period in REST_PERIODS:
            self.show_idle(period, 0, now)
            return
        last_activity = max(INPUT["last_key"], INPUT["last_mouse"], self.started_at)
        idle_for = now - last_activity
        chatting = self.chat and self.chat.isVisible()
        if self.last_typing_tap and not chatting:
            if now - self.last_typing_tap < TYPING_WINDOW:
                if now >= self.work_notice_until:
                    self.play_scene("typing")
                return
            self.last_typing_tap = 0.0
        if self.next_line_at is not None:
            if chatting or INPUT["last_key"] > self.last_pet_tap:
                self.end_story()
                self.bubble.dismiss()
                self.temp_scene = None
            elif now >= self.next_line_at:
                if self.audio.finishing_line() and now < self.next_line_at + 3:
                    return
                if self.stories.beat < 4:
                    self.tap_pet(continuing=True)
                else:
                    ending = self.current_scene
                    episode = self.stories.current
                    self.end_story()
                    self.play_pair(ending, episode)
                return
        if (self.next_line_at is None and now >= self.next_idle_story and idle_for >= IDLE_CHAT_SECONDS
                and not self.temp_scene and not chatting):
            if self.stories_to_song == 0 and not self.audio.reading and not self.audio.previewing:
                self.stories_to_song = random.randint(5, 8)
                self.daily_song()
                return
            self.stories_to_song = max(0, self.stories_to_song - 1)
            self.stories = self.idle_stories
            self.tap_pet()
            return
        if idle_for > 90:
            self.was_away = True
        elif self.was_away and idle_for < 2:
            self.was_away = False
            if now >= self.next_greeting and self.next_line_at is None and not chatting:
                self.next_greeting = now + 600
                self.last_pet_tap = 0.0
                self.react("observe", "一二：你回来啦！我正拿放大镜找布布呢。")
                return
        if idle_for <= IDLE_OBSERVE_SEC:
            self.idle_observed = False

        # 1. 临时动画进行中
        if self.temp_scene and now < self.temp_until:
            return

        # 临时动画结束
        if self.temp_scene:
            ended = self.temp_scene
            self.temp_scene = None
            if ended == "observe" and self.observe_phase == 1:
                # 观察布布 → 给老婆赚钱。
                self.observe_phase = 4
                self.play_temp("wife", 6.0)
                return
            elif ended == "bubu" and self.observe_phase == 2:
                # "布布呢?"之后 → 布布坐地铁出现!
                self.observe_phase = 3
                self.play_temp("subway", 6.0)
                return
            elif (ended, self.observe_phase) in (("subway", 3), ("wife", 4)):
                # 两条互动链播放完毕，恢复基础场景。
                self.observe_phase = 0
                self.next_observe_at = now + random.uniform(15*60, 30*60)
            # 其他临时结束 → 回基础场景（下方逻辑处理）

        # 2. 打字联动（工作时段；吃饭也敲键盘哈哈）
        # Automatic observation has lower priority than typing and explicit actions.
        if period == "work" and self.observe_phase == 0:
            if now >= self.next_observe_at:
                self.observe_phase = 1
                self.play_temp("observe", 5.0)
                return
            if idle_for > IDLE_OBSERVE_SEC and not self.idle_observed:
                self.idle_observed = True
                self.observe_phase = 1
                self.play_temp("observe", 5.0)
                return

        # 避免小剧场开始前短暂插播另一张闲置图。
        if (self.current_scene == self.pool_scene and self.idle_period == period
                and not chatting and now >= self.next_rotate_at
                and 0 < max(self.next_idle_story - now, IDLE_CHAT_SECONDS - idle_for) < 15):
            return
        self.show_idle(period, idle_for, now)

    def on_float(self):
        """呼吸浮动：只垂直轻微动(不旋转不斜着),让布布一直"活着" """
        if self.dragging or self.press_pos is not None or self.quiet_mode:
            return
        self.float_angle += 0.03
        if self.base_pos is None:
            self.base_pos = self.pos()
        amp = getattr(self, "_float_amp", 2)
        dy = int(math.sin(self.float_angle) * amp)
        self.move(self.base_pos.x(), self.base_pos.y() + dy)

    # ---------------- 气泡 ----------------
    def on_clip_text(self, text):
        if self.daily_chat.isActiveWindow():return
        if self.period_clock() in REST_PERIODS:
            return
        if self.quiet_mode or self.next_line_at is not None or not INPUT["clipboard_enabled"]:
            return
        p = self.pos()
        cx = p.x() + self.width() // 2
        self.bubble.popup(text, cx, p.y() - 6)

    def on_typed_text(self, text):
        if self.daily_chat.isActiveWindow():return
        if self.period_clock() in REST_PERIODS:
            return
        if (self.chat and self.chat.isVisible() and self.chat.isActiveWindow()) or time.time() < self.speech_until:
            return
        if not text or self.quiet_mode or not INPUT["text_enabled"]:
            if self.bubble.caption:
                return
            self.bubble.dismiss()
            return
        self.bubble.popup(text, self.x() + self.width() // 2, self.y() - 6)

    def on_click_sync(self):
        """你按了一下鼠标 → 主图里的粉色鼠标同步"按下"（局部动,不切画面）"""
        self.pulse_mouse()

    def on_key_tap(self):
        if self.daily_chat.isActiveWindow():return
        if self.invisible:return
        if self.period_clock() in REST_PERIODS:
            return
        if self.quiet_mode or self.dragging or (self.chat and self.chat.isVisible()):
            return
        now = time.time()
        entering = not self.last_typing_tap or now - self.last_typing_tap >= TYPING_WINDOW
        self.last_typing_tap = now
        if entering:
            self.bubble.dismiss()
            self.caption_idle_key = None
            self.end_story()
            self.next_idle_story = now + IDLE_CHAT_SECONDS
            self.was_away = False
            self.temp_scene = None
            self.observe_phase = 0
            self.work_notice_until = now + WORK_NOTICE_SECONDS
            self.speech_until = self.work_notice_until
            self.bubble.popup("一二: 我要继续工作去了", self.x() + self.width() // 2, self.y() - 6)
            self.audio.line("一二: 我要继续工作去了")
        elif self.current_scene == "typing":
            self.pulse_random_key()

    # ---------------- 鼠标交互 ----------------
    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton:
            self.press_pos = ev.globalPos()
            self.drag_offset = ev.globalPos() - self.pos()
            self.dragging = False
            self.base_pos = None
        elif ev.button() == Qt.RightButton:
            self.show_menu(ev.globalPos())

    def show_menu(self, gpos):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu { background: white; border-radius: 8px; padding: 4px; }
            QMenu::item { padding: 6px 24px; font-size: 13px; }
            QMenu::item:selected { background: #FFE3E3; color: #333; }
        """)
        self.populate_menu(menu)
        menu.exec_(gpos)
        menu.deleteLater()

    def do_interact(self, action, duration=6):
        if self.period_clock() in REST_PERIODS:
            return
        self.end_story()
        self.quiet_mode = False
        INPUT["quiet"] = False
        self.observe_phase = 0
        if action == "__observe_flow__":
            self.observe_phase = 1
            self.play_temp("observe", 5.0)
        elif action == "__where_bubu__":
            self.observe_phase = 2
            self.play_temp("bubu", 4.0)
        elif action == "__random_work__":
            scene = random.choice(("work", "factory"))
            self.play_temp(scene, duration)
        elif action == "__random_lunch__":
            scene = random.choice(("lunch", "lunch2"))
            self.play_temp(scene, duration)
        else:
            self.play_temp(action, duration)

    def mouseMoveEvent(self, ev):
        if ev.buttons() & Qt.LeftButton and self.press_pos is not None:
            if not self.dragging:
                if (ev.globalPos() - self.press_pos).manhattanLength() > 8:
                    self.dragging = True
                    self.float_timer.stop()
            if self.dragging:
                self.move(ev.globalPos() - self.drag_offset)

    def mouseReleaseEvent(self, ev):
        if ev.button() == Qt.LeftButton:
            if self.dragging:
                self.keep_on_screen()
                self.base_pos = self.pos()
                self.save_pos()
            else:
                self.tap_pet()
            self.dragging = False
            self.press_pos = None
            self.base_pos = self.pos()
            if self.current_scene in ("main", "typing", "nap") and not self.quiet_mode:
                self.float_timer.start(40)

    def react(self, scene, line, duration=6, take=None):
        if self.invisible:return
        if self.period_clock() in REST_PERIODS:
            return
        if self.quiet_mode:
            return
        self.observe_phase = 0
        self.speech_until = time.time() + 3
        self.play_temp(scene, duration, caption=False)
        if scene.startswith("photo:") and self.current_scene != scene:
            self.play_temp(self.story_fallback(line), duration, caption=False)
        self.bubble.dismiss()
        self.bubble.popup(line, self.x() + self.width() // 2, self.y() - 6)
        self.audio.line(line, scene, take)

    def tap_pet(self, continuing=False):
        if self.period_clock() in REST_PERIODS:
            return
        if self.quiet_mode:
            return
        now = time.time()
        image, line = self.stories.next(restart=not continuing and now - self.last_pet_tap > 15)
        self.last_pet_tap = now
        scene = "photo:" + image if picture_path(image) else self.story_fallback(line)
        take = None
        if self.stories.current in COMFORT_IDS:
            episode = COMFORT[self.stories.current - COMFORT_IDS[0]]
            take = episode[self.stories.beat - 1][2]
        else:
            take = self.audio.story_take(line, MOODS[self.stories.current][self.stories.beat - 1])
        duration = min(11.0, 8.5 + max(0, len(line) - 15) * .15)
        self.react(scene, line, duration, take)
        self.next_line_at = self.temp_until
        self.bubble.set_caption((line,), speak=False)
        self.speech_until = self.next_line_at

    def daily_song(self):
        self.end_story()
        if self.audio.enabled("voice") and not self.audio.blocked:
            self.audio.toggle_song(automatic=True)
        self.play_temp("bubu-song", 10.2, caption=False)
        self.bubble.set_caption(("一二：点一首《布布之歌》！", "布布：好呀，这首唱给你听。"), speak=False)

    def start_duet(self):
        self.start_theme(self.duet_stories)

    def start_theme(self, deck):
        if self.period_clock() in REST_PERIODS:
            return
        self.set_quiet_mode(False)
        self.end_story()
        self.stories = deck
        self.tap_pet()

    def end_story(self):
        self.stories = self.regular_stories
        self.next_line_at = None
        self.next_idle_story = time.time() + random.uniform(65, 95)
        self.last_pet_tap = 0.0

    def play_pair(self, ending, episode):
        last_line = self.bubble.caption
        coda = STORY_CODAS.get(episode)
        if coda and picture_path(coda[0]):
            self.play_temp("photo:" + coda[0], 10, caption=False)
            self.bubble.set_caption((coda[1],), speak=False)
            self.audio.line(coda[1], ending, self.audio.story_take(coda[1], CODA_MOODS[episode]))
        else:
            self.play_temp(ending, 6, caption=False)
            self.bubble.set_caption(last_line or self.captions.next(ending), speak=False)

    @staticmethod
    def story_fallback(line):
        return "wife" if line.startswith("布布：") else "observe"

    def get_story_art(self):
        if all((ART_DIR / name).is_file() for name in ART_HASHES):
            os.startfile(str(ART_DIR))
            return
        self.fetch_story_art(notify=True)

    def refresh_installed_art(self):
        # An existing personal pack records the user's earlier choice to fetch art.
        if any((ART_DIR / name).is_file() for name in ART_HASHES) and not all(
                (ART_DIR / name).is_file() for name in ART_HASHES):
            self.fetch_story_art(notify=False)

    def fetch_story_art(self, notify):
        self.notify_art = self.notify_art or notify
        if notify:
            self.bubble.popup("正在补齐个人配图…", self.x() + self.width() // 2, self.y() - 6)
        if self.installing_art:
            return
        self.installing_art = True
        def download():
            try:
                install_pictures()
                message = f"{len(ART_HASHES)} 张动态配图准备好了！"
            except Exception:
                message = "部分配图未完成，稍后可在菜单继续获取。"
            self.bridge.artReady.emit(message)
        threading.Thread(target=download, daemon=True).start()

    def on_art_ready(self, message):
        self.installing_art = False
        notify, self.notify_art = self.notify_art, False
        if not notify or self.quiet_mode or self.period_clock() in REST_PERIODS:
            return
        self.bubble.popup(message, self.x() + self.width() // 2, self.y() - 6)

    def open_chat(self):
        self.last_typing_tap = 0.0
        self.end_story()
        if self.chat is None:
            self.chat = ChatWindow(self, self.conversation)
        if self.chat.isMinimized(): self.chat.showNormal()
        self.chat.show()
        self.chat.raise_()
        self.chat.activateWindow()
        if self.chat.tabs.currentWidget() == self.chat.room:
            self.chat.room.entry.setFocus()
        elif self.chat.tabs.currentWidget() == self.chat.group:
            self.chat.group.entry.setFocus()
        else:
            self.chat.entry.setFocus()

    def populate_menu(self, menu):
        menu.addAction("和一二聊聊…", self.open_chat)
        mute = menu.addAction("静音模式（保留动作和字幕）")
        mute.setCheckable(True)
        mute.setChecked(not self.audio.enabled("voice"))
        mute.triggered.connect(self.set_muted)
        menu.aboutToShow.connect(lambda: mute.setChecked(not self.audio.enabled("voice")))
        menu.addSeparator()
        quiet = menu.addAction("安静模式")
        quiet.setCheckable(True)
        quiet.setChecked(self.quiet_mode)
        quiet.toggled.connect(self.set_quiet_mode)
        # 托盘菜单常驻，打开时同步右键菜单修改后的状态。
        menu.aboutToShow.connect(lambda: quiet.setChecked(self.quiet_mode))
        settings = menu.addMenu("设置")
        art_action = settings.addAction("个人剧情配图…", self.get_story_art)
        def art_label():
            ready = all((ART_DIR / name).is_file() for name in ART_HASHES)
            art_action.setText("打开个人剧情配图" if ready else f"从公开素材库获取 {len(ART_HASHES)} 张动态配图…")
        settings.aboutToShow.connect(art_label)
        typed = settings.addAction("实时显示输入文字")
        typed.setCheckable(True)
        typed.setChecked(INPUT["text_enabled"])
        typed.toggled.connect(lambda enabled: INPUT.update(text_enabled=enabled))
        settings.aboutToShow.connect(lambda: typed.setChecked(INPUT["text_enabled"]))
        clip = settings.addAction("显示剪贴板文字")
        clip.setCheckable(True)
        clip.setChecked(INPUT["clipboard_enabled"])
        clip.toggled.connect(lambda enabled: INPUT.update(clipboard_enabled=enabled))
        settings.aboutToShow.connect(lambda: clip.setChecked(INPUT["clipboard_enabled"]))
        usage = settings.addAction("允许统计设备版本和在线状态")
        usage.setCheckable(True)
        settings.aboutToShow.connect(lambda: usage.setChecked(getattr(self, 'usage_enabled', lambda: False)()))
        usage.triggered.connect(lambda enabled: self.set_usage(enabled))
        settings.addAction("API Key…", lambda: self.chat.group.configure_key())
        settings.addAction("回到屏幕内", self.reset_position)
        menu.addSeparator()

        cloak = menu.addAction("隐身", self.toggle_invisible)
        menu.aboutToShow.connect(lambda: cloak.setText("召唤一二布布" if self.invisible else "隐身"))
        menu.addAction("检查更新…", self.manual_update)
        boot = menu.addAction("开机自启")
        boot.setCheckable(True)
        boot.setChecked(self.startup_settings().contains("YierDeskPet"))
        menu.aboutToShow.connect(lambda: boot.setChecked(self.startup_settings().contains("YierDeskPet")))
        boot.triggered.connect(self.set_startup)
        menu.addAction("退出桌宠", QApplication.quit)

    def set_muted(self, muted):
        self.audio.set_option("voice",not muted)
        if muted:
            self.daily_chat.stop_voice()
            self.audio.stop_song()

    def set_quiet_mode(self, enabled):
        if self.quiet_mode == enabled:
            return
        self.was_away = False
        self.last_pet_tap = 0.0
        self.end_story()
        self.last_typing_tap = 0.0
        self.quiet_mode = enabled
        if enabled and hasattr(self,"daily_chat"):self.daily_chat.dismiss()
        if enabled:
            self.audio.stop_song()
        INPUT["quiet"] = enabled
        self.temp_scene = None
        self.observe_phase = 0
        self.bubble.dismiss()
        self.on_tick()
        if not enabled and self.current_scene in ("main", "typing", "nap"):
            self.float_timer.start(40)

    def keep_on_screen(self):
        screen = QApplication.screenAt(self.frameGeometry().center()) or QApplication.primaryScreen()
        rect = screen.availableGeometry()
        self.move(max(rect.left(), min(self.x(), rect.right() - self.width() + 1)),
                  max(rect.top(), min(self.y(), rect.bottom() - self.height() + 1)))

    def reset_position(self):
        rect = QApplication.primaryScreen().availableGeometry()
        self.move(rect.right() - self.width() - 40, rect.bottom() - self.height() - 40)
        self.keep_on_screen()
        self.base_pos = self.pos()
        self.save_pos()

    # ---------------- 位置记忆 ----------------
    def load_pos(self):
        try:
            with open(POS_FILE, encoding="utf-8") as f:
                x, y = json.load(f)
            if type(x) is int and type(y) is int:
                self.move(x, y)
                self.keep_on_screen()
                self.base_pos = self.pos()
                return
        except (OSError, ValueError, TypeError):
            pass
        self.reset_position()

    def save_pos(self):
        try:
            with open(POS_FILE, "w", encoding="utf-8") as f:
                json.dump([self.x(), self.y()], f)
        except Exception:
            pass

    # ---------------- 托盘 ----------------
    def toggle_invisible(self, checked=False):
        self.invisible = not self.invisible
        if self.invisible:
            self.daily_chat.dismiss()
            self.end_story()
            self.temp_scene=None
            self.audio.stop_song()
            self.audio.allow(False,"隐身")
            self.bubble.dismiss()
            self.hide()
            self.tray.showMessage("一二和布布已隐身","右键任务栏通知区域里的桌宠图标，选择「召唤一二布布」。",QSystemTrayIcon.Information,3500)
        else:
            self.show()
            self.raise_()
            self.on_tick()

    @staticmethod
    def startup_settings():
        from PyQt5.QtCore import QSettings
        return QSettings(r"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run",QSettings.NativeFormat)

    def set_startup(self, enabled):
        import shutil
        from pathlib import Path
        from PyQt5.QtWidgets import QMessageBox
        settings=self.startup_settings()
        try:
            if enabled:
                target=Path(os.environ["LOCALAPPDATA"])/"YierDeskPet"/"YierDeskPet-Start.exe"
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(Path(BASE_DIR)/"deskpet-updater.exe",target)
                settings.setValue("YierDeskPet", '"'+str(target)+'"')
            else:settings.remove("YierDeskPet")
            settings.sync()
            if settings.status()!=settings.NoError:raise OSError("无法保存自启设置")
        except OSError as exc:
            QMessageBox.warning(self,"开机自启",str(exc))

    def manual_update(self):
        import subprocess
        from PyQt5.QtWidgets import QMessageBox
        try:
            if getattr(self,"manual_process",None) is None or self.manual_process.poll() is not None:
                self.manual_process=subprocess.Popen([os.path.join(BASE_DIR,"deskpet-updater.exe"),"--manual",str(BUILD_VERSION),str(os.getpid())])
        except OSError as exc:
            QMessageBox.warning(self,"检查更新",str(exc))

    def setup_tray(self):
        # 用第一帧做图标
        icon_path = os.path.join(ASSET_DIR, "work", "f000.png")
        icon = QIcon(icon_path)
        self.tray = QSystemTrayIcon(icon, self)
        menu = QMenu(self)
        self.populate_menu(menu)
        self.tray.setContextMenu(menu)
        self.tray.setToolTip("一二打工人桌宠")
        self.tray.show()


def main():
    # 单实例锁
    import socket
    lock_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
        lock_sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    try:
        lock_sock.bind(("127.0.0.1", 57575))
        lock_sock.listen(1)
    except OSError:
        lock_sock.close()
        try:
            with socket.create_connection(("127.0.0.1", 57575), timeout=1):
                pass  # 现有实例收到连接后显示并恢复位置。
        except OSError:
            raise RuntimeError("桌宠启动端口被占用，且无法连接现有实例。")
        return

    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    bridge = InputBridge()
    pet = PetWindow(bridge)
    pet.chat = ChatWindow(pet, pet.conversation)
    pet.show()
    from pet_metrics import attach
    attach(pet, BUILD_VERSION)
    QTimer.singleShot(1200, pet.refresh_installed_art)
    lock_sock.setblocking(False)

    def activate_existing():
        try:
            conn, _ = lock_sock.accept()
        except BlockingIOError:
            return
        conn.close()
        if pet.invisible:pet.toggle_invisible()
        pet.reset_position()
        pet.show()
        pet.raise_()
        pet.bubble.popup("我在这里呀！", pet.x() + pet.width() // 2, pet.y() - 6)

    activation_timer = QTimer(pet)
    activation_timer.timeout.connect(activate_existing)
    from update_signal import listen
    activation_timer.timeout.connect(listen(app))
    activation_timer.start(200)
    app.aboutToQuit.connect(lock_sock.close)

    t = threading.Thread(target=start_listeners, args=(bridge,), daemon=True)
    t.start()
    from text_mirror import start_text_mirror
    threading.Thread(target=start_text_mirror, args=(bridge, INPUT), daemon=True).start()

    print("[info] 一二桌宠已启动", flush=True)
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
