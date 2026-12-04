// The beach (scripts/basement/beach.py draws it; server/basement/beach.ts keeps the castle, the bonfire, the volleyball
// match; the numbers and rules both need are in ./beach-logic.ts).
//
// Drawn here, over the picture: the sea's surf running up the wet sand and drawing back (the sand left dark behind it),
// small waves further out, the sun's glints by day, the gold on the water at sunset and the moon's path on it at night,
// and the tide coming up through its hour; gulls crossing now and then; the bonfire (lit by a click, burning a good
// while); the tiki torches and lamps after dark; the sandcastle (kick it over: it comes back), the volleyball records
// on its driftwood sign; the volleyball in the air with its shadow on the sand and a ring round the shadow that turns
// gold at the moment to touch it, the score over the court and the calls; a ring of ripples
// round anybody in the water; and the night over it all, with holes of light round the fire, the torches and the lamps.
//
// The water: walk into the shallows and the sea covers your legs, further out only head and shoulders show (body()).
//
// Volleyball, as the tennis court plays: click a side of the court to walk on and take it (one or two a side). On court
// this page runs me (W A S D, or a click on my half) and the room draws me, as everybody, with their own character
// (steer(), pose()). A click on the other side touches the ball over, aimed there (Space: at the pointer); with a partner,
// a click on my own side while the ball is in reach sets it up for them. Serving, a click on the other side serves
// there. Esc (or Leave court) walks me off.
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, MouseEvent as ReactMouseEvent, PointerEvent as ReactPointerEvent } from 'react';
import { hooks, send, toast, useStore } from '../store';
import { drawn } from './index';
import type { FitBody, FitLayout, FitPose, FitProps } from './index';
import { daylight } from './outside.tsx';
import { kit } from './yardkit.tsx';
import {
  ballAt, bumpable, burning, castleStage, clampTo, COURT, depthAt, eastern, EMBER_MS, HAND, half, ID, KICKABLE,
  REACH, RUN, serveSpot, SHORE, sideOf, SPOTS, STAGES, SWEET, TIDE_UP, TO, waterBody,
} from './beach-logic';
import type { Beach } from './beach-logic';
import { LAYOUT } from './beach.gen';
import './beach.css';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats as FitLayout['seats'];
const [CW, CH] = T.sheets.castle as number[];
const [FW, FH] = T.sheets.fire as number[];
const [PW, PH] = T.sheets.wood as number[];
const [BALL, BALL_N] = T.sheets.ball as number[];
const [GW, GH, GN] = T.sheets.gull as number[];
const MOON_X = T.sea.moon as number;
const [CX, CY] = T.castle.foot as number[];
const LIFT = T.lift as number;
const LOUNGE = new Set<number>(T.loungers as number[]);
const SEA_H = 160;                       // the rows of the picture the sea's canvas covers (down past the top of the tide's run)
const DUSK_OVER = 3;
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const myId = () => useStore.getState().me?.id ?? '';
const nameOf = (id: string) => useStore.getState().users[id]?.name ?? 'Somebody';
const beach = () => useStore.getState().fits[ID] as Beach | undefined;
const PREVIEW = new URLSearchParams(location.search);

// ── the server's clock: how far mine is ahead of it (the least of the last few readings: each is late, never early) ──
let skew = 0;
const skews: { v: number; at: number }[] = [];
function heardNow(n: number) {
  const t = Date.now();
  skews.push({ v: t - n, at: t });
  while (skews.length > 24 || (skews.length > 3 && t - skews[0].at > 120_000)) skews.shift();
  skew = Math.min(...skews.map((s) => s.v));
}
const now = () => Date.now() - skew;

// what the server says only to me, and what everybody should hear about
let flashText = '', flashAt = 0;
const flash = (s: string) => { flashText = s; flashAt = performance.now(); };
let landed: { x: number; y: number; at: number } | null = null;
let bumped: { by: string; q: number; at: number } | null = null;
const seen = { kick: -1, whistle: 0 };
hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.state?.now) heardNow(Number(d.state.now));
  switch (d.op) {
    case 'note': if (d.text) toast(String(d.text)); break;
    case 'miss': flash(({ early: 'Too early: let it come down', late: 'Too late!', far: 'Get under it!', side: 'It is coming down on the other side', twice: 'Not twice in a row: your partner has it' } as Record<string, string>)[String(d.why)] ?? 'Missed'); break;
    case 'pos': {
      if (d.by === myId()) break;
      const q = remote.get(String(d.by)) ?? [];
      q.push({ t: Number(d.at), x: Number(d.x), y: Number(d.y) });
      if (q.length > 16) q.shift();
      remote.set(String(d.by), q);
      break;
    }
    case 'bump': bumped = { by: String(d.by), q: Number(d.q), at: performance.now() }; swings.set(String(d.by), now()); if (d.by !== myId()) pock(Number(d.q)); break;
    case 'land': landed = { x: Number(d.x), y: Number(d.y), at: performance.now() }; thud(); break;
  }
  const s = d.state as Beach | undefined;
  if (!s) return;
  if (s.castle.down !== seen.kick) {
    if (seen.kick >= 0 && s.castle.down && now() - s.castle.down < 4000) { toast(`${s.castle.by === myId() ? 'You' : nameOf(s.castle.by)} kicked the sandcastle over!`); crunch(); }
    seen.kick = s.castle.down;
  }
  if (s.whistle && s.whistle.at !== seen.whistle) {
    if (now() - s.whistle.at < 3000) { whistleSound(); }
    seen.whistle = s.whistle.at;
  }
});

// ── sounds ──
function snd() { return kit(ID, true); }
function pock(q: number) { const k = snd(); if (!k) return; k.tone(k.now, 420 + 200 * q, 220, 0.09, 0.22, 'sine'); k.burst(k.now, 0.05, 'lowpass', 1200, 0.35); }
function thud() { const k = snd(); if (!k) return; k.burst(k.now, 0.12, 'lowpass', 500, 0.4); }
function crunch() { const k = snd(); if (!k) return; for (let i = 0; i < 4; i++) k.burst(k.now + i * 0.06, 0.09, 'lowpass', 900 - i * 120, 0.4); }
function crackle() { const k = snd(); if (!k) return; for (let i = 0; i < 6; i++) k.burst(k.now + i * 0.05 + Math.random() * 0.03, 0.03, 'highpass', 2400, 0.25); }
function whistleSound() {
  const k = snd(); if (!k) return;
  for (let i = 0; i < 12; i++) k.tone(k.now + i * 0.035, 2950 + (i % 2) * 140, 2900 + (i % 2) * 140, 0.05, 0.05, 'sine');
}

// ── walking somewhere and then doing something when there ──
let pending: { x: number; y: number; d: number; run: () => void; until: number } | null = null;
const at = () => drawn.get(myId());
function walkThen(x: number, y: number, d: number, run: () => void) {
  const p = at();
  if (p && Math.hypot(p.x - x, p.y - y) <= d) { pending = null; run(); return; }
  pending = { x, y, d, run, until: performance.now() + 40_000 };
  send({ t: 'place', place: 'here', x: Math.round(x), y: Math.round(y) });
}
const here = () => { const p = at(); return p ? { x: Math.round(p.x * 10) / 10, y: Math.round(p.y * 10) / 10 } : {}; };

// ── the volleyball court: me on it, everybody else on it, a touch ──
const me = {
  side: -1 as -1 | 0 | 1, x: 0, y: 0, keys: { up: false, down: false, left: false, right: false }, to: null as null | { x: number; y: number },
  sent: 0, sentX: -1, sentY: -1, moving: false, aim: null as null | { x: number; y: number }, serveKey: '',
};
if (import.meta.env.DEV) (window as unknown as { beachMe: typeof me }).beachMe = me;     // (for trying it out from the console)
/** Everybody else on court: where their pages said they were, by the server's clock. */
const remote = new Map<string, { t: number; x: number; y: number }[]>();
/** Touches to draw: by whom, when (server ms). */
const swings = new Map<string, number>();
const SEND_MS = 125;                     // (eight a second: the server takes at most 120 messages a person in ten seconds)
const round1 = (v: number) => Math.round(v * 10) / 10;
const sideOfMe = (st: Beach | undefined, uid: string) => (st ? (st.vb.sides[0].includes(uid) ? 0 : st.vb.sides[1].includes(uid) ? 1 : -1) : -1);
/** Where somebody on court is drawn just now (their feet). */
function whereIs(uid: string): { x: number; y: number } | null {
  const st = beach();
  if (!st) return null;
  if (uid === myId() && me.side >= 0) return { x: me.x, y: me.y };
  const e = sideOfMe(st, uid);
  if (e < 0) return null;
  const s = remote.get(uid);
  if (!s || !s.length) return drawn.get(uid) ?? SPOTS[e][0];
  const at = now() - 120;
  if (at <= s[0].t) return s[0];
  for (let i = s.length - 1; i > 0; i--) {
    if (s[i - 1].t <= at) {
      const a = s[i - 1], b = s[i];
      if (at >= b.t) return b;
      const u = (at - a.t) / Math.max(1, b.t - a.t);
      return { x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u };
    }
  }
  return s[s.length - 1];
}
/** The ball to draw: the server's, or in the server's hands, bounced, before the serve. */
function ballNow(st: Beach, t: number) {
  const m = st.vb.match;
  if (m && m.phase === 'serve') {
    const p = whereIs(m.srv), e = sideOfMe(st, m.srv);
    if (p && e >= 0) return { x: p.x + 6, y: p.y + (e === 0 ? 2 : -2), h: 6 + Math.abs(Math.sin(t / 380)) * 12, u: 1 };
  }
  return ballAt(st.ball, t);
}
/** A touch (or the serve), aimed at (ax, ay). */
function touch(ax: number, ay: number) {
  const st = beach(), id = myId();
  if (!st || me.side < 0) return;
  const m = st.vb.match, t = now();
  if (!m) { flash('Waiting for somebody on the other side'); return; }
  if (m.phase === 'serve') {
    if (m.srv !== id) return;
    pock(1);
    swings.set(id, t);
    send({ t: 'fit', id: ID, op: 'serve', at: Math.round(t), ax: Math.round(ax), ay: Math.round(ay) });
    return;
  }
  if (m.phase !== 'rally') return;
  const sw = swings.get(id);
  if (sw && t - sw < 400) return;
  swings.set(id, t);
  const b = st.ball;
  if (b.st === 'air' && !b.net) {
    const q = ballAt(b, t);
    if (b.side !== me.side) flash('It is coming down on the other side');
    else if (Math.hypot(me.x - q.x, (me.y - q.y) * 1.25) > REACH) flash('Get under it!');
    else if (!bumpable(q)) flash('Too early: let it come down');
    else pock(1);
  }
  send({ t: 'fit', id: ID, op: 'hit', at: Math.round(t), ax: Math.round(ax), ay: Math.round(ay) });
}
/** Whether the ball is coming down on my side, in my reach, mine to set for my partner. */
function canSet(st: Beach): boolean {
  const m = st.vb.match, b = st.ball, id = myId();
  if (!m || m.phase !== 'rally' || b.st !== 'air' || b.net || b.side !== me.side || me.side < 0 || st.vb.sides[me.side].length < 2 || m.touches > 0) return false;
  const q = ballAt(b, now());
  return Math.hypot(me.x - q.x, (me.y - q.y) * 1.25) <= REACH + 6 && q.u > 0.3 && m.last !== id;
}
function leaveCourt() {
  send({ t: 'fit', id: ID, op: 'leave' });
  if (me.side >= 0) {
    const x = Math.round(me.x), y = Math.round(me.side === 0 ? COURT.y0 - 14 : COURT.y1 + 14);
    me.side = -1;
    window.setTimeout(() => send({ t: 'place', place: 'here', x, y }), 80);
  }
}
const KEYS: Record<string, keyof typeof me.keys> = { w: 'up', arrowup: 'up', s: 'down', arrowdown: 'down', a: 'left', arrowleft: 'left', d: 'right', arrowright: 'right' };
function keyDir() {
  const k = me.keys, x = (k.right ? 1 : 0) - (k.left ? 1 : 0), y = (k.down ? 1 : 0) - (k.up ? 1 : 0);
  if (!x && !y) return null;
  const d = Math.hypot(x, y);
  return { x: x / d, y: y / d };
}

/** Whoever is on court is where their page says (mine: where I am running). */
export function steer(uid: string) {
  if (uid === myId()) return me.side >= 0 ? { x: me.x, y: me.y, moving: me.moving } : null;
  const st = beach();
  const p = st && sideOfMe(st, uid) >= 0 ? whereIs(uid) : null;
  return p ? { x: p.x, y: p.y } : null;
}
const lastSeen = new Map<string, { x: number; y: number; dir: string; at: number }>();
/** On court: arms up for a touch, running the way they go, or ready, facing the net. */
export function pose(uid: string): FitPose | null {
  const st = beach();
  const e = sideOfMe(st, uid);
  if (e < 0 || (uid === myId() && me.side < 0)) return null;
  const sw = swings.get(uid), t = now();
  if (sw && t - sw >= 0 && t - sw < 380) return { row: 'cheer', first: t - sw < 140 ? 0 : 1, frames: 1, ms: 1000 };
  const p = whereIs(uid);
  if (!p) return null;
  const was = lastSeen.get(uid), pn = performance.now();
  let dir = was?.dir ?? '';
  let moving = uid === myId() ? me.moving : false;
  if (was && uid !== myId()) {
    const dx = p.x - was.x, dy = p.y - was.y;
    if (Math.hypot(dx, dy) > 0.3) { moving = true; dir = Math.abs(dx) > Math.abs(dy) ? (dx < 0 ? 'walk_left' : 'walk_right') : dy < 0 ? 'walk_up' : 'walk_down'; }
    else moving = pn - was.at < 120 && !!was.dir;
  }
  if (uid === myId() && me.moving) {
    const v = keyDir();
    const dx = v ? v.x : me.to ? me.to.x - me.x : 0, dy = v ? v.y : me.to ? me.to.y - me.y : 0;
    dir = Math.abs(dx) > Math.abs(dy) ? (dx < 0 ? 'walk_left' : 'walk_right') : dy < 0 ? 'walk_up' : 'walk_down';
  }
  if (!was || Math.hypot(p.x - was.x, p.y - was.y) > 0.3) lastSeen.set(uid, { x: p.x, y: p.y, dir: moving ? dir : '', at: pn });
  if (moving && dir) return { row: dir as FitPose['row'], first: 0, frames: 4, ms: 75 };
  return e === 0 ? { row: 'idle', first: 0, frames: 2, ms: 600 } : { row: 'walk_up', first: 0, frames: 1, ms: 1000 };
}

// ── how the room draws people here: in the water, and lying out on a lounger ──
/** The tide's rise just now, in dots (from the server's last word). */
const tideUp = () => (beach()?.tide ?? 0) * TIDE_UP;
export function body(uid: string, key: string, x: number, y: number): FitBody | null {
  const m = /^b(\d+)$/.exec(key), n = m ? Number(m[1]) : -1;
  const q = n >= 0 ? SEATS[n] : undefined;
  if (q && Math.abs(x - q.x) < 1 && Math.abs(y - q.y) < 1) return LOUNGE.has(n) ? { dy: LIFT } : null;     // (sat: up out of the tide)
  const d = depthAt(x, y, tideUp());
  if (d <= 0) return null;
  return waterBody(d);
}

/** What pointing at a seat says. */
const SAYS: Record<number, string> = {};
for (const n of T.pierBench as number[]) SAYS[n] = 'Sit on the bench at the end of the pier';
for (const n of T.bench as number[]) SAYS[n] = 'Sit and wait for the bus';
for (const n of T.towels as number[]) SAYS[n] = 'Sit on a beach towel';
for (const n of T.loungers as number[]) SAYS[n] = 'Lie out on a lounger';
for (const n of T.ring as number[]) SAYS[n] = 'Sit on a log by the bonfire';
SAYS[T.chair.seat as number] = "Climb up into the lifeguard's chair";
export const says = (seat: number) => SAYS[seat];

// ── the sea, drawn ten times a second on a canvas the size of its rows ──
const hsh = (a: number, b: number, c = 0) => { let h = (a * 374761393 + b * 668265263 + c * 2246822519) >>> 0; h = Math.imul(h ^ (h >>> 13), 1274126177) >>> 0; return (h ^ (h >>> 16)) & 0xffff; };
function hourNow() {
  const f = PREVIEW.get('hour');
  if (f != null && f !== '') return ((Number(f) % 24) + 24) % 24 + 0.5;
  const e = eastern(Date.now());
  return e.h + e.m / 60;
}
/** The surf's edge at x, time t (seconds): how far past the still line (and the tide's) the water has run, and how far
 *  it ran at most this time round; and where in its cycle it is (0 to 1: running up for the first third). */
function surf(x: number, t: number) {
  const P = 6.5;
  const c = (t + 0.6 * Math.sin(x / 60) + x * 0.0035) / P;
  const k = Math.floor(c), ph = c - k;
  const reach = 9 + 5 * Math.sin(x / 37 + k * 1.7) + 3 * Math.sin(x / 13 + k * 2.3);
  let e: number;
  if (ph < 0.33) { const u = ph / 0.33; e = -5 + (reach + 5) * (1 - (1 - u) * (1 - u)); }
  else { const u = (ph - 0.33) / 0.67; e = reach * (1 - u * u) - 5 * u; }
  return { e, reach, ph };
}
function drawSea(lo: CanvasRenderingContext2D, hi: CanvasRenderingContext2D | null, t: number, light: number, tide: number) {
  const W = LAYOUT.w;
  lo.clearRect(0, 0, W, SEA_H);
  hi?.clearRect(0, 0, W, SEA_H);
  const up = tide * TIDE_UP, night = 1 - light, day = Math.max(0, (light - 0.35) / 0.65);
  const hr = hourNow();
  // (gold while the sun is low: as the light goes in the evening, and a little as it comes in the morning)
  const gold = light > 0.02 && light < 0.98 ? Math.max(0, 1 - Math.abs(light - 0.5) / 0.42) * (hr >= 12 ? 1 : 0.6) : 0;
  // the sea's colour with the hour: gold toward sunset (the dark of night is the dusk layer's)
  if (gold > 0.02) {
    const g = lo.createLinearGradient(0, 0, 0, 100);
    g.addColorStop(0, `rgba(255, 150, 70, ${0.32 * gold})`);
    g.addColorStop(1, `rgba(255, 200, 120, ${0.12 * gold})`);
    lo.fillStyle = g;
    for (let x = 0; x < W; x += 4) lo.fillRect(x, 0, 4, Math.round(SHORE[x] + up));
  }
  // the tide: the sea come up over the wet sand
  if (up > 0.5) {
    for (let x = 0; x < W; x++) {
      const s = Math.round(SHORE[x]);
      lo.fillStyle = 'rgba(80, 190, 196, 0.85)'; lo.fillRect(x, s - 2, 1, Math.round(up) + 2);
      if (hsh(x, Math.floor(t * 2), 7) % 9 === 0) { lo.fillStyle = 'rgba(200, 240, 236, 0.6)'; lo.fillRect(x, s + Math.floor(up * ((hsh(x, 3, Math.floor(t)) % 100) / 100)), 1, 1); }
    }
  }
  // small waves further out, rolling in toward the shore
  for (let k = 0; k < 6; k++) {
    const yk = ((t * 2.6 + k * 15) % 88) + 4;
    for (let x = 0; x < W; x++) {
      const y = Math.round(yk + 2.2 * Math.sin(x / 19 + k * 1.3) + 1.2 * Math.sin(x / 7 + k));
      if (y >= SHORE[x] - 8 || (hsh(Math.floor(x / 5), k, Math.floor((t * 2.6 + k * 15) / 88)) % 5) < 2) continue;
      const a = 0.12 + 0.18 * (y / 100);
      lo.fillStyle = `rgba(230, 248, 250, ${a})`; lo.fillRect(x, y, 1, 1);
      lo.fillStyle = `rgba(10, 40, 70, ${a * 0.6})`; lo.fillRect(x, y + 1, 1, 1);
    }
  }
  // the surf: the sheet of water running up the wet sand, its foam edge, lace as it draws back, the sand dark behind it
  for (let x = 0; x < W; x++) {
    const s = SHORE[x] + up, { e, reach, ph } = surf(x, t);
    const top = Math.round(s), edge = Math.round(s + e);
    if (ph >= 0.33) {                                     // drawing back: the sand it covered left dark and shining
      const u = (ph - 0.33) / 0.67;
      const a = 0.22 * (1 - u * 0.8);
      lo.fillStyle = `rgba(70, 50, 30, ${a})`; lo.fillRect(x, Math.max(top, edge), 1, Math.max(0, Math.round(s + reach) - Math.max(top, edge)));
      if (hsh(x, Math.floor(t * 4), 3) % 5 === 0) { lo.fillStyle = `rgba(210, 230, 235, ${0.35 * (1 - u)})`; lo.fillRect(x, Math.max(top, edge) + 1 + (hsh(x, 9) % 4), 1, 1); }
    }
    if (edge > top - 2) {
      lo.fillStyle = 'rgba(120, 205, 205, 0.55)'; lo.fillRect(x, top - 2, 1, Math.max(0, edge - top + 2));    // the thin sheet
      const fresh = ph < 0.45;
      lo.fillStyle = fresh ? 'rgba(250, 255, 252, 0.95)' : 'rgba(240, 250, 248, 0.6)';
      if (fresh || hsh(x, Math.floor(t * 3)) % 3) lo.fillRect(x, edge - 1, 1, fresh ? 2 : 1);           // the foam along its edge
      if (hsh(x, Math.floor(t * 5), 5) % 4 === 0) { lo.fillStyle = 'rgba(245, 252, 250, 0.7)'; lo.fillRect(x, edge - 3 - (hsh(x, 1, 5) % 4), 1, 1); }   // lace behind it
      if (hi && night > 0.35) { hi.fillStyle = `rgba(170, 215, 255, ${0.3 * night})`; hi.fillRect(x, edge - 1, 1, 1); }       // (at night the foam still shows)
    }
  }
  // glints of sun on the water by day; gold ones up the sun's path at sunset
  if (day > 0.05) {
    const f = Math.floor(t * 3);
    for (let i = 0; i < 70; i++) {
      const x = hsh(i, f, 11) % W, y = 2 + (hsh(i, f, 12) % 92);
      if (y > SHORE[x] - 6) continue;
      lo.fillStyle = `rgba(255, 255, 255, ${(0.45 + (hsh(i, f, 13) % 50) / 100) * day})`;
      lo.fillRect(x, y, hsh(i, f, 14) % 3 === 0 ? 2 : 1, 1);
    }
  }
  if (gold > 0.05) {
    const g2 = hi ?? lo, f = Math.floor(t * 4);
    for (let i = 0; i < 90; i++) {
      const y = 1 + (hsh(i, f, 21) % 94);
      const spread = 8 + y * 0.35;
      const x = Math.round(MOON_X + ((hsh(i, f, 22) % 200) / 100 - 1) * spread);
      if (x < 0 || x >= W || y > SHORE[x] - 5) continue;
      g2.fillStyle = `rgba(255, 200, 110, ${(0.45 + (hsh(i, f, 23) % 50) / 100) * gold})`;
      g2.fillRect(x, y, 2 + (hsh(i, f, 24) % 3), 1);
    }
  }
  // the moon's path on the water at night (over the dark: on the upper canvas)
  if (hi && night > 0.4 && gold < 0.7) {
    const k = Math.min(1, (night - 0.4) / 0.4) * (1 - Math.min(1, gold * 1.4)), f = Math.floor(t * 3);
    for (let i = 0; i < 120; i++) {
      const y = 1 + (hsh(i, f, 31) % 94);
      const spread = 5 + y * 0.3;
      const x = Math.round(MOON_X + ((hsh(i, f, 32) % 200) / 100 - 1) * spread * ((hsh(i, f, 35) % 100) / 100 + 0.3));
      if (x < 0 || x >= W || y > SHORE[x] - 4) continue;
      hi.fillStyle = `rgba(225, 235, 255, ${(0.35 + (hsh(i, f, 33) % 60) / 100) * k})`;
      hi.fillRect(x, y, 1 + (hsh(i, f, 34) % 4), 1);
    }
    // and a glow across the water where it lies
    const g = hi.createRadialGradient(MOON_X, 30, 4, MOON_X, 50, 90);
    g.addColorStop(0, `rgba(180, 200, 255, ${0.12 * k})`); g.addColorStop(1, 'rgba(180, 200, 255, 0)');
    hi.fillStyle = g; hi.fillRect(MOON_X - 100, 0, 200, 100);
  }
}

/** A gull crossing: from one side to the other at its own height and pace. */
type Gull = { x0: number; y: number; v: number; t0: number; dir: 1 | -1; bob: number };

export function Room({ layout, mini, seated }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Beach | undefined;
  const meU = useStore((s) => s.me);
  const mine = useStore((s) => (s.me ? s.presence[s.me.id] : undefined));
  const users = useStore((s) => s.users);
  const [, tick] = useState(0);
  const [light, setLight] = useState(() => daylight(new Date()));
  const [panel, setPanel] = useState(false);
  const presence = mine;
  const lo = useRef<HTMLCanvasElement>(null), hi = useRef<HTMLCanvasElement>(null);
  const ballEl = useRef<HTMLElement>(null), shadowEl = useRef<HTMLElement>(null), ringEl = useRef<HTMLElement>(null);
  const rippleEl = useRef<HTMLDivElement>(null), gullEl = useRef<HTMLDivElement>(null), hud = useRef<HTMLElement>(null);
  const gulls = useRef<Gull[]>([]);
  const nextGull = useRef(performance.now() + 4000);

  useEffect(() => {
    const t = window.setInterval(() => tick((n) => n + 1), 250);
    const l = window.setInterval(() => setLight(daylight(new Date())), 30_000);
    return () => { window.clearInterval(t); window.clearInterval(l); };
  }, []);
  useEffect(() => { if (st?.now && !skews.length) heardNow(st.now); }, [st]);
  const dusk = Math.min(0.82, (1 - light) * 0.82), night = 1 - light;
  // the panel round the scene (things.bg) as dark as the scene is
  useEffect(() => {
    const c = [42, 106, 138].map((v, i) => Math.round(v + ([8, 14, 34][i] - v) * dusk));
    document.documentElement.style.setProperty('--beach-bg', `rgb(${c.join(',')})`);
    return () => { document.documentElement.style.removeProperty('--beach-bg'); };
  }, [dusk]);
  // on court (the server says): I am moved by this page; off it: back to the room
  const mySide = st && meU ? sideOfMe(st, meU.id) : -1;
  const onCourt = mySide >= 0 && !mini;
  useEffect(() => {
    if (mini) return;
    if (mySide >= 0 && me.side !== mySide) {
      const p = drawn.get(myId());
      const c = clampTo(mySide as 0 | 1, p?.x ?? SPOTS[mySide][0].x, p?.y ?? SPOTS[mySide][0].y);
      me.side = mySide as 0 | 1; me.x = c.x; me.y = c.y; me.to = null; me.sent = 0; me.serveKey = '';
    } else if (mySide < 0 && me.side >= 0) {
      const x = Math.round(me.x), y = Math.round(me.side === 0 ? COURT.y0 - 14 : COURT.y1 + 14);
      me.side = -1;
      send({ t: 'place', place: 'here', x, y });
    }
  }, [mySide, mini]);
  // gone from the beach (the bus, the stairs): off court at once; the room going (the page shut): the same
  useEffect(() => { if (!mini && mySide >= 0 && presence?.floor !== ID) { send({ t: 'fit', id: ID, op: 'leave' }); me.side = -1; } }, [mySide, mini, presence?.floor]);
  useEffect(() => () => { if (!mini && me.side >= 0) { send({ t: 'fit', id: ID, op: 'leave' }); me.side = -1; } }, [mini]);
  // still here, even while this tab is hidden and draws nothing
  useEffect(() => {
    if (mini || mySide < 0) return;
    const iv = window.setInterval(() => { if (me.side >= 0 && performance.now() - me.sent > 1500) { me.sent = performance.now(); send({ t: 'fit', id: ID, op: 'pos', x: round1(me.x), y: round1(me.y) }); } }, 500);
    return () => window.clearInterval(iv);
  }, [mini, mySide]);
  // the keys while I am on court: W A S D to run, Space to touch it (toward the pointer), Esc to leave
  useEffect(() => {
    if (!onCourt) return;
    const typing = (e: KeyboardEvent) => !!(e.target as HTMLElement | null)?.closest?.('input, textarea, select, [contenteditable]');
    const down = (e: KeyboardEvent) => {
      if (typing(e) || e.ctrlKey || e.metaKey || e.altKey) return;
      const k = KEYS[e.key.toLowerCase()];
      if (k) { me.keys[k] = true; me.to = null; e.preventDefault(); e.stopPropagation(); return; }
      if (e.code === 'Space') {
        e.preventDefault(); e.stopPropagation();
        if (e.repeat || me.side < 0) return;
        const other = (me.side === 0 ? 1 : 0) as 0 | 1, h = half(other);
        const a = me.aim && sideOf(me.aim.y) === other ? me.aim : { x: (h.x0 + h.x1) / 2, y: (h.y0 + h.y1) / 2 };
        touch(a.x, a.y);
      } else if (e.key === 'Escape' && !panel) { e.preventDefault(); e.stopPropagation(); leaveCourt(); }
    };
    const up = (e: KeyboardEvent) => { const k = KEYS[e.key.toLowerCase()]; if (k) { me.keys[k] = false; e.preventDefault(); } };
    const blur = () => { me.keys = { up: false, down: false, left: false, right: false }; };
    window.addEventListener('keydown', down, true); window.addEventListener('keyup', up, true); window.addEventListener('blur', blur);
    return () => { window.removeEventListener('keydown', down, true); window.removeEventListener('keyup', up, true); window.removeEventListener('blur', blur); blur(); };
  }, [onCourt, panel]);

  // every frame: the ball and its shadow and ring, ripples round the swimmers, gulls, what I walked over to do; the sea
  // ten times a second
  useEffect(() => {
    let raf = 0, lastSea = 0, lastT = 0;
    const loop = (tm: number) => {
      raf = requestAnimationFrame(loop);
      const dt = Math.min(0.1, (tm - (lastT || tm)) / 1000);
      lastT = tm;
      const pn = performance.now(), s = beach();
      if (!s) return;
      const t = now();
      // me on court: the keys, or where I clicked; kept to my half (serving: walked out behind my baseline first)
      if (me.side >= 0) {
        const side = me.side as 0 | 1, m = s.vb.match, id = myId();
        const serving = !!m && m.phase === 'serve' && m.srv === id;
        const sk = serving && m ? `${m.id}:${m.pts[0]}:${m.pts[1]}` : '';
        if (serving && me.serveKey !== sk) { me.serveKey = sk; me.to = serveSpot(side); }
        let vx = 0, vy = 0;
        const kd = keyDir();
        if (kd) { vx = kd.x; vy = kd.y; }
        else if (me.to) {
          const dx = me.to.x - me.x, dy = me.to.y - me.y, d = Math.hypot(dx, dy);
          if (d < 1.5) me.to = null; else { const k = Math.min(1, d / (RUN * dt || 1)); vx = (dx / d) * k; vy = (dy / d) * k; }
        }
        const c = clampTo(side, me.x + vx * RUN * dt, me.y + vy * RUN * dt);
        me.moving = Math.hypot(c.x - me.x, c.y - me.y) > 0.05;
        me.x = c.x; me.y = c.y;
        const moved = Math.abs(me.x - me.sentX) > 0.2 || Math.abs(me.y - me.sentY) > 0.2;
        if (pn - me.sent > (moved ? SEND_MS : 1000)) {
          me.sent = pn; me.sentX = me.x; me.sentY = me.y;
          send({ t: 'fit', id: ID, op: 'pos', x: round1(me.x), y: round1(me.y) });
        }
      }
      const lightNow = daylight(new Date());
      if (pn - lastSea > 100) {
        lastSea = pn;
        const a = lo.current?.getContext('2d'), b = hi.current?.getContext('2d') ?? null;
        if (a) drawSea(a, b, pn / 1000, lightNow, s.tide);
      }
      // the ball
      const be = ballEl.current, sh = shadowEl.current, rg = ringEl.current;
      if (be && sh && rg) {
        const p = ballNow(s, t);
        const f = s.ball.st === 'air' ? Math.floor(pn / 90) % BALL_N : 0;
        be.style.transform = `translate(${(p.x - BALL / 2).toFixed(1)}px, ${(p.y - p.h - BALL + 1).toFixed(1)}px)`;
        be.style.backgroundPosition = `${-f * BALL}px 0`;
        be.style.zIndex = String(Math.round(p.y) + (p.h > 4 ? 60 : 1));
        const k = Math.max(0.35, 1 - p.h / 90);
        sh.style.transform = `translate(${(p.x - 4).toFixed(1)}px, ${(p.y - 1.5).toFixed(1)}px) scale(${k.toFixed(2)})`;
        sh.style.opacity = String(0.25 + 0.45 * k);
        const live = s.ball.st === 'air' && !s.ball.net && bumpable(p);
        const sweet = live && p.h >= SWEET[0] && p.h <= SWEET[1];
        rg.style.display = s.ball.st === 'air' && !s.ball.net && p.u > 0.3 ? '' : 'none';
        rg.style.transform = `translate(${(p.x - REACH).toFixed(1)}px, ${(p.y - REACH * 0.4).toFixed(1)}px)`;
        rg.className = `beach-ring${sweet ? ' sweet' : live ? ' live' : ''}`;
      }
      // ripples round whoever is in the water
      const rl = rippleEl.current;
      if (rl) {
        const up = s.tide * TIDE_UP, els: HTMLElement[] = [];
        for (const [, q] of drawn) {
          const d = depthAt(q.x, q.y, up);
          if (d <= 0) continue;
          const wy = q.y - 4 + waterBody(d).dy - d;
          const el = document.createElement('i');
          el.className = 'beach-ripple';
          const w = 14 + d * 0.25;
          Object.assign(el.style, { left: `${(q.x - w / 2).toFixed(1)}px`, top: `${(wy - 2).toFixed(1)}px`, width: `${w.toFixed(1)}px`, zIndex: String(Math.round(q.y) + 1) });
          els.push(el);
        }
        rl.replaceChildren(...els);
      }
      // gulls, by day
      const gl = gullEl.current;
      if (gl) {
        if (pn > nextGull.current) {
          nextGull.current = pn + 9000 + Math.random() * 22000;
          if (lightNow > 0.5 && gulls.current.length < 3) {
            const dir: 1 | -1 = Math.random() < 0.5 ? 1 : -1;
            gulls.current.push({ x0: dir > 0 ? -20 : layout.w + 20, y: 10 + Math.random() * 180, v: 28 + Math.random() * 18, t0: pn, dir, bob: Math.random() * 6 });
          }
        }
        gulls.current = gulls.current.filter((g) => (pn - g.t0) / 1000 * g.v < layout.w + 60);
        gl.replaceChildren(...gulls.current.flatMap((g) => {
          const s_ = (pn - g.t0) / 1000, x = g.x0 + g.dir * s_ * g.v, y = g.y + 3 * Math.sin(s_ * 1.3 + g.bob);
          const frame = Math.floor(pn / 140 + g.bob) % GN;
          const el = document.createElement('i'), sd = document.createElement('i');
          el.className = 'beach-gull';
          Object.assign(el.style, { transform: `translate(${(x - GW / 2).toFixed(1)}px, ${(y - GH / 2).toFixed(1)}px) scaleX(${-g.dir})`, backgroundPosition: `${-frame * GW}px 0` });
          sd.className = 'beach-gullshadow';
          Object.assign(sd.style, { transform: `translate(${(x + 10).toFixed(1)}px, ${(y + 46).toFixed(1)}px)` });
          return y + 46 < 290 ? [sd, el] : [el];
        }));
      }
      // what I walked over to do
      if (pending) {
        const p = at();
        if (pn > pending.until) pending = null;
        else if (p && Math.hypot(p.x - pending.x, p.y - pending.y) <= pending.d) { const r = pending.run; pending = null; r(); }
      }
      // the HUD's flash
      const hd = hud.current;
      if (hd) {
        const on = flashText && pn - flashAt < 1300;
        hd.textContent = on ? flashText : '';
        hd.style.opacity = on ? '1' : '0';
      }
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [layout.w]);

  if (!st) return null;
  const t = now();
  const id = meU?.id ?? '';
  const f = st.fire;
  const lit = burning(f, t), left = f.until - t, since = t - f.outAt;
  const embers = !lit && f.outAt > 0 && since < EMBER_MS;
  const catching = lit && t - f.litAt < 4000;
  const row = !lit ? -1 : catching ? (t - f.litAt < 1800 ? 2 : 1) : left > 10 * 60_000 ? 0 : left > 3 * 60_000 ? 1 : 2;
  const k = row === 0 ? 1 : row === 1 ? 0.78 : row === 2 ? 0.52 : embers ? 0.22 * (1 - since / EMBER_MS) + 0.08 : 0;
  const [fx, fy] = T.fire as number[];
  const torchesLit = dusk > 0.12;
  const hole = (x: number, y: number, rx: number, ry: number, inner = 0) => `radial-gradient(${rx}px ${ry}px at ${x + DUSK_OVER}px ${y + DUSK_OVER}px, rgba(0,0,0,${inner}) 0%, rgba(0,0,0,${0.35 + inner * 0.5}) 45%, #000 100%)`;
  const holes = [k > 0 ? hole(fx, fy - 6, 46 + 80 * k, 30 + 46 * k) : '', ...layout.lights.map((l) => hole(l.x, l.y, l.rx * 1.15, l.ry * 1.15, 0.25))].filter(Boolean).join(', ');
  const stage = castleStage(st.castle.down, t);
  const kicked = st.castle.down && t - st.castle.down < 1600 ? { at: st.castle.down } : null;
  const whistle = st.whistle && t - st.whistle.at < 1600 ? st.whistle : null;
  const inChair = !!mine && mine.place === 'here' && mine.at?.seat === `b${T.chair.seat}` && !!seated[T.chair.seat as number];
  const kick = (e: ReactMouseEvent) => {
    e.stopPropagation();
    if (stage < KICKABLE) { toast(stage ? 'The sandcastle is going back up: give it a minute.' : 'The sandcastle is flat: it will be built back up soon.'); return; }
    walkThen(CX, CY + 12, 10, () => send({ t: 'fit', id: ID, op: 'kick', ...here() }));
  };
  const stoke = (e: ReactMouseEvent) => { e.stopPropagation(); crackle(); send({ t: 'fit', id: ID, op: 'fire' }); };
  const fireSay = !lit ? 'Light the bonfire' : left > 40 * 60_000 ? 'The bonfire is roaring' : 'Throw more driftwood on the bonfire';
  const name = (uid: string, fallback?: string) => users[uid]?.name ?? fallback ?? 'Somebody';
  const winners = Object.entries(st.rec.vb).sort((a, b) => b[1].w - a[1].w || a[1].l - b[1].l).slice(0, 6);
  const topW = winners[0];
  const signLines = ['VOLLEYBALL', `RALLY ${st.rec.rally?.n ?? 0}`, topW ? `${topW[1].name.slice(0, 7).toUpperCase()} ${topW[1].w}W` : 'NO MATCHES'];
  // the volleyball match
  const vm = st.vb.match;
  const short = (ids: string[]) => ids.map((u) => name(u).slice(0, 8)).join(' & ') || '...';
  const score = vm ? `${short(st.vb.sides[0])} ${vm.pts[0]} - ${vm.pts[1]} ${short(st.vb.sides[1])}` : '';
  const vcall = vm?.call && t - vm.call.at < 1700 ? vm.call : null;
  const vbanner = vm ? (vm.phase === 'over' && vm.winner != null ? `${short(st.vb.sides[vm.winner])} win ${Math.max(...vm.pts)}-${Math.min(...vm.pts)}!` : vm.phase === 'serve' ? `${name(vm.srv)} to serve` : '')
    : st.vb.sides[0].length || st.vb.sides[1].length ? 'Waiting for somebody on the other side' : '';
  const serving = !!vm && vm.phase === 'serve' && vm.srv === id;
  const takeSide = (k: 0 | 1) => (e: ReactPointerEvent) => {
    e.stopPropagation();
    if (st.vb.sides[k].length >= 2 && !st.vb.sides[k].includes(id)) { toast('That side has two on it already.'); return; }
    const spot = SPOTS[k][st.vb.sides[k].length ? 1 : 0];
    walkThen(spot.x, spot.y, 16, () => send({ t: 'fit', id: ID, op: 'join', side: k, ...here() }));
  };
  const roomXY = (e: ReactPointerEvent) => {
    const rr = (e.currentTarget as HTMLElement).getBoundingClientRect();
    return { x: ((e.clientX - rr.left) / rr.width) * layout.w, y: ((e.clientY - rr.top) / rr.height) * layout.h };
  };
  const onCourtDown = (e: ReactPointerEvent) => {
    e.stopPropagation(); e.preventDefault();
    if (me.side < 0) return;
    const p = roomXY(e);
    me.aim = p;
    if (sideOf(p.y) !== me.side) touch(p.x, p.y);                 // the other side of the net: over, aimed there
    else if (canSet(st)) touch(p.x, p.y);                          // my side, the ball in reach and a partner: set it up
    else me.to = clampTo(me.side, p.x, p.y);                       // my side: run there
  };

  return (
    <>
      {/* the sea: surf, waves, the light on the water (under everybody); and over the night, the moon's path */}
      <canvas ref={lo} className="beach-sea" width={layout.w} height={SEA_H} style={{ width: layout.w, height: SEA_H, zIndex: 1 }} />
      <canvas ref={hi} className="beach-sea" width={layout.w} height={SEA_H} style={{ width: layout.w, height: SEA_H, zIndex: 2981, mixBlendMode: 'screen' }} />
      <div ref={rippleEl} className="beach-layer" />
      {/* the sandcastle, at its stage; a puff of sand where it was kicked */}
      {stage > 0 && <i className="beach-castle" style={{ left: CX - CW / 2, top: CY + 4 - CH, width: CW, height: CH, zIndex: CY, backgroundPosition: `${-stage * CW}px 0`, backgroundSize: `${CW * 16}px ${CH}px` }} />}
      {kicked && [[-14, -16], [-6, -24], [4, -26], [12, -18], [18, -8], [-18, -6], [0, -14]].map(([sx, sy], j) => (
        <i key={`k${kicked.at}${j}`} className="beach-puff" style={{ left: CX + sx * 0.3, top: CY - 8, zIndex: CY + 2, '--sx': `${sx}px`, '--sy': `${sy}px`, animationDelay: `${j * 0.03}s` } as CSSProperties} />
      ))}
      {/* its sign: the volleyball records, in chalky paint */}
      <b className="beach-sign" style={{ ...box(T.sign), zIndex: (T.sign as number[])[1] + 40 }}>{signLines.map((l, j) => <span key={j}>{l}</span>)}</b>
      {!mini && !onCourt && <i className="beach-hot" title={stage >= KICKABLE ? 'The sandcastle: kick it over' : `The sandcastle (${STAGES[stage]}): it is going back up`} style={{ ...box(T.castle.box), zIndex: 2990 }} onClick={kick} />}
      {/* the bonfire: the wood in the pit, the flames, the embers, the smoke, the glow */}
      <i className="beach-wood" style={{ left: fx - PW / 2, top: fy + 4 - PH, width: PW, height: PH, zIndex: fy - 1, backgroundPosition: `${-(lit || embers ? 2 : 1) * PW}px 0`, backgroundSize: `${PW * 3}px ${PH}px` }} />
      {row >= 0 && <i className="beach-fire" style={{ left: fx - FW / 2, top: fy + 2 - FH, width: FW, height: FH, zIndex: fy + 3, backgroundPositionY: `${-row * FH}px`, backgroundSize: `${FW * 4}px ${FH * 4}px`, '--to': `${-FW * 4}px` } as CSSProperties} />}
      {embers && <i className="beach-fire embers" style={{ left: fx - FW / 2, top: fy + 2 - FH, width: FW, height: FH, zIndex: fy + 3, backgroundPositionY: `${-3 * FH}px`, backgroundSize: `${FW * 4}px ${FH * 4}px`, opacity: 0.45 + 0.55 * (1 - since / EMBER_MS), '--to': `${-FW * 4}px` } as CSSProperties} />}
      {(lit || embers) && [0, 1, 2, 3].map((j) => <i key={j} className="beach-smoke" style={{ left: fx - 3 + (j % 2) * 3, top: fy - 14 - (row === 0 ? 12 : 0), zIndex: 2981, animationDelay: `${-j * 0.8}s`, opacity: (lit ? 0.28 : 0.55) * (1 - dusk * 0.5) } as CSSProperties} />)}
      {lit && [0, 1, 2, 3, 4].map((j) => <i key={`s${j}`} className="beach-ember" style={{ left: fx - 6 + j * 3, top: fy - 16, zIndex: 2984, animationDelay: `${-j * 0.37}s`, '--dx': `${(j - 2) * 3}px` } as CSSProperties} />)}
      {k > 0 && <i className={`beach-glow${lit ? '' : ' low'}`} style={{ left: fx - (50 + 80 * k), top: fy - 8 - (30 + 50 * k), width: 2 * (50 + 80 * k), height: 2 * (30 + 50 * k), zIndex: 2983, opacity: (0.22 + 0.6 * night) * Math.min(1, k * 1.3) }} />}
      {!mini && <i className="beach-hot" title={fireSay} style={{ ...box(T.firebox), zIndex: 2990 }} onClick={stoke} />}
      {!mini && <i className="beach-hot" title={lit ? 'The driftwood pile: throw some on the bonfire' : 'The driftwood pile: light the bonfire'} style={{ ...box(T.pile), zIndex: 2990 }} onClick={stoke} />}
      {/* the tiki torches, lit in the evening; the lamps' glow */}
      {torchesLit && (T.torches as number[][]).map(([x, y], j) => <i key={`t${j}`} className="beach-torch" style={{ left: x - FW / 4, top: y + 1 - FH / 2, width: FW / 2, height: FH / 2, zIndex: 2984, backgroundPositionY: `${-FH}px`, backgroundSize: `${FW * 2}px ${FH * 2}px`, animationDelay: `${-j * 0.13}s`, '--to': `${-FW * 2}px` } as CSSProperties} />)}
      {night > 0.3 && layout.lights.map((l, j) => <i key={`g${j}`} className={`beach-glow lamp${l.color === '#ffa850' ? ' torch' : ''}`} style={{ left: l.x - l.rx * 1.2, top: l.y - l.ry * 1.2, width: l.rx * 2.4, height: l.ry * 2.4, zIndex: 2982, opacity: night * 0.6, animationDelay: `${-j * 0.37}s` }} />)}
      {night > 0.3 && (T.lamps as number[][]).map(([x, y], j) => <i key={`l${j}`} className="beach-lampglow" style={{ left: x - 6, top: y - 4, zIndex: 2985, opacity: Math.min(1, (night - 0.3) * 2) }} />)}
      {/* the volleyball: its shadow on the sand, the ring round the shadow (gold: bump it now), the ball */}
      <i ref={shadowEl} className="beach-shadow" style={{ zIndex: 2 }} />
      <i ref={ringEl} className="beach-ring" style={{ display: 'none', width: REACH * 2, height: REACH * 0.8, zIndex: 3 }} />
      <i ref={ballEl} className="beach-ball" style={{ width: BALL, height: BALL, backgroundSize: `${BALL * BALL_N}px ${BALL}px` }} />
      {/* the match: the score over the court, the rally under it, the call where the ball came down */}
      {vm && <b className="beach-rally score" style={{ left: (COURT.x0 + COURT.x1) / 2, top: COURT.y0 - 56, zIndex: 3500 }}>{score}</b>}
      {vm && vm.rally > 1 && st.ball.st === 'air' && <b className="beach-rally" style={{ left: (COURT.x0 + COURT.x1) / 2, top: COURT.y1 + 3, zIndex: 3500 }}>RALLY {vm.rally}</b>}
      {vcall && <b key={vcall.at} className={`beach-say${vcall.text === 'Out!' || vcall.text.startsWith('Into') ? '' : ' gold'}`} style={{ left: Math.max(30, Math.min(layout.w - 30, vcall.x)), top: vcall.y - 30, zIndex: 3500 }}>{vcall.text}</b>}
      {/* clicks: taking a side of the court (one or two a side) */}
      {!mini && !onCourt && ([0, 1] as const).map((k) => (
        <i key={`side${k}`} className="beach-hot" title={st.vb.sides[k].length >= 2 ? `${short(st.vb.sides[k])} are playing on this side` : `Play volleyball on the ${k ? 'near' : 'far'} side${st.vb.sides[k].length ? ` with ${short(st.vb.sides[k])}` : ''} (one or two a side, first to ${TO})`}
          style={{ left: COURT.x0, top: k ? COURT.net + 4 : COURT.y0, width: COURT.x1 - COURT.x0, height: k ? COURT.y1 - COURT.net - 4 : COURT.net - COURT.y0 - 4, zIndex: 30 }} onPointerDown={takeSide(k)} onClick={(e) => e.stopPropagation()} />
      ))}
      {/* on court: the room's clicks are mine (my half: run there; theirs: touch it over, aimed there) */}
      {onCourt && <i className="beach-catch" title={serving ? 'Click their side to serve there' : 'Click their side to send it over, yours to run (W A S D too)'} style={{ inset: 0, zIndex: 2995 }}
        onPointerDown={onCourtDown} onPointerMove={(e) => { me.aim = roomXY(e); }} onClick={(e) => e.stopPropagation()} onContextMenu={(e) => { e.preventDefault(); e.stopPropagation(); }} />}
      {onCourt && (
        <div className="beach-hud" style={{ zIndex: 3600 }} onPointerDown={(e) => e.stopPropagation()} onClick={(e) => e.stopPropagation()}>
          <span>{vm ? score : 'Waiting for somebody on the other side'}</span>
          <span className="keys">{serving ? 'Your serve: click their side' : 'W A S D or click your half: run · click their half (or Space): send it over' + (st.vb.sides[mySide === 1 ? 1 : 0].length > 1 ? ' · your half, ball in reach: set it up' : '')}</span>
          <button type="button" onClick={(e) => { e.stopPropagation(); leaveCourt(); }}>Leave court (Esc)</button>
        </div>
      )}
      {bumped && performance.now() - bumped.at < 900 && (() => { const p = drawn.get(bumped.by); return p ? <b key={bumped.at} className={`beach-say${bumped.q >= 0.99 ? ' gold' : ''}`} style={{ left: p.x, top: p.y - 54, zIndex: 3500 }}>{bumped.q >= 0.99 ? 'Perfect!' : bumped.q > 0.6 ? 'Bump!' : 'Shanked it'}</b> : null; })()}
      {landed && performance.now() - landed.at < 700 && [[-6, -4], [-3, -7], [2, -7], [6, -4], [0, -5]].map(([sx, sy], j) => <i key={`d${landed!.at}${j}`} className="beach-puff small" style={{ left: landed!.x, top: landed!.y - 1, zIndex: Math.round(landed!.y) + 1, '--sx': `${sx}px`, '--sy': `${sy}px` } as CSSProperties} />)}
      {/* the lifeguard's whistle */}
      {whistle && <b key={whistle.at} className="beach-say whistle" style={{ left: SEATS[T.chair.seat].x + 4, top: SEATS[T.chair.seat].y - 56, zIndex: 3500 }}>Phweeet!</b>}
      {inChair && !mini && <i className="beach-hot" title="Blow the whistle" style={{ ...box(T.chair.box), zIndex: 2993 }} onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'whistle' }); }} />}
      {/* the gulls, over everything (their shadows on the sand) */}
      <div ref={gullEl} className="beach-layer" style={{ zIndex: 2996 }} />
      {/* night falls, but not round the fire, the torches and the lamps */}
      <i className="beach-dusk" style={{ inset: -DUSK_OVER, opacity: dusk, zIndex: 2980, maskImage: holes, WebkitMaskImage: holes } as CSSProperties} />
      {/* the notice board: the records */}
      {!mini && <i className="beach-hot" title={panel ? 'Shut the records' : 'The notice board: the beach records'} style={{ ...box(T.board), zIndex: 2990 }} onClick={(e) => { e.stopPropagation(); setPanel((p) => !p); }} />}
      <b ref={hud} className="beach-flash" style={{ zIndex: 3600, bottom: onCourt ? 34 : undefined }} />
      {vbanner && !(onCourt && !vm) ? <b className="beach-last" style={{ zIndex: 3500, bottom: onCourt ? 22 : undefined }}>{vbanner}</b> : st.last && t - st.lastAt < 6000 && <b className="beach-last" style={{ zIndex: 3500, bottom: onCourt ? 22 : undefined }}>{st.last}</b>}
      {panel && !mini && (
        <div className="beach-panel" style={{ zIndex: 3800 }} onClick={(e) => { e.stopPropagation(); setPanel(false); }} title="Click to shut">
          <h4>Volleyball: matches won</h4>
          {winners.length ? winners.map(([uid, w], i) => <span key={uid} className={uid === id ? 'me' : ''}><em>{i + 1}</em>{name(uid, w.name)}<b>{w.w}-{w.l}</b></span>) : <span className="none">No matches played yet: take a side of the court.</span>}
          <h4>Longest volleyball rally</h4>
          {st.rec.rally ? <span><em />{st.rec.rally.names.join(', ')}<b>{st.rec.rally.n}</b></span> : <span className="none">Four times over the net or more makes a record.</span>}
        </div>
      )}
    </>
  );
}
