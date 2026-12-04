// The boardwalk arcade (scripts/basement/arcade.py draws it; server/basement/arcade.ts decides every game and keeps the
// records; the rules both share are in ./arcade-logic.ts). On from the carnival along the plank path.
//
// Drawn over the picture: the sea moving (glints and swell, the pier's lamps shining on it at night) with a boat sailing
// across, the gulls on the rail (click one and it cries and flies off), the skee-ball lanes' scores and the balls rolling
// up them, the plush in the claw machine and the claw itself, the air hockey puck and mallets, the cabinets' screens,
// the board of high scores, the night with its pools of light, the neon and every bulb lit.
//
// Click a lane, the claw or an end of the air hockey table and you walk up to it; once there, a go starts and a close-up
// opens, drawn sharp at the size it is shown:
//   skee-ball: drag the ball back and let go (how far is how hard, the way you pull is the line); nine balls;
//   the claw: hold (the button, the view or Space) and it travels right; let go; hold again and it travels back; let go
//     and it drops;
//   air hockey: your mallet follows the pointer on your half; first to seven, against a friend at the other end or the
//     house.
// The upright cabinets play the house's own arcade games. The binoculars look out to sea; the face board: stand behind it
// and your face shows in a hole; the prize counter's clerk tells you your tickets (spent at the carnival's prize stall).
import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import type { CSSProperties, MouseEvent as ReactMouseEvent, PointerEvent as ReactPointerEvent, ReactNode } from 'react';
import { hooks, send, toast, useStore } from '../store';
import { drawn } from './index';
import type { FitLayout, FitProps } from './index';
import { daylight } from './outside.tsx';
import { kit } from './yardkit.tsx';
import {
  CLAW, clawAt, clawWon, HK, hkClamp, HOUSE, ID, isRare, LANES, leaders, PLUSH, pullOf, SKEE, SKEE_C, SKEE_HOLES, SKEE_RINGS, skeeDone,
} from './arcade-logic';
import type { Arcade, ClawGo, Hockey, Pile, SkeeBall, SkeeGo } from './arcade-logic';
import type { Carnival } from './carnival-logic';
import { bands, hex, hsh, inPoly, mat, Pix, pointIn, say, shadeC, show } from './carnival-art';
import type { View } from './carnival-art';
import { current as pinNow, drawPin, drawSeascape, launch, newPin, PB_H, PB_W, SEA_H, SEA_W, stepPin } from './arcade-art';
import type { Pin } from './arcade-art';
import { Npc, npcLook } from './npc';
import { LAYOUT } from './arcade.gen';
import './arcade.css';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats as FitLayout['seats'];
type Lane = { score: number[]; target: number[]; lane: number[]; box: number[]; spot: number };
const LANE_T = T.skee as Lane[];
const CLAW_T = T.claw as { box: number[]; glass: number[]; chute: number[]; spot: number; z: number };
const HK_T = T.hockey as { box: number[]; surf: number[]; score: number[][]; spots: number[]; z: number };
const [GULL_W, GULL_H] = T.sheets.gull as number[];
const [BOAT_W, BOAT_H] = T.sheets.boat as number[];
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const myId = () => useStore.getState().me?.id ?? '';
const arcade = () => useStore.getState().fits[ID] as Arcade | undefined;
const nameOf = (id: string) => (id === HOUSE ? 'The house' : useStore.getState().users[id]?.name ?? (arcade()?.cards[id]?.name || 'Somebody'));
/** My tickets: the carnival keeps them. */
const myTickets = () => { const c = useStore.getState().fits.carnival as Carnival | undefined; return c?.cards[myId()]?.tickets ?? 0; };
const DUSK_OVER = 3;
type Game = 'skee0' | 'skee1' | 'skee2' | 'claw' | 'hk0' | 'hk1';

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

// ── the puck as the server last said (many times a second, outside the store) ──
let hkSnap: { id: number; p: number[]; m: number[][]; at: number; got: number } | null = null;
let hkPrev: { m: number[][]; got: number } | null = null;
let hkGoalAt = 0, lastPuckV = 0, hkJoinAt = 0;
const heard = new Set<string>();

hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.state?.now) heardNow(Number(d.state.now));
  if (d.op === 'note' && d.text) toast(String(d.text));
  if (d.op === 'hk' && Array.isArray(d.p) && Array.isArray(d.m)) {
    if (hkSnap) hkPrev = { m: hkSnap.m, got: hkSnap.got };
    hkSnap = { id: Number(d.id), p: (d.p as number[]).map(Number), m: (d.m as number[][]).map((q) => q.map(Number)), at: Number(d.at), got: performance.now() };
  }
  if (d.op === 'hkgoal') { hkGoalAt = performance.now(); if (here()) buzzer(); }
  if (d.op === 'clawwin' && here()) { if (d.by === myId() || d.rare) fanfare(); }
});
const here = () => { const s = useStore.getState(), p = s.me ? s.presence[s.me.id] : undefined; return p?.floor === ID; };

// ── sounds ──
const snd = () => kit(ID, true);
function rumble(at = 0) { const k = snd(); if (!k) return; const t = k.now + Math.max(0, at) / 1000; k.burst(t, 0.8, 'lowpass', 300, 0.35); k.burst(t + 0.2, 0.6, 'lowpass', 220, 0.25); }
function clunk(at = 0, big = false) { const k = snd(); if (!k) return; const t = k.now + Math.max(0, at) / 1000; k.tone(t, big ? 220 : 160, 70, 0.18, 0.22, 'triangle'); k.burst(t, 0.08, 'bandpass', 700, 0.3); if (big) [784, 988, 1319].forEach((f, i) => k.tone(t + 0.12 + i * 0.08, f, f, 0.18, 0.05, 'square')); }
function whirr() { const k = snd(); if (!k) return; k.tone(k.now, 180, 200, 0.25, 0.03, 'sawtooth'); }
function clack(v = 1) { const k = snd(); if (!k) return; k.burst(k.now, 0.04, 'highpass', 2400, 0.25 * Math.min(1, v)); k.tone(k.now, 1400, 900, 0.05, 0.06 * Math.min(1, v), 'square'); }
function buzzer() { const k = snd(); if (!k) return; k.tone(k.now, 220, 210, 0.6, 0.08, 'sawtooth'); k.tone(k.now, 330, 320, 0.6, 0.05, 'square'); }
function fanfare() { const k = snd(); if (!k) return; [523, 659, 784, 1047, 784, 1047].forEach((f, i) => k.tone(k.now + i * 0.11, f, f, 0.16, 0.07, 'square')); }
function squawk() { const k = snd(); if (!k) return; k.tone(k.now, 1500, 900, 0.22, 0.05, 'sawtooth'); k.tone(k.now + 0.25, 1400, 800, 0.2, 0.04, 'sawtooth'); }

// ── where I am ──
function mySeat(): number {
  const s = useStore.getState(), p = s.me ? s.presence[s.me.id] : undefined;
  if (!p || p.floor !== ID || p.place !== 'here') return -1;
  return Number(/^b(\d+)$/.exec(p.at?.seat ?? '')?.[1] ?? -1);
}
const SPOT: Record<Game, number> = { skee0: LANE_T[0].spot, skee1: LANE_T[1].spot, skee2: LANE_T[2].spot, claw: CLAW_T.spot, hk0: HK_T.spots[0], hk1: HK_T.spots[1] };
const GAMES = Object.keys(SPOT) as Game[];
/** The game whose spot I am stood at (arrived, not on my way), or null. */
function myGame(): Game | null {
  const n = mySeat();
  const game = GAMES.find((g) => SPOT[g] === n);
  if (!game) return null;
  const q = SEATS[n], at = drawn.get(myId());
  return !at || (Math.abs(at.x - q.x) < 3 && Math.abs(at.y - q.y) < 3) ? game : null;
}
const laneOf = (g: Game | null) => (g && g.startsWith('skee') ? Number(g[4]) : -1);
const hkOn = (h: Hockey | undefined) => !!h && (h.phase === 'count' || h.phase === 'play' || h.phase === 'goal');

// ── hover words ──
const SAYS: Record<number, string> = {};
(T.benches as number[]).forEach((n) => { SAYS[n] = 'Sit on the bench, facing the sea'; });
(T.hallBench as number[]).forEach((n) => { SAYS[n] = 'Sit and watch the skee-ball'; });
(T.cafe as number[]).forEach((n) => { SAYS[n] = 'Sit at the café table'; });
((T.faces?.seats ?? []) as number[]).forEach((n) => { SAYS[n] = 'Put your face in the hole'; });
export const says = (seat: number) => SAYS[seat];

/** The prize counter's clerk: a real character, drawn as people are (./npc.tsx), in the hall's striped shirt and visor. */
const CLERK_LOOK = npcLook(4151, { top: { kind: 'shirt', color: '#f4f4ee', pattern: 'vstripes', color2: '#e8343a' }, hat: { kind: 'visor', color: '#2a7a3a' } }, '#e8343a');

// ── the close-ups: pixel art (./carnival-art.ts's kit), shown in the room's place at whole dots ──
const VW = 232, VH = 140;
type Words = (v: View) => void;
const viewPix = (() => { let p: Pix | null = null; return () => (p ??= new Pix(VW, VH)); })();
function shadeHex(hexs: string, k: number) {
  const n = parseInt(hexs.slice(1), 16), c = [n >> 16, (n >> 8) & 255, n & 255].map((v) => Math.round(v * (1 - k)));
  return `#${c.map((v) => v.toString(16).padStart(2, '0')).join('')}`;
}

// ── skee-ball, in the close-up: the lane seen from where you stand, the target up at the far end ──
const SK = { NEAR: VH - 6, RAMP: 66, WN: 128, K: 1.9, TX: VW / 2, TY0: 60, TW: 86, TH: 52 };
const sDepth = (z: number) => 1 / (1 + SK.K * z);
/** A point on the lane (lx across, -0.5 to 0.5; z up it, 0 at my end, 1 at the ramp) on the screen. */
function laneXY(lx: number, z: number) {
  const s = sDepth(z), s1 = sDepth(1);
  return { x: SK.TX + lx * SK.WN * s, y: SK.RAMP + (SK.NEAR - SK.RAMP) * ((s - s1) / (1 - s1)), s };
}
/** A point on the target (x across, -0.5 to 0.5; y up it, 0 to 1) on the screen. */
const targetXY = (x: number, y: number) => ({ x: SK.TX + x * SK.TW, y: SK.TY0 - y * SK.TH });
const REST = { x: VW / 2, y: VH - 20 };
const PULL = 62;                                                  // how far back (close-up units) is a full-power roll
/** Where ball b is on its way, t (server ms): on the lane, in the air, or in its hole; and how big. */
function skeeBallAt(b: SkeeBall, t: number): { x: number; y: number; r: number; gone: boolean; landed: boolean } | null {
  const e = t - b.at;
  if (e < 0) return null;
  const R = 4.6;
  const across = (u: number) => {
    let x = Math.tan(b.a) * SKEE.LEN * u;
    const Rm = 0.46;
    for (let k = 0; k < 4 && Math.abs(x) > Rm; k++) x = Math.sign(x) * (2 * Rm) - x;
    return Math.max(-Rm, Math.min(Rm, x));
  };
  if (b.kind === 'short') {
    const top = Math.max(0.35, Math.min(0.95, (b.p / SKEE.P_RAMP) * 0.9)), tot = SKEE.ROLL + 300;
    if (e > tot) return null;
    const u = e / tot, z = top * Math.sin(u * Math.PI);
    const p = laneXY(across(z / Math.max(top, 0.01) * 0.5), z);
    return { x: p.x, y: p.y, r: R * p.s * 1.6, gone: false, landed: false };
  }
  if (e < SKEE.ROLL) {
    const u = e / SKEE.ROLL, z = 1 - (1 - u) * (1 - u) * 0.98;
    const p = laneXY(across(z), z);
    return { x: p.x, y: p.y, r: R * p.s * 1.6, gone: false, landed: false };
  }
  const end = targetXY(b.x, Math.min(1.05, b.y));
  const start = laneXY(across(1), 1);
  if (e < SKEE.ROLL + SKEE.HOP) {
    const u = (e - SKEE.ROLL) / SKEE.HOP;
    return { x: start.x + (end.x - start.x) * u, y: start.y + (end.y - start.y) * u - Math.sin(u * Math.PI) * 16, r: R * (0.55 - 0.1 * u) * 1.6, gone: false, landed: false };
  }
  const u = Math.min(1, (e - SKEE.ROLL - SKEE.HOP) / SKEE.DROP);
  return { x: end.x, y: end.y + u * 3, r: R * 0.45 * 1.6 * (1 - u * 0.7), gone: u >= 1, landed: true };
}
let skeeBg: Pix | null = null;
function skeeBack() {
  if (skeeBg) return skeeBg;
  const p = new Pix(VW, VH);
  // the hall behind: the dark wall with its neon tubes, the loud carpet underfoot at the sides
  bands(p, 0, 0, VW - 1, VH - 1, ['#100a24', '#140c2c', '#1a1036', '#1c1440'].map((h) => hex(h)));
  for (let x = 0; x < VW; x++) { p.px(x, 6, x % 3 ? hex('#ff6ab8') : hex('#ffd0ea')); p.px(x, 9, x % 3 ? hex('#4ae0f0') : hex('#d0faff')); }
  for (let y = 70; y < VH; y++) for (let x = 0; x < VW; x++) if (hsh(x, y, 31) < 0.012) p.px(x, y, [hex('#ff4aa8'), hex('#3ad8e8'), hex('#ffd84a')][(x + y) % 3]);
  // the cabinet round the target, blue with a lit marquee strip
  const c0 = targetXY(-0.5, 1.12), c1 = targetXY(0.5, -0.06);
  p.box(c0.x - 12, c0.y - 10, c1.x + 11, c1.y + 6, mat('#2a4ab8', 0.3, '#0a1440'), { tex: 0.06 });
  p.box(c0.x - 8, c0.y - 9, c1.x + 7, c0.y - 5, mat('#ffd84a', 0.3, '#5a4008'));
  for (let x = Math.round(c0.x - 6); x < c1.x + 6; x += 4) p.px(x, c0.y - 7, hex('#ffffff'));
  p.rect(c0.x - 4, c0.y, c1.x + 3, c1.y, hex('#14246a'));
  // the target: the rings round C (each a band of its colour), the 50 above, the 100s in the corners, every hole black
  const C = targetXY(SKEE_C.x, SKEE_C.y);
  const ringCols = ['#e8343a', '#e86a2a', '#f0a030', '#e8c84a'];
  for (let k = SKEE_RINGS.length - 1; k >= 0; k--) {
    const r = SKEE_RINGS[k].r, m = mat(ringCols[k], 0.3, '#3a1008');
    p.ring(C.x, C.y, r * SK.TW + 0.5, r * SK.TH + 0.5, 2.2, m);
    p.oval(C.x, C.y + 1, r * SK.TW - 2, r * SK.TH - 2, hex('#101a5a'));
  }
  p.ball(C.x, C.y + 0.5, SKEE_RINGS[0].r * SK.TW - 1.5, SKEE_RINGS[0].r * SK.TH - 1.2, mat('#05050f', 0.2, '#e8343a'), { hi: 'rb', lo: 'tl' });
  for (const h of SKEE_HOLES) {
    const q = targetXY(h.x, h.y);
    p.ring(q.x, q.y, h.r * SK.TW + 1.6, h.r * SK.TH + 1.6, 1.6, mat(h.pts === 100 ? '#ffe070' : '#e8343a', 0.3));
    p.ball(q.x, q.y + 0.4, h.r * SK.TW - 0.4, h.r * SK.TH - 0.4, mat('#05050f', 0.2, '#05050f'), { hi: 'rb', lo: 'tl' });
  }
  // the cage's wire over the top half
  for (let x = Math.round(c0.x - 4); x <= c1.x + 4; x += 5) p.line(x, c0.y, x + 6, targetXY(0, 0.62).y, hex('#c8ccd4', 70));
  // the lane: maple, its boards running up it, the hump at the ramp, the blue rails
  const n0 = laneXY(-0.5, 0), n1 = laneXY(0.5, 0), f0 = laneXY(-0.5, 1), f1 = laneXY(0.5, 1);
  p.fill((x, y) => inPoly([[n0.x, n0.y], [n1.x, n1.y], [f1.x, f1.y], [f0.x, f0.y]], x, y), f0.x - 60, f0.y, n1.x + 1, n0.y, (x, y) => {
    const u = (y - f0.y) / (n0.y - f0.y);
    let c = u < 0.25 ? hex('#a8844e') : u < 0.5 ? hex('#c09a60') : u < 0.75 ? hex('#d8b478') : hex('#ecc890');
    if (hsh(x >> 1, y, 32) < 0.12) c = shadeC(c, 0.1);
    return c;
  });
  for (let k = 1; k < 12; k++) { const a = laneXY(-0.5 + k / 12, 0), b = laneXY(-0.5 + k / 12, 1); p.line(a.x, a.y, b.x, b.y, hex('#7a5020', 70)); }
  const h0 = laneXY(-0.5, 0.92), h1 = laneXY(0.5, 0.92);
  p.rect(h0.x, h0.y - 1, h1.x, h0.y - 1, hex('#fff0c8')); p.rect(h0.x, h0.y + 1, h1.x, h0.y + 2, hex('#6a4420'));
  for (const sgn of [-1, 1]) {
    const a = laneXY(sgn * 0.5, 0), b = laneXY(sgn * 0.5, 1);
    p.poly([[a.x + sgn * 7, a.y], [a.x, a.y], [b.x, b.y], [b.x + sgn * 3, b.y]], mat('#2a4ab8', 0.3, '#0a1440'));
    p.line(a.x, a.y, b.x, b.y, hex('#dfe3e8'));
  }
  // the panels for the score and the balls
  p.box(4, 4, 58, 34, mat('#000000', 0.1, '#3a3a54'));
  p.box(VW - 59, 4, VW - 5, 34, mat('#000000', 0.1, '#3a3a54'));
  skeeBg = p;
  return p;
}
const CREAM = mat('#e8dcc8', 0.3, '#5a4c36');
function drawSkee(p: Pix, go: SkeeGo | null, t: number, drag: { x: number; y: number } | null): Words {
  p.copy(skeeBack());
  const pops: { b: SkeeBall; e: number }[] = [];
  let soft = false;
  if (go) for (const b of go.balls) {
    const q = skeeBallAt(b, t);
    if (q && !q.gone) { p.oval(q.x + 1, q.y + q.r * 0.8, q.r, q.r * 0.4, hex('#000000', 70)); p.ball(q.x, q.y, Math.max(1, q.r), Math.max(1, q.r), CREAM); p.px(q.x - q.r * 0.4, q.y - q.r * 0.4, hex('#ffffff')); }
    const e = t - (b.at + SKEE.ROLL + SKEE.HOP);
    if (b.kind !== 'short' && e > 0 && e < 1400) pops.push({ b, e });
    else if (b.kind === 'short' && t - b.at > SKEE.ROLL - 300 && t - b.at < SKEE.ROLL + 1200) soft = true;
  }
  const ready = go && !go.end && go.balls.length < SKEE.BALLS && (!go.balls.length || t >= skeeDone(go.balls[go.balls.length - 1]) - 150);
  if (ready) {
    const q = drag ?? REST;
    if (drag) for (let s = 0; s <= 1; s += 0.05) if (Math.round(s * 20) % 2 === 0) p.px(REST.x + (q.x - REST.x) * s, REST.y + (q.y - REST.y) * s, hex('#ffffff', 60));
    p.ball(q.x, q.y, 7, 7, CREAM); p.px(q.x - 3, q.y - 3, hex('#ffffff')); p.px(q.x - 2, q.y - 3, hex('#ffffff'));
  }
  const left = go ? SKEE.BALLS - go.balls.length : SKEE.BALLS;
  for (let k = 0; k < SKEE.BALLS; k++) { const x = VW - 52 + (k % 5) * 10, y = 21 + Math.floor(k / 5) * 8; if (k < left) p.ball(x, y, 3, 3, CREAM); else p.oval(x, y, 3, 3, hex('#ffffff', 30)); }
  const end = go?.end && t >= go.end - 200;
  if (end) p.box(VW / 2 - 62, VH / 2 - 12, VW / 2 + 62, VH / 2 + 28, mat('#0a0618', 0.1, '#ffd84a'));
  else if (go && !go.balls.length && !drag) p.box(VW / 2 - 70, VH - 15, VW / 2 + 70, VH - 3, mat('#0a0618', 0.1, '#3a3a54'));
  return (v) => {
    say(v, 'SCORE', 8, 11, 6, '#ffd84a');
    say(v, String(go?.score ?? 0).padStart(3, '0'), 8, 25, 13, '#ff6a4a');
    say(v, 'BALLS', VW - 55, 11, 6, '#ffd84a');
    // each ring's number in its own band, round the bottom of the target; the holes' values over them
    const C = targetXY(SKEE_C.x, SKEE_C.y), ANG: Record<number, number> = { 30: 2.55, 20: Math.PI / 2, 10: 0.6 };
    SKEE_RINGS.forEach((r, k) => { if (!k) return; const m = (SKEE_RINGS[k - 1].r + r.r) / 2, a = ANG[r.pts] ?? Math.PI / 2; say(v, String(r.pts), C.x + Math.cos(a) * m * SK.TW, C.y + Math.sin(a) * m * SK.TH, 5, '#fff6d0', 'center', '#101a5a'); });
    say(v, '40', C.x, C.y, 5, '#ff8a8a', 'center', '');
    for (const h of SKEE_HOLES) { const q = targetXY(h.x, h.y); say(v, String(h.pts), q.x, q.y - h.r * SK.TH - 4, 4.6, '#fff6d0', 'center', '#101a5a'); }
    for (const { b, e } of pops) {
      const q = targetXY(b.x, Math.min(1.05, b.y));
      v.g.globalAlpha = Math.max(0, 1 - e / 1400);
      say(v, `+${b.pts}`, q.x, q.y - 9 - e / 120, b.pts >= 50 ? 11 : 9, b.pts >= 100 ? '#ffe070' : b.pts >= 40 ? '#8affa0' : '#ffffff', 'center');
      v.g.globalAlpha = 1;
    }
    if (soft) say(v, 'too soft: it rolls back', VW / 2, SK.RAMP + 22, 8, '#ffb0a0', 'center');
    if (end && go) {
      say(v, `${go.score}${go.best ? '  BEST!' : ''}`, VW / 2, VH / 2 + 2, 12, go.best ? '#ffe070' : '#ffffff', 'center');
      say(v, go.tix ? `+${go.tix} tickets` : 'no tickets this time', VW / 2, VH / 2 + 17, 7, '#8affa0', 'center');
    } else if (go && !go.balls.length && !drag) say(v, 'drag the ball back and let go', VW / 2, VH - 9, 8, '#ffe070', 'center');
  };
}

// ── the claw, in the close-up: the glass box from the front and above ──
const CB = { X0: 22, X1: 210, FRONT: VH - 10, BACK: 76, TOP: 58, K: 0.55 };
const cDepth = (y: number) => 1 / (1 + CB.K * y);
/** A point in the box (x 0..1 across, y 0..1 back, h 0 the floor to 1 the top of the box) on the screen. */
function boxXY(x: number, y: number, h: number) {
  const s = cDepth(y), s1 = cDepth(1);
  const fy = CB.FRONT - (CB.FRONT - CB.BACK) * ((1 - s) / (1 - s1));
  return { x: VW / 2 + (x - 0.5) * (CB.X1 - CB.X0) * s, y: fy - h * CB.TOP * s, s };
}
/** A plush toy, pixel by pixel: body and head in its colour, lit and shaded, ears or horn or tail by what it is. */
function drawPlush(p: Pix, k: number, x: number, y: number, s: number, rot = 0) {
  const pl = PLUSH[k] ?? PLUSH[0];
  const [body, dark, det] = pl.col;
  const r = 8.4 * s, lean = rot * r * 0.25;
  const m = mat(body, 0.28, shadeHex(dark, 0.5)), d = mat(dark, 0.25, shadeHex(dark, 0.6));
  p.oval(x + 1, y + r * 0.95, r * 1.2, r * 0.35, hex('#000000', 70));
  if (pl.id === 'bunny') { p.box(x - r * 0.5 + lean, y - r * 2.1, x - r * 0.25 + lean, y - r * 1.1, m); p.box(x + r * 0.2 + lean, y - r * 2.1, x + r * 0.45 + lean, y - r * 1.1, m); }
  if (pl.id === 'bear' || pl.id === 'cat') { p.ball(x - r * 0.55 + lean, y - r * 1.3, r * 0.28, r * 0.28, d); p.ball(x + r * 0.55 + lean, y - r * 1.3, r * 0.28, r * 0.28, d); }
  if (pl.id === 'whale') p.poly([[x + r * 0.8, y], [x + r * 1.6, y - r * 0.6], [x + r * 1.6, y + r * 0.4]], d);
  if (pl.id === 'alien') { p.line(x - r * 0.3 + lean, y - r * 1.3, x - r * 0.5 + lean, y - r * 1.95, hex(dark)); p.line(x + r * 0.3 + lean, y - r * 1.3, x + r * 0.5 + lean, y - r * 1.95, hex(dark)); }
  if (pl.id === 'octo') for (let j = -2; j <= 2; j++) p.ball(x + j * r * 0.35, y + r * 0.9, Math.max(1, r * 0.14), Math.max(1, r * 0.3), d);
  p.ball(x, y + r * 0.2, r * 1.05, r * 0.85, m);
  p.ball(x + lean, y - r * 0.75, r * 0.72, r * 0.72, m);
  if (pl.id === 'unicorn') { p.poly([[x - r * 0.15 + lean, y - r * 1.35], [x + lean, y - r * 2.3], [x + r * 0.15 + lean, y - r * 1.35]], mat('#ffd84a', 0.3)); p.box(x - r * 0.75 + lean, y - r * 1.2, x - r * 0.45 + lean, y - r * 0.5, mat(det, 0.3)); }
  if (pl.id === 'duck' || pl.id === 'gold') p.ball(x + r * 0.6 + lean, y - r * 0.6, r * 0.35, r * 0.2, mat(pl.id === 'gold' ? '#f08a2a' : det, 0.3));
  const eye = hex(pl.id === 'cat' ? det : '#1c1c22');
  p.px(x - r * 0.28 + lean, y - r * 0.82, eye); p.px(x + r * 0.28 + lean, y - r * 0.82, eye);
  if (r > 6) { p.px(x - r * 0.28 + lean, y - r * 0.82 + 1, eye); p.px(x + r * 0.28 + lean, y - r * 0.82 + 1, eye); }
  if (pl.id === 'gold' && Math.sin(performance.now() / 160) > 0.3) p.px(x - r * 0.5, y - r * 1.05, hex('#ffffff'));
}
function drawClawHead(p: Pix, x: number, y: number, s: number, open: number) {
  const w = 14 * s;
  p.box(x - w * 0.45, y - w * 0.5, x + w * 0.45, y + w * 0.05, mat('#c8ccd4', 0.3, '#3a3a44'));
  for (const k of [-1, 0, 1]) {
    const a = k * (0.35 + open * 0.75), ex = x + Math.sin(a) * w * 0.9, ey = y + Math.cos(a) * w * 0.9;
    const mx = x + k * w * 0.25, tipx = ex - k * w * 0.2 * (1 - open);
    p.line(mx, y, ex + k * w * 0.1, ey - w * 0.1, hex('#dfe3e8')); p.line(mx + 1, y, ex + k * w * 0.1 + 1, ey - w * 0.1, hex('#6a6e78'));
    p.line(ex + k * w * 0.1, ey - w * 0.1, tipx, ey + w * 0.2, hex('#dfe3e8'));
  }
}
/** My press of the claw's button, on my own clock: the claw moves on my screen at once, before the server hears. */
const clawPress = { on: false, at: 0, phase: 0, id: 0, x: -1, y: -1 };
function myClawPos(go: ClawGo, t: number) {
  const a = clawAt(go, t);
  if (go.by !== myId() || clawPress.id !== go.id) return a;
  const H = CLAW.HOME, el = (performance.now() - clawPress.at) / 1000;
  if (go.x == null) {
    if (clawPress.phase === 1) return { ...a, x: clawPress.on ? Math.min(0.96, H.x + CLAW.SPEED * el) : clawPress.x >= 0 ? clawPress.x : a.x };
    return a;
  }
  if (go.y == null && go.drop == null) {
    if (clawPress.phase === 2) return { ...a, x: go.x, y: clawPress.on ? Math.min(0.95, H.y + CLAW.SPEED * el) : clawPress.y >= 0 ? clawPress.y : a.y };
    return { ...a, x: go.x };
  }
  return a;
}
let clawBg: Pix | null = null;
function clawBack() {
  if (clawBg) return clawBg;
  const p = new Pix(VW, VH);
  bands(p, 0, 0, VW - 1, VH - 1, ['#140c24', '#180e2c', '#1c1034'].map((h) => hex(h)));
  const fl = [boxXY(0, 0, 0), boxXY(1, 0, 0), boxXY(1, 1, 0), boxXY(0, 1, 0)];
  const tp = [boxXY(0, 0, 1), boxXY(1, 0, 1), boxXY(1, 1, 1), boxXY(0, 1, 1)];
  // the cabinet's pink frame round the glass, its marquee lights
  p.box(tp[0].x - 8, tp[3].y - 12, tp[1].x + 7, fl[0].y + 7, mat('#e8489a', 0.3, '#3a0a24'));
  for (let x = Math.round(tp[0].x - 4); x < tp[1].x + 4; x += 5) p.px(x, tp[3].y - 8, Math.floor(x / 5) % 2 ? hex('#ffffff') : hex('#ffd84a'));
  // the back wall (a banded purple), the sides, the floor
  p.fill((x, y) => inPoly([[tp[3].x, tp[3].y], [tp[2].x, tp[2].y], [fl[2].x, fl[2].y], [fl[3].x, fl[3].y]], x, y), tp[3].x, tp[3].y, tp[2].x, fl[2].y, (x, y) => {
    const u = (y - tp[3].y) / (fl[3].y - tp[3].y); return u < 0.33 ? hex('#2a1a4a') : u < 0.66 ? (((x + y) & 1) ? hex('#3a2a62') : hex('#2a1a4a')) : hex('#4a3a7a');
  });
  for (const [a, b, c, d] of [[tp[0], tp[3], fl[3], fl[0]], [tp[1], tp[2], fl[2], fl[1]]]) {
    const q = [a, b, c, d], xs = q.map((o) => o.x), ys = q.map((o) => o.y);
    p.fill((x, y) => inPoly(q.map((o) => [o.x, o.y]), x, y), Math.min(...xs) - 1, Math.min(...ys) - 1, Math.max(...xs) + 1, Math.max(...ys) + 1, (x, y) => (hsh(x, y, 42) < 0.08 ? hex('#2a1c48') : hex('#22163c')));
  }
  p.fill((x, y) => inPoly([[fl[0].x, fl[0].y], [fl[1].x, fl[1].y], [fl[2].x, fl[2].y], [fl[3].x, fl[3].y]], x, y), fl[0].x, fl[3].y, fl[1].x, fl[0].y, (x, y) => {
    const u = (y - fl[3].y) / (fl[0].y - fl[3].y); return (u < 0.5 ? hex('#8a78b0') : hex('#b0a0d0')) - (hsh(x, y, 41) < 0.1 ? 0x101010 : 0);
  });
  // the chute in the front left corner: a clear box with a dark mouth
  const ch = [boxXY(0.01, 0.01, 0), boxXY(0.19, 0.01, 0), boxXY(0.19, 0.2, 0), boxXY(0.01, 0.2, 0)];
  p.fill((x, y) => inPoly(ch.map((q) => [q.x, q.y]), x, y), ch[0].x, ch[3].y, ch[1].x, ch[0].y, () => hex('#0a0a14'));
  for (const q of ch) p.line(q.x, q.y, q.x, q.y - 14 * q.s, hex('#c8e6ff', 160));
  ch.forEach((q, i) => { const n = ch[(i + 1) % 4]; p.line(q.x, q.y - 14 * q.s, n.x, n.y - 14 * n.s, hex('#c8e6ff', 160)); });
  // the rails down the sides at the top
  for (const [a, b] of [[tp[0], tp[3]], [tp[1], tp[2]]]) { p.line(a.x, a.y, b.x, b.y, hex('#9aa0aa')); p.line(a.x, a.y + 1, b.x, b.y + 1, hex('#4a4e58')); }
  clawBg = p;
  return p;
}
function drawClaw(p: Pix, st: Arcade, go: ClawGo | null, t: number): Words {
  p.copy(clawBack());
  const tp = [boxXY(0, 0, 1), boxXY(1, 0, 1), boxXY(1, 1, 1), boxXY(0, 1, 1)], fl0 = boxXY(0, 0, 0), fl1 = boxXY(1, 0, 0);
  const c = go ? myClawPos(go, t) : clawAt(null, t);
  const res = go?.res;
  const carried = res && c.carry && res.i >= 0 ? res.i : -1;
  const dropT = go?.drop != null ? t - go.drop : -1;
  const pile: (Pile & { i: number })[] = st.pile.map((q, i) => ({ ...q, i }));
  pile.sort((a, b) => b.y - a.y);
  for (const q of pile) {
    if (q.i === carried) continue;
    if (res && res.i === q.i && res.kind === 'win' && dropT > CLAW.DOWN + CLAW.CLOSE) continue;
    let px = q.x, py = q.y, hh = 0;
    if (res && res.i === q.i && res.kind === 'slip' && dropT > CLAW.DOWN + CLAW.CLOSE) {
      const fall = dropT - (CLAW.DOWN + CLAW.CLOSE + res.slip * CLAW.UP);
      if (fall < 0) continue;
      const u = Math.min(1, fall / 350), hAt = (1 - res.slip) * 0.55;
      px = res.x + (res.nx - res.x) * u; py = res.y + (res.ny - res.y) * u; hh = hAt * (1 - u * u);
    }
    const b = boxXY(px, py, hh);
    drawPlush(p, q.k, b.x, b.y - 4 * b.s, b.s, q.r);
  }
  // the bridge across at the claw's depth, the carriage on it, the cable and the claw
  const bl = boxXY(0, c.y, 1), br = boxXY(1, c.y, 1);
  p.line(bl.x, bl.y, br.x, br.y, hex('#dfe3e8')); p.line(bl.x, bl.y + 1, br.x, br.y + 1, hex('#6a6e78'));
  const car = boxXY(c.x, c.y, 1);
  p.box(car.x - 5 * car.s, car.y - 3 * car.s, car.x + 5 * car.s, car.y + 2 * car.s, mat('#e8489a', 0.3, '#3a0a24'));
  const ch2 = boxXY(c.x, c.y, 1 - c.z * (1 - 0.16));
  p.line(car.x, car.y, ch2.x, ch2.y - 6 * ch2.s, hex('#3a3a44'));
  if (carried >= 0) { const q = st.pile[carried]; if (q) drawPlush(p, q.k, ch2.x, ch2.y + 9 * ch2.s, ch2.s * 0.95, q.r); }
  drawClawHead(p, ch2.x, ch2.y, ch2.s, c.open);
  // the glass: its front edges, a gleam across it
  for (const [a, b] of [[tp[0], fl0], [tp[1], fl1], [tp[0], tp[1]]]) p.line(a.x, a.y, b.x, b.y, hex('#dce6ff', 90));
  for (let k = 0; k < 4; k++) p.line(tp[1].x - 30 + k * 4, tp[1].y, fl1.x - 60 + k * 4, fl1.y, hex('#ffffff', k === 1 ? 26 : 14));
  const mine = !!go && go.by === myId();
  return (v) => {
    if (go && res && dropT > CLAW.DOWN + CLAW.CLOSE + CLAW.UP * 0.5) {
      const pl = res.i >= 0 ? PLUSH[st.pile[res.i]?.k ?? 0] : null;
      const won = res.kind === 'win' && dropT > CLAW.DOWN + CLAW.CLOSE + CLAW.UP + CLAW.BACK;
      const text = res.kind === 'miss' ? 'Nothing. It closed on air.' : res.kind === 'slip' ? (dropT > CLAW.DOWN + CLAW.CLOSE + res.slip * CLAW.UP ? 'It slipped! So close.' : '') : won ? `${mine ? 'You won' : `${nameOf(go.by)} won`} the ${pl?.name.toLowerCase() ?? 'prize'}!` : '';
      if (text) say(v, text, VW / 2, 14, won ? 10 : 9, won ? (pl && isRare(PLUSH.indexOf(pl)) ? '#ffe070' : '#8affa0') : '#ffb0c8', 'center');
      if (won && pl && isRare(PLUSH.indexOf(pl))) say(v, 'RARE!', VW / 2, 25, 8, '#ffe070', 'center');
    } else if (go && go.drop == null && mine) {
      const phase = go.x == null ? 1 : 2;
      const left = Math.max(0, Math.ceil(((phase === 1 ? CLAW.WAIT1 - (t - go.at) : CLAW.WAIT2 - (t - (go.p1 ?? go.at)))) / 1000));
      say(v, phase === 1 ? (clawPress.on ? 'Moving right… let go to stop' : 'Hold to move right ▶') : (clawPress.on ? 'Moving back… let go to drop' : 'Hold to move back ▲'), VW / 2, 12, 8, '#ffd0ea', 'center');
      if (!(clawPress.on || (phase === 1 && go.p1 != null && go.x == null))) say(v, `${left}s`, VW - 10, 12, 7, '#b8a8d8', 'right');
    }
  };
}

// ── air hockey, in the close-up: the table from above, my end on the left ──
const HT = { X: 16, Y: 20, W: 200, H: 100 };
/** Table units to the close-up, for the player at `side` (the right-hand player sees it turned round). */
const hkXY = (x: number, y: number, side: number) => ({ x: HT.X + (side ? HK.W - x : x) * (HT.W / HK.W), y: HT.Y + (side ? HK.H - y : y) * (HT.H / HK.H) });
const unHk = (px: number, py: number, side: number) => { const x = ((px - HT.X) / HT.W) * HK.W, y = ((py - HT.Y) / HT.H) * HK.H; return side ? [HK.W - x, HK.H - y] : [x, y]; };
/** The puck as it is likely to be now: the last word, carried on by its speed (off the rails), for a moment. */
function puckNow(): number[] | null {
  if (!hkSnap) return null;
  const dt = Math.min(0.12, (performance.now() - hkSnap.got) / 1000);
  let [x, y] = hkSnap.p; const [vx, vy] = hkSnap.p.slice(2);
  x += vx * dt; y += vy * dt;
  const r = HK.PR;
  if (y < r) y = 2 * r - y; if (y > HK.H - r) y = 2 * (HK.H - r) - y;
  return [x, y];
}
/** A mallet as it is likely to be now, between the last two words. */
function malletNow(s: number): number[] | null {
  if (!hkSnap) return null;
  const m = hkSnap.m[s];
  if (!hkPrev) return m;
  const span = Math.max(30, hkSnap.got - hkPrev.got), u = Math.min(1.3, (performance.now() - hkSnap.got) / span);
  const a = hkPrev.m[s];
  return [m[0] + (m[0] - a[0]) * u * 0.5, m[1] + (m[1] - a[1]) * u * 0.5];
}
let hkBg: Pix | null = null;
function hockeyBack() {
  if (hkBg) return hkBg;
  const p = new Pix(VW, VH);
  bands(p, 0, 0, VW - 1, VH - 1, ['#0e0e1a', '#12122a', '#161636'].map((h) => hex(h)));
  for (let y = 0; y < VH; y++) for (let x = 0; x < VW; x++) if (hsh(x, y, 51) < 0.012) p.px(x, y, [hex('#ff4aa8'), hex('#3ad8e8'), hex('#ffd84a')][(x + y) % 3]);
  // the padded rail, pink-edged; the white surface pricked with air holes; the lines
  p.box(HT.X - 8, HT.Y - 8, HT.X + HT.W + 7, HT.Y + HT.H + 7, mat('#2a2a3a', 0.3, '#e8489a'), { tex: 0.08 });
  p.rect(HT.X, HT.Y, HT.X + HT.W - 1, HT.Y + HT.H - 1, hex('#f2f5f8'));
  for (let x = HT.X + 3; x < HT.X + HT.W; x += 5) for (let y = HT.Y + 3; y < HT.Y + HT.H; y += 5) p.px(x, y, hex('#b8c0d0'));
  const mx = HT.X + HT.W / 2;
  p.rect(mx - 1, HT.Y, mx, HT.Y + HT.H - 1, hex('#e8343a'));
  p.fill((x, y) => { const d = Math.hypot(x - mx, y - HT.Y - HT.H / 2); return d > 11 && d < 12.6; }, mx - 14, HT.Y + HT.H / 2 - 14, mx + 14, HT.Y + HT.H / 2 + 14, () => hex('#e8343a'));
  p.rect(mx - 42, HT.Y, mx - 42, HT.Y + HT.H - 1, hex('#4a7ae0')); p.rect(mx + 41, HT.Y, mx + 41, HT.Y + HT.H - 1, hex('#4a7ae0'));
  for (const gx of [HT.X, HT.X + HT.W]) p.fill((x, y) => { const d = Math.hypot(x - gx, y - HT.Y - HT.H / 2); return d > (HK.GOAL / 2) * HT.H + 3 && d < (HK.GOAL / 2) * HT.H + 4.6 && x >= HT.X && x < HT.X + HT.W; }, gx - 30, HT.Y, gx + 30, HT.Y + HT.H, () => hex('#e8343a'));
  for (const gx of [HT.X - 7, HT.X + HT.W + 1]) p.rect(gx, HT.Y + HT.H / 2 - (HK.GOAL / 2) * HT.H, gx + 5, HT.Y + HT.H / 2 + (HK.GOAL / 2) * HT.H, hex('#05050a'));
  hkBg = p;
  return p;
}
function drawHockey(p: Pix, h: Hockey, side: number, mine: number[] | null, t: number): Words {
  p.copy(hockeyBack());
  const k = HT.W / HK.W;
  const puck = hkOn(h) ? puckNow() ?? h.puck : h.puck;
  const mals = [0, 1].map((s) => (s === side && mine ? mine : hkOn(h) ? malletNow(s) ?? h.mal[s] : h.mal[s]));
  if (h.phase !== 'wait' && puck) {
    const q = hkXY(puck[0], puck[1], side), r = HK.PR * k;
    p.oval(q.x + 1, q.y + 2, r, r * 0.8, hex('#000000', 60));
    p.ball(q.x, q.y, r, r, mat('#2a2a32', 0.3, '#0a0a10'));
    p.fill((x, y) => { const d = Math.hypot(x - q.x, y - q.y); return d > r * 0.45 && d < r * 0.65; }, q.x - r, q.y - r, q.x + r, q.y + r, () => hex('#ffd84a'));
  }
  mals.forEach((m, s) => {
    if (!m) return;
    const q = hkXY(m[0], m[1], side), r = HK.MR * k, col = s === side ? '#e8343a' : '#2f7ae0';
    p.oval(q.x + 2, q.y + 2, r, r * 0.85, hex('#000000', 60));
    p.ball(q.x, q.y, r, r, mat(col, 0.3));
    p.ball(q.x, q.y, r * 0.45, r * 0.45, mat(shadeHex(col, 0.25), 0.3), { hi: 'rb', lo: 'tl' });
    p.px(q.x - r * 0.55, q.y - r * 0.55, hex('#ffffff'));
  });
  return (v) => {
    const me = h.score[side], them = h.score[1 - side], foe = h.sides[1 - side];
    say(v, `YOU ${me}`, HT.X, 8, 8, '#ff8a8a');
    say(v, `${them} ${foe ? (foe === HOUSE ? 'HOUSE' : nameOf(foe).toUpperCase().slice(0, 10)) : '…'}`, HT.X + HT.W, 8, 8, '#8ab8ff', 'right');
    say(v, `first to ${HK.TO}`, VW / 2, 8, 6, '#8a8aa8', 'center');
    const big = (s: string, col: string) => say(v, s, VW / 2, HT.Y + HT.H / 2, 18, col, 'center', '#0e0e1a');
    if (h.phase === 'count') { const n = Math.ceil((HK.COUNT - (t - h.at)) / 1000); big(n > 0 ? String(n) : 'GO!', '#ffd84a'); }
    else if (h.phase === 'goal' && t - h.at < 1100) big(h.last === side ? 'GOAL!' : 'THEIRS', h.last === side ? '#8affa0' : '#ff8a8a');
    else if (h.phase === 'done') big(h.win === side ? 'YOU WIN!' : h.win === undefined || h.win < 0 ? 'OVER' : 'YOU LOSE', h.win === side ? '#ffe070' : '#ffffff');
    else if (h.phase === 'wait') say(v, foe ? 'Ready' : 'Waiting for a player…', VW / 2, HT.Y + HT.H / 2, 8, '#3a3a54', 'center', '');
  };
}

// ── the big views: in the room's place, the whole of it (as the house's arcade machine and the game room's games) ──
function full(title: string, _ar: number, body: ReactNode, buttons: ReactNode, foot: string, close: () => void, closeSay: string) {
  return createPortal(
    <div className="gr-overlay funland-full" onClick={(e) => e.stopPropagation()} onPointerDown={(e) => e.stopPropagation()}>
      <div className="gr-box">
        <header className="gr-tabs"><b className="mg-title">{title}</b><span />{buttons}
          <button type="button" onClick={(e) => { e.stopPropagation(); close(); }} title="Back to the boardwalk (Esc)">{closeSay} (Esc)</button></header>
        <div className="gr-fill">{body}</div>
        <p className="funland-foot">{foot}</p>
      </div>
    </div>, document.querySelector('.main-view') ?? document.body);
}
const seaPix = (() => { let p: Pix | null = null; return () => (p ??= new Pix(SEA_W, SEA_H)); })();
const pinPix = (() => { let p: Pix | null = null; return () => (p ??= new Pix(PB_W, PB_H)); })();

// ── the pinball table: the game is played on this page (./arcade-art.ts); the server keeps who is at the table and
// checks and keeps the scores ──
const pin = { g: null as Pin | null, id: 0, last: 0, sent: false, told: 0, toldAt: 0, want: false, touch: new Map<number, 'l' | 'r' | 'pull'>() };
/** Ask for the table (a new game once the server says it is mine). */
function startPin() { pin.want = true; send({ t: 'fit', id: ID, op: 'pin' }); }
function pinKeys(role: 'l' | 'r' | 'pull', down: boolean) {
  const g = pin.g;
  if (!g || g.st === 'over') return;
  if (role === 'pull') { if (down) g.keys.pull = true; else { g.keys.pull = false; launch(g); } return; }
  if (down && !g.keys[role]) flip();
  g.keys[role] = down;
}
/** A finger or the mouse on the table: the left half is the left flipper, the right half the right, the shooter lane
 *  and what is right of it the plunger. */
function pinTouch(id: number, x: number, _y: number, down: boolean) {
  if (down) { const role = x > 168 ? 'pull' : x < 128 ? 'l' : 'r'; pin.touch.set(id, role); pinKeys(role, true); }
  else { const role = pin.touch.get(id); pin.touch.delete(id); if (role) pinKeys(role, false); }
}
function flip() { const k = snd(); if (!k) return; k.burst(k.now, 0.03, 'bandpass', 1800, 0.25); k.tone(k.now, 300, 180, 0.04, 0.08, 'square'); }
function pinSound(e: string) {
  const k = snd(); if (!k) return;
  if (e === 'bump') { k.tone(k.now, 520, 260, 0.08, 0.1, 'square'); k.burst(k.now, 0.05, 'highpass', 2000, 0.2); }
  else if (e === 'sling') k.tone(k.now, 700, 400, 0.05, 0.08, 'square');
  else if (e === 'drop') k.tone(k.now, 260, 120, 0.08, 0.1, 'triangle');
  else if (e === 'lane') [880, 1175].forEach((f, i) => k.tone(k.now + i * 0.06, f, f, 0.08, 0.05, 'square'));
  else if (e === 'saucer') k.burst(k.now, 0.12, 'lowpass', 500, 0.4);
  else if (e === 'launch') k.burst(k.now, 0.15, 'bandpass', 900, 0.3);
  else if (e === 'drain') k.tone(k.now, 200, 70, 0.5, 0.1, 'sawtooth');
  else if (e === 'over') [523, 392, 330, 262].forEach((f, i) => k.tone(k.now + i * 0.14, f, f, 0.14, 0.06, 'square'));
}

// ── the page ──
export function Room({ layout, mini, seated }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Arcade | undefined;
  const me = useStore((s) => s.me);
  const users = useStore((s) => s.users);
  const presence = useStore((s) => (s.me ? s.presence[s.me.id] : undefined));
  useStore((s) => (s.fits.carnival as Carnival | undefined)?.cards[s.me?.id ?? '']?.tickets);
  const [light, setLight] = useState(() => daylight(new Date()));
  const [, tick] = useState(0);
  const [panel, setPanel] = useState<'' | 'counter' | 'board' | 'binoculars' | 'pinball'>('');
  const [bubble, setBubble] = useState<{ text: string; at: number; x: number; y: number } | null>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const seaCv = useRef<HTMLCanvasElement>(null);
  const binoCv = useRef<HTMLCanvasElement>(null);
  const pinCv = useRef<HTMLCanvasElement>(null);
  const boatEl = useRef<HTMLElement>(null);
  const gullEls = useRef<(HTMLElement | null)[]>([]);
  const puckEl = useRef<HTMLElement>(null);
  const malEls = useRef<(HTMLElement | null)[]>([]);
  const clawEl = useRef<HTMLDivElement>(null);
  const ballEls = useRef<(HTMLElement | null)[]>([]);
  const drag = useRef<{ x: number; y: number; id: number } | null>(null);
  const pointer = useRef<{ x: number; y: number; hist: { x: number; y: number; t: number }[]; sent: number; still: boolean } | null>(null);
  const started = useRef('');
  /** The gulls: perched, or flying off (since), away, or coming back. */
  const gulls = useRef((T.gulls as number[][]).map((_, i) => ({ state: 'perch' as 'perch' | 'off' | 'away' | 'back', at: performance.now() - i * 3000, cry: 0, look: 0 })));

  useEffect(() => {
    const t = window.setInterval(() => tick((n) => n + 1), 250);
    const l = window.setInterval(() => setLight(daylight(new Date())), 30_000);
    return () => { window.clearInterval(t); window.clearInterval(l); };
  }, []);
  useEffect(() => { if (st?.now && !skews.length) heardNow(st.now); }, [st]);
  const dusk = Math.min(0.82, (1 - light) * 0.82), night = 1 - light;
  const lit = dusk > 0.05;
  useEffect(() => {
    const c = [31, 58, 74].map((v, i) => Math.round(v + ([6, 10, 26][i] - v) * dusk));
    document.documentElement.style.setProperty('--arcade-bg', `rgb(${c.join(',')})`);
    return () => { document.documentElement.style.removeProperty('--arcade-bg'); };
  }, [dusk]);

  // stood at a game's spot with no go of mine: a go (once each time I arrive); walked off mid-go: it is over
  const game = mini ? null : myGame();
  useEffect(() => {
    if (mini || !me) return;
    const id = window.setInterval(() => {
      const g = myGame(), s = arcade();
      if (!g || !s) { started.current = ''; return; }
      // (still at the hockey table after a match given up or a wait timed out: back on my end, every few seconds)
      if (started.current === g && (g === 'hk0' || g === 'hk1') && !hkOn(s.hk) && s.hk.sides[g === 'hk0' ? 0 : 1] !== me.id && s.hk.sides[g === 'hk0' ? 1 : 0] !== me.id
        && performance.now() - hkJoinAt > 3000) started.current = '';
      if (started.current === g) return;
      started.current = g;
      const lane = laneOf(g);
      if (lane >= 0) {
        const go = s.lanes[lane];
        if (go && go.by !== me.id && !go.end) { toast(`${nameOf(go.by)} is playing that lane: wait your turn.`); return; }
        if (!go || go.by !== me.id || go.end) send({ t: 'fit', id: ID, op: 'skee', lane });
      } else if (g === 'claw') {
        const c = s.claw;
        if (c && c.by !== me.id && (!c.end || now() < c.end)) { toast(`${nameOf(c.by)} is at the claw: wait your turn.`); return; }
        if (!c || c.by !== me.id || (c.end && now() >= c.end)) send({ t: 'fit', id: ID, op: 'claw' });
      } else {
        const side = g === 'hk0' ? 0 : 1;
        if (s.hk.sides[side] !== me.id) { send({ t: 'fit', id: ID, op: 'hkjoin', side }); hkJoinAt = performance.now(); }
      }
    }, 200);
    return () => window.clearInterval(id);
  }, [mini, me?.id]);
  // walked away from a lane or the claw mid-go: put it away
  const myLaneNow = st && me ? st.lanes.findIndex((g) => !!g && g.by === me.id && !g.end) : -1;
  const myClawNow = !!(st && me && st.claw && st.claw.by === me.id && st.claw.drop == null);
  const mySide = st && me ? st.hk.sides.indexOf(me.id) : -1;
  useEffect(() => {
    if (mini) return;
    const away = () => {
      const n = mySeat();
      if (myLaneNow >= 0 && n !== LANE_T[myLaneNow].spot) return 'quit';
      if (myClawNow && n !== CLAW_T.spot) return 'quit';
      if (mySide >= 0 && n !== HK_T.spots[mySide]) return 'hkleave';
      return '';
    };
    if (!away()) return;
    const t = window.setTimeout(() => { const op = away(); if (op) send({ t: 'fit', id: ID, op }); }, 1200);
    return () => window.clearTimeout(t);
  }, [myLaneNow, myClawNow, mySide, mini, presence?.floor, presence?.at?.seat]);

  // the keys: Space holds the claw's button (or asks for another go), Esc steps away
  useEffect(() => {
    if (mini || !game) return;
    const skip = (e: KeyboardEvent) => !!(e.target as HTMLElement | null)?.closest?.('input, textarea, select, [contenteditable]') || e.ctrlKey || e.metaKey || e.altKey;
    const down = (e: KeyboardEvent) => {
      if (skip(e)) return;
      if (e.code === 'Space') {
        e.preventDefault(); e.stopPropagation();
        if (e.repeat) return;
        if (game === 'claw') clawDown();
        else again(game);
      } else if (e.key === 'Escape') { e.preventDefault(); stepAway(game); }
    };
    const up = (e: KeyboardEvent) => { if (e.code === 'Space' && game === 'claw' && !skip(e)) { e.preventDefault(); clawUp(); } };
    window.addEventListener('keydown', down, true); window.addEventListener('keyup', up, true);
    return () => { window.removeEventListener('keydown', down, true); window.removeEventListener('keyup', up, true); };
  }, [game, mini]);
  // the panels: shut by Esc or a click anywhere else (the big views: by Esc or their own button)
  const closePin = () => { if (pin.g && pin.g.st !== 'over') send({ t: 'fit', id: ID, op: 'pinquit', n: pin.id }); pin.g = null; pin.want = false; setPanel(''); };
  const closeRef = useRef(closePin);
  closeRef.current = closePin;
  useEffect(() => {
    if (!panel) return;
    const shut = () => { if (panel === 'pinball') closeRef.current(); else setPanel(''); };
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); shut(); } };
    const down = (e: PointerEvent) => { const el = e.target as HTMLElement | null; if (!el?.closest?.('.arcade-panel, .arcade-panelhot, .funland-full')) shut(); };
    window.addEventListener('keydown', key, true); window.addEventListener('pointerdown', down, true);
    return () => { window.removeEventListener('keydown', key, true); window.removeEventListener('pointerdown', down, true); };
  }, [panel]);
  // at the pinball table: its keys are the table's (and nothing else's) while it is open
  useEffect(() => {
    if (panel !== 'pinball' || mini) return;
    const role = (e: KeyboardEvent): 'l' | 'r' | 'pull' | null => {
      const k = e.key.toLowerCase();
      if (k === 'z' || k === 'arrowleft' || e.code === 'ShiftLeft') return 'l';
      if (k === '/' || k === 'arrowright' || e.code === 'ShiftRight') return 'r';
      if (e.code === 'Space' || k === 'arrowdown') return 'pull';
      return null;
    };
    const skip = (e: KeyboardEvent) => !!(e.target as HTMLElement | null)?.closest?.('input, textarea, select, [contenteditable]') || e.ctrlKey || e.metaKey || e.altKey;
    const down = (e: KeyboardEvent) => {
      if (skip(e)) return;
      if (e.key === 'Enter') { e.preventDefault(); e.stopPropagation(); if (!pin.g || pin.g.st === 'over') startPin(); return; }
      const r = role(e);
      if (!r) return;
      e.preventDefault(); e.stopPropagation();
      if (!e.repeat) pinKeys(r, true);
    };
    const up = (e: KeyboardEvent) => { const r = role(e); if (!r || skip(e)) return; e.preventDefault(); e.stopPropagation(); pinKeys(r, false); };
    window.addEventListener('keydown', down, true); window.addEventListener('keyup', up, true);
    return () => { window.removeEventListener('keydown', down, true); window.removeEventListener('keyup', up, true); };
  }, [panel, mini]);
  // the server has given me the table: a new game
  const pinGo = st?.pin;
  useEffect(() => {
    if (!pinGo || !me || pinGo.by !== me.id || !pin.want || pin.id === pinGo.id) return;
    pin.g = newPin(); pinNow.g = pin.g; pin.id = pinGo.id; pin.sent = false; pin.told = 0; pin.toldAt = 0; pin.want = false;
  }, [pinGo?.id, pinGo?.by, me?.id]);
  // out of the arcade: the view shuts
  useEffect(() => { if (panel === 'pinball' && presence?.floor !== ID) closeRef.current(); }, [presence?.floor, panel]);

  // every frame: the sea, the boat, the gulls, the balls on the lanes, the claw, the puck, the close-up
  useEffect(() => {
    let raf = 0, lastT = 0, lastSea = 0;
    const loop = (tm: number) => {
      raf = requestAnimationFrame(loop);
      if (mini && tm - lastT < 150) return;
      lastT = tm;
      const s = arcade();
      if (!s) return;
      const t = now(), pn = performance.now(), nightNow = 1 - daylight(new Date());
      // the sea: glints drifting on the swell, the foam at the piles, the pier's lamps on the water at night (8 a second)
      const sc = seaCv.current;
      if (sc && tm - lastSea > 120) {
        lastSea = tm;
        const g = sc.getContext('2d');
        if (g) {
          const W = sc.width, H = sc.height;
          g.clearRect(0, 0, W, H);
          const n = nightNow > 0.5 ? 50 : 110;
          for (let k = 0; k < n; k++) {
            const sp = 3 + (k % 7);
            const x = Math.floor((k * 97 + (t / 1000) * sp) % (W + 8)) - 4, y = (k * 37 + Math.floor(k / 7)) % H;
            const a = 0.5 + 0.5 * Math.sin(t / (300 + (k % 5) * 90) + k);
            if (a < 0.35) continue;
            g.fillStyle = nightNow > 0.5 ? `rgba(255,236,170,${(a * 0.55).toFixed(2)})` : `rgba(235,250,255,${(a * 0.8).toFixed(2)})`;
            g.fillRect(x, y, 1 + (k % 3), 1);
          }
          for (let x = 0; x < 238; x++) {
            const f = Math.sin(x / 5 + t / 420) + Math.sin(x / 11 - t / 700);
            if (f > 0.9) { g.fillStyle = 'rgba(230,246,250,0.75)'; g.fillRect(x, H - 6 + Math.round(Math.sin(t / 500 + x / 9)), 1, 1); }
          }
          if (nightNow > 0.4) for (const [lx, ly] of T.pierLamps as number[][]) {
            for (let y = ly + 4; y < Math.min(H, ly + 26); y += 2) { const w = Math.max(1, 3 - (y - ly) / 9); g.fillStyle = `rgba(255,230,150,${(0.5 - (y - ly) / 60).toFixed(2)})`; g.fillRect(Math.round(lx + Math.sin(y * 1.7 + t / 260) * 1.5 - w / 2), y, w, 1); }
          }
        }
      }
      // the boat, sailing slowly across (by the clock, so everybody sees it in the same place)
      if (boatEl.current) { const u = ((Date.now() / 1000) % 150) / 150; boatEl.current.style.transform = `translate(${Math.round(560 - u * 620)}px, ${Math.round(22 + Math.sin(u * 30) * 0.8)}px)`; }
      // the gulls
      gulls.current.forEach((gl, i) => {
        const el = gullEls.current[i];
        if (!el) return;
        const [px, py] = (T.gulls as number[][])[i], e = pn - gl.at;
        if (gl.state === 'perch' && !mini && Math.random() < 0.0004) { gl.state = 'off'; gl.at = pn; }
        if (gl.state === 'off' && e > 2600) { gl.state = 'away'; gl.at = pn; }
        if (gl.state === 'away' && e > 18000 + i * 7000) { gl.state = 'back'; gl.at = pn; }
        if (gl.state === 'back' && e > 2600) { gl.state = 'perch'; gl.at = pn; }
        let x = px - GULL_W / 2, y = py - GULL_H + 1, f = 0;
        if (gl.state === 'perch') { f = pn < gl.cry ? 4 : (Math.floor(pn / 1700 + i * 3) % 5 === 0 ? 1 : 0); }
        else if (gl.state === 'away') { el.style.opacity = '0'; return; }
        else {
          const u = Math.min(1, (pn - gl.at) / 2600), w = gl.state === 'off' ? u : 1 - u;
          x += (i % 2 ? 1 : -1) * w * 90; y -= w * 70 + Math.sin(w * Math.PI) * 10;
          f = Math.floor(pn / 110) % 2 ? 2 : 3;
        }
        el.style.opacity = '1';
        el.style.transform = `translate(${Math.round(x)}px, ${Math.round(y)}px) scaleX(${gl.state === 'back' ? (i % 2 ? 1 : -1) : i % 2 ? -1 : 1})`;
        el.style.backgroundPosition = `${-f * GULL_W}px 0`;
      });
      // the balls on the lanes, rolling up them (for everybody)
      LANE_T.forEach((ln, k) => {
        const el = ballEls.current[k], go = s.lanes[k];
        const b = go?.balls[go.balls.length - 1];
        if (!el) return;
        if (!b || t < b.at || t > b.at + SKEE.ROLL + SKEE.HOP) { el.style.display = 'none'; }
        else {
          const e = t - b.at, [lx, ly, lw, lh] = ln.lane;
          let x = lx + lw / 2, y = ly + lh;
          if (b.kind === 'short') { const u = Math.min(1, e / (SKEE.ROLL + 300)), z = Math.sin(u * Math.PI) * 0.7; y = ly + lh - z * lh; }
          else if (e < SKEE.ROLL) { const u = e / SKEE.ROLL, z = 1 - (1 - u) * (1 - u); y = ly + lh - z * lh; x += Math.tan(b.a) * z * lw * 0.6; }
          else { const u = (e - SKEE.ROLL) / SKEE.HOP; const tx = ln.target[0] + ln.target[2] / 2 + b.x * ln.target[2], ty = ln.target[1] + ln.target[3] * (1 - Math.min(1, b.y) * 0.85); x = lx + lw / 2 + (tx - lx - lw / 2) * u; y = ly + (ty - ly) * u - Math.sin(u * Math.PI) * 5; }
          el.style.display = '';
          el.style.transform = `translate(${(Math.max(lx, Math.min(lx + lw, x)) - 1.5).toFixed(1)}px, ${(y - 1.5).toFixed(1)}px)`;
        }
        if (b && !heard.has(`b${go!.id}:${b.at}`) && !mini && here()) { heard.add(`b${go!.id}:${b.at}`); rumble(); clunk(skeeDone(b) - t - (b.kind === 'short' ? 0 : SKEE.DROP), b.pts >= 50); }
      });
      // the claw in the machine
      const ce = clawEl.current;
      if (ce) {
        const c = s.claw ? myClawPos(s.claw, t) : clawAt(null, t);
        const [gx, gy, gw, gh] = CLAW_T.glass;
        const x = gx + 3 + c.x * (gw - 9), top = gy + 1 + (1 - c.y) * 3, drop = c.z * (gh - 16);
        ce.style.transform = `translate(${x.toFixed(1)}px, ${top.toFixed(1)}px)`;
        (ce.firstChild as HTMLElement).style.height = `${(3 + drop).toFixed(1)}px`;
        (ce.lastChild as HTMLElement).style.transform = `translateY(${(3 + drop).toFixed(1)}px)`;
        (ce.lastChild as HTMLElement).className = `arcade-clawhead${c.open > 0.5 ? ' open' : ''}`;
        if (s.claw?.drop != null && s.claw.res && !heard.has(`c${s.claw.id}`) && !mini && here()) { heard.add(`c${s.claw.id}`); whirr(); }
      }
      // the puck and the mallets on the table
      const h = s.hk;
      const on = hkOn(h);
      const pk = on ? puckNow() ?? h.puck : h.puck;
      const [sx, sy, sw, shh] = HK_T.surf;
      if (puckEl.current) {
        puckEl.current.style.display = h.phase === 'wait' ? 'none' : '';
        puckEl.current.style.transform = `translate(${(sx + (pk[0] / HK.W) * sw - 1.5).toFixed(1)}px, ${(sy + (pk[1] / HK.H) * shh - 1.2).toFixed(1)}px)`;
      }
      malEls.current.forEach((el, side) => {
        if (!el) return;
        const mm = (side === mySide && pointer.current && on ? mineAt(side) : null) ?? (on ? malletNow(side) : null) ?? h.mal[side];
        el.style.transform = `translate(${(sx + (mm[0] / HK.W) * sw - 2.5).toFixed(1)}px, ${(sy + (mm[1] / HK.H) * shh - 2).toFixed(1)}px)`;
      });
      // the clacks of the puck, for everybody here
      if (on && hkSnap && hkPrev && !mini && here()) {
        const v0 = Math.hypot(hkSnap.p[2], hkSnap.p[3]);
        const key = `h${hkSnap.id}:${hkSnap.at}`;
        if (!heard.has(key)) { heard.add(key); if (Math.abs(v0 - lastPuckV) > 0.5) clack(v0 / 2); lastPuckV = v0; }
      }
      if (heard.size > 400) heard.clear();
      // my close-up, in the room's place
      const cv = canvas.current, gm = myGame();
      if (cv && gm && !mini) {
        const p = viewPix(), lane = laneOf(gm);
        const words = lane >= 0 ? (() => { const go = s.lanes[lane]; return drawSkee(p, go && go.by === myId() ? go : null, t, drag.current); })()
          : gm === 'claw' ? drawClaw(p, s, s.claw, t)
            : (() => { const side = gm === 'hk0' ? 0 : 1; const w = drawHockey(p, h, side, mySide === side && pointer.current && on ? mineAt(side) : null, t); sendMallet(side); return w; })();
        const v = show(cv, p, '#0a0614');
        if (v) words(v);
      }
      // the binoculars' view
      const bc = binoCv.current;
      if (bc && !mini) { const p = seaPix(); drawSeascape(p, Date.now(), 1 - nightNow); show(bc, p, '#0c0a08'); }
      // the pinball table: played here, on my own clock
      const pc = pinCv.current, g = pin.g;
      if (pc && g && !mini) {
        const dt = Math.min(0.05, (tm - (pin.last || tm)) / 1000);
        pin.last = tm;
        const n = Math.max(1, Math.ceil(dt / (1 / 480)));
        for (let k = 0; k < n; k++) stepPin(g, dt / n);
        for (const e of g.events.splice(0)) pinSound(e);
        if (g.st === 'over' && !pin.sent) { pin.sent = true; send({ t: 'fit', id: ID, op: 'pinend', n: pin.id, score: g.score }); }
        else if (g.score !== pin.told && performance.now() - pin.toldAt > 1000) { pin.told = g.score; pin.toldAt = performance.now(); send({ t: 'fit', id: ID, op: 'pinup', n: pin.id, score: g.score }); }
        const p = pinPix();
        const words = drawPin(p, g, leaders(s.cards).pin.slice(0, 6).map(([id, c]) => ({ name: nameOf(id), score: c.pin })));
        const v = show(pc, p, '#0a0614');
        if (v) words(v);
      } else pin.last = 0;
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [mini, mySide]);

  // my mallet: where the pointer is on my half (table units), and telling the server a few times a second
  function mineAt(side: number): number[] | null {
    const p = pointer.current;
    if (!p) return null;
    const [x, y] = unHk(p.x, p.y, side);
    return hkClamp(side, x, y);
  }
  function sendMallet(side: number) {
    const p = pointer.current, s = arcade();
    if (!p || !s || !hkOn(s.hk) || s.hk.sides[side] !== myId()) return;
    const pn = performance.now();
    if (pn - p.sent < 125) return;
    const m = mineAt(side);
    if (!m) return;
    const old = p.hist.find((q) => pn - q.t <= 120) ?? p.hist[0];
    let vx = 0, vy = 0;
    if (old && pn - old.t > 10) { const [ox, oy] = hkClamp(side, ...(unHk(old.x, old.y, side) as [number, number])); vx = (m[0] - ox) / ((pn - old.t) / 1000); vy = (m[1] - oy) / ((pn - old.t) / 1000); }
    const still = Math.hypot(vx, vy) < 0.05;
    if (still && p.still) return;                               // (nothing new to say)
    p.still = still; p.sent = pn;
    send({ t: 'fit', id: ID, op: 'mal', x: Math.round(m[0] * 1000) / 1000, y: Math.round(m[1] * 1000) / 1000, vx: Math.round(vx * 100) / 100, vy: Math.round(vy * 100) / 100 });
  }

  if (!st) return null;
  const t = now();
  const lead = leaders(st.cards);
  const tickets = myTickets();
  const hole = (x: number, y: number, rx: number, ry: number, inner = 0) => `radial-gradient(${rx}px ${ry}px at ${x + DUSK_OVER}px ${y + DUSK_OVER}px, rgba(0,0,0,${inner}) 0%, rgba(0,0,0,${0.35 + inner * 0.5}) 45%, #000 100%)`;
  const holes = [...layout.lights.map((l) => hole(l.x, l.y, l.rx * 1.15, l.ry * 1.15, 0.25)), hole(382, 165, 150, 100, 0.45)].join(', ');
  const short = (id: string, n = 7) => (users[id]?.name ?? st.cards[id]?.name ?? '?').slice(0, n);

  // clicks
  const toSpot = (g: Game, hint: string) => (e: ReactMouseEvent) => {
    e.stopPropagation();
    const n = SPOT[g];
    if (seated[n] && mySeat() !== n) return toast('Somebody is up there already.');
    if (mySeat() === n) { started.current = ''; return; }
    started.current = '';
    const q = SEATS[n];
    send({ t: 'place', place: 'here', x: q.x, y: q.y, seat: `b${n}` });
    toast(hint);
  };
  const toLane = (k: number) => (e: ReactMouseEvent) => {
    const go = st.lanes[k];
    if (go && !go.end && go.by !== me?.id) { e.stopPropagation(); return toast(`${nameOf(go.by)} is playing that lane.`); }
    toSpot(`skee${k}` as Game, 'Up to the skee-ball: drag the ball back and let go. Nine balls.')(e);
  };
  const toHockey = (e: ReactMouseEvent) => {
    const free = [0, 1].filter((s) => !seated[HK_T.spots[s]] || mySeat() === HK_T.spots[s]);
    if (!free.length) { e.stopPropagation(); return toast('Both ends are taken.'); }
    const r = (e.currentTarget as HTMLElement).getBoundingClientRect(), right = e.clientX > r.left + r.width / 2;
    const side = free.includes(right ? 1 : 0) ? (right ? 1 : 0) : free[0];
    toSpot(`hk${side}` as Game, hkOn(st.hk) ? 'A match is on: you can wait at the end for the next.' : 'To the air hockey: wait for a friend at the other end, or play the house.')(e);
  };
  const walkTo = (p: number[]) => { const at = me ? drawn.get(me.id) : undefined; if (!at || Math.hypot(at.x - p[0], at.y - p[1]) > 20) send({ t: 'place', place: 'here', x: p[0], y: p[1] }); };
  const say = (text: string, x: number, y: number) => setBubble({ text, at: performance.now(), x, y });
  const clickGull = (i: number) => (e: ReactMouseEvent) => {
    e.stopPropagation();
    const gl = gulls.current[i];
    if (gl.state !== 'perch') return;
    gl.cry = performance.now() + 500; squawk();
    window.setTimeout(() => { gl.state = 'off'; gl.at = performance.now(); }, 450);
  };
  const clickFaces = (e: ReactMouseEvent) => {
    e.stopPropagation();
    const spots = (T.faces.seats ?? []) as number[];
    const n = spots.find((k) => !seated[k]) ?? spots[0];
    if (n !== undefined) { const q = SEATS[n]; send({ t: 'place', place: 'here', x: q.x, y: q.y, seat: `b${n}` }); }
  };
  const clickClerk = (e: ReactMouseEvent) => {
    e.stopPropagation();
    walkTo(T.counter.spot);
    setPanel((p) => (p === 'counter' ? '' : 'counter'));
  };
  const clickChange = (e: ReactMouseEvent) => { e.stopPropagation(); walkTo([T.change.box[0] + 8, T.change.box[1] + 48]); whirr(); };
  const clickPinball = (e: ReactMouseEvent) => {
    e.stopPropagation();
    if (st.pin && st.pin.by !== me?.id) return toast(`${nameOf(st.pin.by)} is playing the pinball: wait your turn.`);
    walkTo(T.pinball.spot); clack(); setPanel('pinball'); startPin();
  };
  const clickUpright = (e: ReactMouseEvent) => { e.stopPropagation(); useStore.setState({ view: { kind: 'arcade' } }); };
  const clickBino = (e: ReactMouseEvent) => { e.stopPropagation(); walkTo(T.binoculars.spot); setPanel((p) => (p === 'binoculars' ? '' : 'binoculars')); };

  // the close-up's pointer: rolling a skee-ball, the claw's button, my mallet
  const inView = (e: ReactPointerEvent<HTMLCanvasElement>) => pointIn(e.currentTarget, { w: VW, h: VH }, e.clientX, e.clientY);
  const viewDown = (e: ReactPointerEvent<HTMLCanvasElement>) => {
    e.stopPropagation();
    const s = arcade(), gm = myGame();
    if (!s || !gm) return;
    const p = inView(e), lane = laneOf(gm);
    if (lane >= 0) {
      const go = s.lanes[lane];
      if (!go || go.by !== myId() || go.end) { if (!go || go.end || go.by === myId()) send({ t: 'fit', id: ID, op: 'skee', lane }); return; }
      const lastB = go.balls[go.balls.length - 1];
      if (go.balls.length >= SKEE.BALLS || (lastB && now() < skeeDone(lastB) - 150) || Math.hypot(p.x - REST.x, p.y - REST.y) > 16) return;
      drag.current = { x: p.x, y: p.y, id: e.pointerId };
      e.currentTarget.setPointerCapture(e.pointerId);
    } else if (gm === 'claw') { e.currentTarget.setPointerCapture(e.pointerId); clawDown(); }
    else { pointer.current = { x: p.x, y: p.y, hist: [{ x: p.x, y: p.y, t: performance.now() }], sent: 0, still: false }; }
  };
  const viewMove = (e: ReactPointerEvent<HTMLCanvasElement>) => {
    const p = inView(e), gm = myGame();
    if (drag.current && drag.current.id === e.pointerId) {
      const dx = p.x - REST.x, dy = Math.max(-6, p.y - REST.y), d = Math.hypot(dx, dy), k = d > PULL * 1.05 ? (PULL * 1.05) / d : 1;
      drag.current = { ...drag.current, x: REST.x + dx * k, y: REST.y + dy * k };
    } else if (gm === 'hk0' || gm === 'hk1') {
      const pn = performance.now(), cur = pointer.current ?? { x: p.x, y: p.y, hist: [], sent: 0, still: false };
      cur.x = p.x; cur.y = p.y; cur.hist.push({ x: p.x, y: p.y, t: pn });
      while (cur.hist.length > 2 && pn - cur.hist[0].t > 200) cur.hist.shift();
      pointer.current = cur;
    }
  };
  const viewUp = (e: ReactPointerEvent<HTMLCanvasElement>) => {
    const gm = myGame();
    if (gm === 'claw') { clawUp(); return; }
    const d = drag.current;
    if (!d || d.id !== e.pointerId) return;
    drag.current = null;
    const lane = laneOf(gm);
    const px = (d.x - REST.x) / PULL, py = (d.y - REST.y) / PULL;
    if (lane < 0 || Math.hypot(px, py) < SKEE.MIN || py <= 0) return;           // (a little tug is taken back)
    send({ t: 'fit', id: ID, op: 'roll', lane, px: Math.round(px * 1000) / 1000, py: Math.round(py * 1000) / 1000 });
  };

  const viewGame = game;
  const myCard = me ? st.cards[me.id] : undefined;
  const lit2 = (k: number) => Math.min(1, dusk * k);

  return (
    <>
      {/* the sea moving, the boat (cut to where the sea shows) */}
      <div className="arcade-sea" style={{ ...box(T.sea), zIndex: 1 }}>
        <canvas ref={seaCv} width={T.sea[2]} height={T.sea[3]} style={{ width: T.sea[2], height: T.sea[3] }} />
        <i ref={boatEl} className="arcade-boat" style={{ width: BOAT_W, height: BOAT_H, backgroundSize: `${BOAT_W}px ${BOAT_H}px` }} />
      </div>
      {/* the gulls on the rail */}
      {(T.gulls as number[][]).map((_, i) => (
        <i key={i} ref={(el) => { gullEls.current[i] = el; }} className="arcade-gull" title="A gull: click to shoo it" onClick={clickGull(i)}
          style={{ width: GULL_W, height: GULL_H, backgroundSize: `${GULL_W * 5}px ${GULL_H}px`, zIndex: 62, cursor: mini ? undefined : 'pointer', pointerEvents: mini ? 'none' : undefined }} />
      ))}
      {/* skee-ball: each lane's score, the ball on its way */}
      {LANE_T.map((ln, k) => {
        const go = st.lanes[k];
        const idle = !go;
        return (
          <span key={k}>
            <b className={`arcade-skeescore${idle ? ' idle' : ''}`} style={{ ...box(ln.score), zIndex: 10 }}>{idle ? 'PLAY' : String(go.score).padStart(3, '0')}</b>
            <i ref={(el) => { ballEls.current[k] = el; }} className="arcade-skeeball" style={{ display: 'none', zIndex: 150 }} />
            {go && !go.end && <b className="arcade-skeewho" style={{ left: ln.box[0] + ln.box[2] / 2, top: ln.box[1] - 7, zIndex: 3300 }}>{short(go.by, 6)}</b>}
          </span>
        );
      })}
      {/* the claw machine: the plush heaped inside, the claw */}
      <div className="arcade-clawbox" style={{ ...box(CLAW_T.glass), zIndex: 30 }}>
        {[...st.pile.map((p, i) => ({ p, i }))].sort((a, b) => b.p.y - a.p.y).map(({ p, i }) => {
          const [, , gw, gh] = CLAW_T.glass;
          const c = st.claw, res = c?.res, dropT = c?.drop != null ? t - c.drop : -1;
          if (res && res.i === i && res.kind === 'win' && dropT > CLAW.DOWN + CLAW.CLOSE) return null;
          const pl = PLUSH[p.k];
          return <i key={i} className="arcade-plush" style={{ left: 2 + p.x * (gw - 7), top: gh - 4 - p.y * 9, background: pl.col[0], borderColor: pl.col[1], zIndex: Math.round(100 - p.y * 50) }} />;
        })}
      </div>
      <div ref={clawEl} className="arcade-claw" style={{ zIndex: 31 }}><i /><i className="arcade-clawhead" /></div>
      {/* the air hockey table: the puck, the mallets, the score */}
      <i ref={puckEl} className="arcade-puck" style={{ zIndex: HK_T.z + 1 }} />
      {[0, 1].map((s) => <i key={s} ref={(el) => { malEls.current[s] = el; }} className={`arcade-mallet s${s}`} style={{ zIndex: HK_T.z + 2 }} />)}
      {performance.now() - hkGoalAt < 900 && <i className="arcade-hkflash" style={{ ...box(HK_T.surf), zIndex: HK_T.z + 3 }} />}
      {HK_T.score.map((r, s) => <b key={s} className={`arcade-hkscore s${s}`} style={{ ...box(r), zIndex: HK_T.z }}>{st.hk.phase === 'wait' ? '-' : st.hk.score[s]}</b>)}
      {hkOn(st.hk) && <b className="arcade-skeewho" style={{ left: HK_T.box[0] + HK_T.box[2] / 2, top: HK_T.box[1] - 8, zIndex: 3300 }}>{`${st.hk.sides[0] === HOUSE ? 'House' : short(st.hk.sides[0], 6)} v ${st.hk.sides[1] === HOUSE ? 'House' : short(st.hk.sides[1], 6)}`}</b>}
      {/* the cabinets' screens, the pinball's lights, the neon */}
      {(T.uprights as { screen: number[]; col: string }[]).map((u, k) => <i key={k} className={`arcade-screen k${k}`} style={{ ...box(u.screen), zIndex: 12 }} />)}
      <i className="arcade-pinlights" style={{ ...box(T.pinball.art), zIndex: T.pinball.z }} />
      {/* the clerk behind the prize counter (the counter is drawn in front of them) */}
      <Npc who={CLERK_LOOK} x={T.counter.clerk[0]} y={T.counter.clerk[1]} z={T.counter.z} row="idle" frames={2} ms={900}
        title={mini ? undefined : `The prize counter's clerk: a word (you have ${tickets} tickets)`} onClick={mini ? undefined : clickClerk} />
      {/* who is at the pinball table */}
      {st.pin && <b className="arcade-skeewho" style={{ left: T.pinball.box[0] + T.pinball.box[2] / 2, top: T.pinball.box[1] - 8, zIndex: 3300 }}>{`${short(st.pin.by, 6)} ${st.pin.score}`}</b>}
      {/* the board of high scores */}
      <div className={`arcade-board${lit ? ' lit' : ''}`} style={{ ...box(T.board.panel), zIndex: lit ? 2984 : T.board.z }}>
        <span><em>SKEE</em>{lead.skee[0] ? <>{short(lead.skee[0][0])}<b>{lead.skee[0][1].skee}</b></> : <s>-</s>}</span>
        <span><em>CLAW</em>{lead.claw[0] ? <>{short(lead.claw[0][0])}<b>{clawWon(lead.claw[0][1])}</b></> : <s>-</s>}</span>
        <span><em>PUCK</em>{lead.hk[0] ? <>{short(lead.hk[0][0])}<b>{lead.hk[0][1].hkWins + lead.hk[0][1].hkHouse}</b></> : <s>-</s>}</span>
        <span><em>PINB</em>{lead.pin[0] ? <>{short(lead.pin[0][0])}<b>{lead.pin[0][1].pin}</b></> : <s>-</s>}</span>
      </div>
      {/* somebody's word */}
      {bubble && performance.now() - bubble.at < 6000 && <b className="arcade-bubble" style={{ left: bubble.x, top: bubble.y, zIndex: 3500 }}>{bubble.text}</b>}
      {/* night: dark, with the lamps' pools and the hall let through; the bulbs, the neon, the screens */}
      <i className="arcade-dusk" style={{ inset: -DUSK_OVER, opacity: dusk, zIndex: 2980, maskImage: holes, WebkitMaskImage: holes } as CSSProperties} />
      {lit && (
        <div className="arcade-bulbs" style={{ zIndex: 2984, opacity: lit2(2.2) }}>
          {(T.bulbs as number[][]).map(([x, y], j) => <i key={j} style={{ left: x - 1, top: y - 1, animationDelay: `${-((j % 6) * 0.2).toFixed(1)}s` }} />)}
        </div>
      )}
      {night > 0.3 && (T.lamps as number[][]).map(([x, y], j) => <i key={`g${j}`} className="arcade-glow" style={{ left: x - 12, top: y - 9, width: 24, height: 18, zIndex: 2982, opacity: Math.min(1, (night - 0.3) * 2) }} />)}
      {night > 0.4 && (T.pierLamps as number[][]).map(([x, y], j) => <i key={`p${j}`} className="arcade-pierlamp" style={{ left: x - 1.5, top: y - 1.5, zIndex: 2983, opacity: Math.min(1, (night - 0.4) * 2) }} />)}
      {night > 0.3 && (T.windows as number[][]).map((r, j) => <i key={`w${j}`} className="arcade-window" style={{ ...box(r), zIndex: 2983, opacity: Math.min(0.7, (night - 0.3) * 1.4) }} />)}
      {lit && (T.sign.words as number[][]).map((r, j) => <i key={`s${j}`} className={`arcade-signword k${j}`} style={{ ...box(r), zIndex: 2985, opacity: lit2(1.6) }} />)}
      {lit && [...(T.relit as number[][]), ...(T.sign.words as number[][])].map((r, j) => <i key={`r${j}`} className="arcade-relit" style={{ ...box(r), backgroundPosition: `${-r[0]}px ${-r[1]}px`, zIndex: 2986, opacity: lit2(1.8) }} />)}
      {lit && (T.uprights as { screen: number[] }[]).map((u, k) => <i key={`u${k}`} className="arcade-screenglow" style={{ left: u.screen[0] - 6, top: u.screen[1] - 6, width: u.screen[2] + 12, height: u.screen[3] + 12, zIndex: 2984, opacity: lit2(1.5) }} />)}
      {st.last && t - st.lastAt < 7000 && <b className="arcade-last" style={{ zIndex: 3500 }}>{st.last}</b>}
      {/* what can be clicked */}
      {!mini && <>
        {LANE_T.map((ln, k) => <i key={k} className="arcade-hot" title={`Skee-ball, lane ${k + 1}: walk up and roll (nine balls)`} style={{ ...box(ln.box), zIndex: 2991 }} onClick={toLane(k)} />)}
        <i className="arcade-hot" title="The claw machine: walk up and have a go" style={{ ...box(CLAW_T.box), zIndex: 2991 }} onClick={(e) => { const c = st.claw; if (c && c.by !== me?.id && (!c.end || t < c.end)) { e.stopPropagation(); return toast(`${nameOf(c.by)} is at the claw.`); } toSpot('claw', 'Up to the claw: hold to move it right, then hold to move it back. Let go and it drops.')(e); }} />
        <i className="arcade-hot" title="Air hockey: walk up to an end (first to seven, against a friend or the house)" style={{ ...box(HK_T.box), zIndex: 2991 }} onClick={toHockey} />
        {(T.uprights as { box: number[] }[]).map((u, k) => <i key={k} className="arcade-hot" title="An arcade cabinet: play the house's arcade games" style={{ ...box(u.box), zIndex: 2991 }} onClick={clickUpright} />)}
        <i className="arcade-hot" title="The pinball table: play it (three balls, the best scores kept)" style={{ ...box(T.pinball.box), zIndex: 2991 }} onClick={clickPinball} />
        <i className="arcade-hot" title="The change machine" style={{ ...box(T.change.box), zIndex: 2991 }} onClick={clickChange} />
        <i className="arcade-hot arcade-panelhot" title={`The prize counter: a word with the clerk (you have ${tickets} tickets)`} style={{ ...box(T.counter.box), zIndex: 2991 }} onClick={clickClerk} />
        <i className="arcade-hot arcade-panelhot" title="The high scores: click for the records" style={{ ...box(T.board.box), zIndex: 2991 }} onClick={(e) => { e.stopPropagation(); setPanel((p) => (p === 'board' ? '' : 'board')); }} />
        <i className="arcade-hot arcade-panelhot" title="Binoculars: look out to sea" style={{ ...box(T.binoculars.box), zIndex: 2991 }} onClick={clickBino} />
        <i className="arcade-hot" title="The face board: put your face in a hole" style={{ ...box(T.faces.box), zIndex: 2991 }} onClick={clickFaces} />
      </>}
      {!mini && <b className="arcade-tix" style={{ zIndex: 3400 }} title="Your tickets (the carnival's: spend them at its prize stall)">Tickets {tickets}</b>}
      {/* the close-up of the game I am at: in the room's place, the whole of it */}
      {!mini && viewGame && (() => {
        const lane = laneOf(viewGame);
        const name = lane >= 0 ? `Skee-ball, lane ${lane + 1}` : viewGame === 'claw' ? 'The claw' : 'Air hockey';
        const go = lane >= 0 ? st.lanes[lane] : null;
        const mineGo = go && go.by === me?.id ? go : null;
        const c = st.claw, myC = c && c.by === me?.id ? c : null;
        const side: number = viewGame === 'hk0' ? 0 : viewGame === 'hk1' ? 1 : -1, h = st.hk;
        const foot = lane >= 0 ? 'Drag the ball back and let go: how far is how hard, the way you pull is the line. Nine balls.'
          : viewGame === 'claw' ? 'Hold (the button, the picture or Space) and the claw travels right; let go. Hold again and it travels back; let go and it drops.'
            : 'Your mallet follows the pointer on your half. First to seven.';
        return full(name, VW / VH, (
          <canvas ref={canvas} className="funland-canvas" style={{ '--ar': VW / VH, aspectRatio: `${VW} / ${VH}`, cursor: side >= 0 ? 'none' : viewGame === 'claw' ? 'pointer' : 'grab' } as CSSProperties}
            onPointerDown={viewDown} onPointerMove={viewMove} onPointerUp={viewUp}
            onPointerCancel={() => { drag.current = null; if (viewGame === 'claw') clawUp(); }} />
        ), <>
          <span className="funland-tix">Tickets <b>{tickets}</b></span>
          {lane >= 0 && (!mineGo || (mineGo.end && t >= mineGo.end - 200)) && <button type="button" className="primary" onClick={(e) => { e.stopPropagation(); again(viewGame); }}>{mineGo ? 'Again' : 'Play'} (Space)</button>}
          {viewGame === 'claw' && myC && myC.drop == null && <button type="button" className="primary funland-hold" onPointerDown={(e) => { e.stopPropagation(); e.currentTarget.setPointerCapture(e.pointerId); clawDown(); }} onPointerUp={(e) => { e.stopPropagation(); clawUp(); }} onPointerCancel={() => clawUp()}>HOLD {myC.x == null ? '▶' : '▲'} (Space)</button>}
          {viewGame === 'claw' && (!myC || (myC.end && t >= myC.end)) && <button type="button" className="primary" onClick={(e) => { e.stopPropagation(); again('claw'); }}>{myC ? 'Again' : 'Have a go'} (Space)</button>}
          {side >= 0 && !hkOn(h) && h.sides[side] !== me?.id && <button type="button" className="primary" onClick={(e) => { e.stopPropagation(); again(viewGame); }}>Take this end (Space)</button>}
          {side >= 0 && !hkOn(h) && h.sides[side] === me?.id && (h.sides[1 - side] && h.sides[1 - side] !== HOUSE
            ? <button type="button" className="primary" onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'hkgo' }); }}>Play (rematch, Space)</button>
            : <button type="button" className="primary" onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'hkgo', house: true }); }}>Play the house (Space)</button>)}
        </>, foot, () => stepAway(viewGame), 'Step away');
      })()}
      {/* the binoculars' view, the pinball table: in the room's place too */}
      {!mini && panel === 'binoculars' && full('The binoculars', SEA_W / SEA_H, (
        <canvas ref={binoCv} className="funland-canvas" style={{ '--ar': SEA_W / SEA_H, aspectRatio: `${SEA_W} / ${SEA_H}` } as CSSProperties} onClick={() => setPanel('')} title="Click (or Esc) to look away" />
      ), null, 'The pier, the boats and the gulls, the sky as it is now. Click or Esc to look away.', () => setPanel(''), 'Look away')}
      {!mini && panel === 'pinball' && (() => {
        const mineNow = st.pin && st.pin.by === me?.id && pin.g && pin.id === st.pin.id;
        const busy = st.pin && st.pin.by !== me?.id ? st.pin.by : '';
        return full('Pinball', PB_W / PB_H, (
          <canvas ref={pinCv} className="funland-canvas" style={{ '--ar': PB_W / PB_H, aspectRatio: `${PB_W} / ${PB_H}`, touchAction: 'none' } as CSSProperties}
            onPointerDown={(e) => { if (!pin.g) return; const q = pointIn(e.currentTarget, { w: PB_W, h: PB_H }, e.clientX, e.clientY); e.currentTarget.setPointerCapture(e.pointerId); pinTouch(e.pointerId, q.x, q.y, true); }}
            onPointerUp={(e) => pinTouch(e.pointerId, 0, 0, false)} onPointerCancel={(e) => pinTouch(e.pointerId, 0, 0, false)} />
        ), <>
          {busy ? <span className="funland-tix">{nameOf(busy)} is playing</span> : null}
          {(!mineNow || pin.g?.st === 'over') && !busy && <button type="button" className="primary" onClick={(e) => { e.stopPropagation(); startPin(); }}>{pin.g ? 'New game' : 'Play'} (Enter)</button>}
        </>, 'Flippers: Z and / (or the arrows, or press the left and right halves of the table). Plunger: hold Space (or the right edge), let go. Three balls; the best scores are kept.', closePin, 'Leave the table');
      })()}
      {/* the prize counter */}
      {!mini && panel === 'counter' && (
        <div className="arcade-panel" style={{ zIndex: 3800 }} onClick={(e) => e.stopPropagation()}>
          <h4>Prize counter</h4>
          <p className="you">You have <b>{tickets}</b> ticket{tickets === 1 ? '' : 's'}: trade them at the prize stall on the midway.</p>
          <h4>Won from the claw lately</h4>
          {st.wins.length ? st.wins.slice(0, 6).map((w, i) => <span key={i}><em>{isRare(w.k) ? '★' : '·'}</em>{PLUSH[w.k]?.name}<i>{users[w.by]?.name ?? st.cards[w.by]?.name ?? '?'}</i></span>) : <span className="none">Nobody has won anything yet.</span>}
          {myCard && Object.keys(myCard.claw).length > 0 && <p>Yours: {PLUSH.filter((p) => myCard.claw[p.id]).map((p) => `${p.name.toLowerCase()}${myCard.claw[p.id] > 1 ? ` x${myCard.claw[p.id]}` : ''}`).join(', ')}</p>}
          <p className="rare">In the machine now: {st.pile.filter((p) => isRare(p.k)).map((p) => PLUSH[p.k].name).join(', ') || 'nothing rare'}.</p>
        </div>
      )}
      {!mini && panel === 'board' && (
        <div className="arcade-panel" style={{ zIndex: 3800 }} onClick={(e) => { e.stopPropagation(); setPanel(''); }} title="Click (or Esc) to shut">
          <h4>Skee-ball: best game</h4>
          {lead.skee.length ? lead.skee.slice(0, 5).map(([id, c], i) => <span key={id} className={id === me?.id ? 'me' : ''}><em>{i + 1}</em>{users[id]?.name ?? c.name}<b>{c.skee}</b><i>{c.hundreds ? `${c.hundreds} × 100` : ''}</i></span>) : <span className="none">Nobody has rolled yet.</span>}
          <h4>The claw: prizes won</h4>
          {lead.claw.length ? lead.claw.slice(0, 5).map(([id, c], i) => <span key={id} className={id === me?.id ? 'me' : ''}><em>{i + 1}</em>{users[id]?.name ?? c.name}<b>{clawWon(c)}</b><i>{PLUSH.filter((p) => c.claw[p.id] && isRare(PLUSH.indexOf(p))).map((p) => p.name).join(', ')}</i></span>) : <span className="none">Nobody has won from the claw yet.</span>}
          <h4>Air hockey: wins</h4>
          {lead.hk.length ? lead.hk.slice(0, 5).map(([id, c], i) => <span key={id} className={id === me?.id ? 'me' : ''}><em>{i + 1}</em>{users[id]?.name ?? c.name}<b>{c.hkWins}</b><i>{c.hkHouse ? `+${c.hkHouse} v house` : ''}</i></span>) : <span className="none">Nobody has won a match yet.</span>}
          <h4>Pinball: best score</h4>
          {lead.pin.length ? lead.pin.slice(0, 5).map(([id, c], i) => <span key={id} className={id === me?.id ? 'me' : ''}><em>{i + 1}</em>{users[id]?.name ?? c.name}<b>{c.pin}</b><i>{c.pinGames ? `${c.pinGames} game${c.pinGames === 1 ? '' : 's'}` : ''}</i></span>) : <span className="none">Nobody has played the pinball yet.</span>}
        </div>
      )}
    </>
  );
}

/** Another go at the game I am at (if none of mine is on). */
function again(g: Game) {
  const s = arcade();
  if (!s) return;
  const lane = laneOf(g);
  if (lane >= 0) { const go = s.lanes[lane]; if (!go || go.end || go.by !== myId()) send({ t: 'fit', id: ID, op: 'skee', lane }); return; }
  if (g === 'hk0' || g === 'hk1') {
    const side = g === 'hk0' ? 0 : 1, h = s.hk;
    if (hkOn(h)) return;
    if (h.sides[side] !== myId()) { send({ t: 'fit', id: ID, op: 'hkjoin', side }); return; }
    const other = h.sides[1 - side];
    send({ t: 'fit', id: ID, op: 'hkgo', house: !other || other === HOUSE });
    return;
  }
  if (g === 'claw') { const c = s.claw; if (!c || (c.by === myId() && c.end && now() >= c.end) || (c.end && now() >= c.end)) send({ t: 'fit', id: ID, op: 'claw' }); }
}
/** The claw's button, down and up (my own clock moves the claw on my screen at once). */
function clawDown() {
  const s = arcade(), c = s?.claw;
  if (!c || c.by !== myId()) { again('claw'); return; }
  if (c.drop != null || clawPress.on) { if (c.end && now() >= c.end) again('claw'); return; }
  const phase = c.x == null ? 1 : c.y == null ? 2 : 0;
  if (!phase || (phase === 1 && c.p1 != null) || (phase === 2 && c.p2 != null)) return;
  clawPress.on = true; clawPress.at = performance.now(); clawPress.phase = phase; clawPress.id = c.id; clawPress.x = -1; clawPress.y = -1;
  whirr();
  send({ t: 'fit', id: ID, op: 'press' });
}
function clawUp() {
  if (!clawPress.on) return;
  clawPress.on = false;
  const ms = Math.min(CLAW.HOLD_MAX, performance.now() - clawPress.at);
  if (clawPress.phase === 1) clawPress.x = Math.min(0.96, CLAW.HOME.x + (CLAW.SPEED * ms) / 1000);
  else clawPress.y = Math.min(0.95, CLAW.HOME.y + (CLAW.SPEED * ms) / 1000);
  send({ t: 'fit', id: ID, op: 'release', ms: Math.round(ms) });
}
/** Off the game's spot, a step back. */
function stepAway(g: Game) {
  const s = arcade(), me = myId();
  const lane = laneOf(g);
  if (lane >= 0 && s?.lanes[lane]?.by === me && !s.lanes[lane]!.end) send({ t: 'fit', id: ID, op: 'quit' });
  if (g === 'claw' && s?.claw?.by === me && s.claw.drop == null) send({ t: 'fit', id: ID, op: 'quit' });
  if ((g === 'hk0' || g === 'hk1') && s && s.hk.sides.includes(me)) send({ t: 'fit', id: ID, op: 'hkleave' });
  const q = SEATS[SPOT[g]];
  send({ t: 'place', place: 'here', x: q.x + (g === 'hk0' ? -8 : g === 'hk1' ? 8 : 0), y: q.y + 14 });
}
