// Re-import the SketchUp exports with three's ColladaLoader (a second, independent COLLADA reader) and render preview
// PNGs of what came back: sim/docs/export/<name>_overview.png, _corner.png, _pinrose.png (+ counts / bbox to stdout).
// `npm run dev` first (port 5178), then: node tools/preview_export.mjs
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const OUT = new URL('../docs/export/', import.meta.url).pathname;
fs.mkdirSync(OUT, { recursive: true });
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: 1600, height: 1000 } })).newPage();
page.on('pageerror', (e) => console.log('pageerror', e.message));
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') console.log('console', m.text().slice(0, 200)); });
const URL0 = process.env.SIM_URL || 'http://127.0.0.1:5178/';
await page.goto(URL0 + 'tools/preview_export.html');
let fails = 0;
for (const name of ['pinrose_V7', 'pinrose_V7_3Ddemo']) {
  const r = await page.evaluate((n) => window.loadDae(`/export/${n}.dae`), name);
  console.log(name, JSON.stringify(r));
  const ok = r.cats.Walls === 8 && r.cats.Floor === 1 && r.pinroses === 60 && Math.abs(r.floor[0] - 18.404) < 1e-3 && Math.abs(r.floor[1] - 10.799) < 1e-3 && Math.abs(r.wallH - 2.86) < 1e-4;
  if (!ok) fails++;
  console.log((ok ? 'PASS' : 'FAIL') + ` ColladaLoader re-import: 8 walls, floor ${r.floor.map((v) => v.toFixed(3)).join(' x ')} m, walls ${r.wallH.toFixed(3)} m high, ${r.pinroses} Pinroses, ${r.meshes} meshes`);
  for (const view of ['overview', 'corner', 'pinrose']) {
    await page.evaluate((v) => window.view(v), view);
    await page.waitForTimeout(300);
    await page.screenshot({ path: `${OUT}${name}_${view}.png` });
  }
}
await browser.close();
process.exitCode = fails ? 1 : 0;
