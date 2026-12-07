import unittest
import tempfile
import secrets
from unittest.mock import patch
import ark_chat_service as ai
import room_store as room


class TestConversation(unittest.TestCase):
    def test_introductions(self):
        for actor in ai.ROLES:
            for opener in ('我先', '那我先来！', actor+'：好呀～', '我是'+actor+'。'):
                history=[('房主','你俩自我介绍一下吧'),('好友','你们介绍一下自己')]
                answer=ai.finish_reply(actor,history,opener)
                self.assertIn(actor,answer)
                self.assertGreater(len(answer),20)
            history=[('你','@所有人 介绍一下自己'),('一二','我是一二，喜欢散步。')]
            self.assertIn('自我介绍',ai.make_messages(actor,history)[0]['content'])
            self.assertNotIn('只用你自己的口吻说一句',ai.make_messages(actor,history)[0]['content'])
        self.assertEqual(ai.finish_reply('布布',history,'布布：我是布布。\n我喜欢在散步时偷偷牵一二的手。'),
                         '我是布布。\n我喜欢在散步时偷偷牵一二的手。')

    def test_short_replies_and_topic_switch(self):
        for msg in ['晚安','谁先来？','不用自我介绍了','帮我写一段面试自我介绍']:
            h=[('你','做个自我介绍'),('一二','我是一二呀。'),('你',msg)]
            self.assertEqual(ai.finish_reply('布布',h,'我先！'),'我先！')
        support=ai.make_messages('一二',[('你','第一次做蛋糕就塌了，有点泄气')])[0]['content']
        self.assertIn('没说的原因不要猜',support)
        self.assertEqual(ai.finish_reply('一二',[('你','在吗')],'一二：在呀！'),'在呀！')
        self.assertEqual(ai.finish_reply('一二',[('你','自我介绍')],'我先！\n我是一二，最喜欢拉着布布去兜风。'),
                         '我先！我是一二，最喜欢拉着布布去兜风。')

    def test_room(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(room,'DB',temp+'/room.sqlite'):
            room.initialize()
            a=secrets.token_urlsafe(32)
            code=room.api(dict(room='create',member=a),True)[1]['code']
            def send(text):
                return room.api(dict(room='send',code=code,member=a,nonce=secrets.token_hex(16),text=text),False)
            self.assertEqual(send('@所有人 自我介绍一下')[0],200)
            calls=[]
            def reply(actor,history,**kw):
                calls.append((actor,history))
                return 200,{'reply':'我是'+actor+'。\n我最喜欢散步！'}
            self.assertTrue(room.process_one(reply))
            self.assertTrue(room.process_one(reply))
            self.assertEqual(len(calls),2)
            self.assertIn('散步',calls[1][1][-1][1])
            with room.closing(room.connect()) as db:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM msg WHERE reply_to IS NOT NULL').fetchone()[0],4)
            send('@一二 继续讲')
            def interrupt(*args,**kwargs):
                send('@布布 改天聊')
                return 200,{'reply':'过期话题'}
            room.process_one(interrupt)
            with room.closing(room.connect()) as db:
                self.assertFalse(db.execute("SELECT 1 FROM msg WHERE body='过期话题'").fetchone())

if __name__=='__main__':unittest.main()
