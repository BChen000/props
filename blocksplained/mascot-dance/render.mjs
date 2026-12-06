// node render.mjs info                     -> length and frame count
// node render.mjs stills 0.5,2.6,3.5       -> out/stills/s_<t>.jpg
// node render.mjs sheet                    -> out/stills/sheet_<i>.jpg, one frame per half beat (pose check)
// node render.mjs video 0 252 out/p.mp4    -> frames [0, 252) as H.264 (run two halves in parallel on 2 cores)
// node render.mjs thumb                    -> out/thumb.jpg (THUMB='{"t":2.8}' picks the moment)
// SKIN=path/to/skin.png picks another 64x64 skin (path relative to this folder)
import { spawn } from 'child_process';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { serve } from './serve.mjs';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const CHROME = process.env.CHROME || '/usr/bin/google-chrome';
const PW = process.env.PLAYWRIGHT || '/opt/npm-tools/node_modules/playwright/index.mjs';
const THUMB = process.env.THUMB ? JSON.parse(process.env.THUMB) : { t: 2.8 };
const { chromium } = await import(PW);
const [, , mode, a, b, out] = process.argv;
fs.mkdirSync(path.join(HERE, 'out', 'stills'), { recursive: true });
const root = path.resolve(HERE, '..');
const srv = await serve(root);
const browser = await chromium.launch({ executablePath: CHROME, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
page.on('pageerror', e => console.log('ERR', e.message));
const q = process.env.SKIN ? '?skin=' + encodeURIComponent(process.env.SKIN) : '';
await page.goto(srv.url + path.basename(HERE) + '/index.html' + q);
await page.waitForFunction(() => window.setup);
await page.evaluate(() => window.setup());
const info = await page.evaluate(() => window.info);
if (mode === 'info') {
  console.log(JSON.stringify(info));
} else if (mode === 'stills') {
  for (const t of a.split(',')) { await page.evaluate(t => window.renderAt(t), +t); await page.screenshot({ path: path.join(HERE, 'out', 'stills', `s_${t}.jpg`), type: 'jpeg', quality: 85 }); }
} else if (mode === 'sheet') {
  const step = 60 / info.BPM / 2;
  for (let i = 0; i * step < info.DUR; i++) { await page.evaluate(t => window.renderAt(t), i * step); await page.screenshot({ path: path.join(HERE, 'out', 'stills', `sheet_${String(i).padStart(2, '0')}.jpg`), type: 'jpeg', quality: 70 }); }
} else if (mode === 'thumb') {
  await page.evaluate(s => window.renderAt(s.t), THUMB);
  await page.screenshot({ path: path.join(HERE, 'out', process.env.THUMB_OUT || 'thumb.jpg'), type: 'jpeg', quality: 92 });
} else {
  const f0 = +a, f1 = +b, dst = path.resolve(out), tmp = dst.replace(/\.mp4$/, '.tmp.mp4');
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(info.FPS), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', String(info.FPS), tmp], { stdio: ['pipe', 'inherit', 'inherit'] });
  const t0 = Date.now();
  for (let f = f0; f < f1; f++) {
    await page.evaluate(t => window.renderAt(t), f / info.FPS);
    const buf = await page.screenshot({ type: 'jpeg', quality: 93 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 30 === 0) console.log(path.basename(dst), f, ((Date.now() - t0) / (f - f0 + 1)).toFixed(0) + ' ms/frame');
  }
  ff.stdin.end();
  if (await new Promise(r => ff.on('close', r)) === 0) fs.renameSync(tmp, dst);
}
await browser.close(); srv.close();
