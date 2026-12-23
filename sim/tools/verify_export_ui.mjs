// UI check of the "Export 3D for SketchUp" section in a build (default: the single HTML, file://): open the section,
// click each button, capture the downloads, check the DAE header / GLB magic / STL size, screenshot the panel.
// node tools/verify_export_ui.mjs [path/to/pinrose_gallery_sim.html] [screenshot.png]
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const HTML = process.argv[2] || new URL('../dist-single/pinrose_gallery_sim.html', import.meta.url).pathname;
const SHOT = process.argv[3] || new URL('../docs/export/panel_export_3d.png', import.meta.url).pathname;
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: 1500, height: 950 }, acceptDownloads: true })).newPage();
const logs = [];
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
page.on('console', (m) => { if (m.type() === 'error') logs.push(m.text()); });
await page.goto('file://' + HTML);
await page.waitForFunction(() => document.body.classList.contains('ready'), null, { timeout: 40000 });
await page.waitForTimeout(800);
let fails = 0;
const ok = (n, c, x = '') => { if (!c) fails++; console.log((c ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); };
const sec = page.locator('details.sec', { has: page.locator('summary', { hasText: 'Export 3D for SketchUp' }) });
await sec.locator('summary').click();
await sec.scrollIntoViewIfNeeded();
const grab = async (label) => {
  const [dl] = await Promise.all([page.waitForEvent('download', { timeout: 60000 }), sec.locator('button', { hasText: label }).first().click()]);
  const p = await dl.path();
  return { name: dl.suggestedFilename(), buf: fs.readFileSync(p) };
};
const dae = await grab('Export 3D for SketchUp');
const head = dae.buf.subarray(0, 1200).toString();
ok('button "Export 3D for SketchUp (.dae)" downloads a COLLADA file in metres, Z up', dae.name.endsWith('.dae') && head.includes('<unit meter="1" name="meter"/>') && head.includes('<up_axis>Z_UP</up_axis>'), `${dae.name} ${(dae.buf.length / 1e6).toFixed(2)} MB`);
const s = dae.buf.toString();
const groups = [...s.matchAll(/<node id="n\d+_[^"]*" name="([^"]+)">\n/g)].map((m) => m[1]);
ok('top-level groups by category', ['Walls', 'Floor', 'CeilingGrid', 'Sockets', 'Channel_thick_17x30', 'Channel_thin_17x17'].every((g) => groups.includes(g)) && groups.some((g) => g.startsWith('Pinrose_')), groups.join(', '));
const glb = await grab('GLB');
ok('GLB button downloads a binary glTF', glb.name.endsWith('.glb') && glb.buf.subarray(0, 4).toString() === 'glTF', `${glb.name} ${(glb.buf.length / 1e6).toFixed(2)} MB`);
const stl = await grab('STL');
const ntri = stl.buf.readUInt32LE(80);
ok('STL button downloads a binary STL (one mesh, mm)', stl.name.endsWith('.stl') && stl.buf.length === 84 + 50 * ntri && ntri > 100000, `${stl.name} ${ntri} triangles`);
// ceiling checkbox adds the Ceiling group
await sec.locator('label', { hasText: 'Ceiling planes' }).locator('input').check();
const dae2 = await grab('Export 3D for SketchUp');
ok('"Ceiling planes" adds the Ceiling group', /name="Ceiling">\n/.test(dae2.buf.toString()) && !/name="Ceiling">\n/.test(s));
await sec.locator('label', { hasText: 'Ceiling planes' }).locator('input').uncheck();
await page.waitForTimeout(3500); // toast gone
await sec.evaluate((e) => e.scrollIntoView({ block: 'center' }));
await page.screenshot({ path: SHOT });
ok('no page errors', logs.length === 0, logs.slice(0, 3).join(' | '));
console.log(fails ? `${fails} FAIL` : 'ALL PASS');
await browser.close();
process.exitCode = fails ? 1 : 0;
