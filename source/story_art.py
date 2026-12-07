"""在用户选择后，从原始公开来源安装个人配图；发行包只带索引。"""
import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen
from uuid import uuid4
from extra_art import MEDIA_URLS
from stories import ART_HASHES, REVISION

ART_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "YierDeskPet" / "故事配图" / REVISION


_REFERENCE_DIR = Path(__file__).resolve().parent / "reference_art"
BUNDLED_PICTURES = {"bubu-sweep.png": _REFERENCE_DIR / "sweep.png",
                    "yier-game.gif": _REFERENCE_DIR / "gamepad.png"}


def picture_path(name):
    if name in ART_HASHES:
        path = ART_DIR / name
        if path.is_file():
            return path
    return BUNDLED_PICTURES.get(name)


def save_picture(name, data):
    if hashlib.sha256(data).hexdigest() != ART_HASHES[name]:
        raise ValueError("图片校验失败：" + name)
    ART_DIR.mkdir(parents=True, exist_ok=True)
    out = ART_DIR / name
    temp = out.with_name(out.name + "." + uuid4().hex)
    try:
        temp.write_bytes(data)
        os.replace(temp, out)
    finally:
        temp.unlink(missing_ok=True)


def install_pictures():
    def fetch(name):
        if (ART_DIR / name).is_file():
            return
        actor = name.split("-")[0]
        url = MEDIA_URLS.get(name) or f"https://raw.githubusercontent.com/Away6v/oneno-pet/{REVISION}/public/assets/{actor}/{name}"
        with urlopen(Request(url, headers={"User-Agent": "YierDeskPet"}), timeout=30) as response:
            save_picture(name, response.read(8 * 1024 * 1024))
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(fetch, ART_HASHES))
