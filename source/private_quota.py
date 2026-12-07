import hashlib
import ipaddress
import re
import sqlite3
import time
from contextlib import closing


def reserve(path, device, peer, forwarded, now=None):
    if not re.fullmatch("[0-9a-f]{32}", device):
        return "device"
    address = ipaddress.ip_address(peer)
    if address.is_loopback and forwarded:
        address = ipaddress.ip_address(forwarded.split(",")[-1].strip())
    if address.version == 6:
        address = ipaddress.ip_network((address, 64), strict=False).network_address
    now = int(time.time() if now is None else now)
    day = (now + 28800) // 86400
    with closing(sqlite3.connect(path, timeout=2)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS usage_counts (k TEXT PRIMARY KEY, n INTEGER, expires INTEGER)")
        db.execute("DELETE FROM usage_counts WHERE expires <= ?", (now,))
        for scope, value, minute, daily in [
            ("device", device, 30, 500), ("network", str(address), 75, 2000), ("total", "*", 75, 7500)
        ]:
            key = scope + hashlib.sha256(value.encode()).hexdigest()
            for suffix, limit, expiry in [("minute", minute, (now//60+1)*60),
                                          ("day", daily, (day+1)*86400-28800)]:
                result = db.execute("""INSERT INTO usage_counts VALUES (?,1,?)
                    ON CONFLICT(k) DO UPDATE SET n=n+1 WHERE n < ?""",
                    (key+suffix, expiry, limit))
                if not result.rowcount:
                    db.rollback()
                    return suffix
    return None
