// node make_art.mjs  -> out/banner_2560x1440.jpg + out/profile_800x800.png, rendered in ../minecraft-market's village
// (run ../minecraft-market/get_assets.py first). Change the name or tagline here; NAME is drawn as two coloured parts.
const NAME = ['BLOCK', 'SPLAINED'], NAME_COLORS = ['#ffdd33', '#55ff55'], NAME_SCALE = 16, NAME_GAP = 16;
const TAGLINE = 'science, history, philosophy & economics, in Minecraft';
const BANNER_CAM = { pos: [0, 4.6, 15.5], tgt: [0, 2.2, 0], fov: 34, t: 13.2 };
const PROFILE_CAM = { pos: [0.15, 1.8, 0.75], tgt: [0, 1.78, -1.15], fov: 36, t: 12.0 };
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const MARKET = path.join(HERE, '..', 'minecraft-market');
const { serve } = await import(path.join(MARKET, 'serve.mjs'));
const { chromium } = await import(process.env.PLAYWRIGHT || '/opt/npm-tools/node_modules/playwright/index.mjs');
fs.mkdirSync(path.join(HERE, 'out'), { recursive: true });
const srv = await serve(MARKET);
const browser = await chromium.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 2560, height: 1440 } });
page.on('pageerror', e => console.log('ERR', e.message));
await page.goto(srv.url + 'index.html'); await page.waitForFunction(() => window.setup); await page.evaluate(() => window.setup());
await page.evaluate(({ NAME, NAME_COLORS, NAME_SCALE, NAME_GAP, TAGLINE, BANNER_CAM }) => {
  setSize(2560, 1440); window.CLEAN = true; window.TCAM = BANNER_CAM; renderAt(BANNER_CAM.t);
  const { ctx, drawText, textW, IMG } = TXT; const W = 2560;
  const g = ctx.createLinearGradient(0, 470, 0, 970); g.addColorStop(0, 'rgba(10,6,20,0)'); g.addColorStop(0.25, 'rgba(10,6,20,0.62)'); g.addColorStop(0.75, 'rgba(10,6,20,0.62)'); g.addColorStop(1, 'rgba(10,6,20,0)');
  ctx.fillStyle = g; ctx.fillRect(0, 470, W, 500);
  const ws = NAME.map(s => textW(s, NAME_SCALE)); let x = W / 2 - (ws.reduce((a, b) => a + b, 0) + NAME_GAP * (NAME.length - 1)) / 2;
  NAME.forEach((s, i) => { drawText(ctx, s, x, 560, NAME_SCALE, NAME_COLORS[i]); x += ws[i] + NAME_GAP; });
  const s2 = Math.min(6, 1300 / textW(TAGLINE, 1)), wt = textW(TAGLINE, s2);
  ctx.drawImage(IMG.emerald, W / 2 - wt / 2 - 84, 755, 60, 60); ctx.drawImage(IMG.apple, W / 2 + wt / 2 + 24, 755, 60, 60);
  drawText(ctx, TAGLINE, W / 2 - wt / 2, 765, s2, '#ffffff');
}, { NAME, NAME_COLORS, NAME_SCALE, NAME_GAP, TAGLINE, BANNER_CAM });
await page.screenshot({ path: path.join(HERE, 'out', 'banner_2560x1440.jpg'), type: 'jpeg', quality: 93 });
await page.setViewportSize({ width: 800, height: 800 });
await page.evaluate(c => { setSize(800, 800); window.CLEAN = true; window.TCAM = c; renderAt(c.t); }, PROFILE_CAM);
await page.screenshot({ path: path.join(HERE, 'out', 'profile_800x800.png'), type: 'png' });
await browser.close(); srv.close();
console.log('wrote out/banner_2560x1440.jpg and out/profile_800x800.png');
