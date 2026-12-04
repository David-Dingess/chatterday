// The downtown rooftop (scripts/basement/rooftop.py draws it; server/basement/rooftop.ts keeps the fireworks and the
// wind; the numbers both share are in ./rooftop-logic.ts).
//
// Drawn over the picture: the sky by the hour behind the skyline (blue by day, gold at dusk, stars at night), the night
// skyline faded in over the day one, its windows switching on and off, the aircraft lights blinking, the clock's hands at
// the real time, the neon, a blimp or a plane going over now and then; on the roof, the condensers' fans turning, the fire
// in the fire table, the pigeons (they scatter when anybody comes near, and come back), and after dark the bulbs, the
// lanterns and the lamps throwing their light.
//
// Fireworks: click the crate, pick a shell and a colour and light it; everybody sees the same rocket and burst (and the
// flash of it on the roof). The coin telescope shows downtown up close, one view drawn in its own dots; the skylight can
// be knocked on.
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, MouseEvent as ReactMouseEvent } from 'react';
import { hooks, send, toast, useStore } from '../store';
import { drawn } from './index';
import type { FitProps } from './index';
import { daylight } from './outside.tsx';
import { kit } from './yardkit.tsx';
import {
  atCrate, COLOURS, FW_GAP, ID, LIFE_MS, rng, RISE_MS, SHELLS,
} from './rooftop-logic';
import type { Launch, Roof } from './rooftop-logic';
import { LAYOUT } from './rooftop.gen';
import './rooftop.css';
import { houseFormat } from '../clock';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats;
const W = LAYOUT.w;
const SKY = (T.sky as number[])[3];
const FWH = 150;                                    // the fireworks' canvas: the sky and the parapet
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const myId = () => useStore.getState().me?.id ?? '';
const here = () => useStore.getState().presence[myId()]?.floor === ID;
const DUSK_OVER = 3;
const PREVIEW = new URLSearchParams(location.search);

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

// ── what has been heard: launches (kept here too, so a burst plays out whatever state says) ──
const fws = new Map<number, Launch>();
function hearLaunch(l: Launch) {
  if (!l || typeof l.id !== 'number' || fws.has(l.id)) return;
  fws.set(l.id, l);
  const k = here() ? kit(ID, true) : null;
  if (k) {
    const d = Math.max(0, (l.at - now()) / 1000), g = l.far ? 0.35 : 1;
    k.burst(k.now + d, 0.5, 'bandpass', 1800, 0.1 * g);                                   // the rocket going up
    const b = d + RISE_MS / 1000 + (l.far ? 0.9 : 0.05);
    k.tone(k.now + b, 90, 32, 0.9, 0.09 * g, 'sine'); k.burst(k.now + b, 0.6, 'lowpass', 500, 0.3 * g);   // the boom
    if (SHELLS[l.shell]?.key === 'crackle') for (let i = 0; i < 14; i++) k.burst(k.now + b + 0.7 + i * 0.07 + Math.random() * 0.05, 0.02, 'highpass', 3500, 0.12 * g);
  }
}
hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.state?.now) heardNow(Number(d.state.now));
  if (d.state?.launches) for (const l of d.state.launches as Launch[]) hearLaunch(l);
  if (d.op === 'fw') hearLaunch(d.l as Launch);
});

// ── seats' hover words ──
const SAYS: Record<number, string> = {};
(T.sofa as number[]).forEach((n) => { SAYS[n] = 'Sit on the sofa by the fire'; });
(T.chairs as number[]).forEach((n) => { SAYS[n] = 'Sit in the armchair by the fire'; });
(T.bench as number[]).forEach((n) => { SAYS[n] = 'Sit on the bench, facing the fire and the city'; });
(T.stools as number[]).forEach((n) => { SAYS[n] = 'Sit at the bar'; });
export const says = (seat: number) => SAYS[seat];

// ── the hour: the sky's colours through the day ──
function hourNow() {
  const f = PREVIEW.get('hour');
  if (f) return ((Number(f) % 24) + 24) % 24;
  const p = houseFormat('rooftop1', { hour: 'numeric', minute: 'numeric', hour12: false }, 'en-US').formatToParts(new Date());
  return (Number(p.find((q) => q.type === 'hour')?.value ?? 12) % 24) + Number(p.find((q) => q.type === 'minute')?.value ?? 0) / 60;
}
const NIGHT = ['#05081a', '#0d1332', '#241f44'];
const SKIES: [number, string[]][] = [
  [0, NIGHT], [4.6, NIGHT], [5.6, ['#1a2050', '#5a4a7a', '#d88a7a']], [6.6, ['#4a7ac8', '#9ab8e0', '#f4d8b0']], [8, ['#4a8ee0', '#8cc0f0', '#d4e8f8']],
  [16.6, ['#4a8ee0', '#8cc0f0', '#d4e8f8']], [18, ['#3a5aa0', '#e0a070', '#ffd890']], [19.2, ['#2a2a68', '#b85a7a', '#ff9a5a']], [20.3, ['#0c1030', '#2a2050', '#5a3a5a']],
  [21.4, NIGHT], [24, NIGHT],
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
const goldOf = (h: number) => Math.max(0, 1 - Math.abs(h - 18.7) / 1.3) * 0.75 + Math.max(0, 1 - Math.abs(h - 6.1) / 0.9) * 0.4;

// ── sounds ──
const snd = () => (here() ? kit(ID, true) : null);
function knock() { const k = snd(); if (!k) return; for (const at of [0, 0.16, 0.32]) k.tone(k.now + at, 520, 300, 0.09, 0.08, 'triangle'); }
function coin() { const k = snd(); if (!k) return; k.tone(k.now, 1800, 1700, 0.08, 0.04, 'square'); k.tone(k.now + 0.12, 900, 300, 0.3, 0.05, 'triangle'); }
function flutter() { const k = snd(); if (!k) return; for (let i = 0; i < 6; i++) k.burst(k.now + i * 0.05, 0.05, 'bandpass', 700 + Math.random() * 400, 0.06); }

// ── how big the room is drawn where an element is (for canvases drawn crisp at their real size) ──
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
function R(g: G, x: number, y: number, w: number, h: number, col: string) { g.fillStyle = col; g.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h)); }
const hash = (n: number) => { let h = Math.imul(n ^ 0x9e3779b9, 0x85ebca6b); h ^= h >>> 13; h = Math.imul(h, 0xc2b2ae35); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };

// ── the fireworks: worked out from the seed and the moment, so every page draws the same ──
type Spark = { a: number; sp: number; k: number };
const parts = new Map<number, { bx: number; by: number; sc: number; tilt: number; p: Spark[] }>();
function burstOf(l: Launch) {
  let b = parts.get(l.id);
  if (b) return b;
  const r = rng(l.seed);
  const sc = l.far ? 0.45 : 1;
  const bx = l.far ? l.x : Math.max(30, Math.min(W - 30, l.x + (r() - 0.3) * 150));
  const by = l.far ? 34 + r() * 20 : 22 + r() * 26;
  const key = SHELLS[l.shell]?.key ?? 'peony';
  const n = key === 'palm' ? 9 : key === 'ring' ? 36 : key === 'heart' ? 44 : key === 'willow' ? 46 : 60;
  const p: Spark[] = [];
  for (let i = 0; i < n; i++) {
    const even = key === 'ring' || key === 'heart' || key === 'palm';
    const a = even ? (i / n) * Math.PI * 2 + (key === 'palm' ? r() * 0.3 : 0) : r() * Math.PI * 2;
    const sp = key === 'ring' ? 78 : key === 'palm' ? 66 + r() * 14 : key === 'willow' ? 56 + r() * 24 : 58 + r() * 34;
    p.push({ a, sp, k: key === 'willow' ? 2.2 : key === 'palm' ? 1.4 : key === 'ring' ? 1.6 : 1.8 });
  }
  b = { bx, by, sc, tilt: r() * Math.PI, p };
  parts.set(l.id, b);
  if (parts.size > 80) parts.delete(parts.keys().next().value as number);
  return b;
}
function drawLaunch(g: G, l: Launch, t: number) {
  const e = t - l.at;
  if (e < 0 || e > RISE_MS + LIFE_MS) return 0;
  const b = burstOf(l);
  const col = COLOURS[l.col] ?? COLOURS[0];
  const key = SHELLS[l.shell]?.key ?? 'peony';
  const x0 = l.x, y0 = l.far ? 70 : 98;
  if (e < RISE_MS) {
    const u = e / RISE_MS, p = 1 - (1 - u) ** 2;
    const x = x0 + (b.bx - x0) * p, y = y0 + (b.by - y0) * p;
    for (let j = 1; j < 7; j++) {
      const q = Math.max(0, 1 - (1 - Math.max(0, u - j * 0.03)) ** 2);
      g.globalAlpha = (1 - j / 7) * 0.8;
      R(g, x0 + (b.bx - x0) * q + (hash(l.id * 31 + j + Math.floor(e / 50)) - 0.5) * 1.5, y0 + (b.by - y0) * q, 1, 1, j < 3 ? '#fff4c0' : '#c88a3a');
    }
    g.globalAlpha = 1;
    R(g, x, y, 1, 1, '#ffffff');
    return 0;
  }
  const u = (e - RISE_MS) / 1000;                         // seconds since it burst
  const life = (key === 'willow' ? LIFE_MS : key === 'palm' ? LIFE_MS * 0.8 : LIFE_MS * 0.7) / 1000;
  if (u > life) return 0;
  const fade = 1 - u / life;
  const G = key === 'willow' ? 9 : key === 'palm' ? 8 : 6;
  const tilt = b.tilt;
  const pos = (s: Spark, uu: number) => {
    const d = (s.sp * (1 - Math.exp(-s.k * uu))) / s.k;
    let dx = Math.cos(s.a) * d, dy = Math.sin(s.a) * d;
    if (key === 'ring') { const ex = dx, ey = dy * 0.4; dx = ex * Math.cos(tilt) - ey * Math.sin(tilt) * 0.5; dy = ex * Math.sin(tilt) * 0.5 + ey * Math.cos(tilt); }
    if (key === 'heart') {
      const th = s.a, hx = 16 * Math.sin(th) ** 3, hy = -(13 * Math.cos(th) - 5 * Math.cos(2 * th) - 2 * Math.cos(3 * th) - Math.cos(4 * th));
      const gr = 3.1 * (1 - Math.exp(-3 * uu));
      dx = hx * gr; dy = hy * gr;
    }
    return { x: b.bx + dx * b.sc, y: b.by + (dy + 0.5 * G * uu * uu) * b.sc };
  };
  g.globalCompositeOperation = 'lighter';
  b.p.forEach((s, i) => {
    if (fade < 0.35 && hash(l.id * 977 + i * 13 + Math.floor(t / 70)) > fade * 2.4) return;     // twinkling out
    const c = key === 'willow' ? (u > 0.5 ? '#ffcf6a' : col.l) : u < 0.15 ? col.l : col.c;
    const trail = key === 'willow' ? 5 : key === 'palm' ? 6 : 2;
    for (let j = trail; j >= 0; j--) {
      const q = pos(s, Math.max(0, u - j * 0.05));
      g.globalAlpha = Math.max(0, fade * (j ? (1 - j / (trail + 1)) * 0.45 : 1));
      const sz = j === 0 && !l.far && (key === 'palm' || u < 1.2) ? 2 : 1;
      R(g, q.x, q.y, sz, sz, j ? (key === 'willow' ? '#c8802a' : col.c) : c);
    }
    if (key === 'crackle' && u > 0.6) {
      const q = pos(s, u);
      if (hash(l.id * 131 + i * 7 + Math.floor(t / 45)) > 0.55) { g.globalAlpha = fade; R(g, q.x + (hash(i + Math.floor(t / 45)) - 0.5) * 4, q.y + (hash(i * 3 + Math.floor(t / 45)) - 0.5) * 4, 1, 1, '#ffffff'); }
    }
  });
  g.globalAlpha = 1;
  g.globalCompositeOperation = 'source-over';
  return u < 0.5 ? (1 - u / 0.5) * (l.far ? 0.25 : 1) : 0;
}

// ── the telescope's view: downtown up close, one picture in its own dots (CW x CH), by the hour ──
// Back to front: the sky, the far towers in the haze, the towers across the river of streets (their windows lit at
// night, a few going on and off), the elevated train on its girders crossing now and then, the low brick blocks with
// their water towers, and the avenue at the bottom with its cabs and lamps.
const CW = 120, CH = 72;
type Tower = { x: number; w: number; top: number; col: string; win: string; style: number; seed: number };
const CITY = (() => {
  const r = rng(4417);
  const far: Tower[] = [], mid: Tower[] = [], low: Tower[] = [];
  for (let x = -4; x < CW + 4;) { const w = 6 + Math.floor(r() * 10); far.push({ x, w, top: 10 + Math.floor(r() * 16), col: '', win: '', style: 0, seed: Math.floor(r() * 1e6) }); x += w - 1; }
  const midCols = ['#6a7488', '#7c6a62', '#5a6e86', '#8a8278', '#6e7a72', '#806458'];
  for (let x = -3; x < CW + 3;) {
    const w = 11 + Math.floor(r() * 12);
    mid.push({ x, w, top: 20 + Math.floor(r() * 16), col: midCols[Math.floor(r() * midCols.length)], win: '', style: Math.floor(r() * 3), seed: Math.floor(r() * 1e6) });
    x += w + Math.floor(r() * 3);
  }
  const lowCols = ['#8a4e3e', '#9a5a44', '#7a4636', '#a06a4e'];
  for (let x = -2; x < CW + 2;) { const w = 14 + Math.floor(r() * 10); low.push({ x, w, top: 46 + Math.floor(r() * 5), col: lowCols[Math.floor(r() * lowCols.length)], win: '', style: 0, seed: Math.floor(r() * 1e6) }); x += w; }
  return { far, mid, low };
})();
const rgbOf = (c: string) => (c.startsWith('#') ? hex(c) : (c.match(/\d+/g) ?? ['0', '0', '0']).slice(0, 3).map(Number));
const shade = (c: string, k: number) => `rgb(${rgbOf(c).map((v) => Math.max(0, Math.min(255, Math.round(v * k)))).join(',')})`;
const mix = (a: string, b: string, t: number) => { const p = rgbOf(a), q = rgbOf(b); return `rgb(${p.map((v, i) => Math.round(v + (q[i] - v) * t)).join(',')})`; };
function drawCity(P: (x: number, y: number, w: number, h: number, c: string) => void, tm: number, hour: number, night: number) {
  const sky = skyCols(hour);
  const dark = night > 0.5;
  // the sky, in bands (dithered at their edges), and the sun or the moon
  for (let y = 0; y < 52; y++) {
    const u = y / 51, a = u < 0.55 ? sky[0] : sky[1], b = u < 0.55 ? sky[1] : sky[2], t = u < 0.55 ? u / 0.55 : (u - 0.55) / 0.45;
    const q = t * 5, q0 = Math.floor(q), fr = q - q0;
    P(0, y, CW, 1, mix(a, b, q0 / 5));
    if (fr > 0.5) for (let x = (y % 2); x < CW; x += 2) P(x, y, 1, 1, mix(a, b, Math.min(1, (q0 + 1) / 5)));   // (dithered into the next band)
  }
  if (dark) {
    for (let k = 0; k < 40; k++) { const x = Math.floor(hash(k * 7 + 1) * CW), y = Math.floor(hash(k * 13 + 2) * 26); if (hash(k + Math.floor(tm / 900)) > 0.15) P(x, y, 1, 1, k % 5 ? '#c8ccdc' : '#ffffff'); }
    P(96, 6, 6, 6, '#f2eed8'); P(95, 7, 8, 4, '#f2eed8'); P(99, 7, 2, 2, '#d8d2b8'); P(97, 10, 1, 1, '#d8d2b8');
  } else {
    const sy = 10 + Math.max(0, Math.abs(hour - 13) - 2) * 3;
    P(92, sy, 8, 6, '#fff4c8'); P(93, sy - 1, 6, 8, '#fff4c8'); P(94, sy, 4, 6, '#ffffff');
    for (const [x, y, w] of [[8, 9, 14], [12, 8, 7], [52, 14, 18], [56, 13, 9], [80, 5, 10]]) { P(x - (tm / 4000) % CW, y, w, 2, 'rgba(255,255,255,0.7)'); P(x - (tm / 4000) % CW + CW, y, w, 2, 'rgba(255,255,255,0.7)'); }
  }
  // the far towers, pale in the haze
  const hazeTo = sky[2];
  for (const t of CITY.far) {
    const c = mix(dark ? '#20243a' : '#7a86a0', hazeTo, dark ? 0.15 : 0.32);
    P(t.x, t.top, t.w, 52 - t.top, c);
    P(t.x + t.w - 1, t.top, 1, 52 - t.top, shade(c, 0.88));
    if (t.w > 9) P(t.x + Math.floor(t.w / 2), t.top - 4, 1, 4, c);
    if (dark) for (let y = t.top + 2; y < 50; y += 3) for (let x = t.x + 1; x < t.x + t.w - 1; x += 2) if (hash(t.seed + x * 31 + y) > 0.72) P(x, y, 1, 1, '#c8a860');
  }
  // the towers across the way, with their windows
  for (const t of CITY.mid) {
    const base = dark ? shade(t.col, 0.32) : t.col;
    const side = dark ? shade(t.col, 0.22) : shade(t.col, 0.78);
    P(t.x, t.top, t.w, 60 - t.top, base);
    P(t.x + t.w - 2, t.top, 2, 60 - t.top, side);                                             // the shaded side
    P(t.x, t.top, t.w, 1, dark ? shade(t.col, 0.45) : shade(t.col, 1.18));                   // the coping
    if (t.style === 1) { P(t.x + 2, t.top - 3, t.w - 4, 3, side); P(t.x + Math.floor(t.w / 2), t.top - 8, 1, 5, '#3a3a44'); if (dark && Math.floor(tm / 700) % 2) P(t.x + Math.floor(t.w / 2), t.top - 9, 1, 1, '#ff3a3a'); }
    if (t.style === 2) { P(t.x + 1, t.top - 2, t.w - 2, 2, base); P(t.x + 3, t.top - 4, t.w - 6, 2, base); }
    const wx = t.style === 0 ? 3 : 2, wy = t.style === 0 ? 4 : 3;
    for (let y = t.top + 3; y < 58; y += wy) {
      for (let x = t.x + 2; x < t.x + t.w - 3; x += wx) {
        const h = hash(t.seed + x * 131 + y * 7);
        let col: string;
        if (dark) {
          const flip = hash(t.seed + x * 17 + y * 3 + Math.floor(tm / 6000)) > 0.97;
          col = (h > 0.55) !== flip ? (h > 0.85 ? '#ffe8a8' : h > 0.7 ? '#f2c870' : '#d8a050') : shade(t.col, 0.2);
        } else col = h > 0.8 ? mix('#a8c8e8', sky[1], 0.5) : h > 0.5 ? '#9ab4cc' : '#4a5a6e';
        P(x, y, wx === 3 ? 2 : 1, wy === 4 ? 2 : 2, col);
      }
    }
  }
  // the elevated train's girders, and the train (it crosses every half minute or so)
  P(0, 52, CW, 2, dark ? '#2a2a30' : '#4a4a52');
  for (let x = 0; x < CW; x += 4) { P(x, 54, 1, 2, dark ? '#24242a' : '#3a3a42'); P(x + 1, 55, 2, 1, dark ? '#24242a' : '#3a3a42'); }
  for (let x = 6; x < CW; x += 24) P(x, 54, 2, 18, dark ? '#1e1e24' : '#34343c');
  const cyc = 32_000, e = tm % cyc;
  if (e < 9000) {
    const tx = Math.round(CW + 4 - (e / 9000) * (CW + 80));
    for (let k = 0; k < 4; k++) {
      const x0 = tx + k * 18;
      P(x0, 46, 17, 6, dark ? '#6a7480' : '#b8c0c8'); P(x0, 46, 17, 1, dark ? '#8a949e' : '#e0e6ea'); P(x0, 50, 17, 1, '#c83a3a');
      for (let wxx = x0 + 2; wxx < x0 + 15; wxx += 3) P(wxx, 47, 2, 2, dark ? '#ffe4a0' : '#3a4a5a');
      P(x0 + 2, 52, 2, 1, '#141418'); P(x0 + 13, 52, 2, 1, '#141418');
    }
    if (dark) P(tx - 1, 48, 1, 1, '#ffffff');
  }
  // the low brick blocks: their cornices, fire escapes and water towers
  for (const t of CITY.low) {
    const base = dark ? shade(t.col, 0.3) : t.col;
    P(t.x, t.top + 10, t.w, 72 - t.top, base);
    P(t.x, t.top + 9, t.w, 1, dark ? shade(t.col, 0.45) : shade(t.col, 1.25));
    for (let y = t.top + 12; y < 66; y += 4) for (let x = t.x + 2; x < t.x + t.w - 2; x += 4) {
      const lit = dark && hash(t.seed + x * 3 + y) > 0.5;
      P(x, y, 2, 2, lit ? '#f2c060' : dark ? '#141418' : '#3a3036');
    }
    if (hash(t.seed) > 0.4) {                                                                  // a water tower on stilts
      const x = t.x + 3 + Math.floor(hash(t.seed + 1) * (t.w - 10)), y = t.top + 1;
      const wood = dark ? '#3a2a20' : '#7a5232';
      P(x, y + 1, 6, 5, wood); P(x + 1, y, 4, 1, wood); P(x - 1, y + 1, 8, 1, dark ? '#2a1e16' : '#5a3a22');
      P(x, y + 3, 6, 1, dark ? '#2a1e16' : '#5a3a22');
      P(x, y + 6, 1, 3, '#2a2a2e'); P(x + 5, y + 6, 1, 3, '#2a2a2e'); P(x + 2, y + 6, 1, 3, '#2a2a2e');
    }
  }
  // the avenue: pavement, road, its dashes, lamps, and the traffic
  P(0, 64, CW, 1, dark ? '#4a4a50' : '#a8a49c');
  P(0, 65, CW, 7, dark ? '#1c1c22' : '#3c3c42');
  for (let x = 2; x < CW; x += 8) P(x, 68, 4, 1, dark ? '#8a8060' : '#d8c870');
  for (let x = 10; x < CW; x += 36) {
    P(x, 57, 1, 8, '#2a2a30'); P(x, 57, 3, 1, '#2a2a30');
    if (dark) { P(x + 2, 58, 1, 1, '#fff0c0'); P(x + 1, 59, 3, 1, 'rgba(255,230,160,0.35)'); P(x, 64, 6, 1, 'rgba(255,230,160,0.4)'); }
  }
  const cars: [number, number, string, number][] = [[0, 66, '#f2c020', 1], [37, 69, '#c83a3a', -1], [71, 66, '#3a6ac8', 1], [19, 69, '#f2c020', -1], [90, 69, '#e8e8e8', -1]];
  for (const [o, y, col, dir] of cars) {
    const sp = 0.009 + (o % 7) * 0.0012, span = CW + 20;
    const x = dir > 0 ? Math.round(((tm * sp + o * 9) % span) - 10) : Math.round(CW + 10 - ((tm * sp + o * 9) % span));
    P(x, y, 9, 3, dark ? shade(col, 0.6) : col); P(x + 2, y - 1, 5, 1, dark ? shade(col, 0.5) : shade(col, 0.85));
    P(x + 3, y - 1, 3, 1, dark ? '#e8d8a0' : '#9ab8d0');
    P(x + 1, y + 3, 2, 1, '#101014'); P(x + 6, y + 3, 2, 1, '#101014');
    if (col === '#f2c020') P(x + 4, y - 2, 1, 1, dark ? '#fff0a0' : '#e8e8e8');               // the cab's light
    if (dark) { P(dir > 0 ? x + 9 : x - 2, y + 1, 2, 1, '#fff6d0'); P(dir > 0 ? x - 1 : x + 9, y + 1, 1, 1, '#ff3a3a'); }
  }
}

// ── the pigeons: they peck about, scatter when anybody comes near (or a rocket goes up), and come back ──
type Bird = { x: number; y: number; home: number; mode: 'ground' | 'fly' | 'perch'; from: number[]; to: number[]; t0: number; dur: number; next: number; flip: boolean; peck: boolean };
const HOMES = T.pigeons as number[][];
const PERCH = (T.loft as { perch: number[] }).perch;
const birds: Bird[] = HOMES.slice(0, 5).map((h, k) => ({ x: h[0], y: h[1], home: k, mode: 'ground', from: h, to: h, t0: 0, dur: 1, next: 0, flip: k % 2 === 1, peck: false }));
let scareAt = 0;
function scatter() { scareAt = performance.now(); }
function stepBirds(tm: number) {
  const people = [...drawn.values()];
  const near = (x: number, y: number, r: number) => people.some((p) => Math.abs(p.x - x) < r && Math.abs(p.y - y) < r * 0.7);
  let flew = false;
  birds.forEach((b, k) => {
    if (b.mode === 'ground') {
      if (near(b.x, b.y, 24) || tm - scareAt < 600) {
        b.mode = 'fly'; b.from = [b.x, b.y]; b.to = [PERCH[0] - 16 + k * 8, PERCH[1] + (k % 2)]; b.t0 = tm; b.dur = 900 + k * 120; b.flip = b.to[0] < b.x; flew = true;
        return;
      }
      if (tm > b.next) {
        b.next = tm + 500 + hash(k * 17 + Math.floor(tm / 500)) * 1800;
        if (hash(k + Math.floor(tm / 700)) < 0.45) b.peck = !b.peck;
        else {
          const h = HOMES[b.home];
          const nx = h[0] + (hash(k * 3 + Math.floor(tm / 900)) - 0.5) * 22, ny = h[1] + (hash(k * 5 + Math.floor(tm / 900)) - 0.5) * 10;
          b.flip = nx < b.x; b.x = Math.round((b.x + nx) / 2); b.y = Math.round((b.y + ny) / 2); b.peck = false;
        }
      }
    } else if (b.mode === 'fly') {
      const u = Math.min(1, (tm - b.t0) / b.dur);
      b.x = b.from[0] + (b.to[0] - b.from[0]) * u;
      b.y = b.from[1] + (b.to[1] - b.from[1]) * u - Math.sin(u * Math.PI) * 18;
      if (u >= 1) {
        if (b.to[1] === PERCH[1] || b.to[1] === PERCH[1] + 1) { b.mode = 'perch'; b.next = tm + 9000 + k * 2300; }
        else { b.mode = 'ground'; b.next = tm + 800; }
      }
    } else if (tm > b.next) {
      const h = HOMES[(b.home + Math.floor(tm / 60_000)) % HOMES.length];
      if (near(h[0], h[1], 36) || tm - scareAt < 4000) { b.next = tm + 3000; return; }
      b.mode = 'fly'; b.from = [b.x, b.y]; b.to = [h[0], h[1]]; b.t0 = tm; b.dur = 1200; b.flip = h[0] < b.x; b.home = HOMES.indexOf(h);
    }
  });
  if (flew) flutter();
}

export function Room({ layout, mini }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Roof | undefined;
  const me = useStore((s) => s.me);
  const users = useStore((s) => s.users);
  const [, tick] = useState(0);
  const [light, setLight] = useState(() => daylight(new Date()));
  const [hour, setHour] = useState(hourNow);
  const [panel, setPanel] = useState<'' | 'fw' | 'scope'>('');
  const [shell, setShell] = useState(0);
  const [colour, setColour] = useState(1);
  const [lastLit, setLastLit] = useState(0);
  const fwCv = useRef<HTMLCanvasElement>(null);
  const fireCv = useRef<HTMLCanvasElement>(null);
  const winkCv = useRef<HTMLCanvasElement>(null);
  const flash = useRef<HTMLElement>(null);
  const birdEls = useRef<(HTMLElement | null)[]>([]);
  const blimpEl = useRef<HTMLElement>(null);
  const jetEl = useRef<HTMLElement>(null);

  useEffect(() => {
    const t = window.setInterval(() => tick((n) => n + 1), 500);
    const l = window.setInterval(() => { setLight(daylight(new Date())); setHour(hourNow()); }, 30_000);
    return () => { window.clearInterval(t); window.clearInterval(l); };
  }, []);
  useEffect(() => { if (st?.now && !skews.length) heardNow(st.now); if (st?.launches) st.launches.forEach(hearLaunch); }, [st]);
  const night = 1 - light;
  const dusk = Math.min(0.84, night * 0.84);
  const nightSky = Math.max(0, Math.min(1, (night - 0.25) / 0.5));
  const gold = goldOf(hour);
  useEffect(() => {
    const c = [42, 42, 52].map((v, i) => Math.round(v + ([8, 10, 26][i] - v) * dusk));
    document.documentElement.style.setProperty('--rooftop-bg', `rgb(${c.join(',')})`);
    return () => { document.documentElement.style.removeProperty('--rooftop-bg'); };
  }, [dusk]);

  // everything that moves on its own: one loop
  useEffect(() => {
    let raf = 0, lastFire = 0, lastWink = 0;
    const lit = (T.wink as number[][]).map((w) => w[7]);
    const draw = (tm: number) => {
      raf = requestAnimationFrame(draw);
      const t = now();
      // the fireworks
      const cv = fwCv.current;
      if (cv && !mini) {
        const g = crisp(cv, W, FWH);
        if (g) {
          g.clearRect(0, 0, W, FWH);
          let fl = 0, fc = '#ffffff', fx = 0, fy = 0;
          for (const [id, l] of fws) {
            if (t - l.at > RISE_MS + LIFE_MS + 500) { fws.delete(id); continue; }
            const f = drawLaunch(g, l, t);
            if (f > fl) { fl = f; fc = (COLOURS[l.col] ?? COLOURS[0]).l; const b = burstOf(l); fx = b.bx; fy = b.by; }
            if (f > 0.9) scatter();
          }
          const el = flash.current;
          if (el) {
            el.style.opacity = (fl * (0.08 + night * 0.26)).toFixed(3);
            if (fl > 0) el.style.background = `radial-gradient(ellipse 70% 90% at ${fx}px ${fy}px, ${fc}, transparent 75%)`;
          }
        }
      }
      // the fire in the fire table
      const fc2 = fireCv.current;
      if (fc2 && tm - lastFire > 90) {
        lastFire = tm;
        const [, , fw] = T.fire as number[];
        const w = fw + 4, h = 18;
        if (fc2.width !== w || fc2.height !== h) { fc2.width = w; fc2.height = h; }
        const g = fc2.getContext('2d');
        if (g) {
          g.clearRect(0, 0, w, h);
          const f = Math.floor(tm / 90);
          for (let x = 2; x < w - 2; x++) {
            const hh = 3 + Math.floor((Math.sin(x * 0.9 + tm / 160) * 0.5 + 0.5) * 6 + hash(x * 7 + f) * 5);
            for (let y = 0; y < hh; y++) {
              const u = y / hh;
              R(g, x, h - 3 - y, 1, 1, u < 0.2 ? '#6a9aff' : u < 0.45 ? '#ff7a2a' : u < 0.8 ? '#ffb43a' : '#fff0a0');
            }
            if (hash(x + f * 3) > 0.93) R(g, x, h - 4 - hh - Math.floor(hash(x * 3 + f) * 4), 1, 1, '#ffd060');
          }
        }
      }
      // the windows across the way, at night
      const wc = winkCv.current;
      if (wc && !mini && tm - lastWink > 650) {
        lastWink = tm;
        if (wc.width !== W || wc.height !== SKY) { wc.width = W; wc.height = SKY; }
        const g = wc.getContext('2d');
        const wins = T.wink as number[][];
        if (g && wins.length) {
          for (let k = 0; k < 2; k++) { const i = Math.floor(Math.random() * wins.length); lit[i] = lit[i] ? 0 : 1; }
          g.clearRect(0, 0, W, SKY);
          wins.forEach((w, i) => {
            if (lit[i] === w[7]) return;
            R(g, w[0], w[1], w[2], w[3], lit[i] ? `rgb(${w[4]},${w[5]},${w[6]})` : '#1c2036');
          });
        }
      }
      // pigeons, the blimp, the jet
      if (!mini) {
        stepBirds(tm);
        birds.forEach((b, k) => {
          const el = birdEls.current[k];
          if (!el) return;
          const fr = b.mode === 'fly' ? 2 + (Math.floor(tm / 90) % 2) : b.peck ? 1 : 0;
          el.style.transform = `translate(${Math.round(b.x - 4)}px, ${Math.round(b.y - 7)}px) scaleX(${b.flip ? -1 : 1})`;
          el.style.backgroundPosition = `${-fr * 9}px 0`;
          el.style.zIndex = String(b.mode === 'ground' ? Math.round(b.y) : 2400);
        });
        const wt = Date.now();
        const bl = blimpEl.current;
        if (bl) {
          const k = Math.floor(wt / 420_000), e = wt - k * 420_000;
          const on = hash(k) < 0.6 && e < 150_000;
          bl.style.display = on ? '' : 'none';
          if (on) bl.style.transform = `translate(${Math.round(W + 10 - (e / 150_000) * (W + 90))}px, ${22 + Math.round(Math.sin(e / 5000) * 2)}px)`;
        }
        const jt = jetEl.current;
        if (jt) {
          const k = Math.floor(wt / 97_000), e = wt - k * 97_000;
          const on = e < 16_000;
          jt.style.display = on ? '' : 'none';
          if (on) jt.style.transform = `translate(${Math.round(-20 + (e / 16_000) * (W + 40))}px, ${8 + (k % 3) * 4}px)`;
        }
      }
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [mini, night > 0.5]);

  // panels shut by Esc or a click elsewhere
  useEffect(() => {
    if (!panel) return;
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); setPanel(''); } };
    const down = (e: PointerEvent) => { const el = e.target as HTMLElement | null; if (!el?.closest?.('.rooftop-panel, .rooftop-panelhot')) setPanel(''); };
    window.addEventListener('keydown', key, true); window.addEventListener('pointerdown', down, true);
    return () => { window.removeEventListener('keydown', key, true); window.removeEventListener('pointerdown', down, true); };
  }, [panel]);

  const sky = skyCols(hour);
  const holes = layout.lights.map((l) => `radial-gradient(${l.rx * 1.15}px ${l.ry * 1.15}px at ${l.x + DUSK_OVER}px ${l.y + DUSK_OVER}px, rgba(0,0,0,0.25) 0%, rgba(0,0,0,0.47) 45%, #000 100%)`);
  // (each bulb of the pergola's strings: its halo is drawn behind people, so the dark is let through at the bulb itself)
  //  (not where somebody stands in front of the bulb: the hole would show through them as a bright spot)
  const bodies = night > 0.3 ? [...drawn.values()].map((p) => [p.x, p.y]) : [];
  if (night > 0.3) for (const [x, y] of T.bulbs as number[][]) if (!bodies.some(([px, py]) => Math.abs(px - x) < 13 && y > py - 50 && y < py + 2)) holes.push(`radial-gradient(4px 3.5px at ${x + DUSK_OVER}px ${y + DUSK_OVER}px, rgba(0,0,0,0.12) 0%, rgba(0,0,0,0.5) 55%, #000 100%)`);
  holes.push(`linear-gradient(to bottom, rgba(0,0,0,0.42) 0px, rgba(0,0,0,0.42) ${SKY - 4 + DUSK_OVER}px, #000 ${SKY + 8 + DUSK_OVER}px)`);
  const mask = holes.join(', ');
  const glowOp = Math.max(0, Math.min(1, (night - 0.3) * 2));
  const walkTo = (x: number, y: number) => { const at = me ? drawn.get(me.id) : undefined; if (!at || Math.hypot(at.x - x, at.y - y) > 14) send({ t: 'place', place: 'here', x, y }); };
  const open = (p: typeof panel, foot?: number[]) => (e: ReactMouseEvent) => { e.stopPropagation(); if (foot) walkTo(foot[0], foot[1]); setPanel((q) => (q === p ? '' : p)); };
  const clickScope = (e: ReactMouseEvent) => { e.stopPropagation(); walkTo(T.telescope.foot[0], T.telescope.foot[1]); coin(); setPanel('scope'); };
  const clickSkylight = (e: ReactMouseEvent) => {
    e.stopPropagation();
    walkTo(T.skylight.foot[0], T.skylight.foot[1]);
    knock();
  };
  const clickBird = (e: ReactMouseEvent) => { e.stopPropagation(); scatter(); };
  const light_ = (e: ReactMouseEvent) => {
    e.stopPropagation();
    if (Date.now() - lastLit < FW_GAP) return;
    const at = me ? drawn.get(me.id) : undefined;
    if (!at || !atCrate(at.x, at.y)) { walkTo(T.crate.foot[0], T.crate.foot[1]); toast('Over to the crate first: the fuse is lit there.'); return; }
    setLastLit(Date.now());
    send({ t: 'fit', id: ID, op: 'launch', shell, col: colour, x: Math.round(at.x), y: Math.round(at.y) });
  };
  const wait = Math.max(0, Math.ceil((FW_GAP - (Date.now() - lastLit)) / 1000));
  const rows = st ? Object.entries(st.rows).filter(([, r]) => r.n > 0).sort(([, a], [, b]) => b.n - a.n).slice(0, 5) : [];
  const wind = st?.wind;
  const flagLen = wind ? Math.min(18, 5 + Math.abs(wind.v) * 3.5) : 8;

  return (
    <>
      {/* the sky by the hour, behind the skyline (and the blimp and the jet, far off behind the towers) */}
      <i className="rooftop-sky" style={{ ...box(T.sky), zIndex: 1, background: `linear-gradient(${sky[0]}, ${sky[1]} 55%, ${sky[2]})` }} />
      <i className="rooftop-stars" style={{ ...box(T.sky), zIndex: 1, opacity: nightSky }} />
      {!mini && <i className="rooftop-blimp" ref={blimpEl} style={{ zIndex: 2, filter: `brightness(${1 - nightSky * 0.7})` }}><i className="board" style={{ opacity: nightSky }} /></i>}
      {!mini && <i className={`rooftop-jet${nightSky > 0.5 ? ' night' : ''}`} ref={jetEl} style={{ zIndex: 2 }} />}
      <i className="rooftop-skyline day" style={{ ...box(T.sky), zIndex: 3 }} />
      <i className="rooftop-skyline night" style={{ ...box(T.sky), zIndex: 4, opacity: nightSky }} />
      <i className="rooftop-gold" style={{ ...box(T.sky), zIndex: 5, opacity: gold }} />
      <canvas ref={winkCv} className="rooftop-wink" style={{ ...box(T.sky), zIndex: 6, opacity: nightSky }} />
      {nightSky > 0.2 && <>
        {(T.beacons as number[][]).map(([x, y], j) => <i key={`b${j}`} className="rooftop-beacon" style={{ left: x - 1, top: y - 1, zIndex: 7, animationDelay: `${-(j * 0.37).toFixed(2)}s` }} />)}
        {(T.neon as (number | string)[][]).map((n, j) => <i key={`n${j}`} className={`rooftop-neon${j === 1 ? ' buzz' : ''}`} style={{ ...box(n as number[]), zIndex: 7, opacity: nightSky, '--c': n[4] } as CSSProperties} />)}
      </>}
      <Clock night={nightSky} />
      {/* the condensers' fans */}
      {(T.fans as number[][]).map(([x, y, rx, ry], j) => (
        <i key={`f${j}`} className="rooftop-fan" style={{ left: x - rx, top: y - rx, width: rx * 2, height: rx * 2, transform: `scaleY(${(ry / rx).toFixed(3)})`, zIndex: 159 }}>
          <i style={{ animationDuration: `${0.42 + j * 0.13}s` }} />
        </i>
      ))}
      {/* the fire */}
      <canvas ref={fireCv} className="rooftop-fire" style={{ left: T.fire[0] - 2, top: T.fire[1] + T.fire[3] - 16, width: T.fire[2] + 4, height: 18, zIndex: 222 }} />
      {/* the flag on the parapet, in the wind */}
      <i className="rooftop-flag" title="The wind" style={{ left: T.flag[0], top: T.flag[1], width: flagLen, zIndex: 102, transform: wind && wind.v < 0 ? 'scaleX(-1)' : undefined, transformOrigin: '0 50%', animationDuration: `${wind ? Math.max(0.25, 1.1 - wind.gust) : 0.8}s` }} />
      {/* the pigeons */}
      {!mini && birds.map((_, k) => <i key={`p${k}`} ref={(el) => { birdEls.current[k] = el; }} className="rooftop-bird" title="A pigeon" onClick={clickBird} />)}
      {/* night: dark, holes where the lamps throw their light; then the lamps, the bulbs and the lit windows */}
      <i className="rooftop-dusk" style={{ inset: -DUSK_OVER, opacity: dusk, zIndex: 2980, maskImage: mask, WebkitMaskImage: mask } as CSSProperties} />
      <i className="rooftop-goldwash" style={{ inset: 0, opacity: gold * 0.45, zIndex: 2979 }} />
      {night > 0.3 && <>
        {(T.bulbs as number[][]).map(([x, y], j) => <i key={`u${j}`} className="rooftop-bulb" style={{ left: x - 4, top: y - 3, zIndex: 120, opacity: glowOp, animationDelay: `${-((j * 0.71) % 3).toFixed(2)}s` }} />)}
        {(T.glows as number[][]).map(([x, y], j) => <i key={`g${j}`} className="rooftop-glow" style={{ left: x - 10, top: y - 7, zIndex: 2982, opacity: glowOp }} />)}
        {/* (each at its own piece's foot, so whoever stands in front of the bar, the fridge or the skylight is drawn over its light) */}
        {(T.windows as number[][]).map((r, j) => <i key={`w${j}`} className="rooftop-window" style={{ ...box(r), zIndex: (r[4] ?? 0) + 1, opacity: Math.min(0.9, glowOp * 0.9) }} />)}
        <i className="rooftop-firelight" style={{ left: T.fire[0] - 50, top: T.fire[1] - 36, width: T.fire[2] + 100, height: 80, zIndex: 2983, opacity: glowOp * 0.8 }} />
      </>}
      {/* the fireworks' flash on everything, then the fireworks */}
      <i ref={flash} className="rooftop-flash" style={{ inset: 0, zIndex: 2990, opacity: 0 }} />
      {!mini && <canvas ref={fwCv} className="rooftop-fw" style={{ left: 0, top: 0, width: W, height: FWH, zIndex: 2992 }} />}
      {/* what can be clicked */}
      {!mini && <>
        <i className="rooftop-hot rooftop-panelhot" title="The crate of fireworks: pick a shell and a colour, and light it" style={{ ...box(T.crate.box), zIndex: 2991 }} onClick={open('fw', T.crate.foot)} />
        <i className="rooftop-hot rooftop-panelhot" title="The coin telescope: a quarter for a look at downtown" style={{ ...box(T.telescope.box), zIndex: 2991 }} onClick={clickScope} />
        <i className="rooftop-hot" title="The skylight: knock on it" style={{ ...box(T.skylight.box), zIndex: 2991 }} onClick={clickSkylight} />
      </>}
      {/* the crate's panel */}
      {!mini && panel === 'fw' && (
        <div className="rooftop-panel rooftop-fwpanel" style={{ zIndex: 3800 }} onClick={(e) => e.stopPropagation()}>
          <h4>Fireworks</h4>
          <p className="tip">Pick a shell and a colour, then light it. Three at once and the roof answers with a finale.</p>
          <span className="shells">
            {SHELLS.map((s, k) => <button key={s.key} type="button" className={shell === k ? 'on' : ''} title={s.say} onClick={() => setShell(k)}>{s.name}</button>)}
          </span>
          <span className="cols">
            {COLOURS.map((c, k) => <button key={c.key} type="button" className={colour === k ? 'on' : ''} title={c.name} style={{ background: c.c }} onClick={() => setColour(k)} />)}
          </span>
          <button type="button" className="go" disabled={wait > 0} title={`Light a ${COLOURS[colour].name.toLowerCase()} ${SHELLS[shell].name.toLowerCase()}`} onClick={light_}>{wait > 0 ? `Next in ${wait}s` : `Light the ${SHELLS[shell].name.toLowerCase()}`}</button>
          {rows.length > 0 && <p className="tip">Most set off: {rows.map(([id, r]) => `${users[id]?.name ?? r.name} ${r.n}`).join(' · ')}</p>}
        </div>
      )}
      {!mini && panel === 'scope' && <ScopeView hour={hour} night={nightSky} onClose={() => setPanel('')} />}
    </>
  );
}

/** The clock tower's hands, at the real time on the house's clock. */
function Clock({ night }: { night: number }) {
  const [cx, cy, r] = T.clock as number[];
  const h = hourNow();
  const ha = ((h % 12) / 12) * Math.PI * 2, ma = ((h % 1) * Math.PI * 2);
  const col = night > 0.5 ? '#5a3a1a' : '#2a2420';
  return (
    <svg className="rooftop-clock" width={r * 2 + 2} height={r * 2 + 2} viewBox={`${-r - 1} ${-r - 1} ${r * 2 + 2} ${r * 2 + 2}`} style={{ left: cx - r - 1 + 0.5, top: cy - r - 1 + 0.5, zIndex: 7 }}>
      <line x1={0} y1={0} x2={Math.sin(ha) * (r - 3.2)} y2={-Math.cos(ha) * (r - 3.2)} stroke={col} strokeWidth={1.1} strokeLinecap="round" />
      <line x1={0} y1={0} x2={Math.sin(ma) * (r - 1.6)} y2={-Math.cos(ma) * (r - 1.6)} stroke={col} strokeWidth={0.8} strokeLinecap="round" />
    </svg>
  );
}

/** Through the telescope: downtown, in big dots, inside the round of the eyepiece. */
const SK = 2;
function ScopeView({ hour, night, onClose }: { hour: number; night: number; onClose: () => void }) {
  const cv = useRef<HTMLCanvasElement>(null);
  const at = useRef({ hour, night });
  at.current = { hour, night };
  useEffect(() => {
    let raf = 0;
    const draw = (tm: number) => {
      raf = requestAnimationFrame(draw);
      const c = cv.current;
      if (!c) return;
      const w = CW * SK, h = CH * SK;
      const g = crisp(c, w, h);
      if (!g) return;
      g.fillStyle = '#0a0a10'; g.fillRect(0, 0, w, h);
      g.save();
      g.beginPath(); g.ellipse(w / 2, h / 2, w * 0.5, h * 0.62, 0, 0, Math.PI * 2); g.clip();
      // (a hand on a coin telescope is never quite still)
      const sx = Math.round(Math.sin(tm / 1300) * 1), sy = Math.round(Math.sin(tm / 1700 + 1) * 0.6);
      const P = (x: number, y: number, ww: number, hh: number, col: string) => { g.fillStyle = col; g.fillRect((x + sx) * SK, (y + sy) * SK, ww * SK, hh * SK); };
      P(-2, -2, CW + 4, CH + 4, '#1a1a22');
      drawCity(P, tm, at.current.hour, at.current.night);
      g.restore();
      // the eyepiece's rim: a dark ring fading in from the edge
      const rg = g.createRadialGradient(w / 2, h / 2, h * 0.42, w / 2, h / 2, h * 0.78);
      rg.addColorStop(0, 'rgba(0,0,0,0)'); rg.addColorStop(1, 'rgba(0,0,0,0.75)');
      g.fillStyle = rg; g.fillRect(0, 0, w, h);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);
  return (
    <div className="rooftop-panel rooftop-scope" style={{ zIndex: 3800 }} onClick={(e) => e.stopPropagation()}>
      <canvas ref={cv} style={{ width: CW * SK, height: CH * SK }} />
      <p>{night > 0.5 ? 'Downtown at night: the towers lit, the El going over, cabs down the avenue.' : 'Downtown: the towers across the way, the El going over, cabs down the avenue.'}</p>
      <span className="btns">
        <button type="button" title="Step back from the telescope (Esc)" onClick={onClose}>Done</button>
      </span>
    </div>
  );
}
