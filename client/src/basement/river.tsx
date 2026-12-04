// The lazy river (scripts/basement/river.py draws it; server/basement/river.ts floats the tubes; the numbers both share
// are in ./river-logic.ts).
//
// Drawn over the picture: the current (ripples running round the loop), the tubes and whoever floats in them, the
// waterfall pouring, the sprays arching over, the bucket filling, leaning and tipping its water out, splashes; and the
// night: dark but round the torches and bulbs, the channel lit from its underwater lamps, the torches' fires.
//
// Float: click the tube rack (or the beach), and you walk down and get in; the current carries you round, lying back in
// the tube (as on the hangout's bean bags: head back, feet out over the front), the tube turning a little as it goes.
// Nobody paddles: just let it ride. E, or a click anywhere on dry land, gets you out at the next steps.
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, ReactElement } from 'react';
import { hooks, send, toast, useStore } from '../store';
import { drawn } from './index';
import type { FitBody, FitLayout, FitPose, FitProps } from './index';
import { daylight } from './outside.tsx';
import { kit } from './yardkit.tsx';
import { atS, bucketAt, CLIMB_OUT_MS, CURRENT, dirAt, ID, POUR_MS } from './river-logic';
import type { Loop, River } from './river-logic';
import { LAYOUT } from './river.gen';
import './river.css';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats as FitLayout['seats'];
const LOOP = T.loop as Loop;
const TUBES = T.tubes as number[];
const STEPS = T.steps as { s: number; side: number; land: number[] }[];
const FALL = T.fall as { x0: number; x1: number; top: number; bot: number; s0: number; s1: number };
const BUCKET = T.bucket as { s: number; pivot: number[]; water: number[]; z: number; tower: number[] };
const SPRAYS = T.sprays as number[][];
const EDGE = new Set(T.edge as number[]);
const LOUNGE = new Set(T.loungers as number[]);
const TUBE_SEAT = new Set(TUBES);
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const myId = () => useStore.getState().me?.id ?? '';
const river = () => useStore.getState().fits[ID] as River | undefined;
const hash = (n: number) => { let h = (n * 2654435761) >>> 0; h ^= h >>> 15; h = Math.imul(h, 2246822519) >>> 0; return (h ^ (h >>> 13)) >>> 0; };
const hashS = (s: string) => { let h = 7; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619) >>> 0; return h; };
const STEP_NAMES = ['the beach', "the island's near steps", "the island's far steps", 'the steps by the slide', 'the steps by the gate'];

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
function splashSound(big = 0.5) { const k = snd(); if (!k) return; k.burst(k.now, 0.3 + 0.5 * big, 'lowpass', 900 + 900 * big, 0.18 + 0.2 * big); k.burst(k.now + 0.03, 0.4 + 0.5 * big, 'highpass', 2600, 0.07 + 0.08 * big); }
function creakSound() { const k = snd(); if (!k) return; k.tone(k.now, 220, 180, 0.5, 0.02, 'sawtooth'); }

// ── where the tubes are: the last few positions the server sent, smoothed between (drawn a fifth of a second behind) ──
type Snap = { t: number; s: number; u: number; v: number };
const snaps = new Map<string, Snap[]>();
const BEHIND = 220;
function floatAt(uid: string, t: number): { s: number; u: number } | null {
  const b = snaps.get(uid);
  if (!b || !b.length) return null;
  const rt = t - BEHIND;
  if (rt <= b[0].t) return { s: b[0].s, u: b[0].u };
  for (let i = 1; i < b.length; i++) {
    if (rt <= b[i].t) {
      const a = b[i - 1], c = b[i], f = (rt - a.t) / Math.max(1, c.t - a.t);
      return { s: a.s + (c.s - a.s) * f, u: a.u + (c.u - a.u) * f };
    }
  }
  const e = b[b.length - 1], d = Math.min(600, rt - e.t);
  return { s: e.s + (e.v * d) / 1000, u: e.u };
}

/** What has just happened, as heard: to draw for a moment. */
const soaks: { uid: string; at: number; what: string }[] = [];
/** Where I asked to go while in the water (a click on dry land): I go there once I am out. */
let wanted: { x: number; y: number; seat: string } | null = null;
/** When I was last given a tube (my walk to sit in it is on its way: until it arrives, my place is not my tube's). */
let gotTube = 0;
let bump = () => {};
hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.state?.now) heardNow(Number(d.state.now));
  if (d.op === 'f' && d.f && typeof d.f === 'object') {
    const t = Number(d.at);
    if (!Number.isFinite(t)) return;
    heardNow(t);
    for (const [uid, v] of Object.entries(d.f as Record<string, number[]>)) {
      let b = snaps.get(uid);
      if (!b) snaps.set(uid, (b = []));
      if (b.length && b[b.length - 1].t >= t) continue;
      b.push({ t, s: v[0], u: v[1], v: v[2] });
      while (b.length > 8) b.shift();
    }
    for (const uid of [...snaps.keys()]) if (!(uid in (d.f as object))) snaps.delete(uid);
    return;
  }
  if (d.op === 'note') { if (here()) toast(String(d.text ?? '')); return; }
  if (d.op === 'in') {
    // a tube: sit in it at the water's edge (the server has me in the water already)
    const n = TUBES[Number(d.tube)];
    const q = SEATS[n];
    if (q) { gotTube = performance.now(); wanted = null; send({ t: 'place', place: 'here', x: q.x, y: q.y, seat: `b${n}` }); }
    splashSound(0.3);
    return;
  }
  if (d.op === 'out') {
    snaps.delete(String(d.uid));
    if (d.uid === myId()) {
      const st = STEPS[Number(d.k)];
      if (st) send({ t: 'place', place: 'here', x: st.land[0], y: st.land[1] });
      const w = wanted;
      wanted = null;
      if (w) window.setTimeout(() => send({ t: 'place', place: 'here', x: w.x, y: w.y, ...(w.seat ? { seat: w.seat } : {}) }), CLIMB_OUT_MS + 200);
    }
    bump();
    return;
  }
  if (d.op === 'soak') {
    soaks.push({ uid: String(d.uid), at: performance.now(), what: String(d.what) }); if (soaks.length > 12) soaks.shift();
    if (d.uid === myId()) { splashSound(0.7); toast(d.what === 'fall' ? 'Under the waterfall: soaked!' : 'The bucket got you. Drenched!'); }
    bump();
    return;
  }
  if (d.op === 'lap') { toast(`Lap ${Number(d.n)} of the lazy river floated.`); return; }
});

// ── where I am ──
const seatOf = (uid: string) => {
  const p = useStore.getState().presence[uid];
  if (!p || p.floor !== ID || p.place !== 'here') return -1;
  return Number(/^b(\d+)$/.exec(p.at?.seat ?? '')?.[1] ?? -1);
};
const walkTo = (x: number, y: number) => { const at = drawn.get(myId()); if (!at || Math.hypot(at.x - x, at.y - y) > 18) send({ t: 'place', place: 'here', x, y }); };
let waiting = 0;
function when(ok: () => boolean, then: () => void, ms = 20_000) {
  const k = ++waiting, t0 = performance.now();
  const iv = window.setInterval(() => {
    if (k !== waiting || performance.now() - t0 > ms) { window.clearInterval(iv); return; }
    if (ok()) { window.clearInterval(iv); then(); }
  }, 100);
}
const near = (at: number[], r = 22) => () => { const p = drawn.get(myId()); return !!p && Math.hypot(p.x - at[0], p.y - at[1]) < r; };
const BEACH = SEATS[TUBES[4]];
function getTube() {
  const s = river();
  if (s?.floats[myId()]) return toast('You are in the water already.');
  if (s && Object.keys(s.floats).length >= TUBES.length) return toast('Every tube is in the water. Wait for somebody to climb out.');
  const foot = [BEACH.ax, BEACH.ay];
  walkTo(foot[0], foot[1]);
  when(near(foot, 26), () => send({ t: 'fit', id: ID, op: 'float' }));
}
const getOut = () => send({ t: 'fit', id: ID, op: 'out' });

// ── how people are drawn here ──
const lastSteer = new Map<string, { x: number; y: number; at: number; to?: { x: number; y: number } }>();
type Where = { x: number; y: number; how: 'float' | 'climbout'; u?: number };
function whereIs(uid: string, t: number): Where | null {
  const s = river();
  if (!s) return null;
  if (s.floats[uid]) {
    const f = floatAt(uid, t);
    if (f) { const [x, y] = atS(LOOP, f.s, f.u); return { x, y, how: 'float' }; }
  }
  const o = s.outs.find((q) => q.uid === uid && t - q.at < CLIMB_OUT_MS);
  if (o) { const u = Math.max(0, (t - o.at) / CLIMB_OUT_MS); return { x: o.from[0] + (o.land[0] - o.from[0]) * u, y: o.from[1] + (o.land[1] - o.from[1]) * u, how: 'climbout', u }; }
  return null;
}
/** How far a floater's tube is turned just now (degrees): a slow, gentle turn one way and back, each tube its own. */
const turnOf = (uid: string, pn: number) => { const h = hashS(uid); return 9 * Math.sin(pn / (2600 + (h % 900)) + (h % 628) / 100); };

export function steer(uid: string) {
  const t = now();
  const w = whereIs(uid, t);
  const pn = performance.now();
  if (w) {
    lastSteer.set(uid, { x: w.x, y: w.y, at: pn });
    return { x: w.x, y: w.y, moving: w.how === 'climbout' };
  }
  // let go of somebody the river had (their float gone with no climb out seen): they walk back to their place on dry
  // land, never left standing in the water
  const l = lastSteer.get(uid);
  if (!l) return null;
  if (!l.to) {
    const p = useStore.getState().presence[uid];
    const q = seatOf(uid) >= 0 ? SEATS[seatOf(uid)] : null;
    l.to = q ? { x: q.x, y: q.y } : p?.at ? { x: p.at.x, y: p.at.y } : { x: BEACH.ax, y: BEACH.ay };
    l.at = pn;
  }
  const u = (pn - l.at) / 700;
  if (u >= 1 || !Number.isFinite(u)) { lastSteer.delete(uid); return null; }
  return { x: l.x + (l.to.x - l.x) * u, y: l.y + (l.to.y - l.y) * u, moving: true };
}

/** Floating: lying back in the tube as on a bean bag (head back, feet out over the front, facing us), quite still. */
const LIE: FitPose = { row: 'sit_front', first: 0, frames: 1, ms: 1000 };
export function pose(uid: string, key: string): FitPose | null {
  const w = whereIs(uid, now());
  if (!w) {
    const n = Number(/^b(\d+)$/.exec(key)?.[1] ?? -1);
    if (TUBE_SEAT.has(n) && river()?.floats[uid]) return LIE;
    return null;
  }
  if (w.how === 'climbout') return { row: 'walk_down', first: 0, frames: 4, ms: 110 };
  return LIE;
}

export function body(uid: string, key: string, x: number, y: number): FitBody | null {
  const w = whereIs(uid, now());
  if (w) {
    if (w.how === 'float') return { dy: FLOAT_DY, clip: FLOAT_CLIP };
    if (w.how === 'climbout') { const u = w.u ?? 1; return u < 0.5 ? { dy: Math.round(8 * (1 - u * 2)), clip: Math.round(16 * (1 - u * 2)) } : null; }
    return null;
  }
  const n = Number(/^b(\d+)$/.exec(key)?.[1] ?? -1);
  const q = n >= 0 ? SEATS[n] : undefined;
  const there = !!q && Math.abs(x - q.x) < 1 && Math.abs(y - q.y) < 1;
  if (there && LOUNGE.has(n)) return { dy: -9 };
  if (there && TUBE_SEAT.has(n) && river()?.floats[uid]) return { dy: FLOAT_DY, clip: FLOAT_CLIP };
  if (there && (EDGE.has(n) || TUBE_SEAT.has(n))) return { dy: 3, clip: 4 };          // (the feet in the water)
  return null;
}
/** Lying back in the tube: lowered so they sit in its hole, their feet out over its front rim in the water (which
 *  hides the very bottom of them). */
const FLOAT_DY = 7, FLOAT_CLIP = 4;

const SAYS: Record<number, string> = {};
for (const n of T.stools as number[]) SAYS[n] = 'Sit at the tiki bar';
for (const n of T.loungers as number[]) SAYS[n] = 'Stretch out on a lounger';
for (const n of T.edge as number[]) SAYS[n] = 'Sit on the edge with your feet in the water';
for (const n of T.picnic as number[]) SAYS[n] = 'Sit at the picnic table by the snack shack';
for (const n of TUBES) SAYS[n] = 'The beach: grab a tube and float';
SAYS[T.guard as number] = "Climb up into the lifeguard's chair";
export const says = (seat: number) => SAYS[seat];

// ── the current: little ripples running round with it, each in its own lane, at the current's speed ──
const RIPPLES = Array.from({ length: 54 }, (_, k) => ({ s0: (k / 54) * LOOP.len + (hash(k) % 9), u: ((hash(k + 99) % 1000) / 1000) * 2.2 - 1.1, w: 4 + (hash(k + 7) % 5) }));

export function Room({ layout, mini }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as River | undefined;
  const me = useStore((s) => s.me);
  const presence = useStore((s) => s.presence);
  const [light, setLight] = useState(() => daylight(new Date()));
  const [, tick] = useState(0);
  const creaked = useRef(0);
  useEffect(() => {
    bump = () => tick((n) => n + 1);
    const l = window.setInterval(() => setLight(daylight(new Date())), 30_000);
    let raf = 0;
    const loop = () => { raf = requestAnimationFrame(loop); tick((n) => (n + 1) % 1e6); };
    raf = requestAnimationFrame(loop);
    return () => { cancelAnimationFrame(raf); window.clearInterval(l); bump = () => {}; };
  }, []);
  useEffect(() => { if (st?.now && !skews.length) heardNow(st.now); }, [st]);
  const night = 1 - light, dusk = Math.min(0.78, night * 0.82);
  useEffect(() => {
    const c = [106, 168, 106].map((v, i) => Math.round(v + ([10, 16, 28][i] - v) * dusk));
    document.documentElement.style.setProperty('--river-bg', `rgb(${c.join(',')})`);
    return () => { document.documentElement.style.removeProperty('--river-bg'); };
  }, [dusk]);
  // in the water: E gets out; a click on dry land (my place changing) gets me out too
  const mineF = !!(me && st?.floats[me.id]);
  const mySeatKey = me && presence[me.id]?.floor === ID && presence[me.id]?.place === 'here' ? presence[me.id]?.at?.seat ?? '' : '';
  const myAt = me ? presence[me.id]?.at : undefined;
  useEffect(() => {
    if (mini || !mineF || !me) return;
    const f = river()?.floats[me.id];
    if (!f) return;
    const tubeKey = `b${TUBES[f.tube]}`;
    if (mySeatKey === tubeKey) { gotTube = 0; return; }
    if (performance.now() - gotTube > 4000 && f.exit == null && myAt) {
      wanted = { x: myAt.x, y: myAt.y, seat: myAt.seat ?? '' };
      getOut();
    }
  }, [mini, mineF, mySeatKey, myAt?.x, myAt?.y]);
  useEffect(() => {
    if (mini || !mineF) return;
    const down = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement | null)?.closest?.('input, textarea, select, [contenteditable]') || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.code !== 'KeyE') return;
      e.preventDefault(); e.stopPropagation();
      if (!e.repeat) getOut();
    };
    window.addEventListener('keydown', down, true);
    return () => window.removeEventListener('keydown', down, true);
  }, [mini, mineF]);
  // whoever floats turns a little with their tube (the room draws them; the turn is laid on their sprite here, inside
  // the element the room moves about, so it turns them where they are)
  const turned = useRef(new Set<HTMLElement>());
  useEffect(() => {
    const pn = performance.now(), t = now();
    const on = new Set<HTMLElement>();
    for (const uid of Object.keys(st?.floats ?? {})) {
      const el = drawn.get(uid)?.el?.firstElementChild as HTMLElement | null | undefined;
      const w = whereIs(uid, t);
      if (!el || !w || w.how !== 'float') continue;
      el.style.transformOrigin = '24px 38px';
      el.style.rotate = `${turnOf(uid, pn).toFixed(1)}deg`;
      on.add(el);
    }
    for (const el of turned.current) if (!on.has(el)) { el.style.rotate = ''; el.style.transformOrigin = ''; }
    turned.current = on;
  });

  if (!st) return null;
  const t = now();
  const pn = performance.now();
  const W = layout.w, H = layout.h;
  const lamps = night > 0.3;
  const masks = '100% 100%';
  const hole = (x: number, y: number, rx: number, ry: number, inner = 0) => `radial-gradient(${rx}px ${ry}px at ${x}px ${y}px, rgba(0,0,0,${inner}) 0%, rgba(0,0,0,${0.35 + inner * 0.5}) 45%, #000 100%)`;
  const holeList = layout.lights.map((l) => hole(l.x, l.y, l.rx * 1.15, l.ry * 1.15, 0.2));
  const duskMask = [...holeList, 'linear-gradient(#000, #000)'].join(', ');
  const duskSize = [...holeList.map(() => masks), masks].join(', ');
  const bk = bucketAt(t);
  const bframe = bk.pour ? (bk.lean > 0.5 ? 3 : 2) : bk.lean > 0.5 ? 2 : bk.lean > 0.05 ? 1 : 0;
  if (bk.lean > 0.05 && !bk.pour && pn - creaked.current > 2500 && !mini) { creaked.current = pn; creakSound(); }
  const pourT = bk.pour ? t - bk.next : -1;
  if (bk.pour && pourT < 120 && !mini && pn - creaked.current > 1000) { creaked.current = pn; splashSound(1); }
  const myF = me ? st.floats[me.id] : undefined;

  return (
    <>
      {/* the current: ripples running round with it */}
      {RIPPLES.map((r, k) => {
        const s = r.s0 + (CURRENT * t) / 1000;
        const [x, y] = atS(LOOP, s, r.u, 13);
        const [dx, dy] = dirAt(LOOP, s);
        const a = (Math.atan2(dy, dx) * 180) / Math.PI;
        const fade = 0.25 + 0.5 * Math.abs(Math.sin(s / 37 + k));
        return <i key={`rp${k}`} className="river-current" style={{ left: x - r.w / 2, top: y, width: r.w, zIndex: 3, opacity: fade, transform: `rotate(${a}deg)` }} />;
      })}
      {/* the waterfall: the sheet pouring off the lip, and the foam it churns up (behind anybody floating through) */}
      <i className="river-fall" style={{ left: FALL.x0, top: FALL.top, width: FALL.x1 - FALL.x0, height: Math.max(4, FALL.bot - FALL.top), zIndex: FALL.top, '--w': FALL.x1 - FALL.x0 } as CSSProperties} />
      <i className="river-foam" style={{ left: FALL.x0 - 6, top: FALL.bot - 5, width: FALL.x1 - FALL.x0 + 12, height: 12, zIndex: FALL.top + 1 }} />
      {/* the sprays, arching over the channel */}
      {SPRAYS.map(([x0, y0, x1, y1], k) => {
        const mx = (x0 + x1) / 2, my = Math.min(y0, y1) - 18;
        const minX = Math.min(x0, x1) - 2, minY = my - 2, wd = Math.abs(x1 - x0) + 4, ht = Math.max(y0, y1) - my + 4;
        return (
          <svg key={`sp${k}`} className="river-spray" style={{ left: minX, top: minY, width: wd, height: ht, zIndex: Math.round(y1) + 3 }} viewBox={`${minX} ${minY} ${wd} ${ht}`}>
            <path d={`M ${x0} ${y0} Q ${mx} ${my - 8} ${x1} ${y1}`} className="arc" style={{ animationDelay: `${-k * 0.27}s` }} />
            <path d={`M ${x0} ${y0} Q ${mx} ${my - 8} ${x1} ${y1}`} className="arc2" style={{ animationDelay: `${-k * 0.41}s` }} />
          </svg>
        );
      })}
      {SPRAYS.map(([, , x1, y1], k) => <i key={`spr${k}`} className="river-ring" style={{ left: x1 - 6, top: y1 - 3, zIndex: Math.round(y1) - 1, animationDelay: `${-k * 0.6}s` }} />)}
      {/* the bucket: filling, leaning, tipping, and what it pours */}
      <i className="river-bucket" style={{ left: BUCKET.pivot[0] - 16, top: BUCKET.pivot[1] - 8, zIndex: BUCKET.z, backgroundPosition: `${-bframe * 32}px 0`, transform: bk.lean > 0.05 && !bk.pour ? `rotate(${Math.sin(pn / 90) * 1.5}deg)` : undefined }} />
      {bk.pour && <Pour u={pourT / POUR_MS} pn={pn} />}
      {/* the tubes */}
      <Tubes st={st} t={t} pn={pn} />
      {/* splashes: soaked people */}
      {soaks.filter((s) => pn - s.at < 1400).map((s) => { const p = drawn.get(s.uid); return p ? <i key={`sk${s.at}${s.uid}`} className={`river-soak ${s.what}`} style={{ left: p.x - 12, top: p.y - 40, zIndex: Math.round(p.y) + 4 }} /> : null; })}
      {/* the night falls, but not round the torches, the bulbs and the lamps */}
      <i className="river-dusk" style={{ left: 0, top: 0, width: W, height: H, opacity: dusk, zIndex: 2980, maskImage: duskMask, WebkitMaskImage: duskMask, maskSize: duskSize, WebkitMaskSize: duskSize } as CSSProperties} />
      {lamps && <i className="river-changlow" style={{ left: 0, top: 0, width: W, height: H, zIndex: 2981, opacity: Math.min(1, (night - 0.25) * 1.6) }} />}
      {lamps && (T.lamps as number[][]).map(([x, y], j) => <i key={`lm${j}`} className="river-lamp" style={{ left: x - 16, top: y - 6, zIndex: 2982, opacity: Math.min(0.9, night) }} />)}
      {lamps && layout.lights.map((l, j) => <i key={`g${j}`} className="river-glow" style={{ left: l.x - l.rx * 1.2, top: l.y - l.ry * 1.2, width: l.rx * 2.4, height: l.ry * 2.4, zIndex: 2983, opacity: Math.min(0.75, night * 0.7), '--c': l.color } as CSSProperties} />)}
      {(T.torches as number[][]).map(([x, y], j) => <Torch key={`fl${j}`} x={x} y={y} lit={lamps} />)}
      {lamps && (T.bulbs as number[][]).map(([x, y], j) => <i key={`bl${j}`} className="river-bulb" style={{ left: x - 1, top: y - 1, zIndex: 2991, opacity: Math.min(1, (night - 0.25) * 2) }} />)}
      {/* what can be clicked */}
      {!mini && <>
        <i className="river-hot" title={myF ? 'You are in the water' : `Grab a tube and float (${TUBES.length - Object.keys(st.floats).length} of ${TUBES.length} free)`} style={{ ...box(T.rack), zIndex: 2993 }} onClick={(e) => { e.stopPropagation(); getTube(); }} />
        <i className="river-hot" title="The beach: grab a tube and float" style={{ left: BEACH.x - 30, top: BEACH.y - 6, width: 60, height: 14, zIndex: 2992 }} onClick={(e) => { e.stopPropagation(); getTube(); }} />
        <i className="river-hot" title="The outdoor shower" style={{ ...box(T.shower), zIndex: 2993 }} onClick={(e) => { e.stopPropagation(); splashSound(0.3); }} />
      </>}
      {/* in the water: where I am getting out, and the way out */}
      {!mini && myF && (
        <div className="river-bar" style={{ zIndex: 3700 }} onClick={(e) => e.stopPropagation()}>
          <span className="what"><b>Lap {myF.laps + 1}</b> · {myF.exit != null ? `getting out at ${STEP_NAMES[myF.exit] ?? 'the steps'}` : 'lying back, letting it ride'}</span>
          <span className="keys"><button type="button" className="off" title="Get out at the next steps (E)" onClick={(e) => { e.stopPropagation(); getOut(); }} disabled={myF.exit != null}>E get out</button></span>
        </div>
      )}
    </>
  );
}

/** The bucket's water, in square dots like the picture: a ragged column of streams falling from its lip into the river,
 *  dashes running down it, and a crown of white splash and drops where it lands, thinning as the pour runs out. */
function Pour({ u, pn }: { u: number; pn: number }) {
  const x0 = BUCKET.pivot[0] + 2, y0 = BUCKET.pivot[1] + 6, y1 = BUCKET.water[1];
  const len = Math.max(4, y1 - y0);
  const f = Math.floor(pn / 70);
  const thin = u > 0.7 ? Math.round((u - 0.7) * 10) : 0;                 // (the last of it: fewer streams)
  const cols = [-4, -3, -2, -1, 0, 1, 2, 3, 4].filter((c) => Math.abs(c) <= 4 - thin);
  const rects: ReactElement[] = [];
  const C = ['#ffffff', '#e4f8ff', '#bfeaf7', '#8fd6ee'];
  for (const c of cols) {
    const h0 = hash(c + 50);
    const spread = Math.abs(c) >= 3 ? 1 : 0;                              // (the outer streams fan out a dot as they fall)
    for (let y = 0; y < len; y++) {
      const on = (y + f * 3 + (h0 % 7)) % 8 < (Math.abs(c) >= 3 ? 4 : 6);
      if (!on) continue;
      const dx = spread && y > len / 2 ? Math.sign(c) : 0;
      rects.push(<rect key={`${c}.${y}`} x={x0 + c + dx} y={y0 + y} width={1} height={1} fill={C[(Math.abs(c) + ((y + f) >> 2)) % 4]} />);
    }
  }
  // the splash: a crown of white over the landing, its drops thrown out and falling back, and a ring of foam
  const k = f % 4;
  for (let i = 0; i < 18; i++) {
    const h = hash(i * 13 + k * 101);
    const sx = ((h % 23) - 11) * (1 - thin * 0.15), sy = -((h >> 5) % (6 + (i % 3) * 2));
    rects.push(<rect key={`s${i}`} x={Math.round(BUCKET.water[0] + sx)} y={Math.round(y1 - 2 + sy)} width={1} height={1} fill={i % 3 ? '#ffffff' : '#c8f0fa'} />);
  }
  for (let i = -9; i <= 9; i++) if ((i + k) % 3) rects.push(<rect key={`r${i}`} x={BUCKET.water[0] + i} y={y1 + (Math.abs(i) > 6 ? 0 : 1)} width={1} height={1} fill="#e8fbff" />);
  return (
    <svg className="river-pourpx" style={{ left: 0, top: 0, width: LAYOUT.w, height: LAYOUT.h, zIndex: BUCKET.water[1] + 2, opacity: Math.min(1, (1 - u) * 2.5) }}
      viewBox={`0 0 ${LAYOUT.w} ${LAYOUT.h}`} shapeRendering="crispEdges">{rects}</svg>
  );
}

const FIRE = ['', '#5a0e04', '#8a1a06', '#b02a08', '#d04010', '#e05a10', '#f07818', '#f89420', '#ffb030', '#ffc848', '#ffd860', '#ffe888', '#fff4b0', '#fffbe0'];
const FIRE_RGB = FIRE.map((col) => (col ? [parseInt(col.slice(1, 3), 16), parseInt(col.slice(3, 5), 16), parseInt(col.slice(5, 7), 16)] : null));
const TW = 9, TH = 13;
/** A tiki torch's flame, drawn dot by dot as the DnD room's torches are (./dnd.tsx Fire): heat rises from the bottom
 *  row, drifting and cooling as it goes, kept to a tongue over the torch's head; never the same twice, about twelve
 *  times a second. A warm glow round it after dark. */
function Torch({ x, y, lit }: { x: number; y: number; lit: boolean }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current?.getContext('2d');
    if (!c) return;
    const top = FIRE.length - 1;
    const heat = new Uint8Array(TW * TH);
    const img = c.createImageData(TW, TH);
    const step = () => {
      for (let i = 0; i < TW; i++) {
        const mid = 1 - Math.abs(i - (TW - 1) / 2) / (TW / 2);
        heat[(TH - 1) * TW + i] = mid > 0.45 ? top - (Math.random() < 0.3 ? 2 : 0) : 0;
      }
      for (let j = 1; j < TH; j++) for (let i = 0; i < TW; i++) {
        const v = heat[j * TW + i];
        const to = (j - 1) * TW + Math.min(TW - 1, Math.max(0, i + Math.round(Math.random() * 2 - 1)));
        heat[to] = Math.max(0, v - (Math.random() < 0.62 ? 1 : 0) - (Math.random() < 0.12 ? 1 : 0));
      }
      for (let i = 0; i < TW * TH; i++) {
        const col = FIRE_RGB[heat[i]];
        img.data[i * 4 + 3] = col ? 255 : 0;
        if (col) { img.data[i * 4] = col[0]; img.data[i * 4 + 1] = col[1]; img.data[i * 4 + 2] = col[2]; }
      }
      c.putImageData(img, 0, 0);
    };
    step();
    const iv = window.setInterval(step, 80);
    return () => window.clearInterval(iv);
  }, []);
  return (
    <>
      {lit && <i className="river-torchglow" style={{ left: x - 9, top: y - 14, zIndex: 2989 }} />}
      <canvas ref={ref} className="river-fire" width={TW} height={TH} style={{ left: x - 4, top: y + 2 - TH, width: TW, height: TH, zIndex: 2990 }} aria-hidden />
    </>
  );
}

/** The tubes in the water: each in two halves under whoever floats in it, turned with them, and a ripple round it. */
function Tubes({ st, t, pn }: { st: River; t: number; pn: number }) {
  const out: ReactElement[] = [];
  for (const [uid, f] of Object.entries(st.floats)) {
    const w = whereIs(uid, t);
    let x: number, y: number;
    if (w && w.how === 'float') { x = w.x; y = w.y; } else {
      const p = drawn.get(uid);
      if (!p) continue;
      x = p.x; y = p.y;
    }
    const turn = w?.how === 'float' ? turnOf(uid, pn) : 0;
    const base: CSSProperties = { left: Math.round(x) - 14, top: Math.round(y) - 10, width: 28, height: 14, transformOrigin: '14px 7px', rotate: `${turn.toFixed(1)}deg` } as CSSProperties;
    out.push(
      <span key={`tb${uid}`}>
        {/* (both halves under them: they lie back across the tube, their legs over its front rim) */}
        <i className="river-tube" style={{ ...base, zIndex: Math.round(y) - 2, backgroundPosition: `0 ${-(f.tube % 10) * 28}px` }} />
        <i className="river-tube" style={{ ...base, zIndex: Math.round(y) - 1, backgroundPosition: `0 ${-((f.tube % 10) * 28 + 14)}px` }} />
        <i className="river-wake" style={{ left: Math.round(x) - 16, top: Math.round(y) - 7, zIndex: Math.round(y) - 3 }} />
      </span>,
    );
  }
  for (const o of st.outs) {
    const u = (t - o.at) / CLIMB_OUT_MS;
    if (u < 0 || u > 1.6) continue;
    out.push(<i key={`dr${o.uid}${o.at}`} className="river-drips" style={{ left: o.land[0] - 8, top: o.land[1] - 2, zIndex: o.land[1] - 1, opacity: Math.max(0, 1 - u * 0.6) }} />);
  }
  return <>{out}</>;
}
