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

    def test_bubu_perspective(self):
        history = [("你", "两只熊自己闲聊。话题：布布把铁盒藏好了"),
                   ("一二", "你刚才把铁盒藏哪儿啦？")]
        messages = ai.make_messages("布布", history)
        self.assertIn("本轮开口的是布布", messages[0]["content"])
        self.assertIn("现在由布布开口", messages[1]["content"])
        self.assertEqual(messages[-1]["content"], "一二说：你刚才把铁盒藏哪儿啦？")
        for actor in ai.ROLES:
            self.assertEqual(ai.finish_reply(actor, [("你","你叫什么")], "我叫"+actor+"。"), "我叫"+actor+"。")

    def test_teasing_names(self):
        from window_roles import choose_actor
        for name in ("臭布布", "老抽色"):
            self.assertEqual(choose_actor([("布布","嗯"),("你","@"+name+" 出来啦")]),"布布")
        from bear_memory import route
        for actor in ("一二","布布"):
            self.assertEqual(route("熊家也想去", {}, [actor])[0], [actor])

    def test_affectionate_names(self):
        from window_roles import choose_actor
        from bear_memory import route
        for name, actor, other in (("布妞","布布","一二"), ("一二宝","一二","布布"), ("布布哥","布布","一二")):
            for message in ("晚安 @"+name, name+"，过来一下"):
                self.assertEqual(choose_actor([(actor,"嗯"),("你",message)]),actor)
            self.assertEqual(route("我刚刚看见"+name, {}, [other])[0], [other])

    def test_recent_phrases_belong_to_the_speaker(self):
        history = [("一二", "臭布布！"), ("布布", "熊家也想听。"), ("你", "后来呢？")]
        for actor, own, other in (("布布", "熊家", "臭布布"), ("一二", "臭布布", "熊家")):
            hint = ai.make_messages(actor, history)[0]["content"].split("你最近刚用过")[1]
            self.assertIn(own, hint)
            self.assertNotIn(other, hint)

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
            for name,actor in (("布妞","布布"),("一二宝","一二")):
                self.assertEqual(send("@"+name+" 在吗")[0],200)
                self.assertTrue(room.process_one(reply))
                self.assertEqual(calls[-1][0],actor)
                self.assertFalse(room.process_one(reply))
            send('@一二 继续讲')
            def interrupt(*args,**kwargs):
                send('@布布 改天聊')
                return 200,{'reply':'过期话题'}
            room.process_one(interrupt)
            with room.closing(room.connect()) as db:
                self.assertFalse(db.execute("SELECT 1 FROM msg WHERE body='过期话题'").fetchone())

if __name__=='__main__':unittest.main()
