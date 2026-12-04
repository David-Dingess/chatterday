// The home gym (scripts/basement/gym.py draws it; server/basement/gym.ts decides every result and keeps the records; the
// rules both share are in ./gym-logic.ts).
//
// Drawn over the picture: the bar on the rack and its plates (up and down with the lifter's reps, for everybody), the
// heavy bag swinging with each punch and the speed bag rattling, the treadmill's belt running and its screen, the wall
// fan turning, the pace clock's hands (hour, minute and a red second hand), the house records in marker on the whiteboard, sweat on whoever is working out,
// a puff of chalk.
//
// Click the bench and you lie down under the bar; click the bag or the treadmill and you step up to it. Once there, the
// game opens in the room's place, drawn as pixel art:
//   the bench press: pick a weight, then click (or Space) as the marker meets the chest line and again at the lockout
//     line; R racks the bar. Whoever stands at the head of the bench sees the same, and a SPOT button when the bar
//     comes down;
//   the heavy bag: 1 2 3 4 (or the four buttons) as each punch reaches the line;
//   the treadmill: Left and Right arrows (or F and J, or the two buttons) on the beat.
// The scale, the chalk bowl, the speed bag and the fan answer a click; the
// boombox is the house's music player; the water cooler pours a drink.
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, ReactNode } from 'react';
import { createPortal } from 'react-dom';
import { hooks, send, toast, useStore } from '../store';
import { clickRadio, radioSays } from '../components/Music';
import { drawn } from './index';
import type { FitBody, FitLayout, FitPose, FitProps } from './index';
import { kit } from './yardkit.tsx';
import { marksOf } from '../sprites';
import { bands, hex, hsh, mat, Pix, say, shadeC, tintC } from './carnival-art';
import type { Col, Mat, View } from './carnival-art';
import { blitFrame, frameOf, tonesOf } from './person-pix';
import type { Frame } from './person-pix';
import {
  barAt, beats, benchCap, e1rm, ID, PACE_MAX, paceAt, platesOf, PUNCHES, RUN_LEAD, milesAt, stepWin,
  topBag, topBench, topRun, W_MIN, W_STEP,
} from './gym-logic';
import type { BenchSet, Gym, Run } from './gym-logic';
import { LAYOUT } from './gym.gen';
import './gym.css';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats as FitLayout['seats'];
const BENCH = T.bench as { seat: number; spot: number; lifter: number[]; bar: { x: number; far: number; near: number; rack: number; lock: number; chest: number }; box: number[]; spotBox: number[] };
const BAG = T.bag as { seat: number; hang: number[]; size: number[]; box: number[] };
const SPEED = T.speed as { at: number[]; size: number[]; box: number[] };
const TREAD = T.tread as { seat: number; belt: number[]; front: number; back: number; off: number[]; screen: number[]; box: number[] };
const BIKE = T.bike as { seat: number; crank: number[]; lift: number };
const ROWER = T.rower as { seat: number };
const PULL = T.pullup as { seat: number; bar: number };
const PLYO = T.plyo as { seat: number; lift: number };
const MATS = T.mats as number[];
const WORKOUT = new Set([BIKE.seat, ROWER.seat, PULL.seat]);
/** The rower: where the hands are from the rower's feet (sitting side on, facing the flywheel), and where the chain goes
 *  into the flywheel's housing. */
const ROW_HAND = [10, -14], ROW_FLY = [118, 283];
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const myId = () => useStore.getState().me?.id ?? '';
const gym = () => useStore.getState().fits[ID] as Gym | undefined;
const nameOf = (id: string) => useStore.getState().users[id]?.name ?? 'Somebody';
const first = (id: string) => nameOf(id).trim().split(/\s+/)[0] || 'Somebody';

// ── the server's clock: how far mine is ahead of it, the least of the last few readings ──
let skew = 0;
const skews: { v: number; at: number }[] = [];
function heardNow(n: number) {
  const t = Date.now();
  skews.push({ v: t - n, at: t });
  while (skews.length > 24 || (skews.length > 3 && t - skews[0].at > 120_000)) skews.shift();
  skew = Math.min(...skews.map((s) => s.v));
}
const now = () => Date.now() - skew;

// ── sounds: small, and only for whoever is here ──
const here = () => useStore.getState().presence[myId()]?.floor === ID;
const snd = () => (here() ? kit(ID, true) : null);
function clank() { const k = snd(); if (!k) return; k.tone(k.now, 420, 380, 0.25, 0.08, 'triangle'); k.tone(k.now + 0.01, 1260, 1200, 0.18, 0.03, 'square'); }
function thud(p: number) { const k = snd(); if (!k) return; k.burst(k.now, 0.12, 'lowpass', 300 + 300 * p, 0.35 + 0.3 * p); k.tone(k.now, 110, 60, 0.12, 0.12, 'sine'); }
function rattle() { const k = snd(); if (!k) return; for (let i = 0; i < 9; i++) k.burst(k.now + i * 0.07, 0.04, 'bandpass', 900 + (i % 3) * 200, 0.12); }
function tick(good: boolean) { const k = snd(); if (!k) return; k.tone(k.now, good ? 1320 : 300, good ? 1300 : 200, 0.07, good ? 0.05 : 0.07, good ? 'sine' : 'square'); }
function beep(f = 880) { const k = snd(); if (!k) return; k.tone(k.now, f, f, 0.06, 0.03, 'square'); }
function puff() { const k = snd(); if (!k) return; k.burst(k.now, 0.3, 'highpass', 2500, 0.06); }
function crash() { const k = snd(); if (!k) return; k.burst(k.now, 0.5, 'lowpass', 260, 0.5); k.tone(k.now, 200, 70, 0.4, 0.15, 'triangle'); }

/** What happened, for the room to draw a moment of. */
const thuds: { at: number; p: number; k: number }[] = [];
const rattles: { at: number }[] = [];
const puffs: { by: string; at: number }[] = [];
let called: { text: string; at: number } | null = null;
let lastSaid = '';
hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.state?.now) heardNow(Number(d.state.now));
  const pn = performance.now();
  if (d.op === 'note') { if (here()) toast(String(d.text ?? '')); return; }
  if (d.op === 'say') { if (here()) toast(String(d.text ?? '')); return; }
  if (d.op === 'thud') { thuds.push({ at: pn, p: Number(d.p) || 0.5, k: Number(d.k) || 0 }); if (thuds.length > 8) thuds.shift(); thud(Number(d.p) || 0.5); }
  if (d.op === 'speed') { rattles.push({ at: pn }); if (rattles.length > 3) rattles.shift(); rattle(); }
  if (d.op === 'chalk') { puffs.push({ by: String(d.by), at: pn }); if (puffs.length > 6) puffs.shift(); puff(); }
  if (d.op === 'call') called = { text: String(d.text ?? ''), at: pn };
  const st = d.state as Gym | undefined;
  if (st?.bench) {
    const s = st.bench, key = `${s.at}:${s.said?.at ?? 0}`;
    if (s.said && key !== lastSaid && s.by === myId()) { lastSaid = key; tick(s.said.what === 'good' || s.said.what === 'perfect'); }
    if (s.end?.how === 'pinned' && key !== `p${s.end.at}`) { /* (the crash is played once, below) */ }
  }
});
let pinnedHeard = 0;

// ── where I am ──
function seatOf(uid: string): number {
  const p = useStore.getState().presence[uid];
  if (!p || p.floor !== ID || p.place !== 'here') return -1;
  return Number(/^b(\d+)$/.exec(p.at?.seat ?? '')?.[1] ?? -1);
}
const mySeat = () => seatOf(myId());
/** At seat n (arrived, not on my way). */
function atSeat(n: number) {
  if (mySeat() !== n) return false;
  const q = SEATS[n], at = drawn.get(myId());
  return !at || (Math.abs(at.x - q.x) < 3 && Math.abs(at.y - q.y) < 3) || n === TREAD.seat;
}
const goSeat = (n: number) => { const q = SEATS[n]; send({ t: 'place', place: 'here', x: q.x, y: q.y, seat: `b${n}` }); };
const stepOff = (n: number) => { const q = SEATS[n]; send({ t: 'place', place: 'here', x: q.ax, y: q.ay }); };

// ── how people are drawn here ──
const going = <K extends 'bench' | 'bag' | 'run'>(k: K, uid: string) => { const g = gym()?.[k]; return g && g.by === uid && !g.end ? g : null; };
export function pose(uid: string, key: string): FitPose | null {
  const n = Number(/^b(\d+)$/.exec(key)?.[1] ?? -1);
  if (n === BENCH.seat) return { row: 'floored', first: 0, frames: 1, ms: 1000 };
  if (MATS.includes(n)) return { row: 'floored', first: 1, frames: 2, ms: 1800 };
  if (n === BENCH.spot) {
    const s = gym()?.bench;
    if (s && !s.end && s.fail) return { row: 'reach', first: 1, frames: 1, ms: 1000, flip: true };
    return null;
  }
  if (n === BAG.seat) {
    if (!going('bag', uid)) return { row: 'punch', first: 3, frames: 1, ms: 1000 };
    const last = thuds[thuds.length - 1];
    if (last && performance.now() - last.at < 220) return { row: 'punch', first: 1 + (thuds.length % 2), frames: 1, ms: 1000 };
    return { row: 'punch', first: 0, frames: 1, ms: 1000 };
  }
  if (n === TREAD.seat) {
    const r = gym()?.run;
    if (r && r.by === uid && !r.end) { const mph = paceAt(now() - r.at - RUN_LEAD); return { row: 'walk_left', first: 0, frames: 4, ms: Math.round(220 - 9 * mph) }; }
    return null;
  }
  if (n === BIKE.seat || n === ROWER.seat) return { row: 'sit_side', first: 2, frames: 2, ms: n === BIKE.seat ? 260 : 700, flip: true };
  if (n === PULL.seat) return { row: 'aim_front', first: 1, frames: 1, ms: 1000 };      // (armless: PullArms draws the arms up to the bar)
  return null;
}
export function body(uid: string, key: string, x: number, y: number): FitBody | null {
  const n = Number(/^b(\d+)$/.exec(key)?.[1] ?? -1), q = SEATS[n];
  if (!q || Math.abs(x - q.x) > 9 || Math.abs(y - q.y) > 2) return null;
  if (n === BENCH.seat) return { dy: -4 };
  if (n === BIKE.seat) return { dy: -BIKE.lift + (Math.floor(performance.now() / 260) % 2) };
  if (n === PLYO.seat) return { dy: -PLYO.lift };
  if (n === PULL.seat) return { dy: pullAt(uid, y).dy };
  if (MATS.includes(n)) return { dy: -3 };
  return null;
}
// ── hands on things: arms the room draws itself, so the hands stay where they hold on ──
/** Where somebody's shoulders are, from their sheet's marks: the hanging hand of a front-facing frame is 8 rows under
 *  the shoulder, its arm the three columns round it, and the other arm the same the other side of the middle (x 24). */
function shouldersOf(uid: string): { hx: number; hy: number } {
  const u = useStore.getState().users[uid];
  try { if (u) { const m = marksOf(u); return { hx: m.hand[0], hy: m.hand[1] - 8 }; } } catch { /* (the usual build) */ }
  return { hx: 33, hy: 28 };
}
/** The pull-up: both hands on the bar (y PULL.bar) and the body going up and down under them, chin over the bar at the
 *  top (the arms 3 long) and hanging at the bottom (11): how far the body is raised, and the arms' length. */
function pullAt(uid: string, footY: number) {
  const u = 0.5 + 0.5 * Math.sin(Math.floor(performance.now() / 60) * 60 / 520 + uid.length);      // (in 60 ms steps: the body and its arms agree)
  const len = 3 + Math.round(8 * u), sh = shouldersOf(uid);
  return { dy: PULL.bar + len - (Math.round(footY) - 45 + sh.hy), len, sh };
}
const css = (c: Col) => `rgb(${c & 255},${(c >>> 8) & 255},${(c >>> 16) & 255})`;
/** An arm straight up or down: three dots wide round x, from the hand (y0, a fist there) to the shoulder (y1), its top
 *  half skin and the rest in the sleeve's colour, outlined as people are. */
function Arm({ x, y0, y1, uid, z, k }: { x: number; y0: number; y1: number; uid: string; z: number; k: string }) {
  const tn = tonesOf(uid), skin = css(tn.skin), top = css(tn.top), lo = Math.min(y0, y1), len = Math.abs(y1 - y0);
  const cut = y0 < y1 ? 55 : 45;
  const fill = y0 < y1 ? `linear-gradient(${skin} 0 ${cut}%, ${top} ${cut}% 100%)` : `linear-gradient(${top} 0 ${cut}%, ${skin} ${cut}% 100%)`;
  return <>
    {len > 0 && <i key={`${k}a`} className="gym-arm" style={{ left: x - 1, top: lo, width: 3, height: len, background: fill, zIndex: z }} />}
    <i key={`${k}f`} className="gym-arm" style={{ left: x - 1, top: y0 - 1, width: 3, height: 3, background: skin, zIndex: z + 1 }} />
  </>;
}

/** Where the runner is on the belt, smoothed, by uid. */
const beltX = new Map<string, number>();
export function steer(uid: string) {
  const g = gym(), r = g?.run;
  if (r && r.by === uid && seatOf(uid) === TREAD.seat) {
    const t = now();
    const want = TREAD.front + (1 - Math.max(0, Math.min(1, r.p))) * (TREAD.back - TREAD.front);
    let x = beltX.get(uid) ?? want;
    if (r.end?.how === 'thrown') {
      const u = Math.min(1, (t - r.end.at) / 600);
      x = TREAD.back + (TREAD.off[0] - TREAD.back) * u;
      beltX.set(uid, x);
      return { x: Math.round(x), y: SEATS[TREAD.seat].y + Math.round(u * u * (TREAD.off[1] - SEATS[TREAD.seat].y)) };
    }
    if (r.end) { beltX.delete(uid); return null; }
    x += (want - x) * 0.12;
    beltX.set(uid, x);
    return { x: Math.round(x), y: SEATS[TREAD.seat].y };
  }
  if (seatOf(uid) === ROWER.seat) {
    const at = drawn.get(uid), q = SEATS[ROWER.seat];
    if (!at || Math.abs(at.x - q.x) > 10 || Math.abs(at.y - q.y) > 2) return null;
    const u = Math.sin(performance.now() / 420 + uid.length);
    return { x: q.x + Math.round(5 * u), y: q.y };
  }
  return null;
}

const SAYS: Record<number, string> = {};
SAYS[PULL.seat] = 'Hang off the pull-up bar';
SAYS[PLYO.seat] = 'Stand on the plyo box';
for (const n of T.wallBench as number[]) SAYS[n] = 'Sit on the bench and get your breath';
SAYS[ROWER.seat] = 'Row';
SAYS[BIKE.seat] = 'Ride the spin bike';
for (const n of MATS) SAYS[n] = 'Lie down on the mat and stretch';
SAYS[T.incline as number] = 'Sit on the incline bench';
export const says = (seat: number) => SAYS[seat];

// ═════════════ the close-ups: pixel art, shown in the room's place at a whole number of screen dots to each ═════════════
// The picture is as wide and as tall as the view (in its own dots), so it fills it; everything in it is laid out from the
// floor line up and from the middle out.
const C = {
  ink: hex('#0e0e14'), chrome: hex('#c8d0da'), chromeLo: hex('#6a7480'),
  gold: hex('#f2c230'), goldHi: hex('#fff0a0'), red: hex('#e8402a'), white: hex('#f4f2ea'), orange: hex('#e8702a'),
};
const PLATE: Record<number, [string, number]> = { 45: ['#2f5fd0', 17], 35: ['#e8c22a', 16], 25: ['#2e9a4a', 13], 10: ['#e8e4dc', 10], 5: ['#d8382e', 7] };
/** A material from a colour read off somebody's sheet (their skin, their top), for the arms the close-up draws itself. */
const matOf = (c: Col): Mat => ({ base: c, hi: tintC(c, 0.22), lo: shadeC(c, 0.25), edge: shadeC(c, 0.72) });
/** Who stands at the head of the bench (the spotter's place), if anybody: they are drawn there, as themselves. */
function spotterOf(lifter: string): string {
  for (const [id, p] of Object.entries(useStore.getState().presence)) if (id !== lifter && p?.floor === ID && seatOf(id) === BENCH.spot) return id;
  return '';
}
/** A figure scale: the room's 48-dot people, twice over (crisp, a whole number), in every close-up. */
const FIG = 2;
/** Lays a person's frame so the bottom of what is drawn stands on y, its middle at x (or its left edge, `left`). */
function stand(p: Pix, f: Frame, x: number, y: number, left = false, dim = 0) {
  const ox = left ? x - f.x0 * FIG : x - Math.round(((f.x0 + f.x1 + 1) / 2) * FIG);
  blitFrame(p, f, ox, y - (f.y1 + 1) * FIG, FIG, dim);
}
/** A limb (or any round-ended stroke): an outlined capsule from one point to another, lit along its top left. */
function cap(p: Pix, x0: number, y0: number, x1: number, y1: number, r: number, m: Mat) {
  const n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0)));
  for (let i = 0; i <= n; i++) { const x = x0 + ((x1 - x0) * i) / n, y = y0 + ((y1 - y0) * i) / n; p.oval(x, y, r + 1, r + 1, m.edge); }
  for (let i = 0; i <= n; i++) { const x = x0 + ((x1 - x0) * i) / n, y = y0 + ((y1 - y0) * i) / n; p.oval(x, y, r, r, m.base); }
  if (r >= 2) for (let i = 0; i <= n; i++) { const x = x0 + ((x1 - x0) * i) / n, y = y0 + ((y1 - y0) * i) / n; p.px(x - r * 0.5, y - r * 0.55, m.hi); }
}
/** The elbow (or knee) between two points `len` apart each, bent toward `side` (+1 or -1). */
function joint(ax: number, ay: number, bx: number, by: number, len: number, side: number): [number, number] {
  const dx = bx - ax, dy = by - ay, d = Math.max(0.01, Math.hypot(dx, dy));
  const h = d >= 2 * len ? 0 : Math.sqrt(len * len - (d / 2) ** 2);
  return [ax + dx / 2 + (-dy / d) * h * side, ay + dy / 2 + (dx / d) * h * side];
}
function backdrop(p: Pix, fy: number, props: 'bench' | 'bag' | 'run') {
  const W = p.w;
  bands(p, 0, 0, W - 1, fy - 1, ['#22252c', '#2a2e36', '#30343e', '#363a44', '#3a3e48'].map((h) => hex(h)));
  for (let y = 8; y < fy; y += 9) {                                                          // the painted block wall
    p.rect(0, y, W - 1, y, hex('#1e2026'));
    for (let x = ((Math.floor(y / 9) & 1) * 9); x < W; x += 18) p.rect(x, y + 1, x, y + 8, hex('#1e2026'));
    p.rect(0, y + 1, W - 1, y + 1, hex('#40444e'));
  }
  const sy = fy - 22;
  p.rect(0, sy, W - 1, sy + 5, C.orange); p.rect(0, sy, W - 1, sy, tintC(C.orange, 0.3)); p.rect(0, sy + 5, W - 1, sy + 5, shadeC(C.orange, 0.35));
  for (let x = 8; x < W; x += 70) {                                                          // the strip lights and their glare
    p.box(x, 1, x + 40, 4, mat('#d8dce2', 0.3, '#5a606a'));
    p.rect(x + 2, 2, x + 38, 3, hex('#ffffff'));
    for (let y = 6; y < 30; y++) p.rect(x - 6 + (y >> 2), y, x + 46 - (y >> 2), y, hex('#dceaf4', Math.round(30 * (1 - y / 30))));
  }
  // the rubber floor: tiles, flecks, the wall's shadow at its foot
  for (let y = fy; y < p.h; y++) for (let x = 0; x < W; x++) {
    const n = hsh(x, y, 31);
    let c = y === fy ? hex('#101114') : ((x % 40) === 0 || ((y - fy) % 24) === 0) ? hex('#15161a') : n < 0.06 ? hex('#4a4c56') : n > 0.985 ? hex('#4a7ac0') : n > 0.975 ? hex('#c8502a') : hex('#24252b');
    if (y < fy + 4) c = shadeC(c, 0.3);
    p.px(x, y, c);
  }
  // something of the room behind each one
  if (props === 'bench') {                                                                    // a poster, a plate tree
    const px = Math.round(W * 0.6);
    p.box(px, sy - 44, px + 20, sy - 14, mat('#101014', 0.2));
    bands(p, px + 2, sy - 42, px + 18, sy - 24, ['#f8c860', '#f09a48', '#e0603a'].map((h) => hex(h)));
    p.poly([[px + 2, sy - 24], [px + 10, sy - 34], [px + 18, sy - 24]], mat('#3a2a4a', 0.2, '#1a1428'), { outline: false });
    p.box(px + 4, sy - 12, px + 16, sy - 11, mat('#e8e0b8', 0.2));
  }
  if (props === 'run') {                                                                      // the wall fan, a towel rail
    const fx = W - 40, fyy = sy - 34;
    p.ring(fx, fyy, 18, 18, 2, mat('#4a4e58', 0.3));
    for (let k = 0; k < 3; k++) { const a = performance.now() / 70 + (k * 2 * Math.PI) / 3; p.line(fx, fyy, fx + Math.cos(a) * 14, fyy + Math.sin(a) * 14, hex('#8a92a0')); p.line(fx + 1, fyy, fx + 1 + Math.cos(a) * 14, fyy + Math.sin(a) * 14, hex('#6a7280')); }
    p.ball(fx, fyy, 3, 3, mat('#c8ccd4', 0.3));
  }
}
function plateAt(p: Pix, cx: number, cy: number, lb: number) {
  const [col, r] = PLATE[lb] ?? PLATE[45];
  p.ball(cx, cy, r, r, mat(col, 0.3, '#0e0e14'), { tex: 0.06 });
  p.ring(cx, cy, r - 3, r - 3, 1, mat(col, 0.25));
  p.ball(cx, cy, 4, 4, mat('#c8d0da', 0.35, '#2a2e36'));
  p.px(cx, cy, C.ink);
}

// ── the bench press: side on, the lifter's head to the left, the bar end on with its plates face on ──
function drawBench(p: Pix, s: BenchSet | null, weight: number, t: number, who: string): (v: View) => void {
  const W = p.w, fy = p.h - Math.max(18, Math.round(p.h * 0.14));
  backdrop(p, fy, 'bench');
  const cx0 = Math.max(140, Math.round(W * 0.38));                                                           // the middle of the bench
  const padY = fy - 30;                                                                       // the top of its pad
  const steel = mat('#2c2e34', 0.3, '#0a0a0c');
  // where the bar is
  const depth = s ? barAt(s, t) : 0;
  const pinned = s?.end?.how === 'pinned';
  const racked = !s || (s.end != null && !pinned) || (t < s.rep.s && !s.fail && s.reps === 0);
  const shakeOn = s && !s.end && (s.row > 0 || (s.fail && s.fail.saved == null));
  const shake = shakeOn ? (Math.floor(t / 45) % 3) - 1 : 0;
  const ux = cx0 - 28;
  const bx0 = ux - 8;
  const lf = frameOf(who, 'floored', shakeOn ? (Math.floor(t / 90) & 1 ? 2 : 0) : 0);
  // (the house's people have big heads: lying down, the head is the first half of them and the chest the next quarter,
  //  so the bar is over the chest at 62% along, and the shoulder the arm comes from is at 53%, clear of the face)
  const len = lf ? (lf.x1 - lf.x0 + 1) * FIG : 92, left = bx0 - Math.round(len * 0.62);
  const b0 = left + 4, b1 = left + Math.round(len * 0.8);
  // the spotter, as themselves, standing at the head of the bench behind the rack: hands ready, reaching in to save
  const spotter = spotterOf(who);
  const needSave = !!(s && !s.end && s.fail && s.fail.saved == null);
  const saving = !!(s && !s.end && s.fail && s.fail.saved != null && t - s.fail.saved < 1500);
  const sf = spotter ? (needSave || saving ? frameOf(spotter, 'reach', saving ? 1 : 2, true) : frameOf(spotter, 'walk_right', 0)) : null;
  if (sf) { p.oval(left - 12, fy, 12, 2, hex('#000000', 80)); stand(p, sf, left - 12, fy, false, 0.08); }
  // the rack's far upright with its holes, J-hook and safety arm
  p.box(ux - 3, fy - 108, ux + 3, fy - 1, steel);
  for (let y = fy - 102; y < fy - 4; y += 6) p.px(ux, y, C.ink);
  p.box(ux - 14, fy - 76, ux - 3, fy - 73, steel); p.rect(ux - 13, fy - 77, ux - 6, fy - 77, C.gold);
  p.box(ux - 22, fy - 40, ux - 3, fy - 38, mat('#e8b020', 0.3, '#3a2a08'));
  p.box(ux - 12, fy - 3, ux + 12, fy, steel);
  // the bench, under the lifter: their head on its end, their knees over the far one
  for (const lx of [b0 + 8, b1 - 10]) { p.box(lx, padY + 9, lx + 4, fy - 3, steel); p.box(lx - 7, fy - 3, lx + 11, fy, steel); }
  p.box(b0 + 6, padY + 8, b1 - 6, padY + 11, steel);
  p.box(b0, padY, b1, padY + 6, mat('#2a2a30', 0.35, '#08080a'), { tex: 0.06 });
  p.rect(b0 + 1, padY + 7, b1 - 1, padY + 7, C.red);
  const yLock = padY - 50, yChest = padY - 22;
  const by = racked ? fy - 78 : pinned ? yChest : yLock + depth * (yChest - yLock);
  const bx = bx0 + shake;
  // the lifter, as themselves: their own sheet's lying-down frame on the pad, head to the left, chest under the bar
  const tn = tonesOf(who), skin = matOf(tn.skin), sleeve = matOf(tn.top);
  let shX = left + Math.round(len * 0.53), shY = padY - 8;
  // the plates (seen past the lifter: the far end of the bar, so the lifter is never hidden behind them)
  const plates = platesOf(s?.weight ?? weight);
  plates.forEach((lb, k) => plateAt(p, bx + Math.min(k, 6) * 2, by, lb));
  if (!plates.length) p.ball(bx, by, 3, 3, mat('#c8d0da', 0.35, '#2a2e36'));
  if (lf) {
    stand(p, lf, left, padY + 3, true);
    shY = padY + 3 - Math.round((lf.y1 - lf.y0 + 1) * FIG * 0.55);
  }
  // the bar's sleeve end, over the lifter's chest, and their arm holding it
  p.box(bx - 2, by - 2, bx + 2, by + 2, mat('#c8d0da', 0.3, '#2a2e36'));
  if (!racked) {
    const e = joint(shX, shY, bx + 2, by + 3, Math.max(10, Math.min(17, (shY - by) * 0.62)), 1);
    cap(p, shX, shY, e[0], e[1], 3, sleeve);                                                  // the sleeve and upper arm, in their own top
    cap(p, e[0], e[1], bx + 2, by + 3, 2.5, skin);
    p.ball(bx + 2, by + 1, 3.5, 3.5, skin);                                                   // the fist round the bar
    p.rect(bx, by, bx + 4, by, shadeC(skin.base, 0.3));
  }
  // the spotter's hands under the bar as they haul it back up
  if (sf && (needSave || saving)) { p.ball(bx - 6, by + 4, 3, 3, matOf(tonesOf(spotter).skin)); p.ball(bx + 8, by + 4, 3, 3, matOf(tonesOf(spotter).skin)); }
  // the gauge, a panel on the wall to the right: the stroke from the lockout line to the chest line and back
  const gx = W - Math.max(60, Math.round(W * 0.16)), g0 = 22, g1 = fy - 14;
  p.box(gx - 6, g0 - 10, gx + 26, g1 + 10, mat('#2a2c34', 0.3, '#06060a'));
  p.box(gx - 1, g0 - 4, gx + 21, g1 + 4, mat('#101116', 0.15, '#000000'));
  const r = s && !s.end ? s.rep : null;
  if (r) {
    const wb = Math.max(1, (r.w * (g1 - g0)) / r.d1), wt = Math.max(1, (r.w * (g1 - g0)) / r.d2);
    p.rect(gx, g1 - wb, gx + 20, g1, hex('#f2c230', 110)); p.rect(gx, g0, gx + 20, g0 + wt, hex('#f2c230', 110));
  }
  p.rect(gx, g0, gx + 20, g0, C.goldHi); p.rect(gx, g1, gx + 20, g1, C.goldHi);
  for (let y = g0 + 8; y < g1; y += 8) p.rect(gx + 1, y, gx + 4, y, hex('#3a3c44'));
  const my = g0 + depth * (g1 - g0), red = s?.fail && s.fail.saved == null;
  p.box(gx - 4, my - 2, gx + 24, my + 2, red ? mat('#e8402a', 0.3, '#3a0a04') : mat('#f4f2ea', 0.2, '#4a4a52'));
  return (v) => {
    say(v, 'LOCKOUT', gx - 9, g0, 6, '#fff0a0', 'right');
    say(v, 'CHEST', gx - 9, g1, 6, '#fff0a0', 'right');
    say(v, `${s?.weight ?? weight} lb`, 10, 14, 9, '#ffffff');
    const mid = Math.round((24 + gx) / 2);                                                     // (clear of the gauge's labels)
    if (!s) return;
    say(v, `${s.reps} rep${s.reps === 1 ? '' : 's'}`, 10, 27, 7, '#c8d0da');
    if (s.reps) say(v, `about ${e1rm(s.weight, s.reps)} for one`, 10, 38, 6, '#8a92a0');
    const failing = !!(s.fail && s.fail.saved == null && !s.end), liftOff = !s.end && t < s.rep.s && s.reps === 0 && !s.fail;
    if (s.said && t - s.said.at < 900 && !s.end && !failing && !liftOff) {
      const good = s.said.what === 'perfect' || s.said.what === 'good';
      say(v, s.said.what === 'miss' || s.said.what === 'early' || s.said.what === 'late' ? `${s.said.what.toUpperCase()}: GRIND!` : s.said.what.toUpperCase(), mid, 30, 10, good ? '#8affa0' : s.said.what === 'spotted' ? '#8ad0ff' : '#ff8a6a', 'center');
    }
    if (liftOff) say(v, 'Lift off…', mid, 30, 10, '#ffffff', 'center');
    if (failing) say(v, s.saved ? 'NO SAVES LEFT!' : 'SPOT!', mid, 30, 15, '#ff5a4a', 'center');
    if (s.end) {
      say(v, s.end.how === 'pinned' ? 'Pinned!' : s.end.how === 'max' ? 'That will do.' : 'Racked.', mid, 26, 13, s.end.how === 'pinned' ? '#ff8a6a' : '#ffe070', 'center');
      if (s.end.e1rm) say(v, `${s.weight} x ${s.reps}: about ${s.end.e1rm} for one`, mid, 42, 7, '#ffffff', 'center');
    }
  };
}

// ── the heavy bag: the boxer side on, facing left at the bag; the punches come down the lanes to the right ──
/** The boxer's arms just now: [elbow, glove] for the far (lead) arm and the near (rear) one, by the punch thrown. */
function boxerArms(x: number, fy: number, k: number, u: number) {
  const sh = [x + 1, fy - 52], ex = (a: number, b: number, e: number) => a + (b - a) * e;
  const guardFar = { e: [x - 6, fy - 42], g: [x - 12, fy - 56] }, guardNear = { e: [x - 2, fy - 40], g: [x - 6, fy - 54] };
  const out = Math.sin(Math.min(1, u) * Math.PI);                                              // out and back in
  const far = { ...guardFar }, near = { ...guardNear };
  if (k === 0) { far.g = [ex(guardFar.g[0], x - 34, out), ex(guardFar.g[1], fy - 54, out)]; far.e = [ex(guardFar.e[0], x - 18, out), ex(guardFar.e[1], fy - 53, out)]; }
  if (k === 1) { near.g = [ex(guardNear.g[0], x - 36, out), ex(guardNear.g[1], fy - 53, out)]; near.e = [ex(guardNear.e[0], x - 16, out), ex(guardNear.e[1], fy - 52, out)]; }
  if (k === 2) { far.e = [ex(guardFar.e[0], x - 14, out), ex(guardFar.e[1], fy - 54, out)]; far.g = [ex(guardFar.g[0], x - 30, out), ex(guardFar.g[1], fy - 58, out)]; }
  if (k === 3) { near.e = [ex(guardNear.e[0], x - 12, out), ex(guardNear.e[1], fy - 40, out)]; near.g = [ex(guardNear.g[0], x - 28, out), ex(guardNear.g[1], fy - 62, out)]; }
  return { sh, far, near };
}
function drawBag(p: Pix, g: Gym['bag'], t: number, swing: number, who: string, last: { k: number; at: number } | null, best: number): (v: View) => void {
  const W = p.w, fy = p.h - Math.max(18, Math.round(p.h * 0.14));
  backdrop(p, fy, 'bag');
  const steel = mat('#2c2e34', 0.3, '#0a0a0c');
  // the stand: an upright and a beam over, the bag hung from its hook
  const hx = 54, top = Math.max(12, fy - 118);
  p.box(14, top - 4, 20, fy - 1, steel); p.box(6, fy - 4, 30, fy, steel);
  p.box(14, top - 6, hx + 12, top - 2, steel);
  p.box(hx - 2, top - 2, hx + 2, top + 1, mat('#c8d0da', 0.3, '#2a2e36'));
  const ang = (swing * Math.PI) / 180, ca = Math.cos(ang), sa = Math.sin(ang);
  const at = (u: number, v: number): [number, number] => [hx + u * ca + v * sa, top - u * sa + v * ca];
  const bagTop = 24, bagLen = Math.min(78, fy - top - 28);
  const inBag = (x: number, y: number) => { const dx = x - hx, dy = y - top, u = dx * ca - dy * sa, v = dx * sa + dy * ca; return v >= bagTop && v <= bagTop + bagLen && Math.abs(u) <= 15 - (v > bagTop + bagLen - 3 ? 2 : 0); };
  for (let k = 0; k < 4; k++) { const [ex2, ey2] = at(-12 + k * 8, bagTop); p.line(hx, top + 10, ex2, ey2, hex('#3a2a22')); }
  const [c1x, c1y] = at(0, 10); p.line(hx, top, c1x, c1y, C.chromeLo); p.line(hx + 1, top, c1x + 1, c1y, C.chrome);
  p.solid(inBag, hx - 50, top + 10, hx + 50, top + bagTop + bagLen + 6, mat('#b8242a', 0.3, '#2a0a0c'), { tex: 0.1, seed: 5 });
  p.fill((x, y) => { const dx = x - hx, dy = y - top, u = dx * ca - dy * sa, v = dx * sa + dy * ca; return inBag(x, y) && ((v > bagTop + bagLen * 0.42 && v < bagTop + bagLen * 0.56) || v < bagTop + 3 || (u < -6 && u > -10)); },
    hx - 50, top + 10, hx + 50, top + bagTop + bagLen + 6, (x, y) => { const dx = x - hx, dy = y - top, v = dx * sa + dy * ca, u = dx * ca - dy * sa; return v > bagTop + bagLen * 0.42 && v < bagTop + bagLen * 0.56 ? (u > 8 ? hex('#a8a498') : hex('#f4f0e8')) : v < bagTop + 3 ? hex('#7a1418') : hex('#e05a50'); });
  p.oval(hx, fy, 16, 2, hex('#000000', 90));
  // the boxer, as themselves: their own sheet's punching frames, side on and facing the bag. Between punches the guard
  // (the rear hand cocked), bouncing on the toes; a punch throws the arm out to the bag, each kind with its own lean.
  const u = last ? (performance.now() - last.at) / 260 : 9;
  const out = !!last && u < 0.75;
  const f = frameOf(who, 'punch', out ? 1 : 0), reach = frameOf(who, 'punch', 1);
  if (f && reach) {
    const lean = !out ? [0, Math.floor(performance.now() / 380) & 1] : [[-3, 0], [-6, 0], [-4, 2], [-2, -3]][last!.k] ?? [0, 0];
    // where the body stands: the reaching frame's fist just meets the bag's near side
    const ox = hx + 14 - reach.x0 * FIG;
    p.oval(ox + Math.round(((f.x0 + f.x1) * FIG) / 2), fy, 15, 2, hex('#000000', 90));
    blitFrame(p, f, ox + lean[0], fy - lean[1] - (f.y1 + 1) * FIG, FIG);
    if (out) {
      const fistY = fy - lean[1] - (f.y1 + 1) * FIG;
      // the fist: the leftmost dot of the punching frame, a glove on it in the punch's colour of the lanes
      let fx = f.x1, fyy = f.y0;
      for (let x = f.x0; x <= f.x1 && fx === f.x1; x++) for (let y = f.y0; y <= f.y1; y++) if (f.d[y * f.w + x]) { fx = x; fyy = y; break; }
      const gx = ox + lean[0] + fx * FIG, gy = fistY + fyy * FIG + 1;
      p.ball(gx + 2, gy, 4.5, 4, mat('#d82a2a', 0.3, '#2a0606'));
      p.rect(gx + 4, gy + 2, gx + 6, gy + 2, hex('#f4f0e8'));
    }
  }
  if (last && u < 0.7) for (let k = 0; k < 5; k++) { const a = (k / 5) * Math.PI * 2; p.px(hx + 16 + Math.cos(a) * 6 * (1 + u), fy - 55 + Math.sin(a) * 6 * (1 + u), hex('#ffffff', 200)); }
  const x = hx + 50;
  // the lanes, on a board to the right: a punch to each, coming in from the right to the line
  const L0 = x + 34, LX = L0 + 40, LANE = Math.max(18, Math.min(26, Math.floor((fy - 30) / 4))), top0 = 16, SP = 0.09;
  const cols = ['#e8c22a', '#3a8ad8', '#e8702a', '#4ad86a'];
  p.box(L0 - 4, top0 - 4, W - 6, top0 + 4 * LANE, mat('#2a2c34', 0.3, '#06060a'));
  for (let k = 0; k < 4; k++) p.box(L0, top0 + k * LANE, W - 10, top0 + k * LANE + LANE - 4, mat(k % 2 ? '#16171c' : '#1a1c22', 0.12, '#000000'));
  const w = g && !g.end ? g.w : 120;
  p.rect(LX - w * SP, top0 - 2, LX + w * SP, top0 + 4 * LANE - 3, hex('#f2c230', 70));
  p.rect(LX, top0 - 3, LX, top0 + 4 * LANE - 2, C.goldHi);
  const notes = g && !g.end ? g.notes : [];
  for (const n of notes) {
    if (n.hit !== undefined) continue;
    const nx = LX + (n.t - t) * SP, ny = top0 + n.k * LANE + (LANE - 4) / 2;
    if (nx > W + 10 || nx < L0 - 6) continue;
    p.ball(nx, ny, 7, 6.5, mat(cols[n.k], 0.35, '#0a0a0c'));
    p.rect(nx - 3, ny + 3, nx + 3, ny + 3, shadeC(hex(cols[n.k]), 0.35));
  }
  return (v) => {
    for (let k = 0; k < 4; k++) say(v, `${k + 1} ${PUNCHES[k].toUpperCase()}`, L0 + 3, top0 + k * LANE + (LANE - 4) / 2, 5, cols[k]);
    for (const n of notes) {
      if (n.hit !== undefined) continue;
      const nx = LX + (n.t - t) * SP; if (nx > W + 10 || nx < L0 - 6) continue;
      say(v, String(n.k + 1), nx, top0 + n.k * LANE + (LANE - 4) / 2, 7, '#0e0e14', 'center', '');
    }
    const by2 = top0 + 4 * LANE + 12, mid = Math.round((L0 + W) / 2);
    if (g) {
      say(v, `Round ${g.round}  ·  your best ${Math.max(best, g.best)}`, L0, by2, 7, '#c8d0da');
      if (!g.end && called && performance.now() - called.at < 1800) say(v, called.text, mid, by2 + 13, 9, '#ffe070', 'center');
      if (g.end) say(v, g.end.how === 'wrong' ? 'Wrong punch!' : g.end.how === 'early' ? 'Too early!' : g.end.how === 'miss' ? 'Missed it!' : 'Done.', mid, by2 + 13, 10, '#ff8a6a', 'center');
    } else say(v, best ? `Your best: ${best} punches` : 'No combination landed yet', L0, by2, 7, '#c8d0da');
  };
}

// ── the treadmill: side on, the runner facing left (toward the console); the beat comes in along two lanes ──
function drawRun(p: Pix, r: Run | null, t: number, who: string, best: number): (v: View) => void {
  const W = p.w, fy = p.h - Math.max(18, Math.round(p.h * 0.14));
  backdrop(p, fy, 'run');
  const running = !!r && !r.end;
  const mph = r ? paceAt(t - r.at - RUN_LEAD) : 4;
  // the lanes along the top: left foot, right foot
  const LX = 70, SP = 0.09, top = 14, LANE = 20, w = stepWin(mph, r ? t - r.at - RUN_LEAD : 0);
  p.box(16, top - 4, W - 70, top + 2 * LANE, mat('#2a2c34', 0.3, '#06060a'));
  for (let k = 0; k < 2; k++) p.box(20, top + k * LANE, W - 74, top + k * LANE + LANE - 4, mat(k ? '#16171c' : '#1a1c22', 0.12, '#000000'));
  p.rect(LX - w * SP, top - 2, LX + w * SP, top + 2 * LANE - 3, hex('#f2c230', 70));
  p.rect(LX, top - 3, LX, top + 2 * LANE - 2, C.goldHi);
  if (running) {
    const bs = beats(r.at, r.n + 16);
    for (let i = Math.max(0, r.n - 1); i < r.n + 16; i++) {
      const x = LX + (bs[i] - t) * SP, y = top + (i % 2) * LANE + (LANE - 4) / 2;
      if (x > W - 76 || x < 22) continue;
      const col = i < r.n ? '#4a4c54' : i % 2 ? '#3a8ad8' : '#e8c22a';
      p.ball(x, y + 1, 3, 5, mat(col, 0.3, '#0a0a0c'));
      p.ball(x - 1, y - 5, 2, 2, mat(col, 0.3, '#0a0a0c'));
    }
  }
  // the treadmill: the console up on its post at the front (left), the deck, the belt running, the rear roller
  const steel = mat('#3a3e48', 0.3, '#0a0a0c');
  const d0 = 40, d1 = W - 60, deckY = fy - 14;
  p.box(d0 - 22, deckY - 4, d0 + 4, fy - 1, mat('#2c3038', 0.3, '#06060a'));                 // the motor hood
  for (let x = d0 - 18; x < d0; x += 4) p.rect(x, deckY + 2, x, fy - 4, hex('#0c0e12'));
  p.box(d0 - 12, deckY - 62, d0 - 8, deckY - 4, steel);                                       // the post
  p.box(d0 - 26, deckY - 76, d0 + 8, deckY - 60, mat('#2c3038', 0.3, '#06060a'));           // the console
  p.rect(d0 - 22, deckY - 72, d0 + 4, deckY - 64, running ? hex('#0a2a3a') : hex('#0a1018'));
  p.box(d0 - 8, deckY - 44, d0 + 60, deckY - 42, mat('#c8d0da', 0.35, '#3a4048'));          // the handrail
  p.box(d0, deckY - 2, d1, deckY + 4, mat('#4a4e58', 0.3, '#0a0a0c'));                      // the deck's edge
  p.box(d0 + 2, deckY - 5, d1 - 2, deckY - 2, mat('#18191d', 0.15, '#000000'));             // the belt
  const off = running ? Math.floor((t * (0.02 + mph * 0.006)) % 8) : 0;
  for (let x = d0 + 4 + (8 - off); x < d1 - 3; x += 8) p.rect(x, deckY - 4, x, deckY - 3, hex('#2c2e36'));
  p.box(d0 + 2, deckY + 5, d1 - 2, fy - 3, mat('#2a2c32', 0.25, '#06060a'));
  p.rect(d0 + 4, deckY + 7, d1 - 4, deckY + 7, C.red);
  p.ball(d1 - 3, deckY + 1, 4, 4, mat('#9aa2ae', 0.3, '#1a1c22'));
  p.rect(d1 - 50, deckY - 5, d1 - 2, deckY - 3, hex('#e8402a', 60));
  // the runner: where they are on the belt, striding
  const pos = r ? Math.max(0, Math.min(1, r.p)) : 0.6;
  const rx = d0 + 42 + (1 - pos) * (d1 - d0 - 84);
  const ph = running ? ((t - r.at) / (60000 / (96 + 9 * mph))) * Math.PI : 0;             // a stride a beat
  // the runner, as themselves: their own sheet's walking frames, a full stride every two beats, a bob on each footfall
  const fyR = deckY - 4;
  const fr = running ? Math.floor((ph / (2 * Math.PI)) * 4) & 3 : 0;
  const rf = frameOf(who, 'walk_left', fr);
  p.oval(rx, fyR, 13, 2, hex('#000000', 110));
  if (rf) stand(p, rf, rx, fyR - (running ? Math.round(Math.abs(Math.sin(ph)) * 2) : 0));
  p.box(d0 - 8, deckY - 30, d0 + 52, deckY - 28, mat('#c8d0da', 0.35, '#3a4048'));          // the near handrail, in front
  p.box(d0 + 50, deckY - 30, d0 + 53, deckY - 3, mat('#c8d0da', 0.35, '#3a4048'));
  return (v) => {
    say(v, 'LEFT', 24, top + (LANE - 4) / 2, 6, '#e8c22a'); say(v, 'RIGHT', 24, top + LANE + (LANE - 4) / 2, 6, '#3a8ad8');
    say(v, `${mph.toFixed(1)}`, d0 - 9, deckY - 68, 7, '#6ad8ff', 'center', '');
    const miles = r ? (r.end ? r.end.miles : milesAt(t - r.at - RUN_LEAD)) : 0;
    say(v, `${miles.toFixed(3)} mi`, W - 36, top + 8, 8, '#ffffff', 'center');
    say(v, `${mph.toFixed(1)} mph`, W - 36, top + 22, 7, '#8ad0ff', 'center');
    const mid = Math.round(W / 2);
    if (r?.said && t - r.said.at < 700 && running) say(v, r.said.what.toUpperCase(), mid, top + 2 * LANE + 14, 9, r.said.what === 'perfect' || r.said.what === 'good' ? '#8affa0' : '#ff8a6a', 'center');
    if (running && t < r.at + RUN_LEAD) say(v, 'Get the rhythm…', mid, top + 2 * LANE + 14, 10, '#ffffff', 'center');
    if (r?.end) say(v, r.end.how === 'thrown' ? 'Off the back!' : 'Hopped off.', mid, top + 2 * LANE + 14, 13, r.end.how === 'thrown' ? '#ff8a6a' : '#ffe070', 'center');
    if (pos < 0.3 && running) say(v, 'Falling back!', d1 - 26, deckY - 14, 7, '#ff8a6a', 'center');
    if (!running) say(v, best ? `Your longest run: ${best.toFixed(2)} mi` : 'No run on the board yet', mid, top + 2 * LANE + (r?.end ? 30 : 14), 8, '#c8d0da', 'center');
  };
}
/** The picture for a canvas: as many of its dots as fit at a whole number of screen dots each, about 170 tall. */
let pix: Pix | null = null;
function paint(cv: HTMLCanvasElement, draw: (p: Pix) => (v: View) => void) {
  const rc = cv.getBoundingClientRect();
  if (!rc.width || !rc.height) return;
  const dpr = window.devicePixelRatio || 1, w = Math.round(rc.width * dpr), h = Math.round(rc.height * dpr);
  if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
  const k = Math.max(1, Math.floor(Math.min(h / 150, w / 250)));                         // (never cut off: the picture fits inside)
  const pw = Math.min(460, Math.floor(w / k)), ph = Math.floor(h / k);
  if (!pix || pix.w !== pw || pix.h !== ph) pix = new Pix(pw, ph);
  pix.clear(0xff000000);
  const words = draw(pix);
  pix.flush();
  const g = cv.getContext('2d');
  if (!g) return;
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.imageSmoothingEnabled = false;
  const ox = Math.round((w - pw * k) / 2), oy = Math.round((h - ph * k) / 2);
  if (ox > 0 || oy > 0) { g.fillStyle = '#16171c'; g.fillRect(0, 0, w, h); }
  g.drawImage(pix.cv, 0, 0, pw, ph, ox, oy, pw * k, ph * k);
  words({ g, k, ox, oy });
}


/** The big view, in the room's place (as the arcade's machines are). */
function full(title: string, body: ReactNode, buttons: ReactNode, foot: string, close: () => void, closeSay: string) {
  return createPortal(
    <div className="gr-overlay gym-full" onClick={(e) => e.stopPropagation()} onPointerDown={(e) => e.stopPropagation()}>
      <div className="gr-box">
        <header className="gr-tabs"><b className="mg-title">{title}</b><span />{buttons}
          <button type="button" onClick={(e) => { e.stopPropagation(); close(); }} title="Back to the gym (Esc)">{closeSay} (Esc)</button></header>
        <div className="gr-fill gym-fill">{body}</div>
        <p className="gym-foot">{foot}</p>
      </div>
    </div>, document.querySelector('.main-view') ?? document.body);
}

const typing = (e: KeyboardEvent) => { const el = e.target as HTMLElement | null; return !!el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.tagName === 'SELECT' || el.isContentEditable); };

export function Room({ mini, seated }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Gym | undefined;
  const me = useStore((s) => s.me);
  const presence = useStore((s) => s.presence);
  const [, setTick] = useState(0);
  const [weight, setWeight] = useState(135);
  const weightRef = useRef(weight);
  weightRef.current = weight;
  const [panel, setPanel] = useState<'' | 'board'>('');
  const [away, setAway] = useState('');
  const canvas = useRef<HTMLCanvasElement>(null);
  const t = now();

  useEffect(() => { if (st?.now && !skews.length) heardNow(st.now); }, [st]);
  // the room moves while anything is going; the clock's hands once a second otherwise
  const busy = !!(st?.bench || st?.bag || st?.run) || seated.some((s, n) => s && (n === BIKE.seat || n === ROWER.seat || n === PULL.seat));
  useEffect(() => {
    if (mini) return;
    let raf = 0, last = 0;
    const loop = (ms: number) => { raf = requestAnimationFrame(loop); if (ms - last > (busy || thuds.length || rattles.length ? 33 : 500)) { last = ms; setTick((n) => n + 1); } };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [mini, busy]);

  // which game, if any, I am at (arrived): its view opens in the room's place
  const mine = me?.id ?? '';
  const at = mini ? -1 : mySeat();
  const view = mini ? '' : at === BENCH.seat && atSeat(at) ? 'bench' : at === BENCH.spot && atSeat(at) && st?.bench && st.bench.by !== mine ? 'spot'
    : at === BAG.seat && atSeat(at) ? 'bag' : at === TREAD.seat && atSeat(at) ? 'run' : '';
  const shown = view && view !== away ? view : '';
  useEffect(() => { if (!view) setAway(''); }, [view]);
  // walked off mid-go: it is over
  useEffect(() => {
    if (mini || !me) return;
    const id = window.setInterval(() => {
      const g = gym(); if (!g) return;
      const s = mySeat();
      if (g.bench && g.bench.by === me.id && !g.bench.end && s !== BENCH.seat) send({ t: 'fit', id: ID, op: 'rack' });
      if (g.bag && g.bag.by === me.id && !g.bag.end && s !== BAG.seat) send({ t: 'fit', id: ID, op: 'bagoff' });
      if (g.run && g.run.by === me.id && !g.run.end && s !== TREAD.seat) send({ t: 'fit', id: ID, op: 'runoff' });
    }, 1500);
    return () => window.clearInterval(id);
  }, [mini, me?.id]);
  // thrown off the back: land behind the treadmill
  const thrownAt = st?.run?.by === mine && st.run.end?.how === 'thrown' ? st.run.end.at : 0;
  useEffect(() => {
    if (!thrownAt || mini) return;
    crash();
    const id = window.setTimeout(() => { if (mySeat() === TREAD.seat) send({ t: 'place', place: 'here', x: TREAD.off[0], y: TREAD.off[1] }); toast('Off the back of the treadmill!'); }, 650);
    return () => window.clearTimeout(id);
  }, [thrownAt, mini]);
  // pinned: a crash, once
  const pinned = st?.bench?.end?.how === 'pinned' ? st.bench.end.at : 0;
  useEffect(() => { if (pinned && pinned !== pinnedHeard) { pinnedHeard = pinned; crash(); } }, [pinned]);

  // the keys of the view that is open
  useEffect(() => {
    if (!shown && panel !== 'board') return;
    const down = (e: KeyboardEvent) => {
      if (typing(e) || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); if (panel) setPanel(''); else leave(); return; }
      if (e.repeat) return;
      const g = gym();
      if (shown === 'bench') {
        if (e.code === 'Space') { e.preventDefault(); act('bench'); }
        else if (e.key === 'r' || e.key === 'R') { e.preventDefault(); send({ t: 'fit', id: ID, op: 'rack' }); }
        else if (e.key === 'ArrowUp' || e.key === '+' || e.key === '=') setWeight((w) => Math.min(capNow(), w + W_STEP));
        else if (e.key === 'ArrowDown' || e.key === '-') setWeight((w) => Math.max(W_MIN, w - W_STEP));
      } else if (shown === 'spot') {
        if (e.code === 'Space') { e.preventDefault(); send({ t: 'fit', id: ID, op: 'spot', at: now() }); }
      } else if (shown === 'bag') {
        const k = ['1', '2', '3', '4'].indexOf(e.key);
        if (k >= 0) { e.preventDefault(); punch(k); }
        else if (e.code === 'Space' && (!g?.bag || g.bag.end)) { e.preventDefault(); send({ t: 'fit', id: ID, op: 'bag' }); }
      } else if (shown === 'run') {
        if (e.key === 'ArrowLeft' || e.key === 'f' || e.key === 'F') { e.preventDefault(); step(0); }
        else if (e.key === 'ArrowRight' || e.key === 'j' || e.key === 'J') { e.preventDefault(); step(1); }
        else if (e.code === 'Space' && (!g?.run || g.run.end)) { e.preventDefault(); send({ t: 'fit', id: ID, op: 'run' }); }
      }
    };
    document.addEventListener('keydown', down, true);
    return () => document.removeEventListener('keydown', down, true);
  }, [shown, panel]);  // eslint-disable-line react-hooks/exhaustive-deps
  function leave() {
    const n = mySeat();
    if (n === BENCH.seat) send({ t: 'fit', id: ID, op: 'rack' });
    if (n === BAG.seat) send({ t: 'fit', id: ID, op: 'bagoff' });
    if (n === TREAD.seat) send({ t: 'fit', id: ID, op: 'runoff' });
    setAway(shown);
    if (n >= 0) stepOff(n);
  }
  function act(what: 'bench') {
    const s = gym()?.bench;
    if (what === 'bench') {
      if (!s || s.end || s.by !== mine) { if (!s || s.end) send({ t: 'fit', id: ID, op: 'bench', weight: weightRef.current }); return; }
      if (now() >= s.rep.s) send({ t: 'fit', id: ID, op: 'press', at: now() });
    }
  }
  /** The most I may load just now (gym-logic benchCap: 25 over my best). */
  function capNow() { const g = gym(); return benchCap(g?.boards.bench[myId()]?.e1rm ?? 0); }
  const punch = (k: number) => send({ t: 'fit', id: ID, op: 'punch', k, at: now() });
  const step = (f: number) => { send({ t: 'fit', id: ID, op: 'step', f, at: now() }); beep(f ? 660 : 880); };

  // draw the open close-up
  useEffect(() => {
    if (!shown) return;
    let raf = 0;
    const loop = () => {
      raf = requestAnimationFrame(loop);
      const cv = canvas.current, g = gym();
      if (!cv) return;
      const t2 = now(), me = myId();
      const last = thuds.length && gym()?.bag?.by === me ? thuds[thuds.length - 1] : null;
      if (shown === 'bench') paint(cv, (p) => drawBench(p, g?.bench ?? null, weightRef.current, t2, me));
      else if (shown === 'spot') paint(cv, (p) => drawBench(p, g?.bench ?? null, weightRef.current, t2, g?.bench?.by ?? ''));
      else if (shown === 'bag') paint(cv, (p) => drawBag(p, g?.bag ?? null, t2, bagSwing(performance.now()), me, last ? { k: last.k, at: last.at } : null, g?.boards.bag[me]?.len ?? 0));
      else if (shown === 'run') paint(cv, (p) => drawRun(p, g?.run ?? null, t2, me, g?.boards.run[me]?.best ?? 0));
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [shown, weight]);

  const g = st;
  const s = g?.bench ?? null;
  // ── the bar on the rack: far plates, the bar, near plates ──
  const B = BENCH.bar;
  const depth = s ? barAt(s, t) : 0;
  const lifting = s && !s.end && !(t < s.rep.s && s.reps === 0 && !s.fail);
  const h = lifting ? B.lock + (B.chest - B.lock) * depth : B.rack;
  const plates = platesOf(s && !s.end ? s.weight : 135);
  const shakeOn = s && !s.end && (s.row > 0 || (s.fail && s.fail.saved == null));
  const sx = shakeOn ? (Math.floor(performance.now() / 50) % 3) - 1 : 0;
  // the bar runs from its far end down to its near end, a little aslant (so it reads as a barbell); plates nearly edge on
  const F = [B.x - 6 + sx, Math.round(B.far - h)], N = [B.x + 6 + sx, Math.round(B.near - h)];
  const along = (u: number) => [Math.round(F[0] + (N[0] - F[0]) * u), Math.round(F[1] + (N[1] - F[1]) * u)];
  const plateEls: ReactNode[] = [];
  const PL = [45, 35, 25, 10, 5];
  plates.forEach((lb, k) => {
    const cell = PL.indexOf(lb);
    for (const end of ['far', 'near'] as const) {
      const [px, py] = along(end === 'far' ? 0.15 - 0.045 * k : 0.85 + 0.045 * k);
      plateEls.push(<i key={`${end}${k}`} className="gym-plate" style={{ left: px - 6, top: py - 12, backgroundPosition: `${-12 * cell}px 0`, zIndex: end === 'far' ? B.far : B.near }} />);
    }
  });
  // ── hands holding on: the pull-up bar and the rower's handle (the bench's arms are in its close-up: in the room the
  //    rack's front hides them) ──
  const holds: ReactNode[] = [];
  if (!mini) for (const [id, p] of Object.entries(presence)) {
    if (!p || p.floor !== ID || p.place !== 'here') continue;
    const n = seatOf(id), at = drawn.get(id), q = SEATS[n];
    if (!at || !q || Math.abs(at.x - q.x) > 9 || Math.abs(at.y - q.y) > 2) continue;
    const px = Math.round(at.x), py = Math.round(at.y);
    if (n === PULL.seat) {                                  // both arms straight up to the bar, the fists round it
      const { len, sh } = pullAt(id, at.y);
      for (const [k, x] of [['l', px + 23 - sh.hx], ['r', px - 24 + sh.hx]] as const) holds.push(<Arm key={`p${id}${k}`} k={`p${id}${k}`} x={x} y0={PULL.bar} y1={PULL.bar + len} uid={id} z={py + 1} />);
    } else if (n === ROWER.seat) {                          // the handle in the hands, its chain back to the flywheel
      const hx = px + ROW_HAND[0], hy = py + ROW_HAND[1], dx = ROW_FLY[0] - hx - 2, dy = ROW_FLY[1] - hy;
      holds.push(<i key={`rc${id}`} className="gym-chain" style={{ left: hx + 2, top: hy, width: Math.hypot(dx, dy), transform: `rotate(${Math.atan2(dy, dx)}rad)`, zIndex: py + 1 }} />);
      holds.push(<i key={`rh${id}`} className="gym-arm" style={{ left: hx, top: hy - 2, width: 2, height: 4, background: '#1c1c22', zIndex: py + 2 }} />);
    }
  }
  // ── the bag: swinging with the punches ──
  const swing = bagSwing(performance.now());
  // ── sweat on whoever is working out, puffs of chalk ──
  const sweaty: string[] = [];
  for (const [id, p] of Object.entries(presence)) {
    if (!p || p.floor !== ID || p.place !== 'here') continue;
    const n = seatOf(id);
    if ((n === BENCH.seat && going('bench', id)) || (n === BAG.seat && going('bag', id)) || (n === TREAD.seat && going('run', id)) || WORKOUT.has(n)) sweaty.push(id);
  }
  const top3 = g ? [topBench(g.boards)[0], topBag(g.boards)[0], topRun(g.boards)[0]] as const : [undefined, undefined, undefined] as const;
  const run = g?.run ?? null;
  const running = !!run && !run.end && t > run.at;
  const mph = run && !run.end ? paceAt(t - run.at - RUN_LEAD) : 0;
  const clock = new Date();
  const secA = (clock.getSeconds() + clock.getMilliseconds() / 1000) * 6, minA = (clock.getMinutes() + clock.getSeconds() / 60) * 6, hourA = ((clock.getHours() % 12) + clock.getMinutes() / 60) * 30;
  const rat = rattles[rattles.length - 1];
  const rattling = rat && performance.now() - rat.at < 700;
  const busyBench = s && !s.end && s.by !== mine ? s.by : '';

  return (
    <>
      {/* the fan, the clock */}
      <i className={`gym-fan${g?.fan === false ? ' off' : ''}`} style={{ left: T.fan[0] - T.fan[2], top: T.fan[1] - T.fan[2], width: T.fan[2] * 2 + 1, height: T.fan[2] * 2 + 1, zIndex: 1 }} />
      <i className="gym-hand hour" style={{ left: T.clock[0], top: T.clock[1] - 5, height: 5, transform: `rotate(${hourA}deg)`, zIndex: 2 }} />
      <i className="gym-hand sec" style={{ left: T.clock[0], top: T.clock[1] - 9, height: 9, transform: `rotate(${secA}deg)`, zIndex: 2 }} />
      <i className="gym-hand min" style={{ left: T.clock[0], top: T.clock[1] - 8, height: 8, transform: `rotate(${minA}deg)`, zIndex: 2 }} />
      {/* the house records on the whiteboard, in marker */}
      <div className="gym-board" style={{ ...box(T.board), zIndex: 2 }}>
        {top3.map((r, k) => (
          <span key={k}>
            {r ? <><b>{k === 0 ? (r[1] as { e1rm: number }).e1rm : k === 1 ? (r[1] as { len: number }).len : (r[1] as { best: number }).best.toFixed(2)}</b><em>{(r[1] as { name: string }).name.split(/\s+/)[0].slice(0, 7)}</em></> : <em>—</em>}
          </span>
        ))}
      </div>
      {/* the bar, and hands holding on to it and the rest */}
      {plateEls}
      {holds}
      <i className="gym-bar" style={{ left: F[0] - 1, top: F[1], zIndex: BENCH.lifter[1] + 1 }} />
      {/* the heavy bag and the speed bag */}
      <i className="gym-bag" style={{ left: BAG.hang[0] - BAG.size[0] / 2, top: BAG.hang[1], width: BAG.size[0], height: BAG.size[1], transform: `rotate(${swing.toFixed(2)}deg)`, zIndex: SEATS[BAG.seat].y - 1 }} />
      <i className={`gym-speedbag${rattling ? ' on' : ''}`} style={{ left: SPEED.at[0] - SPEED.size[0] / 2, top: SPEED.at[1], width: SPEED.size[0], height: SPEED.size[1], zIndex: 3 }} />
      {g?.bag && !g.bag.end && called && performance.now() - called.at < 2200 && <b className="gym-call" style={{ left: BAG.hang[0], top: BAG.hang[1] - 14, zIndex: 3500 }}>{called.text}</b>}
      {/* the treadmill: its belt running, its screen */}
      <i className={`gym-belt${running ? ' on' : ''}`} style={{ ...box(TREAD.belt), zIndex: 2, '--ms': `${Math.round(Math.max(90, 520 - 30 * mph))}ms` } as CSSProperties} />
      <b className="gym-screen" style={{ ...box(TREAD.screen), zIndex: 3 }}>{run && !run.end ? `${mph.toFixed(1)}  ${milesAt(t - run.at - RUN_LEAD).toFixed(2)}` : run?.end ? `${run.end.miles.toFixed(2)} MI` : 'READY'}</b>
      {/* sweat, chalk */}
      {!mini && sweaty.map((id) => { const p = drawn.get(id); return p ? <i key={id} className="gym-sweat" style={{ left: Math.round(p.x) - 10, top: Math.round(p.y) - 38 + (seatOf(id) === BENCH.seat ? 22 : 0), zIndex: Math.round(p.y) + 2 }} /> : null; })}
      {!mini && puffs.filter((q) => performance.now() - q.at < 1100).map((q, k) => { const p = drawn.get(q.by); return p ? <i key={`${q.at}${k}`} className="gym-puff" style={{ left: Math.round(p.x) - 10, top: Math.round(p.y) - 30, zIndex: Math.round(p.y) + 3 }} /> : null; })}
      {/* what a click on does */}
      {!mini && <>
        <i className="gym-hot" title={busyBench ? `${first(busyBench)} is on the bench: stand at its head to spot` : 'The bench press: lie down under the bar'} style={{ ...box(BENCH.box), zIndex: 2990 }}
          onClick={(e) => { e.stopPropagation(); if (busyBench) { toast(`${first(busyBench)} is on the bench. Stand at its head to spot.`); goSeat(BENCH.spot); } else goSeat(BENCH.seat); }} />
        <i className="gym-hot" title="Stand at the head of the bench to spot" style={{ ...box(BENCH.spotBox), zIndex: 2991 }} onClick={(e) => { e.stopPropagation(); goSeat(BENCH.spot); }} />
        <i className="gym-hot" title={g?.bag && !g.bag.end && g.bag.by !== mine ? `${first(g.bag.by)} is on the bag` : 'The heavy bag: step up to it'} style={{ ...box(BAG.box), zIndex: 2990 }}
          onClick={(e) => { e.stopPropagation(); if (g?.bag && !g.bag.end && g.bag.by !== mine) toast(`${first(g.bag.by)} is on the bag. Wait your turn.`); else goSeat(BAG.seat); }} />
        <i className="gym-hot" title="Hit the speed bag" style={{ ...box(SPEED.box), zIndex: 2991 }} onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'speed' }); }} />
        <i className="gym-hot" title={g?.run && !g.run.end && g.run.by !== mine ? `${first(g.run.by)} is on the treadmill` : 'The treadmill: step on'} style={{ ...box(TREAD.box), zIndex: 2990 }}
          onClick={(e) => { e.stopPropagation(); if (g?.run && !g.run.end && g.run.by !== mine) toast(`${first(g.run.by)} is on the treadmill. Wait your turn.`); else goSeat(TREAD.seat); }} />
        <i className="gym-hot" title="Step on the scale" style={{ ...box(T.scale), zIndex: 2991 }} onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'scale' }); }} />
        <i className="gym-hot" title="Chalk your hands" style={{ ...box(T.chalk), zIndex: 2991 }} onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'chalk' }); }} />
        <i className="gym-hot" title="The records board" style={{ ...box(T.boardHit), zIndex: 3 }} onClick={(e) => { e.stopPropagation(); setPanel('board'); }} />
        <i className="gym-hot" title={g?.fan === false ? 'Switch the fan on' : 'Switch the fan off'} style={{ left: T.fan[0] - T.fan[2], top: T.fan[1] - T.fan[2], width: T.fan[2] * 2, height: T.fan[2] * 2, zIndex: 3 }} onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'fan' }); }} />
        <i className="gym-hot" title={radioSays('The boombox')} style={{ ...box(T.radio), zIndex: 3 }} onClick={(e) => { e.stopPropagation(); clickRadio(T.radio[0] + T.radio[2] + 2, T.radio[1] - 10, 'The boombox'); }} />
      </>}
      {/* the game I am at, in the room's place */}
      {shown && (() => {
        const tN = now();
        if (shown === 'bench' || shown === 'spot') {
          const mineSet = s && s.by === mine ? s : null;
          const idle = !mineSet || mineSet.end;
          const spotting = shown === 'spot';
          const canSpot = spotting && s && !s.end && s.fail && s.fail.saved == null && !s.saved;
          const cap = benchCap(g?.boards.bench[mine]?.e1rm ?? 0);
          if (weight > cap) window.setTimeout(() => setWeight(cap), 0);
          return full(spotting ? `Spotting ${s ? first(s.by) : ''}` : 'The bench press', (
            <canvas ref={canvas} className="gym-canvas" onPointerDown={(e) => { e.preventDefault(); if (spotting) send({ t: 'fit', id: ID, op: 'spot', at: now() }); else if (!idle) act('bench'); }} />
          ), <>
            {!spotting && idle && <>
              <button type="button" onClick={() => setWeight((w) => Math.max(W_MIN, w - W_STEP))} title="Lighter (Down)">−10</button>
              <b className="gym-weight">{weight} lb</b>
              <button type="button" disabled={weight >= cap} onClick={() => setWeight((w) => Math.min(cap, w + W_STEP))} title={weight >= cap ? `Your most for now: ${cap} lb (25 over your best)` : 'Heavier (Up)'}>+10</button>
              <span className="gym-plates">{[95, 135, 185, 225, 315, 405].filter((w) => w <= cap).map((w) => <button key={w} type="button" className={w === weight ? 'on' : ''} onClick={() => setWeight(w)}>{w}</button>)}</span>
              <button type="button" className="primary" onClick={() => act('bench')}>{mineSet ? 'Again' : 'Lift'} (Space)</button>
            </>}
            {!spotting && !idle && <button type="button" onClick={() => send({ t: 'fit', id: ID, op: 'rack' })}>Rack it (R)</button>}
            {spotting && <button type="button" className={canSpot ? 'primary gym-spotbtn' : ''} disabled={!canSpot} onClick={() => send({ t: 'fit', id: ID, op: 'spot', at: now() })}>SPOT! (Space)</button>}
          </>, spotting ? 'Watch the bar. If it comes down on them, hit SPOT before it lands: one save a set.'
            : idle ? `Pick a weight and lift (work up to it: ${cap} lb is your most for now). Each rep: click (or Space) as the marker meets the CHEST line, then again at LOCKOUT. The gold is how much room you have; it narrows as you tire and as the bar gets heavier.`
              : (tN < (s?.rep.s ?? 0) ? 'Lift off…' : 'Click or Space at the chest, and at lockout. R racks the bar.'),
          leave, 'Get up');
        }
        if (shown === 'bag') {
          const bg = g?.bag ?? null, mineGo = bg && bg.by === mine ? bg : null;
          return full('The heavy bag', (
            <canvas ref={canvas} className="gym-canvas" />
          ), <>
            {(!mineGo || mineGo.end) && <button type="button" className="primary" onClick={() => send({ t: 'fit', id: ID, op: 'bag' })}>{mineGo ? 'Again' : 'Start'} (Space)</button>}
            {mineGo && !mineGo.end && PUNCHES.map((p, k) => <button key={p} type="button" className="gym-punch" onPointerDown={(e) => { e.preventDefault(); punch(k); }}>{k + 1} {p}</button>)}
          </>, 'Land each punch as it reaches the line: 1 jab, 2 cross, 3 hook, 4 uppercut (the keys or the buttons). One punch longer each round.', leave, 'Step away');
        }
        const rn = g?.run ?? null, mineRun = rn && rn.by === mine ? rn : null;
        return full('The treadmill', (
          <canvas ref={canvas} className="gym-canvas" />
        ), <>
          {(!mineRun || mineRun.end) && <button type="button" className="primary" onClick={() => send({ t: 'fit', id: ID, op: 'run' })}>{mineRun ? 'Again' : 'Start the belt'} (Space)</button>}
          {mineRun && !mineRun.end && <>
            <button type="button" className="gym-punch" onPointerDown={(e) => { e.preventDefault(); step(0); }}>Left (←)</button>
            <button type="button" className="gym-punch" onPointerDown={(e) => { e.preventDefault(); step(1); }}>Right (→)</button>
            <button type="button" onClick={() => send({ t: 'fit', id: ID, op: 'runoff' })}>Hop off</button>
          </>}
        </>, `Left, right, left, right as each footprint reaches the line (the arrow keys, F and J, or the buttons). The pace creeps up to ${PACE_MAX} mph; miss the beat and you drift back off the belt.`, leave, 'Step off');
      })()}
      {!mini && panel === 'board' && full('Personal records', (
        <div className="gym-records">
          {([['Bench press', 'about … for one', g ? topBench(g.boards).map(([, r]) => [r.name, `${r.e1rm}`, `${r.weight} x ${r.reps}`]) : []],
            ['Heavy bag', 'longest combination', g ? topBag(g.boards).map(([, r]) => [r.name, `${r.len}`, 'punches']) : []],
            ['Treadmill', 'longest run, miles', g ? topRun(g.boards).map(([, r]) => [r.name, r.best.toFixed(2), `${r.miles.toFixed(1)} all told`]) : []]] as [string, string, string[][]][]).map(([head, sub, rows]) => (
            <section key={head}><h3>{head}</h3><small>{sub}</small>
              <ol>{rows.length ? rows.slice(0, 10).map(([n, v, x], k) => <li key={k}><span>{n}</span><b>{v}</b><em>{x}</em></li>) : <li><em>Nobody yet.</em></li>}</ol>
            </section>))}
        </div>
      ), null, 'The house records are written up on the whiteboard.', () => setPanel(''), 'Back')}
    </>
  );
}

/** How far the bag swings just now (degrees, its foot to the left for a hit from the right): each hit's swing dying away. */
function bagSwing(pn: number) {
  let a = 0;
  for (const h of thuds) {
    const e = pn - h.at;
    if (e < 0 || e > 4000) continue;
    a += (4 + 6 * h.p) * Math.exp(-e / 1100) * Math.sin(e / 190);
  }
  return Math.max(-16, Math.min(16, a));
}
