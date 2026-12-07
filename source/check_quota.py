from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import os
import sqlite3

import group_chat
import private_quota
import ark_chat_service as relay


with TemporaryDirectory() as tmp:
    group_chat.DATA = Path(tmp)
    anon = group_chat.private_headers("")
    device = anon["X-Pet-Device"]
    assert anon == group_chat.private_headers("")
    assert "Authorization" not in anon
    assert "X-Pet-Device" not in group_chat.private_headers("test-only")
    db = str(Path(tmp)/"temp.sqlite")
    for i in range(30):
        assert private_quota.reserve(db,device,"127.0.0.1",None,1000) is None
    assert private_quota.reserve(db,device,"127.0.0.1",None,1000) == "minute"
    assert private_quota.reserve(db,device,"127.0.0.1",None,1020) is None

    # Isolate each ceiling without generating thousands of real requests.
    for scope, minute, daily in [('device',30,500),('network',75,2000),('total',75,7500)]:
        for window, limit, reset in [('minute',minute,1020),('day',daily,57600)]:
            db = str(Path(tmp)/(scope+window+'.db'))
            def reserve(n, now):
                addr = '192.0.2.'+str(n if scope=='total' else 1)
                return private_quota.reserve(db,device if scope=='device' else f'{n:032x}',
                                             '127.0.0.1',addr,now)
            assert reserve(1,1000) is None
            with closing(sqlite3.connect(db)) as conn, conn:
                assert conn.execute('UPDATE usage_counts SET n=? WHERE k LIKE ?',
                                    (limit-1,scope+'%'+window)).rowcount == 1
            assert reserve(2,1001) is None
            assert reserve(3,1002) == window
            assert reserve(3,reset) is None

with patch.dict(os.environ,ARK_FREE_ONLY_CONFIRMED='yes'), \
     patch.object(relay,'generate',return_value=(200,{})), \
     patch.object(relay.time,'monotonic',return_value=1000) as clock:
    for _ in range(90):
        assert relay.limited_generate('一二',[])[0]==200
    assert relay.limited_generate('一二',[])[0]==429
    clock.return_value=1060
    assert relay.limited_generate('一二',[])[0]==200
print("Device, network, overall, daily reset and shared relay checks passed")
