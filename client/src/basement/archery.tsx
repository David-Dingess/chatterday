// The archery range (scripts/basement/archery.py draws it; server/basement/archery.ts keeps the lanes, works out where
// every arrow lands and keeps the records; the rules both share are in ./archery-logic.ts).
//
// Click a lane (or one of its targets) to walk up to its spot on the line; once there, a large view of your target
// opens beside the range: the target as you see it down the lane, your sight, and the wind's flag. Press and hold on it
// (or hold Space) to draw: the bow comes up, the sight rises onto the target and sways, tighter as you settle and then
// wider and wider as your arm tires. Steer it with the mouse (hold off into the wind), and let go to loose. The arrow
// flies down the lane for everybody to see and stands in the target where it hit until the end (three arrows) is
// scored and pulled. Choose the distance (18, 30 or 50 m) or the novelty targets down the left: the steel plates, the
// foam deer, and the apple on the scarecrow's head. Esc lets an arrow down, or steps away from the line.
//
// Drawn over the picture besides: every archer's bow, raised and drawn as they shoot; the arrows in flight and standing
// in the bosses; the plates ringing and swinging; the apple shot off; the flags blowing with the wind; the records on
// the chalkboard; the night (the lamps' pools let through the dark).
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, MouseEvent as ReactMouseEvent, PointerEvent as ReactPointerEvent } from 'react';
import { hooks, send, toast, useStore } from '../store';
import { useSceneArt } from '../season';
import { drawn } from './index';
import type { FitLayout, FitPose, FitProps } from './index';
import { daylight } from './outside.tsx';
import { kit } from './yardkit.tsx';
import { FLAG_MS, windRange, WIND_NAMES, AIM_DRIFT, AIM_MAX, amp, ARROWS, CROW, CROW_AT, CROW_K, DEER, ENDS, endTotal, flightMs, hold, HOLD_PAST, ID, isFace, leaders, mph, PLATE_R, PLATE_X, RAISE_MS, ringName, sway, TARGETS, VIEW_ASPECT, wind, WORD } from './archery-logic';
import type { Archery, Arrow, Hold, Lane } from './archery-logic';
import { LAYOUT } from './archery.gen';
import './archery.css';

type LaneSpot = { spot: number; x: number; y: number; hit: number[]; colour: string; back: number[] };
const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats as FitLayout['seats'];
const LN = T.lanes as LaneSpot[];
const BOSS = T.bosses as number[][][];
const FACE_R = T.faceR as number;
const FLAGS = T.flags as number[][];
const [FLAG_W, FLAG_H, FLAG_N, FLAG_F] = T.flagCell as number[];
const [BOW_W, BOW_H, BOW_FX, BOW_FY, BOW_N] = T.sheets.bow as number[];
const PL = T.plates as { hangs: number[][]; cell: number[]; bg: number[] };
const DR = T.deer as { box: number[]; vital: number[] };
const CR = T.crow as { box: number[]; apple: number[]; bg: number[]; cell: number[] };
const BOARD = T.board as { area: number[]; box: number[]; z: number };
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const nameOf = (id: string) => useStore.getState().users[id]?.name ?? 'Somebody';
const myId = () => useStore.getState().me?.id ?? '';
const archState = () => useStore.getState().fits[ID] as Archery | undefined;
const DUSK_OVER = 3;
const FLETCH = LN.map((l) => l.colour);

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

/** The target I last chose (taken with me to the next lane). */
let wantTgt = 2;
try { const v = Number(localStorage.getItem('archery-tgt')); if (Number.isInteger(v) && v >= 0 && v < TARGETS.length) wantTgt = v; } catch { /* (no storage: the near target) */ }
const remember = (t: number) => { wantTgt = t; try { localStorage.setItem('archery-tgt', String(t)); } catch { /* (fine) */ } };

/** My draw, while I hold it: which lane and arrow (its seed), when I pressed (performance.now), where I am aiming and
 *  where the pointer is (mrad). Aim follows the pointer with a little lag: the bow is heavy. */
type Pull = { lane: number; seed: number; h: Hold; t0: number; ax: number; ay: number };
let pull: Pull | null = null;
const aim = { x: 0, y: 0, px: 0, py: 0, at: 0 };
/** My last loose, for the bow's follow-through (performance.now). */
let loosedAt = 0;
/** What has been heard already, so each sound plays once. */
const heard = new Set<string>();

hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.state?.now) heardNow(Number(d.state.now));
  if (d.op === 'note' && d.text) { toast(String(d.text)); if (d.big) fanfare(); }
});

// ── sounds ──
function snd() { return kit(ID, true); }
function fanfare() { const k = snd(); if (!k) return; [523, 659, 784, 1047, 784, 1047].forEach((f, i) => k.tone(k.now + i * 0.12, f, f, 0.16, 0.08, 'square')); }
function creak() { const k = snd(); if (!k) return; k.tone(k.now, 180, 230, 0.5, 0.03, 'sawtooth'); }
function twang() { const k = snd(); if (!k) return; k.tone(k.now, 210, 120, 0.22, 0.22, 'triangle'); k.burst(k.now, 0.06, 'bandpass', 1800, 0.35); k.burst(k.now + 0.02, 0.18, 'highpass', 3000, 0.12); }
function thunk(at: number) { const k = snd(); if (!k) return; const t = k.now + Math.max(0, at) / 1000; k.burst(t, 0.12, 'lowpass', 420, 0.7); k.tone(t, 160, 70, 0.1, 0.2, 'sine'); }
function clang(at: number) { const k = snd(); if (!k) return; const t = k.now + Math.max(0, at) / 1000; k.tone(t, 1480, 1460, 1.1, 0.14, 'sine'); k.tone(t, 2290, 2270, 0.7, 0.07, 'sine'); k.tone(t, 3770, 3700, 0.4, 0.03, 'sine'); }
function squish(at: number) { const k = snd(); if (!k) return; const t = k.now + Math.max(0, at) / 1000; k.burst(t, 0.09, 'bandpass', 900, 0.6); k.tone(t + 0.02, 600, 300, 0.08, 0.1, 'triangle'); }
function whiff(at: number) { const k = snd(); if (!k) return; const t = k.now + Math.max(0, at) / 1000; k.burst(t, 0.2, 'bandpass', 600, 0.2); }

// ── where things are ──
/** Which lane's spot I am stood at just now (arrived, not on my way), or -1. */
function mySpot(): number {
  const s = useStore.getState(), p = s.me ? s.presence[s.me.id] : undefined;
  if (!p || p.floor !== ID || p.place !== 'here') return -1;
  const n = Number(/^b(\d+)$/.exec(p.at?.seat ?? '')?.[1] ?? -1);
  const k = LN.findIndex((l) => l.spot === n);
  if (k < 0) return -1;
  const q = SEATS[n], at = s.me ? drawn.get(s.me.id) : undefined;
  return !at || (Math.abs(at.x - q.x) < 3 && Math.abs(at.y - q.y) < 3) ? k : -1;
}
const myLane = (st: Archery | undefined) => { const id = myId(); const k = st ? st.lanes.findIndex((l) => !!l && l.by === id) : -1; return k >= 0 ? { k, l: st!.lanes[k]! } : null; };

/** Where, in the room, a point (mrad) on lane k's target t is: its boss's face, or the novelty target. */
function roomPoint(k: number, t: number, x: number, y: number): { x: number; y: number; s: number } {
  const tg = TARGETS[t];
  if (tg.kind === 'face') { const b = BOSS[k][t], s = FACE_R / tg.r; return { x: b[0] + x * s, y: b[1] + y * s, s }; }
  if (tg.kind === 'plates') { const s = (PL.hangs[1][0] - PL.hangs[0][0]) / (PLATE_X[1] - PLATE_X[0]), c = PL.hangs[2]; return { x: c[0] + x * s, y: c[1] + 7 + y * s, s }; }
  if (tg.kind === 'deer') { const s = 0.9; return { x: DR.vital[0] + (x - DEER.vital.x) * s, y: DR.vital[1] + (y - DEER.vital.y) * s, s }; }
  const s = 1.15 / CROW_K;                                          // (he is drawn in the picture at the size of his 15 m numbers)
  return { x: CR.apple[0] + (x - CROW.apple.x) * s, y: CR.apple[1] - 3 + (y - CROW.apple.y) * s, s };
}
/** Where an archer's arrow leaves from: the bow at full draw. */
const bowAt = (k: number) => ({ x: LN[k].x - 4, y: LN[k].y - 33 });

// ── how an archer is drawn: from behind, facing up the range ──
export function pose(_uid: string, key: string): FitPose | null {
  const m = /^b(\d+)$/.exec(key);
  if (!m || !LN.some((l) => l.spot === Number(m[1]))) return null;
  return { row: 'walk_up', first: 1, frames: 1, ms: 1000 };
}

const SAYS: Record<number, string> = {};
LN.forEach((l, k) => { SAYS[l.spot] = `Lane ${k + 1}: step up to the line and shoot`; });
(T.benches as number[]).forEach((n) => { SAYS[n] = 'Sit and watch the archers'; });
(T.tent as number[]).forEach((n) => { SAYS[n] = "Sit in the scorer's tent"; });
export const says = (seat: number) => SAYS[seat];

// ── starting, steering and loosing a draw ──
function startDraw() {
  const st = archState(), m = myLane(st);
  if (!m || pull || m.l.draw) return;
  if (mySpot() !== m.k) return;
  pull = { lane: m.k, seed: m.l.seed, h: hold(m.l.seed), t0: performance.now(), ax: aim.x, ay: aim.y };
  send({ t: 'fit', id: ID, op: 'draw', ax: Math.round(aim.x * 100) / 100, ay: Math.round(aim.y * 100) / 100 });
  creak();
}
function loose() {
  if (!pull) return;
  const held = performance.now() - pull.t0;
  const p = pull;
  pull = null;
  if (held > p.h.best + HOLD_PAST) { send({ t: 'fit', id: ID, op: 'down' }); toast('Your arm gave out: the arrow was let down.'); return; }
  send({ t: 'fit', id: ID, op: 'loose', held: Math.round(held), ax: Math.round(aim.x * 100) / 100, ay: Math.round(aim.y * 100) / 100 });
  loosedAt = performance.now();
  twang();
}
function letDown() {
  if (!pull) return false;
  pull = null;
  send({ t: 'fit', id: ID, op: 'down' });
  return true;
}
/** The pointer over the view, in mrad from the target's middle. */
function pointAt(cv: HTMLCanvasElement, cx: number, cy: number) {
  const r = cv.getBoundingClientRect();
  if (!r.width) return;
  aim.px = Math.max(-AIM_MAX, Math.min(AIM_MAX, ((cx - r.left) / r.width - 0.5) * 2 * viewV));
  aim.py = Math.max(-AIM_MAX, Math.min(AIM_MAX, ((cy - r.top) / r.height - 0.5) * 2 * viewV * VIEW_ASPECT));
}
/** How far the view reaches either side just now (mrad): the target's own (archery-logic.ts TARGETS v). */
let viewV = 40;
/** The aim, followed after the pointer (a heavy bow: about a tenth of a second behind). */
function steer(tm: number) {
  const dt = aim.at ? Math.min(100, tm - aim.at) : 16;
  aim.at = tm;
  const k = 1 - Math.exp(-dt / 110);
  aim.x += (aim.px - aim.x) * k;
  aim.y += (aim.py - aim.y) * k;
  if (pull) {                                                        // (drawn: only a little way from where the draw began)
    aim.x = Math.max(pull.ax - AIM_DRIFT, Math.min(pull.ax + AIM_DRIFT, aim.x));
    aim.y = Math.max(pull.ay - AIM_DRIFT, Math.min(pull.ay + AIM_DRIFT, aim.y));
  }
}

// ── the large view: the target down the lane as the archer sees it, drawn at its full size on the page ──
const VW = 224;                                              // its width and height in the room's dots
const VH = Math.round(VW * VIEW_ASPECT);
const VIEW_X = 40, VIEW_Y = VIEW_X * VIEW_ASPECT;
/** The view's canvas dots to the room's dot. */
const PIX = 2;           // (the scenery behind is drawn at this reach, whatever the target)
type Ctx = CanvasRenderingContext2D;
const night = (c: number[], dusk: number) => `rgb(${c.map((v, i) => Math.round(v * (1 - dusk * 0.62) + [8, 12, 40][i] * dusk * 0.62)).join(',')})`;
/** Draws the still part of the view (sky, woods, bank, bales, grass, the target and its stand) for target t, at `px`
 *  backing dots a mrad. Coordinates are mrad from the target's middle (+y down). */
function paintBack(g: Ctx, t: number, px: number, w: number, h: number, dusk: number) {
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.clearRect(0, 0, w, h);
  g.setTransform(w / (2 * VIEW_X), 0, 0, w / (2 * VIEW_X), w / 2, h / 2);
  const tg = TARGETS[t];
  const col = (c: number[]) => night(c, dusk);
  const X0 = -VIEW_X - 2, X1 = VIEW_X + 2, Y0 = -VIEW_Y - 2, Y1 = VIEW_Y + 2;
  const hz = -15;                                                    // the far edge of the clearing: the bank's foot
  // the sky through the trees, the woods, the earth bank
  let gr = g.createLinearGradient(0, Y0, 0, hz - 16);
  gr.addColorStop(0, col([150, 196, 236])); gr.addColorStop(1, col([196, 222, 240]));
  g.fillStyle = gr; g.fillRect(X0, Y0, X1 - X0, hz - Y0);
  for (let i = 0; i < 26; i++) {                                     // pines: dark triangles of boughs, ragged
    const x = X0 + i * 3.6 + ((i * 37) % 5) * 0.4, top = Y0 + 3 + ((i * 53) % 7) * 0.9, base = hz - 6;
    g.fillStyle = col(i % 3 ? [34, 84, 48] : [28, 70, 40]);
    g.beginPath(); g.moveTo(x, top); g.lineTo(x - 3.4, base); g.lineTo(x + 3.4, base); g.closePath(); g.fill();
    g.fillStyle = col([46, 104, 60]);
    for (let j = 0; j < 4; j++) { const y = top + 3 + j * 3; g.fillRect(x - 0.7 - j * 0.6, y, 0.8 + j * 0.5, 0.5); }
  }
  g.fillStyle = col([110, 82, 52]); g.fillRect(X0, hz - 9, X1 - X0, 9);
  g.fillStyle = col([84, 128, 60]); g.fillRect(X0, hz - 9.6, X1 - X0, 1.2);
  for (let i = 0; i < 90; i++) { g.fillStyle = col(i % 2 ? [92, 66, 40] : [134, 104, 70]); g.fillRect(X0 + ((i * 29) % 84), hz - 8 + ((i * 17) % 8), 0.6, 0.35); }
  // the grass of the lanes: mown in stripes running towards us, the chalk lines between lanes
  const lawn = LAWN[viewSeason] ?? LAWN[''];
  gr = g.createLinearGradient(0, hz, 0, Y1);
  gr.addColorStop(0, col(lawn[0])); gr.addColorStop(1, col(lawn[1]));
  g.fillStyle = gr; g.fillRect(X0, hz, X1 - X0, Y1 - hz);
  for (let s = -8; s <= 8; s++) {
    if (s % 2 === 0) continue;
    g.fillStyle = col(lawn[2]); g.globalAlpha = 0.35;
    g.beginPath(); g.moveTo(s * 2.6, hz); g.lineTo((s + 1) * 2.6, hz); g.lineTo((s + 1) * 26, Y1 + 20); g.lineTo(s * 26, Y1 + 20); g.closePath(); g.fill();
    g.globalAlpha = 1;
  }
  g.strokeStyle = col([236, 240, 220]); g.lineWidth = 0.35;
  for (const s of [-1, 1]) { g.beginPath(); g.moveTo(s * 10, hz); g.lineTo(s * 70, Y1 + 30); g.stroke(); }
  // the backstop of bales along the bank's foot
  const bh = 6.2, bw = 13;
  for (let row = 0; row < 3; row++) {
    const y = hz - 1 - (row + 1) * bh + 1.5, off = row % 2 ? bw / 2 : 0;
    for (let x = X0 - bw + off; x < X1; x += bw) {
      g.fillStyle = col([214, 178, 90]); g.fillRect(x, y, bw - 0.4, bh - 0.3);
      g.fillStyle = col([236, 206, 120]); g.fillRect(x, y, bw - 0.4, 0.9);
      g.fillStyle = col([176, 140, 64]); g.fillRect(x, y + bh - 1.2, bw - 0.4, 0.9);
      g.fillStyle = col([70, 110, 160]); g.fillRect(x + bw * 0.3, y + 0.9, 0.35, bh - 2); g.fillRect(x + bw * 0.68, y + 0.9, 0.35, bh - 2);
      g.fillStyle = col([190, 152, 70]);
      for (let j = 0; j < 7; j++) g.fillRect(x + 1 + ((j * 5 + row * 3) % 11), y + 1.6 + ((j * 3) % 4), 1.1, 0.3);
    }
  }
  g.fillStyle = col([40, 70, 36]); g.globalAlpha = 0.4; g.fillRect(X0, hz - 1.2, X1 - X0, 1.6); g.globalAlpha = 1;
  // the target itself, at the view's own reach
  g.setTransform(px, 0, 0, px, w / 2, h / 2);
  if (tg.kind === 'face') paintBoss(g, tg.r, col);
  else if (tg.kind === 'plates') paintPlatesFrame(g, col);
  else if (tg.kind === 'deer') paintDeer(g, col);
  else paintCrow(g, col);
}
function paintBoss(g: Ctx, r: number, col: (c: number[]) => string) {
  const R = r * 1.34;
  // the stand's legs, then the boss: coiled straw, lit round its upper left; the face on it
  g.strokeStyle = col([150, 108, 62]); g.lineWidth = R * 0.09; g.lineCap = 'round';
  g.beginPath(); g.moveTo(-R * 0.45, R * 0.5); g.lineTo(-R * 0.8, R * 2.1); g.moveTo(R * 0.45, R * 0.5); g.lineTo(R * 0.78, R * 2.1); g.stroke();
  g.strokeStyle = col([110, 76, 44]); g.beginPath(); g.moveTo(0, R * 0.3); g.lineTo(R * 0.05, R * 1.9); g.stroke();
  g.lineCap = 'butt';
  g.fillStyle = 'rgba(16,30,20,0.35)'; g.beginPath(); g.ellipse(R * 0.1, R * 2.12, R * 1.1, R * 0.18, 0, 0, Math.PI * 2); g.fill();
  const gr = g.createRadialGradient(-R * 0.35, -R * 0.35, R * 0.2, 0, 0, R);
  gr.addColorStop(0, col([238, 206, 120])); gr.addColorStop(0.75, col([214, 178, 90])); gr.addColorStop(1, col([168, 128, 60]));
  g.fillStyle = gr; g.beginPath(); g.arc(0, 0, R, 0, Math.PI * 2); g.fill();
  g.strokeStyle = col([176, 140, 70]); g.lineWidth = R * 0.018;
  for (let q = R * 0.98; q > r; q -= R * 0.055) { g.beginPath(); g.arc(0, 0, q, 0, Math.PI * 2); g.stroke(); }
  g.strokeStyle = col([128, 96, 52]); g.lineWidth = R * 0.03;
  for (let a = 0; a < 10; a++) { const t = a * Math.PI / 5 + 0.3; g.beginPath(); g.moveTo(Math.cos(t) * r * 1.02, Math.sin(t) * r * 1.02); g.lineTo(Math.cos(t) * R * 0.99, Math.sin(t) * R * 0.99); g.stroke(); }
  paintFace(g, r, col);
}
const RING = [[246, 242, 228], [246, 242, 228], [38, 38, 44], [38, 38, 44], [47, 138, 216], [47, 138, 216], [224, 56, 58], [224, 56, 58], [255, 210, 30], [255, 210, 30]];
function paintFace(g: Ctx, r: number, col: (c: number[]) => string) {
  for (let b = 0; b < 10; b++) {                                     // from the white outer ring in to the gold
    const rr = r * (1 - b / 10);
    g.fillStyle = col(RING[b]); g.beginPath(); g.arc(0, 0, rr, 0, Math.PI * 2); g.fill();
    g.strokeStyle = b === 2 || b === 3 ? col([200, 200, 196]) : col([30, 30, 36]); g.lineWidth = r * 0.012;
    g.beginPath(); g.arc(0, 0, rr, 0, Math.PI * 2); g.stroke();
  }
  g.strokeStyle = col([30, 30, 36]); g.lineWidth = r * 0.01;
  g.beginPath(); g.arc(0, 0, r * 0.05, 0, Math.PI * 2); g.stroke();          // the X ring
  g.beginPath(); g.moveTo(-r * 0.02, 0); g.lineTo(r * 0.02, 0); g.moveTo(0, -r * 0.02); g.lineTo(0, r * 0.02); g.stroke();
  const pins = r * 0.86;
  g.fillStyle = col([200, 204, 212]);
  for (const [sx, sy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { g.beginPath(); g.arc(sx * pins * 0.72, sy * pins * 0.72, r * 0.025, 0, Math.PI * 2); g.fill(); }
}
function paintPlatesFrame(g: Ctx, col: (c: number[]) => string) {
  g.fillStyle = col([110, 86, 56]); g.fillRect(-26, 9, 52, 18);                 // a dark backing of sleepers behind
  g.fillStyle = col([84, 62, 40]); for (let i = 0; i < 6; i++) g.fillRect(-26, 9 + i * 3, 52, 0.3);
  g.fillStyle = col([70, 74, 84]);
  g.fillRect(-25, -9, 1.6, 36); g.fillRect(23.4, -9, 1.6, 36);                // the posts
  g.fillRect(-26, -9.5, 52, 2.2);                                              // the beam
  g.fillStyle = col([120, 126, 138]); g.fillRect(-26, -9.5, 52, 0.6);
  g.fillStyle = 'rgba(16,30,20,0.35)'; g.fillRect(-28, 26.6, 56, 1.4);
  g.strokeStyle = col([58, 61, 70]); g.lineWidth = 0.3;
  for (const x of PLATE_X) { g.beginPath(); g.moveTo(x, -7.3); g.lineTo(x, -PLATE_R - 0.5); g.stroke(); }
}
function paintPlate(g: Ctx, x: number, ang: number, flash: number, col: (c: number[]) => string) {
  g.save();
  g.translate(x, -7.3); g.rotate(ang); g.translate(0, 7.3);
  g.strokeStyle = col([58, 61, 70]); g.lineWidth = 0.3; g.beginPath(); g.moveTo(0, -7.3); g.lineTo(0, -PLATE_R); g.stroke();
  const gr = g.createRadialGradient(-PLATE_R * 0.4, -PLATE_R * 0.4, 0.3, 0, 0, PLATE_R);
  gr.addColorStop(0, col(flash > 0 ? [255, 255, 240] : [214, 220, 226])); gr.addColorStop(1, col(flash > 0 ? [220, 226, 232] : [120, 126, 136]));
  g.fillStyle = gr; g.beginPath(); g.arc(0, 0, PLATE_R, 0, Math.PI * 2); g.fill();
  g.strokeStyle = col([40, 42, 50]); g.lineWidth = 0.2; g.stroke();
  g.fillStyle = col([232, 106, 42]); g.beginPath(); g.arc(PLATE_R * 0.3, PLATE_R * 0.35, 0.35, 0, Math.PI * 2); g.fill();
  if (flash > 0) { g.globalAlpha = flash; g.fillStyle = '#fffbe0'; g.beginPath(); g.arc(0, 0, PLATE_R * 1.9, 0, Math.PI * 2); g.fill(); g.globalAlpha = 1; }
  g.restore();
}
function paintDeer(g: Ctx, col: (c: number[]) => string) {
  const b = DEER.body, n = DEER.neck, hd = DEER.head, v = DEER.vital;
  g.fillStyle = 'rgba(16,30,20,0.35)'; g.beginPath(); g.ellipse(1, 22.5, 24, 1.6, 0, 0, Math.PI * 2); g.fill();
  g.fillStyle = col([74, 78, 88]); g.fillRect(-19, 21, 38, 1.4);              // its base
  g.fillStyle = col([120, 78, 42]);
  for (const lx of [-13, -9.5, 11, 14.5]) g.fillRect(lx, b.y + 4, 1.8, 21 - b.y - 4);     // the legs
  g.fillStyle = col([40, 30, 34]); for (const lx of [-13, -9.5, 11, 14.5]) g.fillRect(lx, 19.5, 1.8, 1.5);
  const coat = g.createLinearGradient(0, b.y - b.ry, 0, b.y + b.ry);
  coat.addColorStop(0, col([186, 130, 78])); coat.addColorStop(0.7, col([156, 102, 56])); coat.addColorStop(1, col([120, 78, 42]));
  g.fillStyle = coat;
  g.beginPath(); g.ellipse(n.x, n.y, n.rx, n.ry, -0.5, 0, Math.PI * 2); g.fill();
  g.beginPath(); g.ellipse(b.x, b.y, b.rx, b.ry, 0, 0, Math.PI * 2); g.fill();
  g.beginPath(); g.ellipse(hd.x, hd.y, hd.r * 1.4, hd.r * 0.85, -0.25, 0, Math.PI * 2); g.fill();
  g.fillStyle = col([222, 196, 156]); g.beginPath(); g.ellipse(b.x + 2, b.y + b.ry * 0.62, b.rx * 0.6, b.ry * 0.3, 0, 0, Math.PI * 2); g.fill();   // the pale belly
  g.fillStyle = col([240, 236, 224]); g.beginPath(); g.ellipse(n.x - 1, n.y + 2.5, 1.6, 1.6, 0, 0, Math.PI * 2); g.fill();                         // the throat patch
  g.beginPath(); g.ellipse(b.x + b.rx - 0.5, b.y - 3, 1.4, 2.4, 0.3, 0, Math.PI * 2); g.fill();                                                  // the tail
  g.fillStyle = col([30, 22, 26]); g.beginPath(); g.arc(hd.x - hd.r * 1.3, hd.y + 0.4, 0.8, 0, Math.PI * 2); g.fill();                            // nose
  g.beginPath(); g.arc(hd.x - 1, hd.y - 1, 0.55, 0, Math.PI * 2); g.fill();                                                                        // eye
  g.strokeStyle = col([226, 210, 176]); g.lineWidth = 0.6; g.lineCap = 'round';                                                                     // antlers
  g.beginPath(); g.moveTo(hd.x + 1, hd.y - 2.5); g.quadraticCurveTo(hd.x + 1.5, hd.y - 8, hd.x + 4.5, hd.y - 9); g.moveTo(hd.x + 1.3, hd.y - 6); g.lineTo(hd.x - 0.5, hd.y - 8);
  g.moveTo(hd.x + 2.6, hd.y - 2.4); g.quadraticCurveTo(hd.x + 4, hd.y - 6, hd.x + 7, hd.y - 6.5); g.stroke(); g.lineCap = 'butt';
  g.strokeStyle = col([96, 58, 30]); g.lineWidth = 0.25;                                                                                            // the moulded rings
  g.beginPath(); g.arc(v.x, v.y, v.r1, 0, Math.PI * 2); g.stroke(); g.beginPath(); g.arc(v.x, v.y, v.r2, 0, Math.PI * 2); g.stroke();
  g.fillStyle = col([200, 196, 180]); g.fillRect(5, -1, 3, 1.2);                                                                                    // tape over an old hole
}
function paintCrow(g: Ctx, col: (c: number[]) => string) {
  g.save(); g.scale(CROW_K, CROW_K);
  const c = CROW_AT;
  g.fillStyle = 'rgba(16,30,20,0.35)'; g.beginPath(); g.ellipse(1, 42.5, 8, 1.2, 0, 0, Math.PI * 2); g.fill();
  g.fillStyle = col([120, 86, 50]); g.fillRect(-1, c.body.y0, 2, 43 - c.body.y0);                                    // the post
  g.fillRect(c.arms.x0 - 1, c.arms.y0 + 1.2, c.arms.x1 - c.arms.x0 + 2, 1.6);                                          // the crossbar
  const shirt = (x0: number, y0: number, w: number, h: number) => {
    g.fillStyle = col([184, 48, 42]); g.fillRect(x0, y0, w, h);
    g.fillStyle = col([120, 30, 30]);
    for (let x = x0 + 1; x < x0 + w; x += 2.6) g.fillRect(x, y0, 0.6, h);
    for (let y = y0 + 1; y < y0 + h; y += 2.6) g.fillRect(x0, y, w, 0.6);
  };
  shirt(c.arms.x0, c.arms.y0, c.arms.x1 - c.arms.x0, c.arms.y1 - c.arms.y0);
  shirt(c.body.x0, c.body.y0, c.body.x1 - c.body.x0, 13);
  g.fillStyle = col([58, 90, 138]); g.fillRect(c.body.x0 + 0.6, c.body.y0 + 12, c.body.x1 - c.body.x0 - 1.2, c.body.y1 - c.body.y0 - 12);   // overalls
  g.fillStyle = col([40, 64, 104]); g.fillRect(-0.4, 24, 0.8, c.body.y1 - 24);
  g.fillStyle = col([232, 200, 96]);
  for (const [x, y] of [[c.arms.x0 - 1.5, 9], [c.arms.x0 - 2, 11], [c.arms.x1 + 0.5, 9.5], [c.arms.x1 + 1, 11.5], [-3, 6.5], [2, 6.8]]) g.fillRect(x, y, 1.8, 0.6);  // straw
  const sack = g.createRadialGradient(c.head.x - 1.6, c.head.y - 1.6, 0.4, c.head.x, c.head.y, c.head.r);
  sack.addColorStop(0, col([226, 196, 138])); sack.addColorStop(1, col([170, 132, 80]));
  g.fillStyle = sack; g.beginPath(); g.arc(c.head.x, c.head.y, c.head.r, 0, Math.PI * 2); g.fill();
  g.fillStyle = col([26, 20, 24]); g.beginPath(); g.arc(-1.6, 1.6, 0.55, 0, Math.PI * 2); g.arc(1.6, 1.6, 0.55, 0, Math.PI * 2); g.fill();
  g.strokeStyle = col([90, 42, 26]); g.lineWidth = 0.35; g.beginPath(); g.arc(0, 2.6, 2.2, 0.35, Math.PI - 0.35); g.stroke();
  g.strokeStyle = col([138, 106, 42]); g.lineWidth = 0.5; g.beginPath(); g.moveTo(-3, 6.6); g.lineTo(3, 6.6); g.stroke();
  g.restore();
}
function paintApple(g: Ctx, x: number, y: number, rot: number, col: (c: number[]) => string) {
  g.save(); g.translate(x, y); g.rotate(rot);
  const r = CROW.apple.r;
  const gr = g.createRadialGradient(-r * 0.4, -r * 0.4, r * 0.1, 0, 0, r);
  gr.addColorStop(0, col([255, 120, 110])); gr.addColorStop(0.5, col([222, 40, 46])); gr.addColorStop(1, col([140, 20, 26]));
  g.fillStyle = gr; g.beginPath(); g.arc(0, 0, r, 0, Math.PI * 2); g.fill();
  g.strokeStyle = col([74, 42, 20]); g.lineWidth = 0.3; g.beginPath(); g.moveTo(0, -r * 0.8); g.lineTo(0.2, -r * 1.3); g.stroke();
  g.fillStyle = col([90, 170, 70]); g.beginPath(); g.ellipse(0.9, -r * 1.2, 0.8, 0.35, -0.4, 0, Math.PI * 2); g.fill();
  g.restore();
}
/** An arrow standing in the target, seen nearly end on: the shaft's end and its nock, three vanes round it, a little
 *  of the shaft angling away. */
function paintArrow(g: Ctx, x: number, y: number, colour: string, unit: number, glow = false) {
  const u = unit;                                                    // (a dot of the page, in mrad: they stay the same size whatever the distance)
  g.strokeStyle = '#3a2a1a'; g.lineWidth = 1.4 * u;
  g.beginPath(); g.moveTo(x, y); g.lineTo(x + 3 * u, y + 5 * u); g.stroke();
  g.strokeStyle = '#d9b98a'; g.lineWidth = 0.8 * u;
  g.beginPath(); g.moveTo(x, y); g.lineTo(x + 3 * u, y + 5 * u); g.stroke();
  g.fillStyle = colour;
  for (let k = 0; k < 3; k++) { const a = k * (Math.PI * 2 / 3) - Math.PI / 2; g.beginPath(); g.moveTo(x + 3 * u, y + 5 * u); g.lineTo(x + 3 * u + Math.cos(a) * 3.2 * u, y + 5 * u + Math.sin(a) * 3.2 * u); g.lineTo(x + 3 * u + Math.cos(a + 0.5) * 1.4 * u, y + 5 * u + Math.sin(a + 0.5) * 1.4 * u); g.closePath(); g.fill(); }
  g.fillStyle = '#f4f4ee'; g.beginPath(); g.arc(x + 3 * u, y + 5 * u, 0.9 * u, 0, Math.PI * 2); g.fill();
  g.fillStyle = '#1a1a20'; g.beginPath(); g.arc(x, y, 0.7 * u, 0, Math.PI * 2); g.fill();
  if (glow) { g.strokeStyle = '#ffd21e'; g.lineWidth = 1 * u; g.beginPath(); g.arc(x, y, 3 * u, 0, Math.PI * 2); g.stroke(); }
}
/** The wind's flag in the view's corner: a pole and a flag out with the wind, flapping (its length and lift say how
 *  strong; which way it points says which way). */
function paintFlag(g: Ctx, x: number, y: number, w: number, t: number, u: number) {
  g.strokeStyle = '#f0f0e8'; g.lineWidth = 1.2 * u; g.beginPath(); g.moveTo(x, y); g.lineTo(x, y + 8.5); g.stroke();
  const s = Math.abs(w), dir = w < 0 ? -1 : 1;
  const len = 2 + s * 4.6, droop = (1 - s) * 1.15, flap = (t / (FLAG_MS[windRange(w)] * FLAG_F)) * Math.PI * 2;     // (a steady rhythm for each range)
  g.fillStyle = '#ff7a1a';
  g.beginPath(); g.moveTo(x, y + 0.2);
  for (let i = 0; i <= 10; i++) { const q = i / 10; const a = Math.atan(droop * 1.6) * q; g.lineTo(x + dir * Math.cos(a) * len * q, y + 0.2 + Math.sin(a) * len * q * 1.2 + Math.sin(q * 6 - flap) * q * (0.3 + s * 0.4)); }
  for (let i = 10; i >= 0; i--) { const q = i / 10; const a = Math.atan(droop * 1.6) * q; g.lineTo(x + dir * (Math.cos(a) * len * q - Math.sin(a) * 2), y + 2.2 + Math.sin(a) * len * q * 1.2 + Math.sin(q * 6 - flap) * q * (0.3 + s * 0.4)); }
  g.closePath(); g.fill();
  g.fillStyle = 'rgba(255,255,255,0.85)'; g.fillRect(x + (dir < 0 ? -1 : 0) * len * 0.6, y + 0.9, len * 0.6, 0.45);
}

/** The lanes' grass in the view, by the season's pictures ('' summer, '-fall'...): far, near, the mower's stripes. */
const LAWN: Record<string, number[][]> = { '': [[62, 132, 64], [86, 168, 80], [96, 176, 88]], '-spring': [[66, 140, 66], [92, 178, 84], [104, 188, 92]],
  '-fall': [[104, 120, 56], [134, 146, 70], [146, 156, 78]], '-winter': [[150, 146, 100], [176, 168, 116], [186, 180, 128]], '-snow': [[214, 222, 236], [236, 242, 250], [246, 250, 255]] };
let viewSeason = '';
/** Every frame while the view is open: the still picture (redrawn only when the target, size or light changes), then
 *  the arrows standing in it, the plates and the apple, the flag, and my sight. */
type Back = { cv: HTMLCanvasElement; key: string };
let back: Back | null = null;
function paintView(cv: HTMLCanvasElement, st: Archery, k: number, tgt: number, t: number, tm: number, dusk: number) {
  // Pixel art, as the rooms and the other close-ups are: drawn PIX canvas dots to the room's dot (not at the screen's
  // own resolution, which made it a smooth vector drawing) and shown with every dot square (image-rendering: pixelated).
  const z = PIX;
  const w = Math.max(1, Math.round(VW * z)), h = Math.max(1, Math.round(VH * z));
  if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
  viewV = TARGETS[tgt].v;
  const px = w / (2 * viewV), u = 1 / px * Math.max(1, z / 1.2);         // u: about a dot of the page, in mrad
  const key = `${tgt}:${w}x${h}:${Math.round(dusk * 20)}:${viewSeason}`;
  if (!back || back.key !== key) {
    const bc = back?.cv ?? document.createElement('canvas');
    bc.width = w; bc.height = h;
    const bg = bc.getContext('2d');
    if (bg) paintBack(bg, tgt, px, w, h, dusk);
    back = { cv: bc, key };
  }
  const g = cv.getContext('2d');
  if (!g) return;
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.drawImage(back.cv, 0, 0);
  g.setTransform(px, 0, 0, px, w / 2, h / 2);
  const col = (c: number[]) => night(c, dusk);
  const l = st.lanes[k];
  const kind = TARGETS[tgt].kind;
  // the novelty targets' moving parts: the plates (one swinging if it was just hit), the apple (shot off, rolling away)
  const shot = l && l.tgt === tgt && l.shot && t >= l.shot.at ? l.shot : null;
  if (kind === 'plates') {
    const since = shot && shot.out === 'plate' ? t - shot.at : 1e9;
    PLATE_X.forEach((x, j) => {
      const hit = shot?.plate === j && since < 3000;
      const ang = hit ? Math.sin(since / 95) * 0.6 * Math.exp(-since / 900) : 0;
      paintPlate(g, x, ang, hit ? Math.max(0, 1 - since / 160) : 0, col);
    });
  }
  if (kind === 'apple') {
    const since = shot && shot.out === 'apple' ? t - shot.at : -1;
    if (since < 0) paintApple(g, CROW.apple.x, CROW.apple.y, 0, col);
    else { const q = Math.min(1, since / 700); paintApple(g, CROW.apple.x + q * 5, CROW.apple.y - 3 * Math.sin(q * Math.PI) + q * 21, q * 5, col); }
  }
  // the arrows standing in it
  if (l && l.tgt === tgt) {
    const show = isFace(tgt) ? l.arrows : l.shot ? [l.shot] : [];
    for (const a of show) if (t >= a.at && !(a.out === 'apple')) paintArrow(g, a.x, a.y, FLETCH[k], u * 1.5, !!a.rh);
  }
  // the wind's flag, top right
  const wv = wind(t);
  g.save(); g.setTransform(w / (2 * VIEW_X), 0, 0, w / (2 * VIEW_X), w / 2, h / 2);      // (the flag the same size whatever the reach)
  const uf = u * px / (w / (2 * VIEW_X));
  g.fillStyle = 'rgba(8,12,24,0.5)'; g.fillRect(VIEW_X - 15, -VIEW_Y + 0.8, 14.2, 10.5);
  paintFlag(g, VIEW_X - 8, -VIEW_Y + 2, wv, tm, uf);
  g.restore();
  // my sight: when drawing, at the aim plus the sway; otherwise a faint ring where I am aiming
  const mine = pull && pull.lane === k ? pull : null;
  const ring = (x: number, y: number, a: number, colour: string) => {
    const R = 2.1 * Math.max(1, viewV / 26);                       // (about the 8 ring at 50 m, the 9 at 18 m: the gold shows through it)
    g.lineWidth = 4.2 * u; g.strokeStyle = `rgba(10,12,20,${0.85 * a})`;
    g.beginPath(); g.arc(x, y, R, 0, Math.PI * 2); g.stroke();
    g.beginPath(); g.moveTo(x, y + R + 0.4); g.lineTo(x, y + R + 6); g.stroke();
    g.lineWidth = 2.2 * u; g.strokeStyle = colour; g.globalAlpha = a;
    g.beginPath(); g.arc(x, y, R, 0, Math.PI * 2); g.stroke();
    g.beginPath(); g.moveTo(x, y + R + 0.4); g.lineTo(x, y + R + 6); g.stroke();
    g.fillStyle = 'rgba(10,12,20,0.85)'; g.beginPath(); g.arc(x, y, 2.2 * u, 0, Math.PI * 2); g.fill();
    g.fillStyle = colour; g.beginPath(); g.arc(x, y, 1.4 * u, 0, Math.PI * 2); g.fill();
    g.globalAlpha = 1;
  };
  if (mine) {
    const ht = tm - mine.t0, s = sway(mine.h, ht);
    const tired = ht - mine.h.best, steady = ht > RAISE_MS && amp(mine.h, ht) < mine.h.amin * 1.35;
    const colour = steady ? '#eaffe4' : tired < 900 ? '#7dff8a' : tired < 2400 ? '#ffd21e' : '#ff6a4a';
    if (steady) { g.strokeStyle = 'rgba(160,255,150,0.45)'; g.lineWidth = 1.6 * u; g.beginPath(); g.arc(aim.x + s.x, aim.y + s.y, 2.1 * Math.max(1, viewV / 26) + 2, 0, Math.PI * 2); g.stroke(); }   // (at its steadiest: the moment to let go)
    ring(aim.x + s.x, aim.y + s.y, 1, colour);
  } else if (l && l.by === myId()) ring(aim.px, aim.py, 0.45, '#ffffff');
  else if (l?.draw) {                                                     // somebody else drawing: their sway, about the middle
    const s = sway(hold(l.seed), t - l.draw);
    ring(s.x, s.y, 0.5, '#ffffff');
  }
}

// ── the page ──
export function Room({ layout, mini, seated }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Archery | undefined;
  const me = useStore((s) => s.me);
  const users = useStore((s) => s.users);
  const presence = useStore((s) => (s.me ? s.presence[s.me.id] : undefined));
  const sfx = useSceneArt((layout as { seasons?: string[] }).seasons);
  viewSeason = sfx;
  const [light, setLight] = useState(() => daylight(new Date()));
  const [, tick] = useState(0);
  const [panel, setPanel] = useState(false);
  const [watch, setWatch] = useState(-1);
  const bowEls = useRef<(HTMLElement | null)[]>([]);
  const flyEls = useRef<(HTMLElement | null)[]>([]);
  const flagEls = useRef<(HTMLElement | null)[]>([]);
  const plateEls = useRef<(HTMLElement | null)[]>([]);
  const plateBg = useRef<HTMLElement>(null);
  const appleEl = useRef<HTMLElement>(null);
  const appleBg = useRef<HTMLElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const asked = useRef('');

  useEffect(() => {
    const t = window.setInterval(() => tick((n) => n + 1), 250);
    const l = window.setInterval(() => setLight(daylight(new Date())), 30_000);
    return () => { window.clearInterval(t); window.clearInterval(l); };
  }, []);
  useEffect(() => { if (st?.now && !skews.length) heardNow(st.now); }, [st]);
  const dusk = Math.min(0.84, (1 - light) * 0.84), nightK = 1 - light;
  const lit = dusk > 0.05;
  useEffect(() => {
    const c = [44, 74, 42].map((v, i) => Math.round(v + ([8, 14, 34][i] - v) * dusk));
    document.documentElement.style.setProperty('--archery-bg', `rgb(${c.join(',')})`);
    return () => { document.documentElement.style.removeProperty('--archery-bg'); };
  }, [dusk]);

  // stood at a lane's spot: the lane is mine, at the target I last chose (once each time I arrive)
  const spot = mini ? -1 : mySpot();
  const mine = myLane(st);
  useEffect(() => {
    if (mini || !st || !me) return;
    const id = window.setInterval(() => {
      const k = mySpot(), s = archState();
      if (k < 0) { asked.current = ''; return; }
      if (!s) return;
      const l = s.lanes[k];
      if (l && l.by === me.id) return;                                   // (mine: nothing to ask)
      const [ak, at] = asked.current.split(':');
      if (ak === `${k}` && Date.now() - Number(at) < 2500) return;       // (asked just now: the answer is on its way)
      const told = ak === `${k}`;
      asked.current = `${k}:${Date.now()}`;
      if (l) { if (!told) toast(`${nameOf(l.by)} is shooting from lane ${k + 1}.`); return; }
      send({ t: 'fit', id: ID, op: 'lane', lane: k, tgt: wantTgt });
    }, 200);
    return () => window.clearInterval(id);
  }, [mini, !!st, me?.id]);
  // walked away from my lane: it is let go
  useEffect(() => {
    if (mini || !mine) return;
    const away = () => { const s = useStore.getState(), p = s.me ? s.presence[s.me.id] : undefined; return !p || p.floor !== ID || p.at?.seat !== `b${LN[mine.k].spot}`; };
    if (!away()) return;
    const t = window.setTimeout(() => { if (away()) { letDown(); send({ t: 'fit', id: ID, op: 'leave' }); } }, 1200);
    return () => window.clearTimeout(t);
  }, [!!mine, mini, presence?.floor, presence?.at?.seat, mine?.k]);
  // the keys while I am at my lane: hold Space to draw, let go to loose; Esc lets down or steps away; 1 to 6 choose
  const atLine = spot >= 0 && !!mine && mine.k === spot;
  useEffect(() => {
    if (mini || !atLine) return;
    const typing = (e: KeyboardEvent) => !!(e.target as HTMLElement | null)?.closest?.('input, textarea, select, [contenteditable]') || e.ctrlKey || e.metaKey || e.altKey;
    const down = (e: KeyboardEvent) => {
      if (typing(e)) return;
      if (e.code === 'Space') { e.preventDefault(); e.stopPropagation(); if (!e.repeat) startDraw(); }
      else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); if (!letDown()) stepOut(); }
      else if (/^[1-6]$/.test(e.key)) { e.preventDefault(); choose(Number(e.key) - 1); }
    };
    const up = (e: KeyboardEvent) => { if (e.code === 'Space' && !typing(e)) { e.preventDefault(); e.stopPropagation(); loose(); } };
    const blur = () => letDown();
    window.addEventListener('keydown', down, true);
    window.addEventListener('keyup', up, true);
    window.addEventListener('blur', blur);
    return () => { window.removeEventListener('keydown', down, true); window.removeEventListener('keyup', up, true); window.removeEventListener('blur', blur); letDown(); };
  }, [atLine, mini]);
  const stepOut = () => {
    letDown();
    const m = myLane(archState());
    const k = m?.k ?? mySpot();
    if (m) send({ t: 'fit', id: ID, op: 'leave' });
    if (k >= 0) send({ t: 'place', place: 'here', x: LN[k].back[0], y: LN[k].back[1] });
  };
  const choose = (t: number) => {
    remember(t);
    const m = myLane(archState());
    if (!m) return;
    if (m.l.tgt === t) return;
    if (pull) return toast('Let the arrow down first (Esc).');
    send({ t: 'fit', id: ID, op: 'lane', lane: m.k, tgt: t });
  };
  // the records' panel: shut by Esc or a click anywhere else
  useEffect(() => {
    if (!panel) return;
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); setPanel(false); } };
    const down = (e: PointerEvent) => { const el = e.target as HTMLElement | null; if (!el?.closest?.('.archery-panel, .archery-boardhot')) setPanel(false); };
    window.addEventListener('keydown', key, true); window.addEventListener('pointerdown', down, true);
    return () => { window.removeEventListener('keydown', key, true); window.removeEventListener('pointerdown', down, true); };
  }, [panel]);

  // every frame: the bows, the arrows flying, the flags, the plates and the apple, and my view
  useEffect(() => {
    let raf = 0, lastT = 0;
    const loop = (tm: number) => {
      raf = requestAnimationFrame(loop);
      if (mini && tm - lastT < 90) return;
      lastT = tm;
      const s = archState();
      if (!s) return;
      const t = now();
      steer(tm);
      const pres = useStore.getState().presence;
      LN.forEach((ln, k) => {
        const l = s.lanes[k];
        // the bow in the hands of whoever stands at the spot
        const bow = bowEls.current[k];
        if (bow) {
          const who = l?.by ?? Object.entries(pres).find(([, pp]) => pp && pp.floor === ID && pp.place === 'here' && pp.at?.seat === `b${ln.spot}`)?.[0];
          const at = who ? drawn.get(who) : undefined;
          if (who && at && Math.abs(at.x - ln.x) < 2 && Math.abs(at.y - ln.y) < 2) {
            let f = 0;
            const mineNow = who === myId() && pull && pull.lane === k;
            const drawT = mineNow ? tm - pull!.t0 : l?.draw ? t - l.draw : -1;
            if (drawT >= 0) f = drawT < 220 ? 1 : drawT < RAISE_MS ? 2 : 3;
            else if (who === myId() ? tm - loosedAt < 450 : (l?.arrows.length || l?.shot) && t - ((l.shot?.at ?? l.arrows[l.arrows.length - 1]?.at ?? 0) - flightMs(TARGETS[l.tgt].m)) < 450) f = 1;
            bow.style.display = '';
            bow.style.transform = `translate(${at.x - BOW_FX}px, ${at.y - BOW_FY}px)`;
            bow.style.backgroundPosition = `${-f * BOW_W}px 0`;
            bow.style.zIndex = String(Math.round(at.y) - 1);
          } else bow.style.display = 'none';
        }
        // the arrow in flight: from the bow to where it lands, a little arc, the newest one
        const fly = flyEls.current[k];
        if (fly) {
          const a: Arrow | undefined = l ? (isFace(l.tgt) ? l.arrows[l.arrows.length - 1] : l.shot) : undefined;
          const tg = a ? TARGETS[a.tgt] : null;
          const ms = tg ? flightMs(tg.m) : 0;
          const u = a ? (t - (a.at - ms)) / ms : -1;
          if (a && l && u >= 0 && u < 1) {
            const from = bowAt(k), to = roomPoint(k, a.tgt, a.x, a.y);
            const x = from.x + (to.x - from.x) * u, y = from.y + (to.y - from.y) * u - Math.sin(u * Math.PI) * (6 + tg!.m * 0.3);
            const dx = to.x - from.x, dy = to.y - from.y - Math.cos(u * Math.PI) * Math.PI * (6 + tg!.m * 0.3);
            fly.style.display = '';
            fly.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) rotate(${Math.atan2(dy, dx).toFixed(3)}rad)`;
            fly.style.zIndex = String(Math.round(to.y + (from.y - to.y) * (1 - u)) + 40);
          } else fly.style.display = 'none';
          // sounds, once each: the arrow landing
          if (a && l && t >= a.at - 30) {
            const key = `${l.id}:${a.at}`;
            if (!heard.has(key)) {
              heard.add(key);
              if (t - a.at < 600 && !mini) {
                if (a.out === 'plate') clang(0); else if (a.out === 'apple') squish(0); else if (a.out === 'miss') whiff(0); else thunk(0);
              }
            }
          }
        }
      });
      // the flags, all blowing the same way: the loop for the wind's range (calm, light, fresh, strong), changed only
      // when the range does
      const w = wind(t), sN = Math.min(FLAG_N - 1, windRange(w)), fr = Math.floor(tm / FLAG_MS[sN]) % FLAG_F;
      flagEls.current.forEach((el) => {
        if (!el) return;
        el.style.backgroundPosition = `${-fr * FLAG_W}px ${-sN * FLAG_H}px`;
        el.style.transform = w < 0 ? 'scaleX(-1)' : '';
      });
      // the plates: swinging after a hit; the apple: knocked off
      let swing = -1, since = 1e9, appleT = -1;
      for (const l of s.lanes) {
        if (!l?.shot || t < l.shot.at) continue;
        if (l.shot.out === 'plate' && t - l.shot.at < since) { swing = l.shot.plate ?? -1; since = t - l.shot.at; }
        if (l.shot.out === 'apple') appleT = Math.max(appleT, t - l.shot.at);
      }
      const swinging = swing >= 0 && since < 3200;
      if (plateBg.current) plateBg.current.style.display = swinging ? '' : 'none';
      plateEls.current.forEach((el, j) => {
        if (!el) return;
        el.style.display = swinging ? '' : 'none';
        const ang = j === swing ? Math.sin(since / 95) * 34 * Math.exp(-since / 900) : 0;
        el.style.transform = `rotate(${ang.toFixed(1)}deg)`;
        el.style.backgroundPosition = j === swing && since < 160 ? `${-PL.cell[0]}px 0` : '0 0';
      });
      const ae = appleEl.current, ab = appleBg.current;
      if (ae && ab) {
        const on = appleT >= 0 && appleT < 5000;
        ab.style.display = on ? '' : 'none';
        ae.style.display = on ? '' : 'none';
        if (on) {
          const q = Math.min(1, appleT / 650);
          ae.style.transform = `translate(${(q * 8).toFixed(1)}px, ${(-5 * Math.sin(q * Math.PI) + q * 44).toFixed(1)}px) rotate(${(q * 300).toFixed(0)}deg)`;
        }
      }
      // my view (or the lane I am watching)
      const cv = canvas.current;
      const m = myLane(s), vk = m && mySpot() === m.k ? m.k : watch;
      if (cv && vk >= 0 && !mini) {
        const l = s.lanes[vk];
        paintView(cv, s, vk, l?.tgt ?? wantTgt, t, tm, Math.min(0.84, (1 - daylight(new Date())) * 0.84) * 0.7);
      }
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [mini, watch]);

  if (!st) return null;
  const t = now();
  const myCard = me ? st.cards[me.id] : undefined;
  const lead = leaders(st.cards);
  const hole = (x: number, y: number, rx: number, ry: number, inner = 0) => `radial-gradient(${rx}px ${ry}px at ${x + DUSK_OVER}px ${y + DUSK_OVER}px, rgba(0,0,0,${inner}) 0%, rgba(0,0,0,${0.35 + inner * 0.5}) 45%, #000 100%)`;
  const holes = layout.lights.map((l) => hole(l.x, l.y, l.rx * 1.15, l.ry * 1.15, 0.25)).join(', ');
  const short = (id: string, n = 6) => (users[id]?.name ?? st.cards[id]?.name ?? '?').slice(0, n).toUpperCase();
  /** A click on lane k (target t, or the one I last chose): walk up to its spot; if I am there, turn to that target. */
  const goLane = (k: number, tgt?: number) => (e: ReactMouseEvent) => {
    e.stopPropagation();
    const l = st.lanes[k], ln = LN[k];
    if (l && l.by !== me?.id) return toast(`${nameOf(l.by)} is shooting from lane ${k + 1}.`);
    if (tgt != null) remember(tgt);
    if (mine && mine.k === k && spot === k) { if (tgt != null) choose(tgt); return; }
    if (seated[ln.spot] && spot !== k) return toast(`Somebody is stood at lane ${k + 1}.`);
    asked.current = '';
    send({ t: 'place', place: 'here', x: ln.x, y: ln.y, seat: `b${ln.spot}` });
    toast(`Up to lane ${k + 1}: press and hold on the target to draw, let go to loose.`);
  };
  /** A click on a novelty target: shoot at it from my lane, or from the nearest free one. */
  const goFun = (tgt: number) => (e: ReactMouseEvent) => {
    e.stopPropagation();
    remember(tgt);
    if (mine && spot === mine.k) return choose(tgt);
    const k = [0, 1, 2, 3].find((j) => !st.lanes[j] && !seated[LN[j].spot]);
    if (k == null) return toast('Every lane is taken just now.');
    goLane(k, tgt)(e);
  };
  const viewK = mine && spot === mine.k ? mine.k : watch;
  const vl = viewK >= 0 ? st.lanes[viewK] : null;
  const vt = vl?.tgt ?? wantTgt;
  const isMine = !!mine && viewK === mine.k;
  const endWord = (l: Lane | null) => {
    if (!l || !isFace(l.tgt) || !l.scored || t < l.scored) return null;
    return t - l.scored < 4500 ? endTotal(l.arrows) : null;
  };
  const lastShot = (l: Lane | null) => (l?.shot && t >= l.shot.at && t - l.shot.at < 2600 ? l.shot : null);
  const roundDone = (l: Lane | null) => (l?.done && t >= l.done.at && t - l.done.at < 6500 ? l.done : null);
  const roundSum = (l: Lane | null) => (roundDone(l)?.sum ?? (l ? l.ends.reduce((s2, n) => s2 + n, 0) : 0));
  const w = wind(t);

  return (
    <>
      {/* every lane: the archer's bow, the arrow in flight, the arrows standing in the boss, the end's score over it */}
      {LN.map((ln, k) => {
        const l = st.lanes[k];
        const ew = endWord(l);
        return (
          <div key={k}>
            <i ref={(el) => { bowEls.current[k] = el; }} className="archery-bow" style={{ width: BOW_W, height: BOW_H, backgroundSize: `${BOW_W * BOW_N}px ${BOW_H}px`, display: 'none' }} />
            <i ref={(el) => { flyEls.current[k] = el; }} className="archery-fly" style={{ display: 'none', '--fl': ln.colour } as CSSProperties} />
            {l && isFace(l.tgt) && l.arrows.filter((a) => t >= a.at).map((a, j) => {
              const p = roomPoint(k, l.tgt, a.x, a.y), b = BOSS[k][l.tgt];
              if (Math.hypot(p.x - b[0], p.y - b[1]) > FACE_R * 1.55) return null;      // (in the bales behind: lost)
              return <i key={j} className={`archery-stuck${a.rh ? ' rh' : ''}`} style={{ left: p.x - 0.5, top: p.y - 0.5, zIndex: 3, '--fl': ln.colour } as CSSProperties} />;
            })}
            {ew != null && <b className={`archery-end${ew >= 27 ? ' gold' : ''}`} style={{ left: BOSS[k][l!.tgt][0], top: BOSS[k][l!.tgt][1] - 24, zIndex: 3500 }}>{ew}</b>}
            {l && lastShot(l) && lastShot(l)!.out !== 'miss' && !isFace(l.tgt) && (() => {
              const a = lastShot(l)!, p = roomPoint(k, l.tgt, a.x, a.y);
              return (
                <>
                  {a.out !== 'apple' && a.out !== 'plate' && <i className="archery-stuck" style={{ left: p.x - 0.5, top: p.y - 0.5, zIndex: 3, '--fl': ln.colour } as CSSProperties} />}
                  <b className={`archery-word ${a.out}`} style={{ left: p.x, top: p.y - 18, zIndex: 3500 }}>{WORD[a.out]}</b>
                </>
              );
            })()}
            {!mini && <i className="archery-hot" title={l ? (l.by === me?.id ? `Lane ${k + 1}: yours` : `${nameOf(l.by)} is shooting from lane ${k + 1}`) : `Lane ${k + 1}: click to step up to the line`} style={{ ...box(ln.hit), zIndex: 6 }} onClick={goLane(k)} />}
            {!mini && [0, 1, 2].map((j) => <i key={j} className="archery-hot" title={`Lane ${k + 1}, ${TARGETS[j].m} m: shoot at this target`} style={{ left: BOSS[k][j][0] - 15, top: BOSS[k][j][1] - 15, width: 30, height: 40, zIndex: 7 }} onClick={goLane(k, j)} />)}
          </div>
        );
      })}
      {/* the flags at the tops of their poles */}
      {FLAGS.map(([x, y], j) => <i key={j} ref={(el) => { flagEls.current[j] = el; }} className="archery-flag" style={{ left: x, top: y - 1, width: FLAG_W, height: FLAG_H, backgroundSize: `${FLAG_W * FLAG_F}px ${FLAG_H * FLAG_N}px`, zIndex: y + 2 }} />)}
      {/* the plates swinging (over a patch of what is behind them), the apple knocked off */}
      <i ref={plateBg} className="archery-patch" style={{ ...box(PL.bg), backgroundImage: `url(/basement/archery/platesbg${sfx}.png)`, zIndex: 2, display: 'none' }} />
      {PL.hangs.map(([x, y], j) => <i key={j} ref={(el) => { plateEls.current[j] = el; }} className="archery-plate" style={{ left: x - PL.cell[0] / 2, top: y, width: PL.cell[0], height: PL.cell[1], backgroundSize: `${PL.cell[0] * 2}px ${PL.cell[1]}px`, zIndex: 3, display: 'none' }} />)}
      <i ref={appleBg} className="archery-patch" style={{ ...box(CR.bg), backgroundImage: `url(/basement/archery/applebg${sfx}.png)`, zIndex: 2, display: 'none' }} />
      <i ref={appleEl} className="archery-apple" style={{ left: CR.apple[0] - CR.cell[0] / 2, top: CR.apple[1] - CR.cell[1] + 2, width: CR.cell[0], height: CR.cell[1], zIndex: 4, display: 'none' }} />
      {!mini && <i className="archery-hot" title="The steel plates: click to shoot at them" style={{ left: PL.hangs[0][0] - 10, top: PL.hangs[0][1] - 14, width: PL.hangs[4][0] - PL.hangs[0][0] + 20, height: 34, zIndex: 7 }} onClick={goFun(3)} />}
      {!mini && <i className="archery-hot" title="The foam deer: click to shoot at it" style={{ ...box(DR.box), zIndex: 7 }} onClick={goFun(4)} />}
      {!mini && <i className="archery-hot" title="The apple on the scarecrow's head: click to try it (for the brave)" style={{ ...box(CR.box), zIndex: 7 }} onClick={goFun(5)} />}
      {/* the chalkboard: the records */}
      <div className={`archery-board${lit ? ' lit' : ''}`} style={{ ...box(BOARD.area), zIndex: lit ? 2984 : BOARD.z }}>
        {[0, 1, 2].map((j) => <span key={j}><em>{TARGETS[j].m}M</em>{lead.end[j][0] ? <>{short(lead.end[j][0][0])}<b>{lead.end[j][0][1].endBest[j]}{lead.end[j][0][1].endX[j] ? <span className="sub">{lead.end[j][0][1].endX[j]}X</span> : null}</b></> : <s>-</s>}</span>)}
        {(() => { const has = [0, 1, 2].filter((k) => lead.round[k][0]), j = has.length ? has[Math.floor(Date.now() / 4000) % has.length] : undefined; return <span><em>RND</em>{j != null ? <>{short(lead.round[j][0][0], 5)}<b>{lead.round[j][0][1].rounds[j]}<span className="sub">{TARGETS[j].m}M</span></b></> : <s>-</s>}</span>; })()}
        <span><em>10S</em>{lead.bulls[0] ? <>{short(lead.bulls[0][0])}<b>{lead.bulls[0][1].tens}</b></> : <s>-</s>}</span>
      </div>
      {!mini && <i className="archery-hot archery-boardhot" title={panel ? 'Shut the records' : 'The chalkboard: click for the records'} style={{ ...box(BOARD.box), zIndex: 2990 }} onClick={(e) => { e.stopPropagation(); setPanel((p) => !p); }} />}
      {/* night: dark, with holes where the lamps throw their light; the lamps glowing */}
      <i className="archery-dusk" style={{ inset: -DUSK_OVER, opacity: dusk, zIndex: 2980, maskImage: holes, WebkitMaskImage: holes } as CSSProperties} />
      {nightK > 0.3 && (T.lamps as number[][]).map(([x, y], j) => <i key={`g${j}`} className="archery-glow" style={{ left: x - 12, top: y - 7, width: 24, height: 14, zIndex: 2982, opacity: Math.min(1, (nightK - 0.3) * 2) }} />)}
      {st.last && t - st.lastAt < 7000 && <b className="archery-last" style={{ zIndex: 3500 }}>{st.last}</b>}
      {/* the large view: my target while I am at the line (or the lane I am watching) */}
      {!mini && viewK >= 0 && (
        <div className={`archery-view${viewK >= 2 ? ' left' : ''}`} style={{ zIndex: 3600, width: VW + 4 }} onClick={(e) => e.stopPropagation()}>
          <div className="av-top">
            <span>Lane {viewK + 1}{isMine ? '' : ` · ${vl ? nameOf(vl.by) : 'nobody'}`}</span>
            <b>{TARGETS[vt].kind === 'face' ? `${TARGETS[vt].m} m` : TARGETS[vt].name}</b>
            <span className="wind">Wind {mph(w) ? `${mph(w)} mph ${w < 0 ? '←' : '→'} (${WIND_NAMES[windRange(w)]})` : 'still'}</span>
          </div>
          <canvas ref={canvas} style={{ width: VW, height: VH }} className={isMine ? 'mine' : ''}
            onPointerDown={(e: ReactPointerEvent<HTMLCanvasElement>) => { e.stopPropagation(); if (!isMine || e.button !== 0) return; try { e.currentTarget.setPointerCapture(e.pointerId); } catch { /* (a pointer that cannot be held: it still works over the view) */ } pointAt(e.currentTarget, e.clientX, e.clientY); startDraw(); }}
            onPointerMove={(e) => { if (isMine) pointAt(e.currentTarget, e.clientX, e.clientY); }}
            onPointerUp={(e) => { e.stopPropagation(); if (isMine) loose(); }}
            onPointerCancel={() => { letDown(); }}
            onContextMenu={(e) => { e.preventDefault(); e.stopPropagation(); letDown(); }} />
          {isMine && vl && <i className="av-hint">{vl.draw || pull ? 'Steady... let go to loose' : 'Press and hold to draw (or Space) · steer with the mouse'}</i>}
          {isMine && vl && TARGETS[vl.tgt].kind !== 'face' && lastShot(vl) && <b key={lastShot(vl)!.at} className={`av-big ${lastShot(vl)!.out}`}>{WORD[lastShot(vl)!.out]}</b>}
          {roundDone(vl) && <b key={`r${vl!.done!.at}`} className="av-big gold round">{roundDone(vl)!.sum}<span className="sub">ROUND OF TEN ENDS, OUT OF 300{roundDone(vl)!.best ? ' · YOUR BEST' : ''}</span></b>}
          {vl && isFace(vl.tgt) && !roundDone(vl) && endWord(vl) != null && <b key={vl.scored} className={`av-big${endWord(vl)! >= 27 ? ' gold' : ''}`}>{endWord(vl)}<span className="sub">{vl.arrows.map(ringName).join(' · ')}</span></b>}
          <div className="av-bar">
            {vl && isFace(vl.tgt) ? <>
              <span className="arrows">{Array.from({ length: ARROWS }, (_, j) => { const a = vl.arrows[j]; return <i key={j} className={a && t >= a.at ? `r${a.out === 'miss' ? 'm' : a.s}${a.xx ? ' x' : ''}` : 'none'}>{a && t >= a.at ? ringName(a) : '·'}</i>; })}</span>
              <span>End <b>{endTotal(vl.arrows.filter((a) => t >= a.at))}</b></span>
              <span>Round <b>{roundSum(vl)}</b> <span className="sub">{roundDone(vl) ? ENDS : vl.ends.length}/{ENDS} ends</span></span>
            </> : <span>{vl ? 'Novelty targets: one arrow at a time' : 'Nobody is shooting here'}</span>}
          </div>
          {isMine && <div className="av-tgts">
            {TARGETS.map((tg, j) => <button key={j} type="button" className={vl?.tgt === j ? 'on' : ''} title={`${tg.kind === 'face' ? `The ${tg.name.toLowerCase()} target, ${tg.m} m` : `The ${tg.name.toLowerCase()}`} (${j + 1})`} onClick={(e) => { e.stopPropagation(); choose(j); }}>{tg.kind === 'face' ? `${tg.m} m` : tg.name}</button>)}
            <button type="button" className="out" onClick={(e) => { e.stopPropagation(); stepOut(); }}>Step back (Esc)</button>
          </div>}
          {!isMine && <div className="av-tgts"><button type="button" className="out" onClick={(e) => { e.stopPropagation(); setWatch(-1); }}>Close</button></div>}
        </div>
      )}
      {panel && !mini && (
        <div className="archery-panel" style={{ zIndex: 3800 }} onClick={(e) => { e.stopPropagation(); setPanel(false); }} title="Click (or Esc) to shut">
          {[0, 1, 2].map((j) => <div key={`e${j}`}><h4>Best end at {TARGETS[j].m} m (30 is perfect)</h4>
            {lead.end[j].length ? lead.end[j].slice(0, 3).map(([id, c], i) => <span key={id} className={id === me?.id ? 'me' : ''}><em>{i + 1}</em>{users[id]?.name ?? c.name}<b>{c.endBest[j]}{c.endX[j] ? ` (${c.endX[j]}X)` : ''}</b><i>{new Date(c.endAt[j]).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}</i></span>) : <span className="none">-</span>}</div>)}
          {[0, 1, 2].map((j) => <div key={j}><h4>Best round at {TARGETS[j].m} m (ten ends)</h4>
            {lead.round[j].length ? lead.round[j].slice(0, 3).map(([id, c], i) => <span key={id} className={id === me?.id ? 'me' : ''}><em>{i + 1}</em>{users[id]?.name ?? c.name}<b>{c.rounds[j]}</b><i>{new Date(c.roundAt[j]).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}</i></span>) : <span className="none">-</span>}</div>)}
          <h4>Bullseyes (tens), for good</h4>
          {lead.bulls.length ? lead.bulls.slice(0, 5).map(([id, c], i) => <span key={id} className={id === me?.id ? 'me' : ''}><em>{i + 1}</em>{users[id]?.name ?? c.name}<b>{c.tens}</b><i>{c.xs} X</i></span>) : <span className="none">-</span>}
          {lead.apples.length > 0 && <><h4>Apples shot off the scarecrow</h4>{lead.apples.slice(0, 3).map(([id, c], i) => <span key={id}><em>{i + 1}</em>{users[id]?.name ?? c.name}<b>{c.apples}</b></span>)}</>}
          {myCard && <p>You: {myCard.ends} ends, {myCard.arrows} arrows, {myCard.tens} tens ({myCard.xs} X){myCard.plates ? `, ${myCard.plates} plates rung` : ''}{myCard.deer ? `, ${myCard.deer} deer` : ''}{myCard.robin ? `, ${myCard.robin} Robin Hood${myCard.robin > 1 ? 's' : ''}` : ''}{myCard.crows ? `, and you have shot the scarecrow ${myCard.crows} time${myCard.crows > 1 ? 's' : ''}` : ''}.</p>}
          <p className="small">Click a lane's spot or a target to shoot. Watching? Click a lane's number at the line to see its target.</p>
        </div>
      )}
      {!mini && LN.map((ln, k) => st.lanes[k] && st.lanes[k]!.by !== me?.id && <i key={`w${k}`} className="archery-hot" title={`Watch lane ${k + 1} (${nameOf(st.lanes[k]!.by)})`} style={{ left: ln.x - 29, top: 206, width: 13, height: 21, zIndex: 8 }} onClick={(e) => { e.stopPropagation(); setWatch(watch === k ? -1 : k); }} />)}
    </>
  );
}
