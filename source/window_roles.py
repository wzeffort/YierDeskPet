"""Selection shared by the relay and the personal-key client."""
import random
import re

import bear_memory


def choose_actor(history, proactive=False):
    actors = ("一二", "布布")
    recent = [who for who, _ in history if who in actors]
    other = next((actor for actor in actors if recent and actor != recent[-1]), None)
    default = other or random.choice(actors)
    if proactive:
        return default
    text = history[-1][1].strip()
    names, _ = bear_memory.route(text, {}, [default])
    if not re.search(r"[@＠]", text):
        for actor in actors:
            if text.startswith(actor):
                return actor
    return names[0] if names else default
