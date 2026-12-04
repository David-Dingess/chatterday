// The boardwalk arcade's two big pixel-art views that are not the server's games (page-only; arcade.tsx shows them in
// the room's place): the look out to sea through the coin binoculars, and the pinball table, a real game played here
// (flippers, a plunger, pop bumpers, slingshots, drop targets, a saucer, the top lanes, three balls), its final score
// sent to the server (server/basement/arcade.ts), which checks it and keeps the best with names.
import { bands, hex, hsh, mat, mixC, Pix, say, shadeC, tintC } from './carnival-art';
import type { Col, View } from './carnival-art';

// ═════════════ the binoculars: the sea, the far pier, boats, gulls; the sky by the hour ═════════════
export const SEA_W = 256, SEA_H = 144;
const HZ = 74;                                                   // the horizon
/** `light`: 1 broad day to 0 deep night (outside.tsx's daylight()). */
export function drawSeascape(p: Pix, ms: number, light: number) {
  const night = light < 0.35, dusk = !night && light < 0.75;
  const sky = night ? ['#060a1e', '#0a1028', '#0e1632', '#121c3c', '#182446', '#1e2c50']
    : dusk ? ['#2a2458', '#4a2c6a', '#7a3a6e', '#b84a5a', '#e8784a', '#f8b060']
      : ['#3a7ad0', '#4a8ad8', '#5a9ae0', '#6aaae6', '#82bcea', '#a8d4f0'];
  bands(p, 0, 0, SEA_W - 1, HZ - 1, sky.map((h) => hex(h)));
  // stars, the moon; or the sun
  if (night) {
    for (let k = 0; k < 70; k++) { const x = Math.floor(hsh(k, 1, 5) * SEA_W), y = Math.floor(hsh(k, 2, 5) * (HZ - 10)); const tw = Math.sin(ms / 400 + k) > 0.6; p.px(x, y, tw ? hex('#ffffff') : k % 3 ? hex('#8a90b8') : hex('#d8dcf0')); }
    p.ball(196, 22, 7, 7, mat('#f4f0d8', 0.12, '#b8b49a'), { hi: 'tl', lo: 'rb' });
    p.ball(199, 20, 6, 6, { base: hex(sky[1]), hi: hex(sky[1]), lo: hex(sky[1]), edge: hex(sky[1]) }, { outline: false });  // a crescent
  } else {
    const sy = dusk ? HZ - 12 : 18, sx = dusk ? 70 : 200;
    for (let r = 16; r > 9; r -= 2) p.fill((x, y) => Math.hypot(x - sx, y - sy) < r && ((x + y) & 1) === 0, sx - r, sy - r, sx + r, sy + r, () => hex(dusk ? '#ffc070' : '#fff8d0', 90));
    p.ball(sx, sy, 8, 8, mat(dusk ? '#ffb050' : '#fff4c0', 0.15, dusk ? '#e87a30' : '#f8e080'), { outline: false });
  }
  // clouds drifting
  const cloud = night ? hex('#2a3256') : dusk ? hex('#f0a078') : hex('#ffffff'), under = night ? hex('#1a2244') : dusk ? hex('#b86a6a') : hex('#c8dcec');
  for (let k = 0; k < 5; k++) {
    const cx = ((hsh(k, 1, 6) * SEA_W + ms / (900 + k * 300)) % (SEA_W + 60)) - 30, cy = 10 + k * 9 + Math.floor(hsh(k, 2, 6) * 6);
    for (let j = 0; j < 4; j++) p.oval(cx + j * 6 - 9, cy - (j === 1 || j === 2 ? 2 : 0), 6, 3.5, cloud);
    p.rect(cx - 14, cy + 2, cx + 14, cy + 3, under);
  }
  // the headland on the left with its lighthouse; the far shore's line
  for (let x = 0; x < 96; x++) { const top = HZ - 4 - Math.round(10 * Math.exp(-(((x - 46) / 26) ** 2)) + 2 * Math.sin(x / 5)); for (let y = top; y < HZ + 1; y++) p.px(x, y, night ? hex('#0e1424') : dusk ? hex('#3a2a4a') : y === top ? hex('#6a9a5a') : hex('#4a7a4a')); }
  p.box(44, HZ - 30, 48, HZ - 13, mat(night ? '#8a8a9a' : '#f4f0e8', 0.25, '#2a2a34'));
  for (let y = HZ - 26; y < HZ - 13; y += 5) p.rect(44, y, 48, y + 1, hex('#d8282e'));
  p.box(43, HZ - 33, 49, HZ - 31, mat('#3a3a44', 0.3));
  const lamp = night || dusk;
  p.rect(45, HZ - 32, 47, HZ - 32, lamp ? hex('#fff6a0') : hex('#c8d8e0'));
  if (lamp) { const a = (ms / 1800) % (Math.PI * 2), dx = Math.cos(a); if (Math.abs(dx) > 0.2) for (let s = 4; s < 60; s++) if (((s + Math.floor(ms / 90)) & 1) === 0) p.px(46 + dx * s, HZ - 32 + Math.sin(a) * s * 0.15, hex('#fff6c0', Math.round(160 * (1 - s / 60)))); }
  // the sea: banded, the swell's crests moving, the glitter under the sun or moon
  bands(p, 0, HZ, SEA_W - 1, SEA_H - 1, (night ? ['#0a1838', '#0c1c40', '#0e2048', '#102450'] : dusk ? ['#4a3a6a', '#3a3a6a', '#2a3a6a', '#1e3462'] : ['#4a9ad0', '#3a88c0', '#2a76b0', '#1e66a0']).map((h) => hex(h)));
  const crest = night ? hex('#3a5080') : dusk ? hex('#e8a080') : hex('#d8f0ff');
  for (let k = 0; k < 120; k++) {
    const row = HZ + 2 + Math.floor(hsh(k, 3, 7) * (SEA_H - HZ - 4)), depth = (row - HZ) / (SEA_H - HZ);
    const len = 1 + Math.round(depth * 6), sp = 2 + depth * 10;
    const x = ((hsh(k, 4, 7) * (SEA_W + 20) + (ms / 1000) * sp) % (SEA_W + 20)) - 10;
    if (Math.sin(ms / 700 + k) < -0.3) continue;
    p.rect(x, row, x + len, row, crest);
    if (len > 3) p.rect(x + 1, row + 1, x + len - 1, row + 1, shadeC(crest, 0.35));
  }
  const gx = night ? 196 : dusk ? 70 : 200;
  for (let y = HZ + 1; y < SEA_H; y += 2) {
    const w = 2 + Math.round((y - HZ) / 7), wob = Math.round(Math.sin(y * 1.3 + ms / 250) * 2);
    for (let x = gx - w + wob; x <= gx + w + wob; x++) if (hsh(x, y + Math.floor(ms / 200), 8) < 0.45) p.px(x, y, night ? hex('#e8e4c0') : hex('#fff8e0'));
  }
  // the far pier, out from the right: its deck on pilings, the rail, the lamps, the pavilion with its teal dome at the end
  const deckY = HZ - 3;
  for (let x = 110; x < SEA_W; x++) {
    p.px(x, deckY, night ? hex('#4a3a28') : hex('#8a6a48')); p.px(x, deckY + 1, night ? hex('#2a2018') : hex('#5a4228'));
    if (x % 3 === 0) p.px(x, deckY - 2, night ? hex('#6a6a70') : hex('#e8e4d8'));
    p.px(x, deckY - 3, night ? hex('#6a6a70') : hex('#f4f0e8'));
    if (x % 7 === 0) for (let y = deckY + 2; y < deckY + 7; y++) p.px(x, y, night ? hex('#1a1410') : hex('#4a3420'));
  }
  for (let x = 116; x < SEA_W; x += 14) { p.rect(x, deckY - 7, x, deckY - 3, hex('#2a2a30')); p.px(x, deckY - 8, lamp ? hex('#fff6a0') : hex('#c8ccd4')); if (lamp) for (let y = deckY + 4; y < deckY + 16; y += 2) p.px(x + Math.round(Math.sin(y + ms / 300)), y, hex('#fff0a0', 140)); }
  const px0 = 120;
  p.box(px0, deckY - 14, px0 + 22, deckY - 1, mat(night ? '#9a948a' : '#f4f1e6', 0.25, '#3a3a40'), { tex: 0.08 });
  for (let x = px0 + 3; x < px0 + 21; x += 5) p.rect(x, deckY - 10, x + 2, deckY - 6, lamp ? hex('#ffe090') : hex('#3a6a8a'));
  p.solid((x, y) => ((x - px0 - 11.5) / 13) ** 2 + ((y - (deckY - 14)) / 7) ** 2 <= 1 && y <= deckY - 14, px0 - 2, deckY - 22, px0 + 25, deckY - 14, mat('#3ab0a0', 0.3, '#0a3a34'));
  p.rect(px0 + 11, deckY - 26, px0 + 11, deckY - 21, hex('#3a3a40'));
  p.rect(px0 + 12, deckY - 26, px0 + 15, deckY - 25, Math.floor(ms / 400) % 2 ? hex('#e8343a') : hex('#c8282c'));
  // a sailing boat crossing, a steamer far out with its smoke, a buoy bobbing
  const bx = ((ms / 260) % (SEA_W + 80)) - 40, by = HZ + 14 + Math.round(Math.sin(ms / 600));
  p.poly([[bx - 10, by], [bx + 10, by], [bx + 7, by + 4], [bx - 7, by + 4]], mat(night ? '#5a3a2a' : '#a85a3a', 0.3, '#2a1408'));
  p.rect(bx, by - 18, bx, by - 1, hex('#3a2a1a'));
  p.poly([[bx + 1, by - 18], [bx + 1, by - 2], [bx + 10, by - 2]], mat(night ? '#9aa0b0' : '#ffffff', 0.2, '#6a7080'), { outline: false });
  p.poly([[bx - 1, by - 15], [bx - 1, by - 2], [bx - 8, by - 2]], mat(night ? '#8a8a9a' : '#f0e8d8', 0.2, '#6a7080'), { outline: false });
  if (night) { p.px(bx - 9, by - 1, hex('#ff4a4a')); p.px(bx + 9, by - 1, hex('#4aff6a')); }
  const sx = SEA_W - ((ms / 900) % (SEA_W + 60)) + 30, sy = HZ - 1;
  p.rect(sx - 8, sy - 1, sx + 8, sy, night ? hex('#1a1a24') : hex('#4a4a58')); p.rect(sx - 3, sy - 3, sx + 3, sy - 2, night ? hex('#2a2a34') : hex('#e8e4d8')); p.rect(sx + 1, sy - 6, sx + 2, sy - 4, hex('#c8282c'));
  for (let k = 0; k < 6; k++) p.oval(sx + 3 + k * 3, sy - 8 - k, 1.5 + k * 0.3, 1.2, night ? hex('#3a3a4a', 160) : hex('#e8e8f0', 170));
  if (night) p.px(sx - 3, sy - 3, hex('#fff6a0'));
  const buy = HZ + 34 + Math.round(Math.sin(ms / 500) * 1.5);
  p.box(168, buy - 5, 171, buy, mat('#d8282e', 0.3, '#3a0a0a')); p.rect(167, buy + 1, 172, buy + 1, hex('#ffffff', 120));
  if (Math.floor(ms / 900) % 3 === 0) p.px(169, buy - 7, hex('#ff6a4a'));
  // gulls wheeling
  for (let k = 0; k < 4; k++) {
    const t = ms / (11000 + k * 2300) + k * 0.27, u = t - Math.floor(t);
    const x = -20 + u * (SEA_W + 40), y = 20 + k * 11 + Math.sin(u * 9 + k) * 6, up = Math.floor(ms / (130 + k * 20)) % 2 === 0, big = k === 3;
    const c = night ? hex('#c8ccd8') : hex('#ffffff'), d = night ? hex('#4a4e5a') : hex('#3a3a40');
    const s = big ? 2 : 1;
    for (let j = 1; j <= 3 * s; j++) { p.px(x - j, y + (up ? -Math.ceil(j / 2) : Math.floor(j / 3)), j === 3 * s ? d : c); p.px(x + j, y + (up ? -Math.ceil(j / 2) : Math.floor(j / 3)), j === 3 * s ? d : c); }
    p.px(x, y, c); p.px(x, y + 1, d);
  }
  // the two round views of the binoculars, a dark rim inside each
  const r = 64, c1 = SEA_W / 2 - 46, c2 = SEA_W / 2 + 46, cy = SEA_H / 2;
  for (let y = 0; y < SEA_H; y++) for (let x = 0; x < SEA_W; x++) {
    const d = Math.min(Math.hypot(x + 0.5 - c1, y + 0.5 - cy), Math.hypot(x + 0.5 - c2, y + 0.5 - cy));
    if (d > r) p.d[y * SEA_W + x] = 0xff0c0a08;
    else if (d > r - 3) { const o = p.d[y * SEA_W + x]; p.d[y * SEA_W + x] = mixC(o, 0xff000000, d > r - 1.5 ? 0.75 : ((x + y) & 1) ? 0.5 : 0.25); }
  }
}

// ═════════════ the pinball table ═════════════
export const PB_W = 256, PB_H = 176;
const OX = 72, OY = 4;                                    // the playfield's top-left in the view
const TW = 112, TH = 170;                                 // the playfield, in its own dots
const BR = 3;                                             // the ball's radius
const G = 330;                                            // the table's tilt: how hard it pulls the ball down (dots/s²)
const FL = { L: 15, R: 2.6, REST: 0.52, UP: -0.5, UPV: 34, DOWNV: 16, LX: 30, RX: 71, Y: 150 };
type Seg = { a: number[]; b: number[]; e: number; kick?: number; one?: boolean; tag?: string; i?: number };
type Post = { x: number; y: number; r: number; e: number; kick?: number; tag?: string; i?: number };
const LANE = { x: 102.5, x0: 97, x1: 108, rest: 156 };
const SEGS: Seg[] = [];
const seg = (a: number[], b: number[], e = 0.45, o: Partial<Seg> = {}) => SEGS.push({ a, b, e, ...o });
// the outer walls and the arch over the top
seg([4, 52], [4, 118]); seg([4, 118], [FL.LX, FL.Y - 1]);              // (each guide runs on to its flipper's top: no pocket)
seg([LANE.x0, 44], [LANE.x0, 168], 0.3); seg([LANE.x0, 118], [FL.RX, FL.Y - 1]);
seg([LANE.x1, 172], [LANE.x1, 52], 0.3);
for (let k = 0; k < 24; k++) {
  const a0 = Math.PI + (k / 24) * Math.PI, a1 = Math.PI + ((k + 1) / 24) * Math.PI, R = 52;
  seg([56 + Math.cos(a0) * R, 52 + Math.sin(a0) * R], [56 + Math.cos(a1) * R, 52 + Math.sin(a1) * R], 0.4);
}
seg([LANE.x1, 40], [LANE.x0, 44], 0.4, { one: true });                       // the gate: out of the shooter lane, never back in
// the slingshots over the flippers (their long faces kick)
// (high enough that the inlanes under them stay open)
const SL = [[14, 100], [14, 118], [27, 128]], SR = SL.map(([x, y]) => [101 - x, y]);
seg(SL[0], SL[1], 0.5); seg(SL[1], SL[2], 0.5); seg(SL[2], SL[0], 0.5, { kick: 150, tag: 'sling' });
seg(SR[1], SR[0], 0.5); seg(SR[2], SR[1], 0.5); seg(SR[0], SR[2], 0.5, { kick: 150, tag: 'sling' });
// the top lanes' guides
for (const x of [28, 44, 60, 76]) seg([x, 15], [x, 28], 0.5);
// the drop targets along the left wall
const TARGETS = [64, 75, 86];
TARGETS.forEach((y, i) => seg([6, y + 8], [6, y], 0.3, { tag: 'drop', i }));
const POSTS: Post[] = [
  { x: 34, y: 62, r: 6, e: 0.6, kick: 210, tag: 'bump', i: 0 }, { x: 66, y: 62, r: 6, e: 0.6, kick: 210, tag: 'bump', i: 1 }, { x: 50, y: 82, r: 6, e: 0.6, kick: 210, tag: 'bump', i: 2 },
  ...[28, 44, 60, 76].map((x) => ({ x, y: 15, r: 1.5, e: 0.5 })),
  { x: 14, y: 100, r: 1.5, e: 0.5 }, { x: 87, y: 100, r: 1.5, e: 0.5 },
];
const LANES = [36, 52, 68];
const SAUCER = { x: 86, y: 82 };

export type Pin = {
  st: 'ready' | 'play' | 'over'; balls: number; score: number; ball: { x: number; y: number; vx: number; vy: number };
  fl: [number, number]; flw: [number, number]; keys: { l: boolean; r: boolean; pull: boolean }; pull: number;
  lanes: boolean[]; drops: boolean[]; dropsAt: number; mult: number; flash: number[]; flashSling: number[]; saucerAt: number; still: number;
  msg: { text: string; at: number } | null; t: number; events: string[]; bonus: number;
};
/** (the game being played, for a test script in the page: (await import('/src/basement/arcade-art.ts')).current) */
export const current: { g: Pin | null } = { g: null };
export function newPin(): Pin {
  return { st: 'ready', balls: 3, score: 0, ball: { x: LANE.x, y: LANE.rest, vx: 0, vy: 0 }, fl: [FL.REST, FL.REST], flw: [0, 0], keys: { l: false, r: false, pull: false }, pull: 0,
    lanes: [false, false, false], drops: [false, false, false], dropsAt: 0, mult: 1, flash: [0, 0, 0], flashSling: [0, 0], saucerAt: 0, still: 0, msg: null, t: 0, events: [], bonus: 0 };
}
const flipperEnds = (s: number, a: number) => {
  const px = s ? FL.RX : FL.LX, dir = s ? -1 : 1;
  return { px, py: FL.Y, tx: px + dir * Math.cos(a) * FL.L, ty: FL.Y + Math.sin(a) * FL.L };
};
function closest(ax: number, ay: number, bx: number, by: number, x: number, y: number) {
  const dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy || 1, u = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / l2));
  return [ax + dx * u, ay + dy * u, u];
}
const score = (p: Pin, n: number) => { p.score += n * p.mult; };
const note = (p: Pin, text: string) => { p.msg = { text, at: p.t }; };
/** One step of the game, dt seconds. Events (for sounds): 'bump', 'sling', 'flip', 'drop', 'lane', 'saucer', 'drain', 'launch', 'over'. */
export function stepPin(p: Pin, dt: number) {
  p.t += dt * 1000;
  // the flippers, swung by the keys
  for (const s of [0, 1] as const) {
    const want = (s ? p.keys.r : p.keys.l) ? FL.UP : FL.REST, a = p.fl[s];
    let w = 0;
    if (want < a) { w = -FL.UPV; if (a + w * dt < want) w = (want - a) / dt; }
    else if (want > a) { w = FL.DOWNV; if (a + w * dt > want) w = (want - a) / dt; }
    if (w < 0 && p.flw[s] >= 0 && a === FL.REST) p.events.push('flip');
    p.flw[s] = w; p.fl[s] = a + w * dt;
  }
  if (p.dropsAt && p.t - p.dropsAt > 1200) { p.drops = [false, false, false]; p.dropsAt = 0; }
  if (p.st === 'ready') {
    p.pull = p.keys.pull ? Math.min(1, p.pull + dt * 1.1) : p.pull;
    p.ball = { x: LANE.x, y: LANE.rest + p.pull * 6, vx: 0, vy: 0 };
    return;
  }
  if (p.st !== 'play') return;
  const b = p.ball;
  // the saucer holds the ball a moment, then spits it out to the left
  if (p.saucerAt > 0) {
    b.x = SAUCER.x; b.y = SAUCER.y; b.vx = 0; b.vy = 0;
    if (p.t - p.saucerAt > 700) { p.saucerAt = -p.t; b.vx = -150 - Math.random() * 40; b.vy = 70 + Math.random() * 30; p.events.push('saucer'); }
    return;
  }
  b.vy += G * dt;
  b.x += b.vx * dt; b.y += b.vy * dt;
  // walls
  for (const s of SEGS) {
    if (s.tag === 'drop' && p.drops[s.i!]) continue;
    const [qx, qy] = closest(s.a[0], s.a[1], s.b[0], s.b[1], b.x, b.y);
    let dx = b.x - qx, dy = b.y - qy;
    const d = Math.hypot(dx, dy), R = BR + 0.5;
    if (d >= R || d < 1e-6) continue;
    if (s.one) { const nx = -(s.b[1] - s.a[1]), ny = s.b[0] - s.a[0]; if ((b.x - s.a[0]) * nx + (b.y - s.a[1]) * ny < 0) continue; }
    dx /= d; dy /= d;
    b.x = qx + dx * R; b.y = qy + dy * R;
    const vn = b.vx * dx + b.vy * dy;
    if (vn < 0) {
      b.vx -= (1 + s.e) * vn * dx; b.vy -= (1 + s.e) * vn * dy;
      if (s.kick && vn < -30) { b.vx += dx * s.kick; b.vy += dy * s.kick; score(p, 10); p.events.push('sling'); p.flashSling[b.x < 50 ? 0 : 1] = p.t; }
      if (s.tag === 'drop' && vn < -40) {
        p.drops[s.i!] = true; score(p, 250); p.events.push('drop');
        if (p.drops.every(Boolean)) { score(p, 2500); p.dropsAt = p.t; note(p, 'TARGETS! +2500'); }
      }
    }
  }
  // posts and pop bumpers
  for (const q of POSTS) {
    let dx = b.x - q.x, dy = b.y - q.y;
    const d = Math.hypot(dx, dy), R = BR + q.r;
    if (d >= R || d < 1e-6) continue;
    dx /= d; dy /= d;
    b.x = q.x + dx * R; b.y = q.y + dy * R;
    const vn = b.vx * dx + b.vy * dy;
    if (vn < 0) { b.vx -= (1 + q.e) * vn * dx; b.vy -= (1 + q.e) * vn * dy; }
    if (q.kick) {
      const out = b.vx * dx + b.vy * dy;
      if (out < q.kick) { b.vx += dx * (q.kick - out); b.vy += dy * (q.kick - out); }
      if (p.t - p.flash[q.i!] > 80) { score(p, 100); p.events.push('bump'); }
      p.flash[q.i!] = p.t;
    }
  }
  // the flippers: a capsule each, turning; the ball takes the speed of the bat where it touches
  for (const s of [0, 1] as const) {
    const f = flipperEnds(s, p.fl[s]);
    const [qx, qy, u] = closest(f.px, f.py, f.tx, f.ty, b.x, b.y);
    const rad = FL.R - u * 1.1;
    let dx = b.x - qx, dy = b.y - qy;
    const d = Math.hypot(dx, dy), R = BR + rad;
    if (d >= R || d < 1e-6) continue;
    dx /= d; dy /= d;
    b.x = qx + dx * R; b.y = qy + dy * R;
    const w = p.flw[s] * (s ? -1 : 1);                                   // (the right bat turns the other way on screen)
    const svx = -w * (qy - f.py), svy = w * (qx - f.px);
    const rvx = b.vx - svx, rvy = b.vy - svy, vn = rvx * dx + rvy * dy;
    if (vn < 0) {
      b.vx -= (1 + 0.3) * vn * dx; b.vy -= (1 + 0.3) * vn * dy;
      const tvx = rvx - vn * dx, tvy = rvy - vn * dy;                       // a little grip along the bat
      b.vx -= tvx * 0.04; b.vy -= tvy * 0.04;
    }
  }
  // the top lanes, the saucer
  if (b.y < 30 && b.y > 14) LANES.forEach((x, i) => {
    if (Math.abs(b.x - x) < 3 && !p.lanes[i]) {
      p.lanes[i] = true; score(p, 500); p.events.push('lane');
      if (p.lanes.every(Boolean)) { p.mult = Math.min(5, p.mult + 1); p.lanes = [false, false, false]; score(p, 1000); note(p, `BONUS x${p.mult}`); }
    }
  });
  if (p.saucerAt < 0 && p.t + p.saucerAt > 900) p.saucerAt = 0;
  if (!p.saucerAt && Math.hypot(b.x - SAUCER.x, b.y - SAUCER.y) < 3.5 && Math.hypot(b.vx, b.vy) < 260) { p.saucerAt = p.t; score(p, 750); p.events.push('lane'); note(p, 'SAUCER +750'); }
  // no faster than a real ball; a ball that has stopped dead gets a shake
  const v = Math.hypot(b.vx, b.vy);
  if (v > 720) { b.vx *= 720 / v; b.vy *= 720 / v; }
  if (v < 8 && !p.keys.l && !p.keys.r) { p.still += dt; if (p.still > 3) { b.vx += (Math.random() - 0.5) * 120; b.vy -= 80; p.still = 0; note(p, 'The table shakes'); } } else p.still = 0;
  // never through the cabinet's sides (a ball squeezed past a guide falls to the drain behind it)
  if (b.x < 4 + BR && b.y < 118) { b.x = 4 + BR; b.vx = Math.abs(b.vx) * 0.5; }
  if (b.x > LANE.x1 - BR) { b.x = LANE.x1 - BR; b.vx = -Math.abs(b.vx) * 0.5; }
  if (b.y < BR) { b.y = BR; b.vy = Math.abs(b.vy) * 0.5; }
  // in the shooter lane again with nothing left in it: back on the plunger
  if (b.x > LANE.x0 && b.y > LANE.rest - 1 && b.vy >= 0) { p.st = 'ready'; p.pull = 0; return; }
  // down the drain
  if (b.y > TH + 6) {
    p.balls--; p.events.push('drain');
    if (p.balls <= 0) { p.st = 'over'; p.events.push('over'); note(p, 'GAME OVER'); return; }
    p.st = 'ready'; p.pull = 0; p.mult = 1; note(p, `BALL ${4 - p.balls}`);
  }
}
/** Let the plunger go (it fires the ball if it is pulled back far enough). */
export function launch(p: Pin) {
  if (p.st !== 'ready') return;
  const k = p.pull;
  p.pull = 0;
  if (k < 0.08) return;
  p.st = 'play';
  p.ball = { x: LANE.x, y: LANE.rest - 1, vx: 0, vy: -(240 + 330 * k) * (0.97 + Math.random() * 0.06) };
  p.events.push('launch');
}

// ── drawing it ──
let pinBg: Pix | null = null;
const T = (x: number, y: number) => [OX + x, OY + y];
function pinBack() {
  if (pinBg) return pinBg;
  const p = new Pix(PB_W, PB_H);
  // the cabinet round it: dark wood, side rails
  for (let y = 0; y < PB_H; y++) for (let x = 0; x < PB_W; x++) p.px(x, y, ((x >> 2) + (y >> 3)) % 7 === 0 ? hex('#1a1020') : hex('#140c1a'));
  p.box(OX - 6, 0, OX + TW + 5, PB_H - 1, mat('#5a2a1e', 0.3, '#1a0806'), { tex: 0.2, seed: 3 });
  // the playfield: deep blue, a sunburst printed from the bumpers, stars
  for (let y = 0; y < TH; y++) for (let x = 0; x < TW; x++) {
    const inArch = y >= 52 || Math.hypot(x - 56, y - 52) <= 52;
    if (!inArch) continue;
    const a = Math.atan2(y - 70, x - 50), ray = Math.floor((a + Math.PI) / (Math.PI / 12)) % 2;
    let c = ray ? hex('#1a2a7a') : hex('#14206a');
    if (y > 120) c = mixC(c, hex('#0a0e3a'), Math.min(1, (y - 120) / 50));
    if (hsh(x, y, 11) < 0.04) c = tintC(c, 0.15);
    p.px(OX + x, OY + y, c);
  }
  for (let k = 0; k < 40; k++) { const x = hsh(k, 1, 12) * TW, y = 30 + hsh(k, 2, 12) * 120; p.px(OX + x, OY + y, hex('#8a9ae8')); }
  // the shooter lane, a darker channel; the apron at the foot
  p.rect(OX + LANE.x0 + 1, OY + 44, OX + LANE.x1 - 1, OY + TH, hex('#0c1040'));
  p.box(OX, OY + TH - 6, OX + TW, PB_H - 1, mat('#c8282c', 0.3, '#3a0a0a'));
  for (let x = OX + 4; x < OX + TW; x += 6) p.px(x, OY + TH - 2, hex('#ffe070'));
  // painted lanes in from the sides, arrows pointing at the bumpers and the saucer
  for (const [x, y, d] of [[50, 104, 0], [22, 92, 1], [80, 96, -1]]) {
    for (let k = 0; k < 6; k++) { p.rect(OX + x - k + d * 0, OY + y + k, OX + x + k, OY + y + k, k === 0 ? hex('#ffe070') : hex('#f2a030', 200)); }
  }
  // the walls: chrome rails
  const rail = hex('#c8ccd4'), railLo = hex('#5a5e68');
  for (const s of SEGS) { if (s.tag === 'drop' || s.one) continue; const [ax, ay] = T(s.a[0], s.a[1]), [bx, by] = T(s.b[0], s.b[1]); p.line(ax, ay, bx, by, rail); p.line(ax + 1, ay + 1, bx + 1, by + 1, railLo); }
  // the slingshots: red plastic, white rubber on the kicking face
  for (const tri of [SL, SR]) p.poly(tri.map(([x, y]) => T(x, y)), mat('#d8282e', 0.3, '#3a0a0a'));
  // the saucer's dish
  p.ball(OX + SAUCER.x, OY + SAUCER.y, 4.5, 3.5, mat('#2a2a34', 0.3, '#0a0a10'), { hi: 'rb', lo: 'tl' });
  pinBg = p;
  return p;
}
export function drawPin(p: Pix, g: Pin, best: { name: string; score: number }[]): (v: View) => void {
  p.copy(pinBack());
  const t = g.t;
  // the inserts: lane lights, bonus lights, target lights
  LANES.forEach((x, i) => p.ball(OX + x, OY + 22, 2.5, 2.5, mat(g.lanes[i] ? '#ffe070' : '#5a4a1a', 0.3, '#1a1408')));
  for (let k = 0; k < 4; k++) p.ball(OX + 38 + k * 8, OY + 124, 2.5, 2.5, mat(g.mult >= k + 2 ? '#ff6ab8' : '#4a1a3a', 0.3, '#1a0814'));
  TARGETS.forEach((y, i) => p.ball(OX + 13, OY + y + 4, 1.8, 1.8, mat(g.drops[i] ? '#6aff8a' : '#1a4a24', 0.3, '#0a1a0c')));
  // the drop targets (yellow, standing up), the rubber on the slings (white, flashing when they kick)
  TARGETS.forEach((y, i) => { if (!g.drops[i]) p.box(OX + 4, OY + y, OX + 6, OY + y + 7, mat('#f2c230', 0.35, '#3a2a08')); });
  [SL, SR].forEach((tri, s) => { const a = tri[s ? 0 : 2], b2 = tri[s ? 2 : 0]; const lit = t - g.flashSling[s] < 120; p.line(OX + a[0], OY + a[1], OX + b2[0], OY + b2[1], lit ? hex('#ffff80') : hex('#f4f4ee')); });
  // the gate out of the shooter lane
  p.line(OX + LANE.x1, OY + 40, OX + LANE.x0, OY + 44, hex('#8a8e98'));
  // the pop bumpers: a skirt, a cap, lit when hit
  POSTS.forEach((q) => {
    if (!q.kick) { p.ball(OX + q.x, OY + q.y, q.r + 0.5, q.r + 0.5, mat('#e8e4d8', 0.3, '#3a3a40')); return; }
    const lit = t - g.flash[q.i!] < 140;
    p.ball(OX + q.x, OY + q.y + 1, q.r + 1, q.r + 0.5, mat('#3a3a44', 0.3, '#0a0a10'));
    p.ball(OX + q.x, OY + q.y, q.r, q.r - 1, mat(lit ? '#fff0a0' : ['#e8343a', '#2f7ae0', '#2eb85a'][q.i!], 0.35, '#1a0a0a'));
    p.ball(OX + q.x, OY + q.y - 1, q.r - 3.5, q.r - 4, mat(lit ? '#ffffff' : '#f4f4ee', 0.2, '#6a6a72'));
  });
  // the flippers
  for (const s of [0, 1]) {
    const f = flipperEnds(s, g.fl[s]);
    p.solid((x, y) => { const [qx, qy, u] = closest(OX + f.px, OY + f.py, OX + f.tx, OY + f.ty, x, y); return Math.hypot(x - qx, y - qy) <= FL.R - u * 1.1; },
      OX + Math.min(f.px, f.tx) - 4, OY + Math.min(f.py, f.ty) - 4, OX + Math.max(f.px, f.tx) + 4, OY + Math.max(f.py, f.ty) + 4, mat('#f4f4ee', 0.25, '#c8282c'));
    p.px(OX + f.px, OY + f.py, hex('#c8282c'));
  }
  // the plunger: a red knob on its rod and spring, pulled back
  const pl = g.st === 'ready' ? g.pull * 6 : 0;
  p.box(OX + LANE.x - 2, OY + LANE.rest + 4 + pl, OX + LANE.x + 1, OY + LANE.rest + 7 + pl, mat('#c8ccd4', 0.3, '#3a3a40'));
  for (let y = OY + LANE.rest + 8 + pl; y < PB_H - 2; y += 2) p.rect(OX + LANE.x - 2, y, OX + LANE.x + 1, y, hex('#8a8e98'));
  // the ball: chrome
  if (g.st !== 'over') {
    const bx = OX + g.ball.x, by = OY + g.ball.y;
    p.ball(bx, by, BR, BR, mat('#c8ccd4', 0.35, '#2a2a34'));
    p.px(bx - 1, by - 1, hex('#ffffff')); p.px(bx + 1, by + 1, hex('#6a6e78'));
  }
  // the backbox on the left: a pixel sea and sun, and the score panel; the right: balls, the best
  p.box(4, 4, 66, 60, mat('#2a1a3a', 0.3, '#0a0410'));
  bands(p, 6, 6, 64, 34, ['#ff6ab8', '#ff8a7a', '#ffb060', '#ffd860'].map((h) => hex(h)));
  p.ball(35, 34, 10, 10, mat('#fff4b0', 0.15, '#f8b040'), { outline: false });
  bands(p, 6, 35, 64, 58, ['#2a6ab8', '#1e58a0', '#164888', '#103a70'].map((h) => hex(h)));
  for (let k = 0; k < 14; k++) { const y = 37 + k * 1.6; p.rect(30 - k * 0.3, y, 40 + k * 0.3, y, hex('#fff0a0', 170 - k * 10)); }
  p.box(4, 66, 66, 92, mat('#0a0a10', 0.2, '#3a3a44'));
  p.box(190, 4, 252, 172, mat('#1e1428', 0.2, '#0a0410'));
  for (let k = 0; k < 3; k++) p.ball(204 + k * 12, 22, 3.5, 3.5, k < g.balls - (g.st === 'play' ? 1 : 0) ? mat('#c8ccd4', 0.35, '#2a2a34') : mat('#2a2a34', 0.2, '#14141a'));
  return (v) => {
    say(v, 'FUNLAND', 35, 14, 10, '#ffffff', 'center', '#a8204a');
    say(v, String(g.score), 35, 79, 13, '#ffb030', 'center', '#3a1a00');
    say(v, g.mult > 1 ? `BONUS x${g.mult}` : 'SCORE', 35, 99, 7, '#ff8ac8', 'center');
    say(v, 'BALLS', 221, 12, 7, '#ffd84a', 'center');
    say(v, 'BEST', 221, 38, 8, '#ffd84a', 'center');
    best.slice(0, 6).forEach((r, i) => { say(v, r.name.slice(0, 8), 194, 50 + i * 9, 6.5, '#e8e0f0'); say(v, String(r.score), 250, 50 + i * 9, 6.5, '#ffb030', 'right'); });
    if (!best.length) say(v, 'nobody yet', 221, 50, 6.5, '#8a80a0', 'center');
    say(v, 'Z or ← : left', 221, 120, 6.5, '#b8b0d0', 'center');
    say(v, '/ or → : right', 221, 130, 6.5, '#b8b0d0', 'center');
    say(v, 'hold Space:', 221, 142, 6.5, '#b8b0d0', 'center');
    say(v, 'plunger', 221, 151, 6.5, '#b8b0d0', 'center');
    if (g.st === 'ready' && g.balls === 3 && g.score === 0) say(v, 'Hold Space, let go', 35, 118, 6, '#ffffff', 'center');
    if (g.msg && t - g.msg.at < 1800) say(v, g.msg.text, OX + TW / 2, OY + 112, 9, '#ffe070', 'center', '#3a1a00');
  };
}
export type { Col };
