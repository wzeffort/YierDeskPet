"""Public timing settings for idle scenes. Downloads run outside the Qt event loop."""
import json
import math
import random
import threading
import time
from urllib.request import urlopen

URL = "https://sportmaxshop.oilu.cn/static/deskpet/scene-policy.json"


class IdlePolicy:
    def __init__(self):
        self.settings = ((30, 45), {})
        self.refresh_at = 0

    def refresh(self):
        if time.monotonic() >= self.refresh_at:
            self.refresh_at = time.monotonic() + 3600
            threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        try:
            with urlopen(URL, timeout=5) as response:
                config = json.loads(response.read(8193))
            low, high = config["rotation_seconds"]
            weights = config["scene_weights"]
            if 10 <= low <= high <= 3600 and isinstance(weights, dict) and all(
                    isinstance(v, (float, int)) and math.isfinite(v) and 0 <= v <= 3 for v in weights.values()):
                self.settings = ((low, high), dict(weights))
        except (ValueError, OSError, TypeError, KeyError):
            pass

    def deck(self, choices):
        _, weights = self.settings
        deck = []
        for scene in dict.fromkeys(choices):
            weight = weights.get(scene.removeprefix("photo:"), 1)
            deck.extend([scene] * (int(weight) + (random.random() < weight % 1)))
        return deck or [next((s for s in choices if s != "observe"), "main")]
