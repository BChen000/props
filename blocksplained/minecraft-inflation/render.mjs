// node render.mjs info                      -> out/cues.json (sound cues) + the simulation's price changes
// node render.mjs stills 2.5,17.0,38.6      -> out/stills/s_<t>.jpg
// node render.mjs video 0 1290 out/p.mp4    -> frames [0, 1290) as H.264 (run two halves in parallel on 2 cores)
// node render.mjs thumb                     -> out/thumb.jpg (no captions, its own camera)
import { spawn } from 'child_process';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { serve } from './serve.mjs';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const CHROME = process.env.CHROME || '/usr/bin/google-chrome';
const PW = process.env.PLAYWRIGHT || '/opt/npm-tools/node_modules/playwright/index.mjs';
const THUMB = process.env.THUMB ? JSON.parse(process.env.THUMB) : { t: 34.9, pos: [18.5, 1.25, 1.2], tgt: [18.5, 3.9, -6.5], fov: 62 };
const { chromium } = await import(PW);
const [, , mode, a, b, out] = process.argv;
fs.mkdirSync(path.join(HERE, 'out', 'stills'), { recursive: true });
const srv = await serve(HERE);
const browser = await chromium.launch({ executablePath: CHROME, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
page.on('pageerror', e => console.log('ERR', e.message));
await page.goto(srv.url + 'index.html');
await page.waitForFunction(() => window.setup);
await page.evaluate(() => window.setup());
if (mode === 'info') {
  fs.writeFileSync(path.join(HERE, 'out', 'cues.json'), JSON.stringify(await page.evaluate(() => window.cues)));
  console.log(JSON.stringify(await page.evaluate(() => window.simInfo)));
} else if (mode === 'stills') {
  if (process.env.CLEAN) await page.evaluate(() => window.CLEAN = true);
  for (const t of a.split(',')) { await page.evaluate(t => window.renderAt(t), +t); await page.screenshot({ path: path.join(HERE, 'out', 'stills', `s_${t}.jpg`), type: 'jpeg', quality: 85 }); }
} else if (mode === 'thumb') {
  await page.evaluate(s => { window.CLEAN = true; window.TCAM = s; window.renderAt(s.t); }, THUMB);
  await page.screenshot({ path: path.join(HERE, 'out', process.env.THUMB_OUT || 'thumb.jpg'), type: 'jpeg', quality: 92 });
} else {
  const f0 = +a, f1 = +b, dst = path.resolve(out), tmp = dst.replace(/\.mp4$/, '.tmp.mp4');
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', '30', tmp], { stdio: ['pipe', 'inherit', 'inherit'] });
  const t0 = Date.now();
  for (let f = f0; f < f1; f++) {
    await page.evaluate(t => window.renderAt(t), f / 30);
    const buf = await page.screenshot({ type: 'jpeg', quality: 92 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 60 === 0) console.log(path.basename(dst), f, ((Date.now() - t0) / (f - f0 + 1)).toFixed(0) + ' ms/frame');
  }
  ff.stdin.end();
  if (await new Promise(r => ff.on('close', r)) === 0) fs.renameSync(tmp, dst);
}
await browser.close(); srv.close();
