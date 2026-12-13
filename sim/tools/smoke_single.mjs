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
  const grid = () => { const R = V.readout(), C = V.check(); return { version: s.app.versionName, cont: V.cont, on: V.state.on, sponge: s.sponge.state.on, lines: V.lines.length, units: s.units.units.length, wall: R.wall.toFixed(1), ceiling: R.ceiling.toFixed(1), floor: R.floor.toFixed(1), total: R.total.toFixed(1), onChannel: C.n - C.bad.length, minEndMm: C.minEndMm, stubs: V.stubs.count }; };
  // opens on Version 5: v9 cover, the channel straight through, continuous |tilt| <= 20
  const T = V.tiltStats(s.units.units);
  const v5 = { ...grid(), tilt: { min: T.min, max: T.max, mean: +T.mean.toFixed(2), over: T.over.length } };
  const o = JSON.parse(localStorage.getItem('pinrose.versions'));
  // Version 4 (7 printed types) still opens
  s.app.openVersion('Version 4 square grid', o['Version 4 square grid'].json);
  const v4 = { ...grid(), types: V.typeCounts(s.units.units).by };
  // Version 3 (sponge grid) still opens, seated on its channels
  s.app.openVersion('Version 3 sponge grid', o['Version 3 sponge grid'].json);
  const SC = s.sponge.seatCheck(s.units), SR = s.sponge.readout();
  const v3 = { v4on: V.state.on, sponge: s.sponge.state.on, units: s.units.units.length, seatCheck: { n: SC.n, crossBoth: SC.units.every((u) => u.sides.every((x) => x.cross && x.onSeg && x.rendered)), minThin: SC.minThin }, thick: SR.wallThick.toFixed(1), thin: SR.wallThin.toFixed(1) };
  return { v5, v4, v3, versions: Object.keys(o) };
});
console.log(JSON.stringify(r), logs.length ? logs : 'no errors');
await browser.close();
