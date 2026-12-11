"""便携版入口：资源随程序分发，运行数据保存到当前 Windows 用户目录。"""
import os
import sys
import json
import traceback
from pathlib import Path

DATA_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "YierDeskPet"
DATA_DIR.mkdir(parents=True, exist_ok=True)
log = (DATA_DIR / "run.log").open("a", encoding="utf-8", buffering=1)
sys.stdout = log
sys.stderr = log


def self_test(report):
    import deskpet
    import uiautomation as auto
    with auto.UIAutomationInitializerInThread():
        assert auto.GetRootControl() is not None
    import pynput.keyboard._win32
    import pynput.mouse._win32
    from PyQt5.QtWidgets import QApplication
    from PyQt5.QtCore import QTimer
    app = QApplication([])
    from PyQt5.QtCore import QSettings, QTemporaryDir
    import pet_audio
    audio_dir = QTemporaryDir()
    pet_audio.QSettings = lambda *_: QSettings(audio_dir.path() + "/audio.ini", QSettings.IniFormat)
    deskpet.POS_FILE = str(Path(audio_dir.path()) / "self-test-pos.json")
    from datetime import datetime
    for day, hour in ((4, 7), (5, 9), (6, 9), (7, 7)):
        for h, m, expected in ((0, 0, "sleep"), (hour-1, 59, "sleep"), (hour, 0, "stir"),
                               (hour, 10, "wake"), (hour, 30, "weekend" if hour == 9 else "boot"),
                               (22, 59, "weekend" if hour == 9 else "offwork"), (23, 0, "sleep")):
            assert deskpet.base_period(datetime(2026, 12, day, h, m)) == expected
    period = "sleep"
    pet = deskpet.PetWindow(deskpet.InputBridge(), lambda: period)
    pet.daily_chat.timer.stop()
    actions = [a for a in pet.tray.contextMenu().actions() if not a.isSeparator()]
    open_window=actions.pop(0)
    assert open_window.text()=="打开聊天小窗"
    open_window.trigger()
    assert pet.daily_chat.isVisible() and pet.daily_chat.manual_open
    from PyQt5.QtCore import Qt
    from PyQt5.QtTest import QTest
    QTest.keyClick(pet.daily_chat.entry, Qt.Key_Escape)
    assert not pet.daily_chat.isVisible()
    QTest.mouseClick(pet, Qt.LeftButton)
    assert pet.tap_timer.isActive()
    QTest.mouseDClick(pet, Qt.LeftButton)
    QTest.mouseRelease(pet, Qt.LeftButton)
    assert pet.daily_chat.isVisible() and not pet.tap_timer.isActive()
    pet.daily_chat.minimize_chat()
    assert [a.text() for a in actions] == ["和一二聊聊…", "静音模式（保留动作和字幕）", "安静模式", "设置", "隐身", "检查更新…", "开机自启", "退出桌宠"]
    assert actions[1].isChecked() and actions[2].isCheckable()
    settings = actions[3].menu().actions()
    assert [a.text() for a in settings[1:]] == [
        "实时显示输入文字", "显示剪贴板文字", "允许统计设备版本和在线状态", "API Key…", "回到屏幕内"]
    assert settings[3].isCheckable() and not settings[3].isChecked()
    assert len(pet_audio.yier_original()) == 229440
    assert pet_audio.yier_phrase("哒"*18, "常") == pet_audio.yier_original()
    for actor in ("bubu", "yier"):
        for mood in "常柔欢屈娇":
            for i in range(8):
                assert len(pet_audio.unit(actor, mood, i)) > 5000
    for actor in ("bubu", "yier"):
        for mood in "常娇欢屈柔":
            for index in range(5):
                assert (pet_audio.SOUNDS / f"{actor}-{mood}-{index}.wav").is_file()
    assert not hasattr(pet.audio, "player") and not pet.audio.effects
    assert all((pet_audio.SOUNDS / (name + ".wav")).is_file() for name in pet_audio.YIER_VOICE)
    for actor in ("bubu", "yier"):
        for mood in ("calm", "joy", "sad", "adada", "click"):
            assert (pet_audio.SOUNDS / (actor + "-" + mood + ".wav")).is_file()
    for period in ("sleep", "stir", "wake"):
        pet.next_idle_story = 0
        pet.on_key_tap()
        pet.tap_pet()
        pet.on_tick()
        assert pet.idle_period == period and not pet.last_typing_tap and pet.next_line_at is None
    period = "work"
    pet.on_tick()
    meta = json.loads(Path(deskpet.META_FILE).read_text(encoding="utf-8"))
    scenes = [scene for scene in meta if scene != "ui"]
    for scene in scenes:
        pet.play_scene(scene)
        assert pet.player.scene == scene, scene
        assert len(pet.player.frames) == meta[scene]["count"], scene
    from scene_captions import caption_options
    for image in deskpet.ART_HASHES.keys() | deskpet.BUNDLED_PICTURES.keys():
        assert caption_options("photo:" + image), image
    # Test the default deck independently of the live server's editable weights.
    pet.idle_policy.refresh_at = float("inf")
    pet.idle_policy.settings = ((30, 45), {})
    from scene_captions import WORK_LINES, CaptionDeck, caption_options
    for scene in WORK_LINES:
        deck = CaptionDeck()
        options = caption_options(scene)
        first = [deck.next(scene)[0] for _ in options]
        assert len(set(first)) == len(options) >= 12
        assert deck.next(scene)[0] != first[-1]
    for routine in deskpet.IDLE_ROUTINES:
        period = "work" if routine == "work_break" else routine
        idle_for = 20 if routine == "work_break" else 2
        visible = []
        pet.idle_context = None
        available = [name for name in deskpet.IDLE_ROUTINES[routine]
                     if (name not in deskpet.ART_HASHES and name not in deskpet.BUNDLED_PICTURES) or deskpet.picture_path(name)]
        for _ in available:
            pet.next_rotate_at = 0
            pet.show_idle(period, idle_for, 100)
            visible.append(pet.current_scene)
            if period in deskpet.REST_PERIODS:
                assert not pet.bubble.isVisible() and not pet.bubble.caption
            else:
                assert pet.bubble.isVisible() and pet.bubble.label.text() == pet.bubble.caption[0]
            pet.show_idle(period, idle_for, 101)
            assert pet.current_scene == visible[-1]
        assert len(set(visible)) == len(available) and "main" not in visible, routine
        pet.next_rotate_at = 0
        pet.show_idle(period, idle_for, 150)
        assert len(available) == 1 or pet.current_scene != visible[-1]
    period = "weekend"
    for name in ("yier-game.gif", "bubu-sweep.png"):
        scene = "photo:" + name
        last = None
        for _ in range(3):
            pet.play_temp(scene, 8)
            lines = pet.bubble.caption
            assert pet.current_scene == scene and lines != last and len(lines) == 2
            assert pet.bubble.isVisible() and pet.bubble.label.text() == lines[0]
            pet.on_typed_text("")
            assert pet.bubble.isVisible()
            pet.bubble.reply_timer.timeout.emit()
            assert pet.bubble.label.text() == lines[1]
            last = lines
        assert len(pet.player.frames) > 1 and pet.player.timer.isActive()
    pet.on_key_tap()
    assert not pet.bubble.caption and not pet.bubble.reply_timer.isActive()
    assert pet.bubble.label.text() == "一二: 我要继续工作去了"
    pet.last_typing_tap = 0
    period = "sleep"
    pet.on_tick()
    assert not pet.bubble.isVisible()
    period = "work"
    pet.on_tick()
    pet.do_interact("__observe_flow__")
    pet.temp_until = 0
    pet.on_tick()
    assert pet.current_scene == "wife"
    pet.do_interact("__where_bubu__")
    pet.temp_until = 0
    pet.on_tick()
    assert pet.current_scene == "subway"
    bubbles = []
    pet.bubble.popup = lambda text, *_: bubbles.append(text)
    from stories import STORIES, DUET_IDS, BUBU_FIRST_IDS
    played = []
    for _ in STORIES:
        for expected in ("一二", "布布", "一二", "布布"):
            pet.tap_pet()
            if pet.stories.current in BUBU_FIRST_IDS:
                expected = "布布" if expected == "一二" else "一二"
            assert bubbles[-1].startswith(expected + "：")
            image = STORIES[pet.stories.current][pet.stories.beat - 1][0]
            assert pet.current_scene in ("photo:" + image, pet.story_fallback(bubbles[-1]))
        played.append(pet.stories.current)
    assert len(set(played)) == len(STORIES)
    pet.tap_pet()
    assert pet.stories.current != played[-1]
    duet_ids = []
    for _ in DUET_IDS:
        pet.start_duet()
        duet_ids.append(pet.stories.current)
        for beat, speaker in enumerate(("一二", "布布", "一二", "布布")):
            if beat:
                pet.next_line_at = 0
                pet.on_tick()
            if pet.stories.current in BUBU_FIRST_IDS:
                speaker = "布布" if speaker == "一二" else "一二"
            assert bubbles[-1].startswith(speaker + "：")
            image = STORIES[pet.stories.current][beat][0]
            assert image in deskpet.PAIR_HASHES
            assert pet.current_scene in ("photo:" + image, pet.story_fallback(bubbles[-1]))
        ending = pet.current_scene
        pet.next_line_at = 0
        pet.on_tick()
        if ending.startswith("photo:"):
            assert pet.current_scene == ending, (ending, pet.current_scene)
    assert set(duet_ids) == set(DUET_IDS)
    import hashlib
    import time
    motion_count = 0
    for name in deskpet.ART_HASHES:
        if not (deskpet.ART_DIR / name).is_file():
            continue
        assert pet.player.load("photo:" + name), name
        pixels = set()
        for frame in pet.player.frames:
            img = frame.toImage()
            pixels.add(hashlib.sha256(img.bits().asstring(img.byteCount())).digest())
        assert len(pixels) > 1 and pet.player.timer.isActive(), name
        motion_count += 1
    pet.end_story()
    pet.temp_scene = None
    pet.started_at = time.time() - 30
    pet.next_idle_story = 0
    pet.on_tick()
    assert pet.stories is pet.idle_stories
    idle_episode = pet.stories.current
    pet.last_pet_tap -= 20
    deskpet.INPUT["last_key"] = 0
    assert pet.stories.beat == 1 and pet.next_line_at
    for beat in (2, 3, 4):
        pet.next_line_at = time.time() - 1
        pet.on_tick()
        assert pet.stories.beat == beat and pet.stories.current == idle_episode
    last_scene, last_line = pet.current_scene, pet.bubble.caption
    coda = deskpet.STORY_CODAS.get(pet.stories.current)
    pet.next_line_at = time.time() - 1
    pet.on_tick()
    if coda and deskpet.picture_path(coda[0]):
        assert pet.current_scene == "photo:" + coda[0] and pet.bubble.caption == (coda[1],)
    else:
        assert pet.current_scene == last_scene and pet.bubble.caption == last_line
    assert pet.bubble.isVisible()
    pet.start_theme(pet.chore_stories)
    assert pet.stories.current in deskpet.CHORE_IDS and pet.next_line_at
    pet.end_story()
    import time
    pet.play_scene("bubu")
    previous = len(bubbles)
    pet.on_key_tap()
    pet.on_key_tap()
    pet.on_tick()
    assert bubbles[previous:] == ["一二: 我要继续工作去了"] and pet.current_scene == "bubu"
    pet.work_notice_until = time.time() - 1
    pet.on_tick()
    assert pet.current_scene == "typing"
    pet.on_key_tap()
    assert len(bubbles) == previous + 1
    pet.last_typing_tap -= deskpet.TYPING_WINDOW + 1
    pet.on_tick()
    assert pet.current_scene not in ("typing", "main")
    pet.set_quiet_mode(True)
    pet.on_key_tap()
    pet.on_tick()
    assert pet.current_scene == "nap" and len(bubbles) == previous + 1
    pet.set_quiet_mode(False)
    pet.open_chat()
    for message, scene in (("今天好累", "observe"), ("想说说", "observe"),
                           ("去干饭", "lunch"), ("饼干", "lunch2"), ("好吃吗", "lunch2"),
                           ("玩捉迷藏", "bubu"), ("碗后面", "observe"), ("去地铁", "subway")):
        pet.chat.entry.setText(message)
        pet.chat.entry.returnPressed.emit()
        assert pet.current_scene == scene, message
        assert bubbles[-1].startswith("布布" if scene == "subway" else "一二"), message
    assert "最后一口" in pet.chat.history.toPlainText()
    for message, expected in (("一起打扫", "先扫桌底"), ("先扫桌底", "还有一颗"),
                              ("还有一颗", "玩游戏"), ("玩游戏", "往右走"),
                              ("往右走", "先存档"), ("先存档", "一起打扫")):
        pet.chat.send(message)
        assert expected in [button.text() for button in pet.chat.choices]
        assert pet.current_scene.startswith("photo:")
    from PyQt5.QtTest import QTest
    group = pet.chat.group
    app.setActiveWindow(pet.chat)
    group.entry.setFocus()
    app.processEvents()
    group.entry.insertPlainText("问一下＠布")
    assert group.entry.members.count() == 1 and group.entry.members.item(0).text() == "布布"
    group.entry.choose(group.entry.members.item(0))
    assert group.entry.toPlainText() == "问一下@布布 "
    group.entry.clear()
    calls = []
    def fake_reply(invite, actor, history, memory):
        calls.append((actor, list(history)))
        return actor + "的测试回复", ""
    group.transport = fake_reply
    group.pet.message_voice.prepare = lambda *args: None
    group.invite = "offline-self-test"
    for text, expected in (("@一二 你好", ["一二"]), ("@布布 你好", ["布布"]),
                           ("@所有人 聊聊", ["一二", "布布"])):
        before = len(calls)
        group.entry.setPlainText(text)
        group.send()
        timeout = time.monotonic() + 5
        while group.busy and time.monotonic() < timeout:
            QTest.qWait(25)
        assert [a for a, _ in calls[before:]] == expected
        if len(expected) == 2:
            assert calls[-1][1][-1] == ["一二", "一二的测试回复"]
    group.transport = lambda *_: ("我是一二呀！\n走两步就想回头看看布布。", "")
    group.entry.setPlainText("@一二 自我介绍一下")
    group.send()
    QTest.qWait(1800)
    assert group.transcript[-2:] == [["一二", "我是一二呀！"], ["一二", "走两步就想回头看看布布。"]]
    assert not group.busy
    group.entry.setPlainText("@一二 再讲讲")
    group.send()
    QTest.qWait(200)
    group.transport = lambda *_: ("晚安啦。", "")
    group.entry.setPlainText("@布布 我要睡了")
    group.send()
    QTest.qWait(1800)
    assert group.transcript[-1] == ["布布", "晚安啦。"]
    group.transport = fake_reply
    group.next_idle = 0
    group.auto.blockSignals(True)
    group.auto.setChecked(True)
    group.auto.blockSignals(False)
    group.idle_tick(True)
    assert group.idle_turn and group.busy and len(group.context) == 1
    group.cancel_idle()
    QTest.qWait(100)
    assert not group.busy
    pet.chat.close()
    QTimer.singleShot(500, app.quit)
    app.exec_()
    Path(report).write_text(json.dumps({"ok": True, "scenes": len(scenes),
        "frozen": bool(getattr(sys, "frozen", False)), "input_backends": "loaded", "companion_chat": "passed", "captioned_art": len(deskpet.ART_HASHES.keys() | deskpet.BUNDLED_PICTURES.keys()), "stories": len(STORIES), "idle_routines": len(deskpet.IDLE_ROUTINES), "animated_art": motion_count,
        "qt_event_loop": "passed", "text_accessibility": "initialized"}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    try:
        if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
            self_test(sys.argv[2])
        else:
            import deskpet
            deskpet.POS_FILE = str(DATA_DIR / "pet_pos.json")
            deskpet.main()
    except Exception:
        traceback.print_exc()
        if "--self-test" not in sys.argv:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None,
                "启动失败，请查看日志：\n" + str(DATA_DIR / "run.log"), "一二桌宠", 16)
        sys.exit(1)
