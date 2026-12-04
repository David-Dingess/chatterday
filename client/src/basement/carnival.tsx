// The carnival midway (scripts/basement/carnival.py draws it; server/basement/carnival.ts decides every game, keeps the
// tickets and says who rides the wheel; the rules both share are in ./carnival-logic.ts).
//
// Drawn over the picture: the Ferris wheel's rim turning and its gondolas hanging level (whoever sits in one goes round
// with it: `steer`), the bulbs on everything lit after dark and chasing, the high striker's puck climbing its tower and
// the bell ringing, the balloons on the dart board (popped ones stay popped), the rings on the milk bottles, the names on
// the prize stall's tags, the board of champions, ZOLTAN's eyes, the night with its pools of light.
//
// Click a booth and you walk up to it; once there, a go starts and a close-up of the game opens beside it, drawn sharp at
// the size it is shown:
//   the high striker: a marker runs up and down a strip, quicker as it goes; click (or Space) to swing when it is on the
//     gold line;
//   balloon darts: your aim follows the pointer but wobbles in a slow figure of eight; click to throw (three darts);
//   the ring toss: drag the ring back and let go (three rings); the further back, the further it goes.
// Click the wheel to queue at its platform: the next car to stop with room takes you once round. Click the prize stall
// to spend your tickets, ZOLTAN for your fortune, the ticket booth for your count of tickets, the arch at the right to go on
// to the boardwalk arcade.
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, MouseEvent as ReactMouseEvent, PointerEvent as ReactPointerEvent } from 'react';
import { hooks, send, toast, useStore } from '../store';
import { drawn, FITS, goFloor } from './index';
import type { FitLayout, FitPose, FitProps } from './index';
import { daylight } from './outside.tsx';
import { kit } from './yardkit.tsx';
import {
  balloonAt, BALLOON_COLOURS, bottleAt, boardable, bottomOf, cycleOf, DARTS, FORTUNES, GAME_NAME, gondolaAngle, GONDOLAS, ID,
  isGold, leaders, marker, PRIZES, RESET_MS, RINGS, RUNG_TICKETS, RUNGS, standing, STRIKE, wheelPos, wobble,
} from './carnival-logic';
import type { Carnival, DartsGo, Game, Ring, RingsGo, StrikeGo } from './carnival-logic';
import { DU, DX0, DY0, drawDarts, drawRings, drawStriker, pointIn, Pix, puckAt, RING_REST as REST, show, VH, VW } from './carnival-art';
import { LAYOUT } from './carnival.gen';
import './carnival.css';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats as FitLayout['seats'];
const WH = T.wheel as { hub: number[]; r: number; feet: number; cell: number[]; pivot: number[]; dx: number[]; queue: number[]; plat: number[]; hit: number[]; colours: string[] };
const G0 = T.gondolaSeats as number;
const [RIM_S, RIM_N, RIM_C] = T.sheets.rim as number[];
const [GON_W, GON_H, GON_N] = T.sheets.gondola as number[];
const [PUCK] = T.sheets.puck as number[];
const [MAL_CELL, MAL_N] = T.sheets.mallet as number[];
const [BAL_W, BAL_H] = T.sheets.balloon as number[];
const SPOT: Record<Game, number> = { striker: T.striker.spot, darts: T.darts.spot, rings: T.rings.spot };
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const nameOf = (id: string) => useStore.getState().users[id]?.name ?? (carnival()?.cards[id]?.name || 'Somebody');
const myId = () => useStore.getState().me?.id ?? '';
const carnival = () => useStore.getState().fits[ID] as Carnival | undefined;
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

/** What ZOLTAN told me (shown on a card), the clerk's word, when the bell last rang (for everybody), Zoltan's eyes. */
let fortune: { k: number; again: boolean; at: number } | null = null;
let zoltanAt = 0;
const heard = new Set<string>();

hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.state?.now) heardNow(Number(d.state.now));
  if (d.op === 'note' && d.text) { toast(String(d.text)); if (d.wheel === 'wait') wheelWait.until = performance.now() + 1500; }
  if (d.op === 'fortune') { fortune = { k: Number(d.k) || 0, again: !!d.again, at: performance.now() }; chime(); }
  if (d.op === 'zoltan') zoltanAt = performance.now();
  if (d.op === 'off') letOff();
  if (d.op === 'prize') { if (d.by === myId()) fanfare(); else if (d.big) fanfare(); }
});

// ── sounds ──
const snd = () => kit(ID, true);
function ding() { const k = snd(); if (!k) return; k.tone(k.now, 1320, 1300, 1.2, 0.16, 'sine'); k.tone(k.now, 2640, 2600, 0.7, 0.06, 'sine'); k.tone(k.now + 0.02, 1980, 1960, 0.9, 0.05, 'triangle'); }
function thunk() { const k = snd(); if (!k) return; k.burst(k.now, 0.12, 'lowpass', 400, 0.6); k.tone(k.now, 180, 80, 0.14, 0.2, 'triangle'); }
function pop(at = 0) { const k = snd(); if (!k) return; const t = k.now + Math.max(0, at) / 1000; k.burst(t, 0.07, 'highpass', 1800, 0.7); k.tone(t, 700, 200, 0.05, 0.12, 'square'); }
function thock(at = 0) { const k = snd(); if (!k) return; k.burst(k.now + Math.max(0, at) / 1000, 0.05, 'bandpass', 900, 0.35); }
function clink(at = 0, good = true) { const k = snd(); if (!k) return; const t = k.now + Math.max(0, at) / 1000; k.tone(t, good ? 2200 : 1700, good ? 2100 : 1500, 0.25, 0.08, 'sine'); k.tone(t + 0.06, good ? 2900 : 1300, good ? 2800 : 1200, 0.2, 0.05, 'sine'); }
function whoosh() { const k = snd(); if (!k) return; k.burst(k.now, 0.12, 'bandpass', 1200, 0.18); }
function chime() { const k = snd(); if (!k) return; [880, 1109, 1319, 1760].forEach((f, i) => k.tone(k.now + i * 0.09, f, f, 0.5, 0.05, 'sine')); }
function fanfare() { const k = snd(); if (!k) return; [523, 659, 784, 1047, 784, 1047].forEach((f, i) => k.tone(k.now + i * 0.11, f, f, 0.16, 0.07, 'square')); }

// ── the wheel ──
/** Where gondola g hangs from just now (its pin on the rim), at wheel position `pos`. */
function pivotOf(g: number, pos: number) {
  const a = gondolaAngle(g, pos);
  return { x: WH.hub[0] - Math.sin(a) * WH.r, y: WH.hub[1] + Math.cos(a) * WH.r };
}
const seatOf = (g: number, s: number) => G0 + g * 2 + s;
const gondolaSeat = (n: number) => (n >= G0 && n < G0 + GONDOLAS * 2 ? { g: Math.floor((n - G0) / 2), s: (n - G0) % 2 } : null);
/** Whoever is riding is carried round with their car: where they sit just now. */
export function steer(uid: string) {
  const r = carnival()?.riders[uid];
  if (!r) return null;
  const p = pivotOf(r.g, wheelPos(now()));
  // alone in a car: in the middle of it ("not standing centred"); two: side by side
  const two = Object.entries(carnival()?.riders ?? {}).some(([u, o]) => u !== uid && o && o.g === r.g);
  return { x: Math.round(p.x + (two ? WH.dx[r.s] : 0)), y: Math.round(p.y + WH.feet) };
}
/** Waiting on the platform for a car (my own page): since when, and not before `until` again. */
const wheelWait = { on: false, sent: 0, until: 0 };
/** My ride is over: off the car, on to the platform's step. */
function letOff() {
  const q = WH.queue;
  wheelWait.on = false;
  send({ t: 'place', place: 'here', x: q[0] + (Math.random() < 0.5 ? -14 : 14), y: q[1] + 4 });
}

// ── where I am ──
function mySeat(): number {
  const s = useStore.getState(), p = s.me ? s.presence[s.me.id] : undefined;
  if (!p || p.floor !== ID || p.place !== 'here') return -1;
  return Number(/^b(\d+)$/.exec(p.at?.seat ?? '')?.[1] ?? -1);
}
/** The booth game whose spot I am stood at (arrived, not on my way), or null. */
function myBooth(): Game | null {
  const n = mySeat();
  const game = (Object.keys(SPOT) as Game[]).find((g) => SPOT[g] === n);
  if (!game) return null;
  const q = SEATS[n], at = drawn.get(myId());
  return !at || (Math.abs(at.x - q.x) < 3 && Math.abs(at.y - q.y) < 3) ? game : null;
}
const myGo = (st: Carnival | undefined, game: Game) => { const g = st?.goes[game]; return g && g.by === myId() ? g : null; };

// ── the high striker: the puck's climb and the mallet's swing ──
/** The swing: the mallet's angle (degrees clockwise from straight up) and the striker's frame, t ms after the click. */
function malletPose(t: number | null): { ang: number; frame: number } {
  if (t == null || t < 0 || t > 1400) return { ang: 18 + 4 * Math.sin(Date.now() / 500), frame: 0 };
  if (t < 140) return { ang: 18 - 60 * (t / 140), frame: 1 };
  if (t < 260) return { ang: -42 + 172 * ((t - 140) / 120), frame: 2 };
  if (t < 800) return { ang: 130, frame: 3 };
  return { ang: 130 - 112 * ((t - 800) / 600), frame: 0 };
}
export function pose(uid: string, key: string): FitPose | null {
  const m = /^b(\d+)$/.exec(key);
  if (!m || Number(m[1]) !== SPOT.striker) return null;
  const g = carnival()?.goes.striker;
  const sw = g && g.by === uid && g.sw ? now() - g.sw.at + 160 : null;
  return { row: 'punch', first: malletPose(sw).frame, frames: 1, ms: 1000, flip: true };
}

// ── hover words ──
const SAYS: Record<number, string> = {};
(T.benches as number[]).forEach((n) => { SAYS[n] = 'Sit on the bench'; });
(T.bales as number[]).forEach((n) => { SAYS[n] = 'Sit on the hay bale'; });
(T.bench as number[]).forEach((n) => { SAYS[n] = 'Sit on the bench by the bus stop'; });
export const says = (seat: number) => SAYS[seat];


// ── the close-ups: pixel art (./carnival-art.ts), shown at whole dots ──
/** How wide the close-up is shown, in the room's dots. */
const VIEW_CSS = 300;
const pix = { p: null as Pix | null };
const viewPix = () => (pix.p ??= new Pix(VW, VH));
const ringCol = (r: Ring) => ['#ffd84a', '#ff6a8a', '#6ad0ff'][(r.at / 7) % 3 | 0];

// ── the page ──
export function Room({ layout, mini, seated }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Carnival | undefined;
  const me = useStore((s) => s.me);
  const users = useStore((s) => s.users);
  const presence = useStore((s) => (s.me ? s.presence[s.me.id] : undefined));
  const [light, setLight] = useState(() => daylight(new Date()));
  const [, tick] = useState(0);
  const [panel, setPanel] = useState<'' | 'prizes' | 'board'>('');
  const rimEl = useRef<HTMLElement>(null);
  const gonBack = useRef<(HTMLElement | null)[]>([]);
  const gonFront = useRef<(HTMLElement | null)[]>([]);
  const rimBulbs = useRef<HTMLDivElement>(null);
  const puckEl = useRef<HTMLElement>(null);
  const malletEl = useRef<HTMLElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const aim = useRef<{ x: number; y: number } | null>(null);
  const drag = useRef<{ x: number; y: number; id: number } | null>(null);
  const started = useRef('');

  useEffect(() => {
    const t = window.setInterval(() => tick((n) => n + 1), 250);
    const l = window.setInterval(() => setLight(daylight(new Date())), 30_000);
    return () => { window.clearInterval(t); window.clearInterval(l); };
  }, []);
  useEffect(() => { if (st?.now && !skews.length) heardNow(st.now); }, [st]);
  const dusk = Math.min(0.84, (1 - light) * 0.84), night = 1 - light;
  const lit = dusk > 0.05;
  useEffect(() => {
    const c = [42, 58, 42].map((v, i) => Math.round(v + ([8, 12, 30][i] - v) * dusk));
    document.documentElement.style.setProperty('--carnival-bg', `rgb(${c.join(',')})`);
    return () => { document.documentElement.style.removeProperty('--carnival-bg'); };
  }, [dusk]);

  // stood at a booth with no go of mine: a go (once each time I arrive); walked off mid-go: it is over
  const booth = mini ? null : myBooth();
  useEffect(() => {
    if (mini || !me) return;
    const id = window.setInterval(() => {
      const game = myBooth(), s = carnival();
      if (!game || !s) { started.current = ''; return; }
      if (started.current === game) return;
      started.current = game;
      const g = s.goes[game];
      if (g && g.by !== me.id && !g.end) { toast(`${nameOf(g.by)} is having a go: wait your turn.`); return; }
      if (!g || g.by !== me.id || g.end) send({ t: 'fit', id: ID, op: 'go', game });
    }, 200);
    return () => window.clearInterval(id);
  }, [mini, me?.id]);
  const goingGame = st ? (['striker', 'darts', 'rings'] as Game[]).find((g) => { const x = st.goes[g]; return !!x && x.by === me?.id && !x.end; }) : undefined;
  useEffect(() => {
    if (mini || !goingGame) return;
    const away = () => mySeat() !== SPOT[goingGame];
    if (!away()) return;
    const t = window.setTimeout(() => { if (away()) send({ t: 'fit', id: ID, op: 'quit' }); }, 1200);
    return () => window.clearTimeout(t);
  }, [goingGame, mini, presence?.floor, presence?.at?.seat]);

  // the wheel: waiting on the platform for a car; aboard, stay aboard till it comes down
  const riding = !!(st && me && st.riders[me.id]);
  useEffect(() => {
    if (mini || !me) return;
    const id = window.setInterval(() => {
      const s = carnival(), mine = s?.riders[me.id], n = mySeat(), gs = gondolaSeat(n);
      if (mine) {
        wheelWait.on = false;
        const want = seatOf(mine.g, mine.s);
        if (n !== want) {
          const t = now();
          if (standing(t) && bottomOf(cycleOf(t)) === mine.g && n !== -1 && !gs) { send({ t: 'fit', id: ID, op: 'alight' }); return; }
          if (performance.now() - wheelWait.sent > 900) {
            wheelWait.sent = performance.now();
            if (n !== -1 && !gs) toast('You are up in the air: sit tight till your car comes round.');
            const q = SEATS[want];
            send({ t: 'place', place: 'here', x: q.x, y: q.y, seat: `b${want}` });
          }
        }
        return;
      }
      if (gs) { letOff(); return; }                               // (in a car's seat with no ride: off on to the step)
      if (!wheelWait.on) return;
      const at = drawn.get(me.id), q = WH.queue;
      if (!at || Math.hypot(at.x - q[0], at.y - q[1]) > 6) {
        const p = useStore.getState().presence[me.id];
        if (p?.at && Math.hypot(p.at.x - q[0], p.at.y - q[1]) > 6) wheelWait.on = false;     // (walked off somewhere else)
        return;
      }
      const t = now(), pn = performance.now();
      if (boardable(t) && pn > wheelWait.until && pn - wheelWait.sent > 1000) { wheelWait.sent = pn; send({ t: 'fit', id: ID, op: 'board' }); }
    }, 200);
    return () => window.clearInterval(id);
  }, [mini, me?.id]);

  // the keys at a booth: Space swings at the striker (or asks for another go), Esc steps away
  useEffect(() => {
    if (mini || !booth) return;
    const down = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement | null)?.closest?.('input, textarea, select, [contenteditable]') || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.code === 'Space') {
        e.preventDefault(); e.stopPropagation();
        if (e.repeat) return;
        const s = carnival(), g = s ? myGo(s, booth) : null;
        if (booth === 'striker' && g && !g.end) swing(g as StrikeGo);
        else if (!g || g.end) send({ t: 'fit', id: ID, op: 'go', game: booth });
      } else if (e.key === 'Escape') { e.preventDefault(); stepAway(booth); }
    };
    window.addEventListener('keydown', down, true);
    return () => window.removeEventListener('keydown', down, true);
  }, [booth, mini]);
  // the panels: shut by Esc or a click anywhere else
  useEffect(() => {
    if (!panel) return;
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); setPanel(''); } };
    const down = (e: PointerEvent) => { const el = e.target as HTMLElement | null; if (!el?.closest?.('.carnival-panel, .carnival-panelhot')) setPanel(''); };
    window.addEventListener('keydown', key, true); window.addEventListener('pointerdown', down, true);
    return () => { window.removeEventListener('keydown', key, true); window.removeEventListener('pointerdown', down, true); };
  }, [panel]);

  // every frame: the wheel and its gondolas, the rim's bulbs, the puck, the mallet, the close-up
  useEffect(() => {
    let raf = 0, lastT = 0;
    const loop = (tm: number) => {
      raf = requestAnimationFrame(loop);
      if (mini && tm - lastT < 120) return;
      lastT = tm;
      const s = carnival();
      if (!s) return;
      const t = now(), pos = wheelPos(t);
      const frac = pos - Math.floor(pos);
      const fr = Math.round(frac * RIM_N) % RIM_N;
      if (rimEl.current) rimEl.current.style.backgroundPosition = `${-(fr % RIM_C) * RIM_S}px ${-Math.floor(fr / RIM_C) * RIM_S}px`;
      for (let g = 0; g < GONDOLAS; g++) {
        const p = pivotOf(g, pos), x = Math.round(p.x - WH.pivot[0]), y = Math.round(p.y - WH.pivot[1]), feet = Math.round(p.y + WH.feet);
        const b = gonBack.current[g], f = gonFront.current[g];
        if (b) { b.style.transform = `translate(${x}px, ${y}px)`; b.style.zIndex = String(feet - 2); }
        if (f) { f.style.transform = `translate(${x}px, ${y}px)`; f.style.zIndex = String(feet + 1); }
      }
      const rb = rimBulbs.current;
      if (rb && rb.childElementCount) {
        const rot = frac * ((2 * Math.PI) / GONDOLAS);
        [...rb.children].forEach((el, i) => {
          const a = rot + ((i + 0.5) / 32) * 2 * Math.PI;
          (el as HTMLElement).style.transform = `translate(${(WH.hub[0] + Math.cos(a) * (WH.r + 1.5) - 0.5).toFixed(1)}px, ${(WH.hub[1] + Math.sin(a) * (WH.r + 1.5) - 0.5).toFixed(1)}px)`;
        });
      }
      // the puck on the striker's rail, and the bell
      const sg = s.goes.striker, rail = T.striker.rail as number[];
      if (puckEl.current) {
        const e = sg?.sw ? t - sg.sw.at : -1;
        const h = sg?.sw ? puckAt(sg.sw.h, e) : 0;
        const y = rail[1] - (rail[1] - rail[2]) * h;
        puckEl.current.style.transform = `translate(${rail[0] - PUCK / 2}px, ${(y - PUCK / 2).toFixed(1)}px)`;
        puckEl.current.style.backgroundPosition = `${h > 0.98 ? -PUCK : 0}px 0`;
        if (sg?.sw && !heard.has(`s${sg.id}`)) {
          heard.add(`s${sg.id}`);
          if (!mini) { thunk(); if (sg.sw.rung === RUNGS.length - 1) window.setTimeout(ding, 300 + 500); }
        }
      }
      // the mallet in the striker's hands (whoever is stood at it)
      const mal = malletEl.current;
      if (mal) {
        const who = sg?.by ?? Object.entries(useStore.getState().presence).find(([, pp]) => pp && pp.floor === ID && pp.place === 'here' && pp.at?.seat === `b${SPOT.striker}`)?.[0];
        const at = who ? drawn.get(who) : undefined, q = SEATS[SPOT.striker];
        if (who && at && Math.abs(at.x - q.x) < 2 && Math.abs(at.y - q.y) < 2) {
          const mp = malletPose(sg?.sw && sg.by === who ? t - sg.sw.at + 160 : null);
          const fr2 = Math.round((((mp.ang % 360) + 360) % 360) / (360 / MAL_N)) % MAL_N;
          mal.style.display = '';
          mal.style.transform = `translate(${(at.x + 6 - MAL_CELL / 2).toFixed(1)}px, ${(at.y - 17 - MAL_CELL / 2).toFixed(1)}px)`;
          mal.style.backgroundPosition = `${-fr2 * MAL_CELL}px 0`;
          mal.style.zIndex = String(Math.round(at.y) + 1);
        } else mal.style.display = 'none';
      }
      // the sounds of the other games, for everybody here
      const dg = s.goes.darts;
      if (dg && !mini) for (const d of dg.darts) { const key = `d${dg.id}:${d.at}`; if (!heard.has(key)) { heard.add(key); if (d.hit >= 0) pop(d.at + DARTS.FLY - t); else thock(d.at + DARTS.FLY - t); } }
      const rg = s.goes.rings;
      if (rg && !mini) for (const r of rg.rings) { const key = `r${rg.id}:${r.at}`; if (!heard.has(key)) { heard.add(key); if (r.out !== 'off') clink(r.at + RINGS.FLY - t, r.out === 'ringer'); } }
      if (heard.size > 300) heard.clear();
      // my close-up
      const cv = canvas.current, game = myBooth();
      if (cv && game && !mini) {
        const p = viewPix();
        const words = game === 'striker' ? drawStriker(p, myGo(s, 'striker') as StrikeGo | null, t)
          : game === 'darts' ? drawDarts(p, s, myGo(s, 'darts') as DartsGo | null, t, aim.current)
            : drawRings(p, myGo(s, 'rings') as RingsGo | null, t, drag.current);
        // (sized to a whole number of screen dots to each of the picture's, near VIEW_CSS wide: every dot square)
        const w0 = parseFloat(cv.style.width) || VIEW_CSS, zoom = cv.getBoundingClientRect().width / w0, dpr = window.devicePixelRatio || 1;
        if (zoom > 0) {
          const k = Math.max(1, Math.round((VIEW_CSS * zoom * dpr) / VW)), w1 = (k * VW) / (zoom * dpr);
          if (Math.abs(w1 - w0) > 0.2) { cv.style.width = `${w1}px`; cv.style.height = `${(k * VH) / (zoom * dpr)}px`; }
        }
        const v = show(cv, p, '#0a0812');
        if (v) words(v);
      }
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [mini]);

  if (!st) return null;
  const t = now();
  const myCard = me ? st.cards[me.id] : undefined;
  const lead = leaders(st.cards);
  const hole = (x: number, y: number, rx: number, ry: number, inner = 0) => `radial-gradient(${rx}px ${ry}px at ${x + DUSK_OVER}px ${y + DUSK_OVER}px, rgba(0,0,0,${inner}) 0%, rgba(0,0,0,${0.35 + inner * 0.5}) 45%, #000 100%)`;
  const holes = [...layout.lights.map((l) => hole(l.x, l.y, l.rx * 1.15, l.ry * 1.15, 0.25)), hole(WH.hub[0], WH.hub[1], WH.r + 26, WH.r + 26, 0.3)].join(', ');
  const short = (id: string, n = 7) => (users[id]?.name ?? st.cards[id]?.name ?? '?').slice(0, n);

  // clicks on the booths
  const toBooth = (game: Game) => (e: ReactMouseEvent) => {
    e.stopPropagation();
    const g = st.goes[game], n = SPOT[game];
    if (g && !g.end && g.by !== me?.id) return toast(`${nameOf(g.by)} is having a go at the ${GAME_NAME[game].toLowerCase()}.`);
    if (seated[n] && mySeat() !== n) return toast(`Somebody is up at the ${GAME_NAME[game].toLowerCase()}.`);
    if (mySeat() === n) { if (!g || g.end || g.by !== me?.id) send({ t: 'fit', id: ID, op: 'go', game }); return; }
    started.current = '';
    const q = SEATS[n];
    send({ t: 'place', place: 'here', x: q.x, y: q.y, seat: `b${n}` });
    toast(game === 'striker' ? 'Up to the high striker: swing when the marker is on the gold.' : game === 'darts' ? 'Up to the balloon darts: three darts, aim wobbles, click to throw.' : 'Up to the ring toss: drag the ring back and let go. Three rings.');
  };
  const walkTo = (p: number[]) => { const at = me ? drawn.get(me.id) : undefined; if (!at || Math.hypot(at.x - p[0], at.y - p[1]) > 24) send({ t: 'place', place: 'here', x: p[0], y: p[1] }); };
  const clickWheel = (e: ReactMouseEvent) => {
    e.stopPropagation();
    if (riding) return;
    wheelWait.on = true; wheelWait.sent = 0;
    send({ t: 'place', place: 'here', x: WH.queue[0], y: WH.queue[1] });
    toast('To the Ferris wheel: wait on the step and the next car with room takes you round.');
  };
  const clickZoltan = (e: ReactMouseEvent) => { e.stopPropagation(); walkTo(T.fortune.spot); send({ t: 'fit', id: ID, op: 'fortune' }); };
  const nextFit = T.next as { to: string; rect: number[]; say: string };
  const goNext = (e: ReactMouseEvent) => {
    e.stopPropagation();
    if (FITS[nextFit.to]) goFloor.setState({ to: nextFit.to });
  };

  // the close-up's pointer: aiming darts, dragging a ring
  const inView = (e: ReactPointerEvent<HTMLCanvasElement>) => pointIn(e.currentTarget, { w: VW, h: VH }, e.clientX, e.clientY);
  const viewDown = (e: ReactPointerEvent<HTMLCanvasElement>) => {
    e.stopPropagation();
    const s = carnival(), game = myBooth();
    if (!s || !game) return;
    const g = myGo(s, game), p = inView(e);
    if (!g || g.end) { send({ t: 'fit', id: ID, op: 'go', game }); return; }
    if (game === 'striker') swing(g as StrikeGo);
    else if (game === 'darts') {
      const dg = g as DartsGo, a = { x: (p.x - DX0) / DU, y: (p.y - DY0) / DU };
      aim.current = a;
      const lastD = dg.darts[dg.darts.length - 1];
      if (dg.darts.length >= DARTS.THROWS || (lastD && t - lastD.at < DARTS.FLY + 150)) return;
      whoosh();
      send({ t: 'fit', id: ID, op: 'dart', ax: Math.round(a.x * 100) / 100, ay: Math.round(a.y * 100) / 100, ms: Math.round(now() - dg.at) });
    } else {
      const rg = g as RingsGo;
      if (rg.rings.length >= RINGS.THROWS || Math.hypot(p.x - REST.x, p.y - REST.y) > 26) return;
      drag.current = { x: p.x, y: p.y, id: e.pointerId };
      e.currentTarget.setPointerCapture(e.pointerId);
    }
  };
  const viewMove = (e: ReactPointerEvent<HTMLCanvasElement>) => {
    const p = inView(e);
    if (drag.current && drag.current.id === e.pointerId) { const dx = p.x - REST.x, dy = p.y - REST.y, d = Math.hypot(dx, dy), k = d > 70 ? 70 / d : 1; drag.current = { ...drag.current, x: REST.x + dx * k, y: REST.y + dy * k }; }
    else aim.current = { x: (p.x - DX0) / DU, y: (p.y - DY0) / DU };
  };
  const viewUp = (e: ReactPointerEvent<HTMLCanvasElement>) => {
    const d = drag.current;
    if (!d || d.id !== e.pointerId) return;
    drag.current = null;
    const px = d.x - REST.x, py = d.y - REST.y;
    if (Math.hypot(px, py) < RINGS.MIN) return;                   // (a little tug is taken back)
    whoosh();
    send({ t: 'fit', id: ID, op: 'ring', px: Math.round(px * 10) / 10, py: Math.round(py * 10) / 10 });
  };

  const sg = st.goes.striker;
  const bellOn = st.bell && t - st.bell < 2400;
  const dg = st.goes.darts, rg = st.goes.rings;
  const pendingPop = new Set<number>();
  if (dg) for (const d of dg.darts) if (d.hit >= 0 && t < d.at + DARTS.FLY) pendingPop.add(d.hit);
  const board = T.darts.board as number[];
  const bxy = (i: number) => { const b = balloonAt(i); return { x: board[0] + 3 + (b.x * (board[2] - 6)) / (DARTS.COLS - 1), y: board[1] + 2 + (b.y * (board[3] - 10)) / (DARTS.ROWS - 1) }; };
  const bottles = T.rings.bottles as number[][];
  const bottleXY = (b: number) => { const z = Math.floor(b / RINGS.COLS), x = b % RINGS.COLS; return bottles[(RINGS.ROWS - 1 - z) * RINGS.COLS + x]; };
  const tags = T.prizes.tags as Record<string, number[]>;
  const fz = Math.max(0, 1 - (performance.now() - zoltanAt) / 3000);
  const viewGame = booth;
  const viewLeft = viewGame === 'rings';

  return (
    <>
      {/* the Ferris wheel: the rim turning, the gondolas hanging level, the bulbs round it after dark */}
      <i ref={rimEl} className="carnival-rim" style={{ left: WH.hub[0] - RIM_S / 2 + 0.5, top: WH.hub[1] - RIM_S / 2 + 0.5, width: RIM_S, height: RIM_S, backgroundSize: `${RIM_S * RIM_C}px ${RIM_S * Math.ceil(RIM_N / RIM_C)}px`, zIndex: 1 }} />
      {Array.from({ length: GONDOLAS }, (_, g) => (
        <span key={g}>
          <i ref={(el) => { gonBack.current[g] = el; }} className="carnival-gon" style={{ width: GON_W, height: GON_H, backgroundPosition: `${-(g % GON_N) * GON_W}px 0`, backgroundSize: `${GON_W * GON_N}px ${GON_H * 2}px` }} />
          <i ref={(el) => { gonFront.current[g] = el; }} className="carnival-gon" style={{ width: GON_W, height: GON_H, backgroundPosition: `${-(g % GON_N) * GON_W}px ${-GON_H}px`, backgroundSize: `${GON_W * GON_N}px ${GON_H * 2}px` }} />
        </span>
      ))}
      <div ref={rimBulbs} className={`carnival-rimbulbs${lit ? ' lit' : ''}`} style={{ zIndex: lit ? 2984 : 2 }}>
        {lit && Array.from({ length: 32 }, (_, i) => <i key={i} style={{ animationDelay: `${-((i % 8) * 0.15).toFixed(2)}s` }} />)}
      </div>
      {lit && <i className="carnival-hubglow" style={{ left: WH.hub[0] - 12, top: WH.hub[1] - 12, zIndex: 2984 }} />}
      {/* the high striker's puck, the bell ringing, the mallet */}
      <i ref={puckEl} className="carnival-puck" style={{ width: PUCK, height: PUCK, backgroundSize: `${PUCK * 2}px ${PUCK}px`, zIndex: T.striker.z }} />
      {bellOn && <i className="carnival-bell" style={{ left: T.striker.bell[0] - 12, top: T.striker.bell[1] - 12, zIndex: 3001 }} />}
      {bellOn && <b key={st.bell} className="carnival-word big" style={{ left: T.striker.bell[0], top: T.striker.bell[1] - 20, zIndex: 3500 }}>DING!</b>}
      {sg?.sw && t - sg.sw.at > 500 && t - sg.sw.at < 3200 && sg.sw.rung < RUNGS.length - 1 && <b key={sg.id} className="carnival-word" style={{ left: T.striker.rail[0], top: T.striker.rail[2] - 22, zIndex: 3500 }}>{RUNGS[sg.sw.rung]}</b>}
      <i ref={malletEl} className="carnival-mallet" style={{ width: MAL_CELL, height: MAL_CELL, backgroundSize: `${MAL_CELL * MAL_N}px ${MAL_CELL}px`, display: 'none' }} />
      {/* the balloons on the dart board */}
      {st.popped.map((p, i) => {
        const at = bxy(i), gold = st.golds.includes(i), gone = p && !pendingPop.has(i);
        const cell = gone ? 7 : gold ? 6 : i % 6;
        return <i key={i} className="carnival-balloon" style={{ left: Math.round(at.x - BAL_W / 2), top: Math.round(at.y - 4), width: BAL_W, height: BAL_H, backgroundPosition: `${-cell * BAL_W}px 0`, backgroundSize: `${BAL_W * 8}px ${BAL_H}px`, zIndex: T.darts.z - 1 }} />;
      })}
      {/* the rings: on the bottles they rang, and on their way */}
      {rg && rg.rings.map((r, j) => {
        const u = (t - r.at) / RINGS.FLY;
        if (u < 0 || r.out === 'off' && u >= 1) return null;
        const target = r.b >= 0 ? bottleXY(r.b) : bottleXY(Math.max(0, Math.min(RINGS.COLS * RINGS.ROWS - 1, Math.round(r.z) * RINGS.COLS + Math.round(r.x))));
        if (!target) return null;
        const from = SEATS[SPOT.rings];
        const x = u >= 1 ? target[0] + (r.out === 'ringer' ? 0 : r.out === 'rim' ? 3 : 2) : from.x + (target[0] - from.x) * u;
        const y = u >= 1 ? target[1] + (r.out === 'ringer' ? 2 : 6) : from.y - 18 + (target[1] - from.y + 18) * u - Math.sin(u * Math.PI) * 14;
        return <i key={j} className={`carnival-ring${r.out === 'ringer' && u >= 1 ? ' on' : ''}`} style={{ left: Math.round(x) - 2, top: Math.round(y) - 1, zIndex: T.rings.z + 1, borderColor: ringCol(r) }} />;
      })}
      {/* the prize stall's tags: who won each last */}
      {Object.entries(st.tags).map(([id, tg]) => tags[id] && (
        <i key={id} className="carnival-tag" title={`${PRIZES.find((p) => p.id === id)?.name}: won by ${users[tg.by]?.name ?? tg.name}${tg.n > 1 ? ` (${tg.n} given out)` : ''}`} style={{ left: tags[id][0], top: tags[id][1], zIndex: T.prizes.z }}>{(users[tg.by]?.name ?? tg.name).slice(0, 6)}</i>
      ))}
      {/* the board of champions */}
      <div className={`carnival-board${lit ? ' lit' : ''}`} style={{ ...box(T.board.panel), zIndex: lit ? 2984 : T.board.z }}>
        <span><em>BELL</em>{lead.strike[0] ? <>{short(lead.strike[0][0])}<b>{RUNGS[Math.min(RUNGS.length - 1, Math.floor(lead.strike[0][1].strike >= 0.999 ? 7 : lead.strike[0][1].strike * 7))].replace('!', '')}</b></> : <s>-</s>}</span>
        <span><em>DARTS</em>{lead.darts[0] ? <>{short(lead.darts[0][0])}<b>{lead.darts[0][1].darts}/3</b></> : <s>-</s>}</span>
        <span><em>RINGS</em>{lead.rings[0] ? <>{short(lead.rings[0][0])}<b>{lead.rings[0][1].rings}</b></> : <s>-</s>}</span>
        <span><em>TIX</em>{lead.won[0] ? <>{short(lead.won[0][0])}<b>{lead.won[0][1].won}</b></> : <s>-</s>}</span>
      </div>
      {/* ZOLTAN's eyes, when somebody asks him */}
      {fz > 0 && <i className="carnival-eyes" style={{ left: T.fortune.eyes[0] - 3, top: T.fortune.eyes[1] - 1, opacity: fz, zIndex: 3002 }} />}
      {/* night: dark, with the bulbs' pools let through; every bulb lit and chasing, the windows warm */}
      <i className="carnival-dusk" style={{ inset: -DUSK_OVER, opacity: dusk, zIndex: 2980, maskImage: holes, WebkitMaskImage: holes } as CSSProperties} />
      {lit && (
        <div className="carnival-bulbs" style={{ zIndex: 2984, opacity: Math.min(1, dusk * 2.2) }}>
          {(T.bulbs as number[][]).map(([x, y], j) => <i key={j} style={{ left: x - 1, top: y - 1, animationDelay: `${-((j % 6) * 0.2).toFixed(1)}s` }} />)}
        </div>
      )}
      {night > 0.3 && (T.lamps as number[][]).map(([x, y], j) => <i key={`g${j}`} className="carnival-glow" style={{ left: x - 14, top: y - 8, width: 28, height: 16, zIndex: 2982, opacity: Math.min(1, (night - 0.3) * 2) }} />)}
      {night > 0.3 && (T.windows as number[][]).map((r, j) => <i key={`w${j}`} className="carnival-window" style={{ ...box(r), zIndex: 2983, opacity: Math.min(0.6, (night - 0.3) * 1.2) }} />)}
      {st.last && t - st.lastAt < 7000 && <b className="carnival-last" style={{ zIndex: 3500 }}>{st.last}</b>}
      {/* what can be clicked */}
      {!mini && <>
        <i className="carnival-hot" title={riding ? undefined : 'The Ferris wheel: click to ride (two to a car)'} style={{ ...box(WH.hit), zIndex: 2990, cursor: riding ? 'default' : undefined }} onClick={clickWheel} />
        <i className="carnival-hot" title="The high striker: walk up and swing" style={{ ...box(T.striker.box), zIndex: 2991 }} onClick={toBooth('striker')} />
        <i className="carnival-hot" title="Balloon darts: walk up and throw (three darts)" style={{ ...box(T.darts.box), zIndex: 2991 }} onClick={toBooth('darts')} />
        <i className="carnival-hot" title="The ring toss: walk up and throw (three rings)" style={{ ...box(T.rings.box), zIndex: 2991 }} onClick={toBooth('rings')} />
        <i className="carnival-hot carnival-panelhot" title={`The prize stall: spend your tickets${myCard ? ` (you have ${myCard.tickets})` : ''}`} style={{ ...box(T.prizes.box), zIndex: 2991 }} onClick={(e) => { e.stopPropagation(); walkTo(T.prizes.spot); setPanel((p) => (p === 'prizes' ? '' : 'prizes')); }} />
        <i className="carnival-hot" title="ZOLTAN the fortune teller: your fortune for today" style={{ ...box(T.fortune.box), zIndex: 2991 }} onClick={clickZoltan} />
        <i className="carnival-hot carnival-panelhot" title="The board of champions: click for the records" style={{ ...box(T.board.box), zIndex: 2991 }} onClick={(e) => { e.stopPropagation(); setPanel((p) => (p === 'board' ? '' : 'board')); }} />
        {FITS[nextFit.to] && <i className="carnival-hot carnival-next" title={nextFit.say} style={{ ...box(nextFit.rect), zIndex: 2991 }} onClick={goNext} />}
      </>}
      {/* my ticket count while I am here */}
      {!mini && myCard && <b className="carnival-tix" style={{ zIndex: 3400 }} title="Your tickets (spend them at the prize stall)">Tickets {myCard.tickets}</b>}
      {/* the close-up of the game I am at */}
      {!mini && viewGame && (() => {
        const g = myGo(st, viewGame);
        return (
          <div className={`carnival-view${viewLeft ? ' left' : ''}`} style={{ zIndex: 3600 }} onClick={(e) => e.stopPropagation()}>
            <div className="cv-head"><span>{GAME_NAME[viewGame]}</span><span>Tickets <b>{myCard?.tickets ?? 0}</b></span></div>
            <canvas ref={canvas} style={{ width: VIEW_CSS, height: Math.round((VIEW_CSS * VH) / VW), cursor: viewGame === 'rings' ? 'grab' : 'crosshair' }} onPointerDown={viewDown} onPointerMove={viewMove} onPointerUp={viewUp} onPointerCancel={() => { drag.current = null; }} />
            <div className="cv-btns">
              {(!g || g.end) && (() => {
                const bg = st.goes[viewGame], setting = !!bg?.end && now() - bg.end < RESET_MS[viewGame];
                return <button type="button" className="cv-go" disabled={setting} onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'go', game: viewGame }); }}>{setting ? 'Setting up...' : `${g ? 'Again' : 'Have a go'} (Space)`}</button>;
              })()}
              <button type="button" onClick={(e) => { e.stopPropagation(); stepAway(viewGame); }}>Step away (Esc)</button></div>
          </div>
        );
      })()}
      {/* ZOLTAN's card */}
      {!mini && fortune && performance.now() - fortune.at < 12000 && (
        <div className="carnival-fortune" style={{ zIndex: 3700 }} onClick={(e) => { e.stopPropagation(); fortune = null; tick((n) => n + 1); }} title="Click to put it away">
          <h4>ZOLTAN SPEAKS</h4>
          <p>{FORTUNES[fortune.k]}</p>
          <small>{fortune.again ? 'Zoltan has spoken today. Come back tomorrow.' : 'One fortune a day.'}</small>
        </div>
      )}
      {/* the prize stall's list */}
      {!mini && panel === 'prizes' && (
        <div className="carnival-panel" style={{ zIndex: 3800 }} onClick={(e) => e.stopPropagation()}>
          <h4>Prizes</h4>
          <p className="you">You have <b>{myCard?.tickets ?? 0}</b> ticket{myCard?.tickets === 1 ? '' : 's'}</p>
          {PRIZES.map((p) => {
            const tg = st.tags[p.id], can = (myCard?.tickets ?? 0) >= p.price;
            return (
              <span key={p.id}>
                <em>{p.price}</em>{p.name}
                <i>{tg ? `${users[tg.by]?.name ?? tg.name}${tg.n > 1 ? ` · ${tg.n} won` : ''}` : ''}</i>
                <button type="button" disabled={!can} title={can ? `Trade ${p.price} tickets for the ${p.name.toLowerCase()}` : `${p.price - (myCard?.tickets ?? 0)} more tickets`} onClick={() => send({ t: 'fit', id: ID, op: 'buy', prize: p.id })}>{can ? 'Win it' : 'Need more'}</button>
              </span>
            );
          })}
          {myCard && Object.keys(myCard.prizes).length > 0 && <p>Yours: {PRIZES.filter((p) => myCard.prizes[p.id]).map((p) => `${p.name.toLowerCase()}${myCard.prizes[p.id] > 1 ? ` x${myCard.prizes[p.id]}` : ''}`).join(', ')}</p>}
        </div>
      )}
      {!mini && panel === 'board' && (
        <div className="carnival-panel" style={{ zIndex: 3800 }} onClick={(e) => { e.stopPropagation(); setPanel(''); }} title="Click (or Esc) to shut">
          <h4>High striker: hardest blow</h4>
          {lead.strike.length ? lead.strike.slice(0, 5).map(([id, c], i) => <span key={id} className={id === me?.id ? 'me' : ''}><em>{i + 1}</em>{users[id]?.name ?? c.name}<b>{c.strike >= 0.999 ? 'HE-MAN' : `${Math.round(c.strike * 100)}%`}</b><i>{c.bells ? `${c.bells} bell${c.bells === 1 ? '' : 's'}` : ''}</i></span>) : <span className="none">Nobody has swung yet.</span>}
          <h4>Balloon darts: most in a go</h4>
          {lead.darts.length ? lead.darts.slice(0, 5).map(([id, c], i) => <span key={id} className={id === me?.id ? 'me' : ''}><em>{i + 1}</em>{users[id]?.name ?? c.name}<b>{c.darts}/3</b></span>) : <span className="none">-</span>}
          <h4>Ring toss: most ringers in a go</h4>
          {lead.rings.length ? lead.rings.slice(0, 5).map(([id, c], i) => <span key={id} className={id === me?.id ? 'me' : ''}><em>{i + 1}</em>{users[id]?.name ?? c.name}<b>{c.rings}</b></span>) : <span className="none">Nobody has ringed one yet.</span>}
          <h4>Most tickets won</h4>
          {lead.won.length ? lead.won.slice(0, 5).map(([id, c], i) => <span key={id} className={id === me?.id ? 'me' : ''}><em>{i + 1}</em>{users[id]?.name ?? c.name}<b>{c.won}</b></span>) : <span className="none">-</span>}
        </div>
      )}
    </>
  );
}

/** Swing at the high striker (once a go). */
function swing(g: StrikeGo) {
  if (g.sw || g.end) return;
  const ms = now() - g.at;
  if (ms < STRIKE.READY) return;
  send({ t: 'fit', id: ID, op: 'swing', ms: Math.round(ms) });
}
/** Off the booth's spot, a step back. */
function stepAway(game: Game) {
  const s = carnival(), g = s ? myGo(s, game) : null;
  if (g && !g.end) send({ t: 'fit', id: ID, op: 'quit' });
  const q = SEATS[SPOT[game]];
  send({ t: 'place', place: 'here', x: q.x + (game === 'striker' ? -10 : 0), y: q.y + 14 });
}
