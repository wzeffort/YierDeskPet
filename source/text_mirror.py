"""从支持 Windows 辅助功能的当前文本框读取变化；不记录输入内容。"""
import ctypes
import re
import time
from ctypes import wintypes


COMPOSING = object()
# Some edit controls expose raw pinyin as ordinary text during composition.
PINYIN_KEYS = re.compile(r"[A-Za-züÜāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ'’＇]+")


def chinese_keyboard():
    user = ctypes.windll.user32
    user.GetForegroundWindow.restype = wintypes.HWND
    user.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
    thread = user.GetWindowThreadProcessId(user.GetForegroundWindow(), None)
    return bool(thread and user.GetKeyboardLayout(thread) & 0x3ff == 0x04)



def inserted_text(before, after):
    left = 0
    while left < min(len(before), len(after)) and before[left] == after[left]:
        left += 1
    right = 0
    while right < min(len(before) - left, len(after) - left) and before[-1-right] == after[-1-right]:
        right += 1
    return after[left:len(after)-right if right else len(after)]


class MirrorState:
    def __init__(self):
        self.composing = False
        self.identity = None
        self.previous = None
        self.recent = ""

    def update(self, identity, value, active):
        if value is COMPOSING:
            if identity != self.identity:
                self.__init__()
                self.identity = identity
                return ""
            self.composing = True
            return None
        committed = self.composing and identity == self.identity
        self.composing = False
        if identity != self.identity or value is None:
            had_text = bool(self.recent)
            self.identity, self.previous, self.recent = identity, value, ""
            return "" if had_text else None
        if self.previous is None:
            self.previous = value
            return ""
        before, self.previous = self.previous, value
        if before == value:
            return None
        addition = inserted_text(before, value)
        if not (active or committed) or not addition:
            self.recent = ""
            return ""
        self.recent = (self.recent + addition.replace("\n", " ").replace("\r", " "))[-18:]
        return self.recent


INPUT_HINTS = {"随心输入", "随心随入", "随心输入…", "随心输入...", "请输入", "请输入文字", "点击输入"}


def normalize_value(value):
    # 将输入法/编辑框占位文字作为空基线，不能当成用户输入显示。
    return "" if value.strip() in INPUT_HINTS else value


def read_focused(auto):
    control = auto.GetFocusedControl()
    if control is None or control.IsPassword:
        return None, None
    identity = tuple(control.GetRuntimeId())
    class_name = (control.ClassName or "").lower()
    if any(marker in class_name for marker in ("msctfime", "ime_ui", "candidate", "imecandidate")):
        return identity, None
    # 仅处理可编辑文本框或编辑文档，避免抓取网页/按钮的文字。
    if control.ControlType not in (auto.ControlType.EditControl, auto.ControlType.DocumentControl):
        return identity, None
    edit = control.GetPattern(auto.PatternId.TextEditPattern)
    if edit:
        try:
            if edit.GetActiveComposition() is not None:
                return identity, COMPOSING
        except Exception:
            pass  # Providers may advertise TextEdit without implementing composition.
    def visible_value(value):
        if len(value) > 8192:
            return None
        value = normalize_value(value)
        return PINYIN_KEYS.sub("", value) if chinese_keyboard() else value

    value_pattern = control.GetPattern(auto.PatternId.ValuePattern)
    if value_pattern and not value_pattern.IsReadOnly:
        value = value_pattern.Value
        return identity, visible_value(value)
    text_pattern = control.GetPattern(auto.PatternId.TextPattern)
    if text_pattern:
        value = text_pattern.DocumentRange.GetText(8193)
        return identity, visible_value(value)
    return identity, None


def start_text_mirror(bridge, shared):
    import uiautomation as auto
    state = MirrorState()
    with auto.UIAutomationInitializerInThread():
        while True:
            try:
                if not shared.get("text_enabled", True) or shared.get("quiet", False):
                    identity, value = None, None
                else:
                    identity, value = read_focused(auto)
                active = time.time() - shared.get("last_key", 0) < 1.0
                text = state.update(identity, value, active)
                if text is not None:
                    bridge.typedText.emit(text)
            except Exception:
                state = MirrorState()
                try:
                    bridge.typedText.emit("")
                except RuntimeError:
                    return
            time.sleep(0.1)
