"""Build the offline syllable bank from isolated, speaker-specific recordings."""
from pathlib import Path
import ast, wave, numpy as np
root=Path(__file__).resolve().parent
cuts=ast.literal_eval(next(n.value for n in ast.parse((root/'train_bear_speech.py').read_text('utf8')).body if isinstance(n,ast.Assign) and n.targets[0].id=='CUTS'))
out=root/'sounds'/'syllables'
out.mkdir(exist_ok=True)


def stretch_voice(x, length):
    """Pitch-preserving overlap-add. Keep onset and release at their original speed."""
    overlap, hop = 480, 480
    ramp = .5 - .5*np.cos(np.linspace(0, np.pi, overlap))
    extra = length-len(x)
    if not extra:
        return x.copy()
    assert extra > 0
    result = np.zeros(length)
    result[:1440] = x[:1440]
    for pos in range(960, length-1680, hop):
        center = round(pos - extra * (pos-960)/(length-2640))
        low = max(0,center-150)
        high = min(len(x)-overlap-hop,center+150)
        windows = np.lib.stride_tricks.sliding_window_view(x[low:high+overlap],overlap)
        old = result[pos:pos+overlap]
        score = (windows @ old) / (np.linalg.norm(windows,axis=1)+1e-8)
        start = low + np.argmax(score)
        old += ramp*(x[start:start+overlap]-old)
        result[pos+overlap:pos+overlap+hop] = x[start+overlap:start+overlap+hop]
    end = pos+hop
    result[end:end+overlap] += ramp*(x[end-extra:end-extra+overlap]-result[end:end+overlap])
    result[end+overlap:] = x[end+overlap-extra:]
    return result


tempo = np.diff(cuts['bubu'])[[0,1,2,3,4,5,6,8]]
for actor,edges in cuts.items():
    samples=[]
    for j in range(3):
        with wave.open(str(root/'sounds'/f'{actor}-bear-{j}.wav')) as w:
            samples.extend(np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768.)
    a=np.array(samples)
    # Remove stationary spectral components; preserve the changing pitch and onset.
    window=np.hanning(720)
    frames=np.lib.stride_tricks.sliding_window_view(np.pad(a,360),720)[::120]
    spec=np.fft.rfft(frames*window)
    noise=np.percentile(abs(spec),28,axis=0)
    gain=np.clip(1-1.6*noise/(abs(spec)+1e-7),.04,1)**1.5
    gain*=np.clip((np.fft.rfftfreq(720,1/24000)-240)/110,0,1)
    clean=np.zeros(len(a)+720)
    for i,frame in enumerate(np.fft.irfft(spec*gain)):
        clean[i*120:i*120+720]+=frame*window/2.25
    clean=clean[360:360+len(a)]
    indices=[11,16,7,5,4,12,17,8] if actor=='yier' else [0,1,2,3,4,5,6,8]
    for i,k in enumerate(indices):
        start,end=[round((v-edges[0])*24000) for v in edges[k:k+2]]
        x=clean[start:end]
        if actor == 'yier':
            x=stretch_voice(x,round(tempo[i]*24000))
        for m,speed in zip('常柔欢屈娇',[1,.945,1.06,.92,1.025]):
            y=np.interp(np.arange(0,len(x),speed),np.arange(len(x)),x)
            y*=min(.135/(np.mean(y*y)**.5+1e-8),.88/(abs(y).max()+1e-8))
            y[:180]*=np.linspace(0,1,180)
            y[-720:]*=np.linspace(1,0,720)
            with wave.open(str(out/f'{actor}-{m}-{i}.wav'),'wb') as w:
                w.setparams((1,2,24000,0,'NONE',''));w.writeframes((y*32767).astype('<i2').tobytes())
