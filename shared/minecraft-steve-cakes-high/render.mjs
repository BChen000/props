import { chromium } from "playwright";
import { spawn } from "child_process";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const MODE = process.argv[2] || "video";
const HTML = process.env.HTML || path.join(HERE, "build", "steve_cakes.html");
const OUT = process.env.OUT || path.join(HERE, "build", MODE === "stills" ? "still" : "steve_cakes.mp4");
const FPS = +(process.env.FPS || 30);
const DUR = +(process.env.DUR || 5);
const STILLS = (process.env.STILLS || "0.3,2.5,4.6").split(",").map(Number);
const CHROME = process.env.CHROME || undefined;

const html = HTML, mode = MODE, out = OUT;
const threeSrc = fs.readFileSync(path.join(HERE, "node_modules/three/build/three.module.js"));
const browser = await chromium.launch({
  executablePath: CHROME,
  args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"],
});
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
page.on("console", (m) => { if (!m.text().includes("GL Driver")) console.log("page:", m.text()); });
page.on("pageerror", (e) => console.log("err:", e.message));
await page.route("https://cdn.jsdelivr.net/**", (r) => r.fulfill({ body: threeSrc, contentType: "application/javascript" }));
await page.goto("file://" + path.resolve(html) + "?render=1");
await page.waitForFunction(() => window.ready && window.renderAt, null, { timeout: 60000 });
const grab = (t) => page.evaluate((t) => { window.renderAt(t); return document.querySelector("canvas").toDataURL("image/jpeg", 0.92); }, t);
const buf = (d) => Buffer.from(d.split(",")[1], "base64");

if (mode === "stills") {
  for (const t of STILLS) fs.writeFileSync(`${out}_${t}.jpg`, buf(await grab(t)));
} else {
  const tmp = out.replace(/\.mp4$/, ".tmp.mp4");
  const ff = spawn("ffmpeg", ["-y", "-f", "image2pipe", "-framerate", String(FPS), "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp], { stdio: ["pipe", "ignore", "inherit"] });
  for (let i = 0; i < Math.round(FPS * DUR); i++) {
    const ok = ff.stdin.write(buf(await grab(i / FPS)));
    if (!ok) await new Promise((r) => ff.stdin.once("drain", r));
  }
  ff.stdin.end();
  const code = await new Promise((r) => ff.on("close", r));
  if (code === 0) fs.renameSync(tmp, out);
  console.log("ffmpeg exit", code);
}
await browser.close();
