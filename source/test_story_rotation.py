from pathlib import Path
import random,tempfile
from stories import StoryDeck,StoryHistory,STORIES,DUET_IDS,BUBU_FIRST_IDS

def run():
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/'history.json'
        for name,pool in [('idle',tuple(range(len(STORIES)))),('duet',DUET_IDS)]:
            previous=None
            for cycle in range(4):
                played=[]
                for turn in range(len(pool)):
                    # Reopen the store and deck before every episode.
                    deck=StoryDeck(pool,history=StoryHistory(path),name=name)
                    deck.next()
                    assert deck.current!=previous
                    previous=deck.current
                    played.append(previous)
                    for beat in (2,3,4):
                        deck.next()
                        assert (deck.current,deck.beat)==(previous,beat)
                assert len(played)==len(set(played))==len(pool)
        print('4 complete 74-story idle cycles and 4 complete 37-story duet cycles passed across restarts')
if __name__=='__main__':
    run()
