// Generate the SketchUp files from the default Version 7 layouts (the same code as the in-sim "Export 3D for SketchUp"
// button, src/export3d.js): sim/export/pinrose_V7.dae / .glb and pinrose_V7_3Ddemo.dae / .glb (+ stats json).
// `npm run dev` first (port 5178), then: node tools/export_sketchup.mjs
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const OUT = new URL('../export/', import.meta.url).pathname;
fs.mkdirSync(OUT, { recursive: true });
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 900 } })).newPage();
page.on('pageerror', (e) => console.log('pageerror', e.message));
page.on('console', (m) => { if (m.type() === 'error') console.log('console', m.text()); });
const URL0 = process.env.SIM_URL || 'http://127.0.0.1:5178/';
const boot = async () => { await page.waitForFunction(() => document.body.classList.contains('ready'), null, { timeout: 40000 }); await page.waitForTimeout(900); };
await page.goto(URL0); await boot();
// fresh: the Version 7 files as shipped (not a saved / edited copy in this browser profile)
await page.evaluate(() => { const o = JSON.parse(localStorage.getItem('pinrose.versions') || '{}'); for (const k of Object.keys(o)) if (k.startsWith('Version 7')) delete o[k]; localStorage.setItem('pinrose.versions', JSON.stringify(o)); });
await page.reload(); await boot();

const opts = { ceiling: false, lights: false, printed: true };
for (const [name, demo] of [['pinrose_V7', false], ['pinrose_V7_3Ddemo', true]]) {
  const r = await page.evaluate(async ({ demo, opts }) => {
    const s = __sim;
    if (demo) s.openVersion7Demo(); else s.openVersion7();
    await new Promise((res) => setTimeout(res, 400));
    const model = s.export3DModel(opts);
    const dae = s.exportLib.modelToDAE(model);
    const glb = new Uint8Array(await s.exportLib.modelToGLB(model));
    let bin = ''; for (let i = 0; i < glb.length; i += 0x8000) bin += String.fromCharCode(...glb.subarray(i, i + 0x8000));
    const units = s.units.units.filter((u) => !u.hidden);
    const types = {}; for (const u of units) types[u.tilt] = (types[u.tilt] ?? 0) + 1;
    return { ver: s.app.versionName, dae, glb: btoa(bin), stats: s.exportLib.modelStats(model), other: model.other,
      expect: { units: units.length, types, lines: s.v4.lines.length, paths: s.space.paths.length, segs3d: s.space.paths.reduce((a, p) => a + p.nodes.length - 1, 0),
        thick: s.v4.lines.filter((l) => s.v4.isThick(l)).length, H: s.room.wallHeight, bounds: s.room.bounds(),
        sockets: s.room.features.filter((f) => f.type === 'socket').length, ceilGrid: s.grid.ceil.children.length,
        pathList: s.space.paths.map((p) => ({ id: p.id, kind: p.kind, nodes: p.nodes, dims: s.space.dims(p) })),
        lineDims: Object.fromEntries(s.v4.lines.map((l) => [l.id, s.v4.dims(l)])),
        floorPolygon: s.room.data.floorPolygon } };
  }, { demo, opts });
  fs.writeFileSync(OUT + name + '.dae', r.dae);
  fs.writeFileSync(OUT + name + '.glb', Buffer.from(r.glb, 'base64'));
  fs.writeFileSync(OUT + name + '.stats.json', JSON.stringify({ version: r.ver, opts, stats: r.stats, other: r.other, expect: r.expect }, null, 1));
  console.log(name, r.ver, `dae ${(r.dae.length / 1e6).toFixed(2)} MB, glb ${(Buffer.from(r.glb, 'base64').length / 1e6).toFixed(2)} MB`, JSON.stringify(r.stats), 'other:', r.other);
}
await browser.close();
