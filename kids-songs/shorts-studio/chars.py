"""The shorts-studio cast: outlined cartoon characters in the "big head" style, drawn as SVG.

char(kind, expression, pose, prop, wax) returns a 600x1000 SVG with the feet at (300, 980): a round head (r 195) with
ears and blush, big outlined eyes, hair or a hat, a short torso with a V-neck trim, two arms and two legs. Every shape
has a 10 px #141414 outline. render_sprites.py turns cast-file lines into PNGs with headless Chrome.
- CHARS: each character's skin, top, trim, legs and hair colours, hair style (long, longblack, buzz, shaggy, bun,
  slick) and optional hat (guard, crown, beanie, cap), glasses or beard. Add new characters here.
- Expressions: neutral, smile, fear, stern, grin, blank. Poses: down, point, up, hold, shrug.
- PHONE and FLASH: props held in the "hold" pose. wax=True pales and desaturates every colour and adds highlights.
"""
# --------------------------------------------------------------------------- settings
OL = 'stroke="#141414" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"'
OLT = 'stroke="#141414" stroke-width="7" stroke-linecap="round" fill="none"'

CHARS = {
    "kate":   dict(skin="#f6d2b8", top="#8a3ab0", trim="#e6c84a", legs="#2a2a3a", hair="#b0441e", style="long"),
    "ryan":   dict(skin="#b97c56", top="#2f7a3e", trim="#e8e8e0", legs="#2a2a30", hair="#2a1a12", style="buzz"),
    "lena":   dict(skin="#f0c8a4", top="#e0a020", trim="#7a3a1a", legs="#2a2a3a", hair="#141018", style="longblack"),
    "josh":   dict(skin="#f4d0b0", top="#2a50a0", trim="#e8c040", legs="#262632", hair="#7a4a24", style="shaggy"),
    "leo":     dict(skin="#e8b896", top="#1e2e5a", trim="#e8c040", legs="#16203a", hair="#3a2414", style="buzz", hat="guard"),
    "curator": dict(skin="#f0d4c0", top="#24402e", trim="#c8a24a", legs="#1a1a1a", hair="#c8c8c8", style="bun", glasses=True),
    "king":    dict(skin="#f2dcc8", top="#a01e24", trim="#f0d060", legs="#4a1010", hair="#e8e0d0", style="buzz", hat="crown", beard="#e8e0d0"),
    "queen":   dict(skin="#f2dcc8", top="#5a2a8a", trim="#f0d060", legs="#3a1a5a", hair="#d8b060", style="long", hat="crown"),
    "hiker":   dict(skin="#d8a880", top="#e06a1a", trim="#2a2a2a", legs="#3a4a30", hair="#5a3a1a", style="buzz", hat="beanie"),
    "driver":  dict(skin="#a87452", top="#7a5a2a", trim="#e8c040", legs="#4a3a1a", hair="#1a1210", style="buzz", hat="cap"),
    "girl":    dict(skin="#f4d6c0", top="#e86a9a", trim="#ffffff", legs="#2a2a4a", hair="#1a1418", style="longblack"),
    "fifth":  dict(skin="#ecebe6", top="#2a2a30", trim="#8a8a90", legs="#1a1a20", hair="#e8d8a0", style="slick"),
}

def hair(style, col, back=False):
    if style == "long":
        b = f'<path d="M110,300 Q100,90 300,80 Q500,90 490,300 L500,560 Q440,600 420,520 L420,300 Q300,200 180,300 L180,520 Q160,600 100,560Z" fill="{col}" {OL}/>'
        f = f'<path d="M115,290 Q120,95 300,88 Q480,95 485,290 Q420,170 330,190 Q260,140 115,290Z" fill="{col}" {OL}/>'
        return b if back else f
    if style == "longblack":
        b = f'<path d="M105,300 Q100,85 300,78 Q500,85 495,300 L505,620 L95,620Z" fill="{col}" {OL}/>'
        f = f'<path d="M112,300 Q112,90 300,84 Q488,90 488,300 L470,300 Q470,180 300,170 L300,200 Q200,170 130,300Z" fill="{col}" {OL}/>'
        return b if back else f
    if style == "buzz":
        return "" if back else f'<path d="M118,270 Q120,100 300,92 Q480,100 482,270 Q470,180 300,170 Q130,180 118,270Z" fill="{col}" {OL}/>'
    if style == "shaggy":
        b = f'<path d="M110,330 Q95,90 300,80 Q505,90 490,330 L470,360 L130,360Z" fill="{col}" {OL}/>'
        f = f'<path d="M112,300 Q105,88 300,82 Q495,88 488,300 L455,240 L430,290 L395,215 L350,280 L310,205 L265,280 L225,215 L185,290 L150,235Z" fill="{col}" {OL}/>'
        return b if back else f
    if style == "bun":
        b = f'<circle cx="300" cy="90" r="70" fill="{col}" {OL}/>'
        f = f'<path d="M115,290 Q115,95 300,88 Q485,95 485,290 Q430,170 300,175 Q170,170 115,290Z" fill="{col}" {OL}/>'
        return b if back else f
    if style == "slick":
        return "" if back else f'<path d="M118,260 Q118,92 300,86 Q482,92 482,260 Q440,150 260,160 Q170,170 118,260Z" fill="{col}" {OL}/>'
    return ""

def face(expr, skin):
    e = {"neutral": dict(r=30, p=14, brow=0, mouth="M262,402 Q300,412 338,402"),
         "smile":   dict(r=30, p=14, brow=6, mouth="M250,392 Q300,440 350,392"),
         "fear":    dict(r=40, p=10, brow=16, mouth="O"),
         "stern":   dict(r=26, p=14, brow=-18, mouth="M262,412 Q300,398 338,412"),
         "grin":    dict(r=22, p=16, brow=-10, mouth="GRIN"),
         "blank":   dict(r=34, p=6, brow=0, mouth="M276,410 L324,410")}[expr]
    s = ""
    for side in (-1, 1):
        cx = 300 + side * 78
        s += f'<ellipse cx="{cx}" cy="320" rx="{e["r"]}" ry="{e["r"]*1.15}" fill="#fff" {OL[:-0] if False else OL.replace("10","6")}/><circle cx="{cx+4*side}" cy="326" r="{e["p"]}" fill="#141414"/><circle cx="{cx+4*side-4}" cy="320" r="{max(3,e["p"]//3)}" fill="#fff"/>'
        bx = 300 + side * 80; tilt = e["brow"] * side
        s += f'<path d="M{bx-36},{262-tilt} L{bx+36},{262+tilt}" {OLT} stroke-width="11"/>'
    s += f'<ellipse cx="208" cy="380" rx="26" ry="14" fill="#ff7a7a" opacity=".35"/><ellipse cx="392" cy="380" rx="26" ry="14" fill="#ff7a7a" opacity=".35"/>'
    m = e["mouth"]
    if m == "O": s += f'<ellipse cx="300" cy="410" rx="20" ry="26" fill="#5a1a1a" {OL.replace("10","6")}/>'
    elif m == "GRIN": s += f'<path d="M218,380 Q300,470 382,380 Z" fill="#fff" {OL.replace("10","6")}/><path d="M240,395 L360,395 M260,380 L262,415 M300,382 L300,428 M340,380 L338,415" stroke="#141414" stroke-width="4"/>'
    else: s += f'<path d="{m}" {OLT}/>'
    return s

def arm(pose, side, c, skin):
    sx = 300 + side * 112; sy = 560
    if pose == "point" and side == 1: ex, ey = sx + 150, sy - 40
    elif pose == "up": ex, ey = sx + side * 50, sy - 200
    elif pose == "hold": ex, ey = 300 + side * 30, sy + 110
    elif pose == "shrug": ex, ey = sx + side * 90, sy + 30
    else: ex, ey = sx + side * 22, sy + 190
    return f'<path d="M{sx},{sy} L{ex},{ey}" stroke="#141414" stroke-width="58" stroke-linecap="round"/><path d="M{sx},{sy} L{ex},{ey}" stroke="{c["top"]}" stroke-width="40" stroke-linecap="round"/><circle cx="{ex}" cy="{ey}" r="26" fill="{skin}" {OL.replace("10","7")}/>'

def hat(c):
    h = c.get("hat")
    if h == "guard": return f'<path d="M120,220 Q130,90 300,80 Q470,90 480,220Z" fill="#1e2e5a" {OL}/><path d="M110,215 L490,215 Q500,250 300,255 Q100,250 110,215Z" fill="#141c34" {OL}/><circle cx="300" cy="150" r="26" fill="#e8c040" {OL}/>'
    if h == "crown": return f'<path d="M150,170 L170,40 L230,120 L300,20 L370,120 L430,40 L450,170Z" fill="#f0c830" {OL}/><circle cx="300" cy="120" r="18" fill="#d02030"/><circle cx="210" cy="140" r="12" fill="#2a6ad0"/><circle cx="390" cy="140" r="12" fill="#2a6ad0"/>'
    if h == "beanie": return f'<path d="M115,230 Q120,70 300,64 Q480,70 485,230Z" fill="#2a6a8a" {OL}/><rect x="105" y="200" width="390" height="50" rx="20" fill="#1e5070" {OL}/><circle cx="300" cy="60" r="30" fill="#e8e8e8" {OL}/>'
    if h == "cap": return f'<path d="M120,215 Q125,80 300,74 Q475,80 480,215Z" fill="#7a5a2a" {OL}/><path d="M300,205 L520,215 Q520,245 300,240Z" fill="#5a3e1a" {OL}/>'
    return ""

def char(kind, expr="neutral", pose="down", prop="", wax=False):
    c = dict(CHARS[kind]); skin = c["skin"]
    if wax:
        import colorsys
        def wx(h, k=.45, lift=.18):
            r, g, b = (int(h[i:i+2], 16) / 255 for i in (1, 3, 5)); hh, ll, ss = colorsys.rgb_to_hls(r, g, b)
            r, g, b = colorsys.hls_to_rgb(hh, min(.92, ll + lift), ss * k); return "#%02x%02x%02x" % (int(r*255), int(g*255), int(b*255))
        for key in ("skin", "top", "trim", "legs", "hair"): c[key] = wx(c[key])
        c["beard"] = wx(c["beard"]) if c.get("beard") else None
        skin = c["skin"]
    s = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 1000" width="600" height="1000">'
    s += hair(c["style"], c["hair"], back=True)
    # legs + shoes
    s += f'<rect x="232" y="760" width="56" height="200" rx="26" fill="{c["legs"]}" {OL}/><rect x="312" y="760" width="56" height="200" rx="26" fill="{c["legs"]}" {OL}/>'
    s += f'<ellipse cx="252" cy="968" rx="50" ry="22" fill="#1a1a1a"/><ellipse cx="348" cy="968" rx="50" ry="22" fill="#1a1a1a"/>'
    for side in (-1, 1):
        if pose in ("down", "shrug") or (pose == "point" and side == -1) or pose == "up" or pose == "hold": pass
    # torso
    s += arm(pose, -1, c, skin) + arm(pose, 1, c, skin) if pose != "hold" else ""
    s += f'<path d="M190,560 Q190,515 240,510 L360,510 Q410,515 410,560 L425,800 L175,800Z" fill="{c["top"]}" {OL}/>'
    s += f'<path d="M262,512 L300,560 L338,512" fill="none" stroke="{c["trim"]}" stroke-width="12"/>'
    if pose == "hold": s += arm("hold", -1, c, skin) + arm("hold", 1, c, skin)
    s += prop
    # neck + head
    s += f'<rect x="270" y="470" width="60" height="60" fill="{skin}" {OL}/>'
    s += f'<circle cx="300" cy="300" r="195" fill="{skin}" {OL}/><circle cx="105" cy="315" r="30" fill="{skin}" {OL}/><circle cx="495" cy="315" r="30" fill="{skin}" {OL}/><circle cx="300" cy="300" r="190" fill="{skin}"/>'
    if c.get("beard"): s += f'<path d="M150,370 Q170,520 300,540 Q430,520 450,370 Q400,450 300,450 Q200,450 150,370Z" fill="{c["beard"]}" {OL}/>'
    s += face(expr, skin) + hair(c["style"], c["hair"]) + hat(c)
    if c.get("glasses"): s += '<circle cx="222" cy="322" r="48" fill="#fff" fill-opacity=".15" stroke="#141414" stroke-width="7"/><circle cx="378" cy="322" r="48" fill="#fff" fill-opacity=".15" stroke="#141414" stroke-width="7"/><path d="M270,320 L330,320" stroke="#141414" stroke-width="7"/>'
    if wax: s += '<ellipse cx="230" cy="190" rx="60" ry="30" fill="#fff" opacity=".45" transform="rotate(-25 230 190)"/><ellipse cx="350" cy="620" rx="30" ry="70" fill="#fff" opacity=".25"/>'
    return s + '</svg>'

PHONE = '<g transform="translate(300,640)"><rect x="-42" y="-74" width="84" height="148" rx="14" fill="#141414"/><rect x="-32" y="-62" width="64" height="120" rx="8" fill="#7ac0ff"/></g>'
FLASH = '<g transform="translate(330,650) rotate(-60)"><rect x="-26" y="-90" width="52" height="150" rx="12" fill="#2a2a2e" stroke="#141414" stroke-width="7"/><rect x="-36" y="-120" width="72" height="44" rx="10" fill="#c8c8d0" stroke="#141414" stroke-width="7"/><path d="M-30,-120 L-160,-460 L160,-460 L30,-120Z" fill="#fff8c0" opacity=".35"/></g>'
