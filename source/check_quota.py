from pathlib import Path
from tempfile import TemporaryDirectory
import group_chat, private_quota
with TemporaryDirectory() as tmp:
    group_chat.DATA = Path(tmp)
    anon = group_chat.private_headers("")
    device = anon["X-Pet-Device"]
    assert anon == group_chat.private_headers("")
    assert "Authorization" not in anon
    assert "X-Pet-Device" not in group_chat.private_headers("test-only")
    db = str(Path(tmp)/"temp.sqlite")
    for i in range(6):
        assert private_quota.reserve(db,device,"127.0.0.1",None,1000) is None
    assert private_quota.reserve(db,device,"127.0.0.1",None,1000) == "minute"
    assert private_quota.reserve(db,device,"127.0.0.1",None,1100) is None
print("Device and quota checks passed")
