"""Loopback-only F5-TTS synthesis with the upstream Box2Audio presets."""
import ast
import hashlib
import json
from collections import OrderedDict
import re
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from f5_tts.api import F5TTS

CACHE = Path("/var/lib/deskpet-voice")
ROLES = {"一二": "yier", "布布": "bubu"}
manual = OrderedDict()
background = OrderedDict()
running = None
failed = {}
lock = threading.Condition()


def count_success(kind):
    # A local datagram cannot block the AI or speech worker on a network call.
    import socket
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.sendto(kind, ('127.0.0.1', 18274))
    except OSError:
        pass


def schedule(key, role, line, prepare):
    # Caller holds the condition. Promote a queued preview on an explicit click.
    if key == running or key in manual or (prepare and key in background):
        return True
    target = background if prepare else manual
    if len(target) >= 3:
        return False
    background.pop(key, None)
    target[key] = (role, line)
    lock.notify()
    return True


def worker():
    global running
    torch.set_num_threads(1)
    mapping = next(node.value for node in ast.parse(
        Path("preset_source.py").read_text()).body if isinstance(node, ast.Assign)
        and getattr(node.targets[0], "id", "") == "PRESET_VOICES")
    presets = {key.value: ast.literal_eval(value.elts[1])
               for key, value in zip(mapping.keys, mapping.values)}
    model = F5TTS(ckpt_file="models/model.safetensors", vocoder_local_path="models", device="cpu")
    if "amx_bf16" in Path("/proc/cpuinfo").read_text():
        transformer = model.ema_model.transformer
        # Autocast uses BF16 for these projections at every solver step.
        # Keep the converted weights resident across requests.
        for layer in transformer.modules():
            if isinstance(layer, torch.nn.Linear):
                layer.to(dtype=torch.bfloat16)
        forward = transformer.forward

        def predict(*args, **kwargs):
            with torch.autocast("cpu", dtype=torch.bfloat16):
                return forward(*args, **kwargs).float()

        transformer.forward = predict
    while True:
        with lock:
            lock.wait_for(lambda: manual or background)
            key, (role, text) = (manual or background).popitem(last=False)
            running = key
        tmp = CACHE / (key + ".tmp")
        try:
            chunks = re.findall(r".{1,40}(?:[。！？；，、]|$)|.{1,40}", text.replace("\n", " "))
            with sf.SoundFile(tmp, "w", samplerate=24000, channels=1, format="WAV") as out:
                for part in chunks:
                    if part[-1] not in "。！？；，、.!?…":
                        part += "。"
                    # F5 already lengthens very short utterances internally.
                    speed = 1.0 if len(part.encode("utf-8")) < 10 else 0.72
                    samples, rate, _ = model.infer("refs/" + role + ".wav", presets[role],
                        part, speed=speed, nfe_step=12, progress=None, show_info=lambda *_: None)
                    if rate != out.samplerate or not len(samples) or not np.isfinite(samples).all():
                        raise ValueError("invalid audio")
                    out.write(samples)
            with lock:
                tmp.replace(CACHE / (key + ".wav"))
                count_success(b"voice")
                total = 0
                for file in sorted(CACHE.glob("*.wav"), key=lambda p: p.stat().st_mtime, reverse=True):
                    total += file.stat().st_size
                    if total > 100 * 1024**2:
                        file.unlink()
        except Exception:
            traceback.print_exc()
            tmp.unlink(missing_ok=True)
            with lock:
                failed[key] = time.monotonic() + 60
        finally:
            with lock:
                running = None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        if self.path != "/speak":
            return self.send_error(404)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 1 <= size <= 10000:
                raise ValueError
            data = json.loads(self.rfile.read(size))
            role, line = ROLES[data["actor"]], data["text"]
            if not isinstance(line, str) or not 1 <= len(line.strip()) <= 400:
                raise ValueError
        except (KeyError, ValueError, TypeError):
            return self.send_error(400)
        key = hashlib.sha256(("v2|" + role + "|" + line).encode()).hexdigest()
        file = CACHE / (key + ".wav")
        with lock:
            status, body = 202, b'{"state":"pending"}'
            if file.exists():
                file.touch()
                status, body = 200, file.read_bytes()
            elif failed.get(key, 0) > time.monotonic():
                status, body = 503, b'{"error":"synthesis"}'
            else:
                for expired in [k for k, end in failed.items() if end <= time.monotonic()]:
                    del failed[expired]
                if not schedule(key, role, line, data.get("prepare") is True):
                    status, body = 429, b'{"error":"busy"}'
        self.send_response(status)
        self.send_header("Content-Type", "audio/wav" if status == 200 else "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    http = ThreadingHTTPServer(("127.0.0.1", 18272), Handler)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    worker()
