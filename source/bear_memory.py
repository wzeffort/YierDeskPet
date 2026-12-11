"""Scoped memories, gentle follow-ups and short-lived conversational moods."""
from datetime import date, datetime, timedelta, timezone
import time
import json
import re

ACTORS = ("一二", "布布")
BUILTINS = {"一二": "一二", "布布": "布布", "one two 宝": "一二", "万兔宝": "一二", "一二宝": "一二",
            "nono 哥": "布布", "布妞": "布布", "布布哥": "布布", "臭布布": "布布", "老抽色": "布布", "所有人": "所有人", "房主": "房主", "好友": "好友"}
NAME = r"[A-Za-z0-9_\u4e00-\u9fff-]{1,16}?(?: +[a-zA-Z0-9]{1,10})?"
TEACH = re.compile(
    r"^(?:请记住|记住|记好了)?[，,：: ]*(?:我)?(?:以后|今后|从现在起|往后)(?:我)?(?:就)?"
    r"(?:叫|喊|称呼)(你|我)[做作]?\s*[「“‘\"]?(" + NAME + r")[」”’\"]?"
    r"(?:的时候|时|吧|啦|哦|就好|就行)?(?:[，, ]*(?:就是|都是|是在)(?:在)?(?:叫|喊)你)?[。！!~～ ]*$")
REMEMBER = re.compile(r"^(?:请|你要|你可要|帮我)?(?:记住|记得|记一下|别忘了|说好了|我们约好|答应我)[，,：: ]*(.{1,100})$")


def normalize(name):
    return re.sub(r"\s+", "", name).casefold()


def route(text, memory, default):
    names = dict(BUILTINS)
    for actor in ACTORS:
        alias = memory.get(actor, {}).get("alias")
        if alias:
            names[alias] = actor
    choices = sorted(names, key=len, reverse=True)
    pattern = "|".join(re.escape(n).replace(r"\ ", r"\s*") for n in choices)
    lookup = {normalize(k): v for k, v in names.items()}
    mentions = re.compile(r"[@＠](" + pattern + r")(?![a-zA-Z0-9_])", re.I)
    targets = list(dict.fromkeys(lookup[normalize(m)] for m in mentions.findall(text)))
    body = mentions.sub("", text).strip(" ，,：:")
    if not targets:
        match = re.match(r"^(" + pattern + r")(?=$|[\s，,！!？?。:：~～、]|在吗|在不在|你好|早安|晚安|快来|呀|啊)", body, re.I)
        if match and lookup[normalize(match[1])] in ACTORS:
            targets = [lookup[normalize(match[1])]]
            body = body[match.end():].lstrip(" ，,：:、")
    teaching = TEACH.fullmatch(body)
    if not targets and teaching and teaching[1] == "你":
        known = {"onetwo": "一二", "nono": "布布"}.get(normalize(teaching[2]))
        if known:
            targets = [known]
    actors = default if not targets or "所有人" in targets else [n for n in targets if n in ACTORS]
    if len(actors) == 1 and teaching:
        actor, name = actors[0], teaching[2]
        if teaching[1] == "我":
            memory.setdefault(actor, {})["nickname"] = name
        elif lookup.get(normalize(name), actor) == actor:
            memory.setdefault(actor, {})["alias"] = name
    elif body.rstrip("。！! ") in ("忘记我们的约定", "清空记忆", "忘记我的称呼", "忘记你的昵称"):
        if body.rstrip("。！! ") == "清空记忆":
            memory.pop("_profile", None)
            memory.pop("_state", None)
        for actor in actors:
            if "我的称呼" in body:
                memory.get(actor, {}).pop("nickname", None)
            elif "你的昵称" in body:
                memory.get(actor, {}).pop("alias", None)
            else:
                memory.pop(actor, None)
    return actors, body


def remember_reply(memory, actor, body, reply):
    if not REMEMBER.fullmatch(body) or TEACH.fullmatch(body) or body.endswith(("？", "?")):
        return
    notes = memory.setdefault(actor, {}).setdefault("notes", [])
    notes[:] = [item for item in notes if item[0] != body][-4:]
    notes.append([body, reply[:120]])


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS bear_memory(
        room TEXT, owner TEXT, data TEXT NOT NULL, PRIMARY KEY(room,owner))""")


def read(db, room, owner):
    row = db.execute("SELECT data FROM bear_memory WHERE room=? AND owner=?", (room, owner)).fetchone()
    return json.loads(row[0]) if row else {}


def save(db, room, owner, memory):
    if memory:
        db.execute("INSERT OR REPLACE INTO bear_memory VALUES(?,?,?)",
                   (room, owner, json.dumps(memory, ensure_ascii=False)))
    else:
        db.execute("DELETE FROM bear_memory WHERE room=? AND owner=?", (room, owner))


def today():
    return datetime.now(timezone(timedelta(hours=8))).date()


def calendar_day(text, now):
    match = re.search(r"(\d{1,2})月(\d{1,2})[日号]", text)
    if match:
        try:
            return date(2000, int(match[1]), int(match[2])).strftime("%m-%d")
        except ValueError:
            return None
    if "明天" in text:
        return (now + timedelta(days=1)).isoformat()
    if "今天" in text:
        return now.isoformat()
    weekday = re.search(r"(下)?(?:周|星期)([一二三四五六日天])", text)
    if weekday:
        index = "一二三四五六日".index(weekday[2].replace("天", "日"))
        delta = index - now.weekday()
        return (now + timedelta(days=delta + 7 if weekday[1] else delta % 7)).isoformat()


def learn(memory, actors, body, now=None):
    if not actors or body.startswith(("忘记", "清空记忆")):
        return
    now = now or today()
    state = memory.setdefault("_state", {})
    stamp = time.time()
    last = state.get("last", 0)
    solo = actors[0] if len(actors) == 1 else ""
    streak = state.get("count", 0) if state.get("solo") == solo and stamp-last < 900 else 0
    mood = state.get("mood", "") if state.get("expires", 0) > stamp else ""
    if re.search("心情不好|不开心|难过|好累|委屈|想哭", body):
        mood = "心疼，先温柔陪伴，少讲道理"
        if re.search("我.{0,4}(心情不好|不开心|难过|想哭)", body) and not body.endswith(("?", "？")):
            state["care"] = (now + timedelta(days=1)).isoformat()
    elif re.search("好多了|没事了|开心|太棒|好耶|喜欢你", body):
        state.pop("care", None)
        mood = "开心，想分享这份好心情"
    elif re.search("抱抱|贴贴|和好|摸摸|不生气", body):
        mood = "被哄好了，主动和对方贴贴"
    elif re.search("闹别扭|拌嘴|不理你", body):
        mood = "有点委屈，轻轻撒娇，给对方一个和好的台阶"
    elif last and stamp-last > 86400:
        mood = "久别重逢，有点想念，开心迎接"
    elif solo and streak == 2 and not mood:
        mood = "另一只熊也想加入，可以轻轻逗它一句，别责怪玩家"
    elif solo != state.get("solo") and mood.startswith("另一只熊"):
        mood = ""
    if mood != state.get("mood"):
        state.update(mood=mood, expires=stamp+900, played=False)
    state.update(last=stamp, solo=solo, count=streak+1)
    if body.endswith(("？", "?")):
        return
    preference = re.fullmatch(r"我(最喜欢|特别喜欢|喜欢|不喜欢|讨厌)([^，。？！,!?\n]{1,20})[。！!]*", body)
    day = calendar_day(body, now)
    profile = memory.setdefault("_profile", {})
    if preference and preference[2] not in ("你", "你们") and not body.rstrip("。！!").endswith(("吗", "呢", "嘛")):
        field = "不喜欢" if preference[1] in ("不喜欢", "讨厌") else "喜欢"
        for other in ("喜欢", "不喜欢"):
            if profile.get(other) == preference[2]:
                profile.pop(other)
        profile[field] = preference[2]
    if day and len(day) == 5:
        if "我的生日" in body or "我生日" in body or "是我生日" in body:
            profile["生日"] = day
        elif "纪念日" in body:
            profile["纪念日"] = day
    if day and (REMEMBER.fullmatch(body) or "提醒我" in body) and len(body) <= 100 and "生日" not in body and "纪念日" not in body:
        if len(day) == 5:
            for year in range(now.year, now.year + 5):
                try:
                    due = date.fromisoformat(f"{year}-{day}")
                except ValueError:
                    continue
                if due >= now:
                    day = due.isoformat()
                    break
        hour = re.search(r"(上午|下午|晚上|早上|中午)?(\d{1,2})[点:：](半|\d{1,2})?", body)
        clock = ""
        if hour:
            h = int(hour[2])
            minute = 30 if hour[3] == "半" else int(hour[3] or 0)
            if hour[1] in ("下午", "晚上", "中午") and h < 12:
                h += 12
            if h < 24 and minute < 60:
                clock = f"{h:02}:{minute:02} "
        profile["提醒"] = day + " " + clock + body
        state.get("greeted", {}).pop("提醒", None)


def context(memory, actor):
    data = dict(memory.get(actor, {}))
    state = memory.get("_state", {})
    if state.get("expires", 0) > time.time() and state.get("mood"):
        data["心情"] = state["mood"]
    if memory.get("_profile"):
        data["玩家资料"] = memory["_profile"]
    return data


def duet_topic(memory):
    state = memory.get("_state", {})
    if state.get("expires", 0) <= time.time() or state.get("played"):
        return ""
    mood = state.get("mood", "")
    if mood.startswith("另一只熊"):
        other = "布布" if state.get("solo") == "一二" else "一二"
        return other + "有点吃醋，想撒娇求关注，另一只熊温柔地哄哄它。"
    if mood.startswith("有点委屈"):
        return "你俩刚闹了点小别扭，一只悄悄伸出小爪，另一只握住它和好。"
    return ""


def reminder(memory, moment=None):
    moment = moment or datetime.now(timezone(timedelta(hours=8)))
    now = moment.date()
    state = memory.get("_state", {})
    profile = memory.get("_profile", {})
    already = state.get("greeted", {})
    def due(key):
        return already.get(key) != now.isoformat()
    if due("生日") and profile.get("生日") == now.strftime("%m-%d"):
        key = "生日"
        line = "一二：生日快乐呀！第一块蛋糕给你，愿望偷偷许就好～"
    elif due("纪念日") and profile.get("纪念日") == now.strftime("%m-%d"):
        key = "纪念日"
        line = "布布：今天是纪念日，来，咱们一起拍张合照吧。"
    elif due("care") and state.get("care") == now.isoformat():
        key = "care"
        line = "布布：昨天听你说有点难过，今天好些了吗？我在呢。"
    elif due("提醒") and profile.get("提醒", "").startswith(now.isoformat()):
        key = "提醒"
        detail = profile["提醒"][11:]
        if re.match(r"\d\d:\d\d ", detail):
            if moment.strftime("%H:%M") < detail[:5]:
                return
            detail = detail[6:]
        detail = re.sub(r"^(?:请)?(?:记住|提醒我|别忘了)[，, ]*", "", detail).replace("明天", "今天")
        line = "一二：到约好的日子啦～" + detail
    else:
        return
    memory.setdefault("_state", {}).setdefault("greeted", {})[key] = now.isoformat()
    return line


def entries(memory):
    rows = []
    for actor in ACTORS:
        info = memory.get(actor, {})
        for key, label in (("alias", "你叫它"), ("nickname", "它叫你")):
            if info.get(key):
                rows.append([actor, key, actor + " · " + label, info[key]])
        for index, (line, answer) in enumerate(info.get("notes", [])):
            rows.append([actor, str(index), actor + "当时说“" + answer + "”", line])
    for key, value in memory.get("_profile", {}).items():
        rows.append(["_profile", key, key, value])
    if memory.get("_state", {}).get("care"):
        rows.append(["_state", "care", "关心回访", memory["_state"]["care"]])
    return rows


def change(memory, row, value):
    if row not in entries(memory) or not isinstance(value, str) or len(value) > 120:
        return False
    actor, key, _, _ = row
    value = value.strip()
    if value:
        if key in ("alias", "nickname") and not re.fullmatch(NAME, value):
            return False
        if key == "alias":
            reserved = list(BUILTINS) + [memory.get(a, {}).get("alias","") for a in ACTORS if a != actor]
            if normalize(value) in {normalize(n) for n in reserved}:
                return False
        try:
            if key in ("生日", "纪念日"):
                date.fromisoformat("2000-" + value)
            if key in ("提醒", "care"):
                date.fromisoformat(value.split(" ")[0])
        except ValueError:
            return False
    if key.isdigit():
        notes = memory[actor]["notes"]
        if value:
            notes[int(key)][0] = value
        else:
            notes.pop(int(key))
    elif value:
        memory[actor][key] = value
    else:
        memory[actor].pop(key, None)
    return True
