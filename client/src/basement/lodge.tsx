// The ski lodge (scripts/basement/lodge.py draws it; server/basement/lodge.ts keeps the morris game, the records, the
// fire and the piano; the rules and numbers both share are in ./lodge-logic.ts).
//
// Drawn over the picture: the fire (its size from the wood on it, flaring when a log goes on) and its glow breathing
// over the room; the view out of the picture windows alive (skiers coming down the runs, the chairlift's chairs going
// up, snow falling, the light of the real hour: dawn, dusk, the runs floodlit at night, stars); the moose head's eyes
// following whoever is nearest; Bernie the St Bernard asleep on the rug, breathing; steam off the cocoa urn and the
// hot tub, rings round whoever is soaking; the morris board's pieces on the table; the leader's name on the trophy
// shelf's plate; notes floating off the piano; snow falling outside; and the night, deep outside and gentle within,
// with holes of light round the lamps and the fire.
//
// Click the log basket to throw a log on; the table (or a chair at it) for nine men's morris; the trophy shelf for the
// standings; sit at the piano to play it (click its keys, or the keyboard). Walk into the hot tub and you sink to your
// shoulders.
import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import type { CSSProperties, MouseEvent as ReactMouseEvent, PointerEvent as ReactPointerEvent } from 'react';
import { hooks, send, toast, useStore } from '../store';
import { useOutdoorWeather } from '../season';
import { drawn } from './index';
import type { FitBody, FitLayout, FitProps } from './index';
import { daylight } from './outside.tsx';
import { kit } from './yardkit.tsx';
import {
  AWAY_MS, BATCH_MAX, BATCH_MS, FLARE_MS, voided, fuelAt, ID, isBlack, KEYS, MILLS, phase, POINTS, SIDES, takeable, targets, freqOf,
} from './lodge-logic';
import type { Lodge, Morris } from './lodge-logic';
import { LAYOUT } from './lodge.gen';
import { hex, hsh, mat, Pix, say as sayPx, shadeC, tintC } from './carnival-art';
import { blitFrame, frameOf } from './person-pix';
import './lodge.css';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats as FitLayout['seats'];
const [FW, FH] = T.sheets.fire as number[];
const [TW, TH] = T.sheets.toss as number[];
const [DW, DH, DF] = T.sheets.dog as number[];
const PIANO_SEAT = T.pianoSeat as number;
const MORRIS = T.morris as { table: number[]; board: number[]; seats: number[] };
const TUB = T.tub as { c: number[]; seats: number[] };
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const myId = () => useStore.getState().me?.id ?? '';
const lodge = () => useStore.getState().fits[ID] as Lodge | undefined;
const nameOf = (id: string) => useStore.getState().users[id]?.name ?? 'Somebody';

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
/** The piano can be hushed on this page (it is remembered). */
let pianoQuiet = (() => { try { return localStorage.getItem('lodge-piano-quiet') === '1'; } catch { return false; } })();
function setPianoQuiet(q: boolean) { pianoQuiet = q; try { localStorage.setItem('lodge-piano-quiet', q ? '1' : '0'); } catch { /* (private window) */ } }
/** One note of the piano: a soft felted hammer, the string's tone and an octave over it, dying away. */
function pianoNote(k: number, delay = 0) {
  if (pianoQuiet) return;
  const s = snd();
  if (!s) return;
  const f = freqOf(k), at = s.now + delay / 1000;
  s.tone(at, f, f * 0.998, 1.8, 0.12, 'triangle');
  s.tone(at, f * 2, f * 1.996, 0.7, 0.032, 'sine');
  s.tone(at, f * 3, f * 2.994, 0.25, 0.011, 'sine');
  s.burst(at, 0.025, 'bandpass', Math.min(5000, f * 5), 0.03);
}
function logSound() { const k = snd(); if (!k) return; k.burst(k.now + 0.55, 0.3, 'lowpass', 400, 0.3); for (let i = 0; i < 5; i++) k.burst(k.now + 0.6 + i * 0.09 + Math.random() * 0.05, 0.05, 'highpass', 2500, 0.08); }
function clackSound() { const k = snd(); if (!k) return; k.tone(k.now, 900, 600, 0.06, 0.03, 'triangle'); k.burst(k.now, 0.04, 'bandpass', 2400, 0.08); }

/** What has just happened, as heard: to draw for a moment. */
const tosses: { at: number; key: string }[] = [];
const notesSeen: { at: number; k: number; key: string }[] = [];
let bump = () => {};
let noteN = 0;
hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.state?.now) heardNow(Number(d.state.now));
  const pn = performance.now();
  if (d.op === 'note') { if (here()) toast(String(d.text ?? '')); return; }
  if (d.op === 'log') {
    tosses.push({ at: pn, key: `${d.by}:${pn}` });
    if (tosses.length > 4) tosses.shift();
    logSound();
    bump();
  }
  if (d.op === 'notes' && Array.isArray(d.ks)) {
    const mine = d.by === myId();
    for (const n of d.ks as [number, number][]) {
      const [k, t] = n;
      // (heard a little late, but in the rhythm it was played)
      if (!mine) pianoNote(k, 260 + t);
      window.setTimeout(() => { notesSeen.push({ at: performance.now(), k, key: `n${++noteN}` }); if (notesSeen.length > 14) notesSeen.shift(); }, mine ? t : 260 + t);
    }
    bump();
  }
  if (d.op === 'morrisMove') { clackSound(); bump(); }
  if (d.op === 'morrisStart' && here()) { toast(`A new game of nine men's morris: ${SIDES[Number(d.first) || 0].toLowerCase()} lays first.`); }
  if (d.op === 'morrisOver' && here()) toast(String(d.text ?? ''));
});

// ── where I am ──
function mySeat(): number {
  const s = useStore.getState(), p = s.me ? s.presence[s.me.id] : undefined;
  if (!p || p.floor !== ID || p.place !== 'here') return -1;
  return Number(/^b(\d+)$/.exec(p.at?.seat ?? '')?.[1] ?? -1);
}
const seatAt = (n: number) => { const q = SEATS[n], at = drawn.get(myId()); return mySeat() === n && !!at && Math.abs(at.x - q.x) < 2 && Math.abs(at.y - q.y) < 2; };
const walkTo = (x: number, y: number) => { const at = drawn.get(myId()); if (!at || Math.hypot(at.x - x, at.y - y) > 20) send({ t: 'place', place: 'here', x, y }); };
const sitAt = (n: number) => { const q = SEATS[n]; if (mySeat() !== n) send({ t: 'place', place: 'here', x: q.x, y: q.y, seat: `b${n}` }); };
let waiting = 0;
/** Do `then` once `ok()` (given up after a while). */
function when(ok: () => boolean, then: () => void, ms = 15_000) {
  const k = ++waiting, t0 = performance.now();
  const iv = window.setInterval(() => {
    if (k !== waiting || performance.now() - t0 > ms) { window.clearInterval(iv); return; }
    if (ok()) { window.clearInterval(iv); then(); }
  }, 120);
}
const near = (at: number[], r = 18) => () => { const p = drawn.get(myId()); return !!p && Math.hypot(p.x - at[0], p.y - at[1]) < r; };

// ── how people are drawn here ──
/** In the hot tub: a superellipse, as drawn. */
function inTub(x: number, y: number, pad = 0.96) {
  const [cx, cy, rx, ry] = TUB.c;
  return Math.pow(Math.pow(Math.abs(x - cx) / rx, 3) + Math.pow(Math.abs(y - cy) / ry, 3), 1 / 3) < pad;
}
function tubDepth(x: number, y: number) {
  const [cx, cy, rx, ry] = TUB.c;
  return Math.max(0, 1 - Math.pow(Math.pow(Math.abs(x - cx) / rx, 3) + Math.pow(Math.abs(y - cy) / ry, 3), 1 / 3));
}
export function body(_uid: string, key: string, x: number, y: number): FitBody | null {
  const m = /^b(\d+)$/.exec(key), n = m ? Number(m[1]) : -1;
  const q = n >= 0 ? SEATS[n] : undefined;
  const there = !!q && Math.abs(x - q.x) < 1 && Math.abs(y - q.y) < 1;
  if (there && TUB.seats.includes(n)) return { dy: 5, clip: 22 };
  if (there) return null;
  if (!inTub(x, y)) return null;
  const s = Math.round(7 + 9 * Math.min(1, tubDepth(x, y) * 2.4));
  return { dy: s, clip: 7 + s };
}

const SAYS: Record<number, string> = {};
SAYS[PIANO_SEAT] = 'Sit at the piano and play';
for (const n of T.armchairs as number[]) SAYS[n] = 'Sink into a leather armchair by the fire';
for (const n of T.sofa as number[]) SAYS[n] = 'Sit on the sofa, facing the fire';
for (const n of T.loveseat as number[]) SAYS[n] = 'Sit on the loveseat under the window';
SAYS[MORRIS.seats[0]] = "Sit at the game table (birch): nine men's morris";
SAYS[MORRIS.seats[1]] = "Sit at the game table (walnut): nine men's morris";
for (const n of T.stools as number[]) SAYS[n] = 'Sit at the bar';
for (const n of T.bootBench as number[]) SAYS[n] = 'Sit on the boot bench';
for (const n of TUB.seats) SAYS[n] = 'Sit in the hot tub (39°C)';
for (const n of T.porchBench as number[]) SAYS[n] = 'Sit on the porch bench';
export const says = (seat: number) => SAYS[seat];

const hash = (n: number) => { let h = (n * 2654435761) >>> 0; h ^= h >>> 15; return h; };
const LIGHTS = LAYOUT.lights as { x: number; y: number; rx: number; ry: number }[];
const PANES = T.panes as number[][];
const RUNS = T.runs as number[][];
const LIFT = T.lift as number[][];
const FRONT_Y = (T.doorway as number[])[1] + (T.doorway as number[])[3];
/** The glass of each window: the four lights round its mullion and transom. */
const GLASS = PANES.flatMap(([x, y, w, h]) => {
  const hw = Math.floor(w / 2) - 1;
  return [[x, y, hw, 20], [x + hw + 2, y, w - hw - 2, 20], [x, y + 22, hw, h - 22], [x + hw + 2, y + 22, w - hw - 2, h - 22]];
});
const VX0 = PANES[0][0], VY0 = PANES[0][1], VX1 = PANES[2][0] + PANES[2][2], VY1 = PANES[0][1] + PANES[0][3];
/** The skyline (as lodge.py's ridge()), for the stars to stay in the sky. */
const ridge = (x: number) => (x < 296 ? 20 + (296 - x) * 0.3 : Math.min(20 + (x - 296) * 0.5, 33 + Math.abs(x - 362) * 0.45));
const STARS = Array.from({ length: 40 }, (_, j) => { const h = hash(j + 7); return { x: VX0 + (h % (VX1 - VX0)), y: VY0 + ((h >>> 8) % 30), tw: (h >>> 4) % 7 }; }).filter((s) => s.y < ridge(s.x) - 1);
const SKIERS = Array.from({ length: 9 }, (_, j) => { const h = hash(j * 31 + 3); return { run: j % RUNS.length, period: 16 + (h % 14), off: (h >>> 6) % 100, col: ['#d83a3a', '#2a6ad8', '#f2c230', '#1a1a22', '#3aa05a', '#e86aa8'][j % 6], wig: 1 + ((h >>> 3) % 3) }; });

function useFall() {
  const wx = useOutdoorWeather();
  return wx?.kind === 'snow' || wx?.kind === 'rain' || wx?.kind === 'storm' ? 'heavy' : 'light';
}

/** Where along a run a skier is (0 at its top, 1 at its foot), swinging side to side as they carve. */
function runAt(r: number[], t: number, wig: number) {
  const [x0, y0, x1, y1] = r;
  return { x: x0 + (x1 - x0) * t + 2.5 * Math.sin(t * 5 + x0) + Math.sin(t * 40 * wig) * 1.6, y: y0 + (y1 - y0) * t };
}

export function Room({ layout, mini, seated }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Lodge | undefined;
  const me = useStore((s) => s.me);
  const users = useStore((s) => s.users);
  const presence = useStore((s) => s.presence);
  const fall = useFall();
  const [light, setLight] = useState(() => daylight(new Date()));
  const [, tick] = useState(0);
  const [panel, setPanel] = useState<'' | 'morris' | 'shelf'>('');
  useEffect(() => {
    bump = () => tick((n) => n + 1);
    const t = window.setInterval(() => tick((n) => n + 1), 100);
    const l = window.setInterval(() => setLight(daylight(new Date())), 30_000);
    return () => { window.clearInterval(t); window.clearInterval(l); bump = () => {}; };
  }, []);
  useEffect(() => { if (st?.now && !skews.length) heardNow(st.now); }, [st]);
  const night = 1 - light, dusk = Math.min(0.86, night * 0.9);
  useEffect(() => {
    const c = [42, 26, 18].map((v, i) => Math.round(v + ([10, 10, 18][i] - v) * dusk));
    document.documentElement.style.setProperty('--lodge-bg', `rgb(${c.join(',')})`);
    return () => { document.documentElement.style.removeProperty('--lodge-bg'); };
  }, [dusk]);

  // sat at the morris table: on that side, and the board open
  const mine = presence[me?.id ?? ''];
  const seatKey = mine?.floor === ID && mine?.place === 'here' ? mine?.at?.seat ?? '' : '';
  const seatN = Number(/^b(\d+)$/.exec(seatKey)?.[1] ?? -1);
  const sideSeat = MORRIS.seats.indexOf(seatN);
  const tbl = st?.table;
  const mySide = tbl && me ? tbl.sides.indexOf(me.id) : -1;
  useEffect(() => {
    if (mini || sideSeat < 0) return;
    // (once I am in the chair, not as I set off for it)
    const t0 = performance.now();
    const iv = window.setInterval(() => {
      if (performance.now() - t0 > 120_000) { window.clearInterval(iv); return; }
      if (!seatAt(MORRIS.seats[sideSeat])) return;
      window.clearInterval(iv);
      const s = lodge();
      if (s && s.table.sides[sideSeat] !== myId()) send({ t: 'fit', id: ID, op: 'join', side: sideSeat });
      setPanel('morris');
    }, 250);
    return () => window.clearInterval(iv);
  }, [mini, sideSeat, seatKey]);
  // up from the morris table with no game going (none yet, or the last one over): the side is free for somebody else.
  // (Up mid-game, the side is kept: Leave resigns.) Checked now and then rather than on the moment of getting up, so a
  // reload (which clears where I was) or a walk off before the chair was reached frees it too.
  useEffect(() => {
    if (mini) return;
    let lastAsk = 0;
    const iv = window.setInterval(() => {
      const s = lodge(), uid = myId();
      if (!s || !uid || !here()) return;
      const side = s.table.sides.indexOf(uid);
      const g = s.table.game;
      if (side < 0 || (g && !g.over)) return;
      const p = useStore.getState().presence[uid];
      const goal = p?.place === 'here' ? p.at?.seat ?? '' : '';
      if (goal === `b${MORRIS.seats[side]}`) return;                 // (in the chair, or on my way to it)
      if (performance.now() - lastAsk < 3000) return;
      lastAsk = performance.now();
      send({ t: 'fit', id: ID, op: 'leave' });
    }, 1000);
    return () => window.clearInterval(iv);
  }, [mini]);
  // up from the piano: free it for somebody else
  const atPiano = seatN === PIANO_SEAT;
  const wasAtPiano = useRef(false);
  useEffect(() => {
    if (mini) return;
    if (wasAtPiano.current && !atPiano && st?.pianist === me?.id) send({ t: 'fit', id: ID, op: 'unpiano' });
    wasAtPiano.current = atPiano;
  }, [mini, atPiano, st?.pianist, me?.id]);

  // a panel: shut by Esc or a click outside it
  useEffect(() => {
    if (!panel) return;
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); setPanel(''); } };
    const down = (e: PointerEvent) => { const el = e.target as HTMLElement | null; if (!el?.closest?.('.lodge-panel, .lodge-panelhot, .lodge-full')) setPanel(''); };
    window.addEventListener('keydown', key, true); window.addEventListener('pointerdown', down, true);
    return () => { window.removeEventListener('keydown', key, true); window.removeEventListener('pointerdown', down, true); };
  }, [panel]);

  if (!st) return null;
  const t = now();
  const pn = performance.now();
  const W = layout.w, H = layout.h;
  const name = (id: string | null, fb = 'Somebody') => (id ? users[id]?.name ?? fb : fb);

  // the fire: its size from the wood on it, flaring when a log goes on
  const fuel = fuelAt(st.fire, t);
  const flaring = t - st.fire.flare < FLARE_MS;
  const row = flaring ? 0 : fuel > 0.66 ? 1 : fuel > 0.38 ? 2 : 3;
  const [fx, fy] = T.fire as number[];
  const glow = 0.45 + 0.4 * fuel + (flaring ? 0.25 : 0);

  // the night: deep outside, gentle within; holes round the lamps (and the fire, by how big it is)
  const hole = (x: number, y: number, rx: number, ry: number, inner = 0) => `radial-gradient(${rx}px ${ry}px at ${x}px ${y}px, rgba(0,0,0,${inner}) 0%, rgba(0,0,0,${0.35 + inner * 0.5}) 45%, #000 100%)`;
  const holes = [...layout.lights.map((l) => hole(l.x, l.y, l.rx * 1.15, l.ry * 1.15, 0.2)), hole(fx, fy, 150 * (0.7 + fuel * 0.4), 100 * (0.7 + fuel * 0.4), 0)].join(', ');
  const holesOut = layout.lights.filter((l) => l.y > FRONT_Y - 40).map((l) => hole(l.x, l.y - FRONT_Y, l.rx * 1.2, l.ry * 1.2, 0.15)).join(', ');

  // the moose: his eyes on whoever is nearest
  const moose = T.moose as { eyes: number[][] };
  let look = { x: 0, y: 1 };
  {
    let best = 1e9;
    const mx = (moose.eyes[0][0] + moose.eyes[1][0]) / 2, my = moose.eyes[0][1];
    for (const [id, q] of drawn) {
      if (presence[id]?.floor !== ID) continue;
      const d = Math.hypot(q.x - mx, q.y - 30 - my);
      if (d < best) { best = d; const dx = q.x - mx, dy = q.y - 30 - my, k = Math.hypot(dx, dy) || 1; look = { x: dx / k, y: dy / k }; }
    }
  }

  // Bernie, asleep: breathing slowly, snoring
  const dog = T.dog as { at: number[] };
  const zzz = Math.floor(pn / 2600) % 3;

  // the morris table
  const g = tbl?.game ?? null;
  const shelf = T.shelf as { box: number[]; plate: number[] };
  const leader = st.top[0];
  const clickLogs = (e: ReactMouseEvent) => {
    e.stopPropagation();
    const f = (T.logs as { foot: number[] }).foot;
    walkTo(f[0], f[1]);
    when(near(f, 26), () => send({ t: 'fit', id: ID, op: 'log' }));
  };
  const morrisSays = g && !g.over ? `Nine men's morris: ${name(tbl!.sides[0], tbl!.names[0])} (birch) against ${name(tbl!.sides[1], tbl!.names[1])} (walnut). Click to watch.`
    : "The game table: nine men's morris. Click to play or watch.";
  const tossFrom = (T.logs as { from_: number[] }).from_;
  const [cx, cy, rx, ry] = TUB.c;
  const outH = H - FRONT_Y;

  return (
    <>
      {/* the fire, and sparks going up when it flares */}
      <i className="lodge-fire" style={{ left: fx - FW / 2, top: fy - FH + 1, width: FW, height: FH, zIndex: fy, backgroundSize: `${FW * 4}px ${FH * 4}px`, backgroundPositionY: -row * FH, '--to': `${-FW * 4}px` } as CSSProperties} />
      {flaring && Array.from({ length: 10 }, (_, j) => <i key={`sp${j}`} className="lodge-spark" style={{ left: fx - 10 + (hash(j + Math.floor(st.fire.flare)) % 20), top: fy - 20, zIndex: fy + 1, animationDelay: `${(j % 5) * 0.18}s`, '--sx': `${(hash(j * 3) % 9) - 4}px` } as CSSProperties} />)}
      {/* a log thrown from the basket */}
      {tosses.filter((x) => pn - x.at < 700).map((x) => (
        <i key={x.key} className="lodge-toss" style={{ left: tossFrom[0] - TW / 2, top: tossFrom[1] - TH / 2, width: TW, height: TH, zIndex: 3300, '--dx': `${fx - tossFrom[0]}px`, '--dy': `${fy - 10 - tossFrom[1]}px` } as CSSProperties}><i style={{ backgroundSize: `${TW}px ${TH}px` }} /></i>
      ))}
      {/* the window: skiers, the chairlift, falling snow, and the hour's light on the mountain */}
      <WindowView t={t} night={night} fall={fall} />
      {/* the moose's eyes */}
      {moose.eyes.map(([ex, ey], j) => <i key={`e${j}`} className="lodge-pupil" style={{ left: ex - 0.75 + look.x * 0.9, top: ey - 1.2 + Math.max(-0.3, look.y * 0.6), zIndex: 40 }} />)}
      {/* Bernie asleep on the rug (drawn as the house's own pets are), and his snores */}
      <i className="lodge-dog" style={{ left: dog.at[0], top: dog.at[1], width: DW, height: DH, zIndex: dog.at[1] + 21, backgroundSize: `${DW * DF}px ${DH}px`, '--to': `${-DW * DF}px` } as CSSProperties} />
      <b className="lodge-zzz" style={{ left: dog.at[0] + 6, top: dog.at[1] + 8 - zzz * 2, zIndex: 3000, opacity: 0.5 + zzz * 0.2 }}>{'z'.repeat(zzz + 1)}</b>
      {/* the cocoa urn's steam, the candles */}
      {[0, 1].map((j) => <i key={`u${j}`} className="lodge-wisp" style={{ left: T.urnSteam[0] - 1, top: T.urnSteam[1], zIndex: 2988, animationDelay: `${-j * 1.1}s` }} />)}
      {[[T.mantel[0] + 16, T.mantel[1] - 12], [138 - 18, T.mantel[1] - 12], T.jar].map(([x, y], j) => <i key={`c${j}`} className="lodge-flame" style={{ left: x - 0.5, top: y, zIndex: 2983, animationDelay: `${-j * 0.17}s` }} />)}
      {/* the morris pieces on the table, small */}
      {g && <MiniBoard m={g} r={MORRIS.board} z={MORRIS.table[1] + MORRIS.table[3] - 3} />}
      {/* the leader's name on the shelf's plate */}
      <b className="lodge-plate" style={{ ...box(shelf.plate), zIndex: 30 }}>{leader ? `${leader.name.slice(0, 9).toUpperCase()} ${leader.w}` : 'MORRIS'}</b>
      {/* the hot tub: rings round whoever is in it, steam over it */}
      {[...drawn.entries()].map(([id, q]) => (presence[id]?.floor === ID && inTub(q.x, q.y) ? <i key={`r${id}`} className="lodge-ring" style={{ left: q.x - 9, top: q.y - 9, zIndex: Math.round(q.y) + 1 }} /> : null))}
      <i className="lodge-haze" style={{ left: cx - rx * 1.1, top: cy - ry * 2.2, width: rx * 2.2, height: ry * 3, zIndex: 2984, opacity: 0.55 + 0.2 * night }} />
      {Array.from({ length: 9 }, (_, j) => { const h = hash(j + 50); return <i key={`st${j}`} className="lodge-steam" style={{ left: cx - rx * 0.8 + (h % (rx * 1.6)) - 8, top: cy - 6 - ((h >>> 5) % 10), zIndex: 2985, animationDuration: `${4 + (h % 30) / 10}s`, animationDelay: `${-((h >>> 7) % 50) / 10}s` }} />; })}
      {[0, 1, 2, 3].map((j) => <i key={`bb${j}`} className="lodge-bubble" style={{ left: cx - 14 + j * 9, top: cy - 2 + (j % 2) * 4, zIndex: cy, animationDelay: `${-j * 0.6}s` }} />)}
      {/* notes off the piano */}
      {notesSeen.filter((n) => pn - n.at < 1800).map((n) => <b key={n.key} className="lodge-note" style={{ left: T.piano.box[0] + 6 + (n.k / KEYS) * 30, top: T.piano.box[1] + 4, zIndex: 3400 }}>{n.k % 3 ? '♪' : '♫'}</b>)}
      {/* snow falling outside, and the night */}
      <div className="lodge-outside" style={{ left: 0, top: FRONT_Y, width: W, height: outH, zIndex: 2987 }}>
        <i className="out-snow" style={{ opacity: fall === 'heavy' ? 0.95 : 0.55 }} />
      </div>
      <i className="lodge-dusk" style={{ left: 0, top: 0, width: W, height: FRONT_Y, opacity: dusk * 0.62, zIndex: 2980, maskImage: holes, WebkitMaskImage: holes } as CSSProperties} />
      <i className="lodge-dusk out" style={{ left: 0, top: FRONT_Y, width: W, height: outH, opacity: Math.min(0.7, dusk), zIndex: 2980, maskImage: holesOut, WebkitMaskImage: holesOut } as CSSProperties} />
      {/* the fire's glow, breathing over the room */}
      <i className={`lodge-glow${flaring ? ' flare' : ''}`} style={{ left: fx - 150, top: fy - 70, width: 300, height: 200, zIndex: 2981, opacity: Math.min(1, glow * (0.55 + night * 0.5)) }} />
      {night > 0.3 && (T.porchLamps as number[][]).concat(T.pendants as number[][], T.lamps as number[][]).map(([x, y], j) => <i key={`g${j}`} className="lodge-lampglow" style={{ left: x - 14, top: y - 10, zIndex: 2982, opacity: Math.min(0.9, night) }} />)}
      {/* what can be clicked */}
      {!mini && <>
        <i className="lodge-hot" title="The log basket: throw a log on the fire" style={{ ...box((T.logs as { box: number[] }).box), zIndex: 2991 }} onClick={clickLogs} />
        <i className="lodge-hot lodge-panelhot" title={morrisSays} style={{ ...box(MORRIS.table), zIndex: 2990 }} onClick={(e) => { e.stopPropagation(); setPanel((p) => (p === 'morris' ? '' : 'morris')); }} />
        <i className="lodge-hot lodge-panelhot" title="The trophy shelf: nine men's morris, the standings" style={{ ...box(shelf.box), zIndex: 2991 }} onClick={(e) => { e.stopPropagation(); setPanel((p) => (p === 'shelf' ? '' : 'shelf')); }} />
        {st.pianist && (
          <i className={`lodge-hush${pianoQuiet ? ' off' : ''}`} title={pianoQuiet ? 'The piano is hushed on this page: click to hear it' : 'Hush the piano on this page'}
            style={{ left: T.piano.box[0] + T.piano.box[2] - 2, top: T.piano.box[1] - 8, zIndex: 2992 }} onClick={(e) => { e.stopPropagation(); setPianoQuiet(!pianoQuiet); bump(); }}>{pianoQuiet ? '🔇' : '🔈'}</i>
        )}
      </>}
      {!mini && panel === 'morris' && <MorrisView st={st} me={me?.id ?? ''} seated={seated} onClose={() => setPanel('')} />}
      {!mini && panel === 'shelf' && (
        <div className="lodge-panel" style={{ zIndex: 3800 }} onClick={(e) => { e.stopPropagation(); setPanel(''); }} title="Click (or Esc) to shut">
          <h4>Nine men's morris</h4>
          {st.top.length ? <ol>{st.top.map((r, k) => <li key={r.uid} className={r.uid === me?.id ? 'me' : ''}><em>{k + 1}</em><span>{name(r.uid, r.name)}</span><b>{r.w}-{r.l}{r.d ? `-${r.d}` : ''}</b></li>)}</ol>
            : <p className="none">Nobody has played a game yet.</p>}
          <p className="tip">Wins, losses{st.top.some((r) => r.d) ? ' and draws' : ''}. The game is at the table by the window.</p>
        </div>
      )}
      {!mini && atPiano && <PianoView playing={st.pianist} me={me?.id ?? ''} />}
    </>
  );
}

/** The view out of the windows, over the mountain in the picture: drawn in vectors, cut to the glass. */
function WindowView({ t, night, fall }: { t: number; night: number; fall: string }) {
  const sec = t / 1000;
  const [lx0, ly0] = LIFT[0], [lx1, ly1] = LIFT[1];
  const hr = new Date(t).getHours();
  const evening = hr >= 12;
  const dawnDusk = Math.max(0, 1 - Math.abs(night - 0.45) * 2.6);
  const skiers = night > 0.85 ? SKIERS.slice(0, 4) : SKIERS;
  const flakes = fall === 'heavy' ? 26 : 12;
  return (
    <svg className="lodge-view" style={{ left: VX0, top: VY0, width: VX1 - VX0, height: VY1 - VY0, zIndex: 3 }} viewBox={`${VX0} ${VY0} ${VX1 - VX0} ${VY1 - VY0}`}>
      <defs>
        <clipPath id="lodge-glass">{GLASS.map(([x, y, w, h], j) => <rect key={j} x={x} y={y} width={w} height={h} />)}</clipPath>
      </defs>
      <g clipPath="url(#lodge-glass)">
        {/* dawn or dusk: a rose or amber wash */}
        {dawnDusk > 0.02 && <rect x={VX0} y={VY0} width={VX1 - VX0} height={VY1 - VY0} fill={evening ? '#ff8a4a' : '#ff9ab8'} opacity={dawnDusk * 0.32} style={{ mixBlendMode: 'multiply' }} />}
        {/* the night over the mountain, and stars */}
        {night > 0.02 && <rect x={VX0} y={VY0} width={VX1 - VX0} height={VY1 - VY0} fill="#0a1430" opacity={Math.min(0.86, night * 0.92)} />}
        {night > 0.4 && STARS.map((s, j) => <rect key={`s${j}`} x={s.x} y={s.y} width={0.8} height={0.8} fill="#fff" opacity={(night - 0.4) * 1.6 * (0.5 + 0.5 * Math.sin(sec * 1.3 + s.tw))} />)}
        {/* the runs, floodlit after dark */}
        {night > 0.35 && RUNS.map(([x0, y0, x1, y1], j) => {
          const pts = Array.from({ length: 9 }, (_, i) => { const u = i / 8; return `${x0 + (x1 - x0) * u + 2.5 * Math.sin(u * 5 + x0)},${y0 + (y1 - y0) * u}`; }).join(' ');
          return <polyline key={`fl${j}`} points={pts} fill="none" stroke="#f4f0dc" strokeWidth={3.2} strokeLinecap="round" opacity={Math.min(0.85, (night - 0.35) * 1.8)} />;
        })}
        {night > 0.35 && RUNS.flatMap(([x0, y0, x1, y1], j) => [0.15, 0.5, 0.85].map((u) => <circle key={`fp${j}${u}`} cx={x0 + (x1 - x0) * u + 4} cy={y0 + (y1 - y0) * u} r={0.7} fill="#fff8d0" opacity={Math.min(1, (night - 0.35) * 2)} />))}
        {/* the chairlift: chairs going up the near cable, coming down the far one */}
        {Array.from({ length: 7 }, (_, j) => {
          const u = ((sec / 40 + j / 7) % 1);
          const x = lx0 + (lx1 - lx0) * u, y = ly0 + (ly1 - ly0) * u;
          const xd = lx1 + 4 + (lx0 - lx1) * u, yd = ly1 + (ly0 - ly1) * u;
          return (
            <g key={`ch${j}`}>
              <line x1={x} y1={y} x2={x} y2={y + 3} stroke="#2a2e38" strokeWidth={0.5} />
              <rect x={x - 1.5} y={y + 3} width={3} height={1.2} fill="#3a4a6a" />
              {j % 2 === 0 && <rect x={x - 1} y={y + 1.8} width={1} height={1.4} fill={SKIERS[j].col} />}
              <line x1={xd} y1={yd} x2={xd} y2={yd + 3} stroke="#2a2e38" strokeWidth={0.5} />
              <rect x={xd - 1.5} y={yd + 3} width={3} height={1.2} fill="#3a4a6a" />
            </g>
          );
        })}
        {/* skiers coming down the runs, carving */}
        {skiers.map((s, j) => {
          const u = ((sec / s.period + s.off / 100) % 1);
          const r = RUNS[s.run];
          const p = runAt(r, u, s.wig);
          const lean = Math.cos(u * 40 * s.wig);
          return (
            <g key={`sk${j}`} opacity={u > 0.94 ? (1 - u) * 16 : 1}>
              <line x1={p.x - 1.4} y1={p.y + 1.5 + lean * 0.4} x2={p.x + 1.4} y2={p.y + 1.5 - lean * 0.4} stroke="#2a2a32" strokeWidth={0.45} />
              <rect x={p.x - 0.5} y={p.y - 0.6} width={1} height={1.8} fill={s.col} />
              <rect x={p.x - 0.4} y={p.y - 1.4} width={0.8} height={0.8} fill="#f0c8a0" />
            </g>
          );
        })}
        {/* snow falling past the glass */}
        {Array.from({ length: flakes }, (_, j) => {
          const h = hash(j + 300), sp = 14 + (h % 10);
          const y = VY0 + ((sec * sp + (h >>> 4) % 80) % (VY1 - VY0 + 4)) - 2;
          const x = VX0 + ((h >>> 9) % (VX1 - VX0)) + Math.sin(sec * 1.4 + j) * 2;
          return <circle key={`f${j}`} cx={x} cy={y} r={0.55 + (h % 3) * 0.15} fill="#fff" opacity={0.85} />;
        })}
      </g>
    </svg>
  );
}

/** The pieces on the table's board, small, for anybody passing. */
function MiniBoard({ m, r, z }: { m: Morris; r: number[]; z: number }) {
  const [x0, y0, w, h] = r;
  const px = (p: number) => x0 + 2 + (POINTS[p][0] / 6) * (w - 4);
  const py = (p: number) => y0 + 1.5 + (POINTS[p][1] / 6) * (h - 3);
  return (
    <svg className="lodge-mini" style={{ left: x0, top: y0, width: w, height: h, zIndex: z }} viewBox={`${x0} ${y0} ${w} ${h}`}>
      {m.board.map((v, p) => (v < 0 ? null : <ellipse key={p} cx={px(p)} cy={py(p)} rx={1.25} ry={0.95} fill={v ? '#3a2214' : '#f2e2c0'} stroke={v ? '#140a04' : '#8a6a40'} strokeWidth={0.3} />))}
    </svg>
  );
}

/** Nine men's morris, large: the board, whose turn, the pieces each has in hand and has lost, and the buttons. */
function MorrisView({ st, me, seated, onClose }: { st: Lodge; me: string; seated: boolean[]; onClose: () => void }) {
  const tb = st.table, g = tb.game;
  const side = tb.sides.indexOf(me);
  const [sel, setSel] = useState(-1);
  const [, frame] = useState(0);
  useEffect(() => { setSel(-1); }, [g?.moves, g?.take, g?.turn]);
  useEffect(() => { const iv = window.setInterval(() => frame((n) => n + 1), 1000); return () => window.clearInterval(iv); }, []);
  const users = useStore.getState().users;
  const who = (s: number) => (tb.sides[s] ? users[tb.sides[s]!]?.name ?? tb.names[s] : '');
  const myTurn = !!g && !g.over && side >= 0 && g.turn === side;
  const ph = g && side >= 0 ? phase(g, side) : 'place';
  const take = myTurn && g!.take ? takeable(g!, side) : [];
  const goes = myTurn && !g!.take ? (ph === 'place' ? targets(g!, side, -1) : sel >= 0 ? targets(g!, side, sel) : []) : [];
  const S = 18, O = 10;                         // a step of the grid, and the margin round it
  const X = (p: number) => O + POINTS[p][0] * S, Y = (p: number) => O + POINTS[p][1] * S;
  const click = (p: number) => {
    if (!g || !myTurn) return;
    if (g.take) { if (take.includes(p)) send({ t: 'fit', id: ID, op: 'move', take: p }); return; }
    if (ph === 'place') { if (g.board[p] < 0) send({ t: 'fit', id: ID, op: 'move', from: -1, to: p }); return; }
    if (g.board[p] === side) { setSel(sel === p ? -1 : p); return; }
    if (sel >= 0 && goes.includes(p)) { send({ t: 'fit', id: ID, op: 'move', from: sel, to: p }); setSel(-1); }
  };
  const sit = (s: number) => {
    const n = MORRIS.seats[s];
    if (mySeat() === n || (seated[n] && mySeat() !== n)) {
      // somebody is in the chair: the side may still be free to take (its player away)
      send({ t: 'fit', id: ID, op: 'join', side: s });
      return;
    }
    sitAt(n);
  };
  const away = (s: number) => !!tb.sides[s] && useStore.getState().presence[tb.sides[s]!]?.floor !== ID;
  let say = '';
  if (!g) say = tb.sides[0] || tb.sides[1] ? 'Waiting for a second player to sit down.' : 'Sit at a side to play. Birch lays first.';
  else if (g.over && voided(g)) say = 'Given up before the men were all laid: no result.';
  else if (g.over) say = g.over.winner < 0 ? 'A draw: fifty moves and no mill.' : `${who(g.over.winner) || SIDES[g.over.winner as 0 | 1]} wins${g.over.why === 'resign' ? ' (the other resigned)' : g.over.why === 'stuck' ? ': no move left to make' : ''}.`;
  else if (myTurn) say = g.take ? 'A mill! Take one of theirs (not one in a mill, unless they all are).' : ph === 'place' ? `Lay a piece on any empty point (${g.hand[side]} in hand).` : ph === 'fly' ? 'Three left: pick a piece, then jump it to any empty point.' : 'Pick one of your pieces, then move it along a line to the next point.';
  else if (side >= 0) say = `${who(g.turn) || SIDES[g.turn]} to ${g.take ? 'take a piece' : 'move'}.`;
  else say = `${who(g.turn) || SIDES[g.turn]} (${SIDES[g.turn].toLowerCase()}) to ${g.take ? 'take a piece' : 'move'}.`;
  // ── drawn as pixel art in the room's place: the board inlaid in the table, each player as themselves at their side ──
  const cv = useRef<HTMLCanvasElement>(null);
  const view = useRef<{ k: number; ox: number; oy: number } | null>(null);
  const hotAt = (p: number) => take.includes(p) || goes.includes(p) || (myTurn && !g!.take && ph !== 'place' && g!.board[p] === side);
  const pointAt = (e: ReactPointerEvent | ReactMouseEvent) => {
    const c = cv.current, v = view.current;
    if (!c || !v) return -1;
    const r = c.getBoundingClientRect(), dpr = window.devicePixelRatio || 1;
    const x = ((e.clientX - r.left) * dpr - v.ox) / v.k, y = ((e.clientY - r.top) * dpr - v.oy) / v.k;
    let best = -1, bd = MV.S * 0.45;
    POINTS.forEach((_, p) => { const d = Math.hypot(x - MV.X(p), y - MV.Y(p)); if (d < bd) { bd = d; best = p; } });
    return best;
  };
  const opts = { sel, take, goes, side, away: [away(0), away(1)] };
  const optsRef = useRef(opts);
  optsRef.current = opts;
  const gRef = useRef(g);
  gRef.current = g;
  useEffect(() => {
    let raf = 0;
    const loop = () => {
      raf = requestAnimationFrame(loop);
      const c = cv.current;
      if (c) view.current = paintMorris(c, gRef.current, tb.sides, tb.names, optsRef.current);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [tb]);
  return createPortal(
    <div className="gr-overlay lodge-full" onClick={(e) => e.stopPropagation()} onPointerDown={(e) => e.stopPropagation()}>
      <div className="gr-box">
        <header className="gr-tabs">
          <b className="mg-title">Nine men's morris</b><span />
          {[0, 1].map((s) => side < 0 && (!tb.sides[s] || away(s)) && <button key={s} type="button" onClick={() => sit(s)}>{tb.sides[s] ? `Take over ${SIDES[s].toLowerCase()}` : `Sit at ${SIDES[s].toLowerCase()}`}</button>)}
          {side >= 0 && g && !g.over && <button type="button" onClick={() => send({ t: 'fit', id: ID, op: 'resign' })}>Resign</button>}
          {side >= 0 && g && !g.over && away(1 - side) && now() - tb.seen[1 - side] >= AWAY_MS && (
            <button type="button" title="They have been gone a while: clear the board, with no result" onClick={() => send({ t: 'fit', id: ID, op: 'close' })}>Clear the board</button>
          )}
          {side >= 0 && g?.over && tb.sides[0] && tb.sides[1] && <button type="button" className="primary" onClick={() => send({ t: 'fit', id: ID, op: 'again' })}>Play again</button>}
          {side >= 0 && <button type="button" onClick={() => { send({ t: 'fit', id: ID, op: 'leave' }); onClose(); }} title={g && !g.over && g.moves ? 'Leaving resigns the game' : 'Give up your seat'}>{g && !g.over && g.moves ? 'Leave (resigns)' : 'Leave the table'}</button>}
          <button type="button" onClick={onClose} title="Back to the lodge (Esc)">Back (Esc)</button>
        </header>
        <div className="gr-fill lodge-fill">
          <canvas ref={cv} className="lodge-canvas"
            onPointerMove={(e) => { const p = pointAt(e); e.currentTarget.style.cursor = p >= 0 && hotAt(p) ? 'pointer' : 'default'; }}
            onClick={(e) => { const p = pointAt(e); if (p >= 0) click(p); }} />
        </div>
        <p className="lodge-foot">{say}</p>
      </div>
    </div>,
    document.querySelector('.main-view') ?? document.body,
  );
}

/** The morris picture: MV.W x MV.H dots, the board in the middle, a side's player to each side of it. */
const MV = (() => {
  const W = 204, H = 140, S = 17, BX = Math.round((W - S * 6) / 2), BY = Math.round((H - S * 6) / 2);
  return { W, H, S, BX, BY, X: (p: number) => BX + POINTS[p][0] * S, Y: (p: number) => BY + POINTS[p][1] * S };
})();
const MANS = [{ m: mat('#f0dcb0', 0.28, '#5a3e20'), dot: hex('#c8a870') }, { m: mat('#5a3018', 0.3, '#140802'), dot: hex('#8a5432') }];
let mvPix: Pix | null = null;
/** A man: a turned wooden disc, lit from the top left, a groove round it, its shadow on the board. */
function man(p: Pix, x: number, y: number, s: number, r = 6) {
  p.oval(x + 1, y + 2, r, r - 1, hex('#000000', 90));
  p.ball(x, y, r, r, MANS[s].m);
  if (r >= 5) p.ring(x, y, r - 2.2, r - 2.2, 1, { ...MANS[s].m, hi: MANS[s].dot, base: MANS[s].dot, lo: MANS[s].dot });
  p.px(x - Math.round(r / 2), y - Math.round(r / 2), tintC(MANS[s].m.base, 0.5));
}
const sideX = (s: number) => (s === 0 ? Math.round((MV.BX - 11) / 2) : MV.W - Math.round((MV.BX - 11) / 2));
function paintMorris(cv: HTMLCanvasElement, g: Morris | null, sides: (string | null)[], names: string[],
  o: { sel: number; take: number[]; goes: number[]; side: number; away: boolean[] }): { k: number; ox: number; oy: number } | null {
  const rc = cv.getBoundingClientRect();
  if (!rc.width || !rc.height) return null;
  const dpr = window.devicePixelRatio || 1, w = Math.round(rc.width * dpr), h = Math.round(rc.height * dpr);
  if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
  const k = Math.max(1, Math.floor(Math.min(w / MV.W, h / MV.H)));
  if (!mvPix) mvPix = new Pix(MV.W, MV.H);
  const p = mvPix, t = performance.now();
  // the table top, planks of dark oak; the board a lighter maple slab set on it
  for (let y = 0; y < MV.H; y++) for (let x = 0; x < MV.W; x++) {
    const plank = Math.floor(y / 19), n = hsh(Math.floor(x / 3), y, plank);
    let c = (y % 19) === 0 ? hex('#1e1008') : plank & 1 ? hex('#4a2a16') : hex('#52301a');
    if (n < 0.18) c = shadeC(c, 0.12); else if (n > 0.9) c = tintC(c, 0.06);
    p.px(x, y, c);
  }
  const B0x = MV.BX - 11, B0y = MV.BY - 11, B1x = MV.BX + MV.S * 6 + 11, B1y = MV.BY + MV.S * 6 + 11;
  p.rect(B0x + 3, B0y + 4, B1x + 3, B1y + 4, hex('#000000', 110));
  p.box(B0x, B0y, B1x, B1y, mat('#c8945a', 0.22, '#3a1e0a'), { tex: 0.1, seed: 4 });
  p.box(B0x + 4, B0y + 4, B1x - 4, B1y - 4, mat('#d8a868', 0.15, '#7a4e28'), { tex: 0.08, seed: 9 });
  // the inlaid lines: dark walnut strips with a lit edge; the points brass studs
  const ink = hex('#3a1e0c'), inkHi = hex('#e8c088');
  for (const [a, b, c] of MILLS) for (const [u, v] of [[a, b], [b, c]]) {
    const x0 = MV.X(u), y0 = MV.Y(u), x1 = MV.X(v), y1 = MV.Y(v);
    if (y0 === y1) { p.rect(Math.min(x0, x1), y0 - 1, Math.max(x0, x1), y0, ink); p.rect(Math.min(x0, x1), y0 + 1, Math.max(x0, x1), y0 + 1, inkHi); }
    else { p.rect(x0 - 1, Math.min(y0, y1), x0, Math.max(y0, y1), ink); p.rect(x0 + 1, Math.min(y0, y1), x0 + 1, Math.max(y0, y1), inkHi); }
  }
  POINTS.forEach((_, q) => { p.ball(MV.X(q), MV.Y(q), 2.5, 2.5, mat('#e8c040', 0.35, '#5a3a08')); });
  // the last move's trail, and where the piece just taken stood
  const last = g?.last;
  if (last && last.from >= 0) {
    const ax = MV.X(last.from), ay = MV.Y(last.from), bx = MV.X(last.to), by = MV.Y(last.to);
    const n = Math.max(1, Math.round(Math.hypot(bx - ax, by - ay) / 4));
    for (let i = 1; i < n; i++) { const u = i / n; p.rect(ax + (bx - ax) * u, ay + (by - ay) * u, ax + (bx - ax) * u + 1, ay + (by - ay) * u + 1, hex('#fff0b0', 200)); }
  }
  if (last && last.took >= 0 && g && g.board[last.took] < 0) for (let a = 0; a < 16; a += 2) { const r = (a / 16) * Math.PI * 2; p.px(MV.X(last.took) + Math.cos(r) * 6, MV.Y(last.took) + Math.sin(r) * 6, hex('#ff5a4a')); }
  // the men
  POINTS.forEach((_, q) => {
    const v = g?.board[q] ?? -1;
    const x = MV.X(q), y = MV.Y(q);
    if (v >= 0) {
      const lift = q === o.sel ? 2 : 0;
      man(p, x, y - lift, v);
      if (q === o.sel) p.ring(x, y - lift, 8, 8, 1.4, mat('#fff0a0', 0.2));
      if (o.take.includes(q) && Math.floor(t / 300) & 1) p.ring(x, y, 8, 8, 1.4, mat('#ff5a4a', 0.2));
      if (last && last.to === q && q !== o.sel) p.ring(x, y, 8, 8, 1, mat('#f2c878', 0.1));
    }
    if (o.goes.includes(q)) p.ball(x, y, 3, 3, mat('#fff0a0', 0.3, '#8a6a20'));
  });
  // the players, as themselves, each at their own side: their figure, the men still in hand stacked in front of them,
  // the ones they have lost laid aside
  for (const s of [0, 1]) {
    const uid = sides[s], cx = sideX(s);
    if (g && !g.over && g.turn === s) p.box(cx - 17, 4, cx + 17, MV.H - 6, mat('#3a2010', 0.15, '#f2c878'));
    const f = uid ? frameOf(uid, 'idle', 0) : null;
    if (f) blitFrame(p, f, cx - 24, -14, 1, o.away[s] ? 0.45 : 0);
    else if (!uid) p.ball(cx, 30, 9, 9, mat('#2a1a10', 0.1, '#1a0e06'));
    const hand = g ? g.hand[s] : 9, lost = g ? g.lost[s] : 0;
    for (let i = 0; i < hand; i++) man(p, cx - 9 + (i % 3) * 9, 74 + Math.floor(i / 3) * 9, s, 4);
    for (let i = 0; i < lost; i++) { const x = cx - 12 + (i % 5) * 6, y = 110 + Math.floor(i / 5) * 5; p.oval(x, y + 1, 3, 1, hex('#000000', 100)); p.box(x - 3, y - 1, x + 3, y, MANS[s].m); }
  }
  p.flush();
  const g2 = cv.getContext('2d');
  if (!g2) return null;
  g2.setTransform(1, 0, 0, 1, 0, 0);
  g2.imageSmoothingEnabled = false;
  const ox = Math.round((w - MV.W * k) / 2), oy = Math.round((h - MV.H * k) / 2);
  g2.fillStyle = '#140a04'; g2.fillRect(0, 0, w, h);
  g2.drawImage(p.cv, 0, 0, MV.W, MV.H, ox, oy, MV.W * k, MV.H * k);
  const v = { g: g2, k, ox, oy };
  const users = useStore.getState().users;
  const nameOf = (s: number) => { const uid = sides[s]; return uid ? (users[uid]?.name ?? names[s] ?? '').trim().split(/\s+/)[0] : ''; };
  for (const s of [0, 1]) {
    const cx = sideX(s), nm = nameOf(s);
    sayPx(v, nm || 'empty chair', cx, 53, 6, nm ? '#fff2d8' : '#a08060', 'center');
    sayPx(v, `${SIDES[s].toUpperCase()}${o.away[s] && g && !g.over ? ' · AWAY' : ''}`, cx, 59, 4, s ? '#d8a070' : '#f4e0b0', 'center');
    if (g) sayPx(v, `${g.hand[s]} in hand`, cx, 65, 4, '#d8c4a4', 'center');
    if (g && g.lost[s]) sayPx(v, `${g.lost[s]} lost`, cx, 102, 4, '#d8c4a4', 'center');
  }
  if (g?.over) sayPx(v, voided(g) ? 'NO RESULT' : g.over.winner < 0 ? 'A DRAW' : `${(nameOf(g.over.winner) || SIDES[g.over.winner as 0 | 1]).toUpperCase()} WINS`, MV.W / 2, MV.H / 2, 13, '#ffe070', 'center');
  return { k, ox, oy };
}

/** The piano, for whoever sits at it: two octaves and a top C, played with the mouse or the keyboard. */
const LOWER = ['z', 's', 'x', 'd', 'c', 'v', 'g', 'b', 'h', 'n', 'j', 'm', ',', 'l', '.', ';', '/'];
const UPPER = ['q', '2', 'w', '3', 'e', 'r', '5', 't', '6', 'y', '7', 'u', 'i'];
const KEYMAP = new Map<string, number>([...LOWER.map((c, k) => [c, k] as [string, number]), ...UPPER.map((c, k) => [c, k + 12] as [string, number])]);
let batch: [number, number][] = [];
let batchAt = 0;
let batchTimer = 0;
function playKey(k: number) {
  pianoNote(k);
  const t = performance.now();
  if (!batch.length) {
    batchAt = t;
    batchTimer = window.setTimeout(flush, BATCH_MS);
  }
  batch.push([k, Math.round(t - batchAt)]);
  if (batch.length >= BATCH_MAX) flush();
}
function flush() {
  window.clearTimeout(batchTimer);
  if (!batch.length) return;
  send({ t: 'fit', id: ID, op: 'notes', ks: batch });
  batch = [];
}
function PianoView({ playing, me }: { playing: string | null; me: string }) {
  const [down, setDown] = useState<Set<number>>(new Set());
  const other = playing && playing !== me ? playing : null;
  useEffect(() => {
    const kd = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement | null)?.closest?.('input, textarea, select, [contenteditable]') || e.ctrlKey || e.metaKey || e.altKey) return;
      const k = KEYMAP.get(e.key.toLowerCase());
      if (k === undefined) return;
      e.preventDefault(); e.stopPropagation();
      if (e.repeat) return;
      playKey(k);
      setDown((s) => new Set(s).add(k));
    };
    const ku = (e: KeyboardEvent) => {
      const k = KEYMAP.get(e.key.toLowerCase());
      if (k === undefined) return;
      setDown((s) => { const n = new Set(s); n.delete(k); return n; });
    };
    window.addEventListener('keydown', kd, true); window.addEventListener('keyup', ku, true);
    return () => { window.removeEventListener('keydown', kd, true); window.removeEventListener('keyup', ku, true); flush(); };
  }, []);
  const whites = Array.from({ length: KEYS }, (_, k) => k).filter((k) => !isBlack(k));
  const WW = 12, WH = 52, BW_ = 7.4, BH = 32;
  const xOf = (k: number) => whites.indexOf(k) * WW;
  const label = (k: number) => (k >= 12 ? UPPER[k - 12] : LOWER[k])?.toUpperCase() ?? '';
  const press = (k: number) => (e: ReactPointerEvent) => { e.stopPropagation(); e.preventDefault(); playKey(k); setDown((s) => new Set(s).add(k)); window.setTimeout(() => setDown((s) => { const n = new Set(s); n.delete(k); return n; }), 160); };
  return (
    <div className="lodge-piano" style={{ zIndex: 3800 }} onClick={(e) => e.stopPropagation()}>
      <header><b>The piano</b><span>{other ? `${useStore.getState().users[other]?.name ?? 'Somebody'} is playing` : 'Click the keys, or play on the keyboard (Z row and Q row)'}</span></header>
      <svg viewBox={`-2 -2 ${whites.length * WW + 4} ${WH + 4}`} className="lp-keys">
        <rect x={-2} y={-2} width={whites.length * WW + 4} height={WH + 4} rx={2} className="lp-case" />
        {whites.map((k) => (
          <g key={k} onPointerDown={press(k)} className={`lp-white${down.has(k) ? ' down' : ''}`}>
            <rect x={xOf(k) + 0.3} y={0} width={WW - 0.6} height={WH} rx={1} />
            <text x={xOf(k) + WW / 2} y={WH - 4}>{label(k)}</text>
          </g>
        ))}
        {Array.from({ length: KEYS }, (_, k) => k).filter(isBlack).map((k) => (
          <g key={k} onPointerDown={press(k)} className={`lp-black${down.has(k) ? ' down' : ''}`}>
            <rect x={xOf(k - 1) + WW - BW_ / 2} y={0} width={BW_} height={BH} rx={0.8} />
            <text x={xOf(k - 1) + WW} y={BH - 3}>{label(k)}</text>
          </g>
        ))}
      </svg>
    </div>
  );
}
