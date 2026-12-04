// The soccer field (scripts/basement/soccer.py draws it; server/basement/soccer.ts keeps the ball, the sides, the match
// and the records; the pitch's numbers and the ball itself are in ./soccer-logic.ts, the same on both).
//
// Click the red or the blue bib crate at the halfway line to walk over and join that side; then W A S D (or the arrow
// keys) run, and Space kicks: held, it winds up (and past full it falls away again: too long and it is a scuff), let
// go, the ball goes the way you face, a hard one off the ground and a very hard one over the bar unless it has room to
// come down. Run into the ball to take it; with it at your feet you dribble; run into somebody else's to knock it
// loose. In your own box you are the keeper: you reach further and hold anything. K kicks off a match once there is
// somebody on each side; L leaves the pitch.
//
// I am moved on this page, a frame at a time, and say where I am eight times a second; everybody else glides between
// the places their pages send. The ball is worked out here from where the server last put it (stepBall, as the server
// does), and drawn at its dribbler's feet when somebody has it. Drawn over the picture besides: a ring under each
// player in their side's colour and their name, the power of my kick as I wind it up, the scores and the clock on the
// scoreboard, the corner flags flying, a GOAL! and the result, the night (the floodlights' pools let through the dark).
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, MouseEvent as ReactMouseEvent, PointerEvent as ReactPointerEvent } from 'react';
import { hooks, send, toast, useStore } from '../store';
import { drawn } from './index';
import type { FitPose, FitProps } from './index';
import { daylight } from './outside.tsx';
import { kit } from './yardkit.tsx';
import { atRest, ballAt, blocked, clock, CX, CY, NEAR, dribbleAt, faceOf, GOAL_MS, ID, inOwnBox, KEEPER_REACH, KEEPER_Z, kickVel, MATCH_MS, power, PX0, PX1, REACH_Z,
  RUN, STEP_MS, stepBall, TACKLE, TEAM_COLOUR, TEAM_NAME, TO_WIN, TOUCH, TURN, WINDING, WITH_BALL, wd, YS } from './soccer-logic';
import type { Ball, Field, Snap, Team } from './soccer-logic';
import { LAYOUT } from './soccer.gen';
import './soccer.css';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats;
const [CELL, FRAMES] = T.sheets.ball as number[];
const SEND_MS = 125;                     // (eight a second: the server takes at most 120 messages a person in ten seconds, all told)
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const myId = () => useStore.getState().me?.id ?? '';
const nameOf = (id: string) => useStore.getState().users[id]?.name ?? 'Somebody';
const field = () => useStore.getState().fits[ID] as Field | undefined;

/** How far my clock is ahead of the server's. */
let skew = 0;
const serverNow = () => Date.now() - skew;

// ── me, playing ──
const me = {
  on: false, team: 'r' as Team, x: 0, y: 0, a: 0, moving: false, keys: new Set<string>(), touch: new Set<string>(),
  /** Space went down at (performance.now()), or 0 */
  wind: 0,
  sent: 0, placed: 0, claimAt: 0, tackleAt: 0, frozenTill: 0, askC: false, askT: false,
  /** just off the pitch: stood where I was for a moment, while the room catches up */
  offAt: null as null | { x: number; y: number }, offUntil: 0,
};
if (import.meta.env.DEV) (window as unknown as { soccerMe: typeof me }).soccerMe = me;      // (for trying it out from the console)

// ── the ball, as this page knows it: where the server last put it (its clock), moved on here a step at a time ──
const ball = {
  snap: null as (Snap & { own: string | null; lt: string | null }) | null,
  sim: null as Ball | null, simT: 0,
  /** I asked for it just now (performance.now()): drawn at my feet till the server says */
  mine: 0,
  roll: 0, lastX: 0, lastY: 0,
};
function takeSnap(b: Field['ball'] | undefined) {
  if (!b) return;
  ball.snap = b;
  ball.sim = { x: b.x, y: b.y, z: b.z, vx: b.vx, vy: b.vy, vz: b.vz, net: b.net };
  ball.simT = b.t;
  if (b.own === myId() || (b.own && b.own !== myId())) ball.mine = 0;
}
/** The loose ball now (null while somebody has it at their feet). */
function looseBall(): Ball | null {
  const s = ball.snap;
  if (!s || s.own) return null;
  const now = serverNow();
  if (!ball.sim || now - ball.simT > 3000 || now < ball.simT - 50) { ball.sim = ballAt(s, now); ball.simT = now; return ball.sim; }
  while (ball.simT + STEP_MS <= now && !atRest(ball.sim)) { stepBall(ball.sim); ball.simT += STEP_MS; }
  if (atRest(ball.sim)) ball.simT = now;
  return ball.sim;
}

// ── everybody else: the places their pages sent, by their clocks, and how far behind mine those run ──
type Sample = { t: number; x: number; y: number; a: number; m: number };
const remote = new Map<string, { s: Sample[]; off: number; at?: { x: number; y: number; a: number } }>();
const DELAY = 150;
function remoteAt(uid: string): Sample | null {
  const r = remote.get(uid);
  if (!r) return null;
  if (!r.s.length) return r.at ? { t: 0, x: r.at.x, y: r.at.y, a: r.at.a, m: 0 } : null;
  const at = performance.now() - r.off - DELAY, s = r.s;
  if (at <= s[0].t) return s[0];
  for (let i = s.length - 1; i > 0; i--) {
    if (s[i - 1].t <= at) {
      const a = s[i - 1], b = s[i];
      if (at >= b.t) return { ...b, m: at - b.t < 300 ? b.m : 0 };
      const u = (at - a.t) / Math.max(1, b.t - a.t);
      let da = b.a - a.a;
      da = ((da + Math.PI) % (Math.PI * 2) + Math.PI * 2) % (Math.PI * 2) - Math.PI;
      return { t: at, x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u, a: a.a + da * u, m: b.m };
    }
  }
  return s[s.length - 1];
}
/** Where a player is drawn just now, and which way they face. */
function playerAt(uid: string): { x: number; y: number; a: number; m: boolean } | null {
  if (uid === myId() && me.on) return { x: me.x, y: me.y, a: me.a, m: me.moving };
  const p = remoteAt(uid);
  if (p) return { x: p.x, y: p.y, a: p.a, m: !!p.m };
  const w = field()?.where?.[uid];
  return w ? { x: w[0], y: w[1], a: w[2], m: false } : null;
}

/** Things that happen, for the room to show: a goal (which side, when), the last kick's power, a woodwork clang. */
const flash = { goalAt: 0, goalTeam: 'r' as Team, goalText: '', whistleAt: 0, note: '', noteAt: 0 };
hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.state?.now) { skew = Date.now() - d.state.now; takeSnap(d.state.ball); }
  const mine = myId();
  switch (d.op) {
    case 'pos': {
      if (d.by === mine) return;
      let r = remote.get(d.by);
      const now = performance.now();
      if (!r) { r = { s: [], off: now - Number(d.at) }; remote.set(d.by, r); }
      const t = Number(d.at), last = r.s[r.s.length - 1];
      if (last && t <= last.t) return;
      if (last && Math.hypot(Number(d.x) - last.x, Number(d.y) - last.y) > 60) r.s = [];     // (put somewhere: there at once)
      r.off = Math.min(r.off + 0.5, now - t);
      r.at = undefined;
      r.s.push({ t, x: Number(d.x), y: Number(d.y), a: Number(d.a), m: Number(d.m) || 0 });
      if (r.s.length > 12) r.s.shift();
      return;
    }
    case 'ball': {
      takeSnap(d.b);
      if (d.ev === 'kick') sound(Number(d.p) > 0.7 ? 'thump' : 'kick');
      else if (d.ev === 'post' || d.ev === 'bar') sound('clang');
      else if (d.ev === 'tackle') sound('tackle');
      else if (d.ev === 'save') { sound('save'); flash.note = `Saved by ${nameOf(String(d.by))}!`; flash.noteAt = performance.now(); }
      else if (d.ev === 'in') sound('net');
      else if (d.ev === 'touch' && d.by !== mine) sound('touch');
      return;
    }
    case 'place': {                                             // lined up for a kick-off
      const pos = d.pos as Record<string, [number, number, number]>;
      for (const [uid, [x, y, a]] of Object.entries(pos ?? {})) {
        if (uid === mine) { me.x = x; me.y = y; me.a = a; me.frozenTill = performance.now() + 400; me.sent = 0; }
        else remote.set(uid, { s: [], off: remote.get(uid)?.off ?? 0, at: { x, y, a } });
      }
      return;
    }
    case 'goal': flash.goalAt = performance.now(); flash.goalTeam = d.team; flash.goalText = String(d.text ?? ''); sound('goal'); return;
    case 'whistle': flash.whistleAt = performance.now(); sound(d.kind === 'full' ? 'full' : 'whistle'); return;
    case 'out': sound('whistleShort'); return;
    case 'note': if (d.text) toast(String(d.text)); return;
  }
});

// ── sounds ──
const LOUD = 0.3;
function sound(what: 'kick' | 'thump' | 'touch' | 'clang' | 'tackle' | 'save' | 'net' | 'goal' | 'whistle' | 'whistleShort' | 'full') {
  const k = kit(ID, true);
  if (!k) return;
  const t = k.now;
  if (what === 'kick' || what === 'thump') { k.tone(t, what === 'thump' ? 150 : 190, 60, 0.09, 0.5 * LOUD, 'sine'); k.burst(t, 0.05, 'lowpass', 900, 0.5 * LOUD); }
  else if (what === 'touch') k.burst(t, 0.04, 'lowpass', 600, 0.25 * LOUD);
  else if (what === 'tackle') { k.burst(t, 0.07, 'lowpass', 500, 0.45 * LOUD); k.burst(t + 0.05, 0.04, 'bandpass', 1400, 0.2 * LOUD); }
  else if (what === 'clang') { k.tone(t, 1180, 1100, 0.5, 0.12 * LOUD, 'triangle'); k.tone(t, 1770, 1700, 0.35, 0.06 * LOUD, 'sine'); k.burst(t, 0.03, 'highpass', 3000, 0.2 * LOUD); }
  else if (what === 'save') { k.burst(t, 0.06, 'lowpass', 700, 0.5 * LOUD); k.burst(t + 0.02, 0.6, 'bandpass', 900, 0.12 * LOUD); }
  else if (what === 'net') k.burst(t, 0.3, 'highpass', 1800, 0.25 * LOUD);
  else if (what === 'goal') { k.burst(t + 0.1, 1.6, 'bandpass', 1000, 0.35 * LOUD); k.burst(t + 0.3, 1.2, 'bandpass', 1700, 0.18 * LOUD); }
  else if (what === 'whistle' || what === 'whistleShort' || what === 'full') {
    const n = what === 'full' ? 3 : 1, len = what === 'whistleShort' ? 0.18 : 0.42;
    for (let i = 0; i < n; i++) { const s = t + i * 0.55; k.tone(s, 2950, 2800, len, 0.07 * LOUD, 'sine'); k.tone(s, 3080, 2950, len, 0.05 * LOUD, 'square'); }
  }
}

// ── how the room moves and draws people here ──
/** A player is wherever their page has run them (mine: this page), not walked along the paths. */
export function steer(uid: string) {
  if (uid === myId()) {
    if (me.on) return { x: me.x, y: me.y, moving: me.moving };
    if (me.offAt && performance.now() < me.offUntil) return me.offAt;
    return null;
  }
  const f = field();
  if (!f?.teams[uid]) return null;
  const p = playerAt(uid);
  return p ? { x: p.x, y: p.y, moving: p.m } : null;
}
/** Players run (drawn walking the way they face, quicker), stand facing that way, and cheer a goal for their side. */
export function pose(uid: string): FitPose | null {
  const f = field();
  const team = f?.teams[uid];
  if (!team || (uid === myId() && !me.on)) return null;
  const p = playerAt(uid);
  if (!p) return null;
  if (performance.now() - flash.goalAt < 2600 && flash.goalTeam === team) return { row: 'cheer', first: 0, frames: 4, ms: 110 };
  const row = `walk_${faceOf(p.a)}` as FitPose['row'];
  return p.m ? { row, first: 0, frames: 4, ms: 85 } : { row, first: 1, frames: 1, ms: 1000 };
}

const SAYS: Record<number, string> = {};
(T.stand as number[]).forEach((n) => { SAYS[n] = 'Sit in the stand'; });
(T.dugouts.r as number[]).forEach((n) => { SAYS[n] = 'Sit on the red bench'; });
(T.dugouts.b as number[]).forEach((n) => { SAYS[n] = 'Sit on the blue bench'; });
(T.bench as number[]).forEach((n) => { SAYS[n] = 'Sit on the bench by the drinks'; });
export const says = (seat: number) => SAYS[seat];

// ── the page ──
const DUSK_OVER = 3;
const WAYS: Record<string, [number, number]> = { w: [0, -1], arrowup: [0, -1], s: [0, 1], arrowdown: [0, 1], a: [-1, 0], arrowleft: [-1, 0], d: [1, 0], arrowright: [1, 0] };
const CRATES = T.crates as Record<Team, { hit: number[]; at: number[] }>;
/** A turn about for walking to a crate (the same place twice would not walk me anywhere). */
let nudge = 0;
/** How many full-size rooms of this scene are up just now. */
let fullRooms = 0;
const SCORE = T.score as { panels: number[][]; clock: number[]; strip: number[]; box: number[]; z: number; lamp: number[] };

export function Room({ layout, mini }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Field | undefined;
  const meU = useStore((s) => s.me);
  const users = useStore((s) => s.users);
  const mine = useStore((s) => (s.me ? s.presence[s.me.id] : undefined));
  const [light, setLight] = useState(() => daylight(new Date()));
  const [, tick] = useState(0);
  const [panel, setPanel] = useState(false);
  const [want, setWant] = useState<Team | ''>('');
  const ballEl = useRef<HTMLElement>(null);
  const shadowEl = useRef<HTMLElement>(null);
  const meterEl = useRef<HTMLElement>(null);
  const ringEls = useRef(new Map<string, HTMLElement>());
  const tagEls = useRef(new Map<string, HTMLElement>());
  const myTeam = st && meU ? st.teams[meU.id] : undefined;
  const playing = !!myTeam;

  useEffect(() => {
    const t = window.setInterval(() => tick((n) => n + 1), 250);
    const l = window.setInterval(() => setLight(daylight(new Date())), 30_000);
    return () => { window.clearInterval(t); window.clearInterval(l); };
  }, []);
  useEffect(() => { takeSnap(field()?.ball); }, [!!st]);
  const dusk = Math.min(0.84, (1 - light) * 0.84), night = 1 - light;
  const lit = dusk > 0.05;
  useEffect(() => {
    const c = [42, 74, 44].map((v, i) => Math.round(v + ([8, 14, 34][i] - v) * dusk));
    document.documentElement.style.setProperty('--soccer-bg', `rgb(${c.join(',')})`);
    return () => { document.documentElement.style.removeProperty('--soccer-bg'); };
  }, [dusk]);

  // joining: a crate clicked, I walk over to it, then ask for that side
  useEffect(() => {
    if (!want || mini) return;
    const to = CRATES[want].at;
    const id = window.setInterval(() => {
      const p = drawn.get(myId());
      if (p && Math.hypot(p.x - to[0], (p.y - to[1]) / YS) < NEAR) {
        window.clearInterval(id);
        send({ t: 'fit', id: ID, op: 'join', team: want, x: Math.round(p.x), y: Math.round(p.y) });
        setWant('');
      }
    }, 150);
    const give = window.setTimeout(() => setWant(''), 20_000);
    return () => { window.clearInterval(id); window.clearTimeout(give); };
  }, [want, mini]);
  const crate = (t: Team) => {
    if (myTeam === t) { send({ t: 'fit', id: ID, op: 'leave' }); return; }
    const p = drawn.get(myId()), to = CRATES[t].at;
    if (p && Math.hypot(p.x - to[0], (p.y - to[1]) / YS) < NEAR) { send({ t: 'fit', id: ID, op: 'join', team: t, x: Math.round(p.x), y: Math.round(p.y) }); return; }
    // (a dot either side, turn about: the same place again as last time would not walk me anywhere)
    if (!myTeam) send({ t: 'place', place: 'here', x: to[0] + (++nudge % 2), y: to[1] });
    else {
      // (changing sides: the bib off here, then over to the other crate for one, once off the pitch)
      send({ t: 'fit', id: ID, op: 'leave' });
      window.setTimeout(() => { send({ t: 'place', place: 'here', x: to[0] + (++nudge % 2), y: to[1] }); setWant(t); }, 400);
      return;
    }
    setWant(t);
  };

  // on a side (the server says): play; off it: stop, and stand where I was
  useEffect(() => {
    if (mini || !st) return;
    if (playing && !me.on) {
      const p = drawn.get(myId()), w = field()?.where?.[myId()];
      me.on = true; me.team = myTeam!;
      me.x = w?.[0] ?? p?.x ?? CX; me.y = w?.[1] ?? p?.y ?? CY;      // (where the server has me: it holds me to that) me.a = myTeam === 'r' ? 0 : Math.PI;
      me.keys.clear(); me.wind = 0; me.sent = 0; me.placed = performance.now();
      if (blocked(me.x, me.y)) { me.x = Math.max(PX0 + 6, Math.min(PX1 - 6, me.x)); me.y = Math.max(T.pitch.py0, Math.min(me.y, T.pitch.py1 + 10)); }
    } else if (playing && me.on) me.team = myTeam!;
    else if (!playing && me.on) {
      me.on = false; me.wind = 0; me.moving = false;
      me.offAt = { x: me.x, y: me.y }; me.offUntil = performance.now() + 300;
      const x = Math.round(me.x), y = Math.round(me.y);
      window.setTimeout(() => send({ t: 'place', place: 'here', x, y }), 120);
    }
  }, [playing, myTeam, mini, !!st]);
  // (off the pitch when the last full-size room here goes: the small one on the dashboard coming and going, or one room
  // swapped for another, leaves me be, whichever order they come and go in)
  useEffect(() => {
    if (mini) return;
    fullRooms++;
    return () => {
      fullRooms--;
      window.setTimeout(() => { if (!fullRooms) me.on = false; }, 0);
      // (gone from the field altogether, up the stairs or on the bus: off the pitch at once)
      window.setTimeout(() => {
        const s = useStore.getState(), p = s.me ? s.presence[s.me.id] : undefined, f = field();
        if (!fullRooms && s.me && f?.teams[s.me.id] && p && p.floor !== ID) send({ t: 'fit', id: ID, op: 'leave' });
      }, 1500);
    };
  }, [mini]);
  // (a page in the background draws no frames: still on the pitch, it says so now and then, or the server takes it off)
  useEffect(() => {
    if (!playing || mini) return;
    const id = window.setInterval(() => {
      const t = Date.now();
      if (!me.on || t - me.sent < 4000) return;
      me.sent = t;
      send({ t: 'fit', id: ID, op: 'pos', x: Math.round(me.x * 10) / 10, y: Math.round(me.y * 10) / 10, a: Math.round(me.a * 100) / 100, m: 0, at: t });
    }, 5000);
    return () => window.clearInterval(id);
  }, [playing, mini]);
  // walked off (up the stairs, on the bus): off the pitch
  useEffect(() => {
    if (!playing || mini || !mine) return;
    if (mine.floor !== ID) send({ t: 'fit', id: ID, op: 'leave' });
  }, [playing, mini, mine?.floor]);

  // the keys, while I play
  useEffect(() => {
    if (!playing || mini) return;
    const typing = (e: KeyboardEvent) => !!(e.target as HTMLElement | null)?.closest?.('input, textarea, select, [contenteditable]');
    const down = (e: KeyboardEvent) => {
      if (typing(e) || e.ctrlKey || e.metaKey || e.altKey) return;
      const key = e.key.toLowerCase();
      if (WAYS[key]) { me.keys.add(key); e.preventDefault(); e.stopPropagation(); return; }
      if (key === ' ') { e.preventDefault(); e.stopPropagation(); if (!e.repeat && !me.wind) windUp(); return; }
      if (e.repeat) return;
      if (key === 'k') { e.preventDefault(); send({ t: 'fit', id: ID, op: 'start' }); }
      else if (key === 'l' || key === 'escape') { if (key === 'escape' && panel) return; e.preventDefault(); send({ t: 'fit', id: ID, op: 'leave' }); }
    };
    const up = (e: KeyboardEvent) => {
      const key = e.key.toLowerCase();
      if (WAYS[key]) { me.keys.delete(key); e.preventDefault(); }
      if (key === ' ' && me.wind) { e.preventDefault(); release(); }
    };
    const blur = () => { me.keys.clear(); me.wind = 0; };
    window.addEventListener('keydown', down, true); window.addEventListener('keyup', up, true); window.addEventListener('blur', blur);
    return () => { window.removeEventListener('keydown', down, true); window.removeEventListener('keyup', up, true); window.removeEventListener('blur', blur); blur(); };
  }, [playing, mini, panel]);

  // the records' panel: shut by Esc, or a click anywhere but on it
  useEffect(() => {
    if (!panel) return;
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); setPanel(false); } };
    const down = (e: PointerEvent) => { const el = e.target as HTMLElement | null; if (!el?.closest?.('.soccer-panel, .soccer-boardhot')) setPanel(false); };
    window.addEventListener('keydown', key, true); window.addEventListener('pointerdown', down, true);
    return () => { window.removeEventListener('keydown', key, true); window.removeEventListener('pointerdown', down, true); };
  }, [panel]);

  // every frame: me moved, the ball, the rings and names, the meter
  useEffect(() => {
    let raf = 0, lastT = 0;
    const loop = (tm: number) => {
      raf = requestAnimationFrame(loop);
      if (mini && tm - lastT < 90) return;
      const dt = Math.min(0.1, (tm - (lastT || tm)) / 1000);
      lastT = tm;
      const f = field();
      if (!f) return;
      const meId = myId();
      const m = f.match;
      let b = looseBall();
      const owner = ball.snap?.own ?? null;
      if (me.on && !mini) {                                    // (only the room I am in moves me: not the small one on the dashboard too)
        let dx = 0, dy = 0;
        for (const k of [...me.keys, ...me.touch]) { const w = WAYS[k]; if (w) { dx += w[0]; dy += w[1]; } }
        const frozen = (m && m.phase === 'ready') || tm < me.frozenTill;
        const mineNow = owner === meId || (ball.mine && tm - ball.mine < 350);
        if ((dx || dy) && !frozen) {
          const want_ = Math.atan2(dy, dx);
          let da = want_ - me.a;
          da = ((da + Math.PI) % (Math.PI * 2) + Math.PI * 2) % (Math.PI * 2) - Math.PI;
          me.a += Math.sign(da) * Math.min(Math.abs(da), TURN * dt);
          const n = Math.hypot(dx, dy), sp = RUN * (mineNow ? WITH_BALL : 1) * (me.wind ? WINDING : 1) * dt;
          const nx = me.x + (dx / n) * sp, ny = me.y + (dy / n) * sp * YS;
          const stuck = blocked(me.x, me.y);                   // (somewhere I should not be: any way out will do)
          if (stuck || !blocked(nx, me.y)) me.x = nx;
          if (stuck || !blocked(me.x, ny)) me.y = ny;
          me.moving = true;
        } else me.moving = false;
        // the ball at my feet: ask for it; somebody else's (the other side's) at mine: knock it loose
        let claim = false, tk = false;
        const now = performance.now();
        const playOn = !(m && m.phase !== 'play') && !(f.dead && serverNow() < f.dead.until);
        const rsBlock = f.rs && serverNow() < f.rs.until && f.rs.team !== me.team;
        if (playOn && b && !owner && !(ball.mine && now - ball.mine < 350) && !b.net && !rsBlock && now - me.claimAt > 200) {
          const keeper = inOwnBox(me.team, me.x, me.y);
          if (b.z <= (keeper ? KEEPER_Z : REACH_Z) && wd(b.x - me.x, b.y - (me.y + 1)) < (keeper ? KEEPER_REACH : TOUCH)) { claim = true; me.claimAt = now; ball.mine = now; }
        }
        if (playOn && me.moving && owner && owner !== meId && f.teams[owner] && f.teams[owner] !== me.team && now - me.tackleAt > 700) {
          const o = playerAt(owner);
          if (o) { const q = dribbleAt(o.x, o.y, o.a); if (wd(q.x - me.x, q.y - (me.y + 1)) < TACKLE) { tk = true; me.tackleAt = now; } }
        }
        // (asked for with the next place I send: straight away, unless one went in the last few hundredths of a second)
        if (claim) me.askC = true;
        if (tk) me.askT = true;
        const t = Date.now();
        if ((me.askC || me.askT) ? t - me.sent > 60 : t - me.sent > (me.moving ? SEND_MS : 1000)) {
          me.sent = t;
          send({ t: 'fit', id: ID, op: 'pos', x: Math.round(me.x * 10) / 10, y: Math.round(me.y * 10) / 10, a: Math.round(me.a * 100) / 100, m: me.moving ? 1 : 0, at: t, ...(me.askC ? { c: 1 } : {}), ...(me.askT ? { tk: 1 } : {}) });
          me.askC = false; me.askT = false;
        }
        if (now - me.placed > 3000 && me.moving) {             // (now and then, where I am for the room, as at a restart)
          me.placed = now;
          send({ t: 'place', place: 'here', x: Math.round(me.x), y: Math.round(me.y) });
        }
      }
      // the ball: at its dribbler's feet (mine as I ask for it), or loose
      let bx = CX, by = CY, bz = 0;
      const ownerNow = owner ?? (ball.mine && tm - ball.mine < 350 ? meId : null);
      if (ownerNow) {
        const p = playerAt(ownerNow);
        if (p) { const q = dribbleAt(p.x, p.y, p.a); bx = q.x; by = q.y; }
        b = null;
      } else if (b) { bx = b.x; by = b.y; bz = b.z; }
      const moved = Math.hypot(bx - ball.lastX, (by - ball.lastY) / YS);
      if (moved < 30) ball.roll += moved;
      ball.lastX = bx; ball.lastY = by;
      const be = ballEl.current, se = shadowEl.current;
      if (be && se) {
        const fr = Math.floor(ball.roll / 2.2) % FRAMES;
        be.style.transform = `translate(${(bx - CELL / 2).toFixed(1)}px, ${(by - bz - CELL + 2).toFixed(1)}px)`;
        be.style.backgroundPosition = `${-fr * CELL}px 0`;
        be.style.zIndex = String(Math.round(by) + 1);
        const k = Math.max(0.35, 1 - bz / 50);
        se.style.transform = `translate(${(bx - 4).toFixed(1)}px, ${(by - 1.5).toFixed(1)}px) scale(${k.toFixed(2)})`;
        se.style.zIndex = String(Math.round(by));
      }
      // the rings under the players, their names
      for (const [uid, team] of Object.entries(f.teams)) {
        const ring = ringEls.current.get(uid), tag = tagEls.current.get(uid);
        const p = uid === meId ? (me.on ? { x: me.x, y: me.y } : null) : playerAt(uid);
        if (!p) continue;
        if (ring) { ring.style.transform = `translate(${(p.x - 7).toFixed(1)}px, ${(p.y - 2.5).toFixed(1)}px)`; ring.style.zIndex = String(Math.round(p.y) - 1); ring.dataset.team = team; }
        if (tag) { tag.style.transform = `translate(${p.x.toFixed(1)}px, ${(p.y - 52).toFixed(1)}px) translateX(-50%)`; tag.style.zIndex = String(Math.round(p.y) + 2); }
      }
      // my kick, winding up: a bar beside me that fills, and falls back if held too long
      const mt = meterEl.current;
      if (mt) {
        const on = me.on && !!me.wind;
        mt.style.opacity = on ? '1' : '0';
        if (on) {
          const pw = power(tm - me.wind);
          mt.style.transform = `translate(${(me.x + 9).toFixed(1)}px, ${(me.y - 24).toFixed(1)}px)`;
          mt.style.zIndex = String(Math.round(me.y) + 3);
          mt.style.setProperty('--p', pw.toFixed(3));
        }
      }
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [mini]);

  if (!st) return null;
  const t = serverNow();
  const m = st.match;
  const left = m ? (m.phase === 'play' ? m.ends - t : m.left) : 0;
  const clockText = m ? (m.golden ? (m.phase === 'done' ? 'FT' : 'GG') : m.phase === 'done' ? 'FT' : clock(left)) : '--:--';
  const strip = m ? (m.phase === 'done' ? (m.winner ? `${TEAM_NAME[m.winner].toUpperCase()} WIN` : 'DRAW') : m.golden ? 'NEXT GOAL WINS' : m.phase === 'ready' ? 'KICK-OFF' : m.phase === 'goal' ? 'GOAL!' : `FIRST TO ${TO_WIN}`)
    : Object.keys(st.teams).length ? 'KICKABOUT' : 'CITY FC';
  const goalUp = performance.now() - flash.goalAt < GOAL_MS - 400;
  const hole = (x: number, y: number, rx: number, ry: number, inner = 0) => `radial-gradient(${rx}px ${ry}px at ${x + DUSK_OVER}px ${y + DUSK_OVER}px, rgba(0,0,0,${inner}) 0%, rgba(0,0,0,${0.35 + inner * 0.5}) 45%, #000 100%)`;
  const holes = layout.lights.map((l) => hole(l.x, l.y, l.rx * 1.15, l.ry * 1.15, 0.25)).join(', ');
  const players = Object.entries(st.teams);
  const count = { r: players.filter(([, tm]) => tm === 'r').length, b: players.filter(([, tm]) => tm === 'b').length };
  const top = Object.entries(st.rec).filter(([, r]) => r.g || r.w || r.p).sort((a, b) => b[1].g - a[1].g || b[1].w - a[1].w).slice(0, 8);
  const lastUp = st.last && t - st.lastAt < 7000;
  const result = m && m.phase === 'done';
  const pad = (k: string) => ({
    onPointerDown: (e: ReactPointerEvent) => { e.stopPropagation(); e.preventDefault(); if (k === ' ') { if (!me.wind) windUp(); } else me.touch.add(k); (e.currentTarget as HTMLElement).setPointerCapture?.(e.pointerId); },
    onPointerUp: (e: ReactPointerEvent) => { e.stopPropagation(); if (k === ' ') release(); else me.touch.delete(k); },
    onPointerCancel: () => { if (k === ' ') me.wind = 0; else me.touch.delete(k); },
    onClick: (e: ReactMouseEvent) => e.stopPropagation(),
  });

  return (
    <>
      {/* the ball and its shadow */}
      <i ref={shadowEl} className="soccer-shadow" />
      <i ref={ballEl} className="soccer-ball" style={{ width: CELL, height: CELL, backgroundSize: `${CELL * FRAMES}px ${CELL}px` }} />
      {/* each player's ring in their side's colour, and the names over everybody else's */}
      {players.map(([uid, team]) => <i key={`r${uid}`} ref={(el) => { if (el) ringEls.current.set(uid, el); else ringEls.current.delete(uid); }} className={`soccer-ring ${team}`} />)}
      {players.filter(([uid]) => uid !== meU?.id).map(([uid, team]) => (
        <b key={`t${uid}`} ref={(el) => { if (el) tagEls.current.set(uid, el); else tagEls.current.delete(uid); }} className={`soccer-tag ${team}`}>{(users[uid]?.name ?? '?').slice(0, 12)}</b>
      ))}
      {!mini && <i ref={meterEl} className="soccer-meter" />}
      {/* the corner flags, flying */}
      {(T.flags as number[][]).map(([x, y, s], k) => <i key={`f${k}`} className={`soccer-flag${s < 0 ? ' l' : ''}`} style={{ left: s < 0 ? x - 7 : x + 1, top: y - 1, zIndex: y + 16 }} />)}
      {/* the scoreboard */}
      <b className={`soccer-score r${lit ? ' lit' : ''}`} style={{ ...box(SCORE.panels[0]), zIndex: lit ? 2984 : SCORE.z }}>{m ? m.score.r : ''}</b>
      <b className={`soccer-score b${lit ? ' lit' : ''}`} style={{ ...box(SCORE.panels[1]), zIndex: lit ? 2984 : SCORE.z }}>{m ? m.score.b : ''}</b>
      <b className={`soccer-clock${lit ? ' lit' : ''}`} style={{ ...box(SCORE.clock), zIndex: lit ? 2984 : SCORE.z }}>{clockText}</b>
      <b className={`soccer-strip${lit ? ' lit' : ''}`} style={{ ...box(SCORE.strip), zIndex: lit ? 2984 : SCORE.z }}>{strip}</b>
      {/* night: dark, with the floodlights' pools let through, the lamps glowing */}
      <i className="soccer-dusk" style={{ inset: -DUSK_OVER, opacity: dusk, zIndex: 2980, maskImage: holes, WebkitMaskImage: holes } as CSSProperties} />
      {night > 0.3 && layout.lights.filter((l) => l.rx >= 60).map((l, j) => <i key={`p${j}`} className="soccer-pool" style={{ left: l.x - l.rx, top: l.y - l.ry, width: l.rx * 2, height: l.ry * 2, zIndex: 2981, opacity: Math.min(1, (night - 0.3) * 1.6) }} />)}
      {night > 0.3 && (T.lamps as number[][]).map(([x, y], j) => <i key={`g${j}`} className="soccer-glow" style={{ left: x - 26, top: y - 16, width: 52, height: 32, zIndex: 2982, opacity: Math.min(1, (night - 0.3) * 2) }} />)}
      {night > 0.3 && (T.windows as number[][]).map((rr, j) => <i key={`w${j}`} className="soccer-window" style={{ ...box(rr), zIndex: 2983, opacity: Math.min(0.85, (night - 0.3) * 1.6) }} />)}
      {/* a goal, the result, what just happened */}
      {goalUp && !mini && <b className={`soccer-goal ${flash.goalTeam}`} style={{ zIndex: 3600 }}>GOAL!<i>{flash.goalText}</i></b>}
      {result && !mini && !panel && (
        <div className="soccer-result" style={{ zIndex: 3700 }} onClick={(e) => e.stopPropagation()}>
          <h4>Full time</h4>
          <span className="sc"><em className="r">Red {m!.score.r}</em><em className="b">{m!.score.b} Blue</em></span>
          {Object.entries(m!.scorers).sort((a, b) => b[1] - a[1]).map(([id, n]) => <span key={id}>{users[id]?.name ?? st.rec[id]?.name ?? '?'}<b>{n === 1 ? 'a goal' : `${n} goals`}</b></span>)}
        </div>
      )}
      {lastUp && <b className="soccer-last" style={{ zIndex: 3500 }}>{st.last}</b>}
      {/* clicks: the crates, the whistle, the scoreboard; while I play, the room itself does nothing */}
      {!mini && playing && <i className="soccer-catch" style={{ inset: 0, zIndex: 2985 }} onClick={(e) => { e.stopPropagation(); toast('You are on the pitch: L (or the crate) to leave it.'); }} />}
      {!mini && (['r', 'b'] as Team[]).map((tm) => (
        <i key={`c${tm}`} className="soccer-hot" title={myTeam === tm ? 'Take your bib off and leave the pitch' : want === tm ? 'Walking over...' : `Join ${TEAM_NAME[tm]} (${count[tm]} on it): W A S D to run, Space to kick`}
          style={{ ...box(CRATES[tm].hit), zIndex: 2990 }} onClick={(e) => { e.stopPropagation(); crate(tm); }} />
      ))}
      {!mini && <i className="soccer-hot" title="Blow the referee's whistle" style={{ ...box(T.whistle.hit), zIndex: 2990 }} onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'whistle' }); }} />}
      {!mini && <i className="soccer-hot soccer-boardhot" title={panel ? 'Shut the records' : 'The scoreboard: click for the records'} style={{ ...box(SCORE.box), zIndex: 2990 }} onClick={(e) => { e.stopPropagation(); setPanel((p) => !p); }} />}
      {/* the HUD: mine only, while I play */}
      {!mini && playing && (
        <div className={`soccer-hud ${myTeam}`} style={{ zIndex: 3600 }} onClick={(e) => e.stopPropagation()}>
          <span className="side"><b>{TEAM_NAME[myTeam!]}</b>{count.r} v {count.b}</span>
          <span>{m ? (m.phase === 'done' ? 'Full time' : m.golden ? 'Golden goal' : 'Match') : 'Kickabout'}<b>{m ? `${m.score.r}-${m.score.b}` : '-'}</b></span>
          {m && m.phase !== 'done' && <span>Clock<b>{m.golden ? 'GG' : clock(left)}</b></span>}
          <span className="keys">W A S D run · Space kick (hold)<br />K kick off · L leave</span>
          <span className="btns">
            <button type="button" disabled={!!m && m.phase !== 'done'} title={count.r && count.b ? `First to ${TO_WIN} or ${MATCH_MS / 60_000} minutes` : 'A match needs somebody on each side'}
              onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'start' }); }}>Kick off (K)</button>
            <button type="button" onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'leave' }); }}>Leave (L)</button>
          </span>
          <span className="pad">
            <button type="button" {...pad('a')}>&#9664;</button><button type="button" {...pad('w')}>&#9650;</button><button type="button" {...pad('s')}>&#9660;</button><button type="button" {...pad('d')}>&#9654;</button>
            <button type="button" className="kick" {...pad(' ')}>Kick</button>
          </span>
          {flash.note && performance.now() - flash.noteAt < 2500 && <span className="flash">{flash.note}</span>}
        </div>
      )}
      {panel && !mini && (
        <div className="soccer-panel" style={{ zIndex: 3800 }} onClick={(e) => { e.stopPropagation(); setPanel(false); }} title="Click (or Esc) to shut">
          <h4>City FC: the records</h4>
          <span className="head"><em />Player<b>Goals</b><b>Wins</b><b>Played</b><b>Saves</b></span>
          {top.length ? top.map(([id, r], i) => (
            <span key={id} className={id === meU?.id ? 'me' : ''}><em>{i + 1}</em>{users[id]?.name ?? r.name}<b>{r.g}</b><b>{r.w}</b><b>{r.p}</b><b>{r.sv}</b></span>
          )) : <span className="none">No matches played yet.</span>}
          <h4>Longest goal in a match</h4>
          {st.longest ? <span>{users[st.longest.uid]?.name ?? st.longest.name}<b>{st.longest.m} m</b><i>{new Date(st.longest.at).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}</i></span>
            : <span className="none">Nobody has scored in a match yet.</span>}
          {(() => { const w = Object.entries(st.rec).sort((a, b) => b[1].bar - a[1].bar)[0]; return w && w[1].bar ? <p>Most off the woodwork: {users[w[0]]?.name ?? w[1].name} ({w[1].bar})</p> : null; })()}
        </div>
      )}
    </>
  );
}

/** Space down: the wind-up starts (on the server's clock as well: it times the kick's power, not this page). */
function windUp() {
  me.wind = performance.now();
  if (me.on) send({ t: 'fit', id: ID, op: 'wind' });
}

/** Space let go: the kick (if the ball is at my feet, or loose and right there), the way I face, as hard as it wound up. */
function release() {
  const held = me.wind ? performance.now() - me.wind : 0;
  me.wind = 0;
  if (!me.on || !held) return;
  const f = field(), meId = myId();
  const owner = ball.snap?.own;
  const mineNow = owner === meId || (ball.mine && performance.now() - ball.mine < 350);
  let near = false;
  if (!mineNow && !owner) {
    const b = looseBall();
    const keeper = inOwnBox(me.team, me.x, me.y);
    near = !!b && b.z <= REACH_Z && wd(b.x - me.x, b.y - (me.y + 1)) < (keeper ? KEEPER_REACH : TOUCH) + 4;
  }
  if (!mineNow && !near) { send({ t: 'fit', id: ID, op: 'kick', a: Math.round(me.a * 1000) / 1000 }); return; }    // (nothing to kick: the server's wind-up let go all the same)
  const t = Date.now();
  // where I am first (so the kick is from here), then the kick
  send({ t: 'fit', id: ID, op: 'pos', x: Math.round(me.x * 10) / 10, y: Math.round(me.y * 10) / 10, a: Math.round(me.a * 100) / 100, m: me.moving ? 1 : 0, at: t });
  me.sent = t;
  send({ t: 'fit', id: ID, op: 'kick', a: Math.round(me.a * 1000) / 1000, h: Math.round(held) });
  // on my page at once, as it will be (the server's word comes a moment later and puts it right)
  if (f && !(f.match && f.match.phase !== 'play')) {
    const q = dribbleAt(me.x, me.y, me.a), v = kickVel(me.a, power(held));
    ball.snap = { x: q.x, y: q.y, z: 0, vx: v.vx, vy: v.vy, vz: v.vz, net: '', t: serverNow(), own: null, lt: meId };
    ball.sim = { ...ball.snap }; ball.simT = ball.snap.t; ball.mine = 0;
    sound(power(held) > 0.7 ? 'thump' : 'kick');
  }
}
