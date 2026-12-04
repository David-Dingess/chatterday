// The tennis court (scripts/basement/tennis.py draws it; server/basement/tennis.ts runs the ball, rules on it and keeps the
// records; the court's numbers, the ball's flight and the judging of a swing are in ./tennis-logic.ts, the same on both).
//
// Click an end of the court to walk to its baseline and take it. Alone, the ball machine rolls out and feeds you; with
// somebody at the other end, a match: first to seven, two clear. On court, W A S D (or the arrow keys) runs you about
// your half, and so does a click on your own half; a click on the other side of the net swings, aimed at where you
// clicked (Space swings at wherever the pointer is). How well the swing is timed against the ball reaching you sets its
// pace and how true it goes: early and late spray it. Serving, the first click tosses the ball and the second hits it:
// hit it at the top of the toss. Esc (or Leave court) walks you off.
//
// The ball is drawn from the shot the server last sent (where it was hit, how fast, when), so every page shows the same
// ball: its height by its shadow on the court. My own swing is drawn at once, and the ball sent off my racket with it,
// before the server's word comes. Everybody else is drawn from where their pages last said they were, a little behind.
//
// Drawn over the picture besides: the rackets in the players' hands, the ball machine (parked, or out feeding), the
// scoreboard's flip cards and serve lamp, the calls (OUT!, Fault, Ace!), a ball rattling the fence, a ball bounced from
// the hopper, the bell on the hut's counter, and the night (the floodlights' pools let through the dark).
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, PointerEvent as ReactPointerEvent } from 'react';
import { hooks, send, toast, useStore } from '../store';
import { drawn } from './index';
import type { FitLayout, FitPose, FitProps } from './index';
import { daylight } from './outside.tsx';
import { kit } from './yardkit.tsx';
import { ballAt, clampTo, COURT, deuceOf, ID, path, playable, RACKETS, REACH, REACH_H, RUN, serve, serveBounds, serveSpot, SPOT, strike, TO, toNet, tossBall, TOSS_DROP, TOSS_TOP } from './tennis-logic';
import type { Shot, Tennis } from './tennis-logic';
import { LAYOUT } from './tennis.gen';
import './tennis.css';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats as FitLayout['seats'];
const ENDS = T.ends as number[];
const [BALL_CELL, BALL_N] = T.sheets.ball as number[];
const [RK_CELL, RK_N] = T.sheets.racket as number[];
const [MW, MH] = T.sheets.machine as number[];
const C = COURT;
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const myId = () => useStore.getState().me?.id ?? '';
const nameOf = (id: string) => useStore.getState().users[id]?.name ?? 'Somebody';
const court = () => useStore.getState().fits[ID] as Tennis | undefined;
const DUSK_OVER = 3;
const SEND_MS = 125;                     // (eight a second: the server takes at most 120 messages a person in ten seconds)

// ── the server's clock: how far mine is ahead of it, the least of the last few readings (each is late by however long the
// message took to come, never early) ──
let skew = 0;
const skews: { v: number; at: number }[] = [];
function heardNow(n: number) {
  const t = Date.now();
  skews.push({ v: t - n, at: t });
  while (skews.length > 24 || (skews.length > 3 && t - skews[0].at > 120_000)) skews.shift();
  skew = Math.min(...skews.map((s) => s.v));
}
const now = () => Date.now() - skew;

// ── me, on court ──
const me = {
  end: -1, x: 0, y: 0, keys: { up: false, down: false, left: false, right: false }, to: null as null | { x: number; y: number },
  sent: 0, sentX: -1, sentY: -1, moving: false, aim: null as null | { x: number; y: number },
  /** walking round to the other end (the change of ends): the way there */
  walk: [] as { x: number; y: number }[],
  /** just come off court: stood back at the spot for a moment */
  parkAt: null as null | { x: number; y: number }, parkUntil: 0, joined: '', joinedAt: 0, serveKey: '',
};
if (import.meta.env.DEV) (window as unknown as { tennisMe: typeof me }).tennisMe = me;     // (for trying it out from the console)

/** My own shot, drawn before the server's word on it comes: and the shot it was hit from. */
let mine: { shot: Shot; from: string; until: number } | null = null;
const shotKey = (s: Shot | null | undefined) => (s ? `${s.t0}:${s.n}:${s.by}` : '');
/** Swings to draw: by whom, when (server ms), and to which side (1: their right in the picture). */
const swings = new Map<string, { at: number; side: number }>();
/** Everybody else on court: where their pages said they were, by the server's clock. */
const remote = new Map<string, { t: number; x: number; y: number }[]>();
const bounced = new Map<string, number>();
let bellAt = 0;
type Shake = { x: number; y: number; at: number; w: number; h: number };
const shakes: Shake[] = [];
const heard = new Set<string>();

hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.state?.now) heardNow(Number(d.state.now));
  const id = myId();
  switch (d.op) {
    case 'pos': {
      if (d.by === id) return;
      const s = remote.get(String(d.by)) ?? [];
      s.push({ t: Number(d.at), x: Number(d.x), y: Number(d.y) });
      if (s.length > 16) s.shift();
      remote.set(String(d.by), s);
      return;
    }
    case 'swing': if (d.by !== id) { const p = whereIs(String(d.by)); swings.set(String(d.by), { at: Number(d.at), side: p && ballNear(p.x) > 0 ? 1 : -1 }); } if (d.by === id && d.miss && d.miss !== 'none') missed(String(d.miss)); return;
    case 'note': if (d.text) toast(String(d.text)); return;
    case 'bounce': bounced.set(String(d.by), performance.now()); return;
    case 'bell': bellAt = performance.now(); ding(); return;
  }
});
function missed(why: string) {
  const say: Record<string, string> = { early: 'Too early!', late: 'Too late!', reach: 'Out of reach!', high: 'Too high!' };
  if (say[why]) flash(say[why]);
}
let flashText = '', flashAt = 0;
const flash = (s: string) => { flashText = s; flashAt = performance.now(); };

/** Where somebody on court is drawn just now (their feet). */
function whereIs(uid: string): { x: number; y: number } | null {
  const st = court();
  if (!st) return null;
  if (uid === myId() && me.end >= 0) return { x: me.x, y: me.y };
  const e = st.ends.indexOf(uid);
  if (e < 0) return null;
  const s = remote.get(uid);
  if (!s || !s.length) return SPOT[e];
  const at = now() - 120;
  if (at <= s[0].t) return s[0];
  for (let i = s.length - 1; i > 0; i--) {
    if (s[i - 1].t <= at) {
      const a = s[i - 1], b = s[i];
      if (at >= b.t) return b;
      const u = (at - a.t) / Math.max(1, b.t - a.t);
      return { x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u };
    }
  }
  return s[s.length - 1];
}
/** Which way the ball is from x just now (for which way a swing turns). */
function ballNear(x: number) {
  const b = ballNow();
  return b ? b.x - x : 1;
}

/** The shot to draw: mine (just hit, not yet confirmed), else the server's. */
function shotNow(st: Tennis | undefined): Shot | null {
  if (mine) {
    const srv = st?.shot;
    if (performance.now() > mine.until || (srv && shotKey(srv) !== mine.from)) mine = null;
    else return mine.shot;
  }
  return st?.shot ?? null;
}
function ballNow(): { x: number; y: number; h: number } | null {
  const st = court();
  const s = shotNow(st), t = now();
  if (s) {
    const p = path(s), ms = t - s.t0;
    if (ms < -50) return null;
    if (ms < p.dead + 2500) return ballAt(s, Math.max(0, ms));
  }
  const m = st?.match;
  if (st?.toss && m) { const e = st.ends.indexOf(m.srv === 0 ? m.a : m.b); const ms = t - st.toss.t; if (e >= 0 && ms >= 0 && ms < TOSS_DROP + 300) return tossBall(st.toss, e)(ms); }
  if (m && m.phase === 'serve') {                              // in the server's hand, bounced before the toss
    const uid = m.srv === 0 ? m.a : m.b, p = whereIs(uid), e = st!.ends.indexOf(uid);
    if (p && e >= 0) return { x: p.x + 7, y: p.y + (e === 0 ? 2 : -2), h: Math.abs(Math.sin(t / 380)) * 14 };
  }
  return null;
}

// ── swinging ──
function swing(ax: number, ay: number) {
  const st = court(), id = myId();
  if (!st || me.end < 0) return;
  const t = now();
  const sw = swings.get(id);
  if (sw && t - sw.at < 320) return;                          // (the racket is still coming round)
  const m = st.match;
  // serving: the first click tosses the ball, the second hits it
  if (m && m.phase === 'serve' && (m.srv === 0 ? m.a : m.b) === id) {
    if (!st.toss || t - st.toss.t > TOSS_DROP) { send({ t: 'fit', id: ID, op: 'toss', at: Math.round(t) }); return; }
    swings.set(id, { at: t, side: 1 });
    swish();
    const r = serve(st.toss, me.end, deuceOf(m.played), ax, ay, t, 0);
    if (r.ok) { mine = { shot: r.shot, from: shotKey(st.shot), until: performance.now() + 900 }; pock(1); }
    send({ t: 'fit', id: ID, op: 'swing', at: Math.round(t), x: round1(me.x), y: round1(me.y), ax: Math.round(ax), ay: Math.round(ay) });
    return;
  }
  const s = shotNow(st);
  swings.set(id, { at: t, side: ballNear(me.x) >= 0 ? 1 : -1 });
  swish();
  if (s && (!m || m.phase === 'rally')) {
    const r = strike(s, me.end, me.x, me.y, ax, ay, t, m ? deuceOf(m.played) : true);
    if (r.ok) { mine = { shot: r.shot, from: shotKey(st.shot), until: performance.now() + 900 }; pock(1 - Math.min(1, Math.abs(r.e) / 170)); flash(Math.abs(r.e) <= 30 ? 'Sweet!' : r.e < 0 ? 'A touch early' : 'A touch late'); }
  }
  send({ t: 'fit', id: ID, op: 'swing', at: Math.round(t), x: round1(me.x), y: round1(me.y), ax: Math.round(ax), ay: Math.round(ay) });
}
const round1 = (v: number) => Math.round(v * 10) / 10;
/** Which side of the net a point is on: 0 the far half, 1 the near. */
const halfOf = (y: number) => (y < C.net ? 0 : 1);

// ── sounds ──
function snd() { return kit(ID, true); }
function pock(q: number) { const k = snd(); if (!k) return; k.tone(k.now, 700 + 300 * q, 380, 0.07, 0.3, 'triangle'); k.burst(k.now, 0.04, 'highpass', 2200, 0.5 + 0.3 * q); }
function swish() { const k = snd(); if (!k) return; k.burst(k.now, 0.14, 'bandpass', 1300, 0.18); }
function bounceSound(at: number, soft = 1) { const k = snd(); if (!k) return; const t = k.now + Math.max(0, at) / 1000; k.tone(t, 260, 140, 0.06, 0.16 * soft, 'sine'); k.burst(t, 0.03, 'lowpass', 900, 0.25 * soft); }
function netSound(at: number) { const k = snd(); if (!k) return; const t = k.now + Math.max(0, at) / 1000; k.burst(t, 0.18, 'lowpass', 420, 0.5); }
function rattle(at: number) { const k = snd(); if (!k) return; const t = k.now + Math.max(0, at) / 1000; for (let i = 0; i < 5; i++) k.burst(t + i * 0.035, 0.05, 'highpass', 3600 - i * 200, 0.28 * (1 - i * 0.15)); }
function ding() { const k = snd(); if (!k) return; k.tone(k.now, 1760, 1740, 0.9, 0.12, 'sine'); k.tone(k.now, 3520, 3500, 0.5, 0.04, 'sine'); }
function chime(kind: string) {
  const k = snd(); if (!k) return;
  if (kind === 'out' || kind === 'fault') k.tone(k.now, 520, 500, 0.25, 0.1, 'square');
  else if (kind === 'win') { k.tone(k.now, 660, 660, 0.12, 0.07, 'square'); k.tone(k.now + 0.13, 990, 990, 0.2, 0.07, 'square'); }
  else k.tone(k.now, 880, 880, 0.15, 0.06, 'sine');
}

// ── how the room moves and draws the players ──
/** Whoever is on court is where their page says (mine: where I am running); just off court, back at the spot. */
export function steer(uid: string) {
  if (uid === myId()) {
    if (me.end >= 0) return { x: me.x, y: me.y, moving: me.moving };
    if (me.parkAt && performance.now() < me.parkUntil) return me.parkAt;
    return null;
  }
  const p = court()?.ends.includes(uid) ? whereIs(uid) : null;
  return p ? { x: p.x, y: p.y } : null;
}
const lastSeen = new Map<string, { x: number; y: number; dir: string; at: number }>();
/** On court: running (the walk the way they go), swinging (side on, turned to the ball), or ready, facing the net. */
export function pose(uid: string): FitPose | null {
  const st = court();
  const e = st ? st.ends.indexOf(uid) : -1;
  if (e < 0 || (uid === myId() && me.end < 0)) return null;
  const sw = swings.get(uid), t = now();
  if (sw && t - sw.at >= 0 && t - sw.at < 340) {
    const u = (t - sw.at) / 340;
    return { row: 'punch', first: u < 0.3 ? 0 : 1, frames: 1, ms: 1000, flip: sw.side > 0 };
  }
  const p = whereIs(uid);
  if (!p) return null;
  const was = lastSeen.get(uid), pn = performance.now();
  let dir = was?.dir ?? '';
  let moving = uid === myId() ? me.moving : false;
  if (was && uid !== myId()) {
    const dx = p.x - was.x, dy = p.y - was.y;
    if (Math.hypot(dx, dy) > 0.3) { moving = true; dir = Math.abs(dx) > Math.abs(dy) ? (dx < 0 ? 'walk_left' : 'walk_right') : dy < 0 ? 'walk_up' : 'walk_down'; }
    else moving = pn - was.at < 120 && !!was.dir;
  }
  if (uid === myId() && me.moving) {
    const k = me.keys, v = keyDir();
    const dx = v ? v.x : (me.to ? me.to.x - me.x : me.walk[0] ? me.walk[0].x - me.x : 0), dy = v ? v.y : (me.to ? me.to.y - me.y : me.walk[0] ? me.walk[0].y - me.y : 0);
    void k;
    dir = Math.abs(dx) > Math.abs(dy) ? (dx < 0 ? 'walk_left' : 'walk_right') : dy < 0 ? 'walk_up' : 'walk_down';
  }
  if (!was || Math.hypot(p.x - was.x, p.y - was.y) > 0.3) lastSeen.set(uid, { x: p.x, y: p.y, dir: moving ? dir : '', at: pn });
  if (moving && dir) return { row: dir as FitPose['row'], first: 0, frames: 4, ms: 75 };
  return e === 0 ? { row: 'idle', first: 0, frames: 2, ms: 600 } : { row: 'walk_up', first: 0, frames: 1, ms: 1000 };
}

const SAYS: Record<number, string> = {};
SAYS[ENDS[0]] = 'Take the far end of the court (alone, the ball machine feeds you)';
SAYS[ENDS[1]] = 'Take the near end of the court (alone, the ball machine feeds you)';
(T.benches as number[]).forEach((n) => { SAYS[n] = "Sit on the players' bench"; });
(T.bleachers as number[]).forEach((n) => { SAYS[n] = 'Sit in the bleachers and watch'; });
(T.picnic as number[]).forEach((n) => { SAYS[n] = 'Sit at the picnic table'; });
(T.bench as number[]).forEach((n) => { SAYS[n] = 'Sit on the bench by the road'; });
export const says = (seat: number) => SAYS[seat];

const KEYS: Record<string, keyof typeof me.keys> = { w: 'up', arrowup: 'up', s: 'down', arrowdown: 'down', a: 'left', arrowleft: 'left', d: 'right', arrowright: 'right' };
function keyDir() {
  const k = me.keys, x = (k.right ? 1 : 0) - (k.left ? 1 : 0), y = (k.down ? 1 : 0) - (k.up ? 1 : 0);
  if (!x && !y) return null;
  const d = Math.hypot(x, y);
  return { x: x / d, y: y / d };
}
/** The end whose spot I am stood at just now (arrived, not on my way), or -1. */
function myEndSpot(): number {
  const s = useStore.getState(), p = s.me ? s.presence[s.me.id] : undefined;
  if (!p || p.floor !== ID || p.place !== 'here') return -1;
  const n = Number(/^b(\d+)$/.exec(p.at?.seat ?? '')?.[1] ?? -1);
  const k = ENDS.indexOf(n);
  if (k < 0) return -1;
  const q = SEATS[n], at = s.me ? drawn.get(s.me.id) : undefined;
  // (there, or as good as: just off court, or back after a restart, one is stood a step or two from the spot itself)
  const walking = at?.row.startsWith('walk_') && (at.frames ?? 1) > 1;      // (stood facing up the court is a walk frame, held)
  return !at || (!walking && Math.hypot(at.x - q.x, at.y - q.y) < 14) ? k : -1;
}
function leaveCourt() {
  const st = court(), e = me.end >= 0 ? me.end : st?.ends.indexOf(myId()) ?? -1;
  send({ t: 'fit', id: ID, op: 'leave' });
  if (e >= 0) {
    me.parkAt = { ...SPOT[e] }; me.parkUntil = performance.now() + 300;
    me.end = -1; me.joined = '';
    window.setTimeout(() => send({ t: 'place', place: 'here', x: SPOT[e].x + 30, y: SPOT[e].y }), 320);
  }
}

// ── the page ──
export function Room({ layout, mini }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Tennis | undefined;
  const meU = useStore((s) => s.me);
  const users = useStore((s) => s.users);
  const presence = useStore((s) => (s.me ? s.presence[s.me.id] : undefined));
  const [light, setLight] = useState(() => daylight(new Date()));
  const [, tick] = useState(0);
  const [panel, setPanel] = useState(false);
  const ballEl = useRef<HTMLElement>(null);
  const shadowEl = useRef<HTMLElement>(null);
  const rkEls = useRef<(HTMLElement | null)[]>([]);
  const machEl = useRef<HTMLElement>(null);
  const hopEl = useRef<HTMLDivElement>(null);
  const shakeEl = useRef<HTMLDivElement>(null);
  const hud = useRef<HTMLDivElement>(null);
  const catchEl = useRef<HTMLElement>(null);
  const zoneEl = useRef<HTMLElement>(null);
  const topEl = useRef<HTMLElement>(null);

  useEffect(() => {
    const t = window.setInterval(() => tick((n) => n + 1), 250);
    const l = window.setInterval(() => setLight(daylight(new Date())), 30_000);
    return () => { window.clearInterval(t); window.clearInterval(l); };
  }, []);
  useEffect(() => { if (st?.now && !skews.length) heardNow(st.now); }, [st]);
  const dusk = Math.min(0.84, (1 - light) * 0.84), night = 1 - light;
  const lit = dusk > 0.05;
  useEffect(() => {
    const c = [42, 74, 44].map((v, i) => Math.round(v + ([8, 14, 34][i] - v) * dusk));
    document.documentElement.style.setProperty('--tennis-bg', `rgb(${c.join(',')})`);
    return () => { document.documentElement.style.removeProperty('--tennis-bg'); };
  }, [dusk]);

  const myEnd = st && meU ? st.ends.indexOf(meU.id) : -1;
  const onCourt = myEnd >= 0 && !mini;

  // stood at an end's spot, not on court: ask for that end (once each time I arrive)
  useEffect(() => {
    if (mini || !st || !meU) return;
    const id = window.setInterval(() => {
      const s = court();
      if (!s) return;
      if (s.ends.includes(meU.id)) {                            // (on court: still here, even while this tab is hidden and draws nothing)
        if (me.end >= 0 && performance.now() - me.sent > 1500) { me.sent = performance.now(); send({ t: 'fit', id: ID, op: 'pos', x: round1(me.x), y: round1(me.y) }); }
        return;
      }
      const k = myEndSpot();
      if (k < 0) { me.joined = ''; return; }
      // (asked once on arriving; asked again every few seconds while I stand there and the end is free: a request lost
      // while the server restarted is not the end of it)
      const again = me.joined === `${k}`;
      if (again && (s.ends[k] || performance.now() - me.joinedAt < 4000)) return;
      me.joined = `${k}`; me.joinedAt = performance.now();
      if (s.ends[k]) { toast(`${nameOf(s.ends[k]!)} is playing at that end.`); return; }
      send({ t: 'fit', id: ID, op: 'join', end: k });
    }, 200);
    return () => window.clearInterval(id);
  }, [mini, !!st, meU?.id]);

  // on court (the server says): I am moved by this page; off it: back to the room
  useEffect(() => {
    if (mini) return;
    if (myEnd >= 0 && me.end < 0) {
      const p = drawn.get(myId());
      me.end = myEnd;
      const c = clampTo(myEnd, p?.x ?? SPOT[myEnd].x, p?.y ?? SPOT[myEnd].y);
      me.x = c.x; me.y = c.y; me.to = null; me.walk = []; me.sent = 0;
    } else if (myEnd >= 0 && me.end !== myEnd) {                 // the ends are changed: round the net post to the other end
      const tgt = SPOT[myEnd], side = me.x < C.cx ? C.post[0] - 16 : C.post[1] + 16;
      me.walk = [{ x: side, y: me.y }, { x: side, y: tgt.y }, { x: tgt.x, y: tgt.y }];
      me.end = myEnd; me.to = null;
    } else if (myEnd < 0 && me.end >= 0) {
      const e = me.end;
      me.end = -1; me.joined = '';
      me.parkAt = { ...SPOT[e] }; me.parkUntil = performance.now() + 300;
    }
  }, [myEnd, mini]);
  // walked off (the bus, the stairs, somewhere else in the room): off court
  useEffect(() => {
    if (mini || myEnd < 0) return;
    const away = () => { const s = useStore.getState(), p = s.me ? s.presence[s.me.id] : undefined; return !p || p.floor !== ID || (p.place === 'here' && !!p.at && !ENDS.some((n) => p.at?.seat === `b${n}`)); };
    if (!away()) return;
    if (presence?.floor !== ID) { send({ t: 'fit', id: ID, op: 'leave' }); return; }      // (off to another floor: at once)
    const t = window.setTimeout(() => { if (away()) send({ t: 'fit', id: ID, op: 'leave' }); }, 1200);
    return () => window.clearTimeout(t);
  }, [myEnd, mini, presence?.floor, presence?.at?.seat]);
  // the room goes (the bus, the stairs, the page shut): off court at once, not when the server notices
  useEffect(() => () => { if (!mini && me.end >= 0) { send({ t: 'fit', id: ID, op: 'leave' }); me.end = -1; me.joined = ''; } }, [mini]);

  // the keys while I am on court
  useEffect(() => {
    if (!onCourt) return;
    const typing = (e: KeyboardEvent) => !!(e.target as HTMLElement | null)?.closest?.('input, textarea, select, [contenteditable]');
    const down = (e: KeyboardEvent) => {
      if (typing(e) || e.ctrlKey || e.metaKey || e.altKey) return;
      const k = KEYS[e.key.toLowerCase()];
      if (k) { me.keys[k] = true; me.to = null; e.preventDefault(); e.stopPropagation(); return; }
      if (e.code === 'Space') {
        e.preventDefault(); e.stopPropagation();
        if (e.repeat) return;
        const a = me.aim && halfOf(me.aim.y) !== me.end ? me.aim : { x: C.cx, y: me.end === 0 ? C.bot - 24 : C.top + 24 };
        swing(a.x, a.y);
      } else if (e.key === 'Escape' && !panel) { e.preventDefault(); leaveCourt(); }
    };
    const up = (e: KeyboardEvent) => { const k = KEYS[e.key.toLowerCase()]; if (k) { me.keys[k] = false; e.preventDefault(); } };
    const blur = () => { me.keys = { up: false, down: false, left: false, right: false }; };
    window.addEventListener('keydown', down, true); window.addEventListener('keyup', up, true); window.addEventListener('blur', blur);
    return () => { window.removeEventListener('keydown', down, true); window.removeEventListener('keyup', up, true); window.removeEventListener('blur', blur); blur(); };
  }, [onCourt, panel]);

  // the records' panel: shut by Esc or a click anywhere else
  useEffect(() => {
    if (!panel) return;
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); setPanel(false); } };
    const down = (e: PointerEvent) => { const el = e.target as HTMLElement | null; if (!el?.closest?.('.tennis-panel, .tennis-scorehot')) setPanel(false); };
    window.addEventListener('keydown', key, true); window.addEventListener('pointerdown', down, true);
    return () => { window.removeEventListener('keydown', key, true); window.removeEventListener('pointerdown', down, true); };
  }, [panel]);

  // every frame: me running, my place sent, the ball and its shadow, the rackets, the machine, the hopper's ball, the fence
  useEffect(() => {
    let raf = 0, lastT = 0;
    const loop = (tm: number) => {
      raf = requestAnimationFrame(loop);
      if (mini && tm - lastT < 90) return;
      const dt = Math.min(0.1, (tm - (lastT || tm)) / 1000);
      lastT = tm;
      const s = court();
      if (!s) return;
      const t = now(), id = myId();
      // me: the keys, or where I clicked, or round to the other end; kept to my half (serving: behind my baseline)
      if (me.end >= 0) {
        const m = s.match;
        const serving = !!m && m.phase === 'serve' && (m.srv === 0 ? m.a : m.b) === id && !me.walk.length;
        const sk = serving && m ? `${m.id}:${m.played}:${m.second}` : '';
        if (serving && me.serveKey !== sk) { me.serveKey = sk; me.to = serveSpot(me.end, deuceOf(m!.played)); }
        let vx = 0, vy = 0;
        const kd = keyDir();
        if (me.walk.length) {
          const w = me.walk[0], dx = w.x - me.x, dy = w.y - me.y, d = Math.hypot(dx, dy);
          if (d < 2) me.walk.shift(); else { vx = dx / d; vy = dy / d; }
        } else if (kd) { vx = kd.x; vy = kd.y; }
        else if (me.to) {
          const dx = me.to.x - me.x, dy = me.to.y - me.y, d = Math.hypot(dx, dy);
          if (d < 1.5) me.to = null; else { const k = Math.min(1, d / (RUN * dt || 1)); vx = (dx / d) * k; vy = (dy / d) * k; }
        }
        let nx = me.x + vx * RUN * dt, ny = me.y + vy * RUN * dt;
        if (!me.walk.length) {
          ({ x: nx, y: ny } = clampTo(me.end, nx, ny));
          if (serving && !me.to && m) { const b = serveBounds(me.end, deuceOf(m.played)); nx = Math.max(b.x0, Math.min(b.x1, nx)); ny = b.y; }
        }
        me.moving = Math.hypot(nx - me.x, ny - me.y) > 0.05;
        me.x = nx; me.y = ny;
        const pn = performance.now();
        const moved = Math.abs(me.x - me.sentX) > 0.2 || Math.abs(me.y - me.sentY) > 0.2;
        if (pn - me.sent > (moved ? SEND_MS : 1000)) {
          me.sent = pn; me.sentX = me.x; me.sentY = me.y;
          send({ t: 'fit', id: ID, op: 'pos', x: round1(me.x), y: round1(me.y) });
        }
      }
      // the ball and its shadow
      const b = ballNow(), be = ballEl.current, sh = shadowEl.current;
      if (be && sh) {
        if (b) {
          be.style.display = ''; sh.style.display = '';
          be.style.transform = `translate(${(b.x - BALL_CELL / 2).toFixed(1)}px, ${(b.y - b.h - BALL_CELL / 2).toFixed(1)}px)`;
          be.style.backgroundPosition = `${-(Math.floor(t / 70) % BALL_N) * BALL_CELL}px 0`;
          be.style.zIndex = String(Math.round(b.y) + 2);
          const lift = Math.max(0, b.h);
          sh.style.transform = `translate(${(b.x - 4).toFixed(1)}px, ${(b.y - 1.5).toFixed(1)}px) scale(${(lift <= REACH_H ? Math.max(0.85, 1 - lift / 300) : Math.max(0.6, 1 - lift / 110)).toFixed(2)})`;
          // (on the court it lies under everybody; behind the near baseline, where the near rail is drawn over the ground,
          // it is drawn over the rail so the player there can see it)
          sh.style.zIndex = b.y > C.bot + 2 ? '302' : '3';
          sh.style.opacity = String(Math.max(0.55, 1 - lift / 140));
        } else { be.style.display = 'none'; sh.style.display = 'none'; }
      }
      // sounds and shakes for what the shot does (once each)
      const sh0 = shotNow(s);
      if (sh0 && !mini) {
        const p = path(sh0), k = shotKey(sh0);
        if (!heard.has(k)) {
          heard.add(k);
          if (sh0.kind === 'feed') machineFired = performance.now() + Math.max(0, sh0.t0 - t);
          if (sh0.by !== me.end || sh0.kind === 'feed') {                 // (my own hit sounded when I swung)
            if (t - sh0.t0 < 300) pock(0.6);
            const hitter = sh0.kind === 'feed' ? null : s.ends[sh0.by];
            if (hitter && hitter !== id) { const hp = whereIs(hitter); swings.set(hitter, { at: sh0.t0, side: hp ? (sh0.x - hp.x >= 0 ? 1 : -1) : 1 }); }
          }
          p.bounces.forEach((bb, i) => { if (bb.t > t - sh0.t0 - 50) bounceSound(sh0.t0 + bb.t - t, i === 0 ? 1 : 0.5); });
          if (p.net && p.net.t > t - sh0.t0 - 50) netSound(sh0.t0 + p.net.t - t);
          for (const f of p.fence) if (f.t > t - sh0.t0 - 50) {
            rattle(sh0.t0 + f.t - t);
            const side = f.x <= C.fence[0] + 4 || f.x >= C.fence[2] - 4;
            shakes.push(side ? { x: f.x, y: f.y - 34, at: performance.now() + Math.max(0, sh0.t0 + f.t - t), w: 3, h: 34 } : { x: f.x, y: f.y - (f.y > C.net ? 14 : 34), at: performance.now() + Math.max(0, sh0.t0 + f.t - t), w: 22, h: f.y > C.net ? 14 : 34 });
            nearMe(f.x, f.y, sh0.t0 + f.t - t);
          }
          if (heard.size > 200) heard.clear();
        }
      }
      // the rackets in the players' hands
      s.ends.forEach((uid, e) => {
        const el = rkEls.current[e];
        if (!el) return;
        const p = uid ? (uid === id && me.end >= 0 ? { x: me.x, y: me.y } : whereIs(uid)) : null;
        if (!uid || !p) { el.style.display = 'none'; return; }
        const sw = swings.get(uid);
        let ang: number, hx: number, hy: number;
        if (sw && t - sw.at >= -40 && t - sw.at < 340) {             // round from behind, through the ball, and over
          const u = Math.max(0, (t - sw.at) / 340), side = sw.side;
          ang = side > 0 ? 200 - 260 * Math.min(1, u * 1.6) : 160 + 260 * Math.min(1, u * 1.6);
          hx = side * (6 + 6 * Math.sin(Math.min(1, u * 1.6) * Math.PI)); hy = -19;
        } else if (e === 0) { ang = 150; hx = 9; hy = -15; }         // ready, facing us: held low on the right
        else { ang = 30; hx = 9; hy = -17; }                           // ready, from behind: up on the right
        const f = Math.round((((ang % 360) + 360) % 360) / (360 / RK_N)) % RK_N;
        const row = s.rec.racket[uid] ?? 0;
        el.style.display = '';
        el.style.transform = `translate(${(p.x + hx - RK_CELL / 2).toFixed(1)}px, ${(p.y + hy - RK_CELL / 2).toFixed(1)}px) scale(1.3)`;
        el.style.backgroundPosition = `${-f * RK_CELL}px ${-row * RK_CELL}px`;
        el.style.zIndex = String(Math.round(p.y) + (e === 1 && !(sw && t - sw.at < 340) ? -1 : 1));
      });
      // the ball machine: parked at the side, or out at the far end feeding
      const me_ = machEl.current;
      if (me_) {
        const d = s.drill, fp = d ? (T.machine.feed as number[][])[1 - d.end] : (T.machine.park as number[]);
        const fire = performance.now() >= machineFired && performance.now() - machineFired < 160;
        const tf = `translate(${fp[0] - MW / 2}px, ${fp[1] - MH + 1}px)`;
        if (!me_.dataset.put) {
          // already in its place as I arrive (its rolling out and back is a transition, which would otherwise run from the
          // picture's corner on the first frame): placed with the transition off, which comes back for its moves after
          me_.style.transition = 'none'; me_.style.transform = tf; void me_.offsetWidth;
          me_.dataset.put = '1'; me_.style.transition = '';
        } else if (me_.style.transform !== tf) me_.style.transform = tf;
        me_.style.backgroundPosition = `${fire ? -MW : 0}px 0`;
        me_.style.zIndex = String(fp[1]);
      }
      // a ball bounced from the hopper, in front of whoever bounced it
      const hp = hopEl.current;
      if (hp) {
        const pn = performance.now();
        const live = [...bounced].filter(([, at]) => pn - at < 2400);
        hp.replaceChildren(...live.map(([uid, at]) => {
          const p = drawn.get(uid);
          const el = document.createElement('i');
          el.className = 'tennis-ball';
          if (!p) return el;
          const u = ((pn - at) % 600) / 600, h = 4 * 16 * u * (1 - u);
          Object.assign(el.style, { width: `${BALL_CELL}px`, height: `${BALL_CELL}px`, backgroundSize: `${BALL_CELL * BALL_N}px ${BALL_CELL}px`, transform: `translate(${p.x + 9 - BALL_CELL / 2}px, ${p.y - 2 - h - BALL_CELL / 2}px)`, zIndex: String(Math.round(p.y) + 2) });
          if (u < 0.05 && !heard.has(`hb:${uid}:${Math.floor((pn - at) / 600)}:${at}`)) { heard.add(`hb:${uid}:${Math.floor((pn - at) / 600)}:${at}`); bounceSound(0, 0.6); }
          return el;
        }));
      }
      // the fence shaking where a ball hit it
      const sk = shakeEl.current;
      if (sk) {
        const pn = performance.now();
        while (shakes.length && pn - shakes[0].at > 900) shakes.shift();
        const live = shakes.filter((x) => pn >= x.at);
        sk.replaceChildren(...live.map((x) => {
          const el = document.createElement('i');
          el.className = 'tennis-shake';
          const j = Math.sin((pn - x.at) / 22) * (1 - (pn - x.at) / 900) * 1.2;
          Object.assign(el.style, { left: `${x.x - x.w / 2 + j}px`, top: `${x.y}px`, width: `${x.w}px`, height: `${x.h}px`, zIndex: String(Math.round(x.y + x.h) + 1) });
          return el;
        }));
      }
      // the HUD's flash (my timing, a miss)
      const hd = hud.current;
      if (hd) {
        const fl = hd.querySelector<HTMLElement>('.flash');
        const on = flashText && performance.now() - flashAt < 1200;
        if (fl) { fl.textContent = on ? flashText : ''; fl.style.opacity = on ? '1' : '0'; }
      }
      // the hitting line: a strip under me, REACH either side of me and just in front, while a ball comes my way; it
      // lights up while the ball's shadow is in it (the moment to swing). Serving: a ring at the top of the toss.
      const ze = zoneEl.current, te = topEl.current;
      if (ze) {
        const sNow = shotNow(s), m = s.match;
        const coming = me.end >= 0 && !!sNow && sNow.by !== me.end && (!m || m.phase === 'rally') && t - sNow.t0 < path(sNow).dead && playable(sNow, t - sNow.t0, m ? deuceOf(m.played) : true);
        if (coming) {
          const ly = me.y + toNet(me.end) * 4;
          const bb = ballNow();
          const inZone = !!bb && Math.abs(bb.x - me.x) <= REACH && Math.abs(bb.y - ly) <= 4 && bb.h <= REACH_H && ballAt(sNow!, t - sNow!.t0).bounced < 2;
          ze.style.display = '';
          ze.style.transform = `translate(${(me.x - REACH).toFixed(1)}px, ${(ly - 1.5).toFixed(1)}px)`;
          ze.className = `tennis-zone${inZone ? ' on' : ''}`;
          // (drawn in front of everything, an outline the body shows through: so it is seen past me, and past the near rail)
          ze.style.zIndex = '400';
        } else ze.style.display = 'none';
      }
      if (te) {
        const m = s.match, srvId = m ? (m.srv === 0 ? m.a : m.b) : '';
        const e = srvId ? s.ends.indexOf(srvId) : -1;
        if (s.toss && m && m.phase === 'serve' && e >= 0 && t - s.toss.t < TOSS_DROP) {
          const top = tossBall(s.toss, e)(TOSS_TOP);
          te.style.display = '';
          te.style.transform = `translate(${(top.x - 4).toFixed(1)}px, ${(top.y - top.h - 4).toFixed(1)}px)`;
          te.style.zIndex = String(Math.round(top.y) + 3);
          te.className = `tennis-top${Math.abs(t - s.toss.t - TOSS_TOP) < 45 ? ' on' : ''}`;
        } else te.style.display = 'none';
      }
      const ce = catchEl.current;
      if (ce) ce.dataset.serve = s.match?.phase === 'serve' && (s.match.srv === 0 ? s.match.a : s.match.b) === id ? s.toss ? 'hit' : 'toss' : '';
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [mini]);

  // the call, with a chime, once each
  const callKey = st?.call ? `${st.call.at}` : '';
  const lastCall = useRef('');
  useEffect(() => {
    if (!callKey || mini || lastCall.current === callKey) return;
    lastCall.current = callKey;
    if (st?.call && now() - st.call.at < 1500) chime(st.call.kind);
  }, [callKey, mini]);

  if (!st) return null;
  const t = now();
  const m = st.match, d = st.drill;
  const short = (id: string | null | undefined, n = 9) => (id ? (users[id]?.name ?? st.rec.w[id]?.name ?? '?') : '').slice(0, n).toUpperCase();
  const hole = (x: number, y: number, rx: number, ry: number, inner = 0) => `radial-gradient(${rx}px ${ry}px at ${x + DUSK_OVER}px ${y + DUSK_OVER}px, rgba(0,0,0,${inner}) 0%, rgba(0,0,0,${0.35 + inner * 0.5}) 45%, #000 100%)`;
  const holes = layout.lights.map((l) => hole(l.x, l.y, l.rx * 1.15, l.ry * 1.15, 0.25)).join(', ');
  const rows = T.score.rows as number[][];
  // the scoreboard's two rows: in a match the players and their points; in a drill the player's run and their best
  const board: { name: string; pts: string; serve: boolean }[] = m
    ? [{ name: short(m.a), pts: String(m.pts[0]), serve: m.srv === 0 && m.phase !== 'over' }, { name: short(m.b), pts: String(m.pts[1]), serve: m.srv === 1 && m.phase !== 'over' }]
    : d ? [{ name: short(d.uid), pts: String(d.run), serve: false }, { name: 'MACHINE BEST', pts: String(Math.max(d.best, st.rec.runs[d.uid]?.n ?? 0)), serve: false }]
      : [{ name: 'COURT FREE', pts: '', serve: false }, { name: '', pts: '', serve: false }];
  const strip = m ? `FIRST TO ${TO}${m.best ? ` · RALLY ${Math.max(m.best, m.rally)}` : ''}` : st.rec.rally ? `RALLY RECORD ${st.rec.rally.n}: ${st.rec.rally.a.slice(0, 7).toUpperCase()}/${st.rec.rally.b.slice(0, 7).toUpperCase()}` : 'NO RALLY RECORD YET';
  const call = st.call && t - st.call.at < 1700 ? st.call : null;
  const banner = m ? (m.phase === 'over' && m.winner != null ? `${nameOf(m.winner === 0 ? m.a : m.b)} wins ${Math.max(...m.pts)}-${Math.min(...m.pts)}!` : m.phase === 'point' && m.change ? 'Change ends' : m.phase === 'serve' ? `${nameOf(m.srv === 0 ? m.a : m.b)} to serve${m.second ? ' (second serve)' : ''}` : '') : '';
  const meName = meU?.id ?? '';
  const serving = !!m && m.phase === 'serve' && (m.srv === 0 ? m.a : m.b) === meName;
  const clickEnd = (k: number) => (e: ReactPointerEvent) => {
    e.stopPropagation();
    if (st.ends[k] && st.ends[k] !== meName) return toast(`${nameOf(st.ends[k]!)} is playing at that end.`);
    me.joined = '';
    send({ t: 'place', place: 'here', x: SEATS[ENDS[k]].x, y: SEATS[ENDS[k]].y, seat: `b${ENDS[k]}` });
    toast(st.ends[1 - k] ? `Onto court: ${nameOf(st.ends[1 - k]!)} is at the other end. First to ${TO}!` : 'Onto court: the ball machine will feed you. Click the far court to swing.');
  };
  const roomXY = (e: ReactPointerEvent) => {
    const r = (e.currentTarget as HTMLElement).getBoundingClientRect();
    return { x: ((e.clientX - r.left) / r.width) * layout.w, y: ((e.clientY - r.top) / r.height) * layout.h };
  };
  const onDown = (e: ReactPointerEvent) => {
    e.stopPropagation(); e.preventDefault();
    const p = roomXY(e);
    me.aim = p;
    if (halfOf(p.y) !== me.end) swing(p.x, p.y);                  // the other side of the net: swing, aimed there
    else if (serving) { if (st.toss) swing(C.cx, me.end === 0 ? C.svb - 20 : C.svt + 20); else { me.to = { x: p.x, y: me.y }; } }
    else { me.to = clampTo(me.end, p.x, p.y); }                   // my own side: run there
  };
  const deuce = m ? deuceOf(m.played) : true;
  const box_ = m && m.phase === 'serve' && serving ? (() => { const s = serveSpot(me.end, deuce), left = s.x < C.cx; return me.end === 1 ? [left ? C.cx : C.sl, C.svt, (C.sr - C.sl) / 2, C.net - C.svt] : [left ? C.cx : C.sl, C.net, (C.sr - C.sl) / 2, C.svb - C.net]; })() : null;

  return (
    <>
      {/* the ball and its shadow, the rackets, the machine */}
      <i ref={zoneEl} className="tennis-zone" style={{ display: 'none', width: REACH * 2, zIndex: 2 }} />
      <i ref={topEl} className="tennis-top" style={{ display: 'none' }} />
      <i ref={shadowEl} className="tennis-shadow" style={{ display: 'none', zIndex: 3 }} />
      <i ref={ballEl} className="tennis-ball" style={{ width: BALL_CELL, height: BALL_CELL, backgroundSize: `${BALL_CELL * BALL_N}px ${BALL_CELL}px`, display: 'none' }} />
      {[0, 1].map((e) => <i key={e} ref={(el) => { rkEls.current[e] = el; }} className="tennis-racket" style={{ width: RK_CELL, height: RK_CELL, backgroundSize: `${RK_CELL * RK_N}px ${RK_CELL * RACKETS.length}px`, display: 'none' }} />)}
      <i ref={machEl} className="tennis-machine" style={{ width: MW, height: MH, backgroundSize: `${MW * 2}px ${MH}px` }} />
      <div ref={hopEl} className="tennis-layer" />
      <div ref={shakeEl} className="tennis-layer" />
      {/* the service box to aim at, faintly, while I serve */}
      {box_ && <i className="tennis-box" style={{ ...box(box_), zIndex: 4 }} />}
      {/* the scoreboard: flip cards, the serve lamp, the strip */}
      {rows.map((r, k) => (
        <div key={k}>
          <b className={`tennis-name${lit ? ' lit' : ''}`} style={{ ...box(r.slice(0, 4)), zIndex: lit ? 2984 : T.score.z }}>{board[k].name}</b>
          <b key={`${board[k].pts}:${k}`} className={`tennis-flip${lit ? ' lit' : ''}`} style={{ ...box(r.slice(4, 8)), zIndex: lit ? 2984 : T.score.z }}>{board[k].pts.padStart(2, ' ').split('').map((c, i) => <span key={i}>{c}</span>)}</b>
          {board[k].serve && <i className="tennis-lamp" style={{ left: r[8] - 1.5, top: r[9] - 1.5, zIndex: lit ? 2984 : T.score.z }} />}
        </div>
      ))}
      <b className={`tennis-strip${lit ? ' lit' : ''}`} style={{ ...box(T.score.strip), zIndex: lit ? 2984 : T.score.z }}>{strip}</b>
      {/* the call, where the ball was */}
      {call && <b key={call.at} className={`tennis-call ${call.kind}`} style={{ left: Math.max(30, Math.min(layout.w - 30, call.x)), top: call.y - 30, zIndex: 3500 }}>{call.text}</b>}
      {banner && <b className="tennis-banner" style={{ zIndex: 3500 }}>{banner}</b>}
      {!banner && st.last && t - st.lastAt < 6000 && <b className="tennis-banner" style={{ zIndex: 3500 }}>{st.last}</b>}
      {/* the bell on the hut's counter ringing */}
      {performance.now() - bellAt < 900 && <i className="tennis-ring" style={{ left: T.windows[0][0] + 4, top: T.windows[0][1] + T.windows[0][3] - 10, zIndex: 2990 }} />}
      {/* night: dark, with the floodlights' pools let through, the lamps glowing, the hut's window */}
      <i className="tennis-dusk" style={{ inset: -DUSK_OVER, opacity: dusk, zIndex: 2980, maskImage: holes, WebkitMaskImage: holes } as CSSProperties} />
      {night > 0.3 && (T.lamps as number[][]).map(([x, y], j) => <i key={`g${j}`} className="tennis-glow" style={{ left: x - 16, top: y - 9, width: 32, height: 18, zIndex: 2982, opacity: Math.min(1, (night - 0.3) * 2) }} />)}
      {night > 0.3 && (T.windows as number[][]).map((rr, j) => <i key={`w${j}`} className="tennis-window" style={{ ...box(rr), zIndex: 2983, opacity: Math.min(0.85, (night - 0.3) * 1.6) }} />)}
      {/* clicks: taking an end; the scoreboard, the umpire's chair, the hoppers, the rack, the bell */}
      {!mini && !onCourt && [0, 1].map((k) => (
        <i key={`e${k}`} className="tennis-hot" title={st.ends[k] ? `${nameOf(st.ends[k]!)} is playing at this end` : `Take the ${k === 0 ? 'far' : 'near'} end of the court and play`} style={{ ...box(SEATS[ENDS[k]].hit), zIndex: 30 }} onPointerDown={clickEnd(k)} onClick={(e) => e.stopPropagation()} />
      ))}
      {!mini && <i className="tennis-hot tennis-scorehot" title={panel ? 'Shut the records' : 'The scoreboard: click for the records'} style={{ ...box(T.score.box), zIndex: 2990 }} onClick={(e) => { e.stopPropagation(); setPanel((p) => !p); }} />}
      {!mini && <i className="tennis-hot" title="The umpire's chair: what's the score?" style={{ ...box(T.chair), zIndex: 2990 }} onClick={(e) => { e.stopPropagation(); umpire(st); }} />}
      {!mini && (T.hoppers as number[][]).map(([x, y], j) => <i key={`h${j}`} className="tennis-hot" title="A hopper of balls: bounce one" style={{ left: x - 8, top: y - 22, width: 16, height: 24, zIndex: 2990 }} onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'bounce' }); }} />)}
      {!mini && <i className="tennis-hot" title={`The racket rack: borrow a different racket (yours is ${['red', 'blue', 'yellow', 'green', 'black'][st.rec.racket[meName] ?? 0]})`} style={{ ...box(T.rack), zIndex: 2990 }} onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'racket' }); }} />}
      {!mini && <i className="tennis-hot" title="Ring the bell on the hut's counter" style={{ ...box(T.windows[0]), zIndex: 2990 }} onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'bell' }); }} />}
      {/* on court: the room's clicks are mine (my half: run there; theirs: swing at it) */}
      {onCourt && <i ref={catchEl} className="tennis-catch" title={serving ? (st.toss ? 'Hit it! (click where to serve)' : 'Click to toss the ball up') : 'Click their side to swing, yours to run (W A S D too)'} style={{ inset: 0, zIndex: 2995 }}
        onPointerDown={onDown} onPointerMove={(e) => { me.aim = roomXY(e); }} onClick={(e) => e.stopPropagation()} onContextMenu={(e) => { e.preventDefault(); e.stopPropagation(); }} />}
      {/* my HUD */}
      {onCourt && (
        <div ref={hud} className="tennis-hud" style={{ zIndex: 3600 }} onPointerDown={(e) => e.stopPropagation()} onClick={(e) => e.stopPropagation()}>
          <span>{m ? `${short(m.a, 8)} ${m.pts[0]} - ${m.pts[1]} ${short(m.b, 8)}` : d ? `Run ${d.run} · best ${Math.max(d.best, st.rec.runs[meName]?.n ?? 0)}` : 'On court'}</span>
          <span className="keys">{serving ? (st.toss ? 'Click their court: hit it at the top!' : 'Click to toss') : 'W A S D or click your half: run · click their half (or Space): swing'}</span>
          <button type="button" onClick={(e) => { e.stopPropagation(); leaveCourt(); }}>Leave court (Esc)</button>
          <span className="flash" />
        </div>
      )}
      {panel && !mini && (
        <div className="tennis-panel" style={{ zIndex: 3800 }} onClick={(e) => { e.stopPropagation(); setPanel(false); }} title="Click (or Esc) to shut">
          <h4>Matches won</h4>
          {Object.keys(st.rec.w).length ? Object.entries(st.rec.w).sort((a, b) => b[1].w - a[1].w || a[1].l - b[1].l).slice(0, 8).map(([id, r], i) => (
            <span key={id} className={id === meName ? 'me' : ''}><em>{i + 1}</em>{users[id]?.name ?? r.name}<b>{r.w}-{r.l}</b></span>
          )) : <span className="none">No matches played yet.</span>}
          <h4>Longest rally</h4>
          {st.rec.rally ? <span><em />{st.rec.rally.a} &amp; {st.rec.rally.b}<b>{st.rec.rally.n}</b><i>{new Date(st.rec.rally.at).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}</i></span> : <span className="none">Four shots or more makes a record.</span>}
          <h4>Best run off the machine</h4>
          {Object.keys(st.rec.runs).length ? Object.entries(st.rec.runs).sort((a, b) => b[1].n - a[1].n).slice(0, 6).map(([id, r], i) => (
            <span key={id} className={id === meName ? 'me' : ''}><em>{i + 1}</em>{users[id]?.name ?? r.name}<b>{r.n}</b></span>
          )) : <span className="none">Nobody has drilled yet.</span>}
        </div>
      )}
    </>
  );
}
let machineFired = 0;

/** The umpire's chair, asked the score. */
function umpire(st: Tennis) {
  const m = st.match;
  ding();
  if (!m) return toast(st.drill ? `"${nameOf(st.drill.uid)} has ${st.drill.run} in a row off the machine."` : '"Quiet, please." (Nobody is playing: take an end!)');
  const [a, b] = m.pts, srv = m.srv === 0 ? m.a : m.b, other = m.srv === 0 ? m.b : m.a, ps = m.srv === 0 ? a : b, po = m.srv === 0 ? b : a;
  toast(m.phase === 'over' ? `"Game, set and match, ${nameOf(m.winner === 0 ? m.a : m.b)}."` : ps === po ? `"${ps} all. ${nameOf(srv)} to serve."` : `"${ps}-${po}, ${ps > po ? nameOf(srv) : nameOf(other)}."`);
}

/** A ball into the fence right by me, watching: now and then, I hear about it. */
function nearMe(x: number, y: number, inMs: number) {
  const id = myId(), p = id ? drawn.get(id) : undefined;
  if (!p || me.end >= 0) return;
  if (Math.hypot(p.x - x, p.y - y) < 40 && Math.random() < 0.7) window.setTimeout(() => toast('Heads up! A ball clatters into the fence beside you.'), Math.max(0, inMs));
}
