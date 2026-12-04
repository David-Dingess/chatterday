// The drive-in (scripts/basement/drivein.py draws it; server/basement/drivein.ts keeps the programme; the numbers both
// share are in ./drivein-logic.ts).
//
// Drawn over the picture: on the screen (16:9, like a 1080p share), whoever is sharing their screen, as the house's
// projector and TVs show it (a still that changes once a minute, their name on it; a click opens the real thing).
// When nobody is, the feature: a little looping picture drawn here in code in its own widescreen frame (letterboxed
// on the screen): a western, a creature feature, a space serial, a car chase, a romance on a pier, and the
// intermission's dancing snacks, by the server's clock so everybody sees the same frame. The night: dark, the screen's
// light flickering over the cars and the faces in the colours of the picture, the projector's beam over the lot with
// dust drifting in it, the neon, the windows, the marquee's bulbs and letters (what is on); headlamps flashing and
// horns, popcorn thrown at the screen; the swings' chains and seats, swinging with whoever sits on one.
//
// By day the projector is off: the screen is blank and washed out (a screen share still shows).
//
// Click the popcorn machine for a bucket of popcorn. Sat in a car: honk, flash your lights, throw popcorn. Sit on a
// swing and it swings. (The projection booth is scenery.)
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, MouseEvent as ReactMouseEvent } from 'react';
import { hooks, send, setPrefs, toast, useStore } from '../store';
import { gameShot, sharedGame } from '../games';
import { watchScreens } from '../voice';
import { drawn } from './index';
import type { FitBody, FitLayout, FitProps } from './index';
import { daylight } from './outside.tsx';
import { kit } from './yardkit.tsx';
import { END_MS, FEATURES, FLASH_MS, ID, LEADER_MS, phaseOf, POP_FLY, REEL_MS, TITLE_MS } from './drivein-logic';
import type { DriveIn, Show } from './drivein-logic';
import { LAYOUT } from './drivein.gen';
import './drivein.css';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats as FitLayout['seats'];
const FACE = T.face as number[];
const [FX, FY, FW, FH] = FACE;
const PORT = T.port as number[];
type Car = { kind: string; name: string; box: number[]; lamps: number[][]; dir: number; seats: number[] };
const CARS = T.cars as Car[];
const CAR_OF: Record<number, number> = {};
CARS.forEach((c, k) => c.seats.forEach((n) => { CAR_OF[n] = k; }));
const SWINGS = new Set<number>(T.swings as number[]);
const SWING_HANG = T.swingHang as number[][];
/** The feature's own frame (a widescreen film, letterboxed on the 16:9 screen), and how far in from its left the
 *  screen shows of each reel (the part with the story in it). */
const RW = 240, RH = 76, LB = Math.round((FH - RH) / 2);
const CROP = [40, 30, 45, 40, 50];
/** Where the swings' chains and seats are drawn (round both swings, room dots), and the depth they are drawn at. */
const SWING_BOX = [SWING_HANG[0][0] - 12, SWING_HANG[0][1] - 1, SWING_HANG[1][0] - SWING_HANG[0][0] + 24, SWING_HANG[0][2] - SWING_HANG[0][1] + 14];
const SWING_Z = SEATS[(T.swings as number[])[0]].y - 1;
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const myId = () => useStore.getState().me?.id ?? '';
const drivein = () => useStore.getState().fits[ID] as DriveIn | undefined;
const DUSK_OVER = 3;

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

/** Headlamps flashing and horns (car, when, which), and popcorn in the air (from, when, its seed), as heard. */
const flashes: { car: number; at: number; honk: boolean }[] = [];
const throws: { x: number; y: number; at: number; seed: number; key: string }[] = [];
let bump = () => {};
hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.state?.now) heardNow(Number(d.state.now));
  if (d.op === 'honk' || d.op === 'flash') {
    const car = Number(d.car);
    if (!CARS[car]) return;
    flashes.push({ car, at: performance.now(), honk: d.op === 'honk' });
    if (flashes.length > 12) flashes.shift();
    if (d.op === 'honk') honk(); else click();
    bump();
  }
  if (d.op === 'popcorn') {
    throws.push({ x: Number(d.x) || 0, y: Number(d.y) || 0, at: performance.now(), seed: Number(d.seed) || 1, key: `${d.by}:${d.at}` });
    if (throws.length > 10) throws.shift();
    whoosh(); for (let k = 0; k < 4; k++) popAt(POP_FLY * 0.75 + k * 70);
    bump();
  }
});

// ── sounds: small, and only for whoever is here ──
const snd = () => (useStore.getState().presence[myId()]?.floor === ID ? kit(ID, true) : null);
function honk() { const k = snd(); if (!k) return; for (const at of [0, 0.22]) { k.tone(k.now + at, 392, 380, 0.16, 0.035, 'square'); k.tone(k.now + at, 494, 480, 0.16, 0.03, 'square'); } }
function click() { const k = snd(); if (!k) return; k.burst(k.now, 0.03, 'highpass', 2400, 0.25); k.burst(k.now + 0.5, 0.03, 'highpass', 2400, 0.2); }
function whoosh() { const k = snd(); if (!k) return; k.burst(k.now, 0.18, 'bandpass', 1400, 0.12); }
function popAt(ms: number) { const k = snd(); if (!k) return; k.burst(k.now + ms / 1000, 0.025, 'highpass', 3000, 0.22); }

// ── where I am ──
function mySeat(): number {
  const s = useStore.getState(), p = s.me ? s.presence[s.me.id] : undefined;
  if (!p || p.floor !== ID || p.place !== 'here') return -1;
  return Number(/^b(\d+)$/.exec(p.at?.seat ?? '')?.[1] ?? -1);
}
function seatedAt(): number {
  const n = mySeat();
  if (n < 0) return -1;
  const q = SEATS[n], at = drawn.get(myId());
  return at && Math.abs(at.x - q.x) < 3 && Math.abs(at.y - q.y) < 3 ? n : -1;
}

// ── hover words, and the swings ──
const SAYS: Record<number, string> = {};
for (const [n, s] of Object.entries((T.carSays ?? {}) as Record<string, string>)) SAYS[Number(n)] = s;
(T.chairs as number[]).forEach((n) => { SAYS[n] = 'Sit in the lawn chair'; });
(T.swings as number[]).forEach((n) => { SAYS[n] = 'Have a go on the swing'; });
(T.picnic as number[]).forEach((n) => { SAYS[n] = 'Sit at the picnic table'; });
export const says = (seat: number) => SAYS[seat];
/** How far swing i's seat is lowered just now (toward us as it swings forward, up as it swings back), while somebody
 *  sits on it; an empty swing hangs still. The page's clock: each swing at its own pace. */
const swingOn: boolean[] = [false, false];
const swingSeen = [0, 0];
function swingDy(i: number) {
  if (!swingOn[i]) return 0;
  const q = SWING_HANG[i], L = q[2] - q[1], th = 0.42 * Math.sin((2 * Math.PI * Date.now()) / (2600 + i * 230) + i * 1.9);
  return 0.5 * L * Math.sin(th) - L * (1 - Math.cos(th));
}
/** Sat on a swing, they go with it. */
export function body(uid: string, key: string, x: number, y: number): FitBody | null {
  const m = /^b(\d+)$/.exec(key), n = m ? Number(m[1]) : -1;
  if (!SWINGS.has(n)) return null;
  const q = SEATS[n];
  if (Math.abs(x - q.x) > 0.5 || Math.abs(y - q.y) > 0.5) return null;
  const i = (T.swings as number[]).indexOf(n);
  swingOn[i] = true; swingSeen[i] = performance.now();
  return { dy: Math.round(swingDy(i)) };
}

// ── the reels: drawn in the screen's own dots ──
type G = CanvasRenderingContext2D;
const FONT: Record<string, string> = {
  A: '010 101 111 101 101', B: '110 101 110 101 110', C: '011 100 100 100 011', D: '110 101 101 101 110', E: '111 100 110 100 111',
  F: '111 100 110 100 100', G: '011 100 101 101 011', H: '101 101 111 101 101', I: '111 010 010 010 111', J: '001 001 001 101 010',
  K: '101 101 110 101 101', L: '100 100 100 100 111', M: '101 111 111 101 101', N: '110 101 101 101 101', O: '010 101 101 101 010',
  P: '110 101 110 100 100', Q: '010 101 101 110 011', R: '110 101 110 101 101', S: '011 100 010 001 110', T: '111 010 010 010 010',
  U: '101 101 101 101 111', V: '101 101 101 101 010', W: '101 101 111 111 101', X: '101 101 010 101 101', Y: '101 101 010 010 010',
  Z: '111 001 010 100 111', '0': '111 101 101 101 111', '1': '010 110 010 010 111', '2': '110 001 010 100 111', '3': '110 001 010 001 110',
  '4': '101 101 111 001 001', '5': '111 100 110 001 110', '6': '011 100 111 101 111', '7': '111 001 010 010 010', '8': '111 101 111 101 111',
  '9': '111 101 111 001 110', '.': '000 000 000 000 010', ' ': '000 000 000 000 000', '-': '000 000 111 000 000', '!': '010 010 010 000 010',
  "'": '010 010 000 000 000', '?': '110 001 010 000 010', ',': '000 000 000 010 100',
};
const textW = (s: string, k = 1) => (s.length * 4 - 1) * k;
function text(g: G, s: string, x: number, y: number, col: string, k = 1) {
  g.fillStyle = col;
  let cx = Math.round(x);
  for (const ch of s.toUpperCase()) {
    const rows = (FONT[ch] ?? FONT[' ']).split(' ');
    rows.forEach((r, ry) => { for (let i = 0; i < 3; i++) if (r[i] === '1') g.fillRect(cx + i * k, Math.round(y) + ry * k, k, k); });
    cx += 4 * k;
  }
}
const ctext = (g: G, s: string, y: number, col: string, k = 1) => text(g, s, (FW - textW(s, k)) / 2, y, col, k);
function R(g: G, x: number, y: number, w: number, h: number, col: string) { g.fillStyle = col; g.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h)); }
function disc(g: G, cx: number, cy: number, r: number, col: string) {
  g.fillStyle = col;
  for (let y = -r; y <= r; y++) { const w = Math.round(Math.sqrt(Math.max(0, r * r - y * y))); g.fillRect(Math.round(cx - w), Math.round(cy + y), w * 2 + 1, 1); }
}
const wrap = (v: number, n: number) => ((v % n) + n) % n;
const hash = (n: number) => { let h = Math.imul(n ^ 0x9e3779b9, 0x85ebca6b); h ^= h >>> 13; h = Math.imul(h, 0xc2b2ae35); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };

function sky(g: G, cols: string[], h: number) { const b = h / cols.length; cols.forEach((c, i) => R(g, 0, i * b, RW, b + 1, c)); }

function western(g: G, e: number) {
  sky(g, ['#f6d27a', '#f4b860', '#f0984a', '#e47a3a', '#d0603a'], 46);
  disc(g, 186, 24, 10, '#fff2b8'); R(g, 174, 26, 25, 1, '#f0984a'); R(g, 174, 30, 25, 1, '#f0984a');
  // far mesas, slow; the ground; cacti, quick
  for (let k = 0; k < 4; k++) {
    const x = wrap(k * 90 - e * 0.004, RW + 90) - 60;
    g.fillStyle = '#a24a3a';
    g.beginPath(); g.moveTo(x, 46); g.lineTo(x + 8, 30 + (k % 2) * 4); g.lineTo(x + 40, 30 + (k % 2) * 4); g.lineTo(x + 50, 46); g.fill();
    R(g, x + 8, 30 + (k % 2) * 4, 32, 1, '#c86a4a');
  }
  R(g, 0, 46, RW, 30, '#d89a52');
  for (let k = 0; k < 30; k++) R(g, wrap(k * 37 - e * 0.09, RW + 20) - 10, 50 + (k * 7) % 24, 4, 1, '#b8783a');
  for (let k = 0; k < 4; k++) {
    const x = wrap(k * 71 - e * 0.06, RW + 40) - 20, y = 60 + (k % 2) * 8;
    R(g, x, y - 14, 3, 15, '#3a6a30'); R(g, x - 4, y - 10, 2, 5, '#3a6a30'); R(g, x - 4, y - 7, 4, 2, '#3a6a30'); R(g, x + 4, y - 12, 2, 6, '#3a6a30'); R(g, x + 3, y - 8, 3, 2, '#3a6a30');
    R(g, x, y - 14, 1, 15, '#5a8a40');
  }
  // the riders: the hero ahead, the black hat gaining and falling back; dust behind them
  const leg = Math.floor(e / 110) % 2;
  const horse = (x: number, y: number, coat: string, shirt: string, hat: string) => {
    for (let k = 0; k < 4; k++) R(g, x - 4 - k * 4 - (e / 40 % 6), y + 7 + (k % 2), 3, 2, 'rgba(230,200,150,0.7)');
    R(g, x, y, 16, 6, coat); R(g, x + 14, y - 4, 4, 5, coat); R(g, x + 16, y - 5, 4, 3, coat);
    R(g, x - 2, y, 3, 2, '#3a2010');
    const l = leg ? [1, 5, 10, 13] : [3, 7, 8, 12];
    for (const lx of l) R(g, x + lx, y + 6, 1, 4, coat);
    R(g, x + 5, y - 6, 4, 6, shirt); R(g, x + 4, y - 8, 6, 1, hat); R(g, x + 5, y - 10, 4, 2, hat); R(g, x + 6, y - 8, 2, 1, '#e8b890');
  };
  const vx = 80 + Math.sin(e / 2300) * 22, hx = 150 + Math.sin(e / 1500) * 8;
  horse(vx, 50 + Math.sin(e / 90) * 1, '#2a1a12', '#5a2a2a', '#141414');
  horse(hx, 48 + Math.sin(e / 95 + 1), '#8a5028', '#3a6ab0', '#f4f1e6');
  const shot = e % 4200;
  if (shot < 400) { disc(g, vx + 24 + shot / 30, 43, 1 + shot / 120, 'rgba(255,255,255,0.8)'); if (shot < 80) R(g, vx + 20, 43, 4, 1, '#fff6a0'); }
  if (e > 20_000 && e < 26_000) text(g, 'YEE-HAW!', hx - 6, 30, '#3a1a10');
  if (e > 36_000 && e < 42_000) text(g, 'THIS TOWN AIN\'T', 60, 8, '#5a2010'), text(g, 'BIG ENOUGH', 74, 15, '#5a2010');
}

function creature(g: G, e: number) {
  sky(g, ['#16181c', '#1e2126', '#262a30', '#30343a'], 44);
  disc(g, 34, 16, 8, '#e8e8e2'); disc(g, 37, 14, 7, '#c8c8c2'); disc(g, 34, 16, 6, '#f2f2ec');
  for (let k = 0; k < 30; k++) R(g, (k * 53) % RW, (k * 17) % 30, 1, 1, k % 3 ? '#8a8a8a' : '#d8d8d8');
  // the city across the lake, a searchlight sweeping from it
  for (let k = 0; k < 14; k++) {
    const x = 120 + k * 9, h = 6 + ((k * 7) % 11);
    R(g, x, 44 - h, 8, h, '#3a3e44');
    for (let w = 0; w < h - 2; w += 3) if ((k + w) % 3) R(g, x + 2 + (w % 2) * 3, 44 - h + 2 + w, 1, 1, '#c8c8b8');
  }
  const sa = Math.sin(e / 1700) * 0.7;
  g.fillStyle = 'rgba(220,220,210,0.13)';
  g.beginPath(); g.moveTo(170, 40); g.lineTo(170 + Math.sin(sa - 0.08) * -90, 40 - Math.cos(sa - 0.08) * 90); g.lineTo(170 + Math.sin(sa + 0.08) * -90, 40 - Math.cos(sa + 0.08) * 90); g.fill();
  R(g, 0, 44, RW, 32, '#24282e');
  for (let k = 0; k < 22; k++) R(g, wrap(k * 41 + e * 0.01 * (k % 2 ? 1 : -1), RW), 48 + (k * 5) % 26, 6 + k % 5, 1, '#4a5058');
  // the Thing: up out of the lake, then lumbering, roaring
  const rise = Math.min(1, Math.max(0, (e - 5000) / 7000));
  const mx = 70 + (e > 12_000 ? Math.sin((e - 12_000) / 3000) * 30 : 0), my = 76 - rise * 52 + Math.sin(e / 400) * 1;
  const body = '#7a8278', dark = '#4a5048';
  R(g, mx - 9, my + 12, 18, 30, body); R(g, mx - 7, my, 14, 14, body);
  R(g, mx - 7, my, 3, 40, '#8e968c'); R(g, mx + 6, my + 12, 3, 30, dark);
  for (let s = 0; s < 5; s++) R(g, mx + 8, my + 2 + s * 6, 3, 3, dark);
  const roar = (e % 6000) > 4200 && rise >= 1;
  R(g, mx - 5, my + 4, 3, 2, '#ffffff'); R(g, mx + 2, my + 4, 3, 2, '#ffffff');
  R(g, mx - 4, my + 9, 8, roar ? 4 : 1, '#101010');
  const arm = Math.sin(e / 500) * 3;
  R(g, mx - 15, my + 14 + arm, 7, 3, body); R(g, mx + 8, my + 14 - arm, 7, 3, body);
  R(g, mx - 16, my + 17 + arm, 1, 2, '#e8e8e2'); R(g, mx + 14, my + 17 - arm, 1, 2, '#e8e8e2');
  if (roar) text(g, 'ROAAAR!', mx + 14, my - 4, '#f2f2ec');
  // people running along the shore, screaming
  for (let k = 0; k < 5; k++) {
    const x = wrap(e * 0.03 + k * 50, RW + 40) - 20, l = Math.floor(e / 120 + k) % 2;
    R(g, x, 39, 2, 4, '#d8d8d0'); R(g, x, 37, 2, 2, '#e8e8e0'); R(g, x + (l ? -1 : 2), 43, 1, 1, '#d8d8d0');
    if (k === 2 && rise >= 1) text(g, 'EEK', x - 4, 30, '#e8e8e0');
  }
  if (e > 26_000) {                                   // the biplanes
    for (let k = 0; k < 2; k++) {
      const a = e / 1100 + k * Math.PI;
      const px = mx + Math.cos(a) * 26, py = my - 4 + Math.sin(a) * 6;
      R(g, px - 3, py, 7, 2, '#c8c8c0'); R(g, px - 1, py - 2, 3, 6, '#a8a8a0');
    }
  }
}

function space(g: G, e: number) {
  R(g, 0, 0, RW, RH, '#05060e');
  for (let k = 0; k < 70; k++) {
    const sp = 0.004 + (k % 3) * 0.008;
    R(g, wrap((k * 97) % RW - e * sp, RW), (k * 31) % RH, 1, 1, k % 3 === 2 ? '#ffffff' : k % 3 ? '#8a8ab0' : '#5a5a7a');
  }
  // the ringed planet
  disc(g, 186, 22, 12, '#c86a40'); R(g, 174, 18, 25, 2, '#a8502a'); R(g, 176, 26, 22, 2, '#e08a5a');
  g.fillStyle = '#e8c890'; for (let x = -22; x <= 22; x++) { const y = Math.round(22 + x * 0.18 + Math.sqrt(Math.max(0, 1 - (x / 22) ** 2)) * 3); if (Math.abs(x) > 11 || y > 25) g.fillRect(186 + x, y, 1, 1); }
  // the rocket, bobbing, its flame flickering
  const rx = 60 + Math.sin(e / 2600) * 20, ry = 36 + Math.sin(e / 700) * 5;
  const fl = 4 + Math.floor(hash(Math.floor(e / 60)) * 5);
  R(g, rx - 6 - fl, ry - 1, fl, 3, '#ff9a2a'); R(g, rx - 6 - fl / 2, ry, fl / 2, 1, '#fff2a0');
  R(g, rx - 6, ry - 3, 20, 7, '#c8ccd4'); R(g, rx - 6, ry - 3, 20, 1, '#f4f6f9'); R(g, rx - 6, ry + 3, 20, 1, '#7a808a');
  R(g, rx + 14, ry - 2, 3, 5, '#c8ccd4'); R(g, rx + 17, ry - 1, 2, 3, '#d82a2a');
  R(g, rx - 6, ry - 6, 4, 3, '#d82a2a'); R(g, rx - 6, ry + 4, 4, 3, '#d82a2a');
  R(g, rx + 6, ry - 1, 3, 3, '#3a8ad8'); R(g, rx + 6, ry - 1, 1, 1, '#c8e8ff');
  // the saucer, zigzagging, firing its ray; the rocket firing back
  const sx = 170 + Math.sin(e / 1300) * 30, sy = 40 + Math.sin(e / 410) * 10;
  R(g, sx - 10, sy, 21, 3, '#8ad870'); R(g, sx - 7, sy - 1, 15, 1, '#b8f0a0'); R(g, sx - 4, sy - 4, 9, 3, '#c8e8ff');
  for (let k = 0; k < 5; k++) R(g, sx - 8 + k * 4, sy + 1, 1, 1, Math.floor(e / 150 + k) % 2 ? '#fff6a0' : '#d82a2a');
  const z = e % 3000;
  if (z < 500) for (let x = sx - 12; x > rx + 20; x -= 4) R(g, x, sy + 1 + (rx - x) * ((ry - sy) / (sx - rx)) * -1, 2, 1, '#8aff70');
  if (z > 1500 && z < 1800) for (let x = rx + 20; x < sx - 10; x += 5) R(g, x, ry + ((x - rx) / (sx - rx)) * (sy - ry), 3, 1, '#ff6a5a');
  if (z > 1750 && z < 2100) for (let k = 0; k < 8; k++) R(g, sx + Math.cos(k) * (z - 1750) / 30, sy + Math.sin(k) * (z - 1750) / 40, 1, 1, '#fff6a0');
  if (e > REEL_MS - END_MS - 6000) text(g, 'TO BE CONTINUED...', CROP[2] + (FW - textW('TO BE CONTINUED...')) / 2, 6, '#fff6a0');
}

function chase(g: G, e: number) {
  sky(g, ['#0a0e20', '#10162c', '#161e38'], 40);
  // the city going by: towers with lit windows, slow; streetlamps, quick
  for (let k = 0; k < 10; k++) {
    const x = wrap(k * 30 - e * 0.02, RW + 30) - 30, h = 14 + (k * 13) % 22;
    R(g, x, 46 - h, 26, h, '#1a2036');
    for (let w = 0; w < h - 4; w += 4) for (let c = 0; c < 4; c++) if (hash(k * 50 + w * 7 + c) > 0.45) R(g, x + 3 + c * 6, 46 - h + 3 + w, 2, 2, '#f2d878');
  }
  R(g, 0, 46, RW, 30, '#2a2c34');
  R(g, 0, 46, RW, 1, '#4a4e58');
  for (let k = 0; k < 12; k++) R(g, wrap(k * 24 - e * 0.25, RW + 24) - 12, 62, 12, 1, '#e8e4d8');
  for (let k = 0; k < 5; k++) {
    const x = wrap(k * 60 - e * 0.18, RW + 60) - 30;
    R(g, x, 26, 1, 20, '#5a5e68'); R(g, x - 1, 25, 5, 1, '#5a5e68'); R(g, x + 3, 26, 2, 1, '#fff2c0');
    g.fillStyle = 'rgba(255,240,180,0.1)'; g.beginPath(); g.moveTo(x + 3, 27); g.lineTo(x - 6, 47); g.lineTo(x + 14, 47); g.fill();
  }
  const car = (x: number, y: number, body: string, top: string, cop: boolean) => {
    const bob = Math.round(Math.sin(e / 70 + x) * 0.6);
    R(g, x, y + bob, 26, 6, body); R(g, x + 6, y - 4 + bob, 13, 4, top); R(g, x + 8, y - 3 + bob, 4, 3, '#8ab0d8'); R(g, x + 13, y - 3 + bob, 4, 3, '#8ab0d8');
    R(g, x + 24, y + 1 + bob, 2, 2, '#fff2c0'); R(g, x, y + 1 + bob, 1, 2, '#ff3a3a');
    const sp = Math.floor(e / 60) % 2;
    for (const wx of [x + 4, x + 18]) { R(g, wx, y + 5, 5, 4, '#101014'); R(g, wx + 1 + sp * 2, y + 6, 1, 1, '#8a8e96'); }
    if (cop) { const on = Math.floor(e / 200) % 2; R(g, x + 10, y - 6 + bob, 2, 2, on ? '#ff3030' : '#601010'); R(g, x + 13, y - 6 + bob, 2, 2, on ? '#303060' : '#4060ff'); }
  };
  const hx = 150 + Math.sin(e / 1800) * 14, px = 70 + Math.sin(e / 1400 + 1) * 20;
  const jump = e % 9000 > 7600 ? Math.sin(((e % 9000) - 7600) / 1400 * Math.PI) * 10 : 0;
  car(hx, 56 - jump, '#d82a2a', '#a81a1a', false);
  car(px, 58, '#e8e8ec', '#202024', true);
  if (Math.floor(e / 200) % 2) { g.fillStyle = 'rgba(255,40,40,0.08)'; g.fillRect(0, 0, RW, RH); } else { g.fillStyle = 'rgba(40,80,255,0.08)'; g.fillRect(0, 0, RW, RH); }
  if (e % 9000 > 7700 && e % 9000 < 8800) text(g, 'WHOA!', hx + 4, 36 - jump, '#fff6a0');
  for (let k = 0; k < 6; k++) R(g, px + 28 + hash(Math.floor(e / 50) + k) * 30, 63, 1, 1, '#fff6a0');
}

function romance(g: G, e: number) {
  const u = Math.min(1, e / REEL_MS);
  const mixc = (a: number[], b: number[], t: number) => `rgb(${a.map((v, i) => Math.round(v + (b[i] - v) * t)).join(',')})`;
  const tops = [[248, 168, 112], [240, 138, 120], [200, 110, 150], [140, 90, 160]], nights = [[30, 30, 70], [40, 40, 90], [60, 50, 110], [80, 60, 120]];
  sky(g, tops.map((c, i) => mixc(c, nights[i], Math.min(1, u * 1.4))), 44);
  const sunY = 22 + u * 40;
  if (sunY < 46) disc(g, 170, sunY, 9, '#fff0b8');
  if (u > 0.45) { disc(g, 206, 34 - Math.min(1, (u - 0.45) * 3) * 22, 6, '#f4f1e6'); for (let k = 0; k < 20; k++) if (hash(k) < u) R(g, (k * 61) % RW, (k * 13) % 30, 1, 1, '#f4f1e6'); }
  R(g, 0, 44, RW, 32, mixc([58, 74, 138], [20, 26, 60], u));
  for (let k = 0; k < 30; k++) {
    const y = 46 + (k * 7) % 30, x = (u > 0.45 ? 206 : 170) + Math.sin(e / 400 + k) * (4 + (y - 44) * 0.4);
    R(g, x - 3, y, 6, 1, u > 0.45 ? '#c8c8e8' : '#f8d890');
  }
  // the pier, its lamp
  R(g, 0, 40, 130, 4, '#6a4a30'); R(g, 0, 40, 130, 1, '#8a6a48');
  for (let x = 4; x < 130; x += 14) R(g, x, 44, 2, 14, '#4a3220');
  R(g, 110, 22, 2, 18, '#2a2a30'); R(g, 107, 20, 8, 3, '#2a2a30'); R(g, 108, 23, 6, 2, '#fff2c0');
  if (u > 0.3) { g.fillStyle = 'rgba(255,240,180,0.15)'; g.beginPath(); g.moveTo(111, 24); g.lineTo(96, 40); g.lineTo(126, 40); g.fill(); }
  // the two of them: walking to meet, then sat with their legs over the edge, hearts going up
  const meet = 25_000, a = Math.min(1, e / meet);
  const x1 = 10 + a * 76, x2 = 128 - a * 34;
  const walk = e < meet ? Math.floor(e / 160) % 2 : 0;
  const sat = e > meet + 3000;
  const person = (x: number, dress: boolean) => {
    if (sat) { R(g, x, 33, 3, 6, '#141018'); R(g, x, 30, 3, 3, '#141018'); R(g, x + 1, 39, 2, 4, '#141018'); return; }
    R(g, x, 29, 3, 3, '#141018'); R(g, x, 32, 3, 6, '#141018');
    if (dress) R(g, x - 1, 36, 5, 2, '#141018');
    R(g, x + walk, 38, 1, 2, '#141018'); R(g, x + 2 - walk, 38, 1, 2, '#141018');
  };
  person(sat ? 92 : x1, false); person(sat ? 96 : x2, true);
  if (e > meet) for (let k = 0; k < 4; k++) {
    const t = ((e - meet) / 1000 + k * 0.7) % 3;
    const hx = 94 + Math.sin(t * 3 + k) * 4, hy = 28 - t * 9;
    R(g, hx, hy, 1, 1, '#ff7aa8'); R(g, hx + 2, hy, 1, 1, '#ff7aa8'); R(g, hx - 1, hy + 1, 5, 1, '#ff5a90'); R(g, hx, hy + 2, 3, 1, '#ff5a90'); R(g, hx + 1, hy + 3, 1, 1, '#ff5a90');
  }
  const gx = wrap(e * 0.02, RW + 40) - 20;
  R(g, gx, 12 + Math.sin(e / 300) * 2, 2, 1, '#f4f1e6'); R(g, gx + 2, 11 + Math.sin(e / 300) * 2, 2, 1, '#f4f1e6'); R(g, gx - 2, 11 + Math.sin(e / 300) * 2, 2, 1, '#f4f1e6');
  if (e > 40_000) for (let k = 0; k < 10; k++) {       // fireworks over the sea at the end
    const t = ((e - 40_000) / 900 + k * 0.37) % 1.5, cx = 150 + (k * 37) % 80, cy = 12 + (k * 11) % 16;
    if (t < 1) for (let s = 0; s < 8; s++) R(g, cx + Math.cos(s * 0.785) * t * 8, cy + Math.sin(s * 0.785) * t * 8, 1, 1, ['#ff7aa8', '#fff6a0', '#8ad8ff'][k % 3]);
  }
}

/** The intermission: snacks dancing in a row (the popcorn, a cola, a hot dog, a box of candy), stars, the words. */
function snacks(g: G, e: number, words: string, small: boolean) {
  R(g, 0, 0, FW, FH, '#1a0c20');
  for (let k = 0; k < 40; k++) if (Math.floor(e / 300 + k) % 5) R(g, (k * 59) % FW, (k * 23) % FH, 1, 1, k % 2 ? '#f2d878' : '#ff9ad0');
  R(g, 0, FH - 3, FW, 3, '#7a1a2a');
  const beat = e / 420;
  const base = small ? FH - 3 : FH - 10;
  const s = small ? 1 : 2;
  const xs = [-78, -26, 26, 78].map((d) => FW / 2 + d * (small ? 0.55 : 1) * (s === 2 ? 1 : 1.6) / (small ? 1.6 : 1));
  xs.forEach((cx, k) => {
    const hop = Math.abs(Math.sin(beat * Math.PI / 2 + k * 0.8)) * 4 * s;
    const y = base - 16 * s - hop, leg = Math.floor(beat + k) % 2;
    const P = (x: number, yy: number, w: number, h: number, c: string) => R(g, cx + x * s, y + yy * s, w * s, h * s, c);
    P(-3, 14, 1, 3 + leg, '#f4f1e6'); P(2, 14, 1, 4 - leg, '#f4f1e6');                 // legs
    P(-6, 6 - leg * 2, 2, 1, '#f4f1e6'); P(5, 6 - (1 - leg) * 2, 2, 1, '#f4f1e6');       // arms waving
    if (k === 0) { for (let i = -4; i < 4; i++) P(i, 3, 1, 11, i % 2 ? '#d82a2a' : '#f4f1e6'); for (let i = -4; i < 4; i += 2) P(i, 1, 2, 2, '#fff2c0'); P(-3, 0, 2, 1, '#f2c860'); P(1, 0, 2, 1, '#fff6d8'); }
    if (k === 1) { P(-3, 2, 7, 12, '#d82a2a'); P(-3, 2, 7, 1, '#f4f1e6'); P(1, -3, 1, 5, '#f4f1e6'); P(-2, 6, 5, 3, '#f4f1e6'); }
    if (k === 2) { P(-5, 6, 11, 4, '#e8b060'); P(-6, 5, 13, 2, '#c8502a'); P(-4, 4, 9, 1, '#f2d020'); }
    if (k === 3) { P(-3, 2, 7, 12, '#f2c230'); P(-3, 5, 7, 3, '#3a7ad8'); P(-2, 1, 5, 1, '#f4f1e6'); }
    P(-2, k === 2 ? 7 : 8, 1, 1, '#141018'); P(1, k === 2 ? 7 : 8, 1, 1, '#141018');    // faces
    P(-1, k === 2 ? 9 : 10, 2, 1, '#141018');
  });
  if (words) { const k = textW(words, 2) < FW - 8 ? 2 : 1; ctext(g, words, small ? 4 : 10, Math.floor(e / 400) % 2 ? '#fff6a0' : '#ffd060', k); }
}

/** The leader before a reel (a countdown on grey, the sweep going round), its title card, THE END. */
function leader(g: G, e: number) {
  R(g, 0, 0, FW, FH, '#6a6a66');
  const n = 3 - Math.floor(e / (LEADER_MS / 3)), a = ((e % (LEADER_MS / 3)) / (LEADER_MS / 3)) * Math.PI * 2;
  g.strokeStyle = '#e8e8e2'; g.lineWidth = 1;
  g.beginPath(); g.arc(FW / 2, FH / 2, 30, 0, Math.PI * 2); g.stroke(); g.beginPath(); g.arc(FW / 2, FH / 2, 24, 0, Math.PI * 2); g.stroke();
  R(g, 0, FH / 2, FW, 1, '#e8e8e2'); R(g, FW / 2, 0, 1, FH, '#e8e8e2');
  g.fillStyle = 'rgba(30,30,28,0.45)'; g.beginPath(); g.moveTo(FW / 2, FH / 2); g.arc(FW / 2, FH / 2, 40, -Math.PI / 2, -Math.PI / 2 + a); g.fill();
  ctext(g, String(Math.max(1, n)), FH / 2 - 10, '#f2f2ec', 4);
}
function title(g: G, name: string, e: number) {
  R(g, 0, 0, FW, FH, '#0e0c10');
  const k = textW(name, 3) < FW - 10 ? 3 : 2;
  ctext(g, name, FH / 2 - (5 * k) / 2 - 4, '#f2e6c8', k);
  if (e > 600) ctext(g, 'IN GLORIOUS PIXELS', FH / 2 + 12, '#a89a80');
}

const REELS = [western, creature, space, chase, romance];
/** Everything the screen shows at server time t for a showing (the canvas, in its own dots). */
function drawScreen(g: G, show: Show, t: number) {
  const { phase, e } = phaseOf(show, t);
  g.setTransform(1, 0, 0, 1, 0, 0);
  if (phase === 'reel') {
    if (e < LEADER_MS) leader(g, e);
    else if (e < LEADER_MS + TITLE_MS) title(g, FEATURES[show.reel].marquee, e - LEADER_MS);
    else if (e > REEL_MS - END_MS) { R(g, 0, 0, FW, FH, '#0e0c10'); ctext(g, 'THE END', FH / 2 - 7, '#f2e6c8', 3); }
    else {
      // the film in its own frame, letterboxed: black bars over and under it
      R(g, 0, 0, FW, FH, '#050506');
      g.save(); g.beginPath(); g.rect(0, LB, FW, RH); g.clip(); g.translate(-CROP[show.reel], LB);
      REELS[show.reel](g, e);
      g.restore();
    }
  } else snacks(g, e, 'INTERMISSION', false);
  // the film: grain, a scratch now and then, the light breathing
  const f = Math.floor(t / 83);
  for (let k = 0; k < 14; k++) R(g, hash(f * 31 + k) * FW, hash(f * 17 + k + 5) * FH, 1, 1, hash(f + k * 3) > 0.5 ? 'rgba(255,255,255,0.35)' : 'rgba(0,0,0,0.35)');
  if (hash(f * 7) > 0.8) R(g, hash(f * 13) * FW, 0, 1, FH, 'rgba(255,255,240,0.18)');
  g.fillStyle = `rgba(0,0,0,${(0.03 + hash(f * 3) * 0.07).toFixed(3)})`; g.fillRect(0, 0, FW, FH);
}

// ── the night ──
const PREVIEW = new URLSearchParams(location.search);

export function Room({ layout, mini }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as DriveIn | undefined;
  const me = useStore((s) => s.me);
  const users = useStore((s) => s.users);
  const presence = useStore((s) => (s.me ? s.presence[s.me.id] : undefined));
  const allPresence = useStore((s) => s.presence);
  const previews = useStore((s) => s.previews);
  const voiceChannel = useStore((s) => s.voice.channelId);
  const watchingScreens = useStore((s) => s.view.kind === 'stage');
  const [light, setLight] = useState(() => daylight(new Date()));
  const [, tick] = useState(0);
  const [tone, setTone] = useState<[number, number, number, number]>([200, 210, 255, 0.5]);
  const canvas = useRef<HTMLCanvasElement>(null);
  const swingCv = useRef<HTMLCanvasElement>(null), chainCv = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    bump = () => tick((n) => n + 1);
    const t = window.setInterval(() => tick((n) => n + 1), 250);
    const l = window.setInterval(() => setLight(daylight(new Date())), 30_000);
    return () => { window.clearInterval(t); window.clearInterval(l); bump = () => {}; };
  }, []);
  useEffect(() => { if (st?.now && !skews.length) heardNow(st.now); }, [st]);
  const dusk = Math.min(0.84, (1 - light) * 0.84), night = 1 - light;
  const projector = night > 0.45 || PREVIEW.get('projector') === 'on';
  useEffect(() => {
    const c = [42, 50, 38].map((v, i) => Math.round(v + ([8, 10, 26][i] - v) * dusk));
    document.documentElement.style.setProperty('--drivein-bg', `rgb(${c.join(',')})`);
    return () => { document.documentElement.style.removeProperty('--drivein-bg'); };
  }, [dusk]);

  // sat down: watching (the server's playing(): "at the movies"); up or gone: not
  const seatKey = presence?.floor === ID && presence?.place === 'here' ? presence?.at?.seat ?? '' : '';
  useEffect(() => {
    if (mini || !me) return;
    const on = /^b\d+$/.test(seatKey);
    send({ t: 'fit', id: ID, op: 'watch', on, seat: on ? Number(seatKey.slice(1)) : -1 });
    return () => { if (on) send({ t: 'fit', id: ID, op: 'watch', on: false }); };
  }, [mini, me?.id, seatKey]);

  // a bucket of popcorn in my hand (as the server's own presence says): the drive-in's server is told, so it will take
  // my throws (and only while I have one)
  const popSince = presence?.drink?.kind === 'popcorn' ? presence.drink.since : 0;
  useEffect(() => { if (!mini && popSince && presence?.floor === ID) send({ t: 'fit', id: ID, op: 'bucket' }); }, [mini, popSince, presence?.floor]);

  // the picture, at twelve frames a second; the colour of its light, now and then
  useEffect(() => {
    let raf = 0, last = 0, lastTone = 0;
    const probe = document.createElement('canvas'); probe.width = 1; probe.height = 1;
    const pg = probe.getContext('2d', { willReadFrequently: true });
    const loop = (tm: number) => {
      raf = requestAnimationFrame(loop);
      if (tm - last < (mini ? 250 : 83)) return;
      last = tm;
      const s = drivein(), cv = canvas.current;
      if (!s || !cv) return;
      if (cv.width !== FW || cv.height !== FH) { cv.width = FW; cv.height = FH; }
      const g = cv.getContext('2d');
      if (!g) return;
      g.imageSmoothingEnabled = false;
      drawScreen(g, s.show, now());
      if (pg && tm - lastTone > 300) {
        lastTone = tm;
        pg.drawImage(cv, 0, 0, 1, 1);
        const d = pg.getImageData(0, 0, 1, 1).data;
        const lum = (0.3 * d[0] + 0.59 * d[1] + 0.11 * d[2]) / 255;
        setTone([d[0], d[1], d[2], lum]);
      }
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [mini, projector]);

  // the swings' chains and seats, every frame: still, or swinging with whoever sits on one
  useEffect(() => {
    if (mini) return;
    let raf = 0;
    const draw = () => {
      raf = requestAnimationFrame(draw);
      const cv = swingCv.current, cf = chainCv.current, [bx, by, bw, bh] = SWING_BOX;
      if (!cv || !cf) return;
      for (const c of [cv, cf]) if (c.width !== bw || c.height !== bh) { c.width = bw; c.height = bh; }
      const g = cv.getContext('2d'), gf = cf.getContext('2d');
      if (!g || !gf) return;
      g.clearRect(0, 0, bw, bh); gf.clearRect(0, 0, bw, bh);
      SWING_HANG.forEach(([x, top, rest], i) => {
        if (performance.now() - swingSeen[i] > 400) swingOn[i] = false;          // (nobody on it: it hangs still)
        const seatY = Math.round(rest + swingDy(i)) - by, cx = x - bx;
        // the chains in front of whoever sits there (their hands on them), the seat behind them, under them
        for (const side of [-7, 7]) for (let y = top - by; y <= seatY; y++) { gf.fillStyle = y % 2 ? '#6a707a' : '#b8bdc4'; gf.fillRect(cx + side, y, 1, 1); }
        g.fillStyle = '#121216'; g.fillRect(cx - 7, seatY - 1, 15, 3);
        g.fillStyle = '#2a2a30'; g.fillRect(cx - 7, seatY, 15, 1);
        g.fillStyle = '#4a4a54'; g.fillRect(cx - 7, seatY - 1, 15, 1);
      });
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [mini]);

  if (!st) return null;
  const t = now();
  const p = phaseOf(st.show, t);
  const feature = FEATURES[st.show.reel];
  const next = FEATURES[(st.show.reel + 1) % FEATURES.length];
  const pn = performance.now();
  const n = seatedAt();
  const inCar = n >= 0 && CAR_OF[n] !== undefined ? CAR_OF[n] : -1;
  const myDrink = presence?.drink?.kind;
  const hole = (x: number, y: number, rx: number, ry: number, inner = 0) => `radial-gradient(${rx}px ${ry}px at ${x + DUSK_OVER}px ${y + DUSK_OVER}px, rgba(0,0,0,${inner}) 0%, rgba(0,0,0,${0.35 + inner * 0.5}) 45%, #000 100%)`;
  const glowA = projector ? night * (0.35 + tone[3] * 0.75) : 0;
  /** The beam's colour: warm white, tinted a little by the picture (never darkened by a dark reel). */
  const beamCol = `rgb(${[255, 251, 232].map((v, i) => Math.round(v + (tone[i] - v) * 0.35)).join(',')})`;
  const holes = [...layout.lights.map((l) => hole(l.x, l.y, l.rx * 1.15, l.ry * 1.15, 0.25)), ...(projector ? [hole(FX + FW / 2, FY + FH + 40, FW * 0.62, 90, Math.min(0.6, glowA * 0.6))] : [])].join(', ');
  const W = layout.w, H = layout.h;
  const clipFace = `polygon(evenodd, 0 0, 100% 0, 100% 100%, 0 100%, 0 0, ${FX + DUSK_OVER}px ${FY + DUSK_OVER}px, ${FX + FW + DUSK_OVER}px ${FY + DUSK_OVER}px, ${FX + FW + DUSK_OVER}px ${FY + FH + DUSK_OVER}px, ${FX + DUSK_OVER}px ${FY + FH + DUSK_OVER}px, ${FX + DUSK_OVER}px ${FY + DUSK_OVER}px)`;

  // somebody sharing their screen: theirs is on the screen (the house's projector's rule: my voice channel's first,
  // else anybody's), a still once a minute, as the projector upstairs has it; a click opens the real thing
  const sharers = Object.values(users).filter((u) => allPresence[u.id]?.voice?.sharing && allPresence[u.id]?.state !== 'offline');
  const mineShare = sharers.filter((u) => allPresence[u.id]!.voice!.channelId === voiceChannel);
  const sharer = (mineShare.length ? mineShare : sharers)[0];
  const shareGame = sharer ? sharedGame(allPresence[sharer.id]) : null;
  const watchShare = (e: ReactMouseEvent) => { e.stopPropagation(); if (mini || !sharer) return; setPrefs({ roomOpen: true }); void watchScreens(allPresence[sharer.id]!.voice!.channelId); };

  // clicks
  const walkTo = (x: number, y: number) => { const at = me ? drawn.get(me.id) : undefined; if (!at || Math.hypot(at.x - x, at.y - y) > 20) send({ t: 'place', place: 'here', x, y }); };
  const clickPopcorn = (e: ReactMouseEvent) => {
    e.stopPropagation();
    walkTo(T.popcorn.foot[0], T.popcorn.foot[1]);
    send({ t: 'fit', id: ID, op: 'bucket' });
    if (myDrink !== 'popcorn') send({ t: 'drink', kind: 'popcorn' });
  };
  const honkNow = (op: 'honk' | 'flash') => (e: ReactMouseEvent) => { e.stopPropagation(); if (inCar >= 0) send({ t: 'fit', id: ID, op, car: inCar }); };
  const throwNow = (e: ReactMouseEvent) => {
    e.stopPropagation();
    if (myDrink !== 'popcorn') return toast('No popcorn: get a bucket at the snack bar (the machine in its window).');
    const at = me ? drawn.get(me.id) : undefined;
    if (at) send({ t: 'fit', id: ID, op: 'popcorn', x: at.x, y: at.y });
  };

  return (
    <>
      {/* the picture on the screen (blank by day), under the people in front of it */}
      <canvas ref={canvas} className="drivein-screen" style={{ ...box(FACE), zIndex: 1, opacity: projector ? 1 : 0 }} />
      {/* somebody's screen share, on the screen in place of the feature */}
      {sharer && (
        <div className={`bar-tv on drivein-share${shareGame ? ' game' : ''}${projector ? '' : ' day'}`} title={`${sharer.name} is sharing their screen: click to watch`} style={{ ...box(FACE), zIndex: 2 }} onClick={watchShare}>
          {shareGame ? <img src={gameShot(shareGame, FW, FH)} alt="" draggable={false} />
            : !watchingScreens && previews[sharer.id] ? <img src={previews[sharer.id]} alt="" /> : <i className={`static${watchingScreens ? ' held' : ''}`} />}
          <small>{sharer.name}</small>
        </div>
      )}
      {/* the swings: the seats (under whoever sits on one), the chains (in front of them) */}
      {!mini && <canvas ref={swingCv} className="drivein-swings" style={{ ...box(SWING_BOX), zIndex: SWING_Z }} />}
      {!mini && <canvas ref={chainCv} className="drivein-swings" style={{ ...box(SWING_BOX), zIndex: SWING_Z + 2 }} />}
      {/* night: dark, holes where the lamps throw their light, the screen's own light let through */}
      <i className="drivein-dusk" style={{ inset: -DUSK_OVER, opacity: dusk, zIndex: 2980, maskImage: holes, WebkitMaskImage: holes, clipPath: projector ? clipFace : undefined } as CSSProperties} />
      {night > 0.3 && <>
        {(T.lamps as number[][]).map(([x, y], j) => <i key={`g${j}`} className="drivein-glow" style={{ left: x - 12, top: y - 7, width: 24, height: 14, zIndex: 2982, opacity: Math.min(1, (night - 0.3) * 2) }} />)}
        {(T.windows as number[][]).map((r, j) => <i key={`w${j}`} className="drivein-window" style={{ ...box(r), zIndex: 2983, opacity: Math.min(0.65, (night - 0.3) * 1.3) }} />)}
        <i className="drivein-neon" style={{ ...box([T.neon.box[0], T.neon.box[1], T.neon.box[2] + 1, T.neon.box[3] + 1]), zIndex: 2985, opacity: Math.min(1, (night - 0.3) * 2) }} />
        <div className="drivein-bulbs" style={{ zIndex: 2984, opacity: Math.min(1, (night - 0.3) * 2) }}>
          {(T.marquee.bulbs as number[][]).map(([x, y], j) => <i key={j} style={{ left: x - 1, top: y - 1, animationDelay: `${-((j % 4) * 0.25).toFixed(2)}s` }} />)}
        </div>
        <i className="drivein-board" style={{ ...box(T.marquee.board), zIndex: 2983, opacity: Math.min(0.7, (night - 0.3) * 1.4) }} />
      </>}
      {/* the screen's light over the lot, in the colours of the picture, flickering; the projector's beam, dust in it */}
      {projector && !mini && <>
        <i className="drivein-spill" style={{ left: 0, top: FY + FH - 6, width: W, height: 230, zIndex: 2986, opacity: Math.min(0.9, glowA), '--c': `rgb(${tone[0]},${tone[1]},${tone[2]})` } as CSSProperties} />
        <svg className="drivein-beam" width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{ zIndex: 2987, opacity: Math.min(1, night * 1.2) }}>
          <defs>
            <linearGradient id="drivein-beam-g" gradientUnits="userSpaceOnUse" x1={PORT[0]} y1={PORT[1]} x2={FX + FW / 2} y2={FY + FH / 2}>
              <stop offset="0" stopColor="#fffbe8" stopOpacity="0.5" />
              <stop offset="0.45" stopColor={beamCol} stopOpacity="0.3" />
              <stop offset="1" stopColor={beamCol} stopOpacity="0.16" />
            </linearGradient>
          </defs>
          <polygon points={`${PORT[0] - 1},${PORT[1]} ${PORT[0] + 2},${PORT[1]} ${FX + FW - 6},${FY + FH - 2} ${FX + 6},${FY + FH - 2}`} fill="url(#drivein-beam-g)" />
        </svg>
        <div className="drivein-dust" style={{ zIndex: 2988 }}>
          {MOTES.map((m, j) => <i key={j} style={{ left: m.x, top: m.y, animationDelay: `${-m.d}s`, animationDuration: `${m.s}s` }} />)}
        </div>
      </>}
      {/* headlamps and horns */}
      {flashes.filter((f) => pn - f.at < FLASH_MS).map((f, j) => {
        const c = CARS[f.car], e = pn - f.at;
        const on = f.honk ? e < 260 || (e > 420 && e < 620) : e < 320 || (e > 520 && e < FLASH_MS);
        return (
          <span key={`${f.at}-${j}`}>
            {on && c.lamps.map(([x, y], i) => <i key={i} className="drivein-lamp" style={{ left: x - 4, top: y - 3, zIndex: 2990 }} />)}
            {on && <i className={`drivein-cone ${c.dir < 0 ? 'up' : 'down'}`} style={{ left: c.box[0] - 6, top: c.dir < 0 ? c.box[1] - 58 : c.box[1] + c.box[3] - 4, width: c.box[2] + 12, height: 60, zIndex: 2989 }} />}
            {f.honk && e < 900 && <b className="drivein-word" style={{ left: c.box[0] + c.box[2] / 2, top: c.box[1] - 10, zIndex: 3500 }}>HONK!</b>}
          </span>
        );
      })}
      {/* popcorn in the air */}
      {throws.filter((p2) => pn - p2.at < POP_FLY + 700).map((p2) => Array.from({ length: 7 }, (_, k) => {
        const tx = FX + 12 + hash(p2.seed + k) * (FW - 24), ty = FY + FH * (0.35 + hash(p2.seed * 3 + k) * 0.55);
        return (
          <i key={`${p2.key}-${k}`} className="drivein-kx" style={{ left: p2.x, top: p2.y - 22, zIndex: 2995, '--dx': `${tx - p2.x}px`, animationDelay: `${k * 40}ms` } as CSSProperties}>
            <i className="drivein-ky" style={{ '--dy': `${ty - (p2.y - 22)}px`, '--peak': `${Math.min(-30, ty - (p2.y - 22) - 26)}px`, animationDelay: `${k * 40}ms` } as CSSProperties} />
          </i>
        );
      }))}
      {/* the marquee's letters: now, next, and whether a screen is on (by day: tonight's bill) */}
      <div className="drivein-letters" style={{ ...box(T.marquee.board), zIndex: 300 }}>
        {projector ? <>
          <span>NOW {sharer ? `${sharer.name.toUpperCase().slice(0, 10)}'S SCREEN` : p.phase === 'reel' ? feature.marquee : 'INTERMISSION'}</span>
          <span>NEXT {next.marquee}</span>
        </> : <>
          <span>TONIGHT AT DUSK</span>
          <span>{FEATURES[st.show.reel].marquee}</span>
        </>}
        <span>{sharer ? 'SCREEN SHARE ON' : 'SHARE YOUR SCREEN'}</span>
      </div>
      {/* the ticket-seller's word */}
      {/* what can be clicked */}
      {!mini && <>
        <i className="drivein-hot" title={myDrink === 'popcorn' ? 'The popcorn machine (you have a bucket)' : 'The popcorn machine: a bucket of popcorn'} style={{ ...box([T.popcorn.box[0] - 2, T.popcorn.box[1] - 3, T.popcorn.box[2] + 4, T.popcorn.box[3] + 8]), zIndex: 2991 }} onClick={clickPopcorn} />
      </>}
      {/* sat in a car: the horn, the lights, the popcorn; anywhere else with popcorn: the popcorn */}
      {!mini && (inCar >= 0 || (n >= 0 && myDrink === 'popcorn')) && (
        <div className="drivein-hud" style={{ zIndex: 3400 }} onClick={(e) => e.stopPropagation()}>
          {inCar >= 0 && <span className="car">{CARS[inCar].name}</span>}
          {inCar >= 0 && <button type="button" title="Honk the horn (everybody hears it)" onClick={honkNow('honk')}>Honk</button>}
          {inCar >= 0 && <button type="button" title="Flash the headlights" onClick={honkNow('flash')}>Flash lights</button>}
          <button type="button" className={myDrink === 'popcorn' ? '' : 'off'} title={myDrink === 'popcorn' ? 'Throw a handful of popcorn at the screen' : 'Get a bucket of popcorn at the snack bar first'} onClick={throwNow}>Throw popcorn</button>
        </div>
      )}
      {/* a word of what is going on, for anyone just arrived */}
      {!mini && !sharer && p.phase === 'reel' && p.e < 6000 && <b className="drivein-last" style={{ zIndex: 3300 }}>Now showing: {feature.name}{projector ? '' : ' (tonight, after dark)'}</b>}
    </>
  );
}

/** Dust in the beam: points inside its wedge, each drifting and twinkling. */
const MOTES = Array.from({ length: 26 }, (_, k) => {
  const u = 0.15 + hash(k * 7 + 1) * 0.8, v = hash(k * 11 + 3);
  const ax = PORT[0], ay = PORT[1], bx = FX + 6 + v * (FW - 12), by = FY + FH - 2;
  return { x: Math.round(ax + (bx - ax) * u), y: Math.round(ay + (by - ay) * u), d: hash(k * 5) * 6, s: 5 + hash(k * 3) * 5 };
});
