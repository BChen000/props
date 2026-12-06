import os
from PIL import Image, ImageFilter, ImageDraw
HERE=os.path.dirname(os.path.abspath(__file__))
OUT=os.environ.get('OUT',os.path.join(HERE,'out'))
os.makedirs(OUT,exist_ok=True)
import zipfile, io
JAR=zipfile.ZipFile(os.environ.get('MC_JAR',os.path.join(HERE,'26_3.jar')))
T='assets/minecraft/textures/'
# the channel name in two colours: GJ renamed Blocksplained to Bricksplained (Dec 6 2026); NAME_A=BLOCK draws the old banner
NAME_A=os.environ.get('NAME_A','BRICK');NAME_B=os.environ.get('NAME_B','SPLAINED')
def load(p): return Image.open(io.BytesIO(JAR.read(p)))
F=load(T+'font/ascii.png').convert('RGBA')
def glyph(ch):
    c=ord(ch);g=F.crop(((c%16)*8,(c//16)*8,(c%16)*8+8,(c//16)*8+8))
    bb=g.getbbox();return g.crop((0,0,(bb[2] if bb else 4),8))
def text(s,scale,col,shadow):
    gs=[glyph(c) for c in s];w=sum(g.width+1 for g in gs)
    im=Image.new('RGBA',(w*scale+scale,8*scale+scale),(0,0,0,0))
    def put(off,color):
        x=0
        for g in gs:
            m=g.split()[3].resize((g.width*scale,8*scale),Image.NEAREST)
            im.paste(Image.new('RGBA',m.size,color),(x+off,off),m);x+=(g.width+1)*scale
    put(scale,shadow);put(0,col);return im
def title(scale):
    a=text(NAME_A,scale,(255,230,60,255),(60,50,0,255));b=text(NAME_B,scale,(110,240,70,255),(20,60,10,255))
    im=Image.new('RGBA',(a.width+b.width-scale,a.height),(0,0,0,0));im.paste(a,(0,0),a);im.paste(b,(a.width-scale,0),b);return im
def tile(name,W,H,s):
    t=load(T+'block/'+name).convert('RGBA').crop((0,0,16,16)).resize((16*s,16*s),Image.NEAREST)
    im=Image.new('RGBA',(W,H))
    for x in range(0,W,16*s):
        for y in range(0,H,16*s): im.paste(t,(x,y))
    return im
def bg(W,H,s):
    im=tile('oak_planks.png',W,H,s)
    sky=Image.new('RGBA',(W,H),(120,180,255,255));im=Image.blend(im,sky,0.0)
    gy=int(H*0.78) if H!=1440 else 935
    g=tile('grass_block_side.png',W,H-gy,s);im.paste(g,(0,gy))
    return im.filter(ImageFilter.GaussianBlur(s*1.2))
def mascot(n,h):
    m=Image.open(os.path.join(OUT,f'r_{n}.png'));m=m.crop(m.getbbox());return m.resize((int(m.width*h/m.height),h),Image.LANCZOS)
def shade(im,a=110):
    o=Image.new('RGBA',im.size,(0,0,0,a));return Image.alpha_composite(im,o)
# banner
W,H=2560,1440
B=shade(bg(W,H,8),95)
ttl=title(12);B.alpha_composite(ttl,((W-ttl.width)//2,600))
sub=text('science, history, philosophy & economics in Minecraft',3,(255,255,255,255),(40,40,40,255))
B.alpha_composite(sub,((W-sub.width)//2,600+ttl.height+36))
for n,x in [('a',None),('b',None)]:
    m=mascot(n,420)
    X=(W-1546)//2+10 if n=='a' else (W+1546)//2-m.width-10
    B.alpha_composite(m,(X,945-m.height))
B.convert('RGB').save(os.path.join(OUT,'banner_2560x1440.png'))
# pfp
S=800
P=bg(S,S,6)
a=mascot('a',900);b=mascot('b',900)
P.alpha_composite(a,(S//2-a.width+40,150))
P.alpha_composite(b,(S//2-30,150))
P.convert('RGB').save(os.path.join(OUT,'profile_800x800.png'))
# preview circle
c=P.copy();mk=Image.new('L',(S,S),0);ImageDraw.Draw(mk).ellipse((0,0,S,S),fill=255)
v=Image.new('RGBA',(S,S),(15,15,15,255));v.paste(c,(0,0),mk);v.save(os.path.join(OUT,'profile_circle_preview.png'))
