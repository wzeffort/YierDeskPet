import wave,math,array
from pathlib import Path
root=Path(__file__).resolve().parent / 'sounds'
for actor in ['bubu','yier']:
 for mood,indices,rate,bend in [('柔',[1,3,6,2,0],.91,-.08),('欢',[4,5,7,0,2],1.065,.075),('娇',[6,1,3,4,5],.975,.12),('屈',[0,2,5,7,1],.935,-.11),('常',[2,4,5,7,0],1,0)]:
  for j,index in enumerate(indices):
   src=f'bear-{index}'
   if actor=='yier':
    src={('欢',0):'scene-giggle',('欢',2):'scene-mischief',('屈',0):'bear-cry',('屈',3):'scene-grumpy',('娇',0):'scene-nuzzle',('娇',2):'original-call',('常',4):'scene-adada'}.get((mood,j),src)
   with wave.open(str(root/f'{actor}-{src}.wav')) as w:
    hz=w.getframerate();a=array.array('h',w.readframes(w.getnframes()))
   out=array.array('h');x=0
   while x<len(a)-1:
    t=x/len(a);i=int(x);v=a[i]+(a[i+1]-a[i])*(x-i)
    gain=min(1,x/(hz*.012),(len(a)-x)/(hz*(.12 if mood=='柔' else .035)))
    out.append(round(v*gain))
    x+=rate+.009*(j-2)+bend*(math.sin(t*math.pi*2-.9) if mood=='娇' else t-.45)
   with wave.open(str(root/f'{actor}-{mood}-{j}.wav'),'wb') as w:
    w.setparams((1,2,hz,0,'NONE','none'));w.writeframes(out.tobytes())
