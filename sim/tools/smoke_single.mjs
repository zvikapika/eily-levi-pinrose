import { chromium } from 'playwright-core';
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 800 } })).newPage();
const logs = [];
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
page.on('console', (m) => { if (m.type() === 'error') logs.push(m.text()); });
await page.goto('file://' + process.argv[2]);
await page.waitForFunction(() => document.body.classList.contains('ready'), null, { timeout: 30000 });
const r = await page.evaluate(() => {
  const s = __sim, V = s.v4;
  // opens on Version 4: square grid + spill, 50 Pinroses on the 7 printed types
  const R = V.readout(), C = V.check();
  const v4 = { version: s.app.versionName, on: V.state.on, sponge: s.sponge.state.on, lines: V.lines.length, units: s.units.units.length, wall: R.wall.toFixed(1), ceiling: R.ceiling.toFixed(1), floor: R.floor.toFixed(1), total: R.total.toFixed(1), onChannel: C.n - C.bad.length, minEndMm: C.minEndMm, types: V.typeCounts(s.units.units).by, stubs: V.stubs.count };
  // Version 3 (sponge grid) still opens, seated on its channels
  const o = JSON.parse(localStorage.getItem('pinrose.versions'));
  s.app.openVersion('Version 3 sponge grid', o['Version 3 sponge grid'].json);
  const SC = s.sponge.seatCheck(s.units), SR = s.sponge.readout();
  const v3 = { v4on: V.state.on, sponge: s.sponge.state.on, units: s.units.units.length, seatCheck: { n: SC.n, crossBoth: SC.units.every((u) => u.sides.every((x) => x.cross && x.onSeg && x.rendered)), minThin: SC.minThin }, thick: SR.wallThick.toFixed(1), thin: SR.wallThin.toFixed(1) };
  return { v4, v3 };
});
console.log(JSON.stringify(r), logs.length ? logs : 'no errors');
await browser.close();
