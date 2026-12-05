"""The final mix: voice (-16 LUFS) + the note-block harp bed (-30 LUFS, ducked 6 dB under the voice) + the game's sound
effects at out/cues.json times (-24 LUFS, ducked 4 dB), limited at -1 dBFS.
  VO=out/vo_el.wav python mix.py   -> out/mix.wav"""
import json,os,subprocess,numpy as np,soundfile as sf,pyloudnorm as pyln
HERE=os.path.dirname(os.path.abspath(__file__))
from scipy.ndimage import uniform_filter1d, minimum_filter1d
SR=48000;DUR=43.0;N=int(SR*DUR)
def load(n):
    raw=subprocess.run(['ffmpeg','-v','error','-i',os.path.join(HERE,'snd',n+'.ogg'),'-f','f32le','-ac','1','-ar',str(SR),'-'],capture_output=True).stdout
    return np.frombuffer(raw,np.float32)
S={}
def put(buf,n,t,r=1.0,v=1.0):
    x=S.setdefault(n,load(n))
    if r!=1.0:x=np.interp(np.arange(0,len(x)-1,r),np.arange(len(x)),x).astype(np.float32)
    i=int(t*SR)
    if i<len(buf):buf[i:i+len(x)]+=x[:len(buf)-i]*v
sfx=np.zeros(N+SR,np.float32);mus=np.zeros(N+SR,np.float32)
for c in json.load(open(os.path.join(HERE,'out','cues.json'))):
    if c['v']>0:put(sfx,c['n'],c['t'],c.get('r',1),c['v'])
bpm=112;beat=60/bpm
prog=[[0,4,7],[7,11,14],[9,12,16],[5,9,12]]
mel=[12,14,16,14,19,16,14,12,11,14,19,14,18,14,11,7,12,16,21,16,19,16,12,9,9,12,17,12,16,14,12,11]
t=0;bar=0
while t<DUR+1:
    ch=prog[bar%4]
    for k in range(8):
        tt=t+k*beat/2
        put(mus,'harp',tt,2**((mel[(bar%4)*8+k]-12)/12),0.16)
        if k%2==0:
            for n in ch:put(mus,'harp',tt,2**((n-12)/12)*0.5,0.05)
    t+=4*beat;bar+=1
sfx,mus=sfx[:N],mus[:N]
vo,_=sf.read(os.environ.get('VO',os.path.join(HERE,'out','vo_el.wav')),dtype='float32');vo=vo[:N]
m=pyln.Meter(SR)
def to_lufs(x,target):return x*10**((target-m.integrated_loudness(x))/20)
mus=to_lufs(mus,-30.0);sfx=to_lufs(sfx,-24.0)
env=np.sqrt(np.maximum(uniform_filter1d(vo.astype(np.float64)**2,int(0.05*SR)),0));act=np.clip((20*np.log10(env+1e-9)+45)/12,0,1)
act=uniform_filter1d(act,int(0.25*SR))
duck_m=10**(-6*act/20);duck_s=10**(-4*act/20)
fade=np.ones(N);fade[:int(0.4*SR)]=np.linspace(0,1,int(0.4*SR));fade[int(42*SR):]=np.linspace(1,0,N-int(42*SR))
mix=vo+mus*duck_m*fade+sfx*duck_s
pk=np.abs(mix).max();lim=10**(-1/20)
if pk>lim:
    g=minimum_filter1d(np.minimum(1,lim/(np.abs(mix)+1e-9)),int(0.01*SR))
    mix=mix*uniform_filter1d(g,int(0.005*SR))
mix=np.clip(mix,-lim,lim)
print('mix LUFS',round(m.integrated_loudness(mix),2),'peak',round(20*np.log10(np.abs(mix).max()),2))
sf.write(os.environ.get('MIXOUT',os.path.join(HERE,'out','mix.wav')),mix.astype(np.float32),SR,subtype='FLOAT')
