"""AI group chat. Only explicit group messages enter the remote context."""
import json
import hashlib
import secrets
import chat_keys
import sys
import sqlite3
from contextlib import closing
import bear_memory
import os
import random
import re
import threading
import time
from pathlib import Path
from message_voice import MessageVoice
from urllib.error import HTTPError
from urllib.request import Request

from PyQt5.QtCore import Qt, QTimer, QSize, pyqtSignal
from PyQt5.QtGui import QIcon, QPixmap, QTextCursor, QFontMetrics
from PyQt5.QtWidgets import (QDialog, QFrame, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMessageBox,
                             QListWidget, QListWidgetItem, QMenu, QPlainTextEdit, QPushButton,
                             QScrollArea, QSizePolicy, QStyle, QToolButton, QVBoxLayout, QWidget)

URL = "https://sportmaxshop.oilu.cn/deskpet-ai/chat"
DATA = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "YierDeskPet"
INVITE = DATA / ("ai-invite.txt" if getattr(sys, "frozen", False) else "development-invite.txt")
PAUSED = DATA / "ai-idle-paused"
ACTORS = ("一二", "布布")
TOPICS = ("一起骑小车，车铃响了一下。", "两只熊刚摆好合照的姿势。",
          "一起晃秋千，想跟对方碰一下脚尖。", "吃冰时想跟对方换一小勺。")
ERRORS = {"key_required":"请点「API Key」配置个人密钥，或使用有效的专用包。", "bad_key":"个人密钥无效，请重新填写 API Key。",
          "bad_model":"模型未开通或无权限，请检查模型 ID 和接入点。","minute":"本分钟私聊次数已用完，稍后再试。","day":"今天的免费私聊次数已用完。",
          "device":"设备编号无效，请重启桌宠。","quota_unavailable":"限额服务暂时不可用。","invite": "请用房主的群聊邀请码连接。", "free_mode": "等待房主确认火山方舟安心体验模式。仅免费模式启用后可聊。",
          "busy": "两只熊正忙，稍等一会儿再发。", "ark_limit": "方舟当前额度或频率受限，稍后再试。",
          "ark_unavailable": "方舟暂时无法回答，请检查模型权限、额度或网络。", "network": "暂时连不上群聊服务。"}


def chat_scene(actor, text):
    prefix = "yier" if actor == "一二" else "bubu"
    for words, picture in (
        ("晚安|睡觉|睡啦|睡了|被子|盖好|睡吧", prefix+"-quilt.gif"),
        ("累了|好累|很累|难过|心情不好|不开心|抱抱|拍拍|安慰|委屈", "bubu-embrace.gif" if actor == "布布" else "yier-hug.webp"),
        ("想你|想我|贴贴|和好|亲亲", "pair-cheek.gif"),
        ("饿了|肚子饿|好饿|吃饭|好吃|零食|分你|喂你|蛋糕|草莓", prefix+"-feed.gif"),
        ("生日|庆祝|好耶|开心|太棒", "pair-dance.gif"),
        ("纪念日|合照|拍照", "pair-selfie.gif"),
        ("吃醋|生气|别扭|哄哄", prefix+"-pout.gif"),
        ("我在呢|在吗|nono|one *two|回来啦|朋友来啦", "yier-peek.webp" if actor == "一二" else "bubu-hi.png"),
    ):
        if re.search(words, text, re.I):
            return "photo:" + picture
    return "bubu" if actor == "一二" else "wife"


def recipients(text, first):
    return bear_memory.route(text, {}, [first, next(a for a in ACTORS if a != first)])[0]


def private_headers(invite, package=""):
    headers = {"Content-Type":"application/json"}
    if invite:
        headers["Authorization"] = "Bearer " + invite
    else:
        DATA.mkdir(parents=True,exist_ok=True)
        if package:
            headers["Authorization"] = "Bearer " + package
        path = DATA / "private-device.txt"
        if not path.exists():
            try:
                with path.open("x",encoding="ascii") as out:
                    out.write(secrets.token_hex(16))
            except FileExistsError:
                pass
        headers["X-Pet-Device"] = path.read_text("ascii").strip()
    return headers


def request_reply(invite, actor, history, memory=None):
    personal = chat_keys.read()
    if personal:
        return chat_keys.direct(personal, actor, history, memory)
    package = chat_keys.read("package")
    if not (invite or package):
        return "", "key_required"
    req = Request(URL, data=json.dumps({"actor": actor, "history": history, "memory": memory or {}},
                                       ensure_ascii=False).encode(),
                  headers=private_headers(invite, package))
    try:
        with chat_keys.build_opener(chat_keys.NoRedirect()).open(req, timeout=55) as r:
            return json.load(r)["reply"], ""
    except HTTPError as exc:
        try:
            reason = json.load(exc)["error"]
        except (ValueError, KeyError, TypeError):
            reason = "network"
        return "", reason
    except (OSError, ValueError, KeyError):
        return "", "network"


class Composer(QPlainTextEdit):
    submitted = pyqtSignal()

    def __init__(self, panel, portraits):
        super().__init__(panel)
        self.panel = panel
        self.targets = ("所有人", *ACTORS)
        self.portraits = portraits
        self.preedit = False
        self.members = QListWidget(panel)
        self.members.setObjectName("members")
        self.members.setFocusPolicy(Qt.NoFocus)
        self.members.setIconSize(QSize(25, 25))
        self.members.itemClicked.connect(self.choose)
        self.members.hide()
        self.textChanged.connect(self.suggest)
        self.cursorPositionChanged.connect(self.suggest)
        self.setTabChangesFocus(True)

    def fragment(self):
        cursor = self.textCursor()
        if cursor.hasSelection():
            return None
        cursor.movePosition(QTextCursor.StartOfBlock, QTextCursor.KeepAnchor)
        return re.search(r"[@＠]([^\s@＠]{0,16})$", cursor.selectedText())

    def suggest(self):
        match = self.fragment()
        names = [n for n in self.targets if match and n.startswith(match[1])]
        self.members.clear()
        if not names or not self.hasFocus() or self.preedit:
            self.members.hide()
            return
        for name in names:
            item = QListWidgetItem(name, self.members)
            if name in self.portraits:
                item.setIcon(QIcon(self.portraits[name]))
            item.setSizeHint(QSize(140, 36))
        self.members.setCurrentRow(0)
        self.members.resize(156, len(names) * 36 + 6)
        anchor = self.viewport().mapTo(self.panel, self.cursorRect().topLeft())
        self.members.move(max(0, min(anchor.x(), self.panel.width()-156)),
                          max(0, anchor.y()-self.members.height()-5))
        self.members.show()
        self.members.raise_()

    def choose(self, item):
        match = self.fragment()
        if not match or item is None:
            return
        name = item.text()
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.Left, QTextCursor.KeepAnchor, len(match[0]))
        cursor.insertText("@" + name + " ")
        self.setTextCursor(cursor)
        self.members.hide()
        self.setFocus()

    def keyPressEvent(self, event):
        key = event.key()
        if not self.preedit and self.members.isVisible():
            if key in (Qt.Key_Up, Qt.Key_Down):
                step = 1 if key == Qt.Key_Down else -1
                self.members.setCurrentRow((self.members.currentRow()+step) % self.members.count())
                return
            if key in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Tab) and not event.modifiers():
                self.choose(self.members.currentItem())
                return
            if key == Qt.Key_Escape:
                self.members.hide()
                return
        if not self.preedit and key in (Qt.Key_Return, Qt.Key_Enter) and not event.modifiers():
            self.submitted.emit()
            return
        super().keyPressEvent(event)

    def inputMethodEvent(self, event):
        self.preedit = bool(event.preeditString())
        super().inputMethodEvent(event)
        self.suggest()

    def focusOutEvent(self, event):
        self.members.hide()
        super().focusOutEvent(event)

    def hideEvent(self, event):
        self.members.hide()
        super().hideEvent(event)


class GroupChat(QWidget):
    arrived = pyqtSignal(int, str, str, str)

    def __init__(self, pet):
        super().__init__()
        self.pet = pet
        if not hasattr(pet, "message_voice"):
            pet.message_voice = MessageVoice(pet)
        self.transcript = []
        self.epoch = 0
        self.first = "布布"
        self.queue = []
        self.idle_turn = False
        self.busy = False
        self.retry_idle = True
        self.next_idle = time.monotonic() + 35
        self.transport = request_reply
        self.memory = {}
        self.memory_body = ""
        self.next_reminder = 0
        self.invite = INVITE.read_text("utf-8").strip() if INVITE.is_file() else ""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.setStyleSheet("""
            QWidget {font-family: 'Microsoft YaHei UI'; color: #232931;}
            QFrame#header, QFrame#composer {background: white; border: 1px solid #e1e4e8;}
            QScrollArea, QWidget#messages {background: #f6f7f9; border: 0;}
            QPlainTextEdit {background: white; border: 0; font-size: 14px;}
            QListWidget#members {background: #fff; border: 1px solid #c9cdd4; border-radius: 5px;}
            QListWidget#members::item:selected {background: #e2edfd; color: #192532;}
            QPushButton#send {background: #3074d8; color: white; border: 0; border-radius: 5px; padding: 5px 18px;}
            QToolButton {border: 0; background: transparent; padding: 3px 8px;}
            QLabel#name, QLabel#status {color: #666e78; font-size: 12px;}
            QLabel#incoming, QLabel#outgoing {border-radius: 9px; padding: 8px 12px; font-size: 14px;}
            QLabel#incoming {background: white;} QLabel#outgoing {background: #deebff;}
        """)
        self.portraits = {}
        asset_dir = Path(__file__).resolve().parent / "reference_art"
        for actor, name in (("一二", "yier-portrait.gif"), ("布布", "bubu-portrait.gif")):
            self.portraits[actor] = QPixmap(str(asset_dir / name)).copy(30, 28, 180, 180).scaled(
                36, 36, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        header = QFrame()
        header.setObjectName("header")
        top = QHBoxLayout(header)
        title = QLabel("一二、布布和我")
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        self.title = title
        top.addWidget(title)
        self.header_layout = top
        top.addStretch()
        self.key_button = QPushButton("API Key")
        self.key_button.setAutoDefault(False)
        self.key_button.setToolTip("设置个人火山方舟密钥")
        self.key_button.clicked.connect(self.configure_key)
        top.addWidget(self.key_button)
        more = QToolButton()
        more.setText("···")
        more.setAccessibleName("群聊设置")
        more.setToolTip("群聊设置")
        self.settings = QMenu(more)
        self.auto = self.settings.addAction("空闲时两只熊自己聊")
        self.auto.setCheckable(True)
        self.auto.setChecked(not PAUSED.exists())
        self.auto.toggled.connect(self.set_idle)
        self.settings.addAction("群聊邀请码…", self.pair)
        self.settings.addAction("记忆小本本…", self.open_book)
        more.setMenu(self.settings)
        more.setPopupMode(QToolButton.InstantPopup)
        top.addWidget(more)
        layout.addWidget(header)
        self.feed = QScrollArea()
        self.feed.setWidgetResizable(True)
        self.feed.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        canvas = QWidget()
        canvas.setObjectName("messages")
        self.rows = QVBoxLayout(canvas)
        self.rows.setAlignment(Qt.AlignTop)
        self.rows.setContentsMargins(16, 16, 16, 16)
        self.rows.setSpacing(12)
        self.feed.setWidget(canvas)
        self.follow_latest = True
        bar = self.feed.verticalScrollBar()
        bar.valueChanged.connect(self.track_scroll)
        bar.rangeChanged.connect(self.scroll_if_following)
        layout.addWidget(self.feed, 1)
        composer = QFrame()
        composer.setObjectName("composer")
        compose = QVBoxLayout(composer)
        self.entry = Composer(self, self.portraits)
        self.entry.setFixedHeight(66)
        self.entry.setPlaceholderText("发消息，输入 @ 提及群成员")
        self.entry.submitted.connect(self.send)
        compose.addWidget(self.entry)
        row = QHBoxLayout()
        self.status = QLabel(chat_keys.status(self.invite))
        self.status.setObjectName("status")
        self.status.setWordWrap(True)
        row.addWidget(self.status, 1)
        submit = QPushButton("发送")
        submit.setObjectName("send")
        submit.setAutoDefault(False)
        submit.setToolTip("回车发送，Shift+回车换行")
        submit.clicked.connect(self.send)
        row.addWidget(submit)
        compose.addLayout(row)
        layout.addWidget(composer)
        self.arrived.connect(self.accept_reply)

    def configure_key(self):
        if chat_keys.configure(self):
            self.epoch += 1
            self.busy = self.idle_turn = False
            self.retry_idle = True
            self.status.setText(chat_keys.status(self.invite))

    def pair(self):
        token, ok = QInputDialog.getText(self, "连接桌宠群聊", "输入房主分享的群聊邀请码", QLineEdit.Password)
        if ok and token.strip():
            if not re.fullmatch(r"[A-Za-z0-9_-]{20,100}", token.strip()):
                self.status.setText("邀请码格式不对，请检查是否复制完整。")
                return
            if self.invite != token.strip():
                self.epoch += 1
                self.busy = self.idle_turn = False
                self.transcript.clear()
                self.memory = {}
            self.invite = token.strip()
            DATA.mkdir(parents=True, exist_ok=True)
            INVITE.write_text(self.invite, "utf-8")
            self.retry_idle = True
            self.status.setText("邀请码已保存。发条消息试试吧。")

    def set_idle(self, enabled):
        DATA.mkdir(parents=True, exist_ok=True)
        if enabled:
            PAUSED.unlink(missing_ok=True)
            self.retry_idle = True
        else:
            PAUSED.touch()
            self.cancel_idle()

    def track_scroll(self, value):
        self.follow_latest = self.feed.verticalScrollBar().maximum() - value <= 8

    def scroll_if_following(self, minimum, maximum):
        if self.follow_latest:
            self.feed.verticalScrollBar().setValue(maximum)

    def hideEvent(self, event):
        voice = self.pet.message_voice
        if voice.status is self.status:
            voice.stop()
            self.status.setText("朗读已停止")
        super().hideEvent(event)

    def display_name(self, actor):
        return actor

    def show_line(self, actor, line, prepare=False):
        outgoing = actor == "你"
        if outgoing:
            self.follow_latest = True
        widget = QWidget()
        row = QHBoxLayout(widget)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        widget.sender_role = actor
        widget.initial = None
        if outgoing:
            row.addStretch(1)
        else:
            avatar = QLabel()
            avatar.setFixedSize(36, 36)
            avatar.setAlignment(Qt.AlignCenter)
            if actor in self.portraits:
                avatar.setPixmap(self.portraits[actor])
            else:
                widget.initial = avatar
                avatar.setTextFormat(Qt.PlainText)
                avatar.setText(self.display_name(actor)[:1])
                avatar.setStyleSheet("background:#e0eafa;color:#405f88;border-radius:18px;font-size:16px;font-weight:bold;")
            row.addWidget(avatar, 0, Qt.AlignTop)
        content = QVBoxLayout()
        content.setSpacing(3)
        name = QLabel()
        widget.sender_label = name
        name.setTextFormat(Qt.PlainText)
        name.setText(self.display_name(actor))
        name.setObjectName("name")
        content.addWidget(name, 0, Qt.AlignRight if outgoing else Qt.AlignLeft)
        bubble = QLabel()
        bubble.setTextFormat(Qt.PlainText)
        bubble.setTextInteractionFlags(Qt.TextSelectableByMouse)
        bubble.setWordWrap(True)
        bubble.setObjectName("outgoing" if outgoing else "incoming")
        bubble.setText(line)
        bubble.ensurePolished()
        content.addWidget(bubble, 0, Qt.AlignRight if outgoing else Qt.AlignLeft)
        if actor in ACTORS and (self.invite or getattr(self,"session",{}).get("code")):
            play = QToolButton(widget)
            play.setAutoRaise(True)
            play.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            play.setText("朗读")
            play.setAccessibleName("朗读" + actor + "的回复")
            play.setToolTip("用角色原声朗读")
            play.setIcon(self.style().standardIcon(QStyle.SP_MediaVolume))
            play.clicked.connect(lambda: self.pet.message_voice.toggle(
                play, self.status, actor, line, URL, self.invite, getattr(self, "session", {})))
            if prepare:
                self.pet.message_voice.prepare(
                    play, actor, line, URL, self.invite, getattr(self, "session", {}))
            content.addWidget(play, 0, Qt.AlignLeft)
        row.addLayout(content)
        if outgoing and hasattr(self, "room_avatar"):
            widget.initial = QLabel()
            widget.initial.setFixedSize(36,36)
            widget.initial.setAlignment(Qt.AlignCenter)
            row.addWidget(widget.initial, 0, Qt.AlignTop)
        if widget.initial is not None and hasattr(self,"room_avatar"):
            self.room_avatar(widget)
        if not outgoing:
            row.addStretch(1)
        self.rows.addWidget(widget)
        self.size_bubble(bubble)
        bar = self.feed.verticalScrollBar()
        if self.rows.count() > 100:
            oldest = self.rows.takeAt(0).widget()
            voice = self.pet.message_voice
            if voice.button is not None and oldest.isAncestorOf(voice.button):
                voice.stop()
                self.status.setText("朗读已停止")
            if not self.follow_latest:
                bar.setValue(max(0, bar.value() - oldest.height() - self.rows.spacing()))
            oldest.deleteLater()
        if self.follow_latest:
            bar.setValue(bar.maximum())
        self.transcript.append([actor, line])
        self.transcript = self.transcript[-10:]


    def size_bubble(self, bubble):
        # Ask the polished label itself: its hint includes the native font,
        # high-DPI scaling and stylesheet padding on this screen.
        bubble.setMinimumWidth(0)
        bubble.setMaximumWidth(16777215)
        bubble.setWordWrap(False)
        bubble.ensurePolished()
        natural = bubble.sizeHint().width() + 4
        limit = max(80, int(self.feed.viewport().width() * .76))
        bubble.setWordWrap(natural > limit)
        bubble.setFixedWidth(min(limit, natural))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "rows"):
            for name in ("incoming", "outgoing"):
                for bubble in self.feed.findChildren(QLabel, name):
                    self.size_bubble(bubble)

    def open_book(self):
        try:
            self.private_memory()
            self.show_book(bear_memory.entries(self.memory))
        except (OSError, sqlite3.Error, ValueError):
            self.status.setText("暂时打不开记忆小本本。")

    def show_book(self, rows):
        dialog = QDialog(self)
        dialog.setWindowTitle("记忆小本本")
        dialog.resize(450, 370)
        layout = QVBoxLayout(dialog)
        title = QLabel("四人房间 · 我的记忆" if hasattr(self, "session") else "私人聊天 · 我的记忆")
        title.setStyleSheet("font-size:17px;font-weight:bold;padding:8px")
        layout.addWidget(title)
        items = QListWidget()
        items.setWordWrap(True)
        items.setStyleSheet("QListWidget{border:0;background:white} QListWidget::item{padding:9px} QListWidget::item:selected{background:#deebff;color:#233550}")
        for row in rows:
            items.addItem(row[2] + "\n" + row[3])
        if not rows:
            items.addItem("还没有记忆。试着说「一二，我最喜欢草莓」。")
        items.setCurrentRow(0)
        layout.addWidget(items)
        buttons = QHBoxLayout()
        layout.addLayout(buttons)
        generation = getattr(self, "generation", None)

        def modify(remove):
            row = rows[items.currentRow()]
            if remove:
                if QMessageBox.question(dialog, "删除记忆", "让熊熊忘掉这一条吗？",
                                        QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                    return
                value = ""
            else:
                value, ok = QInputDialog.getText(dialog, "修改记忆", row[2], text=row[3])
                if not ok or not value.strip():
                    return
            dialog.accept()
            if generation == getattr(self, "generation", None):
                self.edit_memory(row, value.strip())

        for label, remove in (("修改", False), ("删除", True)):
            button = QPushButton(label)
            button.setEnabled(bool(rows))
            button.clicked.connect(lambda _, remove=remove: modify(remove))
            buttons.addWidget(button)
        buttons.addStretch()
        close = QPushButton("关闭")
        close.clicked.connect(dialog.reject)
        buttons.addWidget(close)
        dialog.exec_()
        dialog.deleteLater()

    def edit_memory(self, row, value):
        self.private_memory()
        if bear_memory.change(self.memory, row, value):
            self.private_memory(save=True)
            self.status.setText("记忆小本本已更新。")
        else:
            self.status.setText("内容已变化或格式不对，请重新打开小本本。")

    def private_memory(self, save=False):
        owner = hashlib.sha256(self.invite.encode()).hexdigest()
        DATA.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(DATA / "bear-memory.sqlite3")) as db, db:
            bear_memory.initialize(db)
            if save:
                bear_memory.save(db, "private", owner, self.memory)
            else:
                self.memory = bear_memory.read(db, "private", owner)

    def send(self):
        text = self.entry.toPlainText().strip()
        if not text:
            return
        if len(text) > 400:
            self.status.setText("每条消息最多 400 字，分两条发吧。")
            return
        if self.transport is request_reply and not (self.invite or chat_keys.read() or chat_keys.read("package")):
            self.configure_key()
            if not (chat_keys.read() or chat_keys.read("package")):
                return
        default = recipients("", self.first)
        try:
            self.private_memory()
            before = json.dumps(self.memory)
            actors, self.memory_body = bear_memory.route(text, self.memory, default)
            bear_memory.learn(self.memory, actors, self.memory_body)
            if before != json.dumps(self.memory):
                self.private_memory(save=True)
        except (OSError, sqlite3.Error, ValueError):
            self.status.setText("暂时无法读写本机记忆，消息已保留在输入框。")
            return
        self.entry.clear()
        self.retry_idle = True
        self.show_line("你", text)
        self.begin(actors or default, list(self.transcript), False)

    def begin(self, actors, history, idle):
        self.epoch += 1
        self.queue = list(actors)
        self.first = "一二" if actors[0] == "布布" else "布布"
        self.context = history
        self.idle_turn = idle
        self.busy = True
        self.next_idle = time.monotonic() + 300
        self.dispatch(self.epoch)

    def cancel_idle(self):
        if self.idle_turn and self.busy:
            self.epoch += 1
            self.busy = self.idle_turn = False
            self.status.setText("已暂停本轮自动对话。")

    def idle_tick(self, allowed):
        if self.transport is request_reply and not chat_keys.automatic(self.invite):
            return
        if allowed and not self.busy and time.monotonic() >= self.next_reminder:
            self.next_reminder = time.monotonic() + 60
            try:
                self.private_memory()
                line = bear_memory.reminder(self.memory)
                if line:
                    self.private_memory(save=True)
                    actor, text = line.split("：", 1)
                    self.show_line(actor, text)
                    self.pet.react(chat_scene(actor, text), line)
                    self.next_idle = time.monotonic() + 90
                    return
            except (OSError, ValueError, sqlite3.Error):
                pass
        if not allowed:
            self.cancel_idle()
        elif (not self.busy and self.retry_idle and self.auto.isChecked()
              and time.monotonic() >= self.next_idle):
            # Background turns receive an animation topic, never global input or clipboard data.
            topic = bear_memory.duet_topic(self.memory)
            if topic:
                self.memory["_state"]["played"] = True
                try:
                    self.private_memory(save=True)
                except (OSError, sqlite3.Error):
                    pass
            else:
                topic = random.choice(TOPICS)
            self.begin(recipients("", self.first), [["你", "两只熊自己闲聊。话题：" + topic]], True)

    def dispatch(self, epoch):
        if epoch != self.epoch or not self.busy:
            return
        actor = self.queue.pop(0)
        self.status.setText(actor + "正在想怎么接话…")
        history, token = self.context[-10:], self.invite
        memory = {} if self.idle_turn else bear_memory.context(self.memory, actor)
        def run():
            try:
                line, error = self.transport(token, actor, history, memory)
            except Exception:
                line, error = "", "network"
            self.arrived.emit(epoch, actor, line, error)
        threading.Thread(target=run, daemon=True).start()

    def accept_reply(self, epoch, actor, line, error):
        if epoch != self.epoch or not self.busy:
            return
        if error or not line:
            self.busy = self.idle_turn = False
            self.retry_idle = False
            self.status.setText(ERRORS.get(error, ERRORS["network"]))
            return
        save_failed = False
        if not self.idle_turn and bear_memory.REMEMBER.fullmatch(self.memory_body):
            bear_memory.remember_reply(self.memory, actor, self.memory_body, line)
            try:
                self.private_memory(save=True)
            except (OSError, sqlite3.Error):
                save_failed = True
        parts = [s.strip() for s in line.splitlines() if s.strip()] or [line]
        self.deliver(epoch, actor, line, parts, save_failed)

    def deliver(self, epoch, actor, answer, parts, save_failed):
        if epoch != self.epoch or not self.busy:
            return
        line = parts[0]
        self.show_line(actor, line, prepare=not self.idle_turn)
        if len(parts) > 1:
            self.status.setText(actor + "正在输入…")
            delay = min(1650, 550 + 36 * len(parts[1]))
            QTimer.singleShot(delay, lambda: self.deliver(epoch, actor, answer, parts[1:], save_failed))
            return
        self.context.append([actor, answer])
        if self.idle_turn and not self.isVisible():
            self.pet.end_story()
        cue = line if self.idle_turn else self.memory_body + " " + line
        self.pet.react(chat_scene(actor, cue), actor + "：" + line)
        if self.queue:
            self.status.setText("等另一只熊接话…")
            QTimer.singleShot(random.randint(850, 1550), lambda: self.dispatch(epoch))
        else:
            self.busy = self.idle_turn = False
            self.status.setText("这次约定未能保存到本机。" if save_failed else "")

