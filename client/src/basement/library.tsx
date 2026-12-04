// The library (scripts/basement/library.py draws it; server/basement/library.ts keeps the chess, the books, the secret
// door, the globe and the ladder; the numbers both share are in ./library-logic.ts).
//
// Drawn over the picture: the fire in the grate and its glow breathing over the room; the grandfather clock's pendulum
// swinging and its hands at the real time (the house's clock), chiming the hour softly; the window showing the real hour's sky
// and the real weather (rain running down the glass); the chess position small on the table's board, and the leader on
// the brass plaque; the rolling ladder wherever it last rolled to (and whoever is riding it); the globe turning; the
// cat asleep on its cushion; the secret door swinging open on the reading nook.
//
// Click the chess table (or sit in one of its chairs) for the board large; a shelf to pull down a book; the globe to
// spin it; the ladder to ride it along its rail; the card catalogue, the dictionary, the portrait, the clocks, the cat.
import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import type { CSSProperties, MouseEvent as ReactMouseEvent, ReactNode } from 'react';
import { createPortal } from 'react-dom';
import { hooks, send, toast, useStore } from '../store';
import { useOutdoorWeather } from '../season';
import { Avatar } from '../components/ui';
import { drawn } from './index';
import type { FitLayout, FitPose, FitProps } from './index';
import { daylight } from './outside.tsx';
import { kit } from './yardkit.tsx';
import {
  chairOf, colourOf, GLOBE_MS, globeFrame, ID, PIECE_NAME, PLACES, RIDE_MS, rideX, squareName, TAKE_MS,
} from './library-logic';
import type { ChessView, Library } from './library-logic';
import { LAYOUT } from './library.gen';
import './library.css';
import { houseFormat } from '../clock';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats as FitLayout['seats'];
const [FW, FH, FF] = T.sheets.fire as number[];
const [GW, GH, GF] = T.sheets.globe as number[];
const [LW, LH] = T.sheets.ladder as number[];
const CHESS = T.chess as { seats: number[]; table: number[]; board: number[]; z: number };
const LADDER = T.ladder as { x0: number; x1: number; top: number; size: number[]; foot: number };
const NOOK = T.nook as number;
const DOOR = T.hiddenDoor as number[];
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const myId = () => useStore.getState().me?.id ?? '';
const lib = () => useStore.getState().fits[ID] as Library | undefined;
const nameOf = (id: string | null | undefined, fb = 'Somebody') => (id ? useStore.getState().users[id]?.name ?? fb : fb);
/** Where a rider's feet are on the ladder (on its fourth rung from the bottom). */
const RIDE_Y = LADDER.top + LH - 22;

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

// ── the time in the house (the house's clock), or ?hour= in the address ──
const PREVIEW = new URLSearchParams(location.search);
const EASTERN = () => houseFormat('library1', { hour: 'numeric', minute: 'numeric', second: 'numeric', hourCycle: 'h23' }, 'en-US');
function eastern(d: Date): [number, number, number] {
  const forced = PREVIEW.get('hour');
  const p = EASTERN().formatToParts(d);
  const n = (type: string) => Number(p.find((q) => q.type === type)?.value ?? 0);
  if (forced) return [((Number(forced) % 24) + 24) % 24, n('minute'), n('second')];
  return [n('hour') % 24, n('minute'), n('second')];
}

// ── sounds: small, and only for whoever is here ──
const here = () => useStore.getState().presence[myId()]?.floor === ID;
const snd = () => (here() ? kit(ID, true) : null);
function clack() { const k = snd(); if (!k) return; k.tone(k.now, 1100, 700, 0.05, 0.035, 'triangle'); k.burst(k.now, 0.03, 'bandpass', 2600, 0.07); }
function capture() { const k = snd(); if (!k) return; clack(); k.tone(k.now + 0.07, 800, 520, 0.06, 0.03, 'triangle'); k.burst(k.now + 0.07, 0.04, 'bandpass', 1800, 0.06); }
function pageTurn() { const k = snd(); if (!k) return; k.burst(k.now, 0.18, 'highpass', 3000, 0.05); k.burst(k.now + 0.12, 0.08, 'bandpass', 1400, 0.04); }
function creak() { const k = snd(); if (!k) return; k.tone(k.now, 140, 220, 0.9, 0.03, 'sawtooth'); k.tone(k.now + 0.4, 180, 120, 0.7, 0.02, 'sawtooth'); k.burst(k.now + 1.1, 0.1, 'lowpass', 300, 0.12); }
function whirr() { const k = snd(); if (!k) return; for (let i = 0; i < 14; i++) k.burst(k.now + i * 0.06 * (1 + i * 0.12), 0.05, 'bandpass', 900 - i * 30, 0.03); }
function rumble() { const k = snd(); if (!k) return; for (let i = 0; i < 12; i++) k.burst(k.now + i * 0.2, 0.22, 'lowpass', 220, 0.06); k.tone(k.now, 900, 1200, 2.4, 0.006, 'sine'); }
function purr() { const k = snd(); if (!k) return; for (let i = 0; i < 24; i++) k.burst(k.now + i * 0.055, 0.04, 'lowpass', 160, 0.07 * (0.6 + 0.4 * Math.sin(i / 3))); }
/** The grandfather clock striking the hour: a soft, low gong for each, its hum dying away. */
function strike(n: number) {
  const k = snd(); if (!k) return;
  for (let i = 0; i < n; i++) {
    const at = k.now + 0.4 + i * 1.9;
    k.tone(at, 196, 195, 2.6, 0.028, 'sine'); k.tone(at, 392.6, 391, 1.6, 0.012, 'sine'); k.tone(at, 588, 586, 0.9, 0.006, 'sine'); k.tone(at, 247, 246, 2.2, 0.008, 'triangle');
  }
}

/** What has just happened, as heard: to draw for a moment. */
let bump = () => {};
let book: { title: string; author: string; line: string; secret: boolean; at: number } | null = null;
let petted = 0;
hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.state?.now) heardNow(Number(d.state.now));
  if (d.op === 'note') { if (here()) toast(String(d.text ?? '')); return; }
  if (d.op === 'book') {
    book = { title: String(d.title ?? ''), author: String(d.author ?? ''), line: String(d.line ?? ''), secret: !!d.secret, at: performance.now() };
    pageTurn();
    bump();
  }
  if (d.op === 'door') {
    creak();
    if (here()) toast(d.by === myId() ? 'Something behind the shelves goes click, and a whole section of them swings aside.' : `${String(d.name ?? 'Somebody')} pulls a book, and a section of the shelves swings aside on a hidden nook.`);
    bump();
  }
  if (d.op === 'globe') { whirr(); bump(); }
  if (d.op === 'move') { if (d.took) capture(); else clack(); if (d.check && here()) toast(`Check! (${String(d.text ?? '')})`); bump(); }
  if (d.op === 'start' && here()) toast(`A new game of chess: ${String(d.white ?? 'Somebody')} has White.`);
  if (d.op === 'over' && here()) toast(String(d.text ?? ''));
  if (d.op === 'offer' && here() && d.by !== myId()) toast(String(d.text ?? ''));
});

// ── where I am ──
function mySeat(): number {
  const s = useStore.getState(), p = s.me ? s.presence[s.me.id] : undefined;
  if (!p || p.floor !== ID || p.place !== 'here') return -1;
  return Number(/^b(\d+)$/.exec(p.at?.seat ?? '')?.[1] ?? -1);
}
const seatAt = (n: number) => { const q = SEATS[n], at = drawn.get(myId()); return mySeat() === n && !!at && Math.abs(at.x - q.x) < 2 && Math.abs(at.y - q.y) < 2; };
const walkTo = (x: number, y: number) => { const at = drawn.get(myId()); if (!at || Math.hypot(at.x - x, at.y - y) > 14) send({ t: 'place', place: 'here', x: Math.round(x), y: Math.round(y) }); };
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
const near = (x: number, y: number, r = 16) => () => { const p = drawn.get(myId()); return !!p && Math.hypot(p.x - x, p.y - y) < r; };

// ── the ladder rolls in whole screen dots: the room is zoomed by a fraction (2.05 dots a dot, say), so a ladder left at
// any x showed its rungs and rails a dot wider or narrower from one frame to the next; at a whole number of screen dots
// from where it started, every frame lays its pixels the same way ──
let dotsPer = 1;
const snap = (x: number) => (dotsPer > 0 ? Math.round(x * dotsPer) / dotsPer : x);

// ── how people are drawn here: whoever rides the ladder is carried along it, facing the shelves ──
function riding(uid: string) {
  const r = lib()?.ladder.ride;
  return !!r && r.by === uid && now() - r.at < RIDE_MS + 200;
}
export function steer(uid: string) {
  const r = lib()?.ladder.ride;
  if (!r || r.by !== uid || now() - r.at > RIDE_MS + 200) return null;
  return { x: snap(rideX(r, now())) + LW / 2, y: RIDE_Y, moving: false };
}
export function pose(uid: string): FitPose | null {
  if (riding(uid)) return { row: 'walk_up', first: 1, frames: 1, ms: 1000 };
  return null;
}

const SAYS: Record<number, string> = {};
for (const n of T.windowSeat as number[]) SAYS[n] = 'Sit in the window seat';
for (const n of T.wingbacks as number[]) SAYS[n] = 'Sink into a wingback chair by the fire';
SAYS[CHESS.seats[0]] = 'Sit at the chess table (the left-hand chair) and play';
SAYS[CHESS.seats[1]] = 'Sit at the chess table (the right-hand chair) and play';
for (const n of T.reading as number[]) SAYS[n] = 'Sit at the reading table, under the green lamps';
SAYS[T.armchair as number] = 'Sit in the reading chair under the lamp';
SAYS[NOOK] = 'Sit in the secret reading nook';
export const says = (seat: number) => SAYS[seat];

export function Room({ layout, mini, seated }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Library | undefined;
  const me = useStore((s) => s.me);
  const users = useStore((s) => s.users);
  const presence = useStore((s) => s.presence);
  const wx = useOutdoorWeather();
  const [light, setLight] = useState(() => daylight(new Date()));
  const [, tick] = useState(0);
  const [panel, setPanel] = useState<'' | 'chess' | 'plaque'>('');
  useEffect(() => {
    bump = () => tick((n) => n + 1);
    const t = window.setInterval(() => tick((n) => n + 1), 100);
    const l = window.setInterval(() => setLight(daylight(new Date())), 30_000);
    return () => { window.clearInterval(t); window.clearInterval(l); bump = () => {}; };
  }, []);
  useEffect(() => { if (st?.now && !skews.length) heardNow(st.now); }, [st]);

  // the grandfather clock strikes the hour (for whoever is here, with the page in view)
  const struck = useRef('');
  useEffect(() => {
    if (mini) return;
    const iv = window.setInterval(() => {
      const d = new Date();
      const [h, m, s] = eastern(d);
      const key = `${d.toDateString()} ${h}`;
      if (m === 0 && s < 6 && struck.current !== key && !document.hidden) { struck.current = key; strike(h % 12 || 12); }
      if (m !== 0) struck.current = '';
    }, 1000);
    return () => window.clearInterval(iv);
  }, [mini]);

  // sat at the chess table: on that side, and the board open
  const mine = presence[me?.id ?? ''];
  const seatKey = mine?.floor === ID && mine?.place === 'here' ? mine?.at?.seat ?? '' : '';
  const seatN = Number(/^b(\d+)$/.exec(seatKey)?.[1] ?? -1);
  const chair = CHESS.seats.indexOf(seatN);
  useEffect(() => {
    if (mini || chair < 0) return;
    const t0 = performance.now();
    const iv = window.setInterval(() => {
      if (performance.now() - t0 > 120_000) { window.clearInterval(iv); return; }
      if (!seatAt(CHESS.seats[chair])) return;
      window.clearInterval(iv);
      const s = lib();
      if (s && s.table.sides[chair] !== myId()) send({ t: 'fit', id: ID, op: 'join', side: chair });
      setPanel('chess');
    }, 250);
    return () => window.clearInterval(iv);
  }, [mini, chair, seatKey]);
  // up from the table with no game going: the chair is free for somebody else (up mid-game, it is kept: Leave resigns)
  useEffect(() => {
    if (mini) return;
    let lastAsk = 0;
    const iv = window.setInterval(() => {
      const s = lib(), uid = myId();
      if (!s || !uid || !here()) return;
      const side = s.table.sides.indexOf(uid);
      if (side < 0 || (s.table.game && !s.table.game.end)) return;
      const p = useStore.getState().presence[uid];
      const goal = p?.place === 'here' ? p.at?.seat ?? '' : '';
      if (goal === `b${CHESS.seats[side]}`) return;
      if (performance.now() - lastAsk < 3000) return;
      lastAsk = performance.now();
      send({ t: 'fit', id: ID, op: 'leave' });
    }, 1000);
    return () => window.clearInterval(iv);
  }, [mini]);
  // sat in the nook: keep the door open
  const inNook = seatN === NOOK;
  useEffect(() => {
    if (mini || !inNook) return;
    const iv = window.setInterval(() => { const s = lib(); if (s && s.door - now() < 25_000 && s.door > now()) send({ t: 'fit', id: ID, op: 'keep' }); }, 5000);
    return () => window.clearInterval(iv);
  }, [mini, inNook]);

  // riding the ladder: every frame, not the room's tenth of a second (it looked to jump along its rail)
  const rolling = !!st?.ladder.ride && now() - st.ladder.ride.at < RIDE_MS + 200;
  useEffect(() => {
    if (!rolling) return;
    let id = 0;
    const f = () => { tick((n) => n + 1); id = requestAnimationFrame(f); };
    id = requestAnimationFrame(f);
    return () => cancelAnimationFrame(id);
  }, [rolling]);
  const ladderEl = useRef<HTMLElement | null>(null);

  // a panel: shut by Esc or a click outside it
  useEffect(() => {
    if (!panel) return;
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); setPanel(''); } };
    const down = (e: PointerEvent) => { const el = e.target as HTMLElement | null; if (!el?.closest?.('.library-panel, .library-full, .library-panelhot')) setPanel(''); };
    window.addEventListener('keydown', key, true); window.addEventListener('pointerdown', down, true);
    return () => { window.removeEventListener('keydown', key, true); window.removeEventListener('pointerdown', down, true); };
  }, [panel]);

  if (!st) return null;
  const t = now();
  const pn = performance.now();
  const name = (id: string | null, fb = 'Somebody') => (id ? users[id]?.name ?? fb : fb);

  const [fx, fy] = T.fire as number[];
  const fb = T.firebox as number[];
  const g = st.table.game;
  const doorOpen = st.door > t || !!seated[NOOK];
  const ride = st.ladder.ride && t - st.ladder.ride.at < RIDE_MS + 200 ? st.ladder.ride : null;
  const le = ladderEl.current;
  if (le && le.offsetWidth) dotsPer = (le.getBoundingClientRect().width / LW) * (window.devicePixelRatio || 1);
  const lx = snap(ride ? rideX(ride, t) : st.ladder.x);
  const gf = globeFrame(st.globe, t);
  const spun = st.globe.place >= 0 && t - st.globe.at > GLOBE_MS && t - st.globe.at < GLOBE_MS + 6000;
  const gl = T.globe as { at: number[]; box: number[]; foot: number[]; z: number };
  const cat = T.cat as { box: number[]; at: number[]; foot: number[] };
  const stroked = pn - petted < 2200;
  const zzz = Math.floor(pn / 2600) % 3;
  const plaque = T.plaque as { box: number[]; plate: number[]; foot: number[] };
  const leader = st.top[0];
  const showBook = book && pn - book.at < 9000 ? book : null;

  const clickShelf = (e: ReactMouseEvent) => {
    e.stopPropagation();
    // where along the shelves it was clicked, in the room's dots: walk there, then pull one down
    const el = e.currentTarget as HTMLElement, r = el.getBoundingClientRect();
    const x0 = el.offsetLeft, w = el.offsetWidth;
    const x = Math.max(x0 + 6, Math.min(x0 + w - 6, x0 + ((e.clientX - r.left) / r.width) * w));
    walkTo(x, 110);
    when(near(x, 110, 18), () => send({ t: 'fit', id: ID, op: 'book' }));
  };
  const clickSecret = (e: ReactMouseEvent) => {
    e.stopPropagation();
    const s = T.secret as number[];
    const x = s[0] + s[2] / 2;
    walkTo(x, 110);
    when(near(x, 110, 18), () => send({ t: 'fit', id: ID, op: 'secret' }));
  };
  const clickLadder = (e: ReactMouseEvent) => {
    e.stopPropagation();
    if (st.ladder.ride) return toast(`${name(st.ladder.ride.by)} is riding the ladder.`);
    const x = st.ladder.x + LW / 2;
    walkTo(x, 112);
    when(near(x, 112, 14), () => {
      const s = lib();
      if (!s || s.ladder.ride) return;
      // (as the server picks it: to whichever end is the further) where I step off is where I am going, so the room
      // walks nobody back along the shelves once the ride is over
      const x1 = s.ladder.x - LADDER.x0 < (LADDER.x1 - LADDER.x0) / 2 ? LADDER.x1 : LADDER.x0;
      send({ t: 'fit', id: ID, op: 'ride' });
      send({ t: 'place', place: 'here', x: Math.round(x1 + LW / 2), y: 112 });
      rumble();
    });
  };
  // at the end of my ride, step down off the ladder
  const r0 = st.ladder.ride;
  if (r0 && r0.by === me?.id && t - r0.at > RIDE_MS + 300 && !stepped.has(r0.at)) {
    stepped.add(r0.at);
    send({ t: 'place', place: 'here', x: Math.round(r0.x1 + LW / 2) + (r0.x1 > r0.x0 ? -6 : 6), y: 118 });
  }
  const clickGlobe = (e: ReactMouseEvent) => {
    e.stopPropagation();
    if (t - st.globe.at < GLOBE_MS) return;
    walkTo(gl.foot[0], gl.foot[1]);
    when(near(gl.foot[0], gl.foot[1], 22), () => send({ t: 'fit', id: ID, op: 'globe' }));
  };
  const clickCat = (e: ReactMouseEvent) => {
    e.stopPropagation();
    walkTo(cat.foot[0], cat.foot[1]);
    when(near(cat.foot[0], cat.foot[1], 22), () => {
      petted = performance.now();
      purr();
      bump();
    });
  };
  const clickFire = (e: ReactMouseEvent) => {
    e.stopPropagation();
    const at = drawn.get(myId());
    const free = (T.wingbacks as number[]).filter((n) => !seated[n] || mySeat() === n).sort((a, b) => (at ? Math.abs(SEATS[a].x - at.x) - Math.abs(SEATS[b].x - at.x) : 0));
    if (!free.length) return toast('Both chairs by the fire are taken.');
    sitAt(free[0]);
  };
  const clickNook = (e: ReactMouseEvent) => {
    e.stopPropagation();
    if (seated[NOOK] && mySeat() !== NOOK) return toast('Somebody is already in the nook.');
    sitAt(NOOK);
  };
  const [h, m] = eastern(new Date());
  const chessSays = g && !g.end ? `Chess: ${name(st.table.sides[chairOf(st.table, 0)], st.table.names[chairOf(st.table, 0)])} (White) against ${name(st.table.sides[chairOf(st.table, 1)], st.table.names[chairOf(st.table, 1)])} (Black). Click to watch.`
    : 'The chess table. Click to play, or to watch.';

  return (
    <>
      {/* the fire, and its glow breathing over the room */}
      <i className="library-fire" style={{ left: fb[0], top: fb[1], width: FW, height: FH, zIndex: 6, backgroundSize: `${FW * FF}px ${FH}px`, '--to': `${-FW * FF}px` } as CSSProperties} />
      <i className="library-glow" style={{ left: fx - 150, top: fy - 70, width: 300, height: 170, zIndex: 2981 }} />
      <i className="library-glow small" style={{ left: fx - 40, top: fb[1] - 6, width: 80, height: 44, zIndex: 7 }} />
      {/* the window: the hour's sky and the weather, the leads over it */}
      <WindowView light={light} kind={wx?.kind ?? 'clear'} cover={wx?.cover ?? 0.3} />
      <i className="library-leads" style={{ ...box(T.window as number[]), zIndex: 5 }} />
      {/* the grandfather clock: its hands at the real time, the pendulum swinging */}
      <ClockFace />
      {/* the secret door, and the nook behind it */}
      {doorOpen && <i className="library-nook" style={{ ...box(DOOR), zIndex: 9 }} />}
      <i className={`library-door${doorOpen ? ' open' : ''}`} style={{ ...box(DOOR), zIndex: 10 }} />
      {doorOpen && !mini && <i className="library-hot" title={seated[NOOK] && mySeat() !== NOOK ? 'The secret reading nook (taken)' : 'The secret reading nook: sit in it'} style={{ ...box(DOOR), zIndex: 95 }} onClick={clickNook} />}
      {/* the ladder, where it last rolled to */}
      <i ref={ladderEl} className="library-ladder" style={{ left: lx, top: LADDER.top, width: LW, height: LH, zIndex: RIDE_Y - 1 }} />
      {/* the globe, turning */}
      <i className="library-globe" style={{ left: gl.at[0], top: gl.at[1], width: GW, height: GH, zIndex: gl.z, backgroundSize: `${GW * GF}px ${GH}px`, backgroundPositionX: -gf * GW }} />
      {spun && <b className="library-say" style={{ left: gl.at[0] + GW / 2, top: gl.at[1] - 10, zIndex: 3400 }}>{PLACES[st.globe.place] ?? ''}</b>}
      {/* the cat asleep on its cushion (the house's pet drawing, as upstairs), and its snores; stroked, it loves it */}
      <i className={`library-cat${stroked ? ' petted' : ''}`} style={{ left: cat.at[0] - 12, top: cat.at[1] - 21, zIndex: cat.box[1] + cat.box[3] - 2 }} />
      {!stroked && <b className="library-zzz" style={{ left: cat.box[0] + 2, top: cat.box[1] - 4 - zzz * 2, zIndex: 3000, opacity: 0.45 + zzz * 0.2 }}>{'z'.repeat(zzz + 1)}</b>}
      {/* the position, small, on the table's board */}
      <MiniBoard g={g} z={CHESS.z} />
      {/* the leader on the plaque */}
      <b className="library-plate" style={{ ...box(plaque.plate), zIndex: plaque.foot[1] - 9 }}>
        <span>CHESS</span>
        <em>{leader ? `${leader.name.slice(0, 10)} ${leader.w}` : 'no games yet'}</em>
      </b>
      {/* what can be clicked */}
      {!mini && <>
        {(T.shelves as number[][]).map((r, k) => <i key={`sh${k}`} className="library-hot" title="The shelves: pull a book down" style={{ ...box(r), zIndex: 20 }} onClick={clickShelf} />)}
        <i className="library-hot" title="The shelves: pull a book down" style={{ ...box(T.secret as number[]), zIndex: 22 }} onClick={clickSecret} />
        <i className="library-hot" title={st.ladder.ride ? `${name(st.ladder.ride.by)} is riding the ladder` : 'The library ladder: ride it along the rail'} style={{ left: lx - 2, top: LADDER.top, width: LW + 4, height: LH, zIndex: 24 }} onClick={clickLadder} />
        <i className="library-hot" title="The fire: sit by it" style={{ ...box(fb), zIndex: 20 }} onClick={clickFire} />
        <i className="library-hot" title="The cat, asleep by the fire" style={{ ...box(cat.box), zIndex: 125 }} onClick={clickCat} />
        <i className="library-hot" title={t - st.globe.at < GLOBE_MS ? 'The globe is spinning' : 'The globe: spin it'} style={{ ...box(gl.box), zIndex: gl.z + 1 }} onClick={clickGlobe} />
        <i className="library-hot library-panelhot" title={chessSays} style={{ ...box(CHESS.table), zIndex: CHESS.z + 1 }} onClick={(e) => { e.stopPropagation(); setPanel((p) => (p === 'chess' ? '' : 'chess')); }} />
        <i className="library-hot library-panelhot" title="The brass plaque: chess in the library, the standings" style={{ ...box(plaque.box), zIndex: plaque.foot[1] }} onClick={(e) => { e.stopPropagation(); setPanel((p) => (p === 'plaque' ? '' : 'plaque')); }} />
      </>}
      {!mini && showBook && (
        <div className={`library-book${showBook.secret ? ' secret' : ''}`} style={{ zIndex: 3700 }} onClick={(e) => { e.stopPropagation(); book = null; bump(); }} title="Click to put it back">
          <b>{showBook.title}</b>
          <span>{showBook.author}</span>
          <p>{showBook.line}</p>
        </div>
      )}
      {!mini && panel === 'chess' && <ChessPanel st={st} me={me?.id ?? ''} seated={seated} onClose={() => setPanel('')} />}
      {!mini && panel === 'plaque' && (
        <div className="library-panel" style={{ zIndex: 3800 }} onClick={(e) => { e.stopPropagation(); setPanel(''); }} title="Click (or Esc) to shut">
          <h4>Chess in the library</h4>
          {st.top.length ? <ol>{st.top.map((r, k) => <li key={r.uid} className={r.uid === me?.id ? 'me' : ''}><em>{k + 1}</em><span>{name(r.uid, r.name)}</span><b>{r.w}-{r.l}{r.d ? `-${r.d}` : ''}</b></li>)}</ol>
            : <p className="none">Nobody has finished a game yet.</p>}
          <p className="tip">Wins, losses{st.top.some((r) => r.d) ? ' and draws' : ''}. Sit at the table to play.</p>
        </div>
      )}
    </>
  );
}
const stepped = new Set<number>();

/** The view out of the leaded window: the sky of the real hour, the weather, the lawn at the top of the window well.
 *  Painted dot by dot on a canvas the window's own size (one canvas dot a room dot): the clouds are pixel clouds and move
 *  a whole dot at a time, and nothing in it can shimmer at the room's zoom. */
function WindowView({ light, kind, cover }: { light: number; kind: string; cover: number }) {
  const [x, y, w, h] = T.window as number[];
  const ref = useRef<HTMLCanvasElement | null>(null);
  useEffect(() => { const c = ref.current?.getContext('2d'); if (c) paintWindow(c, light, kind, cover); });
  return <canvas ref={ref} className="library-window" width={w} height={h} style={{ left: x, top: y, width: w, height: h, zIndex: 4 }} />;
}
const BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]];
/** A cloud, puffs over a flat foot: '#' lit, '=' its shaded underside. */
const CLOUDS = [
  ['...##.......', '..####.##...', '.##########.', '############', '.==========.'],
  ['....###....', '.######.##.', '###########', '.=========.'],
  ['..##..##.....', '.#########...', '############.', '.===========.'],
];
function paintWindow(c: CanvasRenderingContext2D, light: number, kind: string, cover: number) {
  const [, , w, h, r] = T.window as number[];
  const [hr] = eastern(new Date());
  const wet = kind === 'rain' || kind === 'storm';
  const grey = Math.min(1, Math.max(0, (cover - 0.4) * 1.4)) * (wet ? 1 : 0.8);
  const dawnDusk = Math.max(0, 1 - Math.abs(light - 0.45) * 2.8) * (1 - grey * 0.7);
  const mixa = (a: number[], b: number[], k: number) => a.map((v, i) => v + (b[i] - v) * k);
  const dim = (col: number[]) => col.map((v) => v * (0.25 + 0.75 * light));
  const top = mixa(mixa([8, 14, 36], [120, 170, 220], light), dim([128, 138, 150]), grey);
  const bot = mixa(mixa([24, 34, 66], [214, 230, 238], light), dim([170, 176, 184]), grey);
  const sec = performance.now() / 1000;
  const px = new Float32Array(w * h * 3);
  const glass = (i: number, j: number) => j >= r || (i + 0.5 - w / 2) ** 2 + (j + 0.5 - r) ** 2 <= r * r;
  const put = (i: number, j: number, col: number[], a = 1) => {
    i = Math.round(i); j = Math.round(j);
    if (i < 0 || j < 0 || i >= w || j >= h || a <= 0) return;
    const o = (j * w + i) * 3;
    for (let k = 0; k < 3; k++) px[o + k] += (col[k] - px[o + k]) * Math.min(1, a);
  };
  // the sky in bands, dithered where one gives way to the next
  const BANDS = 6;
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const v = (j / (h - 1)) * BANDS, b0 = Math.floor(v);
    const band = v - b0 > (BAYER[j % 4][i % 4] + 0.5) / 16 ? b0 + 1 : b0;
    put(i, j, mixa(top, bot, Math.min(BANDS, band) / BANDS));
  }
  if (dawnDusk > 0.03) {
    const glow = hr >= 12 ? [255, 138, 74] : [255, 154, 184];
    for (let j = Math.round(h * 0.35); j < h; j++) for (let i = 0; i < w; i++) put(i, j, glow, dawnDusk * 0.45 * ((j - h * 0.35) / (h * 0.65) + 0.3));
  }
  if (light < 0.5 && grey < 0.6) STARS.forEach((s, j) => put(s[0] * w, s[1] * h * 0.6, [255, 255, 255], (0.5 - light) * 2 * (0.55 + 0.45 * Math.sin(sec * 1.3 + j))));
  if (light < 0.4 && grey < 0.5) {
    const mx = Math.round(w * 0.7), my = 18, a = 0.9 - light;
    for (let dj = -3; dj <= 3; dj++) for (let di = -3; di <= 3; di++) if (di * di + dj * dj <= 10) put(mx + di, my + dj, di + dj > 1 ? [200, 196, 176] : [244, 240, 220], a);
    put(mx - 1, my - 1, [214, 208, 186], a);
  }
  // clouds drifting, a dot at a time
  if (cover > 0.25) CLOUDS.forEach((rows, j) => {
    const cw = rows[0].length;
    const cx = Math.floor((sec * (1.2 + j * 0.6) + j * 23) % (w + cw + 6)) - cw - 3;
    const cy = 8 + j * 11;
    const a = Math.max(0.6, Math.min(0.95, cover + 0.2) * (0.6 + 0.4 * light));
    const lit = light > 0.4 ? [244, 246, 248] : [70, 78, 104], shade = light > 0.4 ? [198, 208, 222] : [46, 52, 74];
    rows.forEach((row, dj) => { for (let di = 0; di < cw; di++) if (row[di] !== '.') put(cx + di, cy + dj, row[di] === '=' ? shade : lit, a); });
  });
  // the lawn at the top of the window well, and the dark of the well
  const lawn = mixa([14, 26, 16], wet ? [52, 84, 44] : [62, 98, 46], light), blade = mixa([22, 40, 22], wet ? [74, 112, 58] : [90, 132, 64], light);
  for (let i = 0; i < w; i++) {
    const tip = h - 9 - ((Math.floor(i / 2) * 7) % 3);
    for (let j = tip; j < h - 4; j++) put(i, j, j === tip ? blade : lawn);
  }
  const well = mixa([8, 12, 8], [40, 58, 32], light);
  for (let j = h - 4; j < h; j++) for (let i = 0; i < w; i++) put(i, j, well);
  if (kind === 'fog') for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) put(i, j, [223, 228, 232], 0.55 * (0.4 + 0.6 * light) * (BAYER[j % 4][i % 4] < 12 ? 1 : 0.6));
  if (kind === 'snow') for (let j = 0; j < 22; j++) {
    const hh = hash(j + 40), sp = 8 + (hh % 7);
    put(((hh >>> 5) % w) + Math.sin(sec + j) * 1.5, ((sec * sp + (hh % 60)) % (h + 4)) - 2, [255, 255, 255], 0.9);
  }
  if (wet) for (let j = 0; j < (kind === 'storm' ? 30 : 18); j++) {
    const hh = hash(j + 90), sp = 70 + (hh % 40);
    const yy = Math.round(((sec * sp + (hh % 90)) % (h + 10)) - 8), xx = (hh >>> 6) % w;
    for (let k = 0; k < 4; k++) put(xx - Math.floor(k / 3), yy + k, [200, 216, 232], 0.5);
  }
  // rain running down the glass: drops that gather, then run, leaving a trail
  if (wet) DROPS.forEach((d) => {
    const u = (sec / d.period + d.off) % 1;
    const run = u < 0.55 ? 0 : (u - 0.55) / 0.45;
    const yy = Math.round(d.y0 + run * run * (h - d.y0));
    for (let j = d.y0; j < yy; j++) put(d.x, j, [232, 242, 250], 0.3);
    put(d.x, yy, [238, 246, 252], 0.8); put(d.x, yy - 1, [238, 246, 252], 0.45);
  });
  const flash = kind === 'storm' && Math.floor(sec * 2) % 23 === 0;
  const img = c.createImageData(w, h);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const o = (j * w + i) * 3, q = (j * w + i) * 4;
    if (!glass(i, j)) continue;
    for (let k = 0; k < 3; k++) img.data[q + k] = flash ? px[o + k] + (255 - px[o + k]) * 0.5 : px[o + k];
    img.data[q + 3] = 255;
  }
  c.putImageData(img, 0, 0);
}
const hash = (n: number) => { let h = (n * 2654435761) >>> 0; h ^= h >>> 15; h = Math.imul(h, 2246822519) >>> 0; return (h ^ (h >>> 13)) >>> 0; };
const STARS = Array.from({ length: 14 }, (_, j) => [(hash(j + 3) % 1000) / 1000, (hash(j + 70) % 1000) / 1000]);
const DROPS = Array.from({ length: 9 }, (_, j) => { const h = hash(j * 7 + 11); return { x: 2 + (h % 36), y0: 6 + ((h >>> 7) % 40), period: 3 + ((h >>> 3) % 5), off: ((h >>> 11) % 100) / 100 }; });

/** The grandfather clock's dial and its pendulum, crisp at any zoom. */
function ClockFace() {
  const c = T.clock as { dial: number[]; pivot: number[]; len: number; bob: number; glass: number[] };
  const [dx, dy, dr] = c.dial;
  const [hh, mm, ss] = eastern(new Date());
  const ms = Date.now() % 1000;
  const minA = ((mm + ss / 60) / 60) * Math.PI * 2;
  const hrA = (((hh % 12) + mm / 60) / 12) * Math.PI * 2;
  // the pendulum, in whole dots and inside the trunk's glass: hung from the glass's top, the bob swinging two dots each
  // way (one beat a second), never over the case
  const [gx, gy, gw, gh] = c.glass;
  const cx = gx + Math.floor(gw / 2) - 1, len = gh - 8, by = gy + len;
  const sw = Math.round(Math.sin((ss + ms / 1000) * Math.PI) * 2.4);
  const rod = Array.from({ length: len - 2 }, (_, j) => [cx + Math.round((sw * j) / len), gy + j]);
  const BOB = [[-1, 3], [-2, 5], [-2, 5], [-2, 5], [-1, 3]];
  return (
    <svg className="library-clock" shapeRendering="crispEdges" style={{ left: dx - dr - 1, top: dy - dr - 1, width: 2 * dr + 2, height: gy + gh - (dy - dr - 1), zIndex: 8 }} viewBox={`${dx - dr - 1} ${dy - dr - 1} ${2 * dr + 2} ${gy + gh - (dy - dr - 1)}`}>
      <circle cx={dx} cy={dy} r={dr - 0.2} fill="#f2ead6" stroke="#b89848" strokeWidth={0.5} />
      <circle cx={dx} cy={dy} r={dr - 2.2} fill="none" stroke="#d8ccb0" strokeWidth={0.25} />
      {Array.from({ length: 12 }, (_, k) => { const a = (k / 12) * Math.PI * 2; return <line key={k} x1={dx + Math.sin(a) * (dr - 1.6)} y1={dy - Math.cos(a) * (dr - 1.6)} x2={dx + Math.sin(a) * (dr - (k % 3 ? 0.9 : 0.5))} y2={dy - Math.cos(a) * (dr - (k % 3 ? 0.9 : 0.5))} stroke="#2a2018" strokeWidth={k % 3 ? 0.35 : 0.6} />; })}
      <line x1={dx} y1={dy} x2={dx + Math.sin(hrA) * (dr * 0.5)} y2={dy - Math.cos(hrA) * (dr * 0.5)} stroke="#1a1410" strokeWidth={0.8} strokeLinecap="round" />
      <line x1={dx} y1={dy} x2={dx + Math.sin(minA) * (dr * 0.8)} y2={dy - Math.cos(minA) * (dr * 0.8)} stroke="#1a1410" strokeWidth={0.5} strokeLinecap="round" />
      <circle cx={dx} cy={dy} r={0.6} fill="#c9a13a" />
      {/* the pendulum, behind the trunk's glass */}
      <rect x={gx} y={gy} width={gw} height={gh} fill="#1e140c" />
      {rod.map(([x, y]) => <rect key={y} x={x} y={y} width={1} height={1} fill="#b8a060" />)}
      {BOB.map(([o, n], j) => <rect key={`b${j}`} x={cx + sw + o} y={by - 2 + j} width={n} height={1} fill={j === 4 ? '#9a7418' : '#d8b048'} />)}
      <rect x={cx + sw - 1} y={by - 1} width={1} height={1} fill="#fff0b0" />
      <rect x={cx + sw - 2} y={by} width={1} height={2} fill="#9a7418" opacity={0.6} />
      <rect x={gx + 1} y={gy + 1} width={1} height={9} fill="#fff" opacity={0.14} />
    </svg>
  );
}

// ── the chessmen ──
const PIECE_AT = 'pnbrqk';
const isWhite = (p: string) => p !== '.' && p === p.toUpperCase();
/** One piece, from the house's chess sheet (the same men as the game table upstairs). */
function Man({ p, cls = '' }: { p: string; cls?: string }) {
  return <i className={`library-pc ${cls}`} title={`${isWhite(p) ? 'White' : 'Black'} ${PIECE_NAME[p.toLowerCase()]}`} style={{ backgroundPosition: `${PIECE_AT.indexOf(p.toLowerCase()) * 20}% ${isWhite(p) ? 0 : 100}%` }} />;
}

/** The position, small, on the table's inlaid board: every man standing on his square (pixel men on the board as
 *  drawn, the last move's two squares lit). */
function MiniBoard({ g, z }: { g: ChessView | null; z: number }) {
  const [bx, by, bw, bh] = CHESS.board;
  const sw = bw / 8, sh = bh / 8;
  const board = g?.board ?? START;
  return (
    <div className="library-mini" style={{ left: bx, top: by - 3, width: bw, height: bh + 3, zIndex: z }}>
      {g?.last?.map((sq) => <i key={`l${sq}`} className="library-minilit" style={{ left: (sq & 7) * sw, top: 3 + (sq >> 3) * sh, width: sw, height: sh }} />)}
      {Array.from(board).map((p, i) => (p === '.' ? null : (
        <i key={i} className="library-man" style={{ left: (i & 7) * sw + 1, top: 3 + (i >> 3) * sh + sh - MH, width: MW, height: MH, backgroundPositionX: -((isWhite(p) ? 0 : 6) + PIECE_AT.indexOf(p.toLowerCase())) * MW }} />
      )))}
    </div>
  );
}
const START = 'rnbqkbnrpppppppp................................PPPPPPPPRNBQKBNR';
const [MW, MH] = T.sheets.men as number[];
const [BW, BSQ, BFR] = T.sheets.board as number[];

/** A game in the room's place: over the whole of the room's panel (the house's .gr-overlay, as the arcade machine's and
 *  the casino's games are), scaled up to fill it. */
function Full({ children }: { children: ReactNode }) {
  return createPortal(
    <div className="gr-overlay library-full" onClick={(e) => e.stopPropagation()} onPointerDown={(e) => e.stopPropagation()}>
      <div className="gr-box library-fullbox"><Fit>{children}</Fit></div>
    </div>,
    document.querySelector('.main-view') ?? document.body,
  );
}
/** Scales what it holds to fill the space it is given (keeping its shape), centred. */
function Fit({ children }: { children: ReactNode }) {
  const outer = useRef<HTMLDivElement>(null), inner = useRef<HTMLDivElement>(null);
  const [fit, setFit] = useState({ k: 1, w: 0, h: 0 });
  useLayoutEffect(() => {
    const o = outer.current, i = inner.current;
    if (!o || !i) return;
    const go = () => {
      const w = i.offsetWidth, h = i.offsetHeight;
      if (!w || !h || !o.clientWidth || !o.clientHeight) return;
      const k = Math.max(0.6, Math.min(o.clientWidth / w, o.clientHeight / h, 8));
      setFit((f) => (Math.abs(f.k - k) < 0.005 && f.w === w && f.h === h ? f : { k, w, h }));
    };
    const ro = new ResizeObserver(go);
    ro.observe(o); ro.observe(i); go();
    return () => ro.disconnect();
  }, []);
  return (
    <div ref={outer} className="library-fit">
      <div className="library-fitbox" style={{ width: fit.w * fit.k, height: fit.h * fit.k }}>
        <div ref={inner} className="library-fitin" style={{ transform: `scale(${fit.k})` }}>{children}</div>
      </div>
    </div>
  );
}

/** Up from the chess table: the chair given up, and a step off it (to where one walks up to sit in it). */
function leaveTable(chair: number) {
  send({ t: 'fit', id: ID, op: 'leave' });
  const q = SEATS[CHESS.seats[chair]];
  if (mySeat() === CHESS.seats[chair]) send({ t: 'place', place: 'here', x: q.ax, y: q.ay });
}

/** Chess, in the room's place: the board close up (turned round for whoever has Black), whose move, the men taken, the
 *  last move, check, promotion, the moves so far, and the buttons (resign, offer a draw, play again, leave). */
function ChessPanel({ st, me, seated, onClose }: { st: Library; me: string; seated: boolean[]; onClose: () => void }) {
  const tb = st.table, g = tb.game;
  const side = tb.sides.indexOf(me);
  const colour = side >= 0 ? colourOf(tb, side) : -1;
  const [sel, setSel] = useState(-1);
  const [promo, setPromo] = useState<[number, number] | null>(null);
  useEffect(() => { setSel(-1); setPromo(null); }, [g?.ply, g?.end]);
  const users = useStore.getState().users;
  const who = (c: number) => { const ch = chairOf(tb, c); return tb.sides[ch] ? users[tb.sides[ch]!]?.name ?? tb.names[ch] : ''; };
  const away = (c: number) => { const u = tb.sides[chairOf(tb, c)]; return !!u && useStore.getState().presence[u]?.floor !== ID; };
  const myTurn = !!g && !g.end && colour >= 0 && g.turn === colour && !!tb.sides[0] && !!tb.sides[1];
  const flip = colour === 1;
  const board = g?.board ?? START;
  const goes = myTurn && sel >= 0 ? g!.legal[String(sel)] ?? [] : [];
  // the king in check (the side to move), or, after a mate, the king mated (the loser's)
  const mated = g?.end?.text === 'Checkmate' && g.end.winners.length ? (g.end.winners[0] === 0 ? 'k' : 'K') : '';
  const checkSq = mated ? board.indexOf(mated) : g?.check && !g.end ? board.indexOf(g.turn === 1 ? 'k' : 'K') : -1;
  const click = (sq: number) => {
    if (!g || !myTurn) return;
    const p = board[sq];
    if (p !== '.' && isWhite(p) === (colour === 0)) { setSel(sel === sq ? -1 : sq); setPromo(null); return; }
    if (sel >= 0 && goes.includes(sq)) {
      const pawn = board[sel].toLowerCase() === 'p';
      if (pawn && (sq >> 3 === 0 || sq >> 3 === 7)) { setPromo([sel, sq]); return; }
      send({ t: 'fit', id: ID, op: 'move', from: sel, to: sq });
      setSel(-1);
    }
  };
  const sit = (c: number) => {
    const ch = chairOf(tb, c), n = CHESS.seats[ch];
    if (seated[n] && mySeat() !== n) { send({ t: 'fit', id: ID, op: 'join', side: ch }); return; }
    sitAt(n);
    onClose();
  };
  const taken = (wht: boolean) => Array.from(g?.taken ?? '').filter((p) => isWhite(p) === wht);
  let say = '';
  if (!g) say = tb.sides[0] || tb.sides[1] ? 'Waiting for somebody to sit down opposite.' : 'Sit in one of the two chairs to play. The colours change round after each game.';
  else if (g.end) say = `${g.end.text}${g.end.winners.length ? `: ${who(g.end.winners[0]) || (g.end.winners[0] ? 'Black' : 'White')} wins.` : '.'}`;
  else if (!tb.sides[0] || !tb.sides[1]) say = 'The game waits on the table for its other player.';
  else if (myTurn) say = g.check ? 'Get your king out of it.' : sel >= 0 ? 'Now pick a square (the dots).' : 'Your move: pick a piece.';
  else if (colour >= 0) say = `${who(g.turn) || (g.turn ? 'Black' : 'White')} is thinking${g.check ? ': check!' : '.'}`;
  else say = `${g.turn ? 'Black' : 'White'} (${who(g.turn) || 'nobody'}) to move${g.check ? ', in check' : ''}.`;
  const offerMine = g?.offer !== null && g?.offer !== undefined && g.offer === colour;
  const offerTheirs = g?.offer !== null && g?.offer !== undefined && colour >= 0 && g.offer !== colour;
  const bar = (c: number) => (
    <div className={`library-cv-side${g && !g.end && g.turn === c ? ' turn' : ''}`}>
      {tb.sides[chairOf(tb, c)] && users[tb.sides[chairOf(tb, c)]!] ? <span className="library-cv-face"><Avatar user={users[tb.sides[chairOf(tb, c)]!]} size={11} /></span> : null}
      <i className="library-cv-tk"><Man p={c ? 'k' : 'K'} /></i>
      <span className="nm">{who(c) || <em>empty chair</em>}{away(c) && g && !g.end ? ' (away)' : ''}</span>
      <span className="library-cv-taken">{taken(c === 1).map((p, k) => <i key={k} className="library-cv-tk small"><Man p={p} /></i>)}</span>
      {colour < 0 && (!tb.sides[chairOf(tb, c)] || (away(c) && now() - tb.seen[chairOf(tb, c)] >= TAKE_MS)) && (
        <button type="button" onClick={() => sit(c)}>{tb.sides[chairOf(tb, c)] ? 'Take over' : 'Sit here'}</button>
      )}
    </div>
  );
  const log = g?.log ?? [];
  const pairs: string[] = [];
  const first = (g?.ply ?? 0) - log.length;
  for (let k = 0; k < log.length; k++) {
    const ply = first + k;
    if (ply % 2 === 0 || k === 0) pairs.push(`${Math.floor(ply / 2) + 1}.${ply % 2 ? '..' : ''} ${log[k]}`);
    else pairs[pairs.length - 1] += ` ${log[k]}`;
  }
  return (
    <Full>
      <div className="library-cv">
        <div className="library-cv-left">
          {bar(flip ? 0 : 1)}
          <div className="library-cv-board" style={{ width: BW, height: BW }}>
            {Array.from({ length: 64 }, (_, d) => {
              const sq = flip ? 63 - d : d;
              const p = board[sq];
              const cls = ['library-cv-sq'];
              if (g?.last && (g.last[0] === sq || g.last[1] === sq)) cls.push('last');
              if (sq === sel) cls.push('sel');
              if (sq === checkSq) cls.push('check');
              if (myTurn && p !== '.' && isWhite(p) === (colour === 0) && g!.legal[String(sq)]) cls.push('mine');
              if (goes.includes(sq)) cls.push(p === '.' ? 'go' : 'hit');
              return (
                <div key={sq} className={cls.join(' ')} style={{ left: BFR + (d & 7) * BSQ, top: BFR + (d >> 3) * BSQ, width: BSQ, height: BSQ }} onClick={() => click(sq)} title={squareName(sq)}>
                  {p !== '.' && <Man p={p} />}
                </div>
              );
            })}
            {promo && (
              <div className="library-cv-promo">
                <span>Promote to</span>
                {'qrbn'.split('').map((k) => (
                  <button key={k} type="button" title={PIECE_NAME[k]} onClick={() => { send({ t: 'fit', id: ID, op: 'move', from: promo[0], to: promo[1], promo: k }); setPromo(null); setSel(-1); }}>
                    <Man p={colour === 0 ? k.toUpperCase() : k} />
                  </button>
                ))}
              </div>
            )}
          </div>
          {bar(flip ? 1 : 0)}
        </div>
        <div className="library-cv-right">
          <header>
            <b>Chess</b>
            <button type="button" className="back" onClick={onClose} title="Back to the library (Esc)">Back to the library</button>
          </header>
          <p className="library-cv-status">{g?.check && !g.end ? <strong>Check! </strong> : null}{say}</p>
          <div className="library-cv-log">{pairs.length ? pairs.slice(-14).map((t, k) => <span key={k}>{t}</span>) : <em>No moves yet.</em>}</div>
          <div className="library-cv-row">
            {offerTheirs && g && !g.end && <>
              <button type="button" onClick={() => send({ t: 'fit', id: ID, op: 'accept' })}>Accept the draw</button>
              <button type="button" className="off" onClick={() => send({ t: 'fit', id: ID, op: 'decline' })}>Play on</button>
            </>}
            {side >= 0 && g && !g.end && !offerTheirs && <button type="button" disabled={offerMine} onClick={() => send({ t: 'fit', id: ID, op: 'offer' })}>{offerMine ? 'Draw offered' : 'Offer a draw'}</button>}
            {side >= 0 && g && !g.end && <button type="button" onClick={() => { if (window.confirm('Resign this game?')) send({ t: 'fit', id: ID, op: 'resign' }); }}>Resign</button>}
            {side >= 0 && g && !g.end && away(1 - colour) && now() - tb.seen[chairOf(tb, 1 - colour)] >= TAKE_MS && (
              <button type="button" title="They have been gone a while: put the men back, with no result" onClick={() => send({ t: 'fit', id: ID, op: 'close' })}>Clear the board</button>
            )}
            {side >= 0 && g?.end && tb.sides[0] && tb.sides[1] && <button type="button" onClick={() => send({ t: 'fit', id: ID, op: 'again' })}>Play again</button>}
            {side >= 0 && <button type="button" className="off" onClick={() => { leaveTable(side); onClose(); }} title={g && !g.end && g.ply >= 2 ? 'Leaving resigns the game' : 'Give up your chair'}>{g && !g.end && g.ply >= 2 ? 'Leave (resigns)' : 'Leave the table'}</button>}
          </div>
          <p className="library-cv-tip">{colour >= 0 ? `You have ${colour ? 'Black' : 'White'}.` : 'Watching.'} Wins and losses go on the brass plaque by the table.</p>
        </div>
      </div>
    </Full>
  );
}
