const SETTINGS = {
  jar: process.env.JAR || process.argv[2],
  out: process.env.OUT || 'out',
  chrome: process.env.CHROME || '/usr/bin/google-chrome',
  stills: process.env.STILLS || '',
};

const puppeteer = require('puppeteer-core');
const fs = require('fs');
const path = require('path');
const HERE = __dirname;

const CDN = [
  ['https://cdn.jsdelivr.net/npm/three@0.170.0/', path.join(HERE, 'node_modules/three/')],
  ['https://cdn.jsdelivr.net/npm/mp4-muxer@5.2.2/', path.join(HERE, 'node_modules/mp4-muxer/')],
];

(async () => {
  if (!SETTINGS.jar) { console.error('usage: node render.js <minecraft.jar>   (or JAR=...)'); process.exit(2); }
  const out = path.resolve(HERE, SETTINGS.out);
  fs.mkdirSync(out, { recursive: true });
  const browser = await puppeteer.launch({
    executablePath: SETTINGS.chrome,
    headless: true,
    args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
  });
  const page = await browser.newPage();
  page.on('pageerror', e => console.error('[page]', e.message));
  await page.setRequestInterception(true);
  page.on('request', req => {
    const u = req.url();
    const hit = CDN.find(([p]) => u.startsWith(p));
    if (hit) {
      return req.respond({
        status: 200,
        contentType: 'application/javascript',
        headers: { 'Access-Control-Allow-Origin': '*' },
        body: fs.readFileSync(path.join(hit[1], u.slice(hit[0].length))),
      });
    }
    if (u.startsWith('http')) return req.abort();
    req.continue();
  });
  const cdp = await browser.target().createCDPSession();
  await cdp.send('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: out });

  await page.goto('file://' + path.join(HERE, 'cake-bridge.html'));
  await (await page.$('#file')).uploadFile(path.resolve(SETTINGS.jar));
  await page.waitForFunction(() => !document.getElementById('bar').hidden || /Not found|not a/.test(document.getElementById('err').textContent), { timeout: 120000 });
  const err = await page.$eval('#err', e => e.textContent);
  if (/Not found|not a/.test(err)) { console.error(err); process.exit(1); }

  if (SETTINGS.stills) {
    for (const t of SETTINGS.stills.split(',').map(Number)) {
      const url = await page.evaluate(t => { window.renderAt(t); return document.getElementById('c').toDataURL('image/jpeg', 0.92); }, t);
      const f = path.join(out, `still_${t.toFixed(2)}.jpg`);
      fs.writeFileSync(f, Buffer.from(url.split(',')[1], 'base64'));
      console.log(f);
    }
  } else {
    const t0 = Date.now();
    await page.click('#render');
    await page.waitForFunction(() => /Saved|Failed/.test(document.getElementById('status').textContent), { timeout: 1800000, polling: 1000 });
    console.log(await page.$eval('#status', e => e.textContent), `${((Date.now() - t0) / 1000).toFixed(0)} s`);
    await new Promise(r => setTimeout(r, 3000));
    console.log(path.join(out, 'steve-cake-bridge.mp4'));
  }
  await browser.close();
})();
