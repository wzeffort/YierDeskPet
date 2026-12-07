"""Index independently compressed files in the exact ZIP served by Caddy."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import zipfile


def build_index(archive, output):
    files = []
    with archive.open("rb") as raw, zipfile.ZipFile(archive) as zipped:
        for entry in zipped.infolist():
            if entry.is_dir():
                continue
            if entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                raise ValueError(f"Unsupported ZIP method: {entry.filename}")
            raw.seek(entry.header_offset)
            header = raw.read(30)
            if header[:4] != b"PK\x03\x04":
                raise ValueError("Invalid ZIP local header")
            name_size, extra_size = struct.unpack_from("<HH", header, 26)
            files.append(dict(path=entry.filename, offset=raw.tell() + name_size + extra_size,
                              packed=entry.compress_size, size=entry.file_size, method=entry.compress_type,
                              hash=hashlib.sha256(zipped.read(entry)).hexdigest()))
    with archive.open("rb") as raw:
        archive_hash = hashlib.file_digest(raw, "sha256").hexdigest()
    output.write_bytes(json.dumps(dict(archive=archive_hash, files=files), ensure_ascii=False,
                                  separators=(",", ":")).encode("utf-8"))


if __name__ == "__main__":
    build_index(Path(sys.argv[1]), Path(sys.argv[2]))

