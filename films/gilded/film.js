'use strict';
// "Ney nima hikoya qiladi?" — one tall gilded miniature (2000×3556 world units), read bottom to top:
// reed bed by the river → the ney player → Rumiy in a gold niche → Attor's seven cities on a winding road.
// Timing comes from window.TIMING (narration lines with word times); render(t) depends only on t.

const WW = 2000, WH = 3556, BRD = 70;
const SKIN = '#e6c09a', SKIN_D = '#b98a62', CANE = '#cfa96a', CANE_D = '#8f6a34';

// ---------------------------------------------------------------- timing
const TM = window.TIMING || { lines: [6.5, 8.6, 8.0, 7.2, 10.4, 4.2].map((d, i, a) => ({ start: .4 + a.slice(0, i).reduce((s, x) => s + x + .45, 0), dur: d, text: 'namuna matn '.repeat(Math.round(d * 1.6)), words: [] })) };
TM.lines.forEach(L => { if (!L.words || !L.words.length) { const ws = L.text.split(/\s+/).filter(Boolean); L.words = ws.map((w, i) => [L.start + L.dur * i / ws.length, L.start + L.dur * (i + 1) / ws.length, w]); } else if (L.words[0][0] < L.start - .01) L.words = L.words.map(w => [w[0] + L.start, w[1] + L.start, w[2]]); });
const T = TM.lines.map(L => L.start), D = TM.lines.map(L => L.dur);
const DUR = TM.total || (T[5] + D[5] + 1.6);

// ---------------------------------------------------------------- world
let WD = {};
function buildWorld() {
  const R = mulberry(17);
  WD.stars = []; for (let i = 0; i < 150; i++) { const x = 120 + R() * (WW - 240), y = 100 + R() * 2600; if (Math.abs(x - 1000) < 330 && y > 1150 && y < 1800) continue; WD.stars.push({ x, y, r: 7 + R() * 13, rot: R() }); }
  // road of the seven cities (bottom → top)
  WD.road = [[1000, 1010], [1480, 900], [560, 770], [1440, 630], [600, 490], [1360, 350], [1000, 200]];
  WD.roadC = catmull(WD.road, 10); WD.roadL = arclen(WD.roadC);
  WD.cities = WD.road.map((p, i) => ({ x: p[0], y: p[1] - 18, s: .62 + .06 * i * 0 + (i === 6 ? .25 : 0) - (i % 2 ? .04 : 0), i, sR: arcAt(p) }));
  WD.spires = [];
  const sp = (bx, by, w, h, lean, col, colD, top, pale) => WD.spires.push({ pts: spirePts(bx, by, w, h, lean, R), bx, by, w, h, col, colD, top, pale });
  // rock clusters holding the cities (back first)
  WD.road.forEach((p, i) => { if (i === 0) return; sp(p[0] + (i % 2 ? 70 : -70), p[1] + 260, 230, 300, (i % 2 ? -.08 : .08), i % 2 ? LILAC : ASH, i % 2 ? LILAC_D : ASH_D, LILAC_L, true); sp(p[0], p[1] + 230, 300, 250, (i % 2 ? .06 : -.06), i % 3 ? VERDI : ROSE, i % 3 ? VERDI_D : ROSE_D, '#fbeee6', false); });
  // flanking clusters for the niche and the player
  [[230, 1880, 1], [1770, 1880, -1], [260, 2700, 1], [1740, 2640, -1]].forEach(([x, y, d]) => { sp(x + 60 * d, y, 260, 520, .1 * d, LILAC, LILAC_D, LILAC_L, true); sp(x - 40 * d, y + 30, 330, 640, -.07 * d, VERDI, VERDI_D, '#d9f0e6', false); sp(x + 120 * d, y + 40, 200, 330, .12 * d, ROSE, ROSE_D, '#fbeee6', false); });
  // reeds
  WD.reeds = []; for (let i = 0; i < 46; i++) { const x = 90 + i * 40 + R() * 22, base = 3250 + R() * 40, h = 330 + R() * 260; if (Math.abs(x - 900) < 26) continue; WD.reeds.push({ x, base, h, bend: (R() - .5) * 70, c: R() < .5 ? VERD : VERDI, ph: R() * TAU }); }
  WD.ribbon = catmull([[812, 2266], [700, 2330], [640, 2480], [700, 2620], [620, 2780], [560, 2900], [620, 3020], [905, 3150]], 10); WD.ribbonL = arclen(WD.ribbon);
}
function arcAt(p) { let bi = 0, bd = 1e18; WD.roadC.forEach((q, j) => { const d = (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2; if (d < bd) { bd = d; bi = j; } }); return WD.roadL[bi]; }

// ---------------------------------------------------------------- pigment helpers
function paint(g, p, col, colD, rim = 10, lw = 2.4) { g.fillStyle = col; g.fill(p); rimShade(g, p, colD, rim); ink(g, p, lw); maskErase(g, p); }
function scallopCloud(q, x, y, w, n, r) { q.moveTo(x, y); for (let i = 0; i < n; i++) { const cx = x + (i + .5) * w / n; q.arc(cx, y, w / n / 2, Math.PI, 0); } q.lineTo(x + w, y + r); q.lineTo(x, y + r); q.closePath(); }

function drawSky(g, vr) {
  const p = P2(q => q.rect(-50, -50, WW + 100, WH + 100));
  g.fillStyle = ULTRA; g.fill(p);
  g.save(); g.globalAlpha = .5; g.globalCompositeOperation = 'multiply'; const gp = g.createPattern(GRAINC, 'repeat'); g.fillStyle = gp; g.fill(p); g.restore();
  const gr = g.createLinearGradient(0, 0, 0, WH); gr.addColorStop(0, rgba(ULTRA_D, .55)); gr.addColorStop(.6, rgba(ULTRA_D, .1)); gr.addColorStop(1, rgba(ULTRA_D, .3)); g.fillStyle = gr; g.fill(p);
  maskErase(g, p);
  for (const s of WD.stars) { if (s.x < vr[0] - 40 || s.x > vr[2] + 40 || s.y < vr[1] - 40 || s.y > vr[3] + 40) continue;
    const c = P2(q => star8(q, s.x, s.y, s.r, .42, s.rot)); leaf(g, c, [s.x - s.r, s.y - s.r, s.r * 2, s.r * 2], { lw: 1.6, rimW: 2 }); gpush(s.x, s.y, s.r * 3, .7); }
}
function drawSpire(g, S) {
  const p = polyPath(S.pts, true); g.fillStyle = S.col; g.fill(p);
  g.save(); g.clip(p); const tip = S.pts.reduce((a, q) => q[1] < a[1] ? q : a, S.pts[0]);
  g.fillStyle = rgba(S.colD, S.pale ? .32 : .5); g.beginPath(); g.moveTo(tip[0] + S.w * .02, tip[1] - 5); g.lineTo(S.bx + S.w * .6, S.by + 5); g.lineTo(S.bx + S.w * .1, S.by + 5); g.closePath(); g.fill();
  g.strokeStyle = S.colD; g.lineWidth = Math.max(4, S.w * .03); g.stroke(p); g.restore();
  ink(g, p, S.pale ? 2.0 : 2.6, S.pale ? '#4a3a40' : INK);
  g.strokeStyle = 'rgba(255,252,238,.85)'; g.lineWidth = 2.4 * LWH; g.lineCap = 'round'; let st = 0; const R = mulberry(Math.round(S.bx * 7 + S.h));
  for (let k = 1; k < S.pts.length - 1; k++) { const a = S.pts[k], b = S.pts[k + 1]; if (Math.abs(a[1] - b[1]) < .5 && Math.abs(a[0] - b[0]) > 2) { const d = Math.sign(b[0] - a[0]); g.beginPath(); g.moveTo(a[0] + d * 3, a[1] + 4); g.lineTo(b[0] - d * 3, b[1] + 4); g.stroke(); if (!S.pale && (st++ % 2 === 0)) triad(g, (a[0] + b[0]) / 2, a[1] + 16, 2.6, .85, R() * TAU); } }
  g.strokeStyle = rgba(S.top, .9); g.lineWidth = 2.4 * LWH * 1.6; g.beginPath(); g.moveTo(tip[0] - S.w * .04, tip[1] + S.h * .05); g.lineTo(lerp(tip[0], S.bx - S.w * .3, .45), lerp(tip[1], S.by, .45)); g.stroke();
  maskErase(g, p);
}
function inView(vr, x0, y0, x1, y1) { return !(x1 < vr[0] || x0 > vr[2] || y1 < vr[1] || y0 > vr[3]); }

// ---------------------------------------------------------------- figures (flat robe, rim, ink, white lead; face and hands visible)
function face(g, x, y, r, o = {}) {
  const h = P2(q => q.arc(x, y, r, 0, TAU)); g.fillStyle = SKIN; g.fill(h); rimShade(g, h, SKIN_D, r * .18); ink(g, h, 2);
  if (o.beard) { const b = P2(q => { q.moveTo(x - r * .85, y + r * .1); q.quadraticCurveTo(x - r * .6, y + r * 1.7, x + r * .2, y + r * 1.9); q.quadraticCurveTo(x + r * .9, y + r * 1.2, x + r * .9, y + r * .25); q.quadraticCurveTo(x + r * .2, y + r * .8, x - r * .85, y + r * .1); }); paint(g, b, o.beard, '#2b2b30', 4, 1.8); hiLine(g, [[x - r * .3, y + r * .8], [x, y + r * 1.4]], 1.2, .5); }
  g.fillStyle = INK; g.beginPath(); g.arc(x + r * .38, y - r * .12, r * .1, 0, TAU); g.fill();
  g.strokeStyle = INK; g.lineWidth = 1.6 * LWK; g.beginPath(); g.moveTo(x + r * .2, y - r * .36); g.quadraticCurveTo(x + r * .4, y - r * .45, x + r * .62, y - r * .32); g.stroke();
  g.beginPath(); g.moveTo(x + r * .92, y - r * .05); g.lineTo(x + r * 1.05, y + r * .25); g.lineTo(x + r * .86, y + r * .3); g.stroke();
  maskErase(g, h);
}
function turban(g, x, y, r, col = WHITE, colD = '#c9c1b0', tall = 0) {
  if (tall) { const hat = P2(q => { q.moveTo(x - r * .62, y); q.lineTo(x - r * .5, y - r * tall); q.quadraticCurveTo(x, y - r * (tall + .25), x + r * .5, y - r * tall); q.lineTo(x + r * .62, y); q.closePath(); }); paint(g, hat, '#8a6a4e', '#5e4430', 6, 2); hiLine(g, [[x - r * .35, y - r * .3], [x - r * .3, y - r * (tall - .3)]], 1.6, .55); }
  const t = P2(q => q.ellipse(x, y, r * 1.08, r * .58, 0, 0, TAU)); paint(g, t, col, colD, 6, 2);
  g.strokeStyle = rgba('#8c8070', .8); g.lineWidth = 1.6 * LWK; for (let k = -1; k <= 1; k++) { g.beginPath(); g.ellipse(x, y + k * r * .14, r * .95, r * .3, -.12, Math.PI * .1, Math.PI * .9); g.stroke(); }
}
// seated figure facing right, local origin at the seat (ground contact, centre), s = scale
function seated(g, x, y, s, o) {
  g.save(); g.translate(x, y); g.scale(s * (o.flip ? -1 : 1), s);
  const robe = P2(q => { q.moveTo(-70, 0); q.lineTo(-62, -120); q.quadraticCurveTo(-52, -170, -6, -178); q.quadraticCurveTo(38, -176, 50, -130); q.quadraticCurveTo(70, -70, 120, -52); q.quadraticCurveTo(150, -36, 140, 0); q.closePath(); });
  paint(g, robe, o.robe, o.robeD, 12, 2.6);
  hiLine(g, [[-52, -150], [-58, -40]], 2.2, .8); pearlLine(g, [[-66, -6], [136, -6]], 16, 2.2, .85);
  g.strokeStyle = rgba(o.robeD, .9); g.lineWidth = 2.4 * LWK; for (const k of [0, 1, 2]) { g.beginPath(); g.moveTo(-30 + k * 26, -40); g.quadraticCurveTo(-20 + k * 30, -15, -14 + k * 32, -4); g.stroke(); }
  if (o.mantle) { const m = P2(q => { q.moveTo(-64, -40); q.quadraticCurveTo(-60, -150, -6, -172); q.quadraticCurveTo(-30, -110, -26, -30); q.closePath(); }); paint(g, m, o.mantle, o.mantleD, 8, 2.2); }
  face(g, 4, -205, 30, { beard: o.beard });
  turban(g, 0, -236, 30, o.hat || WHITE, '#c9c1b0', o.tall || 0);
  if (o.draw) o.draw(g);
  g.restore();
}
function standing(g, x, y, s, o) {
  g.save(); g.translate(x, y); g.scale(s * (o.flip ? -1 : 1), s);
  const robe = P2(q => { q.moveTo(-50, 0); q.lineTo(-42, -190); q.quadraticCurveTo(-36, -238, 0, -244); q.quadraticCurveTo(38, -238, 42, -190); q.lineTo(56, 0); q.closePath(); });
  paint(g, robe, o.robe, o.robeD, 10, 2.6); hiLine(g, [[-30, -215], [-36, -30]], 2.2, .8); pearlLine(g, [[-46, -8], [52, -8]], 15, 2.2, .85);
  face(g, 2, -270, 28, { beard: o.beard }); turban(g, 0, -298, 28, o.hat || WHITE, '#c9c1b0', o.tall || 0);
  if (o.draw) o.draw(g);
  g.restore();
}
function arm(g, pts, w, col, colD) { const p = tubePath(pts, pts.map(() => w)); paint(g, p, col, colD, 5, 2.2); }
function hand(g, x, y, r) { const h = P2(q => q.arc(x, y, r, 0, TAU)); g.fillStyle = SKIN; g.fill(h); ink(g, h, 1.8); maskErase(g, h); }
function ney(g, x0, y0, x1, y1, w = 14) {
  const p = tubePath([[x0, y0], [x1, y1]], [w, w], false, false); paint(g, p, CANE, CANE_D, 4, 2.2);
  const L = Math.hypot(x1 - x0, y1 - y0), ux = (x1 - x0) / L, uy = (y1 - y0) / L;
  g.strokeStyle = INK; g.lineWidth = 1.6 * LWK; for (const u of [.2, .42, .64, .86]) { g.beginPath(); g.moveTo(x0 + ux * L * u - uy * w / 2, y0 + uy * L * u + ux * w / 2); g.lineTo(x0 + ux * L * u + uy * w / 2, y0 + uy * L * u - ux * w / 2); g.stroke(); }
  g.fillStyle = INK; for (const u of [.52, .58, .7, .76, .82]) { g.beginPath(); g.arc(x0 + ux * L * u, y0 + uy * L * u, w * .16, 0, TAU); g.fill(); }
  hiLine(g, [[x0 + ux * 10 - uy * w * .25, y0 + uy * 10 + ux * w * .25], [x1 - ux * 10 - uy * w * .25, y1 - uy * 10 + ux * w * .25]], 1.6, .75);
  const tip = P2(q => q.rect(-1, -1, 0, 0)); void tip;
  const ring = tubePath([[x1 - ux * 16, y1 - uy * 16], [x1, y1]], [w * 1.25, w * 1.25], false, false); leaf(g, ring, [Math.min(x1, x1 - ux * 16) - w, Math.min(y1, y1 - uy * 16) - w, 40 + w * 2, 40 + w * 2], { lw: 1.6, rimW: 2 });
}

// ---------------------------------------------------------------- zones
function drawCities(g, t, vr, lit) {
  for (const S of WD.spires) if (S.by < 1300 && inView(vr, S.bx - S.w, S.by - S.h - 60, S.bx + S.w, S.by + 20)) drawSpire(g, S);
  // the road, dark gold; lit up to `lit.s`
  const road = polyPath(WD.roadC); leafCord(g, road, 16, { ink: 3 });
  WD.cities.forEach((c, i) => { if (!inView(vr, c.x - 140, c.y - 200, c.x + 140, c.y + 60)) return; city(g, c, i); });
  // the two walkers: Rumiy at the first turn, Attor at the last city
  standing(g, 940, 1002, .34, { robe: VERM, robeD: VERM_D, beard: '#3b3330', hat: WHITE });
  standing(g, 1080, 196, .3, { robe: AZUR, robeD: AZUR_D, beard: '#ece6da', hat: WHITE, flip: true });
}
function city(g, c, i) {
  const s = c.s, x = c.x, y = c.y;
  g.save(); g.translate(x, y); g.scale(s, s);
  const wall = P2(q => { q.moveTo(-120, 30); q.lineTo(-120, -50); for (let k = 0; k < 8; k++) { const xx = -120 + k * 30; q.lineTo(xx, -62); q.lineTo(xx + 15, -62); q.lineTo(xx + 15, -50); q.lineTo(xx + 30, -50); } q.lineTo(120, 30); q.closePath(); });
  paint(g, wall, i % 2 ? ROSE : LILAC_L, i % 2 ? ROSE_D : LILAC_D, 8, 2.4);
  g.fillStyle = INK; for (const xx of [-80, -20, 40, 90]) { g.beginPath(); g.moveTo(xx - 7, 10); g.lineTo(xx - 7, -14); g.arc(xx, -14, 7, Math.PI, 0); g.lineTo(xx + 7, 10); g.fill(); }
  const tower = P2(q => q.rect(60, -150, 44, 100)); paint(g, tower, VERM, VERM_D, 6, 2.2);
  const tt = P2(q => { q.moveTo(54, -150); q.lineTo(82, -196); q.lineTo(110, -150); q.closePath(); }); leaf(g, tt, [54, -196, 56, 46], { lw: 2 });
  const drum = P2(q => q.rect(-58, -110, 96, 60)); paint(g, drum, WHITE, '#cfc6b4', 6, 2.2);
  const dome = P2(q => { q.moveTo(-66, -108); q.bezierCurveTo(-66, -190, -10, -206, -10, -232); q.bezierCurveTo(-10, -206, 46, -190, 46, -108); q.closePath(); });
  leaf(g, dome, [-66, -232, 112, 124], { lw: 2.6, rimW: 6 });
  pearlLine(g, [[-54, -104], [36, -104]], 12, 2.4, .9);
  g.restore();
  gpush(x - 10 * s, y - 160 * s, 150 * s, 1); gpush(x + 82 * s, y - 175 * s, 60 * s, .8);
}
function drawNiche(g, t, vr) {
  if (!inView(vr, 600, 1050, 1400, 1900)) return;
  const cx = 1000, top = 1080, bot = 1800, hw = 330;
  const arch = (w, tp) => P2(q => { q.moveTo(cx - w, bot); q.lineTo(cx - w, top + 300); q.quadraticCurveTo(cx - w, tp + 60, cx, tp); q.quadraticCurveTo(cx + w, tp + 60, cx + w, top + 300); q.lineTo(cx + w, bot); q.closePath(); });
  const outer = arch(hw + 44, top - 50), inner = arch(hw, top);
  g.fillStyle = VERM; g.fill(outer); rimShade(g, outer, VERM_D, 12); ink(g, outer, 2.8); maskErase(g, outer);
  pearlLine(g, [[cx - hw - 22, bot - 10], [cx - hw - 22, top + 300]], 22, 3, .9); pearlLine(g, [[cx + hw + 22, top + 300], [cx + hw + 22, bot - 10]], 22, 3, .9);
  leaf(g, inner, [cx - hw, top, hw * 2, bot - top], { lw: 2.8, rimW: 10 });
  // punched diaper on the gold ground
  g.save(); g.clip(inner); for (let yy = top + 40; yy < bot; yy += 46) for (let xx = cx - hw + 23 * ((yy / 46) % 2); xx < cx + hw; xx += 46) { g.fillStyle = 'rgba(96,52,6,.55)'; g.beginPath(); g.arc(xx, yy, 2.6, 0, TAU); g.fill(); g.fillStyle = 'rgba(255,246,200,.35)'; g.beginPath(); g.arc(xx - 1, yy - 1, 1, 0, TAU); g.fill(); } g.restore();
  for (let k = 0; k < 6; k++) gpush(cx + (k % 3 - 1) * 200, top + 160 + (k / 3 | 0) * 380, 220, .9);
  // floor (verdigris tiles) and the carpet
  const floor = P2(q => q.rect(cx - hw, bot - 120, hw * 2, 120)); paint(g, floor, VERDI, VERDI_D, 8, 2.4);
  const carpet = P2(q => q.rect(cx - 230, bot - 112, 420, 40)); paint(g, carpet, VERM, VERM_D, 6, 2); pearlLine(g, [[cx - 222, bot - 92], [cx + 182, bot - 92]], 18, 2.4, .9);
  // the lamp on a stand
  const lx = cx + 250, ly = bot - 330; const stand = P2(q => q.rect(lx - 5, ly + 20, 10, 190)); paint(g, stand, ASH, ASH_D, 3, 1.8);
  const bowl = P2(q => { q.moveTo(lx - 34, ly + 10); q.quadraticCurveTo(lx, ly + 44, lx + 34, ly + 10); q.closePath(); }); leaf(g, bowl, [lx - 34, ly, 68, 40], { lw: 2 });
  const fl = 1 + .08 * Math.sin(t * 13) + .05 * Math.sin(t * 29); const flame = P2(q => { q.moveTo(lx, ly + 8); q.quadraticCurveTo(lx - 12 * fl, ly - 12, lx, ly - 40 * fl); q.quadraticCurveTo(lx + 12 * fl, ly - 12, lx, ly + 8); });
  g.fillStyle = '#f6d27a'; g.fill(flame); g.fillStyle = '#fff6dc'; g.beginPath(); g.ellipse(lx, ly - 6, 4, 10 * fl, 0, 0, TAU); g.fill(); ink(g, flame, 1.4, '#7a3a14'); maskErase(g, flame);
  WD.lamp = [lx, ly - 14];
  // Rumiy writing
  seated(g, cx - 60, bot - 110, 1.15, { robe: VERM, robeD: VERM_D, mantle: ULTRA, mantleD: ULTRA_D, beard: '#3b3330', hat: WHITE, draw: g2 => {
    const sc = P2(q => { q.moveTo(50, -88); q.lineTo(150, -100); q.lineTo(156, -70); q.lineTo(56, -58); q.closePath(); }); g2.fillStyle = VELL; g2.fill(sc); ink(g2, sc, 1.8); maskErase(g2, sc);
    g2.strokeStyle = rgba(GALL, .8); g2.lineWidth = 1.4 * LWK; for (let k = 0; k < 3; k++) { g2.beginPath(); g2.moveTo(64, -80 + k * 8 - k * 1.2); for (let x = 64; x < 140; x += 6) g2.lineTo(x, -80 + k * 8 - (x - 64) * .1 + Math.sin(x * .7 + k) * 1.4); g2.stroke(); }
    arm(g2, [[10, -150], [60, -110], [100, -88]], 22, ULTRA, ULTRA_D); hand(g2, 104, -86, 10);
    g2.strokeStyle = INK; g2.lineWidth = 2 * LWK; g2.beginPath(); g2.moveTo(104, -86); g2.lineTo(126, -116); g2.stroke();
  } });
}
function drawPlayer(g, t, vr, heart, rib) {
  if (!inView(vr, 300, 1900, 1700, 2650)) return;
  const hill = P2(q => { q.moveTo(560, 2520); q.quadraticCurveTo(820, 2320, 1060, 2330); q.quadraticCurveTo(1300, 2340, 1500, 2520); q.lineTo(1500, 2700); q.lineTo(560, 2700); q.closePath(); });
  paint(g, hill, VERD, VERD_D, 16, 2.6); hiLine(g, [[700, 2420], [900, 2350]], 2.4, .6); pearlLine(g, [[980, 2352], [1250, 2370]], 24, 2.6, .8);
  const R = mulberry(4); for (let i = 0; i < 40; i++) { const x = 640 + R() * 800, y = 2400 + R() * 260; triad(g, x, y, 2.4, .8, R() * TAU); }
  seated(g, 1040, 2336, 1.1, { robe: WHITE, robeD: '#bdb5a5', mantle: '#8a6a4e', mantleD: '#5e4430', beard: '#5a4a40', hat: WHITE, tall: 2.1, flip: true, draw: g2 => {
    // the ney held to the lips, slanting down-forward
    arm(g2, [[-10, -150], [40, -150], [92, -170]], 22, WHITE, '#bdb5a5'); arm(g2, [[-20, -120], [70, -118], [140, -140]], 22, WHITE, '#bdb5a5');
    ney(g2, 36, -200, 230, -112, 15); hand(g2, 96, -172, 10); hand(g2, 146, -142, 10);
    // the heart roundel on the chest
    const hx = -8, hy = -140, k = heart; const hp = P2(q => { q.moveTo(hx, hy + 26); q.bezierCurveTo(hx - 40, hy, hx - 28, hy - 30, hx, hy - 16); q.bezierCurveTo(hx + 28, hy - 30, hx + 40, hy, hx, hy + 26); });
    leaf(g2, hp, [hx - 34, hy - 30, 68, 58], { lw: 2.2, rimW: 4, dim: lerp(.85, 0, k) }); pearls(g2, hx, hy - 2, 44, 18, 2.4, .85);
  } });
  WD.heart = [1040 + 8 * 1.1, 2336 - 140 * 1.1]; gpush(WD.heart[0], WD.heart[1], 90, 1);
  // the song: a gold ribbon flowing back to the reeds (grows with rib 0..1)
  if (rib > 0) { const n = Math.max(2, Math.round(WD.ribbon.length * rib)), pts = WD.ribbon.slice(0, n); const ws = pts.map((p, i) => 6 + 10 * Math.sin(Math.PI * i / (WD.ribbon.length - 1)));
    leaf(g, tubePath(pts, ws), [500, 2240, 460, 940], { lw: 1.6, rimW: 2 }); for (let i = 0; i < n; i += 8) gpush(pts[i][0], pts[i][1], 50, .7); }
}
function drawReeds(g, t, vr) {
  if (!inView(vr, 0, 2600, WW, WH)) return;
  const meadow = P2(q => { q.moveTo(-40, 2900); q.quadraticCurveTo(500, 2800, 1000, 2860); q.quadraticCurveTo(1500, 2920, 2040, 2840); q.lineTo(2040, 3300); q.lineTo(-40, 3300); q.closePath(); });
  paint(g, meadow, VERD, VERD_D, 18, 2.6); const R = mulberry(9); for (let i = 0; i < 70; i++) triad(g, R() * WW, 2900 + R() * 360, 2.4, .8, R() * TAU);
  const river = P2(q => { q.moveTo(-40, 3290); q.quadraticCurveTo(1000, 3240, 2040, 3300); q.lineTo(2040, WH + 40); q.lineTo(-40, WH + 40); q.closePath(); });
  paint(g, river, AZUR, AZUR_D, 14, 2.6);
  g.strokeStyle = 'rgba(255,252,238,.8)'; g.lineWidth = 2.2 * LWH; for (let k = 0; k < 9; k++) { const y = 3330 + k * 26, ph = t * .8 + k; g.beginPath(); for (let x = -20; x < WW + 20; x += 8) { const yy = y + Math.sin(x / 70 + ph) * 6; x === -20 ? g.moveTo(x, yy) : g.lineTo(x, yy); } g.stroke(); }
  for (const r of WD.reeds) { const sway = Math.sin(t * 1.3 + r.ph) * 8; const pts = [[r.x, r.base], [r.x + r.bend * .3 + sway * .3, r.base - r.h * .5], [r.x + r.bend + sway, r.base - r.h]];
    paint(g, tubePath(pts, [12, 9, 5]), r.c, VERD_D, 3, 1.8);
    const lf = P2(q => { q.moveTo(r.x, r.base - r.h * .3); q.quadraticCurveTo(r.x + 50, r.base - r.h * .45, r.x + 70 + sway, r.base - r.h * .6); q.quadraticCurveTo(r.x + 30, r.base - r.h * .38, r.x, r.base - r.h * .26); }); paint(g, lf, VERD_L, VERD_D, 2, 1.6);
    const hx = r.x + r.bend + sway, hy = r.base - r.h; const head = P2(q => q.ellipse(hx, hy - 22, 9, 30, r.bend * .002, 0, TAU)); paint(g, head, '#8a6a4e', '#5e4430', 3, 1.6); }
  // the stump where one reed was cut
  const st = tubePath([[900, 3262], [902, 3190]], [13, 12], false, false); paint(g, st, VERD, VERD_D, 3, 1.8); g.strokeStyle = INK; g.lineWidth = 2 * LWK; g.beginPath(); g.moveTo(893, 3196); g.lineTo(911, 3186); g.stroke();
  // the cutter, holding the cut reed and a sickle
  standing(g, 780, 3150, 1.05, { robe: AZUR, robeD: AZUR_D, beard: '#3b3330', hat: WHITE, draw: g2 => {
    arm(g2, [[20, -210], [70, -190], [96, -230]], 22, AZUR, AZUR_D); hand(g2, 98, -234, 10);
    const reed = tubePath([[98, -234], [150, -470]], [11, 7], false, false); paint(g2, reed, VERDI, VERDI_D, 3, 1.8);
    arm(g2, [[-20, -200], [-50, -150], [-40, -110]], 22, AZUR, AZUR_D); hand(g2, -40, -106, 10);
    const sk = P2(q => { q.moveTo(-40, -106); q.lineTo(-40, -70); q.arc(-14, -70, 26, Math.PI, Math.PI * 1.9); }); g2.strokeStyle = '#c9ccd3'; g2.lineWidth = 6; g2.stroke(sk); ink(g2, sk, 1.4);
  } });
}
function drawClouds(g, vr) {
  for (const [y, x0, w] of [[1980, -60, 900], [1990, 1160, 900], [1090, -80, 700], [1100, 1380, 700]]) { if (!inView(vr, x0, y - 80, x0 + w, y + 90)) continue;
    const c = P2(q => scallopCloud(q, x0, y, w, 9, 70)); paint(g, c, '#e9e3f2', LILAC_D, 10, 2.2); pearlLine(g, [[x0 + 30, y + 40], [x0 + w - 30, y + 40]], 26, 2.4, .8); }
}
function drawBorder(g, k) {
  if (k <= 0) return; const b = BRD;
  g.save(); const outer = P2(q => { q.rect(-10, -10, WW + 20, WH + 20); q.rect(b, b, WW - 2 * b, WH - 2 * b); });
  const L = k * WW * .52, Lh = k * WH * .52; const clipG = P2(q => { q.rect(-10, -10, L + 10, b + 10); q.rect(WW - L, -10, L + 10, b + 10); q.rect(-10, WH - b, L + 10, b + 10); q.rect(WW - L, WH - b, L + 10, b + 10); q.rect(-10, -10, b + 10, Lh + 10); q.rect(-10, WH - Lh, b + 10, Lh + 10); q.rect(WW - b, -10, b + 10, Lh + 10); q.rect(WW - b, WH - Lh, b + 10, Lh + 10); });
  g.clip(clipG); g.clip(outer, 'evenodd');
  const segL = 280; for (let x = 0; x < WW; x += segL) for (const y of [0, WH - b]) { const p = P2(q => q.rect(x, y, segL, b)); const v = (x / segL) % 2; paint(g, p, v ? VERM : ULTRA, v ? VERM_D : ULTRA_D, 10, 2.2); }
  for (let y = 0; y < WH; y += segL) for (const x of [0, WW - b]) { const p = P2(q => q.rect(x, y, b, segL)); const v = (y / segL) % 2; paint(g, p, v ? VERM : ULTRA, v ? VERM_D : ULTRA_D, 10, 2.2); }
  for (let x = segL; x < WW; x += segL) for (const yy of [b / 2, WH - b / 2]) { const c = P2(q => star8(q, x, yy, 26, .45)); leaf(g, c, [x - 26, yy - 26, 52, 52], { lw: 2 }); gpush(x, yy, 70, .8); }
  for (let y = segL; y < WH; y += segL) for (const xx of [b / 2, WW - b / 2]) { const c = P2(q => star8(q, xx, y, 26, .45)); leaf(g, c, [xx - 26, y - 26, 52, 52], { lw: 2 }); gpush(xx, y, 70, .8); }
  g.restore();
}

// ---------------------------------------------------------------- the opening holy card (screen space): quatrefoil window on a gold ground
function quatrefoil(cx, cy, L, R) {   // one outline: the outer arc of each lobe, from one lobe crossing to the next
  const t = L / Math.SQRT2 + Math.sqrt(R * R - L * L / 2), px = t / Math.SQRT2, span = Math.atan2(px, px - L);
  return P2(q => { for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2; q.arc(cx + Math.cos(a) * L, cy + Math.sin(a) * L, R, a - span, a + span); } q.closePath(); }); }
const QF = { x: 540, y: 760, L: 190, R: 200 };
function drawCard(g, s, title) {   // s: scale of the card about the window centre (push through)
  g.save(); g.translate(QF.x, QF.y); g.scale(s, s); g.translate(-QF.x, -QF.y);
  const win = quatrefoil(QF.x, QF.y, QF.L, QF.R);
  const ring = P2(q => { q.rect(-400, -400, W + 800, H + 800); q.addPath(win); });
  leaf(g, ring, [-400, -400, W + 800, H + 800], { line: false, rim: false, scale: 1.4, rule: 'evenodd' });
  g.save(); g.clip(ring, 'evenodd');
  for (let yy = 40; yy < H; yy += 54) for (let xx = 27 * ((yy / 54) % 2); xx < W; xx += 54) { g.fillStyle = 'rgba(96,52,6,.5)'; g.beginPath(); g.arc(xx, yy, 3, 0, TAU); g.fill(); }
  g.restore();
  // vermilion and white-lead ring around the window
  g.save(); g.lineJoin = 'round'; g.strokeStyle = INK; g.lineWidth = 30; g.stroke(win); g.strokeStyle = VERM; g.lineWidth = 24; g.stroke(win); g.restore();
  { const t = QF.L / Math.SQRT2 + Math.sqrt(QF.R * QF.R - QF.L * QF.L / 2), px = t / Math.SQRT2, span = Math.atan2(px, px - QF.L) * .93;
    for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2; pearls(g, QF.x + Math.cos(a) * QF.L, QF.y + Math.sin(a) * QF.L, QF.R + 26, 22, 3.4, .92, a - span, a + span); } }
  for (const [x, y] of [[150, 220], [930, 220], [150, 1300], [930, 1300]]) { const c = P2(q => star8(q, x, y, 34, .45)); g.fillStyle = ULTRA; g.fill(c); ink(g, c, 2); maskErase(g, c); pearls(g, x, y, 48, 14, 3, .9); }
  // title plaque under the window
  if (title > 0) { const y0 = 1180, ww = 860 * (.35 + .65 * eo(clamp(title * 2))); const pl = P2(q => q.rect(540 - ww / 2, y0, ww, 250)); g.fillStyle = VELL; g.fill(pl); rimShade(g, pl, '#c9b48a', 10); ink(g, pl, 3); maskErase(g, pl);
    g.save(); g.clip(pl); const wipe = clamp((title - .35) / .55); g.beginPath(); g.rect(540 - 430, y0, 860 * wipe, 250); g.clip();
    g.fillStyle = VERM_D; g.textAlign = 'center'; g.font = '86px Uncial'; g.fillText('NEY NIMA', 540, y0 + 105); g.fillStyle = INK; g.font = '70px Uncial'; g.fillText('HIKOYA QILADI?', 540, y0 + 200); g.restore(); }
  g.restore();
}

// ---------------------------------------------------------------- subtitles: a vellum scroll, fixed at the foot of the frame
const SB = { cx: 540, cy: 1690, w: 990, h: 196 };
function cues() {
  if (WD.cues) return WD.cues; const out = [];
  TM.lines.forEach((L, li) => { let cur = [], len = 0; const push = () => { if (cur.length) out.push({ li, a: cur[0][0], b: cur[cur.length - 1][1], text: cur.map(w => w[2]).join(' ') }); cur = []; len = 0; };
    L.words.forEach(w => { const add = w[2].length + 1; if (len + add > 62 && cur.length) push(); cur.push(w); len += add; if (/[.!?:;]$/.test(w[2]) && len > 30) push(); }); push(); });
  out.forEach((c, i) => { const nx = out[i + 1]; c.end = nx ? Math.min(nx.a, Math.max(c.b + .35, c.a + 1.8)) : c.b + 1.2; });
  return (WD.cues = out);
}
function wrap(g, text, maxW) { const ws = text.split(' '), lines = ['']; for (const w of ws) { const tr = (lines[lines.length - 1] + ' ' + w).trim(); if (g.measureText(tr).width > maxW && lines[lines.length - 1]) lines.push(w); else lines[lines.length - 1] = tr; } return lines; }
function drawScroll(g, t) {
  const cs = cues(), c = cs.find(c => t >= c.a - .05 && t < c.end); const first = cs[0], last = cs[cs.length - 1];
  const open = ss(seg(t, first.a - .45, first.a - .05)) * (1 - ss(seg(t, last.end + .2, last.end + .7)));
  if (open <= 0) return;
  const w = SB.w * (.25 + .75 * eo(open)), x0 = SB.cx - w / 2, y0 = SB.cy - SB.h / 2;
  const body = P2(q => { q.moveTo(x0, y0 + 8); q.bezierCurveTo(x0 + w * .3, y0 - 8, x0 + w * .7, y0 + 22, x0 + w, y0 + 6); q.lineTo(x0 + w, y0 + SB.h - 6); q.bezierCurveTo(x0 + w * .7, y0 + SB.h + 10, x0 + w * .3, y0 + SB.h - 20, x0, y0 + SB.h - 4); q.closePath(); });
  g.fillStyle = VELL; g.fill(body); rimShade(g, body, '#cbb48a', 12); ink(g, body, 3);
  for (const ex of [x0, x0 + w]) { const roll = P2(q => q.ellipse(ex, SB.cy, 20, SB.h / 2 + 10, 0, 0, TAU)); g.fillStyle = '#d8c39a'; g.fill(roll); rimShade(g, roll, '#a88a5a', 6); ink(g, roll, 2.6); }
  if (!c || open < .98) return;
  g.font = '50px Fell'; g.fillStyle = INK; g.textAlign = 'center'; g.textBaseline = 'middle';
  const lines = wrap(g, c.text, SB.w - 110); const wipe = clamp((t - c.a + .05) / .35), fade = 1 - clamp((t - c.end + .15) / .15);
  g.save(); g.globalAlpha = fade; g.beginPath(); g.rect(SB.cx - SB.w / 2, y0, SB.w * wipe, SB.h); g.clip();
  lines.forEach((ln, i) => g.fillText(ln, SB.cx, SB.cy + (i - (lines.length - 1) / 2) * 58)); g.restore();
  TX.push({ id: 'sub', text: c.text });
}

// ---------------------------------------------------------------- camera and lights per moment
const lerpC = (a, b, u) => ({ x: lerp(a.x, b.x, u), y: lerp(a.y, b.y, u), z: Math.exp(lerp(Math.log(a.z), Math.log(b.z), u)), r: lerp(a.r || 0, b.r || 0, u) });
const C_NEY = { x: 893, y: 2165 + 200 / 2.6, z: 2.6 }, C_RUMI = { x: 1000, y: 1530, z: 1.18 }, C_REED = { x: 800, y: 3010, z: 1.05 }, C_REED2 = { x: 820, y: 3000, z: 1.2 },
  C_PLAY = { x: 1010, y: 2300, z: 1.45 }, C_CITY = { x: 1000, y: 680, z: .98 }, C_ALL = { x: 1000, y: 1778 + 90, z: W / WW * .985 };
function cam(t) {
  const k = (a, b) => eio(seg(t, a, b));
  if (t < T[1]) return C_NEY;
  if (t < T[2]) return lerpC(C_NEY, C_RUMI, k(T[1] + .2, T[1] + 2.4));
  if (t < T[3]) { const c = lerpC(C_RUMI, C_REED, k(T[2], T[2] + 2.6)); return lerpC(c, C_REED2, k(T[2] + 2.6, T[3])); }
  if (t < T[4]) return lerpC(C_REED2, C_PLAY, k(T[3] - .1, T[3] + 2.2));
  if (t < T[5]) return lerpC(C_PLAY, C_CITY, k(T[4], T[4] + 3.2));
  return lerpC(C_CITY, C_ALL, k(T[5] - .2, T[5] + 2.4));
}
const TOUCH0 = () => T[4] + 3.4, TOUCH1 = () => T[4] + D[4] - .3;
function roadLight(t) { return clamp((t - TOUCH0()) / (TOUCH1() - TOUCH0())); }
function lightsAt(t, M) {
  const Ls = [], inv = M.inverse(), z = Math.hypot(M.a, M.b);
  // the card: a raking band across its gold (screen-space band → world)
  if (t < T[1] + 1.4) { const u = ss(seg(t, .5, 3.2)); const p = new DOMPoint(lerp(-300, 1500, u), 900).matrixTransform(inv); Ls.push({ type: 'b', x: p.x, y: p.y, nx: .9, ny: .44, w: 260 / z, a: .9 * Math.sin(Math.PI * u) }); }
  if (WD.lamp) Ls.push({ type: 'r', x: WD.lamp[0], y: WD.lamp[1], r: 520, a: .7 + .06 * Math.sin(t * 11) });
  // the heart: a ring of light spreading from it
  const h0 = T[3] + 2.6; if (t > h0 && t < T[4] + 1) { const u = seg(t, h0, h0 + 2.2); Ls.push({ type: 'o', x: WD.heart[0], y: WD.heart[1], rad: 30 + 520 * eo(u), w: 60, a: .9 * (1 - u) }); Ls.push({ type: 'r', x: WD.heart[0], y: WD.heart[1], r: 240, a: .8 * ss(seg(t, h0, h0 + .4)) }); }
  // the touch: a light travels up the road and each city lights as it passes
  if (t > TOUCH0() - .2) { const s = roadLight(t) * WD.roadL[WD.roadL.length - 1]; const p = alongPath(WD.roadC, WD.roadL, s); if (t < T[5] + 1) Ls.push({ type: 'r', x: p.x, y: p.y, r: 330, a: 1.05 });
    WD.cities.forEach(c => { if (s >= c.sR) { const age = (s - c.sR) / 900; Ls.push({ type: 'o', x: c.x, y: c.y - 100, rad: 40 + 260 * eo(clamp(age * 1.2)), w: 50, a: .8 * (1 - clamp(age * 1.2)) }); Ls.push({ type: 'r', x: c.x, y: c.y - 110, r: 210, a: .75 }); } }); }
  // the ending: one band of light over the whole painting
  if (t > T[5] + 1.6) { const u = ss(seg(t, T[5] + 1.6, T[5] + 4.2)); Ls.push({ type: 'b', x: 1000, y: lerp(WH + 300, -300, u), nx: .2, ny: 1, w: 380, a: .55 * Math.sin(Math.PI * u) }); }
  return Ls;
}

// ---------------------------------------------------------------- frame
let FR, FRg, MC, MCg;
function resetCtx(g) { if (g.reset) g.reset(); g.__gp = g.__sp = g.__gf = g.__gff = null; }
function render(t) {
  t = clamp(t, 0, DUR - 1e-4); TX = []; GP = [];
  const c = cam(t); c.r = c.r || 0;
  { const hh = H / 2 / c.z, hw = W / 2 / c.z; c.y = hh * 2 >= WH ? WH / 2 : clamp(c.y, hh, WH - hh); c.x = hw * 2 >= WW ? WW / 2 : clamp(c.x, hw, WW - hw); }
  const M = camMatrix(c), vr = viewRect(c);
  resetCtx(FRg); MCg.setTransform(1, 0, 0, 1, 0, 0); MCg.clearRect(0, 0, W, H);
  MK = { g: MCg, pre: new DOMMatrix(), col: '#fff' }; DIM = .55;
  setZoom(c.z); FRg.setTransform(M);
  drawSky(FRg, vr);
  for (const S of WD.spires) if (S.by > 1300 && inView(vr, S.bx - S.w, S.by - S.h - 60, S.bx + S.w, S.by + 20)) drawSpire(FRg, S);
  if (vr[1] < 1300) drawCities(FRg, t, vr);
  drawClouds(FRg, vr);
  drawNiche(FRg, t, vr);
  const heart = ss(seg(t, T[3] + 2.4, T[3] + 3.2)), rib = ss(seg(t, T[3] + .8, T[3] + D[3]));
  drawPlayer(FRg, t, vr, heart, rib);
  drawReeds(FRg, t, vr);
  drawBorder(FRg, ss(seg(t, T[5] + .6, T[5] + 2.6)));
  // the card over the opening, pushed through at the start of line 2
  const push = seg(t, T[1] - .1, T[1] + 1.3);
  if (push < 1) { FRg.setTransform(1, 0, 0, 1, 0, 0); setZoom(1); MK.col = '#f00'; drawCard(FRg, Math.exp(ei(push) * Math.log(9)), seg(t, .25, 1.6)); MK.col = '#fff'; setZoom(c.z); }
  FRg.setTransform(1, 0, 0, 1, 0, 0); FRg.save(); FRg.globalCompositeOperation = 'multiply'; FRg.globalAlpha = .12; FRg.fillStyle = FRg.createPattern(GRAINC, 'repeat'); FRg.fillRect(0, 0, W, H); FRg.restore();
  MK = null;
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'source-over'; ctx.drawImage(FR, 0, 0);
  // the lamp warms what is near it
  if (WD.lamp && inView(vr, WD.lamp[0] - 400, WD.lamp[1] - 400, WD.lamp[0] + 400, WD.lamp[1] + 400) && push >= 1) { ctx.setTransform(M); ctx.globalCompositeOperation = 'screen'; const [lx, ly] = WD.lamp, rg = ctx.createRadialGradient(lx, ly, 0, lx, ly, 420); rg.addColorStop(0, 'rgba(255,190,110,.3)'); rg.addColorStop(.4, 'rgba(220,150,80,.1)'); rg.addColorStop(1, 'rgba(200,140,80,0)'); ctx.fillStyle = rg; ctx.beginPath(); ctx.arc(lx, ly, 420, 0, TAU); ctx.fill(); ctx.globalCompositeOperation = 'source-over'; ctx.setTransform(1, 0, 0, 1, 0, 0); }
  const lights = lightsAt(t, M);
  glintPass(M, lights, .05); glowPass(.5); flashes(M, lights);
  const v = ctx.createRadialGradient(W * .5, H * .45, H * .4, W / 2, H / 2, H * .95); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(10,12,40,.32)'); ctx.fillStyle = v; ctx.fillRect(0, 0, W, H);
  drawScroll(ctx, t);
}

// ---------------------------------------------------------------- light passes (as in the Gilded Illumination demo)
const SCR_LS = .6;
let GW, GWg, GWD, GWI;
function glintPass(M, lights, amb) {
  const md = MCg.getImageData(0, 0, W, H).data, img = ctx.getImageData(0, 0, W, H), fd = img.data;
  if (!GW) { GW = cnv(W / 4, H / 4); GWg = GW.getContext('2d'); GWD = new Float32Array(W / 4 * H / 4); GWI = GWg.createImageData(W / 4, H / 4); }
  GWD.fill(0); const QW = W / 4; const inv = M.inverse(), ia = inv.a, ib = inv.b, ic = inv.c, id = inv.d, ie = inv.e, iff = inv.f;
  const Ls = lights.map(L => ({ ...L, r2: L.r ? L.r * L.r : 0 }));
  let ci = 1e9, cj = 1e9, nx = 1, ny = 0, th = 0, fam = 0, tone = 0, ox = 0;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const p = (y * W + x) * 4, A = md[p + 3]; if (A < 6) continue;
    const wx = ia * x + ic * y + ie, wy = ib * x + id * y + iff, scr = md[p + 1] < 128;
    const fx = scr ? x / SCR_LS : wx, fy = scr ? y / SCR_LS : wy;
    const j = Math.floor(fy / LS), ro = rowOff(j), i = Math.floor((fx + ro) / LS), gk = scr ? .7 : 1;
    if (i !== ci || j !== cj) { ci = i; cj = j; ox = ro; th = leafTilt(i, j); nx = Math.cos(th); ny = Math.sin(th); const fa = .5 + .5 * Math.cos(th - .9); fam = fa * fa * fa * fa; tone = leafTone(i, j); }
    const lu = (fx + ox) / LS - i - .5, lv = fy / LS - j - .5, cup = 1 + .55 * (lu * nx + lv * ny);
    let Rr = amb * (.55 + .55 * fam);
    for (let k = 0; k < Ls.length; k++) { const L = Ls[k];
      if (L.type === 'r') { const dx = wx - L.x, dy = wy - L.y, d2 = dx * dx + dy * dy; if (d2 >= L.r2) continue; const d = Math.sqrt(d2), v = L.a * Math.pow(1 - d / L.r, 1.4); let f = .5 + .5 * (dx * nx + dy * ny) / (d + 1e-3); f *= f; Rr += v * (.5 + .75 * f); }
      else if (L.type === 'b') { const dd = ((wx - L.x) * L.nx + (wy - L.y) * L.ny) / L.w; if (dd > 3 || dd < -3) continue; const v = L.a * Math.exp(-dd * dd); let f = .5 + .5 * Math.cos(dd * 1.9 + th); f *= f; Rr += v * (.45 + .8 * f); }
      else { const dx = wx - L.x, dy = wy - L.y, dd = (Math.sqrt(dx * dx + dy * dy) - L.rad) / L.w; if (dd > 3 || dd < -3) continue; const v = L.a * Math.exp(-dd * dd); let f = .5 + .5 * Math.cos(dd * 2.2 + th); f *= f; Rr += v * (.5 + .8 * f); } }
    if (Rr < .004) continue;
    const k = A / 255 * Math.min(Rr * cup * gk, 2.2) * (.9 + .2 * tone);
    if (k > .6) GWD[(y >> 2) * QW + (x >> 2)] += (k - .6);
    const f = .82 * (1 - Math.exp(-1.15 * k)), r0 = fd[p], g0 = fd[p + 1], b0 = fd[p + 2];
    fd[p] = Math.min(255, r0 * (1 + .5 * k) + (250 - r0) * f); fd[p + 1] = Math.min(232, g0 * (1 + .45 * k) + (204 - g0) * f); fd[p + 2] = Math.min(150, b0 * (1 + .2 * k) + (96 - b0) * f);
  }
  ctx.putImageData(img, 0, 0);
}
function glowPass(gain) {
  if (!GWD) return; const n = GWD.length, d = GWI.data;
  for (let i = 0; i < n; i++) { const v = Math.min(1, GWD[i] / 16 * gain); d[i * 4] = 255; d[i * 4 + 1] = 196; d[i * 4 + 2] = 110; d[i * 4 + 3] = 255 * v * v; }
  GWg.putImageData(GWI, 0, 0); ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalCompositeOperation = 'lighter';
  ctx.filter = 'blur(10px)'; ctx.globalAlpha = .5; ctx.drawImage(GW, 0, 0, W, H); ctx.filter = 'blur(34px)'; ctx.globalAlpha = .5; ctx.drawImage(GW, 0, 0, W, H); ctx.restore();
}
function flashes(M, lights) {
  ctx.setTransform(M); ctx.globalCompositeOperation = 'lighter'; const z = Math.hypot(M.a, M.b);
  const lightAt = (x, y) => { let v = 0; for (const L of lights) { if (L.type === 'r') { const d = Math.hypot(x - L.x, y - L.y) / L.r; if (d < 1) v += L.a * Math.pow(1 - d, 1.4); } else if (L.type === 'b') { const d = ((x - L.x) * L.nx + (y - L.y) * L.ny) / L.w; v += L.a * Math.exp(-d * d); } else { const d = (Math.hypot(x - L.x, y - L.y) - L.rad) / L.w; v += L.a * Math.exp(-d * d); } } return v; };
  for (const p of GP) { const v = lightAt(p.x, p.y) * p.k; if (v < .55) continue; const a = clamp((v - .55) * 1.4), r = Math.min(p.r * (.4 + .45 * a), 140 / z);
    ctx.fillStyle = `rgba(255,250,232,${.75 * a})`;
    for (const an of [0, Math.PI / 2, Math.PI / 4, -Math.PI / 4]) { const rr = an % (Math.PI / 2) ? r * .45 : r; ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(an + .2); ctx.beginPath(); ctx.moveTo(-rr, 0); ctx.quadraticCurveTo(0, -rr * .06, rr, 0); ctx.quadraticCurveTo(0, rr * .06, -rr, 0); ctx.fill(); ctx.restore(); } }
  ctx.globalCompositeOperation = 'source-over'; ctx.setTransform(1, 0, 0, 1, 0, 0);
}

// ---------------------------------------------------------------- sound cues
function buildEvents() {
  const ev = [], E = (t, type) => ev.push({ t: +t.toFixed(3), type });
  E(.6, 'sparkle'); E(1.0, 'paper'); E(T[1] - .05, 'whoosh_slow'); E(T[2] + .1, 'whoosh_slow'); E(T[2] + 2.2, 'fall');
  E(T[3], 'whoosh'); E(T[3] + .9, 'riser'); E(T[3] + 2.6, 'ding'); E(T[4], 'whoosh_slow');
  WD.cities.forEach(c => { const tt = TOUCH0() + (c.sR / WD.roadL[WD.roadL.length - 1]) * (TOUCH1() - TOUCH0()); E(tt, 'ding'); });
  E(T[5] + .4, 'whoosh_slow'); E(T[5] + 1.1, 'paper'); E(T[5] + 2.4, 'sparkle');
  return ev.sort((a, b) => a.t - b.t);
}

(async () => {
  await Promise.all(['86px Uncial', '50px Fell'].map(f => document.fonts.load(f, 'aO‘')));
  GOLDC = makeGold(); GOLDF = makeGoldFine(512, 3, 1); GOLDFF = makeGoldFine(1024, 9, 1.6); SPKC = makeSpk(); GRAINC = makeGrain();
  buildWorld();
  FR = cnv(W, H); FRg = FR.getContext('2d'); MC = cnv(W, H); MCg = MC.getContext('2d', { willReadFrequently: true });
  window.DUR = DUR; window.render = render; window.EV = buildEvents(); window.CUES = cues();
  render(Q.get('t') ? +Q.get('t') : 2); window.READY = true;
})();
