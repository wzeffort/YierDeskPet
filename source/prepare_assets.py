"""Extract only runtime art/audio from the checksum-pinned public baseline."""
from pathlib import Path
import hashlib
import sys
import urllib.request
import zipfile

root = Path(__file__).resolve().parent
archive = Path(sys.argv[1]) if len(sys.argv)>1 else root/'baseline.zip'
if not archive.exists():
    urllib.request.urlretrieve("https://sportmaxshop.oilu.cn/static/deskpet/v56.zip", archive)
if hashlib.sha256(archive.read_bytes()).hexdigest() != "b4414b60d6a60016f682c87154827cde0633975330ca9a08f485613047caf4b0":
    raise RuntimeError("Unexpected baseline archive. Download v56 again.")
with zipfile.ZipFile(archive) as z:
    for info in z.infolist():
        path = Path(info.filename)
        if info.is_dir() or path.parts[:2] not in (('_internal','assets'),('_internal','sounds'),('_internal','reference_art')):
            continue
        dest = root.joinpath(*path.parts[1:]).resolve()
        if not dest.is_relative_to(root):
            raise ValueError(info.filename)
        dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists():
            dest.write_bytes(z.read(info))
