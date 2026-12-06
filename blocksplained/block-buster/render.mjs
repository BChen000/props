// node render.mjs                -> out/front.png, out/three_quarter.png, out/side.png, out/back.png (hero pose, holding the piston)
// node render.mjs '?head=1.4' b_  -> the same with a URL option and a file prefix
// node render.mjs ref             -> out/ref_front.png: orthographic front view at the reference picture's scale (7.5 px a voxel)
import http from 'http'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const { chromium } = await import(process.env.PLAYWRIGHT || '/opt/npm-tools/node_modules/playwright/index.mjs');
const T = { '.html': 'text/html', '.js': 'text/javascript', '.png': 'image/png' };
const srv = http.createServer((q, s) => { const f = path.join(HERE, '..', decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { if (e) { s.writeHead(404); return s.end(); } s.writeHead(200, { 'Content-Type': T[path.extname(f)] || 'application/octet-stream' }); s.end(d); }); }).listen(0);
const port = srv.address().port;
const ref = process.argv[2] === 'ref', V = ref ? '' : (process.argv[2] || ''), TAG = process.argv[3] || '';
const b = await chromium.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const pg = await b.newPage({ viewport: ref ? { width: 500, height: 606 } : { width: 800, height: 1000 } }); pg.on('pageerror', e => console.log('ERR', e.message));
await pg.goto(`http://localhost:${port}/block-buster/preview.html${V}`); await pg.waitForFunction(() => window.ready);
fs.mkdirSync(path.join(HERE, 'out'), { recursive: true });
if (ref) { await pg.evaluate(() => window.shot(0, 'ref')); await pg.screenshot({ path: path.join(HERE, 'out', 'ref_front.png') }); }
else for (const [n, yaw] of [['front', 0], ['three_quarter', -0.6], ['side', 1.5708], ['back', 3.1416]]) { await pg.evaluate(y => window.shot(y), yaw); await pg.screenshot({ path: path.join(HERE, 'out', TAG + n + '.png') }); }
await b.close(); srv.close(); console.log('rendered');
