import json,os,subprocess,random
HERE=os.path.dirname(os.path.abspath(__file__))
INDEX=os.environ['ASSET_INDEX']
base=os.environ['OBJECTS_DIR'].rstrip('/')+'/'
OUT=os.environ.get('OUT',HERE+'/out')
d=json.load(open(INDEX))['objects']
def path(name):
    h=d['minecraft/sounds/'+name+'.ogg']['hash']
    for ext in ('','.ogx','.zip'):
        p=f"{base}{h[:2]}/{h}{ext}"
        if os.path.exists(p): return p
    raise SystemExit('missing '+name)
FPS=24
rnd=random.Random(4)
ev=[]  # (frame, sound, volume)
def add(f,n,v=1.0): ev.append((f,n,v))
# creeper footsteps
for f in range(34,100,13): add(f,'step/grass%d'%rnd.randint(1,6),0.35)
for f in range(100,131,7): add(f,'step/grass%d'%rnd.randint(1,6),0.45)
add(84,'mob/creeper/say2',0.35)
# steve startle, hop, land
add(91,'damage/hit1',0.55); add(102,'step/grass3',0.7)
add(96,'step/grass2',0.0)
# wall placement
for f,n in zip((108,111,114,118,121,124),(1,2,3,4,1,2)): add(f,'dig/stone%d'%n,0.85)
# fuse hiss + warning
add(132,'random/fuse',1.0)
# explosion
add(168,'random/explode1',1.0); add(168,'random/explode3',0.6)
add(171,'damage/hit3',0.55)
# debris landings
for f,n in [(178,'dig/stone2'),(181,'dig/gravel1'),(184,'dig/stone3'),(187,'dig/stone1'),(190,'dig/gravel2'),(193,'dig/stone4'),(197,'dig/stone2'),(201,'dig/gravel3'),(206,'dig/stone3'),(212,'dig/gravel4'),(219,'dig/stone1')]:
    add(f,n,0.5)
# stand, shake, thumbs up
add(240,'dig/cloth1',0.7); add(244,'dig/cloth1',0.5)
add(257,'step/grass4',0.5)
add(263,'random/orb',0.8)
dur=13.2
cmd=['ffmpeg','-y','-loglevel','error']
fc=[]
labels=[]
k=0
for f,n,v in ev:
    if v<=0: continue
    cmd+=['-i',path(n)]
    ms=int(round((f-1)/FPS*1000))
    fc.append(f"[{k}:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={v},adelay={ms}|{ms}[a{k}]")
    labels.append(f"[a{k}]"); k+=1
fc.append(''.join(labels)+f"amix=inputs={k}:normalize=0:duration=longest,apad=whole_dur={dur},atrim=0:{dur},alimiter=limit=0.95[out]")
cmd+=['-filter_complex',';'.join(fc),'-map','[out]','-c:a','pcm_s16le',OUT+'/audio.wav']
subprocess.run(cmd,check=True)
print('ok',k,'sounds')
