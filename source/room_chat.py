"""Two humans and the two bears, with a private server-owned timeline."""
import base64
import io
from PIL import Image, ImageOps
from PyQt5.QtGui import QPixmap,QImage
from PyQt5.QtWidgets import QFileDialog
import json
import os
import re
import secrets
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from PyQt5.QtCore import QTimer, pyqtSignal
from PyQt5.QtWidgets import QApplication, QInputDialog, QMessageBox, QPushButton
from group_chat import DATA, URL, INVITE, GroupChat, chat_scene

SESSION = DATA / ("room-session.json" if INVITE.name == "ai-invite.txt" else "development-room.json")
ERRORS = {"invite": "建房需要房主的 AI 邀请码，可在私聊设置中填写。",
          "nickname": "请用 1～16 个汉字、字母、数字、下划线或短横线，避开角色名和身份名。",
          "nickname_taken": "朋友已使用这个昵称，请换一个。",
          "room_code": "房间码有误，或房间已结束。", "membership": "这台设备不是房间成员。",
          "full": "这间房已经有两位真人了。", "busy": "还有几句在等两只熊回复，稍后再发。",
          "network": "连接中断，请重试。", "input": "请检查输入内容。"}


def room_request(payload, invite=""):
    headers = {"Content-Type": "application/json"}
    if invite:
        headers["Authorization"] = "Bearer " + invite
    req = Request(URL, data=json.dumps(payload).encode(), headers=headers)
    try:
        with urlopen(req, timeout=12) as response:
            return json.load(response)
    except HTTPError as exc:
        try:
            return {"error": json.load(exc)["error"]}
        except (ValueError, TypeError, KeyError):
            return {"error": "network"}
    except (OSError, ValueError):
        return {"error": "network"}


class RoomChat(GroupChat):
    result = pyqtSignal(int, str, object)

    def __init__(self, pet):
        super().__init__(pet)
        self.title.setText("四人房间")
        self.key_button.hide()
        self.settings.clear()
        self.avatar_revision = -1
        self.avatar_pix = {}
        self.settings.addAction("选择我的头像…", self.choose_avatar)
        self.names = {}
        self.name_revision = -1
        self.settings.addAction("修改我的昵称…", self.rename_me)
        self.create_button = self.header_button("建房", lambda: self.action("create"))
        self.join_button = self.header_button("加入", self.join_room)
        self.copy_button = self.header_button("复制房间码", self.copy_code)
        self.settings.addAction("记忆小本本…", self.open_book)
        self.settings.addAction("请布布捎句话…", self.letter)
        self.settings.addAction("共同纪念日…", self.anniversary)
        self.settings.addAction("结束房间…", self.leave_room)
        self.life = {}
        self.last_cue = ""
        try:
            self.session = json.loads(SESSION.read_text("utf8"))
        except (OSError, ValueError):
            self.session = {}
        member = self.session.get("member") if isinstance(self.session, dict) else None
        if not isinstance(member, str) or not re.fullmatch(r"[A-Za-z0-9_-]{40,64}", member):
            self.session = {"member": secrets.token_urlsafe(32)}
        elif (self.session.get("role") not in ("房主", "好友")
              or not isinstance(self.session.get("code"), str)
              or not re.fullmatch(r"[0-9A-F]{16}", self.session["code"])):
            self.session = {"member": member}
        self.joined = None
        self.cursor = 0
        self.history_loaded = False
        self.generation = 0
        self.reading = self.writing = False
        self.pending = None
        self.result.connect(self.handle)
        self.poller = QTimer(self)
        self.poller.setInterval(1800)
        self.poller.timeout.connect(self.poll)
        self.refresh_controls()

    def header_button(self, text, callback):
        button = QPushButton(text)
        button.setAutoDefault(False)
        button.clicked.connect(callback)
        self.header_layout.insertWidget(self.header_layout.count()-1, button)
        return button

    def save(self):
        DATA.mkdir(parents=True, exist_ok=True)
        tmp = SESSION.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.session), "utf8")
        os.replace(tmp, SESSION)

    def refresh_controls(self):
        active = bool(self.session.get("code"))
        for action in self.settings.actions():
            action.setEnabled(active)
        self.create_button.setVisible(not active)
        self.join_button.setVisible(not active)
        self.copy_button.setVisible(active and self.session.get("role") == "房主")
        self.entry.setEnabled(active)
        self.create_button.setEnabled(not self.writing)
        self.join_button.setEnabled(not self.writing)
        if active:
            other = "好友" if self.session["role"] == "房主" else "房主"
            self.entry.targets = ("所有人", self.display_name(other), "一二", "布布")
            self.status.setText("房间消息会同步给双方，并供两只熊接话。")
        else:
            self.status.setText("创建房间，把房间码发给朋友；或输入朋友的房间码加入。")

    def display_name(self, actor):
        role = self.session.get("role") if actor == "你" else actor
        return self.names.get(role, actor)

    def choose_avatar(self):
        generation = self.generation
        path,_ = QFileDialog.getOpenFileName(self,"选择我的头像","","图片 (*.png *.jpg *.jpeg *.webp *.gif *.bmp)")
        if not path or generation != self.generation:
            return
        try:
            with Image.open(path) as im:
                if im.width*im.height>40000000:
                    raise ValueError()
                crop=ImageOps.fit(ImageOps.exif_transpose(im).convert("RGBA"),(48,48),method=Image.Resampling.LANCZOS)
                bg=Image.new("RGB",crop.size,"white")
                bg.paste(crop,mask=crop.getchannel("A"))
                pixels=base64.b64encode(bg.tobytes()).decode()
        except (OSError,ValueError,Image.DecompressionBombError):
            self.status.setText("图片过大或无法读取，请换一张图片。")
            return
        self.action("avatar",pixels=pixels)

    def room_avatar(self,row):
        actor=row.sender_role
        role=self.session.get("role") if actor=="你" else actor
        px=self.avatar_pix.get(role)
        if px is not None:
            row.initial.setPixmap(px)
        else:
            row.initial.setText(self.display_name(actor)[:1])
            row.initial.setStyleSheet("background:#e0eafa;color:#405f88;border-radius:18px;font-weight:bold;")

    def update_avatars(self,data):
        rev=data.get("avatar_revision",-1)
        if rev<=self.avatar_revision:return
        from PyQt5.QtCore import Qt
        self.avatar_revision=rev
        self.avatar_pix={}
        for role,value in data.get("avatars",{}).items():
            raw=base64.b64decode(value)
            if len(raw)==6912:
                self.avatar_pix[role]=QPixmap.fromImage(QImage(raw,48,48,144,QImage.Format_RGB888).copy()).scaled(36,36,Qt.KeepAspectRatio,Qt.SmoothTransformation)
        for i in range(self.rows.count()):
            row=self.rows.itemAt(i).widget()
            if getattr(row,"initial",None) is not None:self.room_avatar(row)

    def rename_me(self):
        generation = self.generation
        value, ok = QInputDialog.getText(self, "修改我的昵称",
            "本房间双方可见，最多 16 个字。留空恢复默认称呼。",
            text=self.names.get(self.session.get("role"), ""))
        if ok and generation == self.generation:
            self.action("rename", nickname=value.strip())

    def update_names(self, data):
        revision = data.get("name_revision", 0)
        if revision <= self.name_revision:
            return
        self.name_revision = revision
        self.names = data.get("names", {})
        other = "好友" if self.session["role"] == "房主" else "房主"
        self.entry.targets = ("所有人", self.display_name(other), "一二", "布布")
        if self.entry.members.isVisible():
            self.entry.suggest()
        for i in range(self.rows.count()):
            row = self.rows.itemAt(i).widget()
            if row and hasattr(row, "sender_label"):
                label = self.display_name(row.sender_role)
                row.sender_label.setText(label)
                if row.initial is not None:
                    self.room_avatar(row)
        if self.joined and not self.writing:
            self.status.setText("、".join(self.display_name(r) for r in ("房主", "好友", "一二", "布布")))

    def open_book(self):
        self.action("book")

    def edit_memory(self, row, value):
        self.action("edit", row=row, value=value)

    def letter(self):
        if not self.joined:
            self.status.setText("等朋友加入后就能捎话啦。")
            return
        generation = self.generation
        text, ok = QInputDialog.getMultiLineText(self, "请布布捎句话", "确定后发到房间，双方都能看到（最多 300 字）")
        if ok and text.strip() and generation == self.generation:
            if len(text.strip()) > 300:
                self.status.setText("留言最多 300 字。")
                return
            self.action("send", text=text.strip(), letter=True, nonce=secrets.token_hex(16))

    def anniversary(self):
        if not self.joined:
            self.status.setText("等朋友加入后就能设置共同纪念日。")
            return
        generation = self.generation
        day, ok = QInputDialog.getText(self, "共同纪念日", "双方共享，格式为 03-14，留空清除",
                                       text=self.life.get("anniversary") or "")
        if ok and generation == self.generation:
            self.action("anniversary", day=day.strip())

    def copy_code(self):
        QApplication.clipboard().setText(self.session["code"])
        self.status.setText("房间码已复制，可以私发给朋友。")

    def join_room(self):
        code, ok = QInputDialog.getText(self, "加入四人房间", "朋友发给你的房间码")
        if ok and code.strip():
            self.action("join", code=code.strip().upper())

    def leave_room(self):
        if self.session.get("code") and QMessageBox.question(
                self, "结束房间", "结束后双方将退出，服务器上的本房聊天记录也会清除。确定结束吗？",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            self.action("leave")

    def send(self):
        text = self.entry.toPlainText().strip()
        if not text or not self.session.get("code") or self.writing:
            return
        if len(text) > 400:
            self.status.setText("每条消息最多 400 字。")
            return
        if not self.pending or self.pending[0] != text:
            self.pending = (text, secrets.token_hex(16))
        self.action("send", text=text, nonce=self.pending[1])

    def poll(self):
        if self.isVisible() and self.session.get("code") and not self.reading:
            self.action("read", avatar_revision=self.avatar_revision, after=self.cursor, greet=not self.pet.quiet_mode and
                        self.pet.period_clock() not in ("sleep", "stir", "wake"))

    def showEvent(self, event):
        super().showEvent(event)
        if hasattr(self, "poller"):
            self.poller.start()
            QTimer.singleShot(0, self.poll)

    def hideEvent(self, event):
        if hasattr(self, "poller"):
            self.poller.stop()
        super().hideEvent(event)

    def action(self, op, **fields):
        if op != "read" and self.writing:
            self.status.setText("正在处理上一条请求，请稍后再试。")
            return
        invite = ""
        if op == "create":
            invite = INVITE.read_text("utf8").strip() if INVITE.is_file() else ""
            if not invite:
                self.status.setText(ERRORS["invite"])
                return
        if op in ("join", "create"):
            self.save()
        if op == "read":
            self.reading = True
        else:
            self.writing = True
            self.status.setText("正在连接房间…")
        epoch = self.generation
        data = {"room": op, "member": self.session["member"], "code": self.session.get("code", ""), **fields}
        def work():
            result = room_request(data, invite)
            self.result.emit(epoch, "letter" if fields.get("letter") else op, result)
        threading.Thread(target=work, daemon=True).start()

    def reset_room(self):
        self.avatar_revision=-1
        self.avatar_pix={}
        self.names = {}
        self.name_revision = -1
        self.pet.message_voice.forget_room(self.session.get("code"))
        self.history_loaded = False
        if self.pet.message_voice.status is self.status:
            self.pet.message_voice.stop()
        self.joined = None
        self.life = {}
        self.last_cue = ""
        self.title.setText("四人房间")
        self.follow_latest = True
        self.generation += 1
        self.reading = self.writing = False
        self.cursor = 0
        self.pending = None
        self.session = {"member": secrets.token_urlsafe(32)}
        self.save()
        self.transcript.clear()
        self.entry.clear()
        while self.rows.count():
            self.rows.takeAt(0).widget().deleteLater()
        self.refresh_controls()

    def handle(self, epoch, op, data):
        if epoch != self.generation:
            return
        if op == "read":
            self.reading = False
        else:
            self.writing = False
        if "error" in data:
            if op == "read":
                self.joined = None
            if op == "read" and data["error"] in ("room_code", "membership"):
                self.reset_room()
            self.status.setText("内容已变化或格式不对，请重新打开小本本。" if data["error"] == "memory"
                                else ERRORS.get(data["error"], ERRORS["network"]))
            return
        if op in ("join", "create"):
            self.session.update(code=data["code"], role=data["role"])
            self.save()
            self.refresh_controls()
            self.poll()
        elif op == "leave":
            self.reset_room()
        elif op == "avatar":
            self.update_avatars(data)
            self.status.setText("头像已同步")
        elif op == "rename":
            self.update_names(data)
            self.status.setText("昵称已更新" if self.session["role"] in self.names else "已恢复默认称呼")
        elif op == "book":
            self.status.setText("已读取你的房间记忆。")
            self.show_book(data["rows"])
        elif op in ("edit", "anniversary", "letter"):
            self.status.setText({"edit": "记忆已更新。", "anniversary": "共同纪念日已更新。",
                                 "letter": "布布已把留言放进房间。"}[op])
            self.poll()
        elif op == "send":
            if self.pending and self.entry.toPlainText().strip() == self.pending[0]:
                self.entry.clear()
            self.pending = None
            self.status.setText("已发送")
            self.poll()
        else:
            self.update_names(data)
            self.update_avatars(data)
            life = data.get("life", {})
            announcement = data.get("greeting")
            if life:
                online = "对方在线" if life["online"] else "对方暂离"
                self.title.setText(f"相伴第 {life['days']} 天 · {online}")
                if life.get("celebrate") and not self.life.get("celebrate"):
                    announcement = "一二：今天是你们的纪念日，四个一起拍张合照吧！"
                elif life["online"] and not self.life.get("online"):
                    announcement = announcement or "布布：朋友来啦，给你们挪个位置～"
            self.life = life
            reaction = None
            replies = set(data.get("human_replies", []))
            for seq, actor, text in data["events"]:
                if seq > self.cursor:
                    if actor in ("房主", "好友"):
                        self.last_cue = text
                    elif actor in ("一二", "布布") and self.history_loaded:
                        cue = self.last_cue + " " + text if seq in replies else text
                        reaction = (chat_scene(actor, cue), actor + "：" + text)
                    self.show_line("你" if actor == self.session["role"] else actor, text,
                                   prepare=self.history_loaded and seq in replies)
                    self.cursor = seq
            if self.isVisible():
                if announcement:
                    self.pet.react(chat_scene(announcement.split("：")[0], announcement), announcement)
                elif reaction:
                    self.pet.react(*reaction)
            if len(data["events"]) < 100:
                self.history_loaded = True
            if self.joined != data["joined"] and self.pet.message_voice.status is not self.status and not self.writing:
                self.joined = data["joined"]
                self.status.setText("、".join(self.display_name(r) for r in ("房主","好友","一二","布布")) if self.joined else "等朋友加入，房间码可在上方复制。")

