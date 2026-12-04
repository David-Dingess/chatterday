// The motel pool (scripts/basement/motel.py draws it; server/basement/motel.ts keeps the sign's NO and the small things
// everybody hears; the numbers both share are in ./motel-logic.ts).
//
// Drawn over the picture: the sky by the real hour (a long orange and purple dusk, then stars and the moon), headlights on
// the far highway after dark, the neon sign lit and buzzing (SAGUARO MOTEL, its arrow of chasing bulbs, NO VACANCY, its
// colour washing over the lot at night), the night itself (dark over everything but round the lamps), lit windows, the
// pool lit from under with its light rippling on everything near, rings drifting on the water, ripples round swimmers,
// the bug zapper's glow and its snap, a tumbleweed rolling through now and then.
//
// Walk into the pool and you sink to your shoulders (body()); sit in a ring and drift with it (steer()); sit on the edge
// with your feet in. Click the office window to ring the bell; the switch by the office door for the sign's NO; the ice machine; a room's door to
// knock; the radio on the little table (the house's player).
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties } from 'react';
import { hooks, send, toast, useStore } from '../store';
import { clickRadio, radioSays } from '../components/Music';
import { drawn } from './index';
import type { FitBody, FitLayout, FitProps } from './index';
import { daylight } from './outside.tsx';
import { kit } from './yardkit.tsx';
import { ID, kidneyD, nightAt, ringAt } from './motel-logic';
import type { Motel } from './motel-logic';
import { LAYOUT } from './motel.gen';
import './motel.css';
import { houseFormat } from '../clock';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats as FitLayout['seats'];
const POOL = T.pool as { c: number[]; bite: number[] };
const RINGS = T.rings as { seat: number; c: number[]; col: number }[];
const RING_OF: Record<number, number> = {};
RINGS.forEach((r, k) => { RING_OF[r.seat] = k; });
const EDGE = new Set(T.edge as number[]);
const LOUNGE = new Set(T.loungers as number[]);
const SIGN = T.sign as { at: number[]; parts: Record<string, number[]>; bulbs: number[][] };
const ROOMS = T.rooms as { door: number[]; window: number[]; n: number }[];
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const myId = () => useStore.getState().me?.id ?? '';
const motel = () => useStore.getState().fits[ID] as Motel | undefined;
const hash = (n: number) => { let h = (n * 2654435761) >>> 0; h ^= h >>> 15; h = Math.imul(h, 2246822519) >>> 0; return (h ^ (h >>> 13)) >>> 0; };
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

// ── sounds: small, and only for whoever is here ──
const here = () => useStore.getState().presence[myId()]?.floor === ID;
const snd = () => (here() ? kit(ID, true) : null);
function dingSound() { const k = snd(); if (!k) return; k.tone(k.now, 2093, 2080, 1.1, 0.04, 'sine'); k.tone(k.now, 4186, 4170, 0.5, 0.012, 'sine'); }
function iceSound() {
  const k = snd(); if (!k) return;
  k.burst(k.now, 0.9, 'lowpass', 140, 0.22);                                              // the rumble
  for (let i = 0; i < 7; i++) k.tone(k.now + 0.6 + i * 0.07 + Math.random() * 0.03, 2400 + Math.random() * 900, 1800, 0.05, 0.025, 'triangle');
}
function knockSound() { const k = snd(); if (!k) return; for (const at of [0, 0.17, 0.34]) k.tone(k.now + at, 300, 180, 0.08, 0.09, 'triangle'); }
function zapSound() { const k = snd(); if (!k) return; k.burst(k.now, 0.08, 'highpass', 5000, 0.08); k.tone(k.now, 3200, 900, 0.06, 0.02, 'square'); }
function switchSound() { const k = snd(); if (!k) return; k.tone(k.now, 1400, 800, 0.03, 0.06, 'square'); k.tone(k.now + 0.05, 120, 119, 0.5, 0.015, 'sawtooth'); }

/** What has just happened, as heard: to draw for a moment. */
const bells: { at: number }[] = [];
const ices: { at: number }[] = [];
const knocks: { at: number; room: number; line: number }[] = [];
const switched: { at: number }[] = [];
let bump = () => {};
hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.state?.now) heardNow(Number(d.state.now));
  const pn = performance.now();
  if (d.op === 'note') { if (here()) toast(String(d.text ?? '')); return; }
  if (d.op === 'bell') {
    bells.push({ at: pn }); if (bells.length > 3) bells.shift();
    dingSound();
    bump();
  }
  if (d.op === 'ice') { ices.push({ at: pn }); if (ices.length > 3) ices.shift(); iceSound(); bump(); }
  if (d.op === 'knock') {
    knocks.push({ at: pn, room: Number(d.room), line: Number(d.line) }); if (knocks.length > 4) knocks.shift();
    knockSound();
    bump();
  }
  if (d.op === 'switch') {
    switched.push({ at: pn }); if (switched.length > 2) switched.shift();
    switchSound();
    bump();
  }
});

// ── where I am ──
const seatOf = (uid: string) => {
  const p = useStore.getState().presence[uid];
  if (!p || p.floor !== ID || p.place !== 'here') return -1;
  return Number(/^b(\d+)$/.exec(p.at?.seat ?? '')?.[1] ?? -1);
};
const walkTo = (x: number, y: number) => { const at = drawn.get(myId()); if (!at || Math.hypot(at.x - x, at.y - y) > 18) send({ t: 'place', place: 'here', x, y }); };
let waiting = 0;
function when(ok: () => boolean, then: () => void, ms = 15_000) {
  const k = ++waiting, t0 = performance.now();
  const iv = window.setInterval(() => {
    if (k !== waiting || performance.now() - t0 > ms) { window.clearInterval(iv); return; }
    if (ok()) { window.clearInterval(iv); then(); }
  }, 100);
}
const near = (at: number[], r = 22) => () => { const p = drawn.get(myId()); return !!p && Math.hypot(p.x - at[0], p.y - at[1]) < r; };
// ── how people are drawn here ──
const inPool = (x: number, y: number) => kidneyD(POOL, x, y) < 0.97;
/** How deep the water is where somebody stands: as how far they sink into it (deeper at the board's end). */
function sink(x: number, y: number) {
  const d = Math.max(0, 1 - kidneyD(POOL, x, y));
  const deepEnd = Math.max(0, Math.min(1, (POOL.c[0] - x) / POOL.c[2] + 0.4));
  return Math.round(7 + 10 * Math.min(1, d * 2.6) * (0.7 + 0.3 * deepEnd));
}
export function body(uid: string, key: string, x: number, y: number): FitBody | null {
  const n = Number(/^b(\d+)$/.exec(key)?.[1] ?? -1);
  if (n >= 0 && RING_OF[n] !== undefined) {
    const r = RINGS[RING_OF[n]], [rx, ry] = ringAt(r.c, RING_OF[n], now());
    if (Math.hypot(x - rx, y - ry) < 2) return { dy: 6, clip: 16 };
  }
  const q = n >= 0 ? SEATS[n] : undefined;
  const there = !!q && Math.abs(x - q.x) < 1 && Math.abs(y - q.y) < 1;
  if (there && EDGE.has(n)) return { dy: 5, clip: 6 };            // (the shins in the water, cut off at its surface)
  if (there && LOUNGE.has(n)) return { dy: -9 };
  if (there) return null;
  if (inPool(x, y)) { const s = sink(x, y); return { dy: s, clip: 7 + s }; }
  return null;
}

export function steer(uid: string) {
  const n = seatOf(uid);
  if (n < 0) return null;
  const k = RING_OF[n];
  if (k === undefined) return null;
  const [rx, ry] = ringAt(RINGS[k].c, k, now());
  const at = drawn.get(uid);
  if (!at || Math.hypot(at.x - rx, at.y - ry) > 18) return null;
  return { x: rx, y: ry };
}

const SAYS: Record<number, string> = {};
for (const n of T.edge as number[]) SAYS[n] = 'Sit on the edge with your feet in the water';
for (const n of T.loungers as number[]) SAYS[n] = 'Stretch out on a lounger';
for (const n of T.table as number[]) SAYS[n] = 'Sit at the little table by the radio';
for (const n of T.officeBench as number[]) SAYS[n] = 'Sit on the bench outside the office';
for (const n of T.walkChairs as number[]) SAYS[n] = 'Sit out on the walkway';
RINGS.forEach((r) => { SAYS[r.seat] = r.col ? 'Float in the striped ring' : 'Float in the pink ring'; });
export const says = (seat: number) => SAYS[seat];

// ── the hour ──
function hourNow() {
  const f = PREVIEW.get('hour');
  if (f) return ((Number(f) % 24) + 24) % 24;
  const p = houseFormat('motel1', { hour: 'numeric', minute: 'numeric', hour12: false }, 'en-US').formatToParts(new Date());
  return (Number(p.find((q) => q.type === 'hour')?.value ?? 12) % 24) + Number(p.find((q) => q.type === 'minute')?.value ?? 0) / 60;
}
const NIGHT = ['#04061a', '#0e1236', '#2a2048'];
/** The desert sky through the day: top, middle, at the horizon. A long orange and purple dusk. */
const SKIES: [number, string[]][] = [
  [0, NIGHT], [4.5, NIGHT], [5.4, ['#141a4a', '#4a3a6e', '#c87a6a']], [6.3, ['#3a5ab0', '#c890a0', '#ffc890']], [7.6, ['#3a86e0', '#8ac0ee', '#f4dcbc']],
  [16.5, ['#3a86e0', '#8ac0ee', '#f4dcbc']], [17.7, ['#3a62b0', '#d89a80', '#ffd090']], [18.8, ['#2a2a78', '#c05a7a', '#ff8a40']],
  [19.7, ['#1a1650', '#7a3a78', '#e0603a']], [20.6, ['#0a0c30', '#2e2054', '#6a3050']], [21.5, NIGHT], [24, NIGHT],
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
/** The moon's place across the sky: up from the east at dusk, down in the west before dawn (x, y; or null by day). */
function moonAt(h: number): [number, number] | null {
  const u = h >= 18.5 ? (h - 18.5) / 12 : h < 6.5 ? (h + 5.5) / 12 : -1;
  if (u < 0 || u > 1) return null;
  return [470 - 410 * u, 30 - 22 * Math.sin(Math.PI * u)];
}

/** The tumbleweed now and then: one in most 70-second spells, rolling across the lot. */
function tumbleAt(t: number): { x: number; y: number; f: number } | null {
  const w = Math.floor(t / 70_000), h = hash(w + 77);
  if (h % 3 === 0) return null;
  const t0 = w * 70_000 + (h >>> 4) % 30_000, dur = 15_000 + ((h >>> 9) % 6) * 1000;
  if (t < t0 || t > t0 + dur) return null;
  const u = (t - t0) / dur, left = (h >>> 12) % 2 === 0;
  const x = left ? -20 + 568 * u : 548 - 568 * u;
  const lane = [281, 287, 292][(h >>> 14) % 3];                     // (along the sidewalk: open ground the whole way across)
  const hop = Math.abs(Math.sin(u * Math.PI * 13)) * 7;
  return { x, y: lane + 4 * Math.sin(u * 6) - hop, f: Math.floor((left ? u : 1 - u) * 60) % 4 };
}

/** A bug meeting the zapper: snaps at times every page agrees on (more often after dark). */
function zapAt(t: number, night: boolean) {
  const slot = Math.floor(t / 1300), h = hash(slot + 913);
  return h % (night ? 5 : 19) === 0 && t - slot * 1300 < 140;
}

export function Room({ layout, mini }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Motel | undefined;
  const me = useStore((s) => s.me);
  const presence = useStore((s) => s.presence);
  const playing = useStore((s) => !!s.music.current && s.music.current.pausedAt == null);
  const [light, setLight] = useState(() => daylight(new Date()));
  const [hour, setHour] = useState(hourNow);
  const [, tick] = useState(0);
  const zapped = useRef(0);
  useEffect(() => {
    bump = () => tick((n) => n + 1);
    const t = window.setInterval(() => tick((n) => n + 1), 100);
    const l = window.setInterval(() => { setLight(daylight(new Date())); setHour(hourNow()); }, 30_000);
    return () => { window.clearInterval(t); window.clearInterval(l); bump = () => {}; };
  }, []);
  useEffect(() => { if (st?.now && !skews.length) heardNow(st.now); }, [st]);
  const night = 1 - light, dusk = Math.min(0.8, night * 0.84);
  useEffect(() => {
    const c = [216, 184, 144].map((v, i) => Math.round(v + ([12, 10, 30][i] - v) * dusk));
    document.documentElement.style.setProperty('--motel-bg', `rgb(${c.join(',')})`);
    return () => { document.documentElement.style.removeProperty('--motel-bg'); };
  }, [dusk]);
  // in the water after dark: say so now and then (a night swim)
  useEffect(() => {
    if (mini || !me) return;
    const iv = window.setInterval(() => {
      if (!here() || !nightAt(now())) return;
      const p = drawn.get(me.id);
      if (p && inPool(p.x, p.y)) send({ t: 'fit', id: ID, op: 'swim', x: Math.round(p.x), y: Math.round(p.y) });
    }, 6000);
    return () => window.clearInterval(iv);
  }, [mini, me?.id]);
  if (!st) return null;
  const t = now();
  const pn = performance.now();
  const W = layout.w, H = layout.h;
  const nightSky = Math.max(0, Math.min(1, (night - 0.2) / 0.5));
  const sky = skyCols(hour);
  const moon = moonAt(hour);
  const neon = Math.max(0.3, Math.min(1, 0.3 + night * 1.2));
  const lamps = night > 0.3;
  const masks = '100% 100%';
  // the night, with holes round the lamps, and none over the sky (it has its own night)
  const hole = (x: number, y: number, rx: number, ry: number, inner = 0) => `radial-gradient(${rx}px ${ry}px at ${x}px ${y}px, rgba(0,0,0,${inner}) 0%, rgba(0,0,0,${0.35 + inner * 0.5}) 45%, #000 100%)`;
  const holeList = layout.lights.map((l) => hole(l.x, l.y, l.rx * 1.15, l.ry * 1.15, 0.2));
  const duskMask = [...holeList, 'url(/basement/motel/landmask.png)'].join(', ');
  const duskSize = [...holeList.map(() => masks), masks].join(', ');
  const tw = tumbleAt(t);
  const zap = zapAt(t, night > 0.3);
  if (zap && pn - zapped.current > 600 && night > 0.3 && !mini) { zapped.current = pn; zapSound(); }
  // windows lit after dark: most of the rooms, each its own way through the night
  const lit = ROOMS.filter((r) => hash(r.n * 31 + Math.floor(hour)) % 10 < (hour >= 23 || hour < 5 ? 3 : 7));
  const ringPos = RINGS.map((r, k) => ringAt(r.c, k, t));
  const twitch = knocks.filter((k) => pn - k.at < 2200);

  return (
    <>
      {/* the sky by the hour, behind the land; the stars and the moon in it */}
      <i className="motel-sky" style={{ ...box(T.sky), zIndex: 1, background: `linear-gradient(${sky[0]}, ${sky[1]} 62%, ${sky[2]})` }} />
      <i className="motel-stars" style={{ ...box(T.sky), zIndex: 1, opacity: nightSky }} />
      {moon && <i className="motel-moon" style={{ left: moon[0] - 5, top: moon[1] - 5, zIndex: 1, opacity: Math.max(0.35, nightSky) }} />}
      {/* headlights on the far highway after dark */}
      {nightSky > 0.3 && [0, 1, 2].map((j) => <i key={`hw${j}`} className={`motel-car${j % 2 ? ' back' : ''}`} style={{ top: T.highway - 1, zIndex: 2986, animationDelay: `${-j * 11}s`, animationDuration: `${26 + j * 7}s` }} />)}
      {/* the pool: light netted across it by day; lit from under after dark, the light rippling on all round */}
      <i className="motel-shimmer" style={{ left: 0, top: 0, width: W, height: H, zIndex: 5 }} />
      {/* the rings, drifting (each a back half and a front half, whoever sits in it between) */}
      {RINGS.map((r, k) => {
        const [x, y] = ringPos[k];
        const base: CSSProperties = { left: x - 13, top: y - 16, width: 26, height: 12, backgroundSize: '26px 48px' };
        return (
          <span key={`ring${k}`}>
            <i className="motel-ring" style={{ ...base, zIndex: Math.round(y) - 2, backgroundPosition: `0 ${-(r.col * 24)}px` }} />
            <i className="motel-ring" style={{ ...base, zIndex: Math.round(y) + 2, backgroundPosition: `0 ${-(r.col * 24 + 12)}px` }} />
            <i className="motel-ripple slow" style={{ left: x - 14, top: y - 13, zIndex: Math.round(y) - 3 }} />
          </span>
        );
      })}
      {/* ripples round whoever is in the water */}
      {[...drawn.entries()].map(([id, q]) => {
        if (presence[id]?.floor !== ID || !inPool(q.x, q.y)) return null;
        if (RING_OF[seatOf(id)] !== undefined) return null;
        return <i key={`rp${id}`} className="motel-ripple" style={{ left: q.x - 10, top: q.y - 12, zIndex: Math.round(q.y) - 1 }} />;
      })}
      {/* a ripple round the shins of whoever sits on the edge */}
      {[...drawn.entries()].map(([id, q]) => {
        const n = seatOf(id);
        if (!EDGE.has(n) || Math.abs(q.x - SEATS[n].x) > 1 || Math.abs(q.y - SEATS[n].y) > 1) return null;
        return <i key={`er${id}`} className="motel-ripple" style={{ left: q.x - 10, top: q.y - 6, zIndex: Math.round(q.y) + 1 }} />;
      })}
      {/* the tumbleweed */}
      {tw && <i className="motel-tumble" style={{ left: tw.x - 9, top: tw.y - 15, zIndex: Math.round(tw.y), backgroundPosition: `${-tw.f * 18}px 0` }} />}
      {/* the ice machine's scoop of ice, the curtains twitching at a knock */}
      {ices.filter((x) => pn - x.at < 1600).map((x) => <span key={`ice${x.at}`}>{[0, 1, 2, 3, 4].map((j) => <i key={j} className="motel-cube" style={{ left: T.ice.spout[0] - 4 + j * 2, top: T.ice.spout[1] - 6, zIndex: 3300, animationDelay: `${0.6 + j * 0.06}s` }} />)}</span>)}
      {ices.some((x) => pn - x.at < 700) && <i className="motel-rumble" style={{ ...box(T.ice.box), zIndex: 3299 }} />}
      {twitch.map((k) => { const r = ROOMS[k.room - 1]; return r ? <i key={`tw${k.at}`} className="motel-twitch" style={{ left: r.window[0] + 4, top: r.window[1] + 1, zIndex: 3300 }} /> : null; })}
      {/* the night falls over the land, but not round the lamps */}
      <i className="motel-dusk" style={{ left: 0, top: 0, width: W, height: H, opacity: dusk, zIndex: 2980, maskImage: duskMask, WebkitMaskImage: duskMask, maskSize: duskSize, WebkitMaskSize: duskSize } as CSSProperties} />
      {lamps && layout.lights.map((l, j) => <i key={`g${j}`} className="motel-glow" style={{ left: l.x - l.rx * 1.2, top: l.y - l.ry * 1.2, width: l.rx * 2.4, height: l.ry * 2.4, zIndex: 2982, opacity: Math.min(0.8, night * 0.75), '--c': l.color } as CSSProperties} />)}
      {lamps && lit.map((r) => <i key={`w${r.n}`} className="motel-window" style={{ ...box(r.window), zIndex: 2983, opacity: Math.min(1, (night - 0.3) * 1.8) }} />)}
      {lamps && <i className="motel-poolglow" style={{ left: 0, top: 0, width: W, height: H, zIndex: 2984, opacity: Math.min(1, (night - 0.25) * 1.6) }} />}
      {lamps && <i className="motel-poolwash" style={{ left: POOL.c[0] - POOL.c[2] * 1.6, top: POOL.c[1] - POOL.c[3] * 2.4, width: POOL.c[2] * 3.2, height: POOL.c[3] * 4.8, zIndex: 2984, opacity: Math.min(0.9, (night - 0.25) * 1.4) }} />}
      {/* the sign: its neon (a little lit by day, blazing after dark), the chasing bulbs, the colour it throws on the lot */}
      {lamps && <i className={`motel-wash${st.no ? '' : ' vac'}`} style={{ left: SIGN.at[0] - 90, top: SIGN.at[1] - 30, width: 200, height: 180, zIndex: 2984, opacity: Math.min(0.85, (night - 0.25) * 1.3) }} />}
      {(['name', 'motel', 'vacancy'] as const).map((k) => <i key={`n${k}`} className={`motel-neon ${k}${lamps ? ' on' : ''}`} style={{ ...box(SIGN.at), zIndex: 2990, opacity: neon }} />)}
      {st.no && <i className={`motel-neon no${lamps ? ' on' : ''}${switched.some((s) => pn - s.at < 900) ? ' flick' : ''}`} style={{ ...box(SIGN.at), zIndex: 2990, opacity: neon }} />}
      {SIGN.bulbs.map(([x, y], j) => {
        const on = (j - Math.floor(pn / 140)) % 4 === 0 || (j - Math.floor(pn / 140) - 1) % 4 === 0;
        return <i key={`b${j}`} className={`motel-bulb${on ? ' on' : ''}`} style={{ left: x - 1, top: y - 1, zIndex: 2991, opacity: on ? (lamps ? 1 : 0.7) : lamps ? 0.25 : 0 }} />;
      })}
      {lamps && <i className="motel-officeneon" style={{ ...box(T.officeSign), zIndex: 2990, opacity: Math.min(1, (night - 0.3) * 2) }} />}
      {/* the bug zapper's blue glow, and its snap */}
      <i className={`motel-zapper${zap ? ' zap' : ''}`} style={{ ...box(T.zapper), zIndex: 2988, opacity: lamps ? 1 : zap ? 0.8 : 0 }} />
      {/* the radio: notes float up off it while the player plays */}
      {playing && [0, 1, 2].map((j) => <b key={`note${j}`} className="motel-note" style={{ left: T.radio[0] + 12 + j * 3, top: T.radio[1] + 2, zIndex: 2992, animationDelay: `${-j * 0.9}s` }}>{j % 2 ? '♫' : '♪'}</b>)}
      {/* the office bell, the knocks */}
      {bells.filter((b) => pn - b.at < 1300).map((b) => <b key={`d${b.at}`} className="motel-say ding" style={{ left: T.bell.at[0], top: T.bell.at[1] - 12, zIndex: 3400 }}>DING!</b>)}
      {twitch.map((k) => { const r = ROOMS[k.room - 1]; return r ? <b key={`kn${k.at}`} className="motel-say knock" style={{ left: r.door[0] + 7, top: r.door[1] - 6, zIndex: 3400 }}>knock knock</b> : null; })}
      {/* what can be clicked */}
      {!mini && <>
        <i className="motel-hot" title="The office: ring the bell" style={{ ...box(T.bell.box), zIndex: 2993 }} onClick={(e) => {
          e.stopPropagation(); walkTo(T.bell.foot[0], T.bell.foot[1]);
          when(near(T.bell.foot, 30), () => send({ t: 'fit', id: ID, op: 'bell' }));
        }} />
        <i className="motel-hot" title="The office door: ring the bell" style={{ ...box(T.officeDoor), zIndex: 2993 }} onClick={(e) => {
          e.stopPropagation(); walkTo(T.bell.foot[0], T.bell.foot[1]);
          when(near(T.bell.foot, 30), () => send({ t: 'fit', id: ID, op: 'bell' }));
        }} />
        <i className="motel-hot" title={`The sign's switch: turn the NO ${st.no ? 'off' : 'on'}`} style={{ ...box(T.switch.box), zIndex: 2994 }} onClick={(e) => {
          e.stopPropagation(); walkTo(T.switch.foot[0], T.switch.foot[1]);
          when(near(T.switch.foot, 26), () => send({ t: 'fit', id: ID, op: 'no' }));
        }} />
        <i className="motel-hot" title="The ice machine: a scoop of ice" style={{ ...box(T.ice.box), zIndex: 2993 }} onClick={(e) => {
          e.stopPropagation(); walkTo(T.ice.foot[0], T.ice.foot[1]);
          when(near(T.ice.foot, 24), () => send({ t: 'fit', id: ID, op: 'ice' }));
        }} />
        {ROOMS.map((r) => <i key={`door${r.n}`} className="motel-hot" title={`Room ${r.n}: knock`} style={{ ...box(r.door), zIndex: 2992 }} onClick={(e) => {
          e.stopPropagation(); const foot = [r.door[0] + 7, r.door[1] + r.door[3] + (r.n > 8 ? 14 : 22)]; walkTo(foot[0], foot[1]);      // (in front of the walkway: nobody stands on it)
          when(near(foot, 22), () => send({ t: 'fit', id: ID, op: 'knock', room: r.n }));
        }} />)}
        <i className="motel-hot" title={radioSays()} style={{ ...box(T.radio), zIndex: 2993 }} onClick={(e) => { e.stopPropagation(); clickRadio(T.radio[0] + T.radio[2] + 2, T.radio[1] - 20); }} />
      </>}
    </>
  );
}
