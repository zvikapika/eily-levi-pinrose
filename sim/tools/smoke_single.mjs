import { chromium } from 'playwright-core';
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 800 } })).newPage();
const logs = [];
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
page.on('console', (m) => { if (m.type() === 'error') logs.push(m.text()); });
await page.goto('file://' + process.argv[2]);
await page.waitForFunction(() => document.body.classList.contains('ready'), null, { timeout: 30000 });
await page.waitForTimeout(800);
const r = await page.evaluate(() => {
  const s = __sim, V = s.v4;
  const grid = () => { const R = V.readout(), C = V.check(); return { version: s.app.versionName, v5: V.v5, on: V.state.on, sponge: s.sponge.state.on, lines: V.lines.length, units: s.units.units.length, total: R.total.toFixed(1), thin: R.thin.toFixed(1), thick: R.thick.toFixed(1), nThick: R.nThick, onChannel: C.n - C.bad.length, minEndMm: C.minEndMm, stubs: V.stubs.count, types: V.typeCounts(s.units.units).by }; };
  // opens on Version 5: v15 covers per type, the channel into the notches, thick ceiling-grid lines
  const C5 = V.check();
  const v5 = { ...grid(), v15On: s.units.v15On, v15: Object.fromEntries(Object.entries(s.units.v15).map(([t, m]) => [t, m.count])), maxEndMm: Math.max(...C5.units.map((u) => u.endDistMm)), gaps: [...V.unitGaps().byLine.values()].flat().length };
  const o = JSON.parse(localStorage.getItem('pinrose.versions'));
  // Version 4 (7 printed types, stubs) still opens
  s.app.openVersion('Version 4 square grid', o['Version 4 square grid'].json);
  const v4 = { ...grid(), v15On: s.units.v15On };
  // Version 3 (sponge grid) still opens, seated on its channels
  s.app.openVersion('Version 3 sponge grid', o['Version 3 sponge grid'].json);
  const SC = s.sponge.seatCheck(s.units);
  const v3 = { gridOn: V.state.on, sponge: s.sponge.state.on, units: s.units.units.length, seatCheck: { n: SC.n, crossBoth: SC.units.every((u) => u.sides.every((x) => x.cross && x.onSeg && x.rendered)) } };
  return { v5, v4, v3, versions: Object.keys(o) };
});
console.log(JSON.stringify(r), logs.length ? logs : 'no errors');
await browser.close();
