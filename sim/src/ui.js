// Side panel: view, selection + unit properties + bulk ops, room, lighting, layout I/O.
import { generateLayout, layoutToJSON, parseLayout, layoutToCSV, download, GEN_DEFAULTS } from './layout.js';

const h = (tag, attrs = {}, ...kids) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'class') e.className = v;
    else if (k in e && typeof v !== 'string') e[k] = v;
    else e.setAttribute(k, v);
  }
  for (const c of kids.flat()) if (c != null) e.append(c instanceof Node ? c : document.createTextNode(String(c)));
  return e;
};

function section(title, open = true) {
  const body = h('div', { class: 'sec-body' });
  const d = h('details', { class: 'sec' }, h('summary', {}, title), body);
  d.open = open;
  return { el: d, body };
}

// slider + number box pair; onChange(value)
function numRow(label, { min, max, step = 1, value, onChange, unit = '' }) {
  const range = h('input', { type: 'range', min, max, step });
  const num = h('input', { type: 'number', min, max, step, class: 'num' });
  const row = h('label', { class: 'row' }, h('span', { class: 'lbl' }, label), range, num, unit ? h('span', { class: 'unit' }, unit) : null);
  const set = (v, mixed = false) => {
    range.value = v;
    num.value = mixed ? '' : v;
    num.placeholder = mixed ? 'mixed' : '';
  };
  range.addEventListener('input', () => { num.value = range.value; num.placeholder = ''; onChange(+range.value); });
  num.addEventListener('change', () => { if (num.value !== '') { range.value = num.value; onChange(+num.value); } });
  set(value ?? min);
  return { row, range, num, set, setRange(mn, mx) { range.min = num.min = mn; range.max = num.max = mx; } };
}

export function buildUI(app) {
  const { room, units, lighting } = app;
  const panel = document.getElementById('panel');
  panel.innerHTML = '';
  const ui = {};

  // ---------------------------------------------------------------- view
  {
    const s = section('View');
    const btns = {};
    const bar = h('div', { class: 'seg' },
      ...['overview', 'walk', 'plan', 'wall'].map((m) => (btns[m] = h('button', { onclick: () => app.setMode(m), title: `key ${['overview', 'walk', 'plan', 'wall'].indexOf(m) + 1}` }, { overview: 'All (overview)', walk: 'Walk', plan: 'Plan', wall: 'One wall' }[m]))));
    const wallPick = h('select', { onchange: () => app.viewWall(wallPick.value) });
    ui.refreshWallPick = () => { wallPick.innerHTML = ''; for (const id of app.wallList()) { const w = room.wall(id); wallPick.append(h('option', { value: id }, `${id} — ${w.label} (${Math.round(w.length)} cm)`)); } if (app.currentWall) wallPick.value = app.currentWall; };
    ui.refreshWallPick();
    const wallRow = h('div', { class: 'row' },
      h('button', { onclick: () => { const L = app.wallList(); app.viewWall(L[(L.indexOf(app.currentWall ?? L[0]) - 1 + L.length) % L.length]); }, title: 'previous wall ( [ )' }, '◀'),
      wallPick,
      h('button', { onclick: () => { const L = app.wallList(); app.viewWall(L[(L.indexOf(app.currentWall ?? L[L.length - 1]) + 1) % L.length]); }, title: 'next wall ( ] )' }, '▶'));
    ui.setWall = (id) => { wallPick.value = id; };
    const help = h('div', { class: 'help' });
    ui.setMode = (m) => {
      for (const [k, b] of Object.entries(btns)) b.classList.toggle('on', k === m);
      help.innerHTML = {
        overview: 'Drag: turn around · wheel / pinch: zoom toward the cursor · W A S D / arrows: slide (shift = faster), Q / E: down / up · right-drag or shift-drag: slide · double-click a wall or the floor: bring that point to the centre · click a wall name: front view of that wall · click a unit: select · drag a unit: move it',
        walk: 'Click a spot on the floor: walk there (the view turns your way) · click a wall, door or unit: walk up to it and face it · drag: look around · wheel: step forward / back · WASD/arrows also walk',
        plan: 'Drag on empty floor: box select (shift: add) · click/shift-click a dot: select · drag a dot: slide along walls · right-drag: pan · wheel: zoom',
        wall: 'Front view of one wall: drag units on it · draw lines (L) · right-drag: pan · wheel: zoom · ◀ ▶ or [ ] = next wall · 1 = see everything again · tip: double-click a wall in the overview to open it here',
      }[m];
    };
    const ceil = h('input', { type: 'checkbox', onchange: (e) => app.setCeiling(e.target.checked) });
    ui.ceiling = ceil;
    const tone = numRow('Wall tone', { min: 0.2, max: 1, step: 0.01, value: room.wallTone, onChange: (v) => { room.setWallTone(v); app.autosave(); } });
    ui.wallTone = tone;
    s.body.append(bar, wallRow, help,
      h('label', { class: 'row chk' }, ceil, ' Ceiling (auto in walk mode)'),
      h('label', { class: 'row chk' }, h('input', { type: 'checkbox', checked: true, onchange: (e) => (app.cutaway = e.target.checked) }), ' Cutaway: see through walls facing away (overview)'),
      h('label', { class: 'row chk' }, h('input', { type: 'checkbox', checked: true, onchange: (e) => app.setUnitDots(e.target.checked) }), ' Locator dots behind units (overview)'),
      h('label', { class: 'row chk' }, h('input', { type: 'checkbox', checked: true, onchange: (e) => app.setLabels(e.target.checked) }), ' Wall names (overview + plan) — click a name to see that wall from the front'),
      tone.row,
      h('div', { class: 'btns' },
        h('button', { onclick: () => { room.setWallTone(1); tone.set(1); app.autosave(); } }, 'Walls light'),
        h('button', { onclick: () => { room.setWallTone(0.7); tone.set(0.7); app.autosave(); } }, 'Walls a bit darker'),
        h('button', { onclick: () => { room.setWallTone(0.45); tone.set(0.45); app.autosave(); } }, 'Walls dark')),
      h('div', { class: 'help' }, 'Darker walls make the white rails and the units stand out. Only the look changes — the wall colour itself stays.'),
    );
    panel.append(s.el);
  }

  // ---------------------------------------------------------------- Version 4: square grid (channels + Pinroses)
  {
    const V = app.v4;
    const s = section('Version 4 / 5 / 6 — square grid (channels + Pinroses)', true);
    const title = s.el.querySelector('summary');
    const show = h('input', { type: 'checkbox', onchange: (e) => { if (e.target.checked) { app.sponge.set({ on: false }); app.setOldLinesVisible(false); } V.set({ on: e.target.checked }); app.units.refresh(); ui.refreshV4(); ui.refreshSponge?.(); app.autosave(); } });
    const hint = h('input', { type: 'checkbox', onchange: (e) => { V.set({ hint: e.target.checked }); app.autosave(); } });
    const readout = h('div', { class: 'info readout' });
    const types = h('div', { class: 'info readout' });
    const selInfo = h('div', { class: 'props' });
    const status = h('div', { class: 'help' });
    const chanBtn = h('button', { class: 'hi', onclick: () => app.v4SetTool(app.v4Tool === 'channel' ? null : 'channel') });
    const unitBtn = h('button', { class: 'hi', onclick: () => app.v4SetTool(app.v4Tool === 'unit' ? null : 'unit') });
    const surf = h('select', { onchange: () => { app.v4Surf = surf.value; app.v4Start = null; V.setPreview(null); } },
      h('option', { value: 'auto' }, 'walls + floor'), h('option', { value: 'ceiling' }, 'ceiling'));
    const file = h('input', { type: 'file', accept: '.json,application/json', style: 'display:none', onchange: async (e) => {
      const f = e.target.files[0]; if (!f) return;
      try { app.v4Import(await f.text()); } catch (err) { app.toast('Import failed: ' + err.message, true); }
      file.value = '';
    } });
    const open7Btn = h('button', { class: 'hi', onclick: () => app.openVersion7(false) }, 'Open Version 7 (measured space)');
    const open7dBtn = h('button', { onclick: () => app.openVersion7Demo(false) }, 'Open "Version 7 + 3D demo"');
    const open6Btn = h('button', { onclick: () => app.openVersion6(false) }, 'Open Version 6 (inner squares)');
    // Version 7: the decisions the grid was made with + what lies on a socket
    const v7Box = h('div', { class: 'info readout' });
    const openBtn = h('button', { onclick: () => app.openVersion5(false) }, 'Open Version 5 (v15 units)');
    const open4Btn = h('button', { onclick: () => app.openVersion4(false) }, 'Open Version 4');
    // Version 6: draw each Pinrose with its printed v17 cover (notches for the channel) instead of the uncut shell
    const printedChk = h('input', { type: 'checkbox', onchange: (e) => { V.set({ printed: e.target.checked }); app.units.refresh(); ui.refreshV4(); app.autosave(); } });
    const printedBox = h('label', { class: 'row chk', title: 'off = the uncut v17 shell (as Version 5); on = the real printed v17 cover of each type, with the notches the channel goes through' }, printedChk, ' Show the printed v17 covers (with the channel notches)');
    // Version 5: the dark lines (ceiling-grid lines down the walls, 40 / 310 runs, ceiling links) as thick channels
    const rebuildThick = () => { V.build(); app.units.refresh(); ui.refreshV4(); app.autosave(); };
    const thickChk = h('input', { type: 'checkbox', onchange: (e) => { V.state.thick = e.target.checked; rebuildThick(); } });
    const thickRange = h('input', { type: 'range', min: 17, max: 40, step: 1, oninput: (e) => { V.state.thickW = +e.target.value / 10; thickNum.value = e.target.value; rebuildThick(); } });
    const thickNum = h('input', { type: 'number', class: 'num', min: 17, max: 40, step: 1, onchange: (e) => { const v = Math.max(17, Math.min(40, +e.target.value || 30)); V.state.thickW = v / 10; thickRange.value = v; rebuildThick(); } });
    const thickBox = h('div', {},
      h('label', { class: 'row chk', title: 'the ceiling-grid lines continued down the walls, the 40 / 310 cm runs and the short ceiling links' }, thickChk, ' Thick dark lines (ceiling-grid connection)'),
      h('label', { class: 'row', title: 'width of the thick channels (depth off the wall / ceiling stays 17 mm)' }, h('span', { class: 'lbl' }, 'Thick width'), thickRange, thickNum, h('span', { class: 'unit' }, 'mm')));
    const resetBtn = h('button', { onclick: () => { const n = V.state.ver ?? 4; if (confirm(`Start Version ${n} again from the original grid file? (your changes to it are replaced)`)) app.openGridVersion(n, true); } }, 'Reset to the original');
    const keepHelp = h('div', { class: 'help' });
    const f2 = (v) => v.toFixed(1);
    const sgn = (t) => (t > 0 ? '+' : t < 0 ? '−' : '') + Math.abs(t) + '°';
    ui.refreshV4 = () => {
      const on = !!V.state.on, v5 = V.v5, v6 = V.v6, nT = V.nTypes;
      title.textContent = !on ? 'Version 4–7 — square grid (channels + Pinroses)' : V.v7 ? 'Version 7 — measured space (real ceiling grid + sockets)' : v6 ? 'Version 6 — inner squares (60 Pinroses, 9 angles)' : v5 ? 'Version 5 — v15 units (7 angles) + thick ceiling-grid lines' : 'Version 4 — square grid (channels + Pinroses)';
      show.checked = on; hint.checked = !!V.state.hint; surf.value = app.v4Surf;
      open7Btn.style.display = on && V.v7 && app.versionName !== 'Version 7 + 3D demo' ? 'none' : '';
      open7dBtn.style.display = on && app.versionName === 'Version 7 + 3D demo' ? 'none' : '';
      open6Btn.style.display = on && v6 && !V.v7 ? 'none' : '';
      openBtn.style.display = on && v5 && !v6 ? 'none' : '';
      open4Btn.style.display = on && !v5 ? 'none' : '';
      thickBox.style.display = v5 ? '' : 'none';
      printedBox.style.display = v6 ? '' : 'none'; printedChk.checked = !!V.state.printed;
      thickChk.checked = !!V.state.thick; thickRange.value = thickNum.value = Math.round((V.state.thickW ?? 3) * 10);
      keepHelp.textContent = `Every change is kept in this browser under "${V.verName}" (Versions below). Versions 1–7 open from the list; only one version is drawn at a time.`;
      chanBtn.textContent = app.v4Tool === 'channel' ? '■ Stop adding channels (Esc)' : '+ Add channel';
      unitBtn.textContent = app.v4Tool === 'unit' ? '■ Stop adding Pinroses (Esc)' : '+ Add Pinrose';
      const R = V.readout();
      readout.innerHTML = `<table class="rt"><tr><th></th><th>m</th></tr>` +
        `<tr><td>Walls</td><td>${f2(R.wall)}</td></tr><tr><td>Ceiling</td><td>${f2(R.ceiling)}</td></tr><tr><td>Floor</td><td>${f2(R.floor)}</td></tr>` +
        `<tr class="tot"><td>Total</td><td>${f2(R.total)}</td></tr>` +
        (v5 ? (() => {
          const tw = Math.round((V.state.thickW ?? 3) * 10), td = Math.round((V.state.thickD ?? 1.7) * 10);
          const kinds = (o) => Object.entries(o).sort().map(([k, v]) => `${k} ${f2(v)}`).join(' · ');
          return `</table><table class="rt v5m"><tr><th>size</th><th>m</th><th>2 m lengths (+10%)</th></tr>` +
            `<tr><td>thin 17×17</td><td>${f2(R.thin)}</td><td>${R.thinBars}</td></tr>` +
            `<tr><td>thick ${tw}×${td} (${R.nThick} lines)</td><td>${f2(R.thick)}</td><td>${R.thickBars}</td></tr>` +
            (() => {
              // Version 7: the channels in free space, on their own line
              const S = app.space?.lengths?.() ?? { thin: 0, thick: 0, n: 0 };
              if (!V.v7 && !S.n) return `<tr class="tot"><td>Total</td><td>${f2(R.thin + R.thick)}</td><td>${R.totalBars}</td></tr></table>`;
              const bars = (x) => Math.ceil((x * 1.1) / 2 - 1e-9);
              const tThin = R.thin + S.thin, tThick = R.thick + S.thick;
              return `<tr><td>in the space (3D): thin</td><td>${f2(S.thin)}</td><td>${bars(S.thin)}</td></tr>` +
                `<tr><td>in the space (3D): thick</td><td>${f2(S.thick)}</td><td>${bars(S.thick)}</td></tr>` +
                `<tr class="tot"><td>Total thin / thick</td><td>${f2(tThin)} / ${f2(tThick)}</td><td>${bars(tThin)} / ${bars(tThick)}</td></tr>` +
                `<tr class="tot"><td>Total</td><td>${f2(tThin + tThick)}</td><td>${bars(tThin) + bars(tThick)}</td></tr></table>`;
            })() +
            `<span class="dim">thin m: ${kinds(R.byKind.thin)}<br>thick m: ${kinds(R.byKind.thick) || '—'}</span><br>`;
        })() : `<tr><td>+10% waste, 2 m lengths</td><td>${Math.ceil((R.total * 1.1) / 2)}</td></tr></table>`) +
        `<span class="dim">${R.n} channel pieces · ${v5 && V.state.thick ? 'dark ceiling-grid lines thick, the rest 17×17 mm white PVC' : 'all 17×17 mm white PVC'}</span>`;
      if (V.v7) {
        let rep = null; try { rep = app.socketReport(); } catch { rep = null; }
        const air = app.units.units.filter((u) => u.wall === 'AIR' && !u.hidden).length, fl = app.units.units.filter((u) => u.wall === 'FLOOR' && !u.hidden).length;
        const g = app.room.data;
        v7Box.style.display = '';
        v7Box.innerHTML = `<b>Measured space</b> (drawing Dec 2026): ceiling ${g.wallHeightCm} cm, ceiling grid at ${g.ceilingGrid?.heightCm} cm (profile 2.8 cm, 2 fields 1 m from the walls), entrance ${g.zones?.find((z) => z.ceilingCm)?.ceilingCm ?? '—'} cm (excluded).<br>` +
          `<b>Pinroses:</b> ${app.units.units.filter((u) => !u.hidden).length} (on walls ${app.units.units.filter((u) => !u.hidden && u.wall !== 'FLOOR' && u.wall !== 'CEIL' && u.wall !== 'AIR').length}, floor ${fl}, in the space ${air})<br>` +
          `<b>Decisions</b> (change them if you want): bottom thick run just above the sockets (centre ${V.state.rows?.wall?.[0] ?? '—'} cm, lower edge 2 cm above the plate tops at 45 cm, on every wall), top thick run 40 cm below the ceiling (${g.wallHeightCm - 40}); 3 thin rows between them, equal; verticals that would cross a socket start at the bottom run; thick verticals = every real ceiling-grid line continued onto the wall it reaches (+ the thick link on the ceiling from the grid to the wall); thin = each cell in 3×3; floor / ceiling spill as Version 5; entrance excluded; socket gaps read edge to edge from the corner.<br>` +
          (rep ? `<b>Sockets</b> ${rep.sockets} plates (22×17 cm, bottom 28 cm): ` +
            (rep.units.length ? `<span class="warn">${rep.units.length} Pinrose(s) on a socket: ${rep.units.map((x) => `${x.id} (${x.socket})`).join(', ')}</span>` : 'no Pinrose on a socket') +
            ` · channels over a socket: ${rep.channels.length ? rep.channels.map((x) => `${x.line} ${x.kind}${x.thick ? ' thick' : ''} (${x.socket})`).join(', ') : 'none'}` : '');
      } else v7Box.style.display = 'none';
      const T = V.typeCounts(app.units.units);
      let off = [];
      try { if (on && app.units.geos) off = V.free ? V.checkFree().bad : V.check().bad; } catch { off = []; }
      types.innerHTML = `<table class="rt"><tr><th>${v6 ? 'v17 printed type' : v5 ? 'v15 printed type' : 'printed type'}</th><th>Pinroses</th></tr>` +
        Object.entries(T.by).sort((a, b) => +a[0] - +b[0]).map(([t, n]) => `<tr><td>${sgn(+t)}</td><td>${n}</td></tr>`).join('') +
        `<tr class="tot"><td>Total</td><td>${T.n}</td></tr></table>` +
        (V.free ? (off.length ? `<span class="warn">${off.length} Pinrose(s) at an angle that is not one of the ${nT}: ${off.join(', ')}</span>` : `<span class="dim">Pinroses move freely (no channel needed); every one is turned to one of the ${nT} angles to the grid (type + 0 / 90 / 180 / 270°${v6 ? '; +50° and −40° point the same way but sit on the other line' : ''}). ${v6 && V.state.printed ? 'Drawn with the printed v17 covers.' : 'Drawn uncut (no notches).'}</span>`)
          : off.length ? `<span class="warn">${off.length} Pinrose(s) not on a channel: ${off.join(', ')}</span>` : `<span class="dim">every Pinrose sits on a channel (it passes through both straight sides)</span>`);
      const ga = (a) => Math.round((((a - 90 + 540) % 360) - 180) * 10) / 10;
      status.textContent = app.v4Tool === 'channel' ? (app.v4Start ? 'Click the end point (snaps to the 90 cm squares, straight only) · same point again or Esc = stop' : 'Click a start point on a wall, the floor or the ceiling (see "Clicks go to")')
        : app.v4Tool === 'unit' ? (V.free ? `Click anywhere on a wall, the floor or the ceiling: the Pinrose goes exactly there${v6 ? ' (its channel point - click on a line to put it on that line)' : ''} · tip at ${ga(app.v4Brush)}° to the grid, type ${sgn(V.typeOfAngle(app.v4Brush, app.v4BrushTilt))} (R / shift-R: next / previous angle) · F flips the tip side`
          : `Click on a channel: the Pinrose goes to the middle of that piece · tip at ${Math.round(((app.v4Brush - 90 + 540) % 360) - 180)}° (R / shift-R turns it) · F flips the tip side`)
        : V.free ? `Drag a Pinrose: it moves freely (also onto another wall, the floor, the ceiling) · arrow keys nudge 1 cm (Shift 10 cm) · Alt+drag or R / shift-R: turn it - only the ${nT} angles to the grid${v6 ? ' (it turns about its channel point)' : ''} · F: flip the tip · click a channel to select it · Delete removes · Ctrl+Z: undo`
        : 'Click a channel to select it (Delete removes it) · click a Pinrose to select it (Delete removes it) · drag a Pinrose: it jumps along the channels · R / shift-R: next / previous printed type · F: flip the tip · Ctrl+Z: undo';
      selInfo.innerHTML = '';
      const l = V.lineById(V.selected);
      if (l) selInfo.append(h('div', { class: 'sub' }, `Channel ${l.id} · ${l.surf === 'wall' ? 'wall ' + l.wall : l.surf + ' (from ' + l.wall + ')'} · ${(V.lenCm(l) / 100).toFixed(2)} m`),
        h('div', { class: 'btns' }, h('button', { onclick: () => app.v4RemoveSelected() }, '✕ Remove channel')));
      const su = [...app.units.selected].map((i) => app.units.units[i]).filter((u) => V.isV4Unit(u));
      const where = (u) => (u.wall === 'FLOOR' ? 'floor' : u.wall === 'CEIL' ? 'ceiling' : u.wall);
      const pos = (u) => { const f = V.unitFrame(u); if (!f) return ''; const c = v6 ? V.anchorOf(u, f) : f.c; const lab = v6 ? ` · ${V.v6LineOf(u, f).line === 'h' ? 'on an along-line' : 'on an up-line'}, channel point` : ''; return lab + (f.surf === 'wall' ? ` · s ${c[0].toFixed(1)} h ${c[1].toFixed(1)} cm` : ` · s ${c[0].toFixed(1)} d ${Math.abs(f.surf === 'floor' ? c[1] : c[1] - V.H).toFixed(1)} cm from ${f.wall}`); };
      if (su.length) selInfo.append(h('div', { class: 'sub' }, su.length === 1
        ? (V.free ? `Pinrose ${su[0].id} · type ${sgn(su[0].tilt)} · tip ${ga(V.unitAngle(su[0]))}° to the grid · ${where(su[0])}${pos(su[0])}` : `Pinrose ${su[0].id} · type ${sgn(su[0].tilt)} · ${where(su[0])}`)
        : `${su.length} Pinroses selected`),
        h('div', { class: 'btns' },
          h('button', { onclick: () => app.v4Rotate(-1) }, V.free ? '⟲ angle (shift-R)' : '⟲ type (shift-R)'), h('button', { onclick: () => app.v4Rotate(1) }, V.free ? '⟳ angle (R)' : '⟳ type (R)'),
          h('button', { onclick: () => app.v4Flip() }, '⇅ Flip (F)'), h('button', { onclick: () => app.v4RemoveUnits() }, '✕ Remove Pinrose')));
    };
    s.body.append(
      h('div', { class: 'btns' }, open7Btn, open7dBtn, open6Btn, openBtn, open4Btn),
      v7Box,
      h('label', { class: 'row chk' }, show, ' Show the channels'),
      h('label', { class: 'row chk', title: 'all channels are the same 17x17 white PVC; this only shows which lines continue the ceiling grid (darker) and which are the thin squares' }, hint, ' Colour hint: ceiling-grid lines darker'),
      thickBox,
      printedBox,
      readout,
      h('div', { class: 'btns' }, chanBtn, unitBtn),
      h('label', { class: 'row' }, h('span', { class: 'lbl' }, 'Clicks go to'), surf),
      h('div', { class: 'btns' },
        h('button', { onclick: () => app.v4RemoveSelected() }, '✕ Remove channel'),
        h('button', { onclick: () => app.v4RemoveUnits() }, '✕ Remove Pinrose(s)'),
        h('button', { onclick: () => app.v4Undo() }, '↶ Undo (Ctrl+Z)')),
      status,
      selInfo,
      types,
      h('div', { class: 'btns' },
        h('button', { onclick: () => app.v4Export(), title: 'the channels + Pinroses in the same format as the grid file (send it back)' }, '⬇ Export JSON'),
        h('button', { onclick: () => file.click(), title: 'a Version 4 / 5 grid file (lines + units) or a whole layout file' }, '⬆ Import JSON'), file,
        resetBtn),
      keepHelp,
    );
    ui.refreshV4();
    panel.append(s.el);
  }

  // ---------------------------------------------------------------- Version 7: channels in free 3D space
  {
    const S = app.space;
    const s = section('3D channels in the space (Version 7)', true);
    const num = (v, w = 64) => h('input', { type: 'number', class: 'num', value: v, step: 1, style: `width:${w}px` });
    const drawBtn = h('button', { class: 'hi', onclick: () => app.setSpaceTool(app.spaceTool === 'draw' ? null : 'draw') });
    const unitBtn = h('button', { onclick: () => app.setSpaceTool(app.spaceTool === 'unit' ? null : 'unit') });
    const kind = h('select', { onchange: () => { S.state.kind = kind.value; app.autosave(); } }, h('option', { value: 'thick' }, 'thick 30×17'), h('option', { value: 'thin' }, 'thin 17×17'));
    const roll = h('select', { onchange: () => { S.state.roll = +roll.value; app.autosave(); } }, ...[0, 45, 90, 135].map((v) => h('option', { value: v }, `${v}°`)));
    const snapChk = h('input', { type: 'checkbox', onchange: (e) => { S.state.snap = e.target.checked; } });
    const step = h('select', { onchange: () => { S.state.step = +step.value; } }, ...[1, 5, 10].map((v) => h('option', { value: v }, `${v} cm`)));
    const angChk = h('input', { type: 'checkbox', onchange: (e) => { S.state.angleSnap = e.target.checked; } });
    const axisBtns = ['x', 'y', 'z'].map((a) => h('button', { class: 'axis ax-' + a, title: `lock the ${a === 'z' ? 'height' : a} axis (key ${a.toUpperCase()})`, onclick: () => { app.spaceAxis = app.spaceAxis === a ? null : a; ui.refreshSpace(); } }, a.toUpperCase()));
    const planeBtn = h('button', { title: 'V: draw in the level plane (through the last node) or the upright plane facing you', onclick: () => { app.spacePlane = app.spacePlane === 'v' ? 'h' : 'v'; ui.refreshSpace(); } });
    const surfBtn = h('button', { title: 'S: the next node goes onto the wall / floor / ceiling under the cursor', onclick: () => { app.spaceSurf = !app.spaceSurf; ui.refreshSpace(); } });
    const rel = [num(0), num(0), num(0)], abs = [num(0), num(0), num(0)], pol = [num(100), num(0), num(0)];
    const typed = h('div', {},
      h('label', { class: 'row' }, h('span', { class: 'lbl', title: 'from the last node, cm (x right, y down on the plan, z up)' }, 'Move by Δx Δy Δz'), ...rel, h('button', { onclick: () => app.spaceAddTyped('rel', rel.map((i) => +i.value)) }, '+')),
      h('label', { class: 'row' }, h('span', { class: 'lbl', title: 'absolute, cm: plan x, plan y, height' }, 'Go to x y z'), ...abs, h('button', { onclick: () => app.spaceAddTyped('abs', abs.map((i) => +i.value)) }, '+')),
      h('label', { class: 'row' }, h('span', { class: 'lbl', title: 'length cm, turn in plan (0 = right, 90 = down on the plan), up angle (+ up / − down)' }, 'Length · turn° · up°'), ...pol, h('button', { onclick: () => app.spaceAddTyped('polar', pol.map((i) => +i.value)) }, '+')),
      h('div', { class: 'btns' }, h('button', { onclick: () => app.spaceDropToFloor() }, '↓ Straight down to the floor'), h('button', { onclick: () => app.spaceFinish() }, '■ Finish this channel (Enter)')));
    const status = h('div', { class: 'help' });
    const selBox = h('div', { class: 'props' });
    const nodeIn = [num(0), num(0), num(0)];
    const offIn = [num(0), num(60), num(0)], mirC = h('input', { type: 'number', class: 'num', placeholder: 'middle', style: 'width:80px' });
    ui.refreshSpace = () => {
      const t = app.spaceTool, L = S.lengths();
      drawBtn.textContent = t === 'draw' ? '■ Stop drawing (Esc)' : '+ Add 3D channel';
      unitBtn.textContent = t === 'unit' ? '■ Stop adding Pinroses (Esc)' : '+ Pinrose on a 3D channel';
      kind.value = S.state.kind; roll.value = String(S.state.roll ?? 0); snapChk.checked = !!S.state.snap; step.value = String(S.state.step); angChk.checked = !!S.state.angleSnap;
      axisBtns.forEach((b, i) => b.classList.toggle('on', app.spaceAxis === ['x', 'y', 'z'][i]));
      planeBtn.textContent = app.spacePlane === 'v' ? 'Plane: upright (V)' : 'Plane: level (V)';
      surfBtn.textContent = app.spaceSurf ? 'End on a surface: on (S)' : 'End on a surface: off (S)';
      typed.style.display = t === 'draw' ? '' : 'none';
      const last = app.spaceCur ? S.path(app.spaceCur)?.nodes.at(-1) : app.spaceStart, nx = app.spaceNext;
      status.textContent = t === 'draw'
        ? (!last ? 'Click a channel node / end (blue dots, the wall grid nodes) or a wall / the floor / the ceiling to start.'
          : `Last node x ${last[0]} y ${last[1]} h ${last[2]} cm${nx ? ` → next x ${nx[0]} y ${nx[1]} h ${nx[2]} (${S.lenCm(last, nx).toFixed(1)} cm)` : ''} · click = add node · X / Y / Z lock · V plane · S surface · Backspace = undo node · Enter / Esc = finish`)
        : t === 'unit' ? 'Click a 3D channel: a Pinrose goes onto it (type = the brush, R / shift-R next angle, F other side, G turns it about the channel). Drag it along the channels.'
          : `${S.paths.length} 3D channel(s), ${L.n} segment(s) · thin ${L.thin.toFixed(2)} m · thick ${L.thick.toFixed(2)} m. Click a 3D channel or a node to edit it; drag a node (X / Y / Z lock).`;
      selBox.innerHTML = '';
      const sel = S.selected, p = sel && S.path(sel.path);
      if (p) {
        const what = sel.node !== undefined ? `node ${sel.node + 1} of ${p.nodes.length}` : sel.seg !== undefined ? `segment ${sel.seg + 1} of ${p.nodes.length - 1} (${(S.lenCm(p.nodes[sel.seg], p.nodes[sel.seg + 1]) / 100).toFixed(2)} m)` : 'whole channel';
        selBox.append(h('div', { class: 'sub' }, `3D channel ${p.id} · ${p.kind} · profile turned ${p.roll ?? 0}° · ${what} · structure: ${S.structureOf(p.id).join(', ')}`));
        if (sel.node !== undefined) {
          nodeIn.forEach((i, k) => (i.value = p.nodes[sel.node][k]));
          selBox.append(h('label', { class: 'row' }, h('span', { class: 'lbl' }, 'Node x y z'), ...nodeIn, h('button', { onclick: () => app.spaceEdit('moveNode', nodeIn.map((i) => +i.value)) }, 'Set')));
        }
        selBox.append(h('div', { class: 'btns' },
          h('button', { onclick: () => app.spaceEdit('delete') }, sel.node !== undefined ? '✕ Delete node' : sel.seg !== undefined ? '✕ Delete segment' : '✕ Delete channel'),
          h('button', { onclick: () => app.spaceEdit('split') }, '⊹ Split segment'),
          h('button', { onclick: () => app.spaceEdit('kind') }, p.kind === 'thick' ? '→ thin' : '→ thick'),
          h('button', { title: 'turn the profile about its own axis (which face looks where)', onclick: () => app.spaceEdit('roll', 45) }, '⟳ Profile 45°')),
          h('div', { class: 'btns' },
            h('button', { title: 'copy the whole connected structure by the Δ below', onclick: () => app.spaceEdit('duplicate', { off: offIn.map((i) => +i.value) }) }, '⧉ Copy structure by Δ'),
            h('button', { title: 'mirrored copy, left <-> right (about its own middle, or the x typed below)', onclick: () => app.spaceEdit('mirror', { axis: 'x', c: mirC.value === '' ? NaN : +mirC.value }) }, '⇋ Mirror x'),
            h('button', { title: 'mirrored copy, top <-> bottom of the plan (about its own middle, or the y typed below)', onclick: () => app.spaceEdit('mirror', { axis: 'y', c: mirC.value === '' ? NaN : +mirC.value }) }, '⇵ Mirror y'),
            h('button', { onclick: () => app.spaceEdit('deletePath', 'structure') }, '✕ Delete structure')),
          h('label', { class: 'row' }, h('span', { class: 'lbl', title: 'cm: x right, y down on the plan, z up' }, 'Δx Δy Δz'), ...offIn),
          h('div', { class: 'btns' },
            h('button', { title: 'move the selection (node / segment / channel) by Δ', onclick: () => app.spaceEdit('move', { off: offIn.map((i) => +i.value) }) }, '✥ Move by Δ'),
            h('button', { title: 'move the whole connected structure by Δ', onclick: () => app.spaceEdit('move', { off: offIn.map((i) => +i.value), scope: 'structure' }) }, '✥ Move structure by Δ')),
          h('label', { class: 'row' }, h('span', { class: 'lbl', title: 'mirror plane: x (for Mirror x) or y (for Mirror y) in cm; empty = the middle of the structure' }, 'Mirror about (cm)'), mirC),
          h('div', { class: 'help' }, 'Drag the selected channel to move it (X / Y / Z lock, V plane); Shift-drag moves the whole structure.'));
      }
      const su = [...app.units.selected].map((i) => app.units.units[i]).filter((u) => u?.wall === 'AIR');
      if (su.length) selBox.append(h('div', { class: 'sub' }, `${su.length === 1 ? `Pinrose ${su[0].id} on ${su[0].on3d.path} · type ${su[0].tilt}° · turned ${su[0].on3d.face ?? 0}° about the channel` : `${su.length} Pinroses on 3D channels`}`),
        h('div', { class: 'btns' }, h('button', { onclick: () => app.spaceTurnUnit(-45) }, '⟲ about the channel (shift-G)'), h('button', { onclick: () => app.spaceTurnUnit(45) }, '⟳ about the channel (G)'), h('button', { onclick: () => app.v4Rotate(1) }, '⟳ angle (R)'), h('button', { onclick: () => app.v4Flip() }, '⇅ side (F)')));
    };
    s.body.append(
      h('div', { class: 'help' }, 'Straight channels in the air: start on any channel node (wall / floor / ceiling grid or another 3D channel) or on a surface, then add nodes. They count in the metres above (“in the space”). Pinroses can sit on them.'),
      h('div', { class: 'btns' }, drawBtn, unitBtn, h('button', { onclick: () => app.v4Undo() }, '↶ Undo')),
      h('label', { class: 'row' }, h('span', { class: 'lbl' }, 'New channel'), kind, h('span', { class: 'lbl', title: 'which face of the profile faces where (turn about its axis)' }, 'profile'), roll),
      h('label', { class: 'row chk' }, snapChk, ' Snap to grid steps', step),
      h('label', { class: 'row chk' }, angChk, ' Snap direction to 45° / 90°'),
      h('div', { class: 'btns' }, h('span', { class: 'lbl' }, 'Lock axis'), ...axisBtns, planeBtn, surfBtn),
      typed, status, selBox);
    ui.refreshSpace();
    panel.append(s.el);
  }

  // ---------------------------------------------------------------- sponge grid B (channels) + floor
  {
    const S = app.sponge, st = S.state;
    const s = section('Sponge grid B — channels (walls + floor)', false);
    const chk = (label, key, title = '') => {
      const c = h('input', { type: 'checkbox', checked: st[key], onchange: (e) => {
        // the sponge grid and Version 4 are never drawn on top of each other
        if (key === 'on' && e.target.checked && app.v4.state.on) { app.v4.set({ on: false }); app.units.refresh(); ui.refreshV4?.(); }
        S.set({ [key]: e.target.checked }); app.autosave(); } });
      (ui.spongeChk ??= {})[key] = c;
      return h('label', { class: 'row chk', title }, c, label);
    };
    const col = h('input', { type: 'color', value: st.colour, oninput: (e) => { S.set({ colour: e.target.value }); app.autosave(); } });
    const readout = h('div', { class: 'info readout' });
    const selInfo = h('div', { class: 'props' });
    const unitBtn = h('button', { class: 'hi', onclick: () => app.setFloorTool(app.floorTool === 'unit' ? null : 'unit') }, '+ Add units on the floor');
    const chanBtn = h('button', { class: 'hi', onclick: () => app.setFloorTool(app.floorTool === 'channel' ? null : 'channel') }, '✎ Draw floor channels');
    const kind = h('select', { onchange: () => { app.floorKind = kind.value; } },
      h('option', { value: 'thin' }, 'thin 17×17 mm'), h('option', { value: 'thick' }, 'thick 30×17 mm'));
    kind.value = app.floorKind;
    ui.setFloorTool = (t) => {
      unitBtn.textContent = t === 'unit' ? '■ Stop adding units (Esc)' : '+ Add units on the floor';
      chanBtn.textContent = t === 'channel' ? '■ Stop drawing (Esc)' : '✎ Draw floor channels';
    };
    const f1 = (v) => v.toFixed(1);
    ui.refreshSponge = () => {
      for (const [k, c] of Object.entries(ui.spongeChk ?? {})) c.checked = !!S.state[k];
      col.value = S.state.colour;
      const R = S.readout();
      const rows = Object.entries(R.per).filter(([k, v]) => k !== 'FLOOR' || v.thick + v.thin > 0 || S.floorLines.length)
        .map(([k, v]) => `<tr><td>${k === 'FLOOR' ? 'Floor' : k}</td><td>${f1(v.thick)}</td><td>${f1(v.thin)}</td></tr>`).join('');
      readout.innerHTML = `<table class="rt"><tr><th></th><th>thick m</th><th>thin m</th></tr>${rows}` +
        `<tr class="tot"><td>Total</td><td>${f1(R.thick)}</td><td>${f1(R.thin)}</td></tr>` +
        `<tr><td>+10% waste</td><td>${f1(R.thickWaste)}</td><td>${f1(R.thinWaste)}</td></tr>` +
        `<tr><td>2 m lengths (with waste)</td><td>${R.thickBars}</td><td>${R.thinBars}</td></tr></table>` +
        `<span class="dim">thick = 30×17 mm on every 110 cm line · thin = 17×17 mm on the 36.7 cm lines · the window is left free · seated units: ${app.units.units.filter((u) => u.seat && !u.hidden).length}</span>`;
      selInfo.innerHTML = '';
      const l = S.floorLines.find((x) => x.id === S.selectedLine);
      if (!l) { selInfo.append(h('div', { class: 'help' }, 'Click a floor channel to select it · Delete key removes it')); return; }
      const len = Math.hypot(l.b[0] - l.a[0], l.b[1] - l.a[1]);
      const ks = h('select', { onchange: () => { l.kind = ks.value; S.buildFloor(); ui.refreshSponge(); app.autosave(); } }, h('option', { value: 'thin' }, 'thin 17×17'), h('option', { value: 'thick' }, 'thick 30×17'));
      ks.value = l.kind;
      selInfo.append(h('div', { class: 'sub' }, `Floor channel ${l.id} · ${len.toFixed(0)} cm`), h('label', { class: 'row' }, h('span', { class: 'lbl' }, 'Size'), ks),
        h('div', { class: 'btns' }, h('button', { onclick: () => { S.removeFloorLine(l.id); ui.refreshSponge(); app.autosave(); } }, 'Delete channel')));
    };
    s.body.append(
      chk(' Show the sponge grid on the walls', 'on'),
      (() => { const c = h('input', { type: 'checkbox', checked: false, onchange: (e) => app.setOldLinesVisible(e.target.checked) }); (ui.oldLinesChk ??= []).push(c);
        return h('label', { class: 'row chk', title: 'the lines you drew before the sponge grid (Version 1/2) - hidden so the two grids do not sit on top of each other' }, c, ' Show my older drawn lines'); })(),
      h('div', { class: 'row' }, chk(' thick 30×17 (110 cm)', 'thick'), chk(' thin 17×17 (36.7 cm)', 'thin')),
      h('label', { class: 'row' }, h('span', { class: 'lbl' }, 'Channel colour'), col),
      readout,
      h('div', { class: 'sub' }, 'Units on the channels (rule B)'),
      h('div', { class: 'btns' },
        h('button', { class: 'hi', onclick: () => app.seatWalls(), title: 'Every 110 cm square keeps its number of units; each unit goes to the middle of the nearest free 36.7 cm piece, tip square to the channel, then tilted 0 / +20 / −20° (nearest to its angle). Saved as "Version 3 sponge grid".' }, '⊞ Seat units on sponge grid')),
      h('div', { class: 'btns' },
        h('button', { onclick: () => app.cycleTilt(), title: 'selected seated units: 0° → +20° → −20°' }, '↻ Tilt 0 / +20 / −20 (T)'),
        h('button', { onclick: () => app.flipTip(), title: 'selected seated units: tip to the other side of the channel' }, '⇅ Flip tip (F)')),
      h('div', { class: 'help warn' }, '±20° tilt needs the 40 mm band (CAD change; current print v8 = 27 mm allows ±8°)'),
      h('div', { class: 'help' }, 'With the grid on, dragging a wall unit snaps it to the middle of a channel piece (the channel goes in one straight side and out the other). Hidden units are not touched.'),
      h('div', { class: 'sub' }, 'Floor'),
      h('div', { class: 'btns' }, unitBtn, chanBtn),
      h('label', { class: 'row' }, h('span', { class: 'lbl' }, 'New channels'), kind),
      chk(' Snap to the floor sponge grid (110 / 36.7 cm, shown on the floor)', 'floorSnap'),
      h('div', { class: 'btns' },
        h('button', { onclick: () => app.seatFloor(), title: 'same rule as on the walls, on the floor grid; adds the thin channel piece under each unit' }, '⊞ Seat floor units on floor grid'),
        h('button', { onclick: () => app.deleteSelectedUnits() }, '✕ Delete selected unit(s)')),
      h('div', { class: 'help' }, 'Add units: click on the floor (they lie flat, funnel up; speed, direction and on/off as for any unit; drag to move). Channels: click the start, click the end — it continues from there; click the same point twice or Esc to stop.'),
      selInfo,
    );
    ui.refreshSponge();
    panel.append(s.el);
  }
  // ---------------------------------------------------------------- inner space quick controls
  {
    const s = section('Inner space — LEDs & light');
    const L = units.led;
    const ledOn = h('input', { type: 'checkbox', checked: L.on, onchange: (e) => { units.setLed({ on: e.target.checked }); app.autosave(); } });
    ui.ledOn = ledOn;
    const dim = numRow('Inner light', { min: 0, max: 1.5, step: 0.01, value: lighting.zones.inner.dim, onChange: (v) => { lighting.setZone('inner', { dim: v }); ui.zoneDims?.inner?.set(v); app.autosave(); } });
    s.body.append(
      h('label', { class: 'row chk big' }, ledOn, ' 💡 LED inside the units (inner room only)'),
      dim.row,
      h('div', { class: 'btns' },
        h('button', { onclick: () => { lighting.setZone('inner', { dim: 0.05 }); dim.set(0.05); ui.zoneDims?.inner?.set(0.05); app.autosave(); } }, '🌑 Inner almost dark'),
        h('button', { onclick: () => { lighting.setZone('inner', { dim: 1 }); dim.set(1); ui.zoneDims?.inner?.set(1); app.autosave(); } }, '☀ Inner normal')),
      h('label', { class: 'row' }, h('span', { class: 'lbl' }, 'LED colour'), h('input', { type: 'color', value: L.colour, oninput: (e) => units.setLed({ colour: e.target.value }) })),
      numRow('LED level', { min: 0, max: 2, step: 0.01, value: L.intensity, onChange: (v) => units.setLed({ intensity: v }) }).row,
      h('div', { class: 'help' }, 'Only the inner room changes; the outer room keeps its light. More (each space\'s colour temperature, track lights) is in Lighting below.'));
    ui.innerQuick = { ledOn, dim };
    panel.append(s.el);
  }

  // ---------------------------------------------------------------- selection
  {
    const s = section('Selection & units');
    const info = h('div', { class: 'info' });
    const wallSel = h('select', {});
    const fillWalls = (sel, includeAll) => {
      sel.innerHTML = '';
      for (const w of room.walls) {
        if (!includeAll && !room.mountable(w)) continue;
        if (w.kind === 'excluded') continue;
        sel.append(h('option', { value: w.id }, `${w.id} — ${w.label} (${Math.round(w.length)} cm)${room.mountable(w) ? '' : ' [off]'}`));
      }
    };
    fillWalls(wallSel, true);
    s.body.append(info,
      h('div', { class: 'btns' },
        h('button', { onclick: () => app.setAllMotors(true), class: 'hi' }, '▶ All motors on'),
        h('button', { onclick: () => app.setAllMotors(false) }, '■ All motors off'),
        h('button', { onclick: () => app.editSelected((u) => { u.hidden = true; }) }, 'Hide selected'),
        h('button', { onclick: () => { units.units.forEach((u) => (u.hidden = false)); units.refresh(); ui.refreshSelection(); app.autosave(); } }, 'Show all'),
      ),
      h('div', { class: 'btns' },
        h('button', { onclick: () => app.select([...units.units.keys()]) }, 'All'),
        h('button', { onclick: () => app.select([]) }, 'None'),
        h('button', { onclick: () => app.select([...units.units.keys()].filter((i) => !units.selected.has(i))) }, 'Invert'),
        h('button', { onclick: () => { const ws = new Set([...units.selected].map((i) => units.units[i].wall)); app.select([...units.units.keys()].filter((i) => ws.has(units.units[i].wall))); }, title: 'Extend the selection to every unit on the walls already selected' }, 'Whole wall(s)'),
      ),
      h('div', { class: 'row' }, wallSel, h('button', { onclick: (e) => app.select([...units.units.keys()].filter((i) => units.units[i].wall === wallSel.value), e.shiftKey) }, 'Select all on wall')),
    );

    // properties
    const props = h('div', { class: 'props' });
    const moveWall = h('select', { onchange: () => app.editSelected((u) => {
      const to = moveWall.value;
      if (to === 'FLOOR' && u.wall !== 'FLOOR') { const p = room.unitPlan(u); u.s = p.x + p.n[0] * 40; u.h = p.y + p.n[1] * 40; }
      else if (to !== 'FLOOR' && u.wall === 'FLOOR') { const q = room.projectOnWall(room.wall(to), u.s, u.h); u.s = q.s; u.h = 150; }
      u.wall = to; delete u.seat;
    }) });
    const fS = numRow('Along wall', { min: 0, max: 1000, step: 1, unit: 'cm', onChange: (v) => app.editSelected((u) => { u.s = v; delete u.seat; }) });
    const fH = numRow('Height', { min: 0, max: room.wallHeight, step: 1, unit: 'cm', onChange: (v) => app.editSelected((u) => { u.h = v; delete u.seat; }) });
    const fR = numRow('Roll', { min: -180, max: 180, step: 1, unit: '°', onChange: (v) => app.editSelected((u) => { u.rot = v; delete u.seat; }) });
    const fP = numRow('Speed', { min: 0, max: 30, step: 0.5, unit: 'rpm', onChange: (v) => app.editSelected((u) => { u.rpm = v; }) });
    const dirSel = h('select', { onchange: () => app.editSelected((u) => { u.dir = dirSel.value; }) },
      h('option', { value: 'cw' }, 'clockwise (facing wall)'), h('option', { value: 'ccw' }, 'counter-clockwise'), h('option', { value: '', disabled: true }, 'mixed'));
    const onChk = h('input', { type: 'checkbox', onchange: () => app.editSelected((u) => { u.on = onChk.checked; }) });
    const hidChk = h('input', { type: 'checkbox', onchange: () => app.editSelected((u) => { u.hidden = hidChk.checked; }) });
    props.append(
      h('label', { class: 'row' }, h('span', { class: 'lbl' }, 'Wall'), moveWall),
      fS.row, fH.row, fR.row, fP.row,
      h('label', { class: 'row' }, h('span', { class: 'lbl' }, 'Direction'), dirSel),
      h('label', { class: 'row chk' }, onChk, ' Motor on'),
      h('label', { class: 'row chk' }, hidChk, ' Hidden (remove from the wall)'),
      h('div', { class: 'btns' },
        h('button', { onclick: () => app.editSelected((u) => { u.dir = u.dir === 'cw' ? 'ccw' : 'cw'; }) }, 'Reverse dir'),
        h('button', { onclick: () => app.editSelected((u) => { u.on = !u.on; }) }, 'Toggle on/off'),
        h('button', { onclick: () => app.editSelected((u) => { const q = room.nearestMountable(...(() => { const p = room.unitPlan(u); return [p.x, p.y]; })()); if (u.wall !== 'FLOOR') { u.wall = 'FLOOR'; const p = room.unitPlan({ wall: q.wall.id, s: q.s, h: 0 }); u.s = p.x + p.n[0] * 40; u.h = p.y + p.n[1] * 40; } else { u.wall = q.wall.id; u.s = q.s; u.h = 150; } }), title: 'Move the selection from its wall to the floor in front of it, or from the floor back to the nearest wall' }, 'Wall ⇄ floor'),
      ),
    );

    // bulk ops
    const PROPS = { s: 'Along wall (cm)', h: 'Height (cm)', rot: 'Roll (°)', rpm: 'Speed (rpm)' };
    const DEF = { s: ['', ''], h: [90, 260], rot: [-180, 180], rpm: [2, 10] };
    const mkBulk = (title, verb, fn, extra = {}) => {
      const p = h('select', {}, ...Object.entries({ ...PROPS, ...extra }).map(([k, v]) => h('option', { value: k }, v)));
      const mn = h('input', { type: 'number', class: 'num', placeholder: 'min' });
      const mx = h('input', { type: 'number', class: 'num', placeholder: 'max' });
      const setDef = () => { const d = DEF[p.value] ?? ['', '']; mn.value = d[0]; mx.value = d[1]; };
      p.addEventListener('change', setDef);
      setDef();
      return h('div', { class: 'row bulk' }, h('span', { class: 'lbl' }, title), p, mn, mx,
        h('button', { onclick: () => fn(p.value, mn.value === '' ? null : +mn.value, mx.value === '' ? null : +mx.value) }, verb));
    };
    props.append(
      h('div', { class: 'sub' }, 'Bulk (applies to the selection)'),
      mkBulk('Randomize', 'Go', (k, a, b) => app.bulkRandomize(k, a, b), { dir: 'Direction' }),
      mkBulk('Distribute', 'Go', (k, a, b) => app.bulkDistribute(k, a, b)),
      h('div', { class: 'help' }, 'Distribute "along wall" spaces the selected units evenly on each wall they are on (blank min/max = whole wall). Other properties are spread in the order units sit along the walls.'),
    );
    s.body.append(props);
    panel.append(s.el);

    const agg = (vals) => {
      const allSame = vals.every((v) => v === vals[0]);
      const mean = typeof vals[0] === 'number' ? vals.reduce((a, b) => a + b, 0) / vals.length : vals[0];
      return { mixed: !allSame, v: allSame ? vals[0] : mean };
    };
    ui.refreshWalls = () => { const v = wallSel.value; fillWalls(wallSel, true); if (v) wallSel.value = v; };
    ui.refreshSelection = () => {
      const sel = [...units.selected].sort((a, b) => a - b).map((i) => units.units[i]);
      props.classList.toggle('disabled', sel.length === 0);
      const nh = units.units.filter((u) => u.hidden).length;
      const stats = `<b>${units.units.length - nh}</b> units on the walls${nh ? ` · ${nh} hidden` : ''} · motors on: ${units.units.filter((u) => u.on && !u.hidden).length}`;
      if (!sel.length) {
        info.innerHTML = `${stats}<br><span class="dim">nothing selected</span>`;
        return;
      }
      const walls = {};
      sel.forEach((u) => (walls[u.wall] = (walls[u.wall] || 0) + 1));
      const ids = sel.map((u) => u.id);
      info.innerHTML = `<b>${sel.length}</b> of ${units.units.length} selected: ${ids.slice(0, 14).join(', ')}${ids.length > 14 ? '…' : ''}<br><span class="dim">on ${Object.entries(walls).map(([w, n]) => `${w}×${n}`).join(', ')}</span>`;
      fillWalls(moveWall, false);
      moveWall.append(h('option', { value: 'FLOOR' }, 'Floor (lying, funnel up)'));
      const wa = agg(sel.map((u) => u.wall));
      const allFloor = sel.every((u) => u.wall === 'FLOOR');
      fS.row.querySelector('.lbl').textContent = allFloor ? 'Plan x' : 'Along wall';
      fH.row.querySelector('.lbl').textContent = allFloor ? 'Plan y' : 'Height';
      if (!room.mountable(room.wall(wa.v))) moveWall.append(h('option', { value: wa.v }, `${wa.v} [not mountable]`));
      if (wa.mixed) moveWall.append(h('option', { value: '', disabled: true }, 'mixed'));
      moveWall.value = wa.mixed ? '' : wa.v;
      const maxLen = Math.max(...sel.map((u) => room.wall(u.wall).length));
      const bb = room.bounds();
      fS.setRange(allFloor ? Math.round(bb.minX) : 0, allFloor ? Math.round(bb.maxX) : Math.round(maxLen));
      fH.setRange(allFloor ? Math.round(bb.minY) : 0, allFloor ? Math.round(bb.maxY) : room.wallHeight);
      for (const [f, k] of [[fS, 's'], [fH, 'h'], [fR, 'rot'], [fP, 'rpm']]) {
        const a = agg(sel.map((u) => u[k]));
        f.set(Math.round(a.v * 10) / 10, a.mixed);
      }
      const d = agg(sel.map((u) => u.dir));
      dirSel.value = d.mixed ? '' : d.v;
      const o = agg(sel.map((u) => u.on));
      onChk.indeterminate = o.mixed;
      onChk.checked = !o.mixed && o.v;
      const hd = agg(sel.map((u) => !!u.hidden));
      hidChk.indeterminate = hd.mixed;
      hidChk.checked = !hd.mixed && hd.v;
    };
  }

  // ---------------------------------------------------------------- room
  {
    const s = section('Room', false);
    const wh = numRow('Wall height', { min: 250, max: 600, step: 5, value: room.wallHeight, unit: 'cm', onChange: (v) => app.setWallHeight(v) });
    ui.wallHeight = wh;
    const opt = h('input', { type: 'checkbox', checked: room.optionalEnabled, onchange: (e) => app.setOptionalWalls(e.target.checked) });
    ui.optional = opt;
    const exVis = h('input', { type: 'checkbox', checked: true, onchange: (e) => app.setExcludedVisible(e.target.checked) });
    s.body.append(wh.row,
      h('label', { class: 'row chk' }, opt, ' Corridor walls are mountable (optional, unconfirmed)'),
      h('label', { class: 'row chk' }, exVis, ' Show excluded walls (entry wedge, storage side)'),
      (() => {
        const box = h('div', { class: 'props' });
        const types = { socket: ['Socket', 8, 8], window: ['Window', 100, 120], other: ['Other (vent, switch...)', 20, 20] };
        const wallSel = h('select', {});
        for (const w of room.walls) if (w.kind !== 'glass') wallSel.append(h('option', { value: w.id }, `${w.id} (${Math.round(w.length)} cm)`));
        const render = () => {
          box.innerHTML = '';
          for (const f of room.features) {
            const upd = (k) => (v) => { f[k] = v; room.buildFeatures(); app.autosave(); };
            box.append(h('details', { class: 'spot' },
              h('summary', {}, `${types[f.type]?.[0] ?? f.type} ${f.id} · ${f.wall} at ${Math.round(f.s)} cm, h ${Math.round(f.h)} cm`,
                h('button', { class: 'mini', onclick: (e) => { e.preventDefault(); room.features.splice(room.features.indexOf(f), 1); room.buildFeatures(); render(); app.autosave(); } }, '✕')),
              numRow('Along wall', { min: 0, max: Math.round(room.wall(f.wall)?.length ?? 1000), value: f.s, unit: 'cm', onChange: upd('s') }).row,
              numRow('Centre height', { min: 0, max: room.wallHeight, value: f.h, unit: 'cm', onChange: upd('h') }).row,
              numRow('Width', { min: 2, max: 600, value: f.w, unit: 'cm', onChange: upd('w') }).row,
              numRow('Height', { min: 2, max: 400, value: f.hgt, unit: 'cm', onChange: upd('hgt') }).row));
          }
        };
        const add = (type) => {
          const w = room.wall(wallSel.value), [, fw, fh] = types[type];
          const n = room.features.length + 1;
          room.features.push({ id: `${type[0].toUpperCase()}${n}`, type, wall: w.id, s: Math.round(w.length / 2), h: type === 'socket' ? 30 : type === 'window' ? 160 : 120, w: fw, hgt: fh });
          room.buildFeatures(); render(); app.autosave();
        };
        ui.renderFeatures = render;
        render();
        return h('div', {},
          h('div', { class: 'sub' }, 'Wall features (sockets, window...)'),
          h('div', { class: 'row' }, wallSel),
          h('div', { class: 'btns' }, h('button', { onclick: () => add('socket') }, '+ Socket'), h('button', { onclick: () => add('window') }, '+ Window'), h('button', { onclick: () => add('other') }, '+ Other')),
          box,
          h('div', { class: 'help' }, 'Mark the real sockets and the inner-space window so the units and lines can be planned around them.'));
      })(),
      h('div', { class: 'help' }, 'Geometry comes from sim/room.json (cm). Blue = target walls, orange = optional corridor, grey = excluded. Values marked plan-estimate in that file still need confirming on site.'),
    );
    panel.append(s.el);
  }

  // ---------------------------------------------------------------- grid lines (17x17 profile)
  {
    const { grid } = app;
    const s = section('Grid lines — 17×17 white profile', true);
    const info = h('div', { class: 'info' });
    const drawBtn = h('button', { class: 'hi', onclick: () => app.setDraw(!(app.draw.on && app.draw.kind === 'line'), 'line') }, '✎ Draw lines (L)');
    const curveBtn = h('button', { class: 'hi', onclick: () => app.setDraw(!(app.draw.on && app.draw.kind === 'arc'), 'arc') }, '◠ Draw arc (C)');
    ui.setDrawState = (on) => {
      const k = app.draw.kind;
      drawBtn.textContent = on && k === 'line' ? '■ Stop drawing (Esc)' : '✎ Draw lines (L)';
      curveBtn.textContent = on && k === 'arc' ? '■ Stop arcs (Esc)' : '◠ Draw arc (C)';
    };
    const sel = h('div', { class: 'props' });
    const surfName = (id) => (id === 'FLOOR' ? 'Floor' : id === 'CEIL' ? 'Ceiling' : /^P\d+[+-]$/.test(id) ? `Door ${id.slice(1, -1)} (${id.endsWith('+') ? 'front' : 'back'})` : id);
    const refresh = () => {
      const byS = {};
      for (const l of grid.lines) { const k = l.type === 'curve' || l.type === 'arc' ? 'arcs' : l.surf === 'AIR' ? '3D' : grid.isArm(l.surf) ? 'door arms' : surfName(l.surf); byS[k] = (byS[k] ?? 0) + grid.lengthCm(l); }
      info.innerHTML = `<b>${grid.lines.length}</b> lines · total profile <b>${(grid.totalLengthCm() / 100).toFixed(1)} m</b><br>` +
        `<span class="dim">${Object.entries(byS).map(([k, v]) => `${k} ${(v / 100).toFixed(1)} m`).join(' · ') || 'no lines yet'}</span>`;
      sel.innerHTML = '';
      const l = grid.lines.find((x) => x.id === grid.selected);
      if (!l) { sel.append(h('div', { class: 'help' }, 'Click a line (drawing off) to select it · Delete key removes it')); return; }
      const upd = () => { grid.buildLines(); app.editProfiles(); };
      if (l.type === 'curve' || l.type === 'arc') {
        const sz = grid.curveSizeCm(l);
        const ai = l.type === 'arc' ? grid.arcInfo(l) : null;
        const fits = sz.every((v) => v <= 21);
        const wall = h('input', { type: 'number', class: 'num', value: 2, min: 1, max: 6, step: 0.2 });
        sel.append(
          h('div', { class: 'sub' }, ai ? `Arc ${l.id} · radius ${ai.radiusCm.toFixed(1)} cm · ${ai.angleDeg.toFixed(0)}° · ${grid.lengthCm(l).toFixed(0)} cm long` : `Curve ${l.id} · ${l.pts.length} points · ${grid.lengthCm(l).toFixed(0)} cm long`),
          h('div', { class: fits ? 'help' : 'help warn' }, `Size ${sz.map((v) => v.toFixed(0)).join(' × ')} cm — ${fits ? 'fits the Ultimaker 2+ bed (22 × 22 × 20 cm)' : 'TOO BIG for one print on the Ultimaker 2+: split it into shorter curves'}`),
          h('label', { class: 'row' }, h('span', { class: 'lbl' }, 'Channel wall'), wall, h('span', { class: 'unit' }, 'mm')),
          h('div', { class: 'btns' },
            h('button', { class: 'hi', onclick: () => app.exportCurve(l.id, +wall.value) }, `⬇ Export this ${ai ? 'arc' : 'curve'} for printing (STL)`),
            h('button', { onclick: () => app.deleteSelectedLine() }, ai ? 'Delete arc' : 'Delete curve')));
        return;
      }
      if (l.surf === 'AIR') {
        const f = (label, arr, k, mx) => numRow(label, { min: k === 2 ? 0 : -100, max: mx, value: Math.round(arr[k]), unit: 'cm', onChange: (v) => { arr[k] = v; upd(); } }).row;
        sel.append(
          h('div', { class: 'sub' }, `3D line ${l.id} · through the space · ${grid.lengthCm(l).toFixed(0)} cm`),
          f('Start x', l.a, 0, 2300), f('Start y', l.a, 1, 1200), f('Start height', l.a, 2, room.wallHeight),
          f('End x', l.b, 0, 2300), f('End y', l.b, 1, 1200), f('End height', l.b, 2, room.wallHeight),
          h('div', { class: 'btns' }, h('button', { onclick: () => app.deleteSelectedLine() }, 'Delete line')));
        return;
      }
      if (grid.isArm(l.surf)) {
        const A = grid.armParams(l);
        const setA = (k) => (v) => { grid.setArm(l, { [k]: v }); upd(); };
        const st = (k, label, mn, mx) => numRow(label, { min: mn, max: mx, value: Math.round(l.a[k]), unit: 'cm', onChange: (v) => { const d = l.b.map((x, i) => x - l.a[i]); l.a[k] = v; l.b = l.a.map((x, i) => x + d[i]); upd(); } }).row;
        sel.append(
          h('div', { class: 'sub' }, `Door arm ${l.id} · on door ${grid.doorOf(l.surf)} · swings with the door`),
          numRow('Length', { min: 5, max: 600, value: Math.round(A.length), unit: 'cm', onChange: setA('length') }).row,
          numRow('Turn', { min: -180, max: 180, value: Math.round(A.angleH), unit: '°', onChange: setA('angleH') }).row,
          numRow('Tilt up', { min: -90, max: 90, value: Math.round(A.angleV), unit: '°', onChange: setA('angleV') }).row,
          st(0, 'Start along door', -60, 60), st(1, 'Start height', 0, room.wallHeight), st(2, 'Start off door', -100, 100),
          h('label', { class: 'row chk' }, h('input', { type: 'checkbox', checked: !l.hidden, onchange: (e) => { l.hidden = !e.target.checked; upd(); } }), ' Show'),
          h('div', { class: 'help' }, 'Turn 0° = straight out of the door front, 90° = along the door, 180° = out of the back.'),
          h('div', { class: 'btns' }, h('button', { onclick: () => app.deleteSelectedLine() }, 'Delete arm')));
        return;
      }
      const isF = l.surf === 'FLOOR' || l.surf === 'CEIL';
      const isP = grid.isPart(l.surf);
      const f = (label, arr, k) => numRow(label, { min: isF || (isP && k === 0) ? -100 : 0, max: isF ? 2300 : Math.round(room.wall(l.surf)?.length ?? 2000), value: Math.round(arr[k]), unit: 'cm', onChange: (v) => { arr[k] = v; upd(); } }).row;
      sel.append(
        h('div', { class: 'sub' }, `Line ${l.id} · ${isF ? surfName(l.surf).toLowerCase() : grid.isPart(l.surf) ? surfName(l.surf) + ' — moves with the door' : `wall ${l.surf}`} · ${grid.lengthCm(l).toFixed(0)} cm`),
        f(isF ? 'Start x' : 'Start along', l.a, 0), f(isF ? 'Start y' : 'Start height', l.a, 1),
        f(isF ? 'End x' : 'End along', l.b, 0), f(isF ? 'End y' : 'End height', l.b, 1),
        h('div', { class: 'btns' }, h('button', { onclick: () => app.deleteSelectedLine() }, 'Delete line')));
    };
    app.onLinesChanged = () => { refresh(); ui.renderArms?.(); };
    const cg = h('input', { type: 'checkbox', checked: true, onchange: (e) => grid.setCeilingGridVisible(e.target.checked) });
    const pv = h('input', { type: 'checkbox', checked: grid.profilesVisible !== false, onchange: (e) => app.setOldLinesVisible(e.target.checked) });
    (ui.oldLinesChk ??= []).push(pv);
    const su = h('input', { type: 'checkbox', checked: app.draw.snapUnits, onchange: (e) => (app.draw.snapUnits = e.target.checked) });
    const step = h('input', { type: 'number', class: 'num', value: app.draw.step, min: 0, max: 100, onchange: (e) => (app.draw.step = +e.target.value) });
    s.body.append(info,
      h('div', { class: 'btns' }, drawBtn, curveBtn),
      h('div', { class: 'btns' },
        h('button', { onclick: () => app.exportJunctions(), title: 'Every point where 2+ lines meet, with the directions of the lines: send this file to get exact printable connectors' }, '⬇ Junctions for connectors'),
        h('button', { onclick: () => { if (!confirm('Remove all grid lines?')) return; grid.setLines([]); app.editProfiles(); } }, 'Clear all'),
        h('button', { onclick: () => { grid.setLines(grid.defaultLines()); app.editProfiles(); }, title: 'The wall grid that continues the ceiling grid: each ceiling-grid line becomes a vertical line where it meets a wall, joined to the ceiling grid by a short ceiling line' }, 'Wall grid from ceiling grid'),
      ),
      h('div', { class: 'help' }, 'Lines: click on a wall or the floor to start, click again to end — the line continues from there (a path). Click the same point twice or Esc to stop. Shift = straight. End a line on another wall / the floor and it goes straight through the space (3D line); set its heights exactly when it is selected. Arcs (C): click the start, click the end, then move the mouse to bend the arc and click — like SketchUp. Select an arc to see its radius and export it for 3D printing as a hollow channel. Ends snap to unit tips and to other line ends.'),
      h('label', { class: 'row' }, h('span', { class: 'lbl' }, 'Snap step'), step, h('span', { class: 'unit' }, 'cm')),
      h('label', { class: 'row chk' }, su, ' Snap line ends to unit tips (wire exit)'),
      h('label', { class: 'row chk' }, pv, ' Show grid lines'),
      h('label', { class: 'row chk' }, cg, ' Show the existing ceiling grid (4×4 cm metal)'),
      sel,
    );
    ui.refreshProfiles = refresh;
    refresh();
    panel.append(s.el);
  }

  // ---------------------------------------------------------------- partitions
  if (app.partitions.enabled) {
    const P = app.partitions, st = P.state;
    // door arms: a rail fixed to a door that sticks out into the air and swings with it
    const arms = h('div', { class: 'props' });
    const renderArms = () => {
      arms.innerHTML = '';
      for (const l of app.grid.lines.filter((x) => app.grid.isArm(x.surf))) {
        const A = app.grid.armParams(l);
        arms.append(h('div', { class: 'row' },
          h('input', { type: 'checkbox', checked: !l.hidden, title: 'show / hide', onchange: (e) => { l.hidden = !e.target.checked; app.grid.buildLines(); app.editProfiles(); } }),
          h('span', { class: 'lbl' }, ` Door ${app.grid.doorOf(l.surf)} · ${l.id}`),
          (() => { const n = h('input', { type: 'number', class: 'num', value: Math.round(A.length), min: 5, max: 600 }); n.onchange = () => { app.grid.setArm(l, { length: +n.value }); app.grid.buildLines(); app.editProfiles(); }; return n; })(),
          h('span', { class: 'unit' }, 'cm'),
          h('button', { class: 'mini', onclick: () => { app.grid.select(l.id); app.onLinesChanged?.(); } }, 'edit')));
      }
    };
    ui.renderArms = renderArms;
    const armDoor = h('select', {}), armFrom = h('select', {});
    const nDoors = () => app.partitions.panels?.length ?? 5;
    for (let k = 1; k <= 10; k++) armDoor.append(h('option', { value: k }, `Door ${k}`));
    for (const [v, t] of [['right', 'from the right edge'], ['mid', 'from the middle'], ['left', 'from the left edge']]) armFrom.append(h('option', { value: v }, t));
    const addArm = () => {
      const d = Math.min(+armDoor.value, nDoors()), w = app.partitions.state.widthCm;
      const x = armFrom.value === 'mid' ? 0 : (armFrom.value === 'right' ? 1 : -1) * w / 2;
      const th = app.partitions.cfg?.thicknessCm ?? 4, sz = app.grid.pcfg.sizeCm ?? 1.7;
      const l = { id: app.grid.newId(), surf: 'PA' + d, a: [x, 200, armFrom.value === 'mid' ? th / 2 + sz / 2 : 0], b: [0, 0, 0] };
      l.b = [...l.a];
      app.grid.setArm(l, { length: 100, angleH: armFrom.value === 'mid' ? 0 : (armFrom.value === 'right' ? 90 : -90), angleV: 0 });
      app.grid.lines.push(l); app.grid.select(l.id); app.editProfiles(); renderArms();
    };
    const s = section('Partitions (divider)', false);
    const armsBox = () => h('div', {}, h('div', { class: 'sub' }, 'Door arms (rails that stick out and move with the door)'), h('div', { class: 'row' }, armDoor, armFrom), h('div', { class: 'btns' }, h('button', { class: 'hi', onclick: addArm }, '+ Add arm')), arms, h('div', { class: 'help' }, 'Or draw: start a line on a door (L) and end it anywhere — it stays fixed to the door. Select an arm to set its length, turn and tilt; the checkbox shows / hides it.'));
    const info = h('div', { class: 'info' });
    const manual = h('div', { class: 'props' });
    const refresh = () => {
      const D = P.D;
      info.innerHTML = `<b>${st.count}</b> partitions × ${st.widthCm} cm, pivots every ${D.spacing.toFixed(0)} cm<br>` +
        `<span class="dim">mechanism: lever ${D.Lv} cm, crank r ${D.r.toFixed(1)} cm, rod ${D.c.toFixed(0)} cm · swing ${st.minDeg}°–${st.maxDeg}° · never closer than ${P.minGapToClosedDeg().toFixed(0)}° to closed</span>`;
      manual.innerHTML = '';
      manual.classList.toggle('disabled', st.mechanism);
      for (let i = 0; i < st.count; i++) {
        manual.append(numRow(`Panel ${i + 1}`, { min: 0, max: 360, value: Math.round(st.manual[i] ?? st.minDeg), unit: '°', onChange: (v) => { st.manual[i] = v; P.apply(); app.autosave(); } }).row);
      }
    };
    const chk = (label, key, fn) => h('label', { class: 'row chk' }, h('input', { type: 'checkbox', checked: st[key], onchange: (e) => { st[key] = e.target.checked; fn?.(e.target.checked); P.apply(); refresh(); app.autosave(); } }), label);
    s.body.append(info,
      chk(' Show partitions', 'visible', (v) => P.setVisible(v)),
      armsBox(),
      chk(' Mechanism drives all panels together (motor on the inner ceiling)', 'mechanism'),
      chk(' Mechanism motor running', 'running'),
      numRow('Cycle time', { min: 5, max: 600, value: st.periodS, unit: 's', onChange: (v) => { st.periodS = v; app.autosave(); } }).row,
      numRow('Swing from', { min: 5, max: 175, value: st.minDeg, unit: '°', onChange: (v) => { st.minDeg = v; P.rebuild(); refresh(); app.autosave(); } }).row,
      numRow('Swing to', { min: 10, max: 180, value: st.maxDeg, unit: '°', onChange: (v) => { st.maxDeg = v; P.rebuild(); refresh(); app.autosave(); } }).row,
      numRow('Count', { min: 1, max: 10, value: st.count, onChange: (v) => { P.setCount(v); refresh(); app.autosave(); } }).row,
      numRow('Width', { min: 40, max: 150, value: st.widthCm, unit: 'cm', onChange: (v) => { P.setWidth(v); app.autosave(); } }).row,
      h('div', { class: 'sub' }, 'Manual angle per panel (mechanism off), 0° = closed in line'),
      manual,
      h('div', { class: 'help' }, 'Angles are measured from the divider line. With the mechanism on, all panels share one angle that swings between the two limits; the crank turns one way continuously, so the panels can never all be closed.'),
    );
    ui.refreshPartitions = refresh;
    refresh();
    panel.append(s.el);
  }

  // ---------------------------------------------------------------- lighting
  {
    const s = section('Lighting', false);
    const fill = numRow('Room fill', { min: 0, max: 3, step: 0.01, value: lighting.fillLevel, onChange: (v) => { lighting.setFill(v); app.autosave(); } });
    const amb = numRow('Global fill', { min: 0, max: 2, step: 0.01, value: lighting.ambient.intensity, onChange: (v) => lighting.setAmbient(v) });
    const exp = numRow('Exposure', { min: 0.2, max: 2.5, step: 0.01, value: lighting.exposure, onChange: (v) => lighting.setExposure(v) });
    const sh = h('input', { type: 'checkbox', checked: lighting.shadows, onchange: (e) => lighting.setShadows(e.target.checked) });
    const wc = h('input', { type: 'color', value: '#' + room.wallBase.getHexString(), oninput: (e) => { room.setWallColour(e.target.value); app.autosave(); } });
    const fc = h('input', { type: 'color', value: '#' + room.floorMat.color.getHexString(), oninput: (e) => room.floorMat.color.set(e.target.value) });
    const spotsBox = h('div', {});
    ui.lighting = { amb, exp, sh, wc, fc };
    const renderSpots = () => {
      spotsBox.innerHTML = '';
      lighting.spots.forEach((sp, i) => {
        const p = sp.p;
        const upd = (k) => (v) => { p[k] = v; lighting.apply(sp); app.autosave(); };
        const on = h('input', { type: 'checkbox', checked: p.on, onchange: (e) => upd('on')(e.target.checked) });
        const d = h('details', { class: 'spot' }, h('summary', {}, on, ` Track light ${i + 1} · ${p.zone === 'inner' ? 'inner' : 'outer'} space`,
          h('button', { class: 'mini', onclick: (e) => { e.preventDefault(); lighting.removeSpot(i); renderSpots(); app.autosave(); } }, '✕')),
          numRow('Pos x', { min: -100, max: 2300, value: p.x, unit: 'cm', onChange: upd('x') }).row,
          numRow('Pos y', { min: -100, max: 1200, value: p.y, unit: 'cm', onChange: upd('y') }).row,
          numRow('Aim x', { min: -100, max: 2300, value: p.aimX, unit: 'cm', onChange: upd('aimX') }).row,
          numRow('Aim y', { min: -100, max: 1200, value: p.aimY, unit: 'cm', onChange: upd('aimY') }).row,
          numRow('Aim height', { min: 0, max: 600, value: p.aimH, unit: 'cm', onChange: upd('aimH') }).row,
          numRow('Intensity', { min: 0, max: 200, step: 1, value: p.intensity, unit: 'cd', onChange: upd('intensity') }).row,
          numRow('Colour temp', { min: 1800, max: 6500, step: 50, value: p.kelvin, unit: 'K', onChange: upd('kelvin') }).row,
          numRow('Beam angle', { min: 5, max: 120, step: 1, value: p.angle, unit: '°', onChange: upd('angle') }).row,
          numRow('Softness', { min: 0, max: 1, step: 0.01, value: p.penumbra, onChange: upd('penumbra') }).row,
        );
        spotsBox.append(d);
      });
    };
    ui.renderSpots = renderSpots;
    renderSpots();
    const zoneBox = (id, label) => {
      const z = lighting.zones[id];
      const k = numRow('Colour temp', { min: 0, max: 6500, step: 50, value: z.kelvin, unit: 'K', onChange: (v) => { lighting.setZone(id, { kelvin: v }); app.autosave(); } });
      return h('div', { class: 'spot' },
        h('label', { class: 'row chk' }, h('input', { type: 'checkbox', checked: z.on, onchange: (e) => { lighting.setZone(id, { on: e.target.checked }); app.autosave(); } }), h('b', {}, ` ${label}`)),
        (() => { const r = numRow('Dimmer', { min: 0, max: 2, step: 0.01, value: z.dim, onChange: (v) => { lighting.setZone(id, { dim: v }); if (id === 'inner') ui.innerQuick?.dim.set(v); app.autosave(); } }); (ui.zoneDims ??= {})[id] = r; return r.row; })(),
        k.row,
        h('div', { class: 'help' }, 'Colour temp 0 = each light keeps its own.'),
        h('div', { class: 'btns' }, h('button', { onclick: () => { lighting.addSpot(id); renderSpots(); app.autosave(); } }, `+ Light in ${id} space`)));
    };
    const L = units.led;
    const led = h('div', { class: 'spot' },
      h('label', { class: 'row chk' }, h('input', { type: 'checkbox', checked: L.on, onchange: (e) => units.setLed({ on: e.target.checked }) }), h('b', {}, ' LED inside the units (inner space only)')),
      h('label', { class: 'row' }, h('span', { class: 'lbl' }, 'LED colour'), h('input', { type: 'color', value: L.colour, oninput: (e) => units.setLed({ colour: e.target.value }) })),
      numRow('LED level', { min: 0, max: 2, step: 0.01, value: L.intensity, onChange: (v) => units.setLed({ intensity: v }) }).row,
      h('div', { class: 'help' }, 'Tip: dim the inner-space lighting to see the LEDs.'));
    s.body.append(
      h('div', { class: 'sub' }, 'Two lighting systems'),
      zoneBox('inner', 'Inner space (68 m², west)'),
      zoneBox('outer', 'Outer space (85 m², east)'),
      led,
      h('div', { class: 'sub' }, 'General'),
      fill.row,
      h('div', { class: 'help' }, 'Room fill = the soft general light of each space (follows each space\'s switch and dimmer). Global fill lights both spaces - keep it low so a dimmed space gets really dark.'),
      amb.row, exp.row,
      h('label', { class: 'row chk' }, sh, ' Shadows'),
      h('label', { class: 'row' }, h('span', { class: 'lbl' }, 'Wall colour'), wc, h('span', { class: 'lbl' }, ' Floor'), fc),
      h('div', { class: 'sub' }, 'Track lights (mounted 20 cm below the ceiling; positions in plan cm)'),
      spotsBox);
    panel.append(s.el);
  }

  // ---------------------------------------------------------------- layout I/O
  {
    // ---- versions: several named versions of the space, kept in this browser (+ download as a file to keep for sure)
    {
      const vs = section('Versions of the space', true);
      const KEY = 'pinrose.versions';
      const all = () => { try { return JSON.parse(localStorage.getItem(KEY) || '{}'); } catch { return {}; } };
      const put = (o) => localStorage.setItem(KEY, JSON.stringify(o));
      const name = h('input', { type: 'text', placeholder: 'Version name (e.g. "Inner space dense")', class: 'txt' });
      const list = h('div', { class: 'props' });
      const stamp = (t) => new Date(t).toLocaleString('he-IL', { dateStyle: 'short', timeStyle: 'short' });
      const render = () => {
        list.innerHTML = '';
        const o = all();
        const names = Object.keys(o).sort((a, b) => o[b].saved - o[a].saved);
        if (!names.length) list.append(h('div', { class: 'help' }, 'No versions yet.'));
        for (const n of names) {
          const v = o[n];
          list.append(h('div', { class: 'ver' },
            h('div', { class: 'vname' }, h('b', {}, n), h('span', { class: 'unit' }, ` · ${stamp(v.saved)} · ${v.units} units`)),
            h('div', { class: 'btns' },
              h('button', { class: 'hi', onclick: () => { try { app.openVersion(n, v.json); app.toast(`Opened "${n}"`); } catch (err) { app.toast('Open failed: ' + err.message, true); } } }, 'Open'),
              h('button', { onclick: () => { if (!confirm(`Replace "${n}" with the space as it is now?`)) return; const o2 = all(); o2[n] = { saved: Date.now(), units: app.units.units.length, json: layoutToJSON(app) }; put(o2); render(); app.toast(`"${n}" updated`); } }, 'Update'),
              h('button', { onclick: () => download(`pinrose-${n.replace(/[^\w\u0590-\u05ff-]+/g, '_')}.json`, v.json, 'application/json') }, '⬇ File'),
              h('button', { onclick: () => { if (!confirm(`Delete "${n}"?`)) return; const o2 = all(); delete o2[n]; put(o2); render(); } }, '✕'))));
        }
      };
      const save = () => {
        const n = name.value.trim() || `Version ${Object.keys(all()).length + 1}`;
        const o = all();
        if (o[n] && !confirm(`"${n}" exists — replace it?`)) return;
        o[n] = { saved: Date.now(), units: app.units.units.length, json: layoutToJSON(app) };
        try { put(o); } catch (err) { return app.toast('Could not save (browser storage full?) — use ⬇ File', true); }
        app.versionName = n;
        name.value = ''; render(); app.toast(`Saved "${n}"`);
      };
      name.addEventListener('keydown', (e) => { if (e.key === 'Enter') save(); });
      ui.renderVersions = render;
      render();
      vs.body.append(
        h('div', { class: 'row' }, name),
        h('div', { class: 'btns' }, h('button', { class: 'hi', onclick: save }, '💾 Save this version')),
        list,
        h('div', { class: 'help' }, 'A version keeps everything: units, rails and curves, partitions, lights, wall tone, sockets / window. Versions live in this browser on this computer — "⬇ File" keeps a copy you can open anywhere (Layout → Load file).'));
      panel.append(vs.el);
    }
    const s = section('Layout', false);
    const seed = h('input', { type: 'number', class: 'num', value: app.seed });
    const count = h('input', { type: 'number', class: 'num', value: GEN_DEFAULTS.count, min: 1, max: 240 });
    const file = h('input', { type: 'file', accept: '.json,application/json', style: 'display:none', onchange: async (e) => {
      const f = e.target.files[0]; if (!f) return;
      try { app.loadLayout(parseLayout(await f.text())); app.toast(`Loaded ${f.name}`); } catch (err) { app.toast('Load failed: ' + err.message, true); }
      file.value = '';
    } });
    const stamp = () => new Date().toISOString().slice(0, 16).replace(/[:T]/g, '-');
    s.body.append(
      h('div', { class: 'row' }, h('span', { class: 'lbl' }, 'Seed'), seed, h('span', { class: 'lbl' }, 'Units'), count,
        h('button', { onclick: () => { app.seed = +seed.value; app.setUnits(generateLayout(room, { seed: app.seed, count: +count.value })); app.toast(`Generated ${count.value} units, seed ${seed.value}`); } }, 'Generate')),
      h('div', { class: 'btns' },
        h('button', { onclick: () => { localStorage.setItem('pinrose.layout', layoutToJSON(app)); app.toast('Saved in this browser'); } }, 'Save (browser)'),
        h('button', { onclick: () => { const t = localStorage.getItem('pinrose.layout'); if (!t) return app.toast('Nothing saved yet', true); app.loadLayout(parseLayout(t)); app.toast('Loaded from browser'); } }, 'Load (browser)'),
        h('button', { onclick: () => { const t = localStorage.getItem('pinrose.autosave'); if (!t) return app.toast('No autosave', true); app.loadLayout(parseLayout(t)); app.toast('Restored autosave'); } }, 'Restore autosave'),
      ),
      h('div', { class: 'btns' },
        h('button', { onclick: () => download(`pinrose-layout-${stamp()}.json`, layoutToJSON(app)) }, 'Download JSON'),
        h('button', { onclick: () => file.click() }, 'Upload JSON'), file,
        h('button', { onclick: () => download(`pinrose-install-${stamp()}.csv`, layoutToCSV(room, units.units), 'text/csv') }, 'Export CSV'),
        h('button', { onclick: () => app.export3D('stl'), title: 'Static 3D snapshot of the whole space (mm, Z up). SketchUp for Web imports STL only with a subscription - use the SketchUp (.dae) export below.' }, 'Export 3D (STL)'),
      ),
      h('div', { class: 'help' }, 'CSV: distance along wall is from the first point of the wall in room.json; height = funnel centre above floor; orientation = roll of the teardrop tip from vertical, counter-clockwise positive, facing the wall.'),
    );
    panel.append(s.el);
  }

  // ---- Export 3D for SketchUp: the current space (what is on screen) as COLLADA / GLB / STL
  {
    const s = section('Export 3D for SketchUp', false);
    const ceil = h('input', { type: 'checkbox' }), lights = h('input', { type: 'checkbox' }), printed = h('input', { type: 'checkbox', checked: true });
    const opts = () => ({ ceiling: ceil.checked, lights: lights.checked, printed: printed.checked });
    const go = async (fmt) => { try { await app.export3D(fmt, opts()); } catch (err) { console.error(err); app.toast('Export failed: ' + err.message, true); } };
    s.body.append(
      h('div', { class: 'btns' },
        h('button', { class: 'hi', onclick: () => go('dae'), title: 'COLLADA .dae - SketchUp: File > Import > COLLADA (*.dae). Works in SketchUp Pro, Make and the free web version.' }, '⬇ Export 3D for SketchUp (.dae)'),
      ),
      h('div', { class: 'btns' },
        h('button', { onclick: () => go('glb'), title: 'glTF binary (metres): Blender, web viewers, SketchUp with a glTF extension' }, 'GLB'),
        h('button', { onclick: () => go('stl'), title: 'One mesh, millimetres, Z up (no groups)' }, 'STL'),
      ),
      h('label', { class: 'row' }, ceil, ' Ceiling planes'),
      h('label', { class: 'row' }, lights, ' Spot-light fixtures'),
      h('label', { class: 'row' }, printed, ' Pinroses as the printed cover of their type'),
      h('div', { class: 'help' }, 'Exports what you see now (your edited version): walls with the window opening, floor, the real ceiling grid, every channel as a real 17x17 / 17x30 mm box, sockets, the pier, partitions and every Pinrose with its type and rotation. Real size in metres, Z up. In SketchUp every category is its own group (Walls, CeilingGrid, Channel_thick_17x30, Channel_thin_17x17, Channel_3D, Pinrose_+12 ...) with its own material, and each Pinrose type is one component - use Tags to hide / show them.'),
    );
    panel.append(s.el);
  }

  { const rs = ui.refreshSelection; ui.refreshSelection = () => { rs(); ui.refreshV4?.(); }; }
  ui.refreshAll = () => { ui.renderArms?.(); ui.refreshProfiles?.(); ui.refreshPartitions?.(); ui.refreshSelection?.(); ui.renderFeatures?.(); };
  return ui;
}
