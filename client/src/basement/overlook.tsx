// The mountain overlook (scripts/basement/overlook.py draws it; server/basement/overlook.ts keeps the shouts, the
// marmots and the wind; the rules both share are in ./overlook-logic.ts).
//
// Drawn over the picture: the sky of the hour behind the view (blue by day, gold and rose at sunrise and sunset with the
// sun going down behind the ridges, the moon as full as it is tonight, stars and the Milky Way), clouds drifting, the
// view itself in the season's colours (dimmed at night), cloud lying in the valley's hollows (thickest in the morning,
// rising), a hawk circling, the odd car on the valley road, and at night the town's lights and the cars' headlights.
// On the shelf: the cairn (scenery, the same pile on every page) swaying a little in the wind; the hammocks swinging
// gently, whoever sits in one with it; the marmots popping up by their rocks; the lanterns after dark.
//
// The echo point: shout something and watch it roll out over the valley and come back three times. The binoculars show
// the valley close up, by the hour.
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, MouseEvent as ReactMouseEvent } from 'react';
import { hooks, send, toast, useStore } from '../store';
import { OutdoorFall, SeasonAir, useOutdoorWeather, useSceneArt } from '../season';
import { drawn } from './index';
import type { FitBody, FitProps } from './index';
import { daylight } from './outside.tsx';
import { kit } from './yardkit.tsx';
import {
  atEcho, balance, COLOURS, ECHO_BACK, ECHO_GAP, ECHO_MAX, ECHO_MS, ID, PX_PER_CM, rng, staticPile,
} from './overlook-logic';
import type { Echo, Look, Stone } from './overlook-logic';
import { LAYOUT } from './overlook.gen';
import './overlook.css';
import { houseFormat } from '../clock';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats;
const W = LAYOUT.w;
const VH = (T.sky as number[])[3];
const CF = T.cairn.foot as number[];                 // the foundation's flat top, middle
const PILE = staticPile();
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const myId = () => useStore.getState().me?.id ?? '';
const look = () => useStore.getState().fits[ID] as Look | undefined;
const here = () => useStore.getState().presence[myId()]?.floor === ID;
const DUSK_OVER = 3;
const PREVIEW = new URLSearchParams(location.search);
const hash = (n: number) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

// ── the server's clock: how far mine is ahead of it, the least of the last few readings (as on the rooftop) ──
let skew = 0;
const skews: { v: number; at: number }[] = [];
function heardNow(n: number) {
  const t = Date.now();
  skews.push({ v: t - n, at: t });
  while (skews.length > 24 || (skews.length > 3 && t - skews[0].at > 120_000)) skews.shift();
  skew = Math.min(...skews.map((s) => s.v));
}
const now = () => Date.now() - skew;

// ── what has been heard: shouts (kept here too, so they play out whatever state says) ──
const echoes = new Map<number, Echo>();
hooks.fit.push((d) => {
  if (d.id !== ID) return;
  const s = d.state as Look | undefined;
  if (s?.now) heardNow(Number(s.now));
  if (s?.echoes) for (const e of s.echoes) if (!echoes.has(e.id)) echoes.set(e.id, e);
  if (d.op === 'echo' && d.e) {
    const e = d.e as Echo;
    if (typeof e.id === 'number' && !echoes.has(e.id)) { echoes.set(e.id, e); whoosh(); }
  }
  if (d.op === 'hush' && here()) toast('Your voice needs a moment: shout again in a few seconds.');
});
const first = (n: string) => n.split(' ')[0];

// ── seats' hover words ──
const SAYS: Record<number, string> = {};
(T.hammocks as number[]).forEach((n) => { SAYS[n] = 'Sit in the hammock'; });
(T.picnic as number[]).forEach((n) => { SAYS[n] = 'Sit at the picnic table'; });
(T.bench as number[]).forEach((n) => { SAYS[n] = 'Sit on the granite bench, facing the view'; });
export const says = (seat: number) => SAYS[seat];

// ── the hammocks: swinging gently toward us and back (a hammock swings across its ropes), more with somebody in it ──
type Slung = { x: number; y: number; w: number; h: number; img: number; seat: number; z: number };
const SLUNG = (T.slung ?? []) as Slung[];
const seatOf = (key: string) => { const m = /^b(\d+)$/.exec(key); return m ? Number(m[1]) : -1; };
/** How far down the middle of a hammock hangs just now (dots), with somebody in it or not. */
function swingOf(k: number, loaded: boolean, t: number) {
  return (loaded ? 2.4 : 0.9) * (0.5 + 0.5 * Math.sin(t / 1150 + k * 2.1));
}
/** Whoever sits in a hammock rides it down and up (in the summer: in the winter it is rolled up, a log to sit on). */
let cold = false;
export function body(_uid: string, key: string, x: number): FitBody | null {
  if (cold) return null;
  const n = seatOf(key);
  const k = SLUNG.findIndex((s) => s.seat === n);
  if (k < 0 || Math.abs(x - SEATS[n].x) > 2) return null;
  return { dy: Math.round(swingOf(k, true, performance.now())) };
}

// ── the hour, and the sky through the day ──
function hourNow() {
  const f = PREVIEW.get('hour');
  if (f) return ((Number(f) % 24) + 24) % 24;
  const p = houseFormat('overlook1', { hour: 'numeric', minute: 'numeric', hour12: false }, 'en-US').formatToParts(new Date());
  return (Number(p.find((q) => q.type === 'hour')?.value ?? 12) % 24) + Number(p.find((q) => q.type === 'minute')?.value ?? 0) / 60;
}
// top, middle, at the horizon
const NIGHT = ['#03061a', '#0a1030', '#1a1c40'];
const SKIES: [number, string[]][] = [
  [0, NIGHT], [4.8, NIGHT], [5.6, ['#141a48', '#4a3a6e', '#c87a6a']], [6.3, ['#3a5aa8', '#c08aa0', '#ffb070']], [7.2, ['#4a82d0', '#9cc0e8', '#f8dcb0']],
  [8.5, ['#3e84dc', '#86bcf0', '#cfe6f8']], [16.8, ['#3e84dc', '#86bcf0', '#cfe6f8']], [18.2, ['#3a62b0', '#d8a07a', '#ffc880']],
  [19.1, ['#2a2a6a', '#c0607a', '#ff8a4a']], [20, ['#10143a', '#3a2a5a', '#8a4a5a']], [21, NIGHT], [24, NIGHT],
];
const hex = (c: string) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
const lerpC = (a: string, b: string, t: number) => `rgb(${hex(a).map((v, i) => Math.round(v + (hex(b)[i] - v) * t)).join(',')})`;
function skyCols(h: number) {
  for (let k = 1; k < SKIES.length; k++) {
    const [h1, c1] = SKIES[k], [h0, c0] = SKIES[k - 1];
    if (h <= h1) { const t = (h - h0) / (h1 - h0 || 1); return c0.map((c, i) => lerpC(c, c1[i], t)); }
  }
  return NIGHT;
}
/** How golden the light is: most at sunset, some at sunrise. */
const goldOf = (h: number) => Math.max(0, 1 - Math.abs(h - 18.9) / 1.2) * 0.8 + Math.max(0, 1 - Math.abs(h - 6.4) / 0.9) * 0.5;
/** The sun across the sky (it rises over the left-hand ridges and sets behind the right-hand ones). */
function sunAt(h: number) {
  const t = (h - 6.2) / (19.4 - 6.2);
  if (t < -0.05 || t > 1.05) return null;
  return { x: 30 + t * 470, y: 66 - Math.sin(Math.max(0, Math.min(1, t)) * Math.PI) * 54 + (t < 0 || t > 1 ? 8 : 0), low: 1 - Math.sin(Math.max(0, Math.min(1, t)) * Math.PI) };
}
/** The moon by night, and how lit it is (from a new moon known to the minute; plenty for a picture). */
function moonAt(h: number) {
  const hh = h < 12 ? h + 24 : h;
  const t = (hh - 19.6) / (30.4 - 19.6);
  if (t < -0.05 || t > 1.05) return null;
  const days = ((Date.now() - Date.UTC(2000, 0, 6, 18, 14)) / 86_400_000) % 29.530588;
  return { x: 500 - t * 470, y: 64 - Math.sin(Math.max(0, Math.min(1, t)) * Math.PI) * 50, age: days / 29.530588 };
}
const STARS = Array.from({ length: 170 }, (_, k) => [hash(k * 3.1) * W, hash(k * 7.7) * 66, 0.3 + hash(k * 1.3) * 0.7, hash(k * 9.1) * 6]);
const CLOUDS = Array.from({ length: 7 }, (_, k) => [hash(k + 40) * 700, 8 + hash(k + 50) * 34, 18 + hash(k + 60) * 30, 0.5 + hash(k + 70)]);

// ── sounds ──
const snd = () => (here() ? kit(ID, true) : null);
function whoosh() { const k = snd(); if (!k) return; for (let i = 0; i < 4; i++) k.burst(k.now + i * ECHO_BACK[0] / 1000, 0.5, 'bandpass', 600, 0.05 * Math.pow(0.55, i)); }
function coin() { const k = snd(); if (!k) return; k.tone(k.now, 1800, 1700, 0.08, 0.04, 'square'); k.tone(k.now + 0.12, 900, 300, 0.3, 0.05, 'triangle'); }

// ── canvases drawn crisp at their real size (as on the rooftop) ──
function zoomOf(el: HTMLElement) {
  const own = (el as HTMLElement & { currentCSSZoom?: number }).currentCSSZoom;
  if (typeof own === 'number' && own > 0) return own;
  let z = 1;
  for (let e: HTMLElement | null = el; e; e = e.parentElement) { const v = parseFloat(e.style.zoom); if (v > 0) z *= v; }
  return z;
}
function crisp(cv: HTMLCanvasElement, w: number, h: number) {
  const k = Math.max(1, Math.ceil(zoomOf(cv) * (window.devicePixelRatio || 1) - 0.05));
  const bw = Math.round(w * k), bh = Math.round(h * k);
  if (cv.width !== bw || cv.height !== bh) { cv.width = bw; cv.height = bh; }
  const g = cv.getContext('2d');
  if (g) { g.setTransform(k, 0, 0, k, 0, 0); g.imageSmoothingEnabled = false; }
  return g;
}
type G = CanvasRenderingContext2D;
const R = (g: G, x: number, y: number, w: number, h: number, c: string) => { g.fillStyle = c; g.fillRect(x, y, w, h); };
const img = (src: string) => { const i = new Image(); i.src = src; return i; };
const HAWK = img('/basement/overlook/hawk.png');
const HAMMOCKS = typeof document !== 'undefined' ? [0, 1].map((k) => [img(`/basement/overlook/hammock${k}.png`), img(`/basement/overlook/hammock${k}lip.png`)]) : [];

/** The pile's sway in the wind: a lean (dots across per dot up), more as the pile nears its limit. */
function leanOf(st: Look | undefined, t: number, worst: number) {
  const wind = st?.wind ?? 0.4;
  const k = (0.0025 + 0.03 * Math.max(0, worst - 0.55) ** 1.5) * (0.5 + wind);
  return k * (Math.sin(t / 650) * 0.7 + Math.sin(t / 233 + 1) * 0.3);
}
/** In the room the pile is drawn in whole dots, each stone at least four tall and two wider than its true size, so it
 *  reads from across the scene; stones share their outline with the one under them. */
const pxH = (k: { h: number }) => Math.max(4, Math.round(k.h * PX_PER_CM) + 2);
const pxW = (k: { w: number }) => Math.max(6, Math.round(k.w * PX_PER_CM) + 2);
const INK = 'rgb(30,22,18)';
/** A stone in the room, crisp: w by h dots, its middle-bottom at (x, y) (rounded to whole dots): a dark outline with
 *  its corners off, its lit top row and left end, its shaded underside and right end, a fleck or two and a seam. */
function pixStone(g: G, x: number, y: number, w: number, h: number, tint: number, seed: number, alpha = 1) {
  const base = hex(COLOURS[tint % COLOURS.length]);
  const c = (k: number) => `rgb(${base.map((v) => Math.max(0, Math.min(255, Math.round(k > 1 ? v + (255 - v) * (k - 1) : v * k)))).join(',')})`;
  const rr = rng(seed);
  const l = Math.round(x - w / 2), b = Math.round(y), t = b - h;
  g.save();
  g.globalAlpha = alpha;
  R(g, l + 1, t + 1, w - 2, h - 2, c(1));                                       // its body
  R(g, l + 1, t + 1, w - 2, 1, c(1.42));                                        // the lit top
  if (h >= 6) R(g, l + 1, t + 2, Math.round((w - 2) * 0.6), 1, c(1.16));
  R(g, l + 1, t + 2, 1, h - 4, c(1.2));                                         // the lit left end
  R(g, l + w - 2, t + 2, 1, h - 3, c(0.72));                                    // the shaded right end
  R(g, l + 1, b - 2, w - 2, 1, c(0.6));                                         // the shaded underside
  for (let i = 0; i < Math.max(1, Math.floor(w / 5)); i++) {                      // flecks
    const fx = l + 2 + Math.floor(rr() * (w - 4)), fy = t + 2 + Math.floor(rr() * Math.max(1, h - 4));
    R(g, fx, fy, 1, 1, rr() < 0.5 ? c(0.78) : c(1.36));
  }
  if (h >= 6 && w >= 10) {                                                        // a seam
    const sx = l + 2 + Math.floor(rr() * (w * 0.4)), sl = 2 + Math.floor(rr() * (w * 0.35));
    R(g, sx, t + 3, sl, 1, c(0.7));
  }
  if (rr() < 0.3) R(g, l + 2 + Math.floor(rr() * (w * 0.5)), t + 1, 2, 1, rr() < 0.6 ? 'rgb(176,196,112)' : 'rgb(226,150,60)');   // lichen
  // the outline, its corners knocked off (now and then one more, a chip)
  const cl = w > 9 && rr() < 0.5 ? 2 : 1, cr = w > 9 && rr() < 0.5 ? 2 : 1;
  R(g, l + cl, t, w - cl - cr, 1, INK);
  R(g, l + 1, b - 1, w - 2, 1, INK);
  R(g, l, t + 1, 1, h - 2, INK);
  R(g, l + w - 1, t + 1, 1, h - 2, INK);
  if (cl > 1) R(g, l + 1, t + 1, 1, 1, INK);
  if (cr > 1) R(g, l + w - 2, t + 1, 1, 1, INK);
  g.restore();
}
/** A soft dark under a stone: on the foundation, or on the stone under it (down and right of it: lit from the top left). */
function contact(g: G, l: number, r: number, y: number, lo: number, hi: number, deep: boolean) {
  const a = Math.max(l, lo), z = Math.min(r, hi);
  if (z <= a) return;
  R(g, a, y, z - a, 1, deep ? 'rgba(16,10,6,0.55)' : 'rgba(16,10,6,0.4)');
  if (deep) R(g, a + 1, y + 1, Math.max(0, z - a), 1, 'rgba(16,10,6,0.28)');
}

/** The room's cairn: crisp pixel stones, swaying a little in the wind. */
function drawRoomCairn(g: G, st: Look | undefined, stones: Stone[], fx: number, fy: number) {
  const s = PX_PER_CM;
  const b = balance(stones);
  const lean = leanOf(st, performance.now(), b.worst);
  let y = fy, prev: [number, number] | null = null;
  for (const k of stones) {
    const w = pxW(k), h = pxH(k);
    const x = Math.round(fx + k.x * s + (fy - y) * lean);
    const l = Math.round(x - w / 2);
    if (!prev) contact(g, l, l + w + 1, fy, fx - 22, fx + 22, true);              // on the foundation
    else contact(g, l + 1, l + w + 1, y + 1, prev[0] + 1, prev[1] - 1, false);   // on the stone under it
    const first = !prev;
    pixStone(g, x, first ? y : y + 1, w, h, k.tint, k.seed);
    prev = [l, l + w];
    y -= first ? h : h - 1;
  }
}

/** The binoculars: the valley close up, by the hour. */
const VW = 200, VVH = 112;
const lit = (c: string, k = 0.25) => lerpC(c, '#ffffff', k);
const dk = (c: string, k = 0.3) => lerpC(c, '#000000', k);
/** The valley through the binoculars, close: a sky, Mt. Ellery with its snow, the far woods, a patchwork of fields with
 *  their furrows and hedgerows, the river with its banks and ripples, the town's houses. */
function land(g: G, t: number, opt: { river?: boolean; town?: boolean; sky?: string[] } = {}) {
  const sky = g.createLinearGradient(0, 0, 0, 44); sky.addColorStop(0, opt.sky?.[0] ?? '#78a8e0'); sky.addColorStop(1, opt.sky?.[1] ?? '#d4e8f4');
  g.fillStyle = sky; g.fillRect(0, 0, VW, 44);
  for (let x = 0; x < VW; x++) {                                     // the peak and its shoulders
    const top = Math.round(Math.max(8 + Math.abs(x - 128) * 0.55, 22 + Math.sin(x / 9) * 2) + Math.sin(x * 1.7) * 0.6);
    for (let y = top; y < 44; y++) {
      const left = x < 128 - (y - 8) * 0.15;
      const snow = y < 20 + Math.sin(x * 0.8) * 2.5;
      R(g, x, y, 1, 1, snow ? (left ? '#ffffff' : '#c4d0e0') : left ? '#9aa6b8' : '#6e7a8e');
    }
    const r = Math.round(32 + Math.sin(x / 13 + 2) * 3 + Math.sin(x / 5) * 1);   // the far ridge, blue in the haze
    const up = Math.sin((x + 1) / 13 + 2) * 3 + Math.sin((x + 1) / 5) - (Math.sin(x / 13 + 2) * 3 + Math.sin(x / 5)) < 0;
    for (let y = r; y < 44; y++) R(g, x, y, 1, 1, y === r ? '#b4c6d8' : hash(x * 31 + y * 7) < 0.18 ? '#7088a0' : up ? '#92aac0' : '#8098b0');
    const tr = Math.round(40 + Math.sin(x / 4.3) * 1.6 + Math.sin(x / 11) * 1.4); // the far woods
    R(g, x, tr, 1, 48 - tr, (x + Math.floor(x / 5)) % 5 < 2 ? '#3c6a40' : '#2b5432');
    if ((x + 2) % 5 === 0) R(g, x, tr, 1, 1, '#5a8a4e');
  }
  // the fields: bands nearer and taller as they come down; each band in patches, furrowed, a hedge between
  const bands = [46, 52, 60, 71, 86, VVH];
  const crops = ['#86ac52', '#a4b45a', '#6e9440', '#c0b464', '#94a85a', '#b8a860'];
  for (let b = 0; b < bands.length - 1; b++) {
    const y0 = bands[b], y1 = bands[b + 1], bh = y1 - y0;
    let x = -Math.floor(hash(b + 90) * 40);
    let k = 0;
    while (x < VW) {
      const pw = 30 + Math.floor(hash(b * 17 + k + 3) * 50) + b * 10;
      const col = crops[Math.floor(hash(b * 31 + k) * crops.length)];
      R(g, x, y0, pw, bh, col);
      R(g, x, y0, pw, 1, lit(col, 0.18));
      const step = Math.max(2, Math.round(bh / 5));
      for (let y = y0 + step; y < y1 - 1; y += step) R(g, x + 1, y, pw - 2, 1, dk(col, 0.12));       // the furrows
      if ((b + k) % 3 === 0) for (let j = 0; j < pw; j += 6) R(g, x + j + (b % 2) * 3, y0 + 2 + (j % 4), 2, 1, lit(col, 0.3));   // bales, or a dry patch
      for (let y = y0; y < y1; y += 2) { R(g, x + pw - 1, y, 2, 2, '#2e5a2e'); R(g, x + pw - 1, y, 1, 1, '#4a7a3e'); }      // the hedge
      x += pw + 1; k++;
    }
    for (let x2 = 0; x2 < VW; x2 += 3) R(g, x2, y1 - 1, 2, 1, (x2 / 3) % 2 ? '#2e5a2e' : '#3c6a3a');
  }
  if (opt.river) {
    const ry = (x: number) => 82 + Math.sin(x / 30 + 1) * 6;
    for (let x = 0; x < VW; x++) {
      const y0 = Math.round(ry(x)), y1 = y0 + 11;
      R(g, x, y0 - 2, 1, 2, '#6a5a3a'); R(g, x, y0 - 2, 1, 1, '#8a7a52');            // the far bank
      R(g, x, y0, 1, y1 - y0, '#7eb0d0'); R(g, x, y0, 1, 2, '#5a8aac');            // the water, the far bank's shadow in it
      R(g, x, y1, 1, 2, '#a08a5a'); R(g, x, y1 + 1, 1, 1, '#c8b47a');               // the near bank, gravel lit
    }
    for (let k = 0; k < 22; k++) {
      const x = Math.floor((hash(k + 200) * VW + t / 90) % VW), y = Math.round(ry(x)) + 3 + Math.floor(hash(k + 300) * 6);
      R(g, x, y, 3 + (k % 3), 1, '#e4f2fa');
    }
  }
  if (opt.town) for (let k = 0; k < 6; k++) {
    const hx = 118 + k * 13, hy = 50 + (k % 2) * 4;
    R(g, hx, hy, 10, 7, '#f2ece0'); R(g, hx + 7, hy, 3, 7, '#c8c0b0');               // the walls, lit and in shade
    const roof = ['#a8483a', '#5a6270', '#b85a3a'][k % 3];
    for (let r = 0; r < 4; r++) R(g, hx - 1 + r, hy - 4 + r, 12 - r * 2, 1, r < 2 ? lit(roof, 0.15) : roof);
    R(g, hx + 2, hy + 2, 2, 2, '#5a7090'); R(g, hx + 6, hy + 2, 1, 2, '#5a7090'); R(g, hx + 4, hy + 4, 2, 3, '#6a4a2a');
  }
}
/** The one view through the binoculars: Mt. Ellery over the far woods, the fields, the Sawyer winding through them and
 *  the town of Hollis on its bank; a hot-air balloon drifting over by day, swallows, the river running. By night the
 *  valley dark under the stars and the moon, the town's windows lit; gold at the ends of the day. */
function valley(g: G, t: number, h: number, night: number, gold: number) {
  const [c0, , c2] = skyCols(h);
  land(g, t, { river: true, town: true, sky: night > 0.5 ? ['#0a1030', '#1a1c40'] : [c0, c2] });
  if (night < 0.6) {
    // the balloon, drifting slowly across over the fields (a minute and a half to cross)
    const u = (t / 90_000) % 1, x = Math.round(-30 + u * (VW + 60)), y = Math.round(30 + Math.sin(t / 2600) * 3);
    for (let r = -12; r <= 11; r++) {
      const half = Math.round(Math.sqrt(Math.max(0, 1 - (r / 12) ** 2)) * 10 * (r > 4 ? 1 - (r - 4) / 10 : 1));
      for (let dx = -half; dx <= half; dx++) {
        const gore = Math.floor((dx + 10) / 3.5);
        const base = ['#e8402e', '#f2c230', '#2f7ab8', '#f2c230', '#e8402e', '#2f7ab8'][gore % 6];
        const v = dx / Math.max(1, half);
        R(g, x + dx, y + r, 1, 1, v < -0.55 ? lit(base, 0.3) : v > 0.5 ? dk(base, 0.3) : base);
      }
    }
    R(g, x - 4, y + 12, 1, 4, '#3a2a1a'); R(g, x + 3, y + 12, 1, 4, '#3a2a1a');
    R(g, x - 3, y + 16, 7, 5, '#8a5a2a'); R(g, x - 3, y + 16, 7, 1, '#c8a060'); R(g, x + 2, y + 16, 2, 5, '#5a3a1a');   // the basket
    if (Math.sin(t / 700) > 0.6) { R(g, x - 1, y + 9, 2, 3, '#ffb43a'); R(g, x, y + 10, 1, 1, '#fff0a0'); }          // the burner
    // swallows, wheeling over the river
    for (let k = 0; k < 3; k++) {
      const a = t / (1800 + k * 300) + k * 2.1, bx = Math.round(60 + k * 30 + Math.cos(a) * 26), by = Math.round(56 + Math.sin(a * 1.3) * 8);
      const up = Math.floor(t / 140 + k) % 2;
      R(g, bx - 2, by - up, 2, 1, '#1e2430'); R(g, bx, by, 1, 1, '#1e2430'); R(g, bx + 1, by - up, 2, 1, '#1e2430');
    }
  }
  if (gold > 0.05) { g.fillStyle = `rgba(255,170,90,${(gold * 0.3).toFixed(3)})`; g.fillRect(0, 0, VW, VVH); }
  if (night > 0.3) {
    const k = Math.min(1, (night - 0.3) / 0.4);
    g.fillStyle = `rgba(6,10,34,${(k * 0.7).toFixed(3)})`; g.fillRect(0, 0, VW, VVH);
    for (let i = 0; i < 40; i++) {                                    // the stars over the peak
      const sx = Math.floor(hash(i + 900) * VW), sy = Math.floor(hash(i + 950) * 30);
      if (hash(i * 7 + Math.floor(t / 900)) > 0.12) R(g, sx, sy, 1, 1, `rgba(220,228,255,${(k * (0.5 + hash(i) * 0.5)).toFixed(2)})`);
    }
    R(g, 30, 8, 5, 5, `rgba(244,242,228,${k.toFixed(2)})`); R(g, 29, 9, 7, 3, `rgba(244,242,228,${k.toFixed(2)})`);   // the moon
    for (let i = 0; i < 6; i++) {                                     // the town's windows, lit
      const hx = 118 + i * 13, hy = 50 + (i % 2) * 4;
      const on = hash(i + Math.floor(t / 20_000)) > 0.15;
      if (on) { R(g, hx + 2, hy + 2, 2, 2, `rgba(255,214,130,${k.toFixed(2)})`); R(g, hx + 6, hy + 2, 1, 2, `rgba(255,214,130,${(k * 0.8).toFixed(2)})`); }
    }
    for (let i = 0; i < 8; i++) R(g, Math.floor(hash(i + 300) * VW), 46 + Math.floor(hash(i + 400) * 30), 1, 1, `rgba(255,220,150,${(k * 0.8).toFixed(2)})`);   // farms' lights
  }
}

export function Room({ layout, mini, seated }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Look | undefined;
  const sfx = useSceneArt((layout as { seasons?: string[] }).seasons);
  cold = sfx === '-winter' || sfx === '-snow';
  const wx = useOutdoorWeather();
  const [, tick] = useState(0);
  const [light, setLight] = useState(() => daylight(new Date()));
  const [hour, setHour] = useState(hourNow);
  const [panel, setPanel] = useState<'' | 'echo' | 'scope'>('');
  const [shout, setShout] = useState('');
  const [want, setWant] = useState<'' | 'shout'>('');
  const [shoutAt, setShoutAt] = useState(0);
  const skyCv = useRef<HTMLCanvasElement>(null);
  const airCv = useRef<HTMLCanvasElement>(null);
  const nightCv = useRef<HTMLCanvasElement>(null);
  const cairnCv = useRef<HTMLCanvasElement>(null);
  const slungCv = useRef<(HTMLCanvasElement | null)[]>([]);
  const lipCv = useRef<(HTMLCanvasElement | null)[]>([]);
  const marmotEl = useRef<HTMLElement>(null);
  const seatedRef = useRef<boolean[]>([]);
  seatedRef.current = seated;

  useEffect(() => {
    const t = window.setInterval(() => tick((n) => n + 1), 500);
    const l = window.setInterval(() => { setLight(daylight(new Date())); setHour(hourNow()); }, 30_000);
    return () => { window.clearInterval(t); window.clearInterval(l); };
  }, []);
  useEffect(() => {
    if (!st) return;
    if (st.now && !skews.length) heardNow(st.now);
    for (const e of st.echoes ?? []) if (!echoes.has(e.id)) echoes.set(e.id, e);
  }, [st]);
  const night = Number.isFinite(light) ? 1 - light : 0;             // (daylight() has no answer for a preview of half past)
  const dusk = Math.min(0.84, night * 0.84);
  const nightSky = Math.max(0, Math.min(1, (night - 0.25) / 0.5));
  const gold = goldOf(hour);
  const rain = wx?.kind === 'rain' || wx?.kind === 'storm';
  useEffect(() => {
    const c = [74, 90, 72].map((v, i) => Math.round(v + ([10, 14, 30][i] - v) * dusk));
    document.documentElement.style.setProperty('--overlook-bg', `rgb(${c.join(',')})`);
    return () => { document.documentElement.style.removeProperty('--overlook-bg'); };
  }, [dusk]);

  const where = () => { const m = useStore.getState().me; return m ? drawn.get(m.id) : undefined; };
  const walkTo = (x: number, y: number) => { const at = where(); if (!at || Math.hypot(at.x - x, at.y - y) > 10) send({ t: 'place', place: 'here', x, y }); };

  // asked to shout from afar: walk there, and do it on arriving
  useEffect(() => {
    if (!want) return;
    const id = window.setInterval(() => {
      const at = where();
      if (!at) return;
      if (want === 'shout' && atEcho(at.x, at.y)) { setWant(''); shoutNow(); }
    }, 250);
    const give = window.setTimeout(() => setWant(''), 12_000);
    return () => { window.clearInterval(id); window.clearTimeout(give); };
  });
  const shoutNow = () => {
    const at = where();
    const text = shout.replace(/\s+/g, ' ').trim().slice(0, ECHO_MAX);
    if (!at || !text) return;
    if (Date.now() - shoutAt < ECHO_GAP) { toast('Your voice needs a moment: shout again in a few seconds.'); return; }
    if (!atEcho(at.x, at.y)) { setWant('shout'); walkTo(T.echo.foot[0], T.echo.foot[1]); return; }
    send({ t: 'fit', id: ID, op: 'echo', text, x: Math.round(at.x), y: Math.round(at.y) });
    setShout('');
    setShoutAt(Date.now());
  };

  // Esc shuts a panel; a click elsewhere too
  useEffect(() => {
    if (!panel) return;
    const key = (e: KeyboardEvent) => {
      if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); setPanel(''); }
    };
    const down = (e: PointerEvent) => { const el = e.target as HTMLElement | null; if (!el?.closest?.('.overlook-panel, .overlook-panelhot')) setPanel(''); };
    window.addEventListener('keydown', key, true); window.addEventListener('pointerdown', down, true);
    return () => { window.removeEventListener('keydown', key, true); window.removeEventListener('pointerdown', down, true); };
  });

  // everything that moves on its own: one loop (the sky and the air ten times a second, the cairn and the hammocks every
  // frame)
  useEffect(() => {
    let raf = 0, lastSlow = -1e9;
    const draw = (tm: number) => {
      raf = requestAnimationFrame(draw);
      const t = now();
      const s = look();
      // the cairn in the room
      const cc = cairnCv.current;
      if (cc) {
        const g = crisp(cc, 100, 162);
        if (g) { g.clearRect(0, 0, 100, 162); drawRoomCairn(g, s, PILE, 50, 150); }
      }
      // the hammocks, swinging
      SLUNG.forEach((h, k) => {
        const loaded = !!seatedRef.current[h.seat];
        const d = swingOf(k, loaded, performance.now());
        for (const [cv, im] of [[slungCv.current[k], HAMMOCKS[h.img]?.[0]], [lipCv.current[k], HAMMOCKS[h.img]?.[1]]] as const) {
          if (!cv || !im?.complete || !im.naturalWidth) continue;
          const g = crisp(cv, h.w, h.h + 4);
          if (!g) continue;
          g.clearRect(0, 0, h.w, h.h + 4);
          // (each column let down by how far along it is: the ends tied to the trunks stay, the middle moves most)
          const z = im.naturalWidth / h.w;                       // (the picture is saved bigger than the room's dots)
          for (let x = 0; x < h.w; x++) g.drawImage(im, x * z, 0, z, h.h * z, x, Math.round(d * Math.sin((x / (h.w - 1)) * Math.PI)), 1, h.h);
        }
      });
      if (tm - lastSlow < 95) return;
      lastSlow = tm;
      const h = hourNow(), li = daylight(new Date()), ni = 1 - li, ns = Math.max(0, Math.min(1, (ni - 0.25) / 0.5));
      const wt = Date.now();
      const sk = skyCv.current;
      if (sk) { const g = crisp(sk, W, VH); if (g) paintSky(g, h, ns, wt); }
      if (mini) return;
      const ac = airCv.current;
      if (ac) { const g = crisp(ac, W, VH); if (g) paintAir(g, h, li, wt, rain); }
      const nc = nightCv.current;
      if (nc) { const g = crisp(nc, W, VH + 60); if (g) paintNight(g, ns, wt, t); }
      // the marmot
      const me_ = marmotEl.current, m = s?.marmot;
      if (me_) {
        if (!m || t < m.at || t > m.until + 200) me_.style.display = 'none';
        else {
          const [hx, hy] = (T.marmots as number[][])[m.hole] ?? [0, 0];
          const e = t - m.at, left = m.until - t;
          const fr = e < 350 ? 0 : e < 700 ? 1 : (Math.floor(e / 1400) % 4 === 3 ? 1 : 2);
          const sink = left < 500 ? (1 - left / 500) * 12 : 0;
          me_.style.display = '';
          me_.style.left = `${hx - 7}px`; me_.style.top = `${hy - 13}px`;
          me_.style.zIndex = String(hy + 1);
          me_.style.backgroundPosition = `${-fr * 14}px 0`;
          me_.style.clipPath = `inset(0 0 ${Math.round(1 + sink)}px 0)`;
          me_.style.transform = `translateY(${Math.round(sink)}px)`;
        }
      }
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [mini, rain, panel]);

  // ── painting ──
  function paintSky(g: G, h: number, ns: number, wt: number) {
    const [c0, c1, c2] = skyCols(h);
    const gr = g.createLinearGradient(0, 0, 0, VH);
    gr.addColorStop(0, c0); gr.addColorStop(0.5, c1); gr.addColorStop(0.62, c2); gr.addColorStop(1, c2);
    g.fillStyle = gr; g.fillRect(0, 0, W, VH);
    // the Milky Way, and the stars
    if (ns > 0.05) {
      for (let k = 0; k < 26; k++) {
        const x = 60 + k * 18, y = 8 + k * 1.6 + Math.sin(k) * 4;
        const gl = g.createRadialGradient(x, y, 0, x, y, 22);
        gl.addColorStop(0, `rgba(200,206,255,${0.09 * ns})`); gl.addColorStop(1, 'rgba(200,206,255,0)');
        g.fillStyle = gl; g.fillRect(x - 22, y - 22, 44, 44);
      }
      for (const [x, y, b, ph] of STARS) {
        const a = ns * b * (0.65 + 0.35 * Math.sin(wt / 700 + ph));
        g.fillStyle = `rgba(240,244,255,${a.toFixed(3)})`;
        g.fillRect(Math.round(x), Math.round(y), b > 0.85 ? 1.5 : 1, b > 0.85 ? 1.5 : 1);
      }
      const k = Math.floor(wt / 23_000), e = wt - k * 23_000;              // now and then a shooting star
      if (hash(k) < 0.3 && e < 700) {
        const u = e / 700, x0 = 80 + hash(k + 1) * 360, y0 = 6 + hash(k + 2) * 20;
        const gl = g.createLinearGradient(x0 + u * 60 - 20, y0 + u * 18 - 6, x0 + u * 60, y0 + u * 18);
        gl.addColorStop(0, 'rgba(255,255,255,0)'); gl.addColorStop(1, `rgba(255,255,240,${ns * (1 - u)})`);
        g.strokeStyle = gl; g.lineWidth = 1; g.beginPath(); g.moveTo(x0 + u * 60 - 20, y0 + u * 18 - 6); g.lineTo(x0 + u * 60, y0 + u * 18); g.stroke();
      }
    }
    // the sun (low and gold at the ends of the day), or the moon
    const sun = sunAt(h);
    if (sun) {
      const gl = g.createRadialGradient(sun.x, sun.y, 0, sun.x, sun.y, 60 + sun.low * 50);
      gl.addColorStop(0, `rgba(255,${Math.round(240 - sun.low * 70)},${Math.round(200 - sun.low * 120)},${0.55 + sun.low * 0.3})`);
      gl.addColorStop(1, 'rgba(255,200,120,0)');
      g.fillStyle = gl; g.fillRect(0, 0, W, VH);
      g.fillStyle = sun.low > 0.7 ? '#ffd27a' : '#fff6dc';
      g.beginPath(); g.arc(sun.x, sun.y, 5, 0, Math.PI * 2); g.fill();
    }
    const mo = moonAt(h);
    if (mo && ns > 0.2) {
      const r = 4.5;
      const gl = g.createRadialGradient(mo.x, mo.y, r, mo.x, mo.y, r * 5);
      gl.addColorStop(0, `rgba(220,230,255,${0.25 * ns})`); gl.addColorStop(1, 'rgba(220,230,255,0)');
      g.fillStyle = gl; g.fillRect(mo.x - r * 5, mo.y - r * 5, r * 10, r * 10);
      g.fillStyle = '#f4f2e4'; g.beginPath(); g.arc(mo.x, mo.y, r, 0, Math.PI * 2); g.fill();
      // its dark part: a disc of sky laid over, off to one side by the phase
      const ph = mo.age, off = (ph < 0.5 ? 1 - ph * 4 : (ph - 0.5) * 4 - 1) * r * 2 * (ph < 0.5 ? -1 : 1);
      if (Math.abs(ph - 0.5) > 0.03) {
        g.save(); g.beginPath(); g.arc(mo.x, mo.y, r + 0.3, 0, Math.PI * 2); g.clip();
        g.fillStyle = 'rgba(10,16,40,0.92)'; g.beginPath(); g.arc(mo.x + off, mo.y, r + 0.5, 0, Math.PI * 2); g.fill(); g.restore();
      }
      g.fillStyle = 'rgba(160,160,150,0.5)'; g.fillRect(mo.x - 1.5, mo.y - 1, 1.5, 1.2); g.fillRect(mo.x + 1, mo.y + 1, 1.2, 1);
    }
    // clouds drifting along over the ridges: lit white by day, rose and gold at the ends of it, dark at night
    const sunCol = gold > 0.15 ? `rgba(255,${Math.round(190 - gold * 40)},${Math.round(150 - gold * 40)},` : 'rgba(255,255,255,';
    for (const [x0, y, w, sp] of CLOUDS) {
      const x = ((x0 + wt / 1000 * sp * 1.6) % 700) - 90;
      const lit = night > 0.6 ? 'rgba(60,70,100,' : sunCol;
      const a = night > 0.6 ? 0.35 : 0.75;
      for (let k = 0; k < 5; k++) {
        const cx = x + k * w * 0.2, cy = y + Math.sin(k * 2 + sp * 6) * 2.5, rx = w * (0.18 + (k % 2) * 0.06), ry = w * 0.1;
        g.fillStyle = `rgba(${night > 0.6 ? '30,36,60' : '160,170,190'},${(a * 0.5).toFixed(2)})`;
        g.beginPath(); g.ellipse(cx + 1, cy + 2, rx, ry, 0, 0, Math.PI * 2); g.fill();
        g.fillStyle = `${lit}${a})`;
        g.beginPath(); g.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2); g.fill();
      }
    }
  }

  function paintAir(g: G, h: number, li: number, wt: number, wet: boolean) {
    g.clearRect(0, 0, W, VH);
    // cloud lying in the hollows: thickest in the early morning, rising as it burns off, thick in the rain
    const morning = Math.max(0, 1 - Math.abs(h - 7) / 2.6);
    const thick = Math.min(0.75, 0.16 + morning * 0.5 + (wet ? 0.3 : 0));
    for (const [x, y, w] of T.hollows as number[][]) {
      const dx = Math.sin(wt / 21_000 + x) * 8;
      const rise = morning * 6 * ((wt / 9000) % 1);
      for (let k = 0; k < 4; k++) {
        const cx = x + dx + (k - 1.5) * w * 0.22, cy = y - rise * (k % 2) + Math.sin(k + x) * 2;
        const gl = g.createRadialGradient(cx, cy, 0, cx, cy, w * 0.32);
        const col = li < 0.4 ? '120,130,160' : '246,248,252';
        gl.addColorStop(0, `rgba(${col},${(thick * 0.6).toFixed(3)})`); gl.addColorStop(1, `rgba(${col},0)`);
        g.fillStyle = gl; g.save(); g.translate(cx, cy); g.scale(1, 0.3); g.translate(-cx, -cy);
        g.fillRect(cx - w * 0.32, cy - w * 0.32, w * 0.64, w * 0.64); g.restore();
      }
    }
    // the hawk, circling over the valley by day
    if (li > 0.35 && HAWK.complete && HAWK.naturalWidth) {
      const a = wt / 9000;
      const x = 210 + Math.cos(a) * 46, y = 42 + Math.sin(a) * 12;
      const fr = Math.floor(wt / 160) % 8 < 2 ? (Math.floor(wt / 160) % 2 ? 0 : 2) : 1;
      g.drawImage(HAWK, fr * 13, 0, 13, 7, Math.round(x - 6), Math.round(y - 3), 13, 7);
    }
    // a car or two on the valley road, by day
    if (li > 0.3) carsOn(g, wt, false);
  }

  function carsOn(g: G, wt: number, lights: boolean) {
    const road = T.road as number[][];
    for (let k = 0; k < 2; k++) {
      const per = 40_000 + k * 17_000, e = (wt + k * 21_000) % per;
      if (e > per * 0.7) continue;
      const u = e / (per * 0.7), i = u * (road.length - 1), j = Math.floor(i), f = i - j;
      const p0 = road[j], p1 = road[Math.min(road.length - 1, j + 1)];
      const [x, y] = k ? [p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f] : [p1[0] + (p0[0] - p1[0]) * (1 - f), p0[1] + (p1[1] - p0[1]) * f];
      const rx = k ? x : road[0][0] + road[road.length - 1][0] - x;
      if (lights) {
        const gl = g.createRadialGradient(rx, y, 0, rx, y, 4); gl.addColorStop(0, 'rgba(255,248,210,0.9)'); gl.addColorStop(1, 'rgba(255,248,210,0)');
        g.fillStyle = gl; g.fillRect(rx - 4, y - 4, 8, 8);
      } else R(g, Math.round(rx), Math.round(y) - 1, 2, 1, k ? '#c83a2a' : '#f2f0ea');
    }
  }

  function paintNight(g: G, ns: number, wt: number, t: number) {
    g.clearRect(0, 0, W, VH + 60);
    if (ns > 0.05) {
      (T.town as number[][]).forEach(([x, y], k) => {
        const on = hash(k + Math.floor(wt / (20_000 + k * 1300))) > 0.12;
        if (!on) return;
        const a = ns * (0.75 + 0.25 * Math.sin(wt / 400 + k));
        const gl = g.createRadialGradient(x + 0.5, y + 0.5, 0, x + 0.5, y + 0.5, 3);
        gl.addColorStop(0, `rgba(255,220,140,${(a * 0.6).toFixed(3)})`); gl.addColorStop(1, 'rgba(255,200,120,0)');
        g.fillStyle = gl; g.fillRect(x - 3, y - 3, 7, 7);
        R(g, x, y, 1, 1, `rgba(255,236,170,${a.toFixed(3)})`);
      });
      g.globalAlpha = ns; carsOn(g, wt, true); g.globalAlpha = 1;
    }
    // shouts and their echoes: out over the valley from the echo point, and back three times, fainter
    const [mx, my] = T.echo.mouth as number[];
    for (const [id, e] of echoes) {
      const el = t - e.at;
      if (el > ECHO_MS) { echoes.delete(id); continue; }
      if (el < 0) continue;
      const text = e.text.toUpperCase();
      g.textAlign = 'center'; g.textBaseline = 'middle';
      if (el < 1600) {                                                    // the shout, going out
        const u = el / 1600;
        const x = mx + (250 - mx) * u, y = my - 10 + (52 - my + 10) * u * (2 - u);
        word(g, text, x, y, 9 - u * 3, 1 - u * 0.45, '#fff6dc');
        if (u < 0.25) word(g, first(e.name), mx, my + 4, 5, 1 - u * 4, '#ffd890');
      }
      ECHO_BACK.forEach((d, k) => {
        const u = (el - d) / 1500;
        if (u < 0 || u > 1) return;
        const x = 250 + (k % 2 ? -1 : 1) * (40 + k * 30) * u + (k - 1) * 40, y = 40 + k * 6 + Math.sin(u * 3) * 2;
        word(g, text, x, y, 7 - k * 1.2, (0.75 - k * 0.2) * Math.sin(u * Math.PI), '#e8f0ff');
      });
    }
  }
  function word(g: G, text: string, x: number, y: number, size: number, a: number, col: string) {
    if (a <= 0.01) return;
    g.font = `bold ${size.toFixed(1)}px Verdana, sans-serif`;
    g.globalAlpha = a;
    g.lineWidth = Math.max(1, size / 4); g.strokeStyle = 'rgba(16,18,30,0.85)'; g.strokeText(text, x, y);
    g.fillStyle = col; g.fillText(text, x, y);
    g.globalAlpha = 1;
  }

  const sky = skyCols(hour);
  const holes = layout.lights.map((l) => `radial-gradient(${l.rx * 1.15}px ${l.ry * 1.15}px at ${l.x + DUSK_OVER}px ${l.y + DUSK_OVER}px, rgba(0,0,0,0.25) 0%, rgba(0,0,0,0.47) 45%, #000 100%)`);
  holes.push(`linear-gradient(to bottom, rgba(0,0,0,0.3) 0px, rgba(0,0,0,0.3) ${VH - 10 + DUSK_OVER}px, #000 ${VH + 6 + DUSK_OVER}px)`);
  const mask = holes.join(', ');
  const glowOp = Math.max(0, Math.min(1, (night - 0.3) * 2));
  const open = (p: typeof panel, foot?: number[]) => (e: ReactMouseEvent) => { e.stopPropagation(); if (foot) walkTo(foot[0], foot[1]); setPanel((q) => (q === p ? '' : p)); };
  const clickScope = (e: ReactMouseEvent) => { e.stopPropagation(); walkTo(T.scope.foot[0], T.scope.foot[1]); coin(); setPanel('scope'); };
  const ink = (n: number) => Math.min(1, n);
  const hoarse = Date.now() - shoutAt < ECHO_GAP;

  return (
    <>
      {/* the sky of the hour, the clouds, the sun or the moon and the stars, behind the view */}
      <canvas ref={skyCv} className="overlook-sky" style={{ ...box(T.sky), zIndex: 1 }} />
      <i className="overlook-view" style={{ ...box(T.sky), zIndex: 3, backgroundImage: `url(/basement/overlook/view${sfx}.png)`, filter: `brightness(${(1 - nightSky * 0.55).toFixed(3)}) saturate(${(1 - nightSky * 0.4).toFixed(3)})` }} />
      <i className="overlook-gold" style={{ ...box(T.sky), zIndex: 5, opacity: ink(gold * 0.8), background: `linear-gradient(${sky[1]}, ${sky[2]})` }} />
      {!mini && <canvas ref={airCv} className="overlook-air" style={{ ...box(T.sky), zIndex: 4 }} />}
      {/* the cairn, swaying a little */}
      <canvas ref={cairnCv} className="overlook-cairn" style={{ left: CF[0] - 50, top: CF[1] - 150, width: 100, height: 162, zIndex: T.cairn.z }} />
      {/* the hammocks (in the summer): the whole of each behind whoever sits in it, its near edge in front of their legs */}
      {!cold && SLUNG.map((h, k) => (
        <span key={`h${k}`}>
          <canvas ref={(el) => { slungCv.current[k] = el; }} className="overlook-slung" style={{ left: h.x, top: h.y, width: h.w, height: h.h + 4, zIndex: h.z - 6 }} />
          <canvas ref={(el) => { lipCv.current[k] = el; }} className="overlook-slung" style={{ left: h.x, top: h.y, width: h.w, height: h.h + 4, zIndex: h.z + 1 }} />
        </span>
      ))}
      {/* the marmot */}
      {!mini && <i ref={marmotEl} className="overlook-marmot" style={{ display: 'none' }} />}
      {/* night: dark, holes where the lanterns throw their light; the lanterns, the town, the headlights; and the shouts */}
      <i className="overlook-dusk" style={{ inset: -DUSK_OVER, opacity: dusk, zIndex: 2980, maskImage: mask, WebkitMaskImage: mask } as CSSProperties} />
      {night > 0.3 && (T.lamps as number[][]).map(([x, y], j) => <i key={`g${j}`} className="overlook-glow" style={{ left: x - 12, top: y - 7, zIndex: 2982, opacity: glowOp }} />)}
      {!mini && <canvas ref={nightCv} className="overlook-night" style={{ left: 0, top: 0, width: W, height: VH + 60, zIndex: 2983 }} />}
      <SeasonAir scene="campsite" w={layout.w} h={layout.h} area={[0, VH + 8, W, 150]} light={light} dusk={dusk} airZ={2981} groundZ={6} />
      <OutdoorFall />
      {/* what can be clicked */}
      {!mini && <>
        <i className="overlook-hot overlook-panelhot" title="The echo point: shout something out over the valley" style={{ ...box(T.echo.box), zIndex: 2991 }} onClick={open('echo', T.echo.foot)} />
        <i className="overlook-hot overlook-panelhot" title="The binoculars: a quarter for a close look at the valley" style={{ ...box(T.scope.box), zIndex: 2991 }} onClick={clickScope} />
      </>}
      {!mini && panel === 'echo' && (
        <div className="overlook-panel overlook-echo" style={{ zIndex: 3800 }} onClick={(e) => e.stopPropagation()}>
          <h4>The echo point</h4>
          <form onSubmit={(e) => { e.preventDefault(); shoutNow(); }}>
            <input autoFocus value={shout} maxLength={ECHO_MAX} placeholder="Shout something..." onChange={(e) => setShout(e.target.value)} onKeyDown={(e) => e.stopPropagation()} />
            <button type="submit" className="go" disabled={!shout.trim() || hoarse} title={hoarse ? 'Your voice needs a moment' : 'Shout it out over the valley'}>{want === 'shout' ? 'Walking...' : hoarse ? `Wait ${Math.ceil((ECHO_GAP - (Date.now() - shoutAt)) / 1000)}` : 'Shout'}</button>
          </form>
          <p className="tip">It rolls out over the valley and comes back three times. Everybody here sees it.</p>
        </div>
      )}
      {!mini && panel === 'scope' && <ScopeView hour={hour} night={nightSky} gold={gold} onClose={() => setPanel('')} />}
    </>
  );
}

/** The binoculars: the valley, through two round lenses. */
function ScopeView({ hour, night, gold, onClose }: { hour: number; night: number; gold: number; onClose: () => void }) {
  const cv = useRef<HTMLCanvasElement>(null);
  const at = useRef({ hour, night, gold });
  at.current = { hour, night, gold };
  useEffect(() => {
    let raf = 0;
    const draw = (t: number) => {
      raf = requestAnimationFrame(draw);
      const c = cv.current;
      if (!c) return;
      const g = crisp(c, VW, VVH);
      if (!g) return;
      g.fillStyle = '#000'; g.fillRect(0, 0, VW, VVH);
      g.save();
      g.beginPath(); g.arc(VW / 2 - 44, VVH / 2, 54, 0, Math.PI * 2); g.arc(VW / 2 + 44, VVH / 2, 54, 0, Math.PI * 2); g.clip();
      const dx = Math.round(Math.sin(t / 1300) * 1.5), dy = Math.round(Math.cos(t / 1700));      // (hands are never quite steady)
      g.translate(dx, dy);
      valley(g, Date.now(), at.current.hour, at.current.night, at.current.gold);
      g.restore();
      const v = g.createRadialGradient(VW / 2, VVH / 2, 30, VW / 2, VVH / 2, 110);
      v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,0.55)');
      g.fillStyle = v; g.fillRect(0, 0, VW, VVH);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);
  return (
    <div className="overlook-panel overlook-scope" style={{ zIndex: 3800 }} onClick={(e) => e.stopPropagation()}>
      <canvas ref={cv} style={{ width: VW, height: VVH }} />
      <p>{night > 0.5 ? 'The valley by night: Hollis lit along the river, the farms, the stars over Mt. Ellery.' : 'The valley: Mt. Ellery, the fields, the Sawyer winding down past Hollis.'}</p>
      <span className="btns">
        <button type="button" title="Step back from the binoculars" onClick={onClose}>Done</button>
      </span>
    </div>
  );
}

