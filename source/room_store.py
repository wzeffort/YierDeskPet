"""Room membership, durable message stream and ordered AI turns for the relay."""
import hashlib
import bear_memory
import random
import json
import os
import re
import secrets
import sqlite3
import time
from contextlib import closing

DB = os.environ.get("DESKPET_ROOM_DB", "/var/lib/deskpet-ai/rooms.sqlite3")
ACTORS = ("一二", "布布")
PRESENCE_SECONDS = 18
SESSION_GAP = 30
TOPICS = ("分最后一颗草莓", "把散步时捡的叶子当书签", "给两只拖鞋认领主人",
          "一张合照总有一只闭眼", "交换一口不一样口味的冰淇淋", "给走调的小曲接下一句")


def connect():
    return sqlite3.connect(DB, timeout=8)


def initialize():
    with closing(connect()) as db:
        db.execute("PRAGMA journal_mode=WAL")
        bear_memory.initialize(db)
        db.executescript("""
        CREATE TABLE IF NOT EXISTS room(code TEXT PRIMARY KEY, host TEXT UNIQUE, guest TEXT UNIQUE);
        CREATE TABLE IF NOT EXISTS room_avatar(room TEXT,role TEXT,pixels TEXT NOT NULL,rev INTEGER NOT NULL,PRIMARY KEY(room,role));
        CREATE TABLE IF NOT EXISTS room_names(room TEXT, role TEXT, nickname TEXT NOT NULL,
            revision INTEGER NOT NULL, PRIMARY KEY(room,role));
        CREATE TABLE IF NOT EXISTS together(room TEXT PRIMARY KEY, started TEXT,
            host_seen REAL DEFAULT 0, guest_seen REAL DEFAULT 0, anniversary TEXT);
        CREATE TABLE IF NOT EXISTS msg(id INTEGER PRIMARY KEY AUTOINCREMENT, room TEXT NOT NULL,
            who TEXT NOT NULL, body TEXT NOT NULL, nonce TEXT, UNIQUE(room,who,nonce));
        CREATE INDEX IF NOT EXISTS room_page ON msg(room,id);
        CREATE TABLE IF NOT EXISTS job(id INTEGER PRIMARY KEY, room TEXT NOT NULL,
            actors TEXT NOT NULL, step INTEGER DEFAULT 0, last_reply TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS chatter(room TEXT PRIMARY KEY, seen REAL, due REAL,
            left_count INTEGER, revision INTEGER);
        """)
        if "reply_to" not in {column[1] for column in db.execute("PRAGMA table_info(msg)")}:
            db.execute("ALTER TABLE msg ADD COLUMN reply_to INTEGER")


def can_read_voice(data, actor, line):
    code, member = data.get("code"), data.get("member")
    if not isinstance(member, str) or not re.fullmatch(r"[A-Za-z0-9_-]{40,64}", member):
        return False
    if not isinstance(code, str) or not re.fullmatch("[0-9A-F]{16}", code):
        return False
    identity = hashlib.sha256(member.encode()).hexdigest()
    with closing(connect()) as db:
        return bool(db.execute("""SELECT 1 FROM room JOIN msg ON msg.room=room.code
            WHERE room.code=? AND ? IN (room.host,room.guest) AND msg.who=? AND msg.body=?
            AND (?=0 OR msg.reply_to IS NOT NULL) LIMIT 1""",
            (code, identity, actor, line, data.get("prepare") is True)).fetchone())


def room_names(db, code):
    rows = db.execute("SELECT role,nickname,revision FROM room_names WHERE room=?", (code,)).fetchall()
    return {"names": {role: name for role,name,_ in rows if name},
            "name_revision": sum(rev for _,_,rev in rows)}


def api(data, authorized_host):
    op = data.get("room")
    member = data.get("member", "")
    if not isinstance(member, str) or not re.fullmatch(r"[A-Za-z0-9_-]{40,64}", member):
        return 403, {"error": "membership"}
    identity = hashlib.sha256(member.encode()).hexdigest()
    code = data.get("code", "")
    if op != "create" and (not isinstance(code, str) or not re.fullmatch("[0-9A-F]{16}", code)):
        return 400, {"error": "room_code"}
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if op == "create":
            if not authorized_host:
                return 403, {"error": "invite"}
            old = db.execute("SELECT code FROM room WHERE host=?", (identity,)).fetchone()
            if old:
                code = old[0]
            else:
                code = secrets.token_hex(8).upper()
                db.execute("INSERT INTO room(code,host) VALUES(?,?)", (code, identity))
            return 200, {"code": code, "role": "房主"}
        row = db.execute("SELECT host,guest FROM room WHERE code=?", (code,)).fetchone()
        if not row:
            return 404, {"error": "room_code"}
        if op == "join" and identity not in row:
            if row[1]:
                return 409, {"error": "full"}
            db.execute("UPDATE room SET guest=? WHERE code=?", (identity, code))
            return 200, {"code": code, "role": "好友"}
        if identity not in row:
            return 403, {"error": "membership"}
        role = "房主" if identity == row[0] else "好友"
        if op == "join":
            return 200, {"code": code, "role": role}
        def avatars(since):
            if since is None:
                return {}
            rows = db.execute("SELECT role,pixels,rev FROM room_avatar WHERE room=?", (code,)).fetchall()
            ver = sum(r[2] for r in rows)
            return {} if since == ver else {"avatar_revision": ver, "avatars": {r[0]:r[1] for r in rows if r[1]}}
        if op == "avatar":
            pixels = data.get("pixels")
            if not isinstance(pixels,str) or len(pixels)!=9216 or not re.fullmatch("[A-Za-z0-9+/]+", pixels):
                return 400, {"error":"input"}
            db.execute("INSERT INTO room_avatar VALUES(?,?,?,1) ON CONFLICT(room,role) DO UPDATE SET pixels=excluded.pixels, rev=rev+1", (code,role,pixels))
            return 200, avatars(-1)
        if op == "rename":
            name = data.get("nickname")
            if not isinstance(name, str) or not re.fullmatch(r"[\w-]{0,16}", name):
                return 400, {"error": "nickname"}
            key = bear_memory.normalize(name)
            if key in {bear_memory.normalize(n) for n in (*bear_memory.BUILTINS, "你", "我")}:
                return 400, {"error": "nickname"}
            if any(other != role and bear_memory.normalize(n) == key
                   for other,n in room_names(db, code)["names"].items()):
                return 409, {"error": "nickname_taken"}
            db.execute("""INSERT INTO room_names VALUES(?,?,?,1)
                ON CONFLICT(room,role) DO UPDATE SET nickname=excluded.nickname, revision=revision+1""",
                (code, role, name))
            return 200, room_names(db, code)
        if op == "leave":
            for table in ("msg", "job", "chatter", "bear_memory", "together", "room_names", "room_avatar"):
                db.execute("DELETE FROM " + table + " WHERE room=?", (code,))
            db.execute("DELETE FROM room WHERE code=?", (code,))
            return 200, {}
        if op in ("book", "edit"):
            memory = bear_memory.read(db, code, role)
            if op == "edit":
                if not bear_memory.change(memory, data.get("row"), data.get("value")):
                    return 409, {"error": "memory"}
                bear_memory.save(db, code, role, memory)
            return 200, {"rows": bear_memory.entries(memory)}
        if op == "anniversary":
            day = data.get("day")
            if not row[1] or not isinstance(day, str):
                return 400, {"error": "input"}
            if day:
                try:
                    bear_memory.date.fromisoformat("2000-" + day)
                except ValueError:
                    return 400, {"error": "input"}
            db.execute("INSERT INTO together(room,started,anniversary) VALUES(?,?,?) ON CONFLICT(room) DO UPDATE SET anniversary=excluded.anniversary",
                       (code, bear_memory.today().isoformat(), day))
            return 200, {}
        if op == "read":
            cursor = data.get("after", 0)
            if not isinstance(cursor, int) or not 0 <= cursor < 2**63:
                return 400, {"error": "input"}
            now = time.time()
            state = db.execute("SELECT seen FROM chatter WHERE room=?", (code,)).fetchone()
            if not state:
                db.execute("INSERT INTO chatter VALUES(?,?,?,10,0)", (code, now, now+6))
            elif now-state[0] >= SESSION_GAP:
                db.execute("UPDATE chatter SET seen=?, due=?, left_count=10, revision=revision+1 WHERE room=?",
                           (now, now+6, code))
            else:
                db.execute("UPDATE chatter SET seen=? WHERE room=?", (now, code))
            events = db.execute("SELECT id,who,body,reply_to FROM msg WHERE room=? AND id>? ORDER BY id LIMIT 100",
                                (code, cursor)).fetchall()
            life = {}
            if row[1]:
                today = bear_memory.today()
                db.execute("INSERT OR IGNORE INTO together(room,started) VALUES(?,?)", (code,today.isoformat()))
                started,host_seen,guest_seen,anniversary = db.execute(
                    "SELECT started,host_seen,guest_seen,anniversary FROM together WHERE room=?", (code,)).fetchone()
                other_seen = guest_seen if role == "房主" else host_seen
                field = "host_seen" if role == "房主" else "guest_seen"
                db.execute(f"UPDATE together SET {field}=? WHERE room=?", (now,code))
                life = {"days": (today-bear_memory.date.fromisoformat(started)).days+1,
                        "online": now-other_seen < PRESENCE_SECONDS, "anniversary": anniversary,
                        "celebrate": anniversary == today.strftime("%m-%d")}
            memory = bear_memory.read(db, code, role)
            greeting = bear_memory.reminder(memory) if data.get("greet") is True else None
            if greeting:
                bear_memory.save(db, code, role, memory)
            return 200, {**avatars(data.get("avatar_revision")), **room_names(db, code), "life": life, "greeting": greeting, "events": [event[:3] for event in events], "joined": bool(row[1]),
                         "human_replies": [event[0] for event in events if event[3] is not None]}
        if op != "send":
            return 400, {"error": "input"}
        body, nonce = data.get("text"), data.get("nonce")
        if not isinstance(body, str) or not 1 <= len(body.strip()) <= 400 or not isinstance(nonce,str) or not re.fullmatch("[a-f0-9]{32}", nonce):
            return 400, {"error": "input"}
        old = db.execute("SELECT id FROM msg WHERE room=? AND who=? AND nonce=?", (code,role,nonce)).fetchone()
        if old:
            return 200, {"id": old[0]}
        if data.get("letter") is True:
            if not row[1] or len(body.strip()) > 300:
                return 400, {"error": "input"}
            message = "布布捎来的留言（" + role + "）：" + body.strip()
            mid = db.execute("INSERT INTO msg(room,who,body,nonce) VALUES(?,?,?,?)",
                             (code,role,message,nonce)).lastrowid
            return 200, {"id": mid}
        # A newer human turn supersedes any unfinished answer to an older one.
        db.execute("DELETE FROM job WHERE room=?", (code,))
        db.execute("UPDATE chatter SET due=?, revision=revision+1 WHERE room=?", (time.time()+14, code))
        mid = db.execute("INSERT INTO msg(room,who,body,nonce) VALUES(?,?,?,?)",
                         (code,role,body.strip(),nonce)).lastrowid
        memory = bear_memory.read(db, code, role)
        routed = body
        for who, nickname in room_names(db, code)["names"].items():
            routed = re.sub(r"[@＠]" + re.escape(nickname) + r"(?![\w-])", "@"+who, routed, flags=re.I)
        actors, detail = bear_memory.route(routed, memory, random.sample(ACTORS, 2))
        bear_memory.learn(memory, actors, detail)
        bear_memory.save(db, code, role, memory)
        if actors:
            db.execute("INSERT INTO job(id,room,actors) VALUES(?,?,?)", (mid,code,json.dumps(actors)))
        return 200, {"id": mid}


def process_one(reply):
    with closing(connect()) as db:
        job = db.execute("SELECT id,room,actors,step,last_reply FROM job ORDER BY id LIMIT 1").fetchone()
        if not job:
            return False
        mid,code,encoded,step,last = job
        actors = json.loads(encoded)
        history = db.execute("SELECT who,body FROM msg WHERE room=? AND id<=? AND who!='提示' ORDER BY id DESC LIMIT 9",
                             (code,mid)).fetchall()[::-1]
        if not history:
            return True  # Room was closed after selecting the job.
        owner, message = history[-1]
        memory = bear_memory.read(db, code, owner)
        _, body = bear_memory.route(message, memory, actors)
        if step:
            history.append((actors[step-1], last))
        actor = actors[step]
        status, result = reply(actor, history, memory=bear_memory.context(memory, actor))
        with db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("SELECT 1 FROM job WHERE id=? AND step=?", (mid,step)).fetchone():
                return True
            if status == 200:
                line = result["reply"]
                if bear_memory.REMEMBER.fullmatch(body):
                    # The player may have edited the notebook while the model was answering.
                    memory = bear_memory.read(db, code, owner)
                    bear_memory.remember_reply(memory, actor, body, line)
                    bear_memory.save(db, code, owner, memory)
                # Keep one complete answer for the next speaker, with individually readable bubbles.
                for part in line.splitlines():
                    if part.strip():
                        db.execute("INSERT INTO msg(room,who,body,reply_to) VALUES(?,?,?,?)", (code,actor,part.strip(),mid))
            else:
                db.execute("INSERT INTO msg(room,who,body) VALUES(?,?,?)", (code,"提示","两只熊暂时没接上话，你们仍可以聊天。"))
            if status != 200 or step+1 == len(actors):
                db.execute("DELETE FROM job WHERE id=?", (mid,))
            else:
                db.execute("UPDATE job SET step=?,last_reply=? WHERE id=?", (step+1,line,mid))
    return True


def idle_one(reply):
    now = time.time()
    with closing(connect()) as db:
        state = db.execute("""SELECT room,left_count,revision FROM chatter
            WHERE left_count>0 AND seen>? AND due<=?
            AND NOT EXISTS(SELECT 1 FROM job WHERE job.room=chatter.room)
            ORDER BY due LIMIT 1""", (now-PRESENCE_SECONDS, now)).fetchone()
        if not state:
            return False
        code, left, revision = state
        history = db.execute("SELECT who,body FROM msg WHERE room=? AND who!='提示' ORDER BY id DESC LIMIT 10",
                             (code,)).fetchall()[::-1]
        actor = random.choice(ACTORS)
        direction = "你们正在群里闲聊。接住刚才的具体细节，把话题往前推一点。真人刚说过话时顺着他们的话聊。"
        owner = next((who for who, _ in reversed(history) if who in ("房主", "好友")), None)
        mood = bear_memory.read(db, code, owner) if owner else {}
        topic = bear_memory.duet_topic(mood)
        if topic:
            direction += topic
        elif left == 10 and (not history or history[-1][0] in ACTORS):
            direction += "自然开个新话头，可以从这件小事说起：" + random.choice(TOPICS)
        elif history and history[-1][0] in ACTORS:
            last, line = history[-1]
            other = next(name for name in ACTORS if name != last)
            streak = 0
            for speaker, _ in reversed(history):
                if speaker != last:
                    break
                streak += 1
            actor = other if "@"+other in line or streak >= 3 or random.random() < .55 else last
            if actor == last:
                direction += "你接着补一句自己的想法，不要回答自己。"
                if streak == 2 or random.random() < .4:
                    direction += "自然地点名 @" + other + "，请对方接话。"
        if left == 1:
            direction += "这句轻轻收尾。"
        status, result = reply(actor, history, direction)
        now = time.time()
        with db:
            db.execute("BEGIN IMMEDIATE")
            # Discard stale generation if someone spoke, the room closed or viewers left.
            changed = db.execute("""UPDATE chatter SET left_count=left_count-?, due=?,revision=revision+1
                WHERE room=? AND revision=? AND seen>?""",
                (int(status==200), now+(random.uniform(4,8) if status==200 else 60),
                 code, revision, now-PRESENCE_SECONDS)).rowcount
            if changed and status == 200:
                if topic:
                    latest = bear_memory.read(db, code, owner)
                    if latest.get("_state") == mood.get("_state"):
                        latest["_state"]["played"] = True
                        bear_memory.save(db, code, owner, latest)
                db.execute("INSERT INTO msg(room,who,body) VALUES(?,?,?)", (code,actor,result["reply"]))
        return True


def run(reply, process=process_one):
    while True:
        try:
            if process(reply):
                continue
        except (sqlite3.Error, OSError, ValueError):
            pass
        time.sleep(0.5)

