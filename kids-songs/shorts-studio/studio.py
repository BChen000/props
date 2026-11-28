"""Shared helpers for shorts-studio and the sets and episodes built on it: loading story and layout files, fonts,
set folders, drawing SVGs with headless Chrome, and labelled contact sheets."""
import asyncio
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
KIDS = os.path.dirname(HERE)

# --------------------------------------------------------------------------- settings
FONT_DIRS = [os.environ.get('DEJAVU_DIR', ''), os.path.join(KIDS, 'storytime-kit', 'fonts'), '/usr/share/fonts/truetype/dejavu',
             os.path.expanduser('~/.fonts'), os.path.expanduser('~/.local/share/fonts'), os.path.expanduser('~/Library/Fonts')]
CHROME_PATHS = [os.environ.get('CHROME', ''), '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
                '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']
SHEET_BG, SHEET_FG = (38, 40, 48), (255, 255, 255)


def load_module(path):
    """A story or layout: a path to a .py file, or a module name in the current folder ("story42")."""
    p = path if path.endswith('.py') else path + '.py'
    if not os.path.exists(p):
        raise SystemExit(f'{p} not found')
    p = os.path.abspath(p)
    spec = importlib.util.spec_from_file_location(os.path.splitext(os.path.basename(p))[0], p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def font_path(name='DejaVuSans-Bold.ttf'):
    for d in FONT_DIRS:
        if d and os.path.exists(os.path.join(d, name)):
            return os.path.join(d, name)
    raise SystemExit(f'{name} not found: run python3 {os.path.join(KIDS, "storytime-kit", "get_fonts.py")} (or set DEJAVU_DIR)')


def set_dir(s):
    """A folder of rooms, or a set name: escape-room, escape_room or escape-room-set -> ../escape-room-set/assets."""
    if os.path.isdir(s):
        return os.path.abspath(s)
    name = s.replace('_', '-')
    name = name if name.endswith('-set') else name + '-set'
    d = os.path.join(KIDS, name, 'assets')
    if not os.path.isdir(d):
        raise SystemExit(f'no set "{s}": {d} not found')
    return d


def chrome():
    """System Chrome or Chromium, or None to use playwright's own (python3 -m playwright install chromium)."""
    for p in CHROME_PATHS:
        if p and os.path.exists(p):
            return p
    return None


def render_svgs(svgs, out_dir, size):
    """{name: svg} -> out_dir/<name>.png: each SVG screenshotted on a transparent page of size (w, h)."""
    from playwright.async_api import async_playwright
    os.makedirs(out_dir, exist_ok=True)

    async def main():
        async with async_playwright() as p:
            exe = chrome()
            b = await (p.chromium.launch(executable_path=exe) if exe else p.chromium.launch())
            pg = await b.new_page(viewport={'width': size[0], 'height': size[1]})
            for name, svg in svgs.items():
                await pg.set_content(f'<html><body style="margin:0;background:transparent">{svg}</body></html>')
                await pg.screenshot(path=os.path.join(out_dir, f'{name}.png'), omit_background=True)
            await b.close()
    asyncio.run(main())
    return [os.path.join(out_dir, f'{n}.png') for n in svgs]


def contact_sheet(items, cols, cell_w, label_h=26, title=None, title_h=0):
    """items: [(label, PIL image or path)] -> a labelled grid (PIL image) on the dark sheet colour."""
    from PIL import Image, ImageDraw, ImageFont
    ims = [(lab, Image.open(im) if isinstance(im, str) else im) for lab, im in items]
    cell_h = max(round(cell_w * im.height / im.width) for _, im in ims)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * cell_w, title_h + rows * (cell_h + label_h)), SHEET_BG)
    d = ImageDraw.Draw(sheet)
    for k, (lab, im) in enumerate(ims):
        x, y = (k % cols) * cell_w, title_h + (k // cols) * (cell_h + label_h)
        t = im.convert('RGBA').resize((cell_w, round(cell_w * im.height / im.width)), Image.LANCZOS)
        sheet.paste(t, (x, y), t)
        size = 17
        while size > 9 and d.textlength(lab, font=ImageFont.truetype(font_path(), size)) > cell_w - 6:
            size -= 1
        d.text((x + 4, y + cell_h + label_h / 2), lab, font=ImageFont.truetype(font_path(), size), fill=SHEET_FG, anchor='lm')
    if title:
        f1, f2 = ImageFont.truetype(font_path(), 30), ImageFont.truetype(font_path('DejaVuSans.ttf'), 19)
        d.text((16, 14), title[0], font=f1, fill=(244, 197, 66))
        for i, line in enumerate(title[1:]):
            d.text((16, 56 + 26 * i), line, font=f2, fill=SHEET_FG)
    return sheet
