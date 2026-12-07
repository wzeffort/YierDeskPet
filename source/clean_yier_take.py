"""Reduce residual accompaniment in the approved continuous B take without retiming."""
from pathlib import Path
import sys, wave
import numpy as np

with wave.open(sys.argv[1]) as w:
    assert (w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()) == (24000,1,2,114720)
    x = np.frombuffer(w.readframes(w.getnframes()), '<i2') / 32768.
window = np.hanning(960)
frames = np.lib.stride_tricks.sliding_window_view(np.pad(x,480),960)[::120]
spec = np.fft.rfft(frames*window)
mag = abs(spec)
level = np.mean(frames**2,axis=1)**.5
floor = np.percentile(mag[level < np.percentile(level,22)], 70, axis=0)
mask = np.clip(1 - 1.35*floor/(mag+1e-8), .26, 1.)
mask = .25*np.roll(mask,1,0) + .5*mask + .25*np.roll(mask,-1,0)
mask *= (.52 + .48*np.clip(level/.052,0,1))[:,None]
out = np.zeros(len(x)+960)
for i,frame in enumerate(np.fft.irfft(spec*mask)):
    out[i*120:i*120+960] += frame*window/3
y = out[480:-480]
with wave.open(str(Path(__file__).parent/'sounds'/'yier-continuous.wav'),'wb') as w:
    w.setparams((1,2,24000,0,'NONE',''))
    w.writeframes((np.clip(y,-1,1)*32767).astype('<i2').tobytes())
for region in [level<.025,level>.12]:
    z=np.lib.stride_tricks.sliding_window_view(np.pad(y,480),960)[::120]
    print(round(10*np.log10(np.mean(z[region]**2)/np.mean(frames[region]**2)),2),'dB')
print('correlation',np.corrcoef(x,y)[0,1])
