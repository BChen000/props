"""The Last Hour's overlays: full-frame transparent props drawn over a shot (1080x1920), as SVG screenshotted by Chrome.

clue1 (a pinned photo of the four friends, "this morning, 8:14 AM"), clue2 (Ryan's unsent letter), clue3 (Lena's burned
diary page), text (the phone with Josh's text) and rearview (Josh grinning in the rearview mirror).
Characters inside an overlay are the cast's own SVGs scaled down with mini().

  python overlays.py            -> assets/overlays/*.png
  python overlays.py OUT_DIR    -> OUT_DIR/*.png
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'shorts-studio'))
import studio  # noqa: E402
from chars import char  # noqa: E402

# --------------------------------------------------------------------------- settings
OL = 'stroke="#141414" stroke-width="10" stroke-linejoin="round"'
def svg(body): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920" width="1080" height="1920">{body}</svg>'
def mini(kind, x, y, s, expr="smile"):
    import base64
    inner = char(kind, expr, "down").replace('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 1000" width="600" height="1000">', '').replace('</svg>', '')
    return f'<g transform="translate({x - 300*s},{y - 1000*s}) scale({s})">{inner}</g>'
def paper(lines, burned=False, rot=-4, font=64):
    b = f'<g transform="translate(540,820) rotate({rot})"><rect x="-380" y="-470" width="760" height="940" rx="10" fill="#fbf4e2" {OL}/>'
    b += "".join(f'<text x="-300" y="{-330 + i * 110}" font-family="DejaVu Serif" font-style="italic" font-size="{font}" fill="#2a2a5a">{l}</text>' for i, l in enumerate(lines))
    if burned: b += f'<path d="M-380,250 Q-280,180 -170,270 Q-60,190 60,280 Q190,180 380,260 L380,470 L-380,470Z" fill="#2a160a" {OL}/><path d="M-370,250 Q-280,185 -170,265 Q-60,195 60,275 Q190,185 370,258" stroke="#ff8a2a" stroke-width="12" fill="none"/>'
    b += f'<circle cx="0" cy="-440" r="30" fill="#e0242a" {OL}/></g>'
    return svg(b)
OV = {
 "clue1": svg(f'<g transform="translate(540,820) rotate(-5)"><rect x="-400" y="-500" width="800" height="960" rx="10" fill="#fbf4e2" {OL}/><rect x="-350" y="-450" width="700" height="760" fill="#9ec4e8" {OL}/><rect x="-350" y="100" width="700" height="210" fill="#8a8a90"/><rect x="-310" y="-400" width="260" height="440" fill="#d8a878" {OL}/><rect x="-270" y="-350" width="70" height="90" fill="#6a9ad0" {OL}/><rect x="-150" y="-350" width="70" height="90" fill="#6a9ad0" {OL}/>' + mini("kate", -225, 290, .3) + mini("ryan", -75, 290, .3) + mini("lena", 75, 290, .3) + mini("josh", 225, 290, .3) + f'<text x="0" y="400" text-anchor="middle" font-family="DejaVu Serif" font-style="italic" font-size="46" fill="#3a3020">this morning, 8:14 AM</text><circle cx="0" cy="-480" r="30" fill="#e0242a" {OL}/></g>'),
 "clue2": paper(["Dear Mom,", "", "I never told", "anyone about", "that night."]),
 "clue3": paper(["Day 212.", "", "I can't keep", "lying to them."], burned=True, rot=3),
 "rearview": svg(f'<defs><clipPath id="rv"><rect x="90" y="560" width="900" height="470" rx="80"/></clipPath></defs><rect x="510" y="0" width="60" height="580" fill="#1a1a1e" {OL}/><rect x="60" y="530" width="960" height="530" rx="100" fill="#1a1a1e" {OL}/><rect x="90" y="560" width="900" height="470" rx="80" fill="#2a3a5a"/><g clip-path="url(#rv)"><rect x="90" y="560" width="900" height="470" fill="#1c2436"/><rect x="90" y="800" width="900" height="230" fill="#2a2a34"/>' + mini("josh", 540, 1700, 1.25, "grin") + '<path d="M140,580 L320,1010 M220,580 L360,900" stroke="#fff" stroke-width="12" opacity=".12"/></g>'),
 "text": svg(f'<g transform="translate(540,900) rotate(-3)"><rect x="-330" y="-620" width="660" height="1240" rx="70" fill="#1a1a1e" {OL}/><rect x="-295" y="-580" width="590" height="1160" rx="40" fill="#f4f6fa"/><rect x="-295" y="-580" width="590" height="130" rx="40" fill="#e2e6ee"/><text x="0" y="-495" text-anchor="middle" font-family="DejaVu Sans" font-weight="bold" font-size="48" fill="#222">Josh</text><rect x="-260" y="-80" width="470" height="210" rx="40" fill="#dfe3ea" {OL.replace("10","5")}/><text x="-225" y="0" font-family="DejaVu Sans" font-size="44" fill="#222">Why did you guys</text><text x="-225" y="70" font-family="DejaVu Sans" font-size="44" fill="#222">leave me in here?</text><text x="-250" y="180" font-family="DejaVu Sans" font-size="32" fill="#888">now</text></g>'),
}


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'assets', 'overlays')
    studio.render_svgs(OV, out, (1080, 1920))
    print('drew', len(OV), 'overlays into', out)
