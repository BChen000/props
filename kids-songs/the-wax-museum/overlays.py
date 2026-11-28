"""The Wax Museum's overlays: full-frame transparent props drawn over a shot (1080x1920), as SVG screenshotted by Chrome.

news (a TV with three MISSING photos, the hiker, the driver and the girl, over "BREAKING: 3 MISSING IN TOWN"), hisface
(a close-up of the new wax figure: Leo in his guard cap, blank-eyed, half his face still a smooth unfinished lump) and
hands (two glossy wax hands).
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
def mini(kind, x, y, s, expr="neutral", wax=False, pose="down"):
    inner = char(kind, expr, pose, wax=wax).split('height="1000">', 1)[1].rsplit('</svg>', 1)[0]
    return f'<g transform="translate({x - 300*s},{y - 1000*s}) scale({s})">{inner}</g>'
def photo(kind, x, y):
    return f'<g transform="translate({x},{y})"><rect x="-140" y="-170" width="280" height="340" rx="10" fill="#f4f0e8" {OL.replace("10","6")}/><rect x="-120" y="-150" width="240" height="250" fill="#b8c8d8"/><g clip-path="url(#c{kind})">' + f'<clipPath id="c{kind}"><rect x="-120" y="-150" width="240" height="250"/></clipPath>' + mini(kind, 0, 330, .42, "smile") + f'</g><text x="0" y="150" text-anchor="middle" font-family="DejaVu Sans" font-weight="bold" font-size="34" fill="#c8202a">MISSING</text></g>'
OV = {
 "news": svg(f'<rect x="60" y="430" width="960" height="700" rx="40" fill="#1a1a1e" {OL}/><rect x="95" y="465" width="890" height="560" fill="#2a3a5a"/>' + photo("hiker", 250, 720) + photo("driver", 540, 720) + photo("girl", 830, 720) + f'<rect x="95" y="925" width="890" height="100" fill="#c8202a"/><text x="130" y="993" font-family="DejaVu Sans" font-weight="bold" font-size="48" fill="#fff">BREAKING: 3 MISSING IN TOWN</text><rect x="470" y="1130" width="140" height="80" fill="#1a1a1e" {OL}/>'),
 "hisface": svg('<rect width="1080" height="1920" fill="#000" opacity="0"/>' + mini("leo", 540, 2350, 2.3, "blank", wax=True) + f'<path d="M540,640 Q760,600 830,780 Q900,1000 780,1150 Q700,1250 600,1180 Q650,1000 560,900 Q520,780 540,640Z" fill="#e2d6c8" {OL}/><path d="M640,760 q40,30 20,80 M700,900 q30,40 0,90" stroke="#b8a898" stroke-width="10" fill="none"/>'),
 "hands": svg("".join(f'<g transform="translate({x},1050) rotate({r})"><path d="M-150,420 L-120,40 Q-120,-40 -60,-60 L-60,-260 Q-60,-300 -30,-300 Q0,-300 0,-260 L0,-80 L10,-300 Q10,-340 45,-340 Q80,-340 80,-300 L80,-80 L95,-280 Q95,-315 128,-315 Q160,-315 160,-280 L150,-40 L170,-200 Q170,-232 200,-232 Q230,-232 230,-200 L210,80 Q200,200 140,260 L150,420Z" fill="#ece2d6" {OL}/><ellipse cx="60" cy="-120" rx="30" ry="80" fill="#fff" opacity=".55"/><ellipse cx="140" cy="60" rx="25" ry="60" fill="#fff" opacity=".4"/><path d="M-20,120 q20,30 0,60 M60,160 q20,30 0,60" stroke="#c8b8a8" stroke-width="8" fill="none"/></g>' for x, r in ((320, -12), (760, 12)))),
}


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'assets', 'overlays')
    studio.render_svgs(OV, out, (1080, 1920))
    print('drew', len(OV), 'overlays into', out)
