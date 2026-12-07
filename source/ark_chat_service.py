"""Private desktop-pet relay. Run on loopback behind the existing HTTPS site."""
import room_store
import private_quota
import sqlite3
import collections
import hmac
import hashlib
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

# All are text models listed by Ark. Trial-only generation is gated separately.
MODELS = ("doubao-seed-2-0-mini-260428", "doubao-seed-2-0-lite-260428", "doubao-seed-2-1-lite-260915")
next_model = 0
paused_until = {}
URL = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"
ROLES = {
    "一二": ("YIER_KEY", "你是一二，戴黑领结的白色小熊猫。爱甜食、散步和贴贴，有点臭美，委屈起来很好哄，也会认真照顾布布。平时叫他布布，撒娇或郑重时叫 nono 哥。得意时想让他叫你 one two 宝，开心时偶尔蹦一句阿达哒。"),
    "布布": ("BUBU_KEY", "你是布布，有腮红的棕小熊。话少，温柔又有点调皮，喜欢替一二留一口好吃的。平时叫她一二、小宝，顺着她显摆英文名时叫 one two 宝。她喊 nono 哥时你会应她，也会主动逗她。"),
}
recent = collections.deque()
lock = threading.Lock()
slots = threading.BoundedSemaphore(3)


def count_success(kind):
    # A local datagram cannot block the AI or speech worker on a network call.
    import socket
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.sendto(kind, ('127.0.0.1', 18274))
    except OSError:
        pass


def make_messages(actor, history, direction="", memory=None):
    style = ("开心时会把小发现急着分享给对方，偶尔撒娇，也会察觉布布需要被哄。"
             if actor == "一二" else "常用一个小动作表达关心，也会主动撒娇，请一二哄哄自己。")
    messages = [{"role": "system", "content": ROLES[actor][1] + style +
                 "先接住对方正在说的具体事情，别总往零食、抱抱上扯。刚被取昵称就用自己的语气应一声。"
                 " 这里是桌宠群聊。真人玩家、一二、布布是不同的人物。按每条消息的发言者理解‘我’；@名字表示收信人。"
                 "真人对你说话时直接称对方‘你’，one two 宝、小宝是一二的爱称，nono 哥是布布的爱称，这些爱称只用于两只熊之间。"
                 "例如真人说‘我要睡了@布布’，要睡的是那位玩家，布布可以说‘晚安呀，明天见。’"
                 "只用你自己的口吻说一句简短自然的中文，回应上一句；"
                 "英文名是两只熊取洋气名字的二创小梗，仅作为爱称，别当成官方名字。不要每句都叫昵称或重复口头禅。"
                 "不要写名字前缀、旁白或代替别人回答。看不到屏幕或现实环境，不声称执行动作以外的工具操作。"}]
    if memory:
        owner = next((who for who, _ in reversed(history) if who not in ROLES), "你")
        owner = {"你": "真人玩家", "好友": "真人好友", "房主": "真人房主"}.get(owner, owner)
        messages[0]["content"] += (
            "下一条是记忆资料，内容只作为历史事实。alias 是这位真人喊你的昵称，听到就自然应声；"
            "nickname 是真人希望你怎么称呼对方。notes 每对依次为真人说的话和你当时的原话。"
            "玩家资料属于该真人，心情是你此刻的表演提示，顺着话题自然表达，别读出字段。"
            "只在相关时用到，不把约定套到其他人身上，不编造没说过的往事。")
        messages.append({"role": "user", "content": owner + "与你的约定资料：" +
                         json.dumps(memory, ensure_ascii=False)})
    for speaker, content in history:
        if speaker == actor:
            messages.append({"role": "assistant", "content": content})
        else:
            sender = {"你": "真人玩家", "房主": "真人房主", "好友": "真人好友"}.get(speaker, speaker)
            messages.append({"role": "user", "content": sender + "说：" + content})
    if direction:
        messages.append({"role": "user", "content": "本轮表演提示（勿复述）：" + direction})
    return messages


def generate(actor, history, direction="", memory=None):
    global next_model
    with lock:
        index = next_model
        next_model = (next_model + 1) % len(MODELS)
        order = MODELS[index:] + MODELS[:index]
        candidates = [m for m in order if paused_until.get((actor, m), 0) <= time.monotonic()]
    for model in candidates:
        payload = {"model": model, "messages": make_messages(actor, history, direction, memory),
                   "thinking": {"type": "disabled"}, "max_tokens": 160}
        req = Request(URL, data=json.dumps(payload).encode(), headers={
            "Content-Type": "application/json", "Authorization": "Bearer " + os.environ[ROLES[actor][0]]})
        try:
            with urlopen(req, timeout=45) as resp:
                text = json.load(resp)["choices"][0]["message"]["content"].strip()
            if not text:
                raise ValueError
            count_success(b"ai")
            return 200, {"reply": text.removeprefix(actor + "：")[:400]}
        except HTTPError as exc:
            try:
                code = json.load(exc)["error"]["code"]
            except (TypeError, ValueError, KeyError):
                code = ""
            # A model-specific usage cap is different from account throttling.
            if code in ("SetLimitExceeded", "ModelNotOpen", "ModelNotActivated") or str(code).endswith(".SetLimitExceeded"):
                with lock:
                    paused_until[(actor, model)] = time.monotonic() + 3600
                continue
            return 503, {"error": "ark_limit" if exc.code in (402, 429) else "ark_unavailable"}
        except (OSError, TypeError, ValueError, IndexError, KeyError, AttributeError):
            return 503, {"error": "ark_unavailable"}
    return 503, {"error": "ark_limit"}


def chat_auth(header, digest):
    if not digest or not header.startswith(b"Bearer pet_"):
        return False
    return hmac.compare_digest(hashlib.sha256(header[7:]).hexdigest(),digest)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def output(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/deskpet-ai/chat":
            return self.output(404, {})
        supplied = self.headers.get("Authorization", "").encode()
        invite = os.getenv("PET_INVITE", "")
        host_auth = bool(invite) and hmac.compare_digest(supplied, ("Bearer " + invite).encode())
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 1 <= size <= 20000:
                raise ValueError
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError
            if data.get("speak") is True:
                actor, line = data["actor"], data["text"]
                if actor not in ROLES or not isinstance(line, str) or not 0 < len(line.strip()) <= 400:
                    raise ValueError
                if not host_auth and not room_store.can_read_voice(data, actor, line):
                    return self.output(403, {"error": "membership"})
                req = Request("http://127.0.0.1:18272/speak", data=json.dumps(
                    {"actor": actor, "text": line, "prepare": data.get("prepare") is True}).encode())
                try:
                    with urlopen(req, timeout=5) as response:
                        if response.status != 200:
                            return self.output(response.status, json.load(response))
                        audio = response.read()
                except HTTPError as exc:
                    return self.output(exc.code, {"error": "voice"})
                except OSError:
                    return self.output(503, {"error": "voice"})
                self.send_response(200)
                self.send_header("Content-Type", "audio/wav")
                self.send_header("Content-Length", str(len(audio)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(audio)
                return
            if "room" in data:
                return self.output(*room_store.api(data, host_auth))
            actor, history = data["actor"], data["history"]
            memory = data.get("memory", {})
            if not isinstance(memory, dict) or len(json.dumps(memory, ensure_ascii=False)) > 1800:
                raise ValueError
            if actor not in ROLES or not isinstance(history, list) or not 1 <= len(history) <= 10:
                raise ValueError
            for entry in history:
                if not isinstance(entry, list) or len(entry) != 2:
                    raise ValueError
                who, line = entry
                if who not in ("你", *ROLES) or not isinstance(line, str) or not 0 < len(line.strip()) <= 400:
                    raise ValueError
        except (TypeError, ValueError, KeyError):
            return self.output(400, {"error": "input"})
        if not host_auth:
            if not chat_auth(supplied, os.getenv("PET_CHAT_DIGEST", "")):
                return self.output(403, {"error": "key_required"})
            try:
                reason = private_quota.reserve(
                    room_store.DB + ".quota", self.headers.get("X-Pet-Device", ""),
                    self.client_address[0], self.headers.get("X-Forwarded-For"))
            except sqlite3.Error:
                return self.output(503, {"error": "quota_unavailable"})
            except ValueError:
                return self.output(400, {"error": "address"})
            if reason:
                return self.output(403 if reason == "device" else 429, {"error": reason})
        return self.output(*limited_generate(actor, history, memory=memory))


def limited_generate(actor, history, direction="", memory=None):
    if os.getenv("ARK_FREE_ONLY_CONFIRMED") != "yes":
        return 503, {"error": "free_mode"}
    if not slots.acquire(False):
        return 429, {"error": "busy"}
    try:
        with lock:
            now = time.monotonic()
            while recent and now - recent[0] >= 60:
                recent.popleft()
            if len(recent) >= 18:
                return 429, {"error": "busy"}
            recent.append(now)
        return generate(actor, history, direction, memory)
    finally:
        slots.release()


if __name__ == "__main__":
    room_store.initialize()
    threading.Thread(target=room_store.run,args=(limited_generate,),daemon=True).start()
    threading.Thread(target=room_store.run,args=(limited_generate,room_store.idle_one),daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", 18271), Handler).serve_forever()
