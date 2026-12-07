"""一二和布布的离线短对话。每次发送才处理输入，只保留当前话题。"""
from group_chat import GroupChat
from room_chat import RoomChat
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (QDialog, QHBoxLayout, QLineEdit,
                             QPushButton, QTextEdit, QVBoxLayout, QTabWidget, QWidget)


class Conversation:
    def __init__(self):
        self.topic = ""
        self.last_meal = ""

    def reply(self, message):
        text = message.strip().lower()
        if any(w in text for w in ("累", "疲", "烦", "难过", "压力", "委屈")):
            self.topic = "rest"
            return "observe", "一二：来，挨着我坐。想说我就听，想发呆我也陪你。", ("想说说", "坐一会儿")
        if "阿达哒" in text:
            self.topic = "dance"
            return "photo:pair-dance.gif", "一二：阿达哒！听到暗号啦，伸爪爪还是转个圈？", ("伸爪爪", "转个圈")
        if self.topic == "dance" and text in ("伸爪爪", "转个圈"):
            self.topic = ""
            line = "碰到啦。爪印一对，这下咱俩是一队的。" if text == "伸爪爪" else "慢点转，我给你留着落脚的地方呢。"
            return "photo:pair-dance.gif", "布布：" + line, ("再来个阿达哒", "坐一会儿")
        if any(word in text for word in ("打扫", "做家务", "扫地", "拖地", "收拾屋子")):
            self.topic = "clean"
            return "photo:bubu-sweep.png", "布布：两只爪都拿满啦。你帮我指个方向，桌底还是门口？", ("先扫桌底", "先扫门口")
        if self.topic == "clean" and any(word in text for word in ("桌底", "门口")):
            area = "桌底" if "桌底" in text else "门口"
            self.topic = "clean_check"
            return "photo:bubu-sweep.png", f"布布：{area}扫好啦。你帮我看看，有没有漏掉一颗饼干屑？", ("还有一颗", "干净啦")
        if self.topic == "clean_check" and any(word in text for word in ("一颗", "干净")):
            self.topic = ""
            line = "找到了！这一颗也进簸箕啦。" if "一颗" in text else "亮堂啦！都能照见我的小鼻子了。"
            return "photo:bubu-sweep.png", "布布：" + line + " 我去放扫把，回来挨着你坐。", ("玩游戏", "坐一会儿")
        if any(word in text for word in ("游戏", "掌机", "通关")):
            self.topic = "game"
            return "photo:yier-game.gif", "一二：掌机开好啦，你当我的导航。往左走还是往右走？", ("往左走", "往右走")
        if self.topic == "game" and any(word in text for word in ("左", "右")):
            self.topic = "game_jump"
            clue = "左边藏着一颗星！" if "左" in text else "右边有条小桥！"
            return "photo:yier-game.gif", "一二：" + clue + " 前面有个小台阶，你替我喊起跳。", ("跳！", "先存档")
        if self.topic == "game_jump" and any(word in text for word in ("跳", "存档")):
            self.topic = ""
            ending = "跳过去啦！这颗星算咱俩一起拿的。" if "跳" in text else "存好啦。关掉掌机也不用重头来。"
            return "photo:yier-game.gif", "一二：" + ending, ("一起打扫", "去干饭")
        if self.topic == "fed" and ("好吃" in text or "味道" in text):
            return "lunch2", "一二：%s好吃！最后一口我忍住了，给你。" % self.last_meal, ("玩捉迷藏", "一起上班")
        if any(w in text for w in ("吃", "饭", "饿", "饼干", "包子")):
            if "饼干" in text or "包子" in text:
                snack = "饼干" if "饼干" in text else "包子"
                line = "又是%s！上次那份我还记得。" % snack if snack == self.last_meal else "%s收到！我掰一半留给布布。" % snack
                self.last_meal, self.topic = snack, "fed"
                return "lunch2", "一二：" + line, ("好吃吗", "玩捉迷藏")
            self.topic = "food"
            return "lunch", "一二把碗往前推了推：今天有饼干和包子，你帮我挑一个？", ("饼干", "包子")
        if any(w in text for w in ("玩", "捉迷藏", "无聊", "布布在哪")):
            self.topic = "hide"
            return "bubu", "一二：布布藏起来啦。你猜它躲在碗后面，还是上地铁了？", ("碗后面", "地铁上")
        if self.topic == "hide":
            if "碗" in text:
                return "observe", "一二：掀开碗，只有一张车票。要追上去吗？", ("去地铁", "再玩一次")
            if "地铁" in text or "追" in text:
                self.topic = "found"
                return "subway", "布布：叮，下一站是你的桌面！让你找到啦。", ("一起上班", "去干饭")
        if any(w in text for w in ("工作", "上班", "专注", "学习")):
            self.topic = "work"
            return "work", "一二：我来盖章，你挑一件最小的事做。好了告诉我，我给你验收。", ("做完了", "想歇会儿")
        if self.topic == "work" and any(w in text for w in ("好了", "完成", "做完")):
            self.topic = ""
            return "factory", "一二郑重盖了个章：这件事，今天的你搞定了！", ("去干饭", "玩捉迷藏")
        if "坐一会" in text or "歇" in text or "休息" in text:
            self.topic = "rest"
            return "nap", "一二把小枕头往你那边挪了挪：好，咱俩偷一小会儿懒。", ("好多了", "想说说")
        if self.topic in ("rest", "listen") and "好多了" in text:
            self.topic = ""
            return "observe", "一二：那就慢慢来。这个位置给你留着。", ("一起上班", "去干饭")
        if self.topic == "rest":
            self.topic = "listen"
            return "observe", "一二放下手里的活：我听着呢。今天哪件事最耗力气？", ("坐一会儿", "好多了")
        if self.topic == "listen":
            self.topic = "rest"
            return "bubu", "一二把碗边让给你：听到了。这会儿想再坐坐，还是做点轻松的事？", ("坐一会儿", "玩捉迷藏")
        self.topic = ""
        return "bubu", "一二探出头：这个我还不太会接。陪你歇会儿，还是一起玩一局？", ("坐一会儿", "玩捉迷藏")


class ChatWindow(QDialog):
    def __init__(self, pet, conversation):
        super().__init__(pet, Qt.Window | Qt.WindowMinMaxButtonsHint | Qt.WindowCloseButtonHint | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("一二和布布 · 聊天")
        self.resize(570, 520)
        outer = QVBoxLayout(self)
        self.tabs = QTabWidget()
        outer.addWidget(self.tabs)
        self.group = GroupChat(pet)
        self.tabs.addTab(self.group, "私人聊天")
        self.room = RoomChat(pet)
        self.tabs.addTab(self.room, "四人房间")
        local = QWidget()
        self.tabs.addTab(local, "离线互动")
        layout = QVBoxLayout(local)
        self.history = QTextEdit(readOnly=True)
        self.history.setAcceptRichText(False)
        self.history.document().setMaximumBlockCount(80)
        layout.addWidget(self.history)
        self.history.setPlainText("一二：来啦！今天想聊什么？")
        row = QHBoxLayout()
        self.choices = []
        for choice in ("今天好累", "玩捉迷藏"):
            button = QPushButton(choice)
            button.clicked.connect(lambda _, b=button: self.send(b.text()))
            self.choices.append(button)
            row.addWidget(button)
        layout.addLayout(row)
        row = QHBoxLayout()
        self.entry = QLineEdit()
        self.entry.setPlaceholderText("跟一二说句话…")
        self.entry.setMaxLength(240)
        row.addWidget(self.entry)
        submit = QPushButton("发送")
        submit.setAutoDefault(False)
        row.addWidget(submit)
        layout.addLayout(row)
        for button in self.choices:
            button.setAutoDefault(False)
        self.entry.returnPressed.connect(lambda: self.send(self.entry.text()))
        submit.clicked.connect(lambda: self.send(self.entry.text()))
        self.pet, self.conversation = pet, conversation

    def send(self, message):
        if not message.strip():
            return
        self.entry.clear()
        scene, answer, choices = self.conversation.reply(message)
        self.history.moveCursor(self.history.textCursor().End)
        self.history.insertPlainText("\n\n你：" + message + "\n" + answer)
        self.history.ensureCursorVisible()
        for button, label in zip(self.choices, choices):
            button.setText(label)
        self.pet.react(scene, answer)
        self.entry.setFocus()
