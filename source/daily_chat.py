"""Local daily schedule and opt-in text entry for Yier's floating chat."""
import json
import random
import threading
from datetime import datetime
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtWidgets import (QWidget,QFrame,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,
                             QComboBox,QToolButton,QPlainTextEdit,QApplication)
import chat_keys
from group_chat import DATA, INVITE, URL, ERRORS, request_reply, window_reply
from window_roles import choose_actor
from message_voice import MessageVoice

CARE = ("陪对方把今天的事一件件做","忙过一阵后把肩膀放下来","在键盘旁留一块伸懒腰的位置","倒杯水顺便喘口气","事情没做完也能歇一小会儿","眼睛离开屏幕看看远处","陪对方安静坐一分钟","把难办的事拆成小小一步","开会后给耳朵放个假","手指累了就松开鼠标","不用每条消息都秒回","快到饭点想给对方留个座","让一件小小的完成也值得开心","事情一多先挑一件就够","给自己留两口热茶的时间","说错一句话也不用一直惦记","实在没精神就把节奏放慢一点","忙的时候也配吃一口喜欢的点心","想发呆就陪着发呆","快收工时给今天画个小句号","今天普通一点也没关系","没有力气聊天也可以靠一会儿","手边杂事太多时先清出杯垫的位置","留一小段什么都不用做的空当","午后的困意可以被温柔对待","不必拿别人的进度催自己")
BREAK = ("假装桌角开了一家一分钟茶摊","猜橡皮擦像哪种小点心","给纸风车起个偷懒的名字","杯子里的冰块当临时乐队","一张爱心便签画歪了","给窗外的云挑个绰号","用手影变一只耳朵太长的兔子","躲在笔筒后面假装下班","给今天选一个摸鱼暗号","如果椅子也能请五分钟假","想象键帽是一排小饼干","给一颗慢慢滚的葡萄当裁判","两块饼干争谁先下班","把一张草稿纸折成小船")
STORY = ("布布说不吃最后一颗草莓，却悄悄洗好放进我的碗","我以为布布忘了约好散步，他其实回头找我的小围巾","布布嘴上说不困，爪爪却一直拉着我的被角","我把软糖分得一大一小，布布先挑了小的","我给布布拍背，他一停下来就偷偷往我这边靠","合照里布布偏要挨着我，最后两只耳朵挤出画面","布布扫地扫到一半停了，原来是不想碰倒我搭的纸屋","我把面包烤歪了，布布说这块最容易认出来","我们争谁撑伞，回家才看见两只外侧的肩都湿了","我生气转过身，布布没追问，只把凳子挪近了一点","布布装作找不到我，让我的小脚在窗帘下晃了好久","我以为他不想说话，后来发现他只是想被我抱一下")
FREE = ("如果月亮开了一家裁缝铺","自创一道有声音的甜点","给影子写一句台词","小熊电台的一条奇闻","猜一种只有三秒钟的魔法","如果蘑菇也有门牌号","把一个普通词说成谜面","给想象中的岛屿取名","写一行关于雨的歪诗","最想收藏哪种声音","一本书里夹着神秘车票","把日落设计成冰淇淋","发明一场只有云能参加的比赛","猜猜星星的口袋里有什么","问一只蜗牛旅行会带什么","给气泡画一幅自画像","替小鸟开一份晚餐菜单","假如颜色可以互寄明信片")
GUIDES = {"关心":"像熟悉的朋友那样给一点陪伴。不要断言对方正在工作、疲惫或心情不好；不说教，不要求打卡，通常不用问句。",
          "摸鱼":"轻松随口聊一个小发现，让人接得上，也可以只听着笑。不用每次都提醒休息。",
          "小故事":"用第一人称分享你和另一只熊的一件小事，讲清动作，顺口说一个当时的感受或后来才懂的细节。不要分析用户，也别把用户当布布。",
          "随机":"自由发挥一个俏皮的想法、小谜语或脑洞。只聊这个话题，不转成工作、休息或关心提醒。"}
def daily_topics(rng=random):
    pools=[rng.sample(pool,n) for pool,n in ((CARE,13),(BREAK,9),(STORY,7),(FREE,6))]
    topics=[]
    for counts in ((5,4,3,3),(8,5,4,3)):
        block=[kind+"｜"+pool.pop() for kind,pool,n in zip(GUIDES,pools,counts) for _ in range(n)]
        rng.shuffle(block)
        topics.extend(block)
    return topics

def opener(topic):
    kind,_,detail=topic.partition("｜")
    return "请用你自己的口吻主动对桌前的真人轻声聊一两句。"+GUIDES.get(kind,GUIDES["摸鱼"])+"灵感："+(detail or kind)+"。不要复述提示或加角色名前缀。"

def new_day(day,rng=random):
    topics=daily_topics(rng)
    slots=[]
    for hour,count in ((9,15),(14,20)):
        for i in range(count):
            slots.append([hour*3600+i*720+rng.randint(45,630),topics[len(slots)]])
    return dict(day=day,slots=slots,used=[],announced=False,theme=3)

def due(state,second):
    return next((i for i,(at,_) in enumerate(state["slots"]) if i not in state["used"] and
                 at<=second<min(at+90,(12 if i<15 else 18)*3600)),None)

class DailyChat(QWidget):
    finished=pyqtSignal(int,str,str,bool,str)
    def __init__(self,pet, path=None):
        super().__init__(None,Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint)
        self.pet=pet
        self.path=path or (DATA/"daily-chat-v1.json")
        self.state={}
        try:self.state=json.loads(self.path.read_text("utf8"))
        except (ValueError,OSError):pass
        self.seq=0; self.busy=False; self.history=[]
        self.manual_open=False
        self.hidden_seq=None
        self.transport=request_reply
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        outer=QVBoxLayout(self);outer.setContentsMargins(0,0,0,0)
        frame=QFrame();frame.setObjectName("card");outer.addWidget(frame)
        frame.setStyleSheet("QFrame#card{background:rgba(255,248,242,236);border:1px solid #d5c4b9;border-radius:14px} QLabel,QPlainTextEdit,QLineEdit,QToolButton{color:#49372e} QPlainTextEdit{background:transparent;border:0} QLineEdit{background:white;border:1px solid #d7c3b7;padding:5px;border-radius:7px}")
        box=QVBoxLayout(frame); head=QHBoxLayout();box.addLayout(head)
        head.addWidget(QLabel("桌宠小窗"));head.addStretch()
        self.recipient=QComboBox()
        self.recipient.addItems(["自动","一二","布布"])
        self.recipient.setAccessibleName("回复角色")
        head.addWidget(self.recipient)
        hide_button=QToolButton()
        hide_button.setText("−")
        hide_button.setToolTip("隐藏聊天小窗（Esc）")
        hide_button.setAccessibleName("隐藏聊天小窗")
        hide_button.clicked.connect(self.minimize_chat)
        head.addWidget(hide_button)
        self.log=QPlainTextEdit();self.log.setReadOnly(True);self.log.setMaximumBlockCount(200);box.addWidget(self.log)
        self.status=QLabel();self.status.setWordWrap(True);box.addWidget(self.status)
        row=QHBoxLayout();box.addLayout(row)
        self.entry=QLineEdit();self.entry.setPlaceholderText("跟一二或布布说句话…");self.entry.setMaxLength(400);row.addWidget(self.entry)
        send=QToolButton();send.setText("发送");row.addWidget(send);send.clicked.connect(self.send);self.entry.returnPressed.connect(self.send)
        self.voice_button=QToolButton(self);self.voice_button.hide()
        self.transcript_path=self.path.with_name("daily-window-history.json")
        try:
            turns=json.loads(self.transcript_path.read_text("utf8"))
            self.history=[[who,line] for who,line in turns[-200:]
                          if who in ("你","一二","布布") and isinstance(line,str)]
        except (ValueError,OSError,TypeError):
            self.history=[]
        for who,line in self.history:
            self.log.appendPlainText(who+"："+line)
        self.resize(300,215)
        self.finished.connect(self.accept)
        self.retract=QTimer(self);self.retract.setSingleShot(True)
        self.retract.timeout.connect(self.autohide)
        self.timer=QTimer(self);self.timer.timeout.connect(self.tick);self.timer.start(7000)

    def save(self):
        tmp=self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state,ensure_ascii=False),"utf8");tmp.replace(self.path)

    def reveal(self):
        if not self.isVisible():
            p=self.pet; r=(QApplication.screenAt(p.frameGeometry().center()) or QApplication.primaryScreen()).availableGeometry()
            self.move(max(r.left(),min(p.x(),r.right()-self.width()+1)),max(r.top(),min(p.y()-self.height()-5,r.bottom()-self.height()+1)))
            self.show()

    def open_for_chat(self):
        self.manual_open=True
        self.hidden_seq=None
        self.retract.stop()
        self.reveal()
        self.raise_()
        self.activateWindow()
        self.entry.setFocus(Qt.OtherFocusReason)

    def minimize_chat(self):
        self.hidden_seq=self.seq
        self.manual_open=False
        self.retract.stop()
        self.stop_voice()
        self.hide()

    def keyPressEvent(self,event):
        if event.key()==Qt.Key_Escape:
            self.minimize_chat()
            event.accept()
        else:
            super().keyPressEvent(event)

    def dismiss(self):
        self.manual_open=False
        self.seq+=1;self.busy=False;self.stop_voice();self.hide()

    def autohide(self):
        if self.busy or self.entry.text() or self.isActiveWindow():
            self.retract.start(60000)
        else:
            self.dismiss()

    def stop_voice(self):
        voice=getattr(self.pet,"message_voice",None)
        if voice and voice.button is self.voice_button:voice.stop()

    def blocked(self):
        return self.pet.invisible or self.pet.quiet_mode or self.pet.period_clock() in ("sleep","stir","wake")

    def tick(self, now=None):
        now=now or datetime.now();day=now.date().isoformat()
        if self.state.get("day")!=day:
            self.state=new_day(day);self.save()
        if self.state.get("theme")!=3:
            if self.state.get("theme")==2:
                # Only convert unsent care turns, leaving times and delivered topics intact.
                new=random.sample(FREE,6)
                for low,high in ((0,15),(15,35)):
                    eligible=[i for i in range(low,high) if i not in self.state["used"]
                              and self.state["slots"][i][1].startswith("关心｜")]
                    for i in random.sample(eligible,min(3,len(eligible))):
                        self.state["slots"][i][1]="随机｜"+new.pop()
            else:
                for i,topic in enumerate(daily_topics()):
                    if i not in self.state["used"]:self.state["slots"][i][1]=topic
            self.state["theme"]=3;self.save()
        if self.blocked():
            if not self.manual_open and self.hidden_seq!=self.seq and (self.isVisible() or self.busy):self.dismiss()
            return
        if self.manual_open or self.busy or (self.pet.chat and self.pet.chat.isVisible()) or self.entry.text().strip() or self.pet.dragging:return
        if 9<=now.hour<23 and not self.state["announced"]:
            self.state["announced"]=True;self.save()
            self.show_line(f"今天是{now.year}年{now.month}月{now.day}日，星期{'一二三四五六日'[now.weekday()]}。")
            return
        idx=due(self.state,now.hour*3600+now.minute*60+now.second)
        if idx is not None:
            self.state["used"].append(idx);self.save()
            self.ask(opener(self.state["slots"][idx][1]),True)

    def token(self):
        try:return INVITE.read_text("utf8").strip()
        except OSError:return ""

    def record(self,who,line):
        self.history=(self.history+[[who,line]])[-200:]
        self.log.appendPlainText(who+"："+line)
        try:
            tmp=self.transcript_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.history,ensure_ascii=False),"utf8")
            tmp.replace(self.transcript_path)
        except OSError:
            self.status.setText("本次记录未能保存到电脑。")

    def show_line(self,line,actor="一二"):
        self.reveal();self.status.clear();self.record(actor,line)
        if not self.manual_open:self.retract.start(65000)
        if self.pet.audio.enabled("voice"):
            token=self.token()
            if token:
                if not hasattr(self.pet,"message_voice"):self.pet.message_voice=MessageVoice(self.pet)
                voice=self.pet.message_voice
                if voice.button not in (None,self.voice_button):return
                self.stop_voice();voice.toggle(self.voice_button,self.status,actor,line,URL,token,{})
            else:self.status.setText("尚未配置 AI 邀请码，暂时仅显示文字。")

    def send(self):
        text=self.entry.text().strip()
        if not text or (not self.manual_open and self.blocked()):return
        if self.transport is request_reply and not (self.token() or chat_keys.read() or chat_keys.read("package")):
            if not chat_keys.configure(self):return
        self.entry.clear()
        self.ask(text,False)

    def ask(self,text,auto):
        token=self.token()
        if self.transport is request_reply:
            if auto and not chat_keys.automatic(token):return
            if not (token or chat_keys.read() or chat_keys.read("package")):
                self.status.setText("请右键桌宠 → 设置 → API Key")
                return
        self.seq+=1;seq=self.seq;self.busy=True
        history=(self.history+[["你",text]])[-9:]
        choice=self.recipient.currentText()
        target="auto" if auto or choice=="自动" else choice
        if not auto:
            self.stop_voice();self.status.setText("正在想…");self.record("你",text)
        def work():
            actor=target
            try:
                if self.transport is request_reply:
                    actor,line,err=window_reply(token,target,history,proactive=auto)
                else:
                    if actor=="auto":actor=choose_actor(history,auto)
                    line,err=self.transport(token,actor,history)
            except Exception:line,err="","network"
            self.finished.emit(seq,line,err,auto,actor)
        threading.Thread(target=work,daemon=True).start()

    def accept(self,seq,line,err,auto,actor="一二"):
        if seq!=self.seq:return
        self.busy=False
        if self.hidden_seq==seq:
            if not err:self.record(actor,line)
            self.status.setText(ERRORS.get(err,"暂时连不上，稍后再试。") if err else "")
            return
        if self.blocked() and not self.manual_open:return
        if auto and (datetime.now().hour not in (9,10,11,14,15,16,17) or (self.pet.chat and self.pet.chat.isVisible())):return
        if err:
            if not auto:self.status.setText(ERRORS.get(err,"暂时连不上，稍后再试。"))
            return
        self.show_line(line,actor)
