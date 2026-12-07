// node render.mjs info                     -> out/cues.json (sound cues for mix.py)
// node render.mjs stills 0.5,1.1,2.4       -> out/stills/s_<t>.jpg
// node render.mjs video 0 96 out/p1.mp4    -> frames [0, 96) as H.264 (run two halves in parallel on 2 cores)
// node render.mjs pos 1,2               -> rig and camera positions (debug)
// node render.mjs post                     -> out/post.png, a 1080x1080 community-post image (POST='{...}', see below)
// node render.mjs thumb                    -> out/thumb.jpg (no captions; THUMB='{"t":..,"p":[..],"l":[..],"fov":..}' for its own camera)
import { spawn } from 'child_process';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { serve } from './serve.mjs';
const HERE = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.dirname(HERE);
const CHROME = process.env.CHROME || '/usr/bin/google-chrome';
const PW = process.env.PLAYWRIGHT || '/opt/npm-tools/node_modules/playwright/index.mjs';
const { chromium } = await import(PW);
const [, , mode, a, b, out] = process.argv;
fs.mkdirSync(path.join(HERE, 'out', 'stills'), { recursive: true });
const srv = await serve(ROOT);
const browser = await chromium.launch({ executablePath: CHROME, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
page.on('pageerror', e => console.log('ERR', e.message));
page.on('console', m => { if (m.type() === 'error') console.log('console', m.text()); });
await page.goto(srv.url + 'monty-hall/index.html');
await page.waitForFunction(() => window.setup);
await page.evaluate(() => window.setup());
if (mode === 'info') {
  fs.writeFileSync(path.join(HERE, 'out', 'cues.json'), JSON.stringify(await page.evaluate(() => window.cues)));
  console.log(JSON.stringify(await page.evaluate(() => window.info)));
} else if (mode === 'stills') {
  if (process.env.CLEAN) await page.evaluate(() => window.CLEAN = true);
  for (const t of a.split(',')) { await page.evaluate(t => window.renderAt(t), +t); await page.screenshot({ path: path.join(HERE, 'out', 'stills', `s_${t}.jpg`), type: 'jpeg', quality: 85 }); }
} else if (mode === 'pos') {
  for (const t of a.split(',')) console.log(t, await page.evaluate(t => { window.renderAt(t); const d = window.DBG(), o = {}; for (const [k, r] of Object.entries(d.rigs)) o[k] = r.visible ? [+r.position.x.toFixed(2), +r.position.z.toFixed(2)] : '-'; o.cam = d.camera.position.toArray().map(v => +v.toFixed(2)); return JSON.stringify(o); }, +t));
} else if (mode === 'post') {
  // a square community-post image, in colour: POST='{"t":..,"p":[..],"l":[..],"fov":..,"ext":..,"look":..,"y":..}'
  // ext: how far the wrong-door piston is out (its end rod at his back near 1.0); look: Steve looking back (0-1);
  // y: the top of the 1080x1080 crop in the 1080x1920 frame
  const po = JSON.parse(process.env.POST || '{"t":51.68}');
  await page.evaluate(s => { window.CLEAN = true; window.POST = s; if (s.p) window.TCAM = s; window.renderAt(s.t); }, po);
  const out = path.join(HERE, 'out', process.env.POST_OUT || 'post.png');
  await page.screenshot({ path: out, type: 'png', clip: { x: 0, y: po.y ?? 420, width: 1080, height: 1080 } });
  console.log(out);
} else if (mode === 'thumb') {
  const th = process.env.THUMB ? JSON.parse(process.env.THUMB) : { t: 0.9 };
  await page.evaluate(s => { window.CLEAN = true; window.TCOL = true; if (s.p) window.TCAM = s; window.renderAt(s.t); }, th);
  await page.screenshot({ path: path.join(HERE, 'out', 'thumb.jpg'), type: 'jpeg', quality: 92 });
} else {
  const f0 = +a, f1 = +b, dst = path.resolve(out), tmp = dst.replace(/\.mp4$/, '.tmp.mp4');
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', '30', tmp], { stdio: ['pipe', 'inherit', 'inherit'] });
  const t0 = Date.now();
  for (let f = f0; f < f1; f++) {
    await page.evaluate(t => window.renderAt(t), f / 30);
    const buf = await page.screenshot({ type: 'jpeg', quality: 92 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 30 === 0) console.log(path.basename(dst), f, ((Date.now() - t0) / (f - f0 + 1)).toFixed(0) + ' ms/frame');
  }
  ff.stdin.end();
  if (await new Promise(r => ff.on('close', r)) === 0) fs.renameSync(tmp, dst);
}
await browser.close(); srv.close();
