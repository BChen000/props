import json, re, sys, numpy as np, librosa, soundfile as sf
import os
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','out','narration')
wav=sys.argv[1] if len(sys.argv)>1 else os.path.join(D,'vo_raw.wav')
wj=sys.argv[2] if len(sys.argv)>2 else os.path.join(D,'words.json')
a,sr=sf.read(wav,dtype='float32');W=json.load(open(wj))
sents,cur=[],[]
for w in W:
    cur.append(w)
    if re.search(r'[.!?]$',w['w']):sents.append(cur);cur=[]
bad=0
for s in sents:
    seg=a[int((s[0]['s']-0.02)*sr):int((s[-1]['e']+0.03)*sr)]
    f,v,_=librosa.pyin(seg,fmin=60,fmax=300,sr=sr,frame_length=1024,hop_length=120)
    ok=v&~np.isnan(f);med=np.median(f[ok])
    lw=s[-1];k0=int((lw['s']-s[0]['s']+0.02)*sr/120);idx=np.nonzero(ok)[0];idx=idx[idx>=k0]
    if len(idx)<3: idx=np.nonzero(ok)[0][-12:]
    tail=f[idx];tail=tail[int(np.argmax(tail)):]            # the last word, from its peak to the end
    if len(tail)<3:print('?? short tail',' '.join(w['w'] for w in s));continue
    st=12*np.log2(tail/med);rise=np.max(st-np.minimum.accumulate(st))
    end=np.median(st[-3:]);q=s[-1]['w'].endswith('?') and s[0]['w'].lower() in ('is','are','do','does','can','will','did')
    flag='' if (rise<=1.0 and end<=-2.0) or q else 'HIGH'
    bad+=flag!=''
    print(f"{flag:4s} last word {lw['w']:10s} end {end:+5.1f}st vs median, rise after last word's peak {rise:3.1f}st | {' '.join(w['w'] for w in s)}")
print('sentences ending high:',bad,'/',len(sents))
