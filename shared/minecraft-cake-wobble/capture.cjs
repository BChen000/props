let pw; try { pw = require("playwright"); } catch (e) { pw = require(process.env.PLAYWRIGHT || "/opt/npm-tools/node_modules/playwright"); }
const { chromium } = pw;
const http = require('http');
const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

const [, , htmlPath, threeDir, mode, out, ...times] = process.argv;

(async () => {
  const server = http.createServer((req, res) => {
    if (req.url.startsWith('/scene.html')) { res.writeHead(200, { 'content-type': 'text/html' }); res.end(fs.readFileSync(htmlPath)); }
    else { res.writeHead(404); res.end(); }
  }).listen(8765);
  const browser = await chromium.launch({
    executablePath: process.env.CHROME || "/usr/bin/google-chrome",
    args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
  });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  page.on('console', m => console.log('page:', m.text()));
  page.on('pageerror', e => console.log('pageerror:', e.message));
  await page.route('https://cdn.jsdelivr.net/**', route => {
    const file = path.join(threeDir, path.basename(new URL(route.request().url()).pathname));
    route.fulfill({ status: 200, contentType: 'application/javascript', headers: { 'access-control-allow-origin': '*' }, body: fs.readFileSync(file, 'utf8') });
  });
  const t0 = Date.now();
  await page.goto('http://localhost:8765/scene.html?capture=1');
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 180000 });
  console.log('ready in', Date.now() - t0, 'ms');
  const grab = async t => Buffer.from((await page.evaluate(tt => window.__render(tt), t)).split(',')[1], 'base64');
  if (mode === 'stills') {
    for (const t of times) {
      const s = Date.now();
      fs.writeFileSync(path.join(out, `still_${t}.jpg`), await grab(+t));
      console.log('still', t, Date.now() - s, 'ms');
    }
  } else {
    const tmp = out.replace(/\.mp4$/, '.part.mp4');
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(process.env.FPS || 30), '-c:v', 'mjpeg', '-i', 'pipe:0',
      '-c:v', 'libx264', '-crf', String(process.env.CRF || 18), '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], { stdio: ['pipe', 'inherit', 'inherit'] });
    const closed = new Promise(r => ff.on('close', r));
    const N = Math.round(+(process.env.FPS || 30) * +(process.env.DUR || 5));
    for (let f = 0; f < N; f++) {
      const buf = await grab(f / +(process.env.FPS || 30));
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (f % 30 === 0) console.log('frame', f, Date.now() - t0, 'ms');
    }
    ff.stdin.end();
    const code = await closed;
    if (code !== 0) throw new Error('ffmpeg exit ' + code);
    fs.renameSync(tmp, out);
    console.log('done', out, Date.now() - t0, 'ms');
  }
  await browser.close();
  server.close();
})().catch(e => { console.error(e); process.exit(1); });
