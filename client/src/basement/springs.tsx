// The hot springs (scripts/basement/springs.py draws them; server/basement/springs.ts rings the bell for everybody; the
// numbers both share are in ./springs-logic.ts).
//
// Drawn over the picture: steam rising off every pool (thickest over the hottest), rings on the water round whoever is
// soaking, the snowman, smoke from the boiler's flue and steam off the kettle, the snow falling, and the night: dark over
// the snow with holes of light round the lanterns, the windows and the brazier, the steam catching them.
//
// Walk into a pool and you sink to your shoulders (body()); its ledges are seats. The bell by the bathhouse door rings.
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties } from 'react';
import { hooks, send, toast, useStore } from '../store';
import { useOutdoorWeather } from '../season';
import { drawn } from './index';
import type { FitBody, FitLayout, FitProps } from './index';
import { daylight } from './outside.tsx';
import { kit } from './yardkit.tsx';
import { ID, inPoolC, poolDepth, SNOWMAN_DONE } from './springs-logic';
import type { Springs } from './springs-logic';
import { LAYOUT } from './springs.gen';
import './springs.css';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats as FitLayout['seats'];
type Pool = { id: string; name: string; c: number[]; heat: number; seats: number[] };
const POOLS = T.pools as Pool[];
const SEAT_POOL: Record<number, number> = {};
POOLS.forEach((p, k) => p.seats.forEach((n) => { SEAT_POOL[n] = k; }));
const [SMW, SMH, SMN] = T.sheets.snowman as number[];
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const myId = () => useStore.getState().me?.id ?? '';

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
function bellSound() { const k = snd(); if (!k) return; k.tone(k.now, 392, 388, 2.4, 0.05, 'sine'); k.tone(k.now, 988, 980, 1.4, 0.018, 'sine'); k.tone(k.now, 1567, 1560, 0.8, 0.01, 'triangle'); }

/** What has just happened, as heard: to draw for a moment. */
const rings: number[] = [];
let bump = () => {};
hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.state?.now) heardNow(Number(d.state.now));
  const pn = performance.now();
  if (d.op === 'note') { if (here()) toast(String(d.text ?? '')); return; }
  if (d.op === 'bell') { rings.push(pn); if (rings.length > 4) rings.shift(); bellSound(); bump(); }
});

const walkTo = (x: number, y: number) => { const at = drawn.get(myId()); if (!at || Math.hypot(at.x - x, at.y - y) > 20) send({ t: 'place', place: 'here', x, y }); };
/** Do `then` once `ok()` (given up after a while). */
let waiting = 0;
function when(ok: () => boolean, then: () => void, ms = 15_000) {
  const k = ++waiting, t0 = performance.now();
  const iv = window.setInterval(() => {
    if (k !== waiting || performance.now() - t0 > ms) { window.clearInterval(iv); return; }
    if (ok()) { window.clearInterval(iv); then(); }
  }, 120);
}
const near = (at: number[], r = 18) => () => { const p = drawn.get(myId()); return !!p && Math.hypot(p.x - at[0], p.y - at[1]) < r; };

// ── how people are drawn here: in the water to their shoulders ──
/** Sat on a ledge under the water: lowered a little and cut off at the water. */
const SEAT_DY = 5, SEAT_CLIP = 22;
export function body(_uid: string, key: string, x: number, y: number): FitBody | null {
  const m = /^b(\d+)$/.exec(key), n = m ? Number(m[1]) : -1;
  const q = n >= 0 ? SEATS[n] : undefined;
  const there = !!q && Math.abs(x - q.x) < 1 && Math.abs(y - q.y) < 1;
  if (there && SEAT_POOL[n] !== undefined) return q!.pose === 'back' ? { dy: 2, clip: 15 } : { dy: SEAT_DY, clip: SEAT_CLIP };
  if (there) return null;
  for (const p of POOLS) {
    if (!inPoolC(p.c, x, y)) continue;
    const s = Math.round(7 + 9 * Math.min(1, poolDepth(p.c, x, y) * 2.4));
    return { dy: s, clip: 7 + s };
  }
  return null;
}

const SAYS: Record<number, string> = {};
POOLS.forEach((p) => p.seats.forEach((n) => { SAYS[n] = `Sit on a ledge in ${p.name.toLowerCase()} (${p.heat}°C)`; }));
for (const n of T.porchBench as number[]) SAYS[n] = 'Sit on the bathhouse bench';
for (const n of T.teaBench as number[]) SAYS[n] = 'Sit on a red bench under the parasol';
for (const n of T.lowBench as number[]) SAYS[n] = 'Sit on the bench by the lower pool';
export const says = (seat: number) => SAYS[seat];

const hash = (n: number) => { let h = (n * 2654435761) >>> 0; h ^= h >>> 15; return h; };

/** The weather up here: it is always snowing a little, more when it really snows (or rains, down in town). */
function useFall() {
  const wx = useOutdoorWeather();
  return wx?.kind === 'snow' || wx?.kind === 'rain' || wx?.kind === 'storm' ? 'heavy' : 'light';
}

// steam: puffs spread over each pool, more over the hottest; each its own size and time
const STEAM = POOLS.flatMap((p, k) => {
  const n = p.heat >= 42 ? 12 : p.heat >= 40 ? 8 : p.heat >= 39 ? 14 : 7;
  return Array.from({ length: n }, (_, j) => {
    const h = hash(k * 97 + j * 13 + 5);
    const ang = (h % 360) * (Math.PI / 180), r = ((h >>> 9) % 100) / 100 * 0.8;
    return { x: p.c[0] + Math.cos(ang) * r * p.c[2], y: p.c[1] + Math.sin(ang) * r * p.c[3], s: 0.8 + ((h >>> 3) % 5) * 0.15 + (p.heat >= 42 ? 0.25 : 0),
      d: 4.5 + ((h >>> 5) % 30) / 10 - (p.heat >= 42 ? 0.8 : 0), delay: -(((h >>> 7) % 60) / 10), a: p.heat >= 42 ? 0.9 : p.heat >= 40 ? 0.8 : p.heat >= 39 ? 0.7 : 0.55 };
  });
});
const LIGHTS = LAYOUT.lights as { x: number; y: number; rx: number; ry: number }[];
/** How much a point is lit by the nearest lamp (0 to 1): steam there catches it at night. */
const litAt = (x: number, y: number) => Math.max(0, ...LIGHTS.map((l) => 1 - Math.hypot((x - l.x) / (l.rx * 1.4), (y - l.y) / (l.ry * 1.6))));

export function Room({ layout, mini, seated }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Springs | undefined;
  const me = useStore((s) => s.me);
  const presence = useStore((s) => s.presence);
  const fall = useFall();
  const [light, setLight] = useState(() => daylight(new Date()));
  const [, tick] = useState(0);
  useEffect(() => {
    bump = () => tick((n) => n + 1);
    const t = window.setInterval(() => tick((n) => n + 1), 100);
    const l = window.setInterval(() => setLight(daylight(new Date())), 30_000);
    return () => { window.clearInterval(t); window.clearInterval(l); bump = () => {}; };
  }, []);
  useEffect(() => { if (st?.now && !skews.length) heardNow(st.now); }, [st]);
  const night = 1 - light, dusk = Math.min(0.84, night * 0.86);
  useEffect(() => {
    const c = [200, 212, 228].map((v, i) => Math.round(v + ([10, 14, 34][i] - v) * dusk));
    document.documentElement.style.setProperty('--springs-bg', `rgb(${c.join(',')})`);
    return () => { document.documentElement.style.removeProperty('--springs-bg'); };
  }, [dusk]);

  if (!st) return null;
  const t = now();
  const pn = performance.now();
  const W = layout.w, H = layout.h;

  // the night, with holes of light round the lamps
  const hole = (x: number, y: number, rx: number, ry: number, inner = 0) => `radial-gradient(${rx}px ${ry}px at ${x}px ${y}px, rgba(0,0,0,${inner}) 0%, rgba(0,0,0,${0.35 + inner * 0.5}) 45%, #000 100%)`;
  const holes = layout.lights.map((l) => hole(l.x, l.y, l.rx * 1.15, l.ry * 1.15, 0.25)).join(', ');

  // the snowman, finished
  const smFoot = T.snowman.foot as number[], smStage = Math.min(SMN - 1, SNOWMAN_DONE);

  return (
    <>
      {/* rings on the water round whoever is soaking */}
      {[...drawn.entries()].map(([id, q]) => {
        if (presence[id]?.floor !== ID) return null;
        const k = POOLS.findIndex((pl) => inPoolC(pl.c, q.x, q.y));
        if (k < 0) return null;
        return <i key={`r${id}`} className="springs-ring" style={{ left: q.x - 9, top: q.y - 9, zIndex: Math.round(q.y) + 1 }} />;
      })}
      {/* the snowman */}
      <i className="springs-snowman" style={{ left: smFoot[0] - SMW / 2, top: smFoot[1] - SMH + 1, width: SMW, height: SMH, zIndex: smFoot[1], backgroundSize: `${SMW * SMN}px ${SMH}px`, backgroundPosition: `${-smStage * SMW}px 0` }} />
      {/* the boiler's smoke and the kettle's steam */}
      {[0, 1, 2].map((j) => <i key={`f${j}`} className="springs-smoke" style={{ left: T.flue[0] - 2, top: T.flue[1] - 2, zIndex: 2988, animationDelay: `${-j * 1.3}s` }} />)}
      {[0, 1].map((j) => <i key={`k${j}`} className="springs-wisp" style={{ left: T.kettle[0] - 1, top: T.kettle[1] - 3, zIndex: 2988, animationDelay: `${-j * 1.1}s` }} />)}
      {/* night falls over the snow, but not round the lamps */}
      <i className="springs-dusk" style={{ left: 0, top: 0, width: W, height: H, opacity: dusk, zIndex: 2980, maskImage: holes, WebkitMaskImage: holes } as CSSProperties} />
      {night > 0.3 && LIGHTS.map((l, j) => <i key={`g${j}`} className="springs-glow" style={{ left: l.x - l.rx * 1.2, top: l.y - l.ry * 1.2, width: l.rx * 2.4, height: l.ry * 2.4, zIndex: 2982, opacity: Math.min(0.85, night * 0.8), animationDelay: `${-j * 0.41}s` }} />)}
      {night > 0.3 && (T.windows as number[][]).map((r, j) => <i key={`w${j}`} className="springs-window" style={{ ...box(r), zIndex: 2983, opacity: Math.min(1, (night - 0.3) * 1.8) }} />)}
      {night > 0.3 && (T.lanterns as number[][]).map(([x, y], j) => <i key={`l${j}`} className="springs-flame" style={{ left: x - 2, top: y - 1, zIndex: 2983, opacity: Math.min(1, (night - 0.3) * 2), animationDelay: `${-j * 0.23}s` }} />)}
      {night > 0.3 && <i className="springs-coals" style={{ left: T.coals[0] - 8, top: T.coals[1] - 2, zIndex: 2983, opacity: Math.min(1, (night - 0.3) * 2) }} />}
      {/* steam off the pools, over everything and catching the lamps after dark: a haze lying over each, and puffs
          rising off it */}
      {POOLS.map((pl, k) => <i key={`hz${k}`} className="springs-haze" style={{ left: pl.c[0] - pl.c[2] * 1.05, top: pl.c[1] - pl.c[3] * 1.6 - 6, width: pl.c[2] * 2.1, height: pl.c[3] * 2.6, zIndex: 2984,
        opacity: Math.min(0.9, (pl.heat >= 42 ? 0.6 : pl.heat >= 40 ? 0.5 : pl.heat >= 39 ? 0.42 : 0.3) * (1 + 0.2 * night)), animationDelay: `${-k * 1.7}s` }} />)}
      {STEAM.map((s, j) => {
        const lit = night > 0.3 ? litAt(s.x, s.y) : 0;
        return <i key={`st${j}`} className={`springs-steam${lit > 0.2 ? ' lit' : ''}`} style={{ left: s.x - 10 * s.s, top: s.y - 12 * s.s, width: 20 * s.s, height: 15 * s.s, zIndex: 2985, animationDuration: `${s.d}s`, animationDelay: `${s.delay}s`, '--a': Math.min(0.95, s.a * (1 + 0.15 * night) + lit * 0.4 * night).toFixed(2) } as CSSProperties} />;
      })}
      {/* the snow falling */}
      <i className="out-snow springs-fall" style={{ zIndex: 2987, opacity: fall === 'heavy' ? 0.9 : 0.4 }} />
      {/* the bell's ring */}
      {rings.filter((a) => pn - a < 1400).map((a) => <b key={`d${a}`} className="springs-dong" style={{ left: T.bell.at[0] + 6, top: T.bell.at[1] - 8, zIndex: 3400 }}>DONG</b>)}
      {/* what can be clicked */}
      {!mini && <>
        <i className="springs-hot" title="The bathhouse bell: ring it" style={{ ...box(T.bell.box), zIndex: 2992 }} onClick={(e) => {
          e.stopPropagation(); walkTo(T.bell.foot[0], T.bell.foot[1]);
          when(near(T.bell.foot, 30), () => send({ t: 'fit', id: ID, op: 'bell' }));
        }} />
      </>}
    </>
  );
}

