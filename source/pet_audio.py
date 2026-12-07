"""Opt-in local voice for the Windows pet."""
import random
import wave
from PyQt5.QtCore import QTemporaryDir
from functools import lru_cache
from pathlib import Path

from PyQt5.QtCore import QSettings, QTimer, QUrl
from PyQt5.QtMultimedia import QMediaContent, QMediaPlayer, QSoundEffect



SOUNDS = Path(__file__).resolve().parent / "sounds"
YIER_CALLS = ("yier-original-call", "yier-original-answer", "yier-original-little-bubu")
BEAR_CALLS = {actor: tuple(f"{actor}-bear-{index}" for index in range(8))
              for actor in ("yier", "bubu")}
YIER_CHAT = BEAR_CALLS["yier"]
SCENE_VOICES = {
    "oops": ("哎呀", ("哎呀", "哎哟", "糟了", "吓我一跳"), ()),
    "adada": ("啊哒哒", ("阿达哒", "啊哒哒", "阿哒哒"), ("yier-rope", "pair-dance")),
    "grumpy": ("生气", ("我生气", "气死我", "气鼓鼓", "气呼呼", "不理你啦"), ("yier-pout",)),
    "mischief": ("得意坏笑", ("嘿嘿", "略！", "被我骗", "你上当"), ("yier-magic", "yier-tongue")),
    "nuzzle": ("撒娇哼唧", ("想靠", "给我抱", "再抱", "贴一下", "抱抱我"), ("yier-cuddle", "bubu-cuddle", "bubu-embrace")),
    "giggle": ("开心咯咯笑", ("哈哈", "嘻嘻", "好痒", "笑出声", "笑死我"), ("yier-clap", "yier-cheer")),
}
YIER_VOICE = ("yier-spoken-hello", "yier-spoken-okay", *YIER_CHAT, *YIER_CALLS,
              *("yier-scene-" + key for key in SCENE_VOICES))


def yier_choices(line, scene=""):
    if any(word in line for word in ("我好委屈", "我委屈", "我想哭", "我好难过", "呜呜", "呜哇", "欺负我")):
        return ("yier-bear-cry",)
    if any(word in line for word in ("阿达哒", "啊哒哒", "阿哒哒", "哒哒", "阿达达")):
        return YIER_CHAT
    for key, (_, cues, _) in SCENE_VOICES.items():
        if any(cue in line for cue in cues):
            return ("yier-scene-" + key,)
    if line.startswith(("大家好", "你好", "早安", "早呀", "早上好", "晚上好", "嗨", "哈喽")):
        return ("yier-spoken-hello",)
    if line.startswith(("好呀", "好哇", "好啦", "好啊", "好的", "好，", "嗯，好")):
        return ("yier-spoken-okay",)
    image = Path(scene.removeprefix("photo:")).stem
    for key, (_, _, images) in SCENE_VOICES.items():
        if image in images:
            return ("yier-scene-" + key,)
    if line.rstrip("～~！!，。？? ") in ("布布", "小布布", "nono哥", "nono 哥"):
        return YIER_CALLS
    return YIER_CHAT


# 每行十组，按 STORIES 中的顺序逐句指定语气。新加的安慰剧情保留原声。
MOODS = """
欢常娇欢 常常欢娇 常欢常柔 欢欢娇柔 娇欢娇欢 娇柔娇柔 娇常娇欢 常柔欢柔 欢常娇欢 欢常屈柔
欢常欢娇 娇娇欢欢 欢常屈欢 欢欢常欢 常娇柔娇 欢欢柔欢 屈柔柔娇 娇柔柔娇 娇屈柔娇 欢常娇柔
常欢欢柔 常常屈柔 娇常柔娇 欢常欢柔 娇娇欢娇 欢欢欢欢 娇常欢柔 常常欢柔 常常欢欢 常常常欢
欢常欢欢 欢柔常柔 常常屈柔 常常娇欢 常柔欢常 欢常欢柔 欢常柔欢 常常欢欢 常常娇柔 常娇柔娇
屈柔欢欢 欢欢欢欢 常常欢柔 常常欢柔 欢欢欢欢 屈柔欢欢 欢常娇柔 欢常欢娇 欢欢欢欢 娇柔柔娇
欢柔欢欢 欢常欢欢 常柔欢柔 欢常娇柔 娇柔欢娇 娇柔娇柔 娇柔娇柔 娇柔娇柔 常柔屈柔 娇欢娇欢
娇常欢欢 欢欢娇柔 柔娇欢娇 娇常娇欢 常欢娇欢 常欢欢欢
""".split()
CODA_MOODS = dict(zip((0,1,3,4,5,6,8,9,10,13,19,23,25), "娇柔柔娇柔欢欢柔柔柔欢欢欢"))


@lru_cache(maxsize=80)
def unit(actor, mood, i):
    with wave.open(str(SOUNDS / "syllables" / f"{actor}-{mood}-{i}.wav"), "rb") as wav:
        return wav.readframes(wav.getnframes())


def syllables(actor, mood, text, seed=None):
    # One voiced beat per character. Punctuation only extends the preceding rest.
    rng = random.Random(seed)
    previous = None
    for pos, char in enumerate(text):
        if not char.isalnum():
            continue
        choices = list(range(8))
        if previous is not None:
            choices.remove(previous)
        previous = rng.choice(choices)
        pause = 100 if text[pos+1:pos+2] in tuple("，。！？、…；") else 8
        yield unit(actor, mood, previous) + bytes(48 * pause)


@lru_cache(maxsize=1)
def yier_original():
    with wave.open(str(SOUNDS / "yier-continuous.wav"), "rb") as wav:
        return wav.readframes(wav.getnframes())


def yier_phrase(text, mood):
    """Use contiguous intervals of B. Never shuffle individual syllables."""
    from array import array
    edges = (0,235,445,651,875,1150,1445,1737,2051,2325,2541,2792,
             3189,3465,3615,3841,4095,4435,4780)
    raw = yier_original()
    remaining = sum(ch.isalnum() for ch in text)
    parts = []
    while remaining:
        n = min(18, remaining)
        if 18 < remaining < 22:
            n = 12
        remaining -= n
        if n == 18:
            parts.append(raw)
            continue
        # Prefer the natural breaths at 7 and 12 and the original phrase ending.
        starts = [s for s in (0, 7, 12, 18-n, 12-n, 7-n)
                  if 0 <= s <= 18-n and .18*n <= (edges[s+n]-edges[s])/1000 <= .39*n]
        preferred = {"屈":0, "柔":18-n, "欢":7, "娇":12}.get(mood)
        start = preferred if preferred in starts and random.random()<.65 else random.choice(starts)
        samples = array("h", raw[edges[start]*48:edges[start+n]*48])
        for i in range(240):
            samples[i] = int(samples[i]*i/240)
            samples[-1-i] = int(samples[-1-i]*i/240)
        parts.append(samples.tobytes())
    return bytes(48*110).join(parts)


class PetAudio:
    def __init__(self, parent):
        self.parent = parent
        self.settings = QSettings("YierDeskPet", "Audio")
        self.blocked = True
        self.pause_reason = "作息中"
        self.mood_bags = {}
        self.recent = {"yier": [], "bubu": []}
        self.song = None
        self.effects = {}
        self.active_effect = None
        self.last = ""
        self.last_yier = ""
        self.bags = {"yier": [], "bubu": []}
        self.preview_queue = []
        self.duet = []
        self.voice_dir = QTemporaryDir()
        self.spoken = None
        self.voice_index = 0
        self.auto_song = False
        self.previewing = False
        self.reading = False
        self.pending = ""
        self.pending_take = None
        self.pending_scene = ""
        self.timer = QTimer(parent)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.next_sound)

    def enabled(self, key):
        return self.settings.value(key, False, type=bool)

    def set_option(self, key, value):
        self.settings.setValue(key, value)
        self.settings.sync()
        self.sync()

    def allow(self, allowed, reason=""):
        self.pause_reason = reason
        if self.blocked == (not allowed):
            return
        self.blocked = not allowed
        self.sync()

    def sync(self):
        if self.auto_song and self.song:
            self.song.setMuted(not self.enabled("voice"))
            if self.blocked:
                self.stop_song()
        if self.blocked or not self.enabled("voice"):
            self.clear_voice()
    def clear_voice(self):
        self.timer.stop()
        self.pending = ""
        self.pending_take = None
        self.duet.clear()
        self.previewing = False
        if self.active_effect:
            self.active_effect.stop()

    def set_reading(self, reading):
        self.reading = reading
        if reading:
            self.clear_voice()

    def preview_duet(self):
        if self.previewing:
            self.clear_voice()
            return
        if self.singing() or self.reading:
            return
        self.clear_voice()
        self.previewing = True
        self.duet = ["yier-continuous", "bubu-bear-1", "yier-bear-cry", "bubu-bear-2"]
        self.next_sound()

    def next_sound(self):
        if self.active_effect and self.active_effect.isPlaying():
            return
        if self.duet:
            self.play_effect(self.duet.pop(0), automatic=True)
        else:
            self.speak()

    def finishing_line(self):
        return not self.previewing and bool(self.pending or
            (self.active_effect and self.active_effect.isPlaying()))

    def effect_changed(self, effect):
        if effect is not self.active_effect:
            return
        if not effect.isPlaying() and not self.duet:
            self.previewing = False
        if not effect.isPlaying() and (self.duet or self.pending):
            self.timer.start(150)

    def story_take(self, line, mood):
        actor = "yier" if line.startswith("一二") else "bubu"
        bag = self.mood_bags.setdefault((actor, mood), [])
        if not bag:
            bag.extend(f"{actor}-{mood}-{i}" for i in range(5))
            random.shuffle(bag)
            if bag[-1] in self.recent[actor]:
                bag.sort(key=lambda x: x not in self.recent[actor])
        name = bag.pop()
        self.recent[actor] = (self.recent[actor] + [name])[-3:]
        return name

    def line(self, text, scene="", take=None):
        if self.reading or self.previewing:
            return
        if not self.singing() and not self.blocked and self.enabled("voice") and text.startswith(("一二：", "布布：", "一二:", "布布:")):
            self.pending = text
            self.pending_take = take
            self.pending_scene = scene or ""
            self.timer.start(230 if take else 45)

    def speak(self):
        line = self.pending
        self.pending = ""
        if not line or self.blocked or not self.enabled("voice") or self.singing():
            return
        if self.pending_take:
            take, self.pending_take = self.pending_take, None
            volume = .25 if line.startswith("布布") or "睡" in line else .32
            if "-柔-" in take:
                volume = .21 if line.startswith("布布") else .25
            self.say(take, line, volume)
            return
        if line.startswith("一二"):
            choices = yier_choices(line[3:].strip().lower(), self.pending_scene)
            if choices == YIER_CHAT:
                self.bear_call("yier", line)
                return
            self.last_yier = random.choice([n for n in choices if n != self.last_yier] or choices)
            self.say(self.last_yier, line, .35)
            return
        self.bear_call("bubu", line)

    def bear_call(self, actor, line=""):
        bag = self.bags[actor]
        previous = self.last_yier if actor == "yier" else self.last
        if not bag:
            bag.extend(BEAR_CALLS[actor])
            random.shuffle(bag)
            if bag[-1] == previous:
                bag.reverse()
        soft = any(word in line for word in ("晚安", "睡", "轻轻", "别哭", "我在", "委屈", "抱抱", "摸摸"))
        if soft or (line and len(line[3:].strip()) <= 5):
            short = (3, 6, 4) if actor == "yier" else (1, 3, 6)
            options = [BEAR_CALLS[actor][i] for i in short if BEAR_CALLS[actor][i] in bag
                       and BEAR_CALLS[actor][i] != previous]
            if options:
                name = random.choice(options)
                bag.remove(name)
            else:
                name = bag.pop()
        else:
            name = bag.pop()
        if actor == "yier":
            self.last_yier = name
        else:
            self.last = name
        if line:
            self.say(name, line, .23 if soft else .35)
        else:
            self.play_effect("yier-continuous" if actor == "yier" else name)

    def say(self, name, line, volume):
        actor = "yier" if line.startswith("一二") else "bubu"
        tag = name.split("-")[1]
        mood = tag if tag in ("常","柔","欢","屈","娇") else "常"
        if mood == "常":
            if any(x in line for x in ("委屈", "呜", "忍不住", "难过")) or "cry" in name:
                mood = "屈"
            elif any(x in line for x in ("抱", "拍拍", "睡", "小宝", "别怕", "慢慢", "我在")):
                mood = "柔" if actor == "bubu" else "娇"
            elif any(x in line for x in ("哈哈", "嘿嘿", "嘻嘻", "开心")):
                mood = "欢"
        if not self.voice_dir.isValid():
            return
        if actor == "yier":
            pcm = yier_phrase(line[3:], mood)
        else:
            pcm = b"".join(syllables(actor, mood, line[3:], name + str(random.random())))
        if not pcm:
            return
        self.voice_index = (self.voice_index + 1) % 3
        path = Path(self.voice_dir.path()) / f"voice-{self.voice_index}.wav"
        try:
            with wave.open(str(path), "wb") as w:
                w.setparams((1, 2, 24000, 0, "NONE", ""))
                w.writeframes(pcm + bytes(4800))
        except OSError:
            return
        if self.spoken is None:
            self.spoken = QSoundEffect(self.parent)
            self.spoken.playingChanged.connect(lambda: self.effect_changed(self.spoken))
        self.active_effect = self.spoken
        self.spoken.setSource(QUrl.fromLocalFile(str(path)))
        self.spoken.setVolume(volume)
        self.spoken.play()
        if getattr(self.parent, "next_line_at", None):
            import time
            until = time.time() + len(pcm)/48000 + .65
            self.parent.next_line_at = max(self.parent.next_line_at, until)
            self.parent.temp_until = max(self.parent.temp_until, until)

    def preview_yier(self):
        if not self.preview_queue:
            self.preview_queue = list(YIER_VOICE[1:])
            random.shuffle(self.preview_queue)
            self.preview_queue.append(YIER_VOICE[0])
        self.play_effect(self.preview_queue.pop())

    def play_effect(self, name, automatic=False, volume=.35):
        if self.singing() or self.reading:
            return
        if not automatic:
            self.clear_voice()
        self.active_effect = self.load_effect(name)
        self.active_effect.setVolume(volume)
        self.active_effect.play()

    def load_effect(self, name):
        if name not in self.effects:
            effect = QSoundEffect(self.parent)
            effect.playingChanged.connect(lambda: self.effect_changed(effect))
            effect.setSource(QUrl.fromLocalFile(str(SOUNDS / (name + ".wav"))))
            self.effects[name] = effect
        return self.effects[name]

    def singing(self):
        return self.song is not None and self.song.state() == QMediaPlayer.PlayingState

    def stop_song(self):
        if self.song:
            self.song.stop()

    def toggle_song(self, checked=False, *, automatic=False):
        if self.singing():
            self.stop_song()
            return
        self.clear_voice()
        self.auto_song = automatic
        if self.song is None:
            self.song = QMediaPlayer(self.parent)
            self.song.setVolume(48)
            self.song.setMedia(QMediaContent(QUrl.fromLocalFile(str(SOUNDS / "bubu-song.wav"))))
            self.song.stateChanged.connect(lambda state: self.sync() if state == QMediaPlayer.StoppedState else None)
        self.parent.end_story()
        self.parent.temp_scene = None
        self.parent.bubble.dismiss()
        self.song.setMuted(False)
        self.song.setVolume(30 if automatic else 48)
        self.song.setPosition(0)
        self.song.play()

    def add_menu(self, settings_menu):
        menu = settings_menu.addMenu("声音")
        status = menu.addAction("")
        status.setEnabled(False)
        def update_status():
            status.setText(("自动播放已暂停 · " + self.pause_reason) if self.blocked else
                           ("声音已启用" if self.enabled("voice") else "当前静音"))
        menu.aboutToShow.connect(update_status)
        song_action = menu.addAction("点唱《布布之歌》", self.toggle_song)
        menu.aboutToShow.connect(lambda: song_action.setText("停止《布布之歌》" if self.singing() else "点唱《布布之歌》"))
        duet = menu.addAction("试听双人熊熊语", self.preview_duet)
        menu.aboutToShow.connect(lambda: duet.setText("停止双人试听" if self.previewing else "试听双人熊熊语"))
        menu.addAction("试听一二 · 阿哒哒（B 原声）", lambda: self.play_effect("yier-continuous"))
        menu.addAction("试听布布 · 阿哒哒", lambda: self.bear_call("bubu"))
        menu.addAction("试听一二 · 委屈哭腔", lambda: self.play_effect("yier-bear-cry"))
        scenes = menu.addMenu("试听场景配音")
        for key, (label, _, _) in SCENE_VOICES.items():
            scenes.addAction(label, lambda checked=False, k=key: self.play_effect(
                "yier-continuous" if k == "adada" else "yier-scene-" + k))
        menu.addAction("全部静音", self.mute)
        action = menu.addAction("熊熊语 · 一二和布布")
        action.setCheckable(True)
        action.setChecked(self.enabled("voice"))
        action.triggered.connect(lambda checked: self.toggle("voice", checked))
        menu.aboutToShow.connect(lambda: action.setChecked(self.enabled("voice")))

    def toggle(self, key, checked):
        self.set_option(key, checked)
        if key == "voice" and checked:
            self.bear_call("yier")

    def mute(self):
        self.stop_song()
        self.set_option("voice", False)

