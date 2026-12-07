"""Offline two-member avatar and message-alignment checks."""
if __name__ == "__main__":
    import sys,tempfile,secrets
    
    import room_store as r
    tmp=tempfile.TemporaryDirectory();r.DB=tmp.name+'/test.db';r.initialize()
    a,b,c=[secrets.token_urlsafe(32) for _ in range(3)]
    code=r.api(dict(room='create',member=a),True)[1]['code']
    def call(m,op,**kw):return r.api(dict(member=m,code=code,room=op,**kw),False)
    assert call(b,'join')[0]==200
    assert call(c,'rename',nickname='无关')[0]==403
    assert call(a,'rename',nickname='小满',role='好友')[0]==200
    assert call(b,'rename',nickname='一二')[0]==400
    assert call(b,'rename',nickname='小满')[0]==409
    assert call(b,'rename',nickname='小熊饼干')[0]==200
    for m in (a,b):
     assert call(m,'read')[1]['names']=={'房主':'小满','好友':'小熊饼干'}
    assert call(a,'send',text='@小熊饼干 早',nonce=secrets.token_hex(16))[0]==200
    with r.closing(r.connect()) as db: assert not db.execute('select * from job').fetchall()
    assert call(b,'rename',nickname='小雨')[0]==200
    assert call(a,'read')[1]['names']['好友']=='小雨'
    import base64
    px=base64.b64encode(bytes((60,100,225))*2304).decode()
    assert call(c,'avatar',pixels=px)[0]==403
    assert call(a,'avatar',pixels='bad')[0]==400
    assert call(a,'avatar',pixels=px,role='好友')[1]['avatars']=={'房主':px}
    assert call(b,'avatar',pixels=px[::-1])[1]['avatar_revision']==2
    assert call(a,'read',avatar_revision=-1)[1]['avatars']=={'房主':px,'好友':px[::-1]}
    assert 'avatars' not in call(b,'read',avatar_revision=2)[1]
    assert 'avatars' not in call(a,'read')[1]
    assert call(b,'leave')[0]==200
    with r.closing(r.connect()) as db: assert not db.execute('select * from room_names').fetchall()
    print('room checks passed')
    import sys,tempfile
    from pathlib import Path
    import os
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    import room_chat as r
    from PyQt5.QtWidgets import QApplication,QWidget,QLabel
    from PyQt5.QtTest import QTest
    from PyQt5.QtCore import QPoint
    app=QApplication([]);p=QWidget();p.quiet_mode=False;p.period_clock=lambda:'work'
    tmp=tempfile.TemporaryDirectory();r.SESSION=Path(tmp.name)/'session.json'
    r.RoomChat.poll=lambda self:None
    for me,other in [('房主','好友'),('好友','房主')]:
     w=r.RoomChat(p);w.session.update(role=me,code='A'*16);w.refresh_controls()
     w.resize(570,610);w.show()
     w.handle(0,'read',dict(joined=True,events=[[1,'布布','发号施令。'],[2,other,'布布犯规'],[3,'一二','呀，怎么犯规啦？'],[4,me,'你好呀']],name_revision=0))
     w.update_names(dict(name_revision=2,names={me:'小满',other:'小熊饼干'}))
     w.update_names(dict(name_revision=1,names={other:'旧名'}))
     QTest.qWait(150)
     rows=[w.rows.itemAt(i).widget() for i in range(4)]
     assert [x.sender_label.text() for x in rows]==['布布','小熊饼干','一二','小满']
     assert w.entry.targets[1]=='小熊饼干'
     for key in ('name','incoming'):
      xs=[x.findChild(QLabel,key).mapTo(w,QPoint()).x() for x in rows[:3]]
      print(me,key,xs);assert len(set(xs))==1
     import base64
     from PIL import Image
     path=str(Path(tmp.name)/'photo.png')
     Image.new('RGB',(80,120),'red').save(path);r.QFileDialog.getOpenFileName=lambda *a:(path,'')
     fields={};w.action=lambda op,**kw:fields.update(kw)
     w.choose_avatar();px=fields['pixels'];assert len(px)==9216
     w.update_avatars(dict(avatar_revision=1,avatars={me:px,other:px}))
     assert all(rows[i].initial.pixmap().width()==36 for i in (1,3))
     assert rows[1].initial.pixmap().toImage().pixelColor(12,12).red()==255
    
     w.hide()
