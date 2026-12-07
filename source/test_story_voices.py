import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from stories import *
from pet_audio import *
from PyQt5.QtWidgets import QApplication,QWidget
app=QApplication([]);parent=QWidget();a=PetAudio(parent)
assert len(MOODS)==len(STORIES)-len(COMFORT)
for i,row in enumerate(MOODS):
 assert len(row)==len(STORIES[i])
 deck=StoryDeck([i])
 for mood in row:
  _,line=deck.next()
  actor='yier' if line.startswith('一二') else 'bubu'
  seq=[a.story_take(line,mood) for _ in range(8)]
  assert len(set(seq))>=4 and all(x!=y for x,y in zip(seq,seq[1:]))
  assert all(x.startswith(actor+'-') and (SOUNDS/(x+'.wav')).is_file() for x in seq)
assert set(CODA_MOODS)==set(STORY_CODAS)
assert not hasattr(a,'player')
assert yier_phrase("哒"*18, "常") == yier_original()
assert not yier_phrase("……", "柔")
for n in range(1,45):
 for mood in "常柔欢屈娇":
  assert .14*n < len(yier_phrase("哒"*n,mood))/48000 < .41*n
for actor in ('yier','bubu'):
 for mood in '常柔欢屈娇':
  for i in range(8):
   assert len(unit(actor,mood,i))>5000
   assert len(unit('yier',mood,i)) == len(unit('bubu',mood,i))
  assert len(list(syllables(actor,mood,'布布，抱抱我！')))==5
  assert not list(syllables(actor,mood,'……'))
