"""Play an authenticated, self-hosted rendition of a selected chat message."""
import io
import json
import tempfile
import threading
import wave
import weakref
from collections import OrderedDict
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from PyQt5 import sip
from PyQt5.QtCore import QObject, QUrl, pyqtSignal
from PyQt5.QtMultimedia import QSoundEffect
from PyQt5.QtWidgets import QStyle


class MessageVoice(QObject):
    ready = pyqtSignal(object, object, str)

    def __init__(self, parent):
        super().__init__(parent)
        self.button = self.status = self.job = None
        self.audio_dir = tempfile.TemporaryDirectory(prefix="deskpet-voice-")
        self.path = None
        self.player = None
        self.cache = OrderedDict()
        self.cache_bytes = 0
        self.waiting = OrderedDict()
        self.preparing = {}
        self.buttons = weakref.WeakValueDictionary()
        self.ready.connect(self.finish)

    def stop(self):
        if self.job is not None:
            self.job.set()
        self.job = None
        if self.player is not None:
            if hasattr(self.parent(), "audio"):
                self.parent().audio.set_reading(False)
            self.player.stop()
            self.player.setSource(QUrl())
            self.player.deleteLater()
            self.player = None
        if self.path:
            self.path.unlink(missing_ok=True)
            self.path = None
        if self.button is not None and not sip.isdeleted(self.button):
            self.button.setIcon(self.button.style().standardIcon(QStyle.SP_MediaVolume))
            self.button.setText("播放" if self.button.property("prepared") else "朗读")
            self.button.setToolTip("用角色原声朗读")
        self.button = self.status = self.job = None

    def report(self, message):
        if self.status is not None and not sip.isdeleted(self.status):
            self.status.setText(message)

    @staticmethod
    def key(actor, text, url, invite, session):
        code = session.get("code")
        return (url, code, session.get("member"), "" if code else invite, actor, text)

    def mark(self, key, prepared):
        button = self.buttons.get(key)
        if button is not None and not sip.isdeleted(button):
            button.setProperty("prepared", prepared)
            if self.button is not button:
                button.setText("播放" if prepared else "朗读")

    def prepare(self, button, actor, text, url, invite, session):
        key = self.key(actor, text, url, invite, session)
        self.buttons[key] = button
        if key in self.cache:
            self.mark(key, True)
        elif key not in self.preparing and (self.job is None or key != self.job.cache_key):
            self.waiting[key] = None
            if len(self.waiting) > 10:
                self.waiting.popitem(last=False)
            self.pump()

    def pump(self):
        while self.waiting and len(self.preparing) < 2:
            key, _ = self.waiting.popitem(last=False)
            job = threading.Event()
            job.cache_key = key
            self.preparing[key] = job
            self.fetch(job, prepare=True)

    def forget_room(self, code):
        if not code:
            return
        for key in list(self.waiting):
            if key[1] == code:
                del self.waiting[key]
        for key in list(self.preparing):
            if key[1] == code:
                self.preparing.pop(key).set()
        for key in list(self.cache):
            if key[1] == code:
                self.cache_bytes -= len(self.cache.pop(key))
        self.pump()

    def toggle(self, button, status, actor, text, url, invite, session):
        same = self.button is button
        self.stop()
        if same:
            status.setText("朗读已停止")
            return
        job = threading.Event()
        key = job.cache_key = self.key(actor, text, url, invite, session)
        self.buttons[key] = button
        self.job, self.button, self.status = job, button, status
        if key in self.cache:
            self.cache.move_to_end(key)
            self.finish(job, self.cache[key], actor)
            return
        button.setText("合成中 · 取消")
        button.setToolTip("取消这条回复的朗读")
        self.report("正在等" + actor + "的语音，首次合成需要一点时间…")
        self.waiting.pop(key, None)
        if key in self.preparing:
            self.preparing.pop(key).set()
        self.fetch(job, prepare=False)
        self.pump()

    def fetch(self, job, prepare):
        url, code, member, invite, actor, text = job.cache_key
        payload = {"speak": True, "actor": actor, "text": text, "prepare": prepare}
        headers = {"Content-Type": "application/json"}
        if code:
            payload.update(code=code, member=member)
        elif invite:
            headers["Authorization"] = "Bearer " + invite
        request = Request(url, json.dumps(payload).encode(), headers)

        def fetch():
            try:
                for _ in range(100):
                    if job.is_set():
                        return
                    with urlopen(request, timeout=20) as response:
                        if response.status == 200:
                            self.ready.emit(job, response.read(), actor)
                            return
                        if response.status != 202:
                            raise ValueError
                    job.wait(4 if prepare else 2.5)
            except HTTPError as exc:
                error = {403: "请重新连接群聊后再朗读", 429: "语音队列已满，请稍后再点"}.get(
                    exc.code, "语音服务暂时无法合成，请稍后再试")
            except (OSError, ValueError):
                error = "语音连接中断，请再点一次"
            else:
                error = "语音等待超时，请再点一次"
            self.ready.emit(job, None, error)

        threading.Thread(target=fetch, daemon=True).start()

    def finish(self, job, audio, label):
        key = job.cache_key
        background = self.preparing.get(key) is job
        if background:
            del self.preparing[key]
            self.pump()
        elif self.job is not job:
            return
        if audio is not None and key not in self.cache:
            try:
                with wave.open(io.BytesIO(audio)) as wav:
                    if not wav.getnframes():
                        raise wave.Error("empty audio")
            except (wave.Error, EOFError):
                audio, label = None, "语音文件异常，请重试"
            else:
                self.cache[key] = audio
                self.cache_bytes += len(audio)
                self.mark(key, True)
                while self.cache_bytes > 16 * 1024 * 1024:
                    expired, old = self.cache.popitem(last=False)
                    self.cache_bytes -= len(old)
                    self.mark(expired, False)
        if background:
            return
        if sip.isdeleted(self.button):
            self.stop()
            return
        if audio is None:
            self.report(label)
            self.stop()
            return
        try:
            with tempfile.NamedTemporaryFile(dir=self.audio_dir.name, suffix=".wav", delete=False) as file:
                self.path = Path(file.name)
                file.write(audio)
        except (OSError, RuntimeError, wave.Error, EOFError):
            self.report("语音播放失败，请检查声音输出设备")
            self.stop()
            return
        if hasattr(self.parent(), "audio"):
            self.parent().audio.set_reading(True)
        player = self.player = QSoundEffect(self)
        started = False

        def changed():
            nonlocal started
            if self.job is not job:
                return
            if player.status() == QSoundEffect.Error:
                self.report("语音播放失败，请检查声音输出设备")
                self.stop()
            elif player.isPlaying() and player.status() == QSoundEffect.Ready:
                started = True
                self.report(label + "正在朗读…")
                if not sip.isdeleted(self.button):
                    self.button.setText("朗读中 · 停止")
                    self.button.setToolTip("停止这条回复的朗读")
            elif started and not player.isPlaying():
                self.report("朗读完毕")
                self.stop()

        player.playingChanged.connect(changed)
        player.statusChanged.connect(changed)
        player.setSource(QUrl.fromLocalFile(str(self.path)))
        player.play()
