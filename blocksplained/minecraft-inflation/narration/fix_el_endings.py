"""GJ's rule for narration: never end a sentence higher unless it's a question. Finds the last voiced word of each
listed line of an ElevenLabs read (spans SP, as in ../place_elevenlabs.py), and with Praat PSOLA (parselmouth) gives it
a statement shape: +1 st lift, then a fall to >= 4 st under the line's median. Prints before/after per line.
  python narration/fix_el_endings.py el/el.wav el/el_fixed.wav 6,7,9,11
Check rises first with Praat pitch (pyin loses voicing on breathy ElevenLabs tails); don't fix lines that already fall."""
import numpy as np, soundfile as sf, parselmouth, warnings, sys
from parselmouth.praat import call
warnings.filterwarnings('ignore')
a,sr=sf.read(sys.argv[1],dtype='float64')
SP=[[(0.00,2.41)],[(3.17,4.43),(4.58,6.25)],[(6.76,9.05)],[(9.68,12.62)],[(12.87,14.86)],[(15.27,17.13)],[(17.57,18.00),(18.26,20.30)],[(20.77,23.02)],[(23.53,24.69),(24.85,26.49)],[(26.79,28.70)],[(29.12,30.88)],[(31.23,33.41)],[(33.69,36.07)],[(36.43,36.97),(37.14,37.94)]]
FIX=[int(x) for x in sys.argv[3].split(',')]
def track(x):
    p=parselmouth.Sound(x,sr).to_pitch_ac(time_step=0.005,pitch_floor=70,pitch_ceiling=400);f=p.selected_array['frequency'];t=p.xs()
    v=f>0;med=np.median(f[v]);ok=v&(f>0.68*med)&(f<2.2*med);return t,f,ok,med
def lastword(t,ok):
    idx=np.nonzero(ok)[0];segs=[];s=idx[0];p=idx[0]
    for k in idx[1:]:
        if t[k]-t[p]>0.06:segs.append((s,p));s=k
        p=k
    segs.append((s,p));ts,te=t[segs[-1][0]],t[segs[-1][1]]
    if te-ts<0.12 and len(segs)>1:ts=t[segs[-2][0]]
    return ts,te
def shape(x):
    t,f,ok,med=track(x);ts,te=lastword(t,ok);w=(t>=ts)&(t<=te)&ok;fw=f[w]
    st=12*np.log2(fw/med);n=len(st)
    return ts,te,med,st[:3].mean(),st.max(),st[-4:].mean(),(st[-4:].mean()-st[:3].mean())
out=a.copy()
for li in FIX:
    sp=SP[li];s0,s1=sp[0][0],sp[-1][1];i0,i1=int(s0*sr),int(s1*sr);seg=a[i0:i1].copy()
    t,f,ok,med=track(seg);ts,te=lastword(t,ok)
    fs=np.median(f[(t>=ts)&(t<=ts+0.03)&ok]);tgt_end=min(med*2**(-4/12),fs*2**(-2.5/12));tst=12*np.log2(tgt_end/fs)
    snd=parselmouth.Sound(seg,sr);man=call(snd,"To Manipulation",0.005,70,400);tier=call(man,"Extract pitch tier")
    call(tier,"Remove points between",ts-0.002,te+0.25)
    for tt in np.arange(ts,te+0.011,0.01):
        u=min(1,(tt-ts)/max(0.06,te-ts))
        g=1.0*np.sin(np.pi*u/0.7) if u<0.35 else 1.0+(tst-1.0)*((u-0.35)/0.65)**2*(3-2*(u-0.35)/0.65)
        call(tier,"Add point",float(tt),float(fs*2**(g/12)))
    call([tier,man],"Replace pitch tier");res=call(man,"Get resynthesis (overlap-add)").values[0][:len(seg)]
    c0=int(max(0,ts-0.05)*sr);cf=int(0.02*sr);new=seg.copy();r=np.linspace(0,1,cf)
    new[c0:c0+cf]=seg[c0:c0+cf]*(1-r)+res[c0:c0+cf]*r;new[c0+cf:len(res)]=res[c0+cf:]
    o=shape(seg);nn=shape(new)
    print(f'{li:2d} last word {o[0]:.2f}-{o[1]:.2f}s  med {med:.0f}Hz | before: start {o[3]:+5.1f} peak {o[4]:+5.1f} end {o[5]:+5.1f} (end-start {o[6]:+5.1f}) | after: start {nn[3]:+5.1f} peak {nn[4]:+5.1f} end {nn[5]:+5.1f} (end-start {nn[6]:+5.1f})')
    out[i0:i1]=new
sf.write(sys.argv[2],out.astype(np.float32),sr,subtype='FLOAT')
