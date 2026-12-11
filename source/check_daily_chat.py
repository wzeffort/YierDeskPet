import os,sys,tempfile,random
from pathlib import Path
from datetime import datetime,timedelta
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PyQt5.QtWidgets import QApplication,QWidget
from PyQt5.QtTest import QTest
import daily_chat as d
app=QApplication([])
p=QWidget();p.quiet_mode=p.invisible=p.dragging=False;p.chat=None;p.period_clock=lambda:'work'
p.audio=type("Silent",(),{"enabled":lambda self,k:False})()
with tempfile.TemporaryDirectory() as folder:
    path=Path(folder)/'schedule.json'
    w=d.DailyChat(p,path);w.timer.stop()
    day=datetime(2026,12,7)
    w.tick(day.replace(hour=9))
    assert "2026年12月7日，星期一" in w.log.toPlainText()
    w.tick(day.replace(hour=9));assert w.log.toPlainText().count("星期一")==1
    w.dismiss()
    seen=[]
    w.ask=lambda topic,auto:seen.append(topic)
    for seconds in range(8*3600,19*3600,7):
        w.tick(day+timedelta(seconds=seconds))
    assert len(seen)==len(set(seen))==35
    for seed in range(100):
        topics=d.daily_topics(random.Random(seed))
        assert len(set(topics))==35
        assert [sum(t.startswith(k+"｜") for t in topics) for k in d.GUIDES]==[13,9,7,6]
    times=[x[0] for x in w.state["slots"]]
    assert sum(9*3600<=x<12*3600 for x in times)==15 and sum(14*3600<=x<18*3600 for x in times)==20
    z=d.DailyChat(p,path);z.timer.stop()
    z.ask=lambda *_:(_ for _ in ()).throw(AssertionError())
    z.tick(day+timedelta(seconds=times[-1]));assert not z.isVisible()
    old=w.seq;w.dismiss();w.accept(old,"过期消息","",True);assert not w.isVisible()
    w.token=lambda:'mock'
    del w.ask
    w.transport=lambda *args:("我在听。","")
    w.entry.setText("@一二 你好");w.send();QTest.qWait(180)
    assert "一二：我在听。" in w.log.toPlainText()
    w.entry.setText("早呀 @布布");w.send();QTest.qWait(180)
    assert "布布：我在听。" in w.log.toPlainText()
    restored=d.DailyChat(p,path);restored.timer.stop()
    assert restored.history==w.history and restored.log.toPlainText()==w.log.toPlainText()
    from PyQt5.QtWidgets import QComboBox
    assert not restored.findChildren(QComboBox)
    restored.open_for_chat()
    restored.entry.setText("保留的草稿")
    restored.busy=True
    restored.minimize_chat()
    restored.accept(restored.seq,"回来再看。","",False,"布布")
    assert not restored.isVisible() and restored.history[-1]==["布布","回来再看。"]
    restored.open_for_chat()
    assert restored.isVisible() and restored.entry.text()=="保留的草稿"
    restored.dismiss();w.dismiss();z.dismiss()
print("35 slots, boundaries, date, restart, dismissal and reply OK")
