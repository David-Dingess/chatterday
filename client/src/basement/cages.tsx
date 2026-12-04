// The batting cages (scripts/basement/cages.py draws them; server/basement/cages.ts deals the pitches, judges the swings
// and keeps the records; the rules both share are in ./cages-logic.ts).
//
// Click a cage to walk into its box; once there, ten pitches come. The machine's arm winds and throws, the ball comes
// down the cage (growing as it nears, its shadow under it), and a click anywhere (or Space) swings. The server says
// what came of it: the ball flies off the bat for everybody to see (a home run rings the sign at the back), or it is a
// foul into the side net, a tip into the pad, a whiff. While I bat a view from the plate fills the scene, where the
// timing is easiest to read, with the count and the home runs; Esc (or Step out) leaves the box.
//
// Drawn over the picture besides: every cage's arm, ball, batter's bat and swing, the bulbs chasing round the speed
// boards (quicker while somebody bats), the HOME RUN signs lighting up, the scoreboard (who is batting where, and the
// records), the token machine dropping a token, and the night (the lamps' pools let through the dark).
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, MouseEvent as ReactMouseEvent } from 'react';
import { hooks, send, toast, useStore } from '../store';
import { drawn } from './index';
import type { FitLayout, FitPose, FitProps } from './index';
import { daylight } from './outside.tsx';
import { kit } from './yardkit.tsx';
import { BAT_MS, CAGES, current, HIT, ID, leaders, PITCHES, ptsOf, SOLID, TAKE_MS, WIND_MS, WORD } from './cages-logic';
import type { Cages, Out, Pitch, Round } from './cages-logic';
import { LAYOUT } from './cages.gen';
import { INK, Mat, mix, rgb } from '../draw/kit.ts';
import { AIM_PAD } from '../draw/avatar.ts';
import { aimLayers, AIM_STEP } from '../nerf';
import { rowIndex, sheetOf, SPRITE_UP } from '../sprites';
import { BAT_STYLE } from '../guns.ts';
import './cages.css';

type Cage = { x0: number; cx: number; pivot: number[]; plate: number[]; bat: number[]; sign: number[]; board: number[]; bulbs: number[][];
  spot: number; hit: number[]; gate: number[]; wallL: number; wallR: number };
const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats as FitLayout['seats'];
const CG = T.cages as Cage[];
const GEO = T.geom as { back: number; near: number; netH: number; plateY: number; cw: number };
const [ARM_CELL, ARM_N] = T.sheets.arm as number[];
const [BALL_CELL, BALL_SIZES] = T.sheets.ball as [number, number[]];
const [TOK_CELL, TOK_N] = T.sheets.token as number[];
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const nameOf = (id: string) => useStore.getState().users[id]?.name ?? 'Somebody';
const myId = () => useStore.getState().me?.id ?? '';
const cagesState = () => useStore.getState().fits[ID] as Cages | undefined;
const DUSK_OVER = 3;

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

/** My own swing, drawn at once (the server's word on it comes a moment later): which round and pitch, when (server ms). */
let mine: { rid: number; k: number; t: number } | null = null;
/** Swings into thin air between pitches (they count for nothing; the bat still goes round). */
let air: { cage: number; t: number } | null = null;
/** What has been heard and shown already, so each sound plays once. */
const heard = new Set<string>();
/** The token dropping, and the rattles of the fence: for the room to draw. */
let tokenAt = 0;
type Shake = { x: number; y: number; at: number; w: number; h: number };
const shakes: Shake[] = [];

hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.state?.now) heardNow(Number(d.state.now));
  if (d.op === 'note' && d.text) { toast(String(d.text)); if (d.perfect) fanfare(); }
  if (d.op === 'token') { tokenAt = performance.now(); clunk(); if (d.by === myId()) toast(`A token drops in the tray: you have ${cagesState()?.cards[myId()]?.tokens ?? 1}.`); }
});

// ── sounds ──
function snd() { return kit(ID, true); }
function clunk() { const k = snd(); if (!k) return; k.tone(k.now, 320, 120, 0.12, 0.25, 'square'); k.burst(k.now + 0.05, 0.08, 'lowpass', 900, 0.4); k.tone(k.now + 0.18, 900, 700, 0.05, 0.08, 'triangle'); }
function fanfare() { const k = snd(); if (!k) return; [523, 659, 784, 1047, 784, 1047].forEach((f, i) => k.tone(k.now + i * 0.12, f, f, 0.16, 0.08, 'square')); }
function pitchSound(at: number) { const k = snd(); if (!k) return; const t = k.now + Math.max(0, at) / 1000; k.tone(t, 140, 60, 0.18, 0.25, 'triangle'); k.burst(t, 0.12, 'lowpass', 500, 0.35); }
function swingSound() { const k = snd(); if (!k) return; k.burst(k.now, 0.16, 'bandpass', 1400, 0.25); }
function outSound(o: Out, at: number) {
  const k = snd();
  if (!k) return;
  const t = k.now + Math.max(0, at) / 1000;
  if (o === 'homer' || o === 'liner') { k.burst(t, 0.06, 'highpass', 2600, 0.9); k.tone(t, 1900, 900, 0.09, 0.22, 'triangle'); }
  else if (o === 'fly' || o === 'grounder' || o === 'foul') { k.burst(t, 0.05, 'highpass', 2000, 0.6); k.tone(t, 1300, 600, 0.07, 0.14, 'triangle'); }
  else if (o === 'tip') k.burst(t, 0.04, 'highpass', 3000, 0.4);
}
function thud(at: number) { const k = snd(); if (!k) return; k.burst(k.now + Math.max(0, at) / 1000, 0.14, 'lowpass', 260, 0.6); }
function rattle(at: number) { const k = snd(); if (!k) return; const t = k.now + Math.max(0, at) / 1000; for (let i = 0; i < 5; i++) k.burst(t + i * 0.035, 0.05, 'highpass', 3600 - i * 200, 0.3 * (1 - i * 0.15)); }
function ding(at: number) { const k = snd(); if (!k) return; const t = k.now + Math.max(0, at) / 1000; k.tone(t, 1320, 1300, 0.7, 0.12, 'sine'); k.tone(t, 2640, 2600, 0.4, 0.04, 'sine'); }

// ── where things are ──
type P3 = { x: number; y: number; h: number };
const ARRIVE_H = 18;
/** The arm's angle (turns: 0 pointing at the batter, a quarter straight up) t ms after the pitch leaves it (less than 0:
 *  winding up). Round it goes one way: down at rest, wound back and down, back up behind, over the top and through. */
function armAngle(t: number) {
  if (t < -WIND_MS || t > 1200) return -0.1 + 0.01 * Math.sin(t / 300);
  if (t < -130) { const w = (t + WIND_MS) / (WIND_MS - 130); return -0.1 - 0.55 * (w * w * (3 - 2 * w)); }
  if (t < 0) return -0.65 - 0.2 * ((t + 130) / 130);
  if (t < 260) return -0.85 - 0.25 * (t / 260);
  return -1.1;
}
const armTip = (pv: number[], a: number) => { const r = a * Math.PI * 2; return { x: pv[0] + 1.5 * Math.cos(r) + 0.88 * Math.sin(r), y: pv[1] + 7.15 * Math.cos(r) - 13 * Math.sin(r) }; };
/** Where a pitch leaves the arm: the arm's tip at its release, on the ground below it and how high. */
function release(c: Cage): P3 {
  const tip = armTip(c.pivot, -0.85), gy = c.pivot[1] + 24;
  return { x: tip.x, y: gy, h: gy - tip.y };
}
/** The pitch u of the way (0 to 1, and on past) from the arm to the plate. */
function pitchAt(c: Cage, k: number, p: Pitch, u: number): P3 {
  const r = release(c), spec = CAGES[k];
  const tx = c.plate[0], ty = c.plate[1], th = ARRIVE_H + p.hi * 5;
  const wob = spec.knuckle ? spec.knuckle * Math.sin(p.wob + u * 7.5) * Math.min(1, u * 1.6) : 0;
  return { x: r.x + (tx - r.x) * u + wob, y: r.y + (ty - r.y) * u, h: r.h + (th - r.h) * u + spec.lob * 4 * u * (1 - u) * (u <= 1 ? 1 : 0) };
}

/** A ball's way after the bat, or past it: segments from point to point (ground x, y and height), each with an arc over
 *  the straight line; times in ms from the contact (or the ball reaching the plate). hits: when it rings the sign, rattles
 *  a net (where), thuds into the pad. */
type Seg = { t0: number; t1: number; a: P3; b: P3; arc: number };
type Flight = { segs: Seg[]; total: number; sign: number; net: { t: number; x: number; y: number } | null; pad: number; t0: number };
const flights = new Map<string, Flight>();
function flightOf(c: Cage, k: number, p: Pitch, key: string): Flight {
  let f = flights.get(key);
  if (f) return f;
  const o = p.out!;
  const segs: Seg[] = [];
  let t = 0;
  const add = (dt: number, a: P3, b: P3, arc: number) => { segs.push({ t0: t, t1: t + dt, a, b, arc }); t += dt; };
  const back = GEO.back, near = GEO.near, plateY = c.plate[1];
  const xl = c.wallL + 3, xr = c.wallR - 3;
  let sign = -1, pad = -1, net: Flight['net'] = null;
  // where the bat met it (or where it was when it should have been)
  const contact = !(o === 'whiff' || o === 'take');
  const tc = contact ? p.sw! + BAT_MS : p.ms;
  const s = pitchAt(c, k, p, contact ? Math.max(0.6, Math.min(1.15, tc / p.ms)) : 1);
  const bounces = (from: P3, dx: number, dy: number, n: number, h0: number) => {
    let cur = from, h = h0;
    for (let i = 0; i < n; i++) {
      const nx = Math.max(xl, Math.min(xr, cur.x + dx / n)), ny = Math.max(back + 3, Math.min(near - 3, cur.y + dy / n));
      add(160 + 110 * h / 8, cur, { x: nx, y: ny, h: 0 }, h);
      cur = { x: nx, y: ny, h: 0 }; h *= 0.45;
    }
    add(500, cur, { x: cur.x + dx * 0.15, y: Math.max(back + 3, Math.min(near - 3, cur.y + dy * 0.15)), h: 0 }, 0);
  };
  const rad = ((p.dir ?? 0) * Math.PI) / 180;
  const along = (dist: number) => {                                      // dist dots up the cage at the angle, kept inside
    let x = s.x + Math.sin(rad) * dist, y = s.y - Math.cos(rad) * dist;
    let hitWall = false;
    if (x < xl || x > xr) { const lim = x < xl ? xl : xr; const k2 = (lim - s.x) / (x - s.x || 1); x = lim; y = s.y + (y - s.y) * k2; hitWall = true; }
    return { x, y: Math.max(back + 2, y), wall: hitWall };
  };
  switch (o) {
    case 'homer': {
      const tgt = { x: Math.max(c.sign[0] + 6, Math.min(c.sign[0] + c.sign[2] - 6, s.x + Math.sin(rad) * 120)), y: back + 1, h: back - (c.sign[1] + c.sign[3] / 2) };
      add(820, s, tgt, 26);
      sign = t;
      add(380, tgt, { x: tgt.x + (p.dir ?? 0) * 0.1, y: back + 5, h: 0 }, 2);
      bounces({ x: tgt.x, y: back + 5, h: 0 }, 6, 14, 2, 6);
      break;
    }
    case 'liner': case 'fly': {
      const dist = (plateY - back) * (p.d ?? 0.7);
      const e = along(dist);
      const peak = o === 'fly' ? 46 + (p.d ?? 0.5) * 20 : 8;
      const land = { x: e.x, y: e.y, h: o === 'liner' ? 4 : 0 };
      add(o === 'fly' ? 1300 : 560, s, land, peak);
      if (e.wall || e.y <= back + 2) { net = { t, x: e.x, y: e.y }; add(300, land, { x: e.x + (e.x < c.cx ? 4 : -4), y: e.y + 4, h: 0 }, 3); bounces({ x: e.x + (e.x < c.cx ? 4 : -4), y: e.y + 4, h: 0 }, 0, 10, 2, 4); }
      else bounces(land, Math.sin(rad) * 30, -Math.cos(rad) * 36, 3, o === 'fly' ? 10 : 6);
      break;
    }
    case 'grounder': {
      const dist = (plateY - back) * (p.d ?? 0.5);
      const e = along(dist);
      add(140, s, { x: s.x + Math.sin(rad) * 8, y: s.y - Math.cos(rad) * 8, h: 0 }, 0);
      bounces({ x: s.x + Math.sin(rad) * 8, y: s.y - Math.cos(rad) * 8, h: 0 }, e.x - s.x, e.y - s.y, 4, 5);
      if (e.wall) net = { t: t - 600, x: e.x, y: e.y };
      break;
    }
    case 'foul': {
      const e = along(60);
      add(240, s, { x: e.x, y: e.y, h: 22 }, 6);
      net = { t, x: e.x, y: e.y };
      add(340, { x: e.x, y: e.y, h: 22 }, { x: e.x + (e.x < c.cx ? 3 : -3), y: e.y + 3, h: 0 }, 0);
      bounces({ x: e.x + (e.x < c.cx ? 3 : -3), y: e.y + 3, h: 0 }, e.x < c.cx ? 8 : -8, 10, 2, 4);
      break;
    }
    default: {                                                             // tip, whiff, take: on into the pad on the near net
      const fast = o === 'tip' ? 0.6 : 1;
      const end = { x: c.cx + (o === 'tip' ? (p.dir ?? 0) * 0.3 : (s.x - c.cx) * 1.2), y: near - 2, h: Math.max(6, s.h - 4) };
      add(Math.round(p.ms * 0.2 * fast) + 40, s, end, o === 'tip' ? 6 : 0);
      pad = t;
      add(260, end, { x: end.x, y: near - 6, h: 0 }, 0);
      bounces({ x: end.x, y: near - 6, h: 0 }, (p.dir ?? 0) * 0.2 - 3, -18, 2, 5);
    }
  }
  f = { segs, total: t, sign, net, pad, t0: p.at + tc };
  flights.set(key, f);
  if (flights.size > 24) flights.delete(flights.keys().next().value as string);
  return f;
}
function flightAt(f: Flight, t: number): P3 {
  const g = f.segs.find((s) => t >= s.t0 && t < s.t1) ?? f.segs[f.segs.length - 1];
  const u = Math.max(0, Math.min(1, (t - g.t0) / Math.max(1, g.t1 - g.t0)));
  return { x: g.a.x + (g.b.x - g.a.x) * u, y: g.a.y + (g.b.y - g.a.y) * u, h: g.a.h + (g.b.h - g.a.h) * u + g.arc * 4 * u * (1 - u) };
}

/** When a batter's swing began (server ms), if one is going for this round: mine as I clicked it, anybody's as the
 *  server has it. */
function swingStart(r: Round): number | null {
  if (mine && mine.rid === r.id && r.by === myId()) return mine.t;
  let best: number | null = null;
  for (const p of r.p) if (p.sw != null && p.out !== 'take') best = p.at + p.sw;
  if (air && r.by === myId() && air.cage === r.cage && (best == null || air.t > best)) best = air.t;
  return best;
}
const SWING = 220;
/** The bat in the batter's hands (client/src/guns.ts gunPic). */
/** The bat's angle on the picture, side on facing the plate (radians: 0 level, pointing across the plate; less than 0
 *  up, less than -PI/2 back behind the head), `t` ms into a swing (null: stood in), as a real swing goes: cocked behind
 *  the head at the ready, its end swaying a little; whipped over and through, level across the plate BAT_MS after the
 *  click (the hit), on through in front into the follow-through; held, then brought back round behind the head. */
const READY = -2.3, FOLLOW = 1.1;
function batAng(t: number | null): number {
  if (t == null || t < 0 || t > 1000) return READY + 0.06 * Math.sin(Date.now() / 420);
  if (t < BAT_MS) { const e = (t / BAT_MS) ** 2; return READY * (1 - e); }
  if (t < SWING) { const u = (t - BAT_MS) / (SWING - BAT_MS); return FOLLOW * (1 - (1 - u) * (1 - u)); }
  if (t < 560) return FOLLOW;
  const u = (t - 560) / 440, e = u * u * (3 - 2 * u);
  return FOLLOW + (READY - FOLLOW) * e;
}
/** The arms and the bat at angle `ang` (batAng). The arms' drawing never points a bat behind somebody, but a bat up and
 *  back over the head of somebody facing the plate is, on the picture, a bat up and forward of the same body facing the
 *  other way (the arms start at the shoulders' middle either way): so behind the head it is drawn facing away, all of it
 *  behind the body, and from straight up on facing the plate, the hands coming through in front. */
function batLayers(user: Parameters<typeof aimLayers>[0], ang: number): ReturnType<typeof aimLayers> {
  if (ang >= -Math.PI / 2) return aimLayers(user, 'side', false, ang, BAT_STYLE, true);
  // cocked: the arms and the bat both behind the body (the hands at the rear shoulder, the bat up past the back of the head)
  const l = aimLayers(user, 'side', false, ang, BAT_STYLE, false);
  let got = cocked.get(l);
  if (!got) {
    const w = l.behind.width, h = l.behind.height, b = new ImageData(new Uint8ClampedArray(l.behind.data), w, h), f = l.front.data;
    for (let i = 0; i < f.length; i += 4) if (f[i + 3] >= 128) { b.data[i] = f[i]; b.data[i + 1] = f[i + 1]; b.data[i + 2] = f[i + 2]; b.data[i + 3] = f[i + 3]; }
    got = { behind: b, front: new ImageData(w, h), muzzle: l.muzzle };
    cocked.set(l, got);
  }
  return got;
}
const cocked = new WeakMap<object, ReturnType<typeof aimLayers>>();

/** Which cage's box I am stood in just now (arrived, not on my way), or -1. */
function myBox(): number {
  const s = useStore.getState(), p = s.me ? s.presence[s.me.id] : undefined;
  if (!p || p.floor !== ID || p.place !== 'here') return -1;
  const n = Number(/^b(\d+)$/.exec(p.at?.seat ?? '')?.[1] ?? -1);
  const k = CG.findIndex((c) => c.spot === n);
  if (k < 0) return -1;
  const q = SEATS[n], at = s.me ? drawn.get(s.me.id) : undefined;
  return !at || (Math.abs(at.x - q.x) < 3 && Math.abs(at.y - q.y) < 3) ? k : -1;
}
const myRound = (st: Cages | undefined) => { const id = myId(); const k = st ? st.rounds.findIndex((r) => !!r && r.by === id) : -1; return k >= 0 ? { k, r: st!.rounds[k]! } : null; };

/** Swing at the pitch coming (or, if none is on its way, at nothing). */
function swing() {
  const st = cagesState(), m = myRound(st);
  if (!m || m.r.end) return;
  const t = now();
  const n = current(m.r);
  const p = n >= 0 ? m.r.p[n] : null;
  const busy = swingStart(m.r);
  if (busy != null && t - busy < 700) return;                           // (still coming round from the last one)
  swingSound();
  if (p && t >= p.at && t <= p.at + p.ms + TAKE_MS) {
    mine = { rid: m.r.id, k: n, t };
    send({ t: 'fit', id: ID, op: 'swing', k: n, ms: Math.round(t - p.at) });
  } else air = { cage: m.k, t };
}

// ── how a batter is drawn: side on, facing the plate, from the armless side row (the room draws the arms and the bat
// to fit over it: see the Room's batEls) ──
export function pose(uid: string, key: string): FitPose | null {
  const m = /^b(\d+)$/.exec(key);
  if (!m) return null;
  const k = CG.findIndex((c) => c.spot === Number(m[1]));
  if (k < 0) return null;
  return { row: 'aim_side', first: 1, frames: 1, ms: 1000, flip: true };
}

const SAYS: Record<number, string> = {};
CG.forEach((c, k) => { SAYS[c.spot] = `The ${CAGES[k].name} cage: step in and bat (ten pitches)`; });
(T.bleachers as number[]).forEach((n) => { SAYS[n] = 'Sit in the bleachers'; });
(T.benches as number[]).forEach((n) => { SAYS[n] = 'Sit and watch the batters'; });
(T.picnic as number[]).forEach((n) => { SAYS[n] = 'Sit at the picnic table'; });
(T.bench as number[]).forEach((n) => { SAYS[n] = 'Sit on the bench by the bus stop'; });
export const says = (seat: number) => SAYS[seat];

// ── the view from the plate, while I bat ──
// Drawn as the room is drawn: pixel art, dots lit from the top left with a lit edge and a shaded one, dark outlines, the
// cages' own colours, and the cages' own pieces (the machine, its arm, the L-screen, the buckets, the pines: the very
// pictures the scene is made of). The art is about the room's own size of dot: the canvas is a whole number of screen
// pixels to each of its dots (never a blur), and its dots are as big as the room's give or take a fraction.
//
// A camera behind the plate and above a batter's head looks up the cage at the machine. Its own 3D, in the room's
// dots: x across the cage from its middle (+ to the right), z up the cage from the plate (+ towards the machine), h up
// off the turf. A point of the room (x, y, h) is (x - cx, plateY - y, h) here. The ground is worked out dot by dot
// from where each dot of the view looks (turf, dirt, chalk, the plate, in the room's own grain), the nets and posts
// are drawn in perspective, and the pieces stand in it at their own size.
//
// The timing: the server counts a swing bang on when the click comes BAT_MS before the ball reaches the plate (it
// judges e = click + BAT_MS - arrival, by its clock, which `now()` follows). Every pitch's path in here is laid so that
// at that very instant the ball is at the dead centre of the view, between the two marks, whatever its speed: click as
// it passes between them. Clicked early, it was still above them; late, already below. The bat meets it 90 ms on, over
// the plate.
type V3 = { x: number; z: number; h: number; cup?: boolean };
type Proj = { x: number; y: number; s: number; d: number };
type Cam = (x: number, z: number, h: number) => Proj;
/** The view's height, in the room's dots, about (it fills the scene: its width is the scene's, at the same size of dot). */
const VIEW = { h: 140 };
/** The camera, behind the plate and above a batter's head, looking down at a point 16 up the cage and 20 up. */
const CAM = { z: -34, h: 44 };
const TILT = Math.atan2(CAM.h - 20, 16 - CAM.z);
/** Half the view's height, as a slope from its middle. */
const TAN_HALF = 0.58;
/** The height of the line through the dead centre of the view, z up the cage. */
const onAxis = (z: number) => CAM.h - (z - CAM.z) * Math.tan(TILT);
const HUB = 24, ARM = 13, BALL_R = 1.3, NET_H = GEO.netH, HALF = GEO.cw / 2, NEAR_Z = GEO.plateY - GEO.near, REL = -0.85;
const PLATE_Y = GEO.plateY, BACK_Y = GEO.back, NEAR_Y = GEO.near, CW = GEO.cw, CX0 = CG[0].x0, CX1 = CG[0].x0 + CG.length * CW;
const machineZ = (c: Cage) => c.plate[1] - (c.pivot[1] + 24);
const armX = (c: Cage) => c.pivot[0] - c.cx - 8.5;                    // the arm swings on the machine's side, towards me

function camera(W: number, H: number): Cam {
  const F = H / 2 / TAN_HALF, cs = Math.cos(TILT), sn = Math.sin(TILT);
  return (x, z, h) => {
    const dz = z - CAM.z, dh = h - CAM.h;
    const d = Math.max(0.6, dz * cs - dh * sn), v = dz * sn + dh * cs;
    return { x: W / 2 + (F * x) / d, y: H / 2 - (F * v) / d, s: F / d, d };
  };
}

/** Where the arm's cup is at angle a (turns). */
function cupAt(c: Cage, a: number): V3 {
  const r = a * Math.PI * 2;
  return { x: armX(c), z: machineZ(c) - ARM * Math.cos(r), h: HUB + ARM * Math.sin(r) };
}

/** The pitch as the view draws it, u of the way from the arm to the plate (and on past 1, by me): out of the cup, the
 *  lob's arc, the knuckleball's flutter, high or low on the way; and at u* (BAT_MS before the plate) at the dead centre. */
function vPitch(c: Cage, k: number, p: Pitch, u: number): V3 {
  const spec = CAGES[k], R = cupAt(c, REL);
  const us = 1 - BAT_MS / p.ms;
  const zs = R.z * (1 - us), hs = onAxis(zs);
  // the lob's arc: kept low enough that the highest (hi = 1, the slowest) stays well inside the top of the view; its height
  // is what varies from lob to lob (a lob is not lifted as well)
  const big = spec.lob > 10;
  const lob = big ? spec.lob * 0.35 * (1 + 0.18 * p.hi) : spec.lob * 0.75;
  const arc = (v: number) => lob * 4 * v * (1 - v);
  const he = R.h + (hs - R.h - arc(us)) / us;                         // where it would reach the plate, to pass the centre
  const xe = (-R.x * (1 - us)) / us;
  const env = Math.min(1, u * 1.6);
  const wx = spec.knuckle ? spec.knuckle * (Math.sin(p.wob + u * 7.5) - Math.sin(p.wob + us * 7.5)) * env : 0;
  const wh = spec.knuckle ? spec.knuckle * 0.6 * (Math.cos(p.wob * 1.3 + u * 6) - Math.cos(p.wob * 1.3 + us * 6)) * env : 0;
  const lift = big ? 0 : p.hi * 16 * u * (u - us);                    // high or low on the way, never at u*
  const h = u <= 1 ? R.h + (he - R.h) * u + arc(u) : he + (he - R.h - lob * 4) * (u - 1);
  return { x: R.x + (xe - R.x) * u + wx, z: R.z * (1 - u), h: h + wh + lift };
}
/** How far past the plate a ball is still drawn (it goes by under the camera). */
const uGone = (c: Cage) => 1 + (-CAM.z - 12) / cupAt(c, REL).z;

/** The ball off the bat, from the room's flight of it: eased at first from where the view had it to where the room has
 *  it (they differ by a dot or two), kept under the roof's netting. */
function vFlight(c: Cage, k: number, q: Pitch, f: Flight, ft: number): V3 {
  const a = flightAt(f, Math.max(0, ft)), a0 = f.segs[0].a;
  const uc = Math.max(0.6, Math.min(1.15, (q.sw! + BAT_MS) / q.ms));
  const v = vPitch(c, k, q, uc), py = c.plate[1];
  const w = Math.max(0, 1 - Math.max(0, ft) / 320);
  return { x: a.x - c.cx + (v.x - (a0.x - c.cx)) * w, z: py - a.y + (v.z - (py - a0.y)) * w, h: Math.min(NET_H - 1.5, a.h + (v.h - a0.h) * w) };
}

/** Where the ball is in my cage's view at server time t (null: none to see; cup: still in the arm's cup, winding up). */
function ballIn(k: number, r: Round, t: number): V3 | null {
  const c = CG[k];
  const n = current(r), p = n >= 0 && !r.end ? r.p[n] : null;
  const tp = p ? t - p.at : -1e9;
  if (p && tp >= 0) {
    if (mine && mine.rid === r.id && mine.k === n) {                   // my swing, before the server's word on it
      const tc = mine.t + BAT_MS - p.at;
      if (Math.abs(tc - p.ms) < 140 && tp >= tc) return tp - tc < 450 ? vPitch(c, k, p, tc / p.ms) : null;
    }
    const u = tp / p.ms;
    return u < uGone(c) ? vPitch(c, k, p, u) : null;
  }
  let qi = -1;
  for (let i = r.p.length - 1; i >= 0; i--) if (r.p[i].out) { qi = i; break; }
  const q = qi >= 0 ? r.p[qi] : null;
  if (q) {
    const contact = !(q.out === 'whiff' || q.out === 'take');
    if (contact) {
      const f = flightOf(c, k, q, `${r.id}:${qi}`), ft = t - f.t0;
      if (ft < 0) return vPitch(c, k, q, (t - q.at) / q.ms);
      if (ft < f.total + 2200) return vFlight(c, k, q, f, Math.min(ft, f.total));
    } else {
      const u = (t - q.at) / q.ms;
      if (u < uGone(c)) return vPitch(c, k, q, u);
    }
  }
  if (p && tp < 0 && tp > -WIND_MS) return { ...cupAt(c, armAngle(tp)), cup: true };
  return null;
}

// ── the pixel kit for the view: colours packed as the canvas keeps them, the room's hash and noise, its palettes ──
type RGB3 = readonly [number, number, number];
type Img = { w: number; h: number; d: Uint32Array };
const pk = (c: RGB3) => (0xff000000 | (c[2] << 16) | (c[1] << 8) | c[0]) >>> 0;
const un = (v: number): RGB3 => [v & 255, (v >>> 8) & 255, (v >>> 16) & 255];
/** The night's navy (the room's dusk is this colour over everything, the lamps' pools let through). */
const NIGHT: RGB3 = [6, 10, 34];
/** A colour darkened toward the night by k (0 to 1). */
const dk = (c: RGB3, k: number) => pk(k > 0.004 ? mix(c, NIGHT, Math.min(1, k)) : c);
const dkc = (c: RGB3, k: number): RGB3 => (k > 0.004 ? mix(c, NIGHT, Math.min(1, k)) : c);
const dkv = (v: number, k: number) => (k > 0.004 ? pk(mix(un(v), NIGHT, Math.min(1, k))) : v);
/** scripts/make-clubhouse.py's hsh and noise, so the grain comes out as the room's does. */
function ih(x: number, y: number, s = 0) {
  let h = (Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263) + Math.imul(s | 0, -2048144777)) >>> 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177) >>> 0;
  return (h ^ (h >>> 16)) & 0xffff;
}
function noise(x: number, y: number, size: number, seed: number) {
  const gx = x / size, gy = y / size, x0 = Math.floor(gx), y0 = Math.floor(gy);
  let fx = gx - x0, fy = gy - y0;
  fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
  const v = (i: number, j: number) => ih(x0 + i, y0 + j, seed) / 32767.5 - 1;
  const top = v(0, 0) + (v(1, 0) - v(0, 0)) * fx, bot = v(0, 1) + (v(1, 1) - v(0, 1)) * fx;
  return top + (bot - top) * fy;
}
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const hexes = (...h: string[]) => h.map((x) => rgb(x));
const TURF = hexes('#2e7a3a', '#358a42', '#3c964a', '#48a656', '#5ab866');
const DIRT = hexes('#8a5a36', '#a06a40', '#b47a4a', '#c48c58', '#d4a06a');
const GREENS = hexes('#347a37', '#3f8a3c', '#4f9e47', '#5dae4f', '#74c45e');
const SKY = hexes('#6eaee0', '#86bfe8', '#a2d0ef', '#bfdff4');
const MESH_A = rgb('#a8aeb6'), MESH_B = rgb('#7a8088');
const STEEL = new Mat('#8a9098', { hi: '#d0d4da', lo: '#4a4e58' });
const CREAM = new Mat('#f4f2ea', { hi: '#ffffff', lo: '#b8b4a8' });
const RED = new Mat('#c8282c', { hi: '#f05a4a', lo: '#7a1414' });
const PLATE = new Mat('#f6f4ec', { hi: '#ffffff', lo: '#d8ccb4' });
const WOOD = new Mat('#c89a5a', { hi: '#ecc890', lo: '#8a6234' });
const GLOVE = new Mat('#2c2e38', { hi: '#5a5e6c', lo: '#16181e' });
const LAMP = new Mat('#3a3d46', { hi: '#6a6e78', lo: '#1a1c22' });
/** The lawn the whole house stands on: which of GREENS each dot of a 32 x 32 tile is (make-clubhouse.py's grass_tile). */
const GRASS = (() => {
  const t = Array.from({ length: 32 }, () => new Array<number>(32).fill(2));
  for (let y = 0; y < 32; y++) for (let x = 0; x < 32; x += 2) {
    const h = ih(x / 2, y, 11) % 100;
    if (h < 13) t[y][x] = t[y][(x + 1) % 32] = 3; else if (h < 21) t[y][x + (h & 1)] = 1;
  }
  for (let k = 0; k < 13; k++) { const x = ih(k, 3, 5) % 32, y = ih(k, 7, 5) % 32; t[y][x] = 4; t[y][(x + 2) % 32] = 4; t[(y + 1) % 32][(x + 1) % 32] = 4; t[(y + 2) % 32][(x + 1) % 32] = 0; }
  for (let k = 0; k < 9; k++) { const x = ih(k, 13, 6) % 32, y = ih(k, 17, 6) % 32; t[y][x] = 4; t[(y + 1) % 32][x] = 3; }
  return t;
})();
/** The cages' 3 x 5 letters (scripts/basement/_cages_art.py's TINY), for the HOME RUN boards. */
const TINY: Record<string, string> = { H: '101 101 111 101 101', O: '010 101 101 101 010', M: '101 111 111 101 101', E: '111 100 110 100 111', R: '110 101 110 101 101', U: '101 101 101 101 111', N: '110 101 101 101 101', ' ': '000 000 000 000 000' };

/** A frame of the view: its dots, its size. */
type Px = { d: Uint32Array; w: number; h: number };
const put = (b: Px, x: number, y: number, v: number) => { if (x >= 0 && y >= 0 && x < b.w && y < b.h) b.d[y * b.w + x] = v; };
const get = (b: Px, x: number, y: number) => (x >= 0 && y >= 0 && x < b.w && y < b.h ? b.d[y * b.w + x] : 0);
/** A picture's dots over the frame (its empty dots left alone), darkened by k. */
function blit(b: Px, im: Img, x0: number, y0: number, k: number, scale = 1) {
  x0 = Math.round(x0); y0 = Math.round(y0);
  for (let y = 0; y < im.h * scale; y++) {
    const ty = y0 + y;
    if (ty < 0 || ty >= b.h) continue;
    for (let x = 0; x < im.w * scale; x++) {
      const tx = x0 + x;
      if (tx < 0 || tx >= b.w) continue;
      const v = im.d[Math.floor(y / scale) * im.w + Math.floor(x / scale)];
      if (v) b.d[ty * b.w + tx] = dkv(v, k);
    }
  }
}
/** A part of a piece, as the room draws one: the dots for which `inside` is true, in a material, the lit tone on its
 *  `hi` edges and the shaded one on its `lo` edges, then (ink) a dark dot round it, tinted by what it borders. */
function part(b: Px, x0: number, y0: number, x1: number, y1: number, inside: (x: number, y: number) => boolean, m: Mat, hi: string, lo: string, k: number, ink = true) {
  x0 = Math.floor(x0) - 1; y0 = Math.floor(y0) - 1; x1 = Math.ceil(x1) + 1; y1 = Math.ceil(y1) + 1;
  const bw = x1 - x0 + 1, bh = y1 - y0 + 1, mask = new Uint8Array(bw * bh);
  for (let y = y0 + 1; y < y1; y++) for (let x = x0 + 1; x < x1; x++) if (inside(x, y)) mask[(y - y0) * bw + (x - x0)] = 1;
  const at = (x: number, y: number) => x > x0 && y > y0 && x < x1 && y < y1 && mask[(y - y0) * bw + (x - x0)] === 1;
  const ink_ = dk(mix(m.base, INK, 0.72), k), lo_ = dk(m.lo, k), hi_ = dk(m.hi, k), base_ = dk(m.base, k);
  for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
    if (at(x, y)) {
      const v = (lo.includes('r') && !at(x + 1, y)) || (lo.includes('b') && !at(x, y + 1)) ? lo_ : (hi.includes('t') && !at(x, y - 1)) || (hi.includes('l') && !at(x - 1, y)) ? hi_ : base_;
      put(b, x, y, v);
    } else if (ink && (at(x, y + 1) || at(x + 1, y) || at(x - 1, y) || at(x, y - 1))) put(b, x, y, ink_);
  }
}
/** Is (x, y) inside the polygon? */
function inPoly(pts: { x: number; y: number }[], x: number, y: number) {
  let inn = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const a = pts[i], c = pts[j];
    if ((a.y > y) !== (c.y > y) && x < ((c.x - a.x) * (y - a.y)) / (c.y - a.y) + a.x) inn = !inn;
  }
  return inn;
}
/** A projected quad (or any polygon) as a part. */
function polyPart(b: Px, pts: { x: number; y: number }[], m: Mat, hi: string, lo: string, k: number, ink = true) {
  const xs = pts.map((p) => p.x), ys = pts.map((p) => p.y);
  const x0 = Math.max(-2, Math.min(...xs)), x1 = Math.min(b.w + 1, Math.max(...xs)), y0 = Math.max(-2, Math.min(...ys)), y1 = Math.min(b.h + 1, Math.max(...ys));
  if (x1 < x0 || y1 < y0) return;
  part(b, x0, y0, x1, y1, (x, y) => inPoly(pts, x + 0.5, y + 0.5), m, hi, lo, k, ink);
}
/** A soft shade on the ground, as the room puts under things: an ellipse, solid in the middle, every other dot at its rim. */
function shadow(b: Px, cx: number, cy: number, rx: number, ry: number, amt: number, seed: number) {
  for (let y = Math.floor(cy - ry); y <= Math.ceil(cy + ry); y++) for (let x = Math.floor(cx - rx); x <= Math.ceil(cx + rx); x++) {
    const d = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 + noise(x, y, 9, seed) * 0.25;
    if (d <= 1 && (d < 0.74 || (x + y) % 2 === 0)) { const v = get(b, x, y); if (v) put(b, x, y, pk(mix(un(v), [14, 26, 30], amt))); }
  }
}
/** A dot of 1 to 4 in a line from a to b (1 dot thick), each dot through `paint`. */
function line(a: { x: number; y: number }, c: { x: number; y: number }, paint: (x: number, y: number) => void) {
  let x = Math.floor(a.x), y = Math.floor(a.y);
  const x1 = Math.floor(c.x), y1 = Math.floor(c.y), dx = Math.abs(x1 - x), dy = -Math.abs(y1 - y), sx = x < x1 ? 1 : -1, sy = y < y1 ? 1 : -1;
  let e = dx + dy, n = 0;
  for (;;) {
    paint(x, y);
    if ((x === x1 && y === y1) || ++n > 2000) break;
    const e2 = 2 * e;
    if (e2 >= dy) { e += dy; x += sx; }
    if (e2 <= dx) { e += dx; y += sy; }
  }
}

// ── the pictures the view uses: the cages' own pieces (drawn by scripts/basement/_cages_art.py, packed here), the
// machine's arm (the room's own sheet), and the batter (their own sheet, from behind) ──
const PIECES: Record<string, number[]> = { machine: [0, 0, 32, 36], screen: [33, 0, 30, 23], bucket: [64, 0, 15, 16], bucket2: [80, 0, 15, 16], rake: [96, 0, 11, 32], pine1: [108, 0, 32, 61], pine2: [0, 62, 32, 61] };
/** Where the arm's hub is on the machine (its picture has a dot of outline all round). */
const PIVOT = [22, 10];
const PIECE_SHEET = 'data:image/png;base64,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';
const pics: Record<string, Img> = {};
const armPics: Img[] = [];
let picsAsked = false, picsReady = 0;
function grab(im: CanvasImageSource, sx: number, sy: number, sw: number, sh: number, dw: number, dh: number): Img {
  const cv = document.createElement('canvas');
  cv.width = dw; cv.height = dh;
  const g = cv.getContext('2d', { willReadFrequently: true })!;
  g.imageSmoothingEnabled = false;
  g.drawImage(im, sx, sy, sw, sh, 0, 0, dw, dh);
  const a = g.getImageData(0, 0, dw, dh).data, d = new Uint32Array(dw * dh);
  for (let i = 0; i < d.length; i++) d[i] = a[i * 4 + 3] > 127 ? pk([a[i * 4], a[i * 4 + 1], a[i * 4 + 2]]) : 0;
  return { w: dw, h: dh, d };
}
function askPics() {
  if (picsAsked) return;
  picsAsked = true;
  const a = new Image();
  a.onload = () => { for (const [key, [x, y, w, h]] of Object.entries(PIECES)) pics[key] = grab(a, x, y, w, h, w, h); picsReady |= 1; };
  a.src = PIECE_SHEET;
  const b = new Image();
  b.onload = () => { const z = b.width / (ARM_CELL * ARM_N); for (let f = 0; f < ARM_N; f++) armPics[f] = grab(b, f * ARM_CELL * z, 0, ARM_CELL * z, ARM_CELL * z, ARM_CELL, ARM_CELL); picsReady |= 2; };
  b.src = '/basement/cages/arm.png';
}
/** Somebody side on with no arms (their sheet's aim_side row, frame 1: the app draws the arms to fit what they hold),
 *  turned to face right (the plate), as their own sheet has them: 48 across, 48 + SPRITE_UP down, at the room's size of
 *  dot. Null until it has loaded. */
const sides = new Map<string, Img | null>();
function sideOf(url: string): Img | null {
  if (!sides.has(url)) {
    sides.set(url, null);
    const im = new Image();
    im.onload = () => {
      const z = im.width / (48 * 8), row = rowIndex('aim_side'), fh = 48 + SPRITE_UP;
      try {
        const g = grab(im, 48 * z, row * fh * z, 48 * z, fh * z, 48, fh), d = new Uint32Array(g.d.length);
        for (let y = 0; y < g.h; y++) for (let x = 0; x < g.w; x++) d[y * g.w + x] = g.d[y * g.w + (g.w - 1 - x)];
        sides.set(url, { w: g.w, h: g.h, d });
      } catch { /* (a sheet that will not draw: no batter) */ }
      if (sides.size > 12) sides.delete(sides.keys().next().value as string);
    };
    im.src = url;
  }
  return sides.get(url) ?? null;
}

/** The arm's tip, from its hub, as the room's arm sheet draws it at angle a (turns). */
const tipOff = (a: number) => { const r = a * Math.PI * 2; return { x: 1.5 * Math.cos(r) + 0.88 * Math.sin(r), y: 7.15 * Math.cos(r) - 13 * Math.sin(r) }; };

/** How lit the ground is at night (0 to 1) at a point of the room: the pools of the lamps hung in the cages. */
function lightAt(rx: number, ry: number) {
  if (rx < CX0 || rx > CX1 || ry < BACK_Y - 4 || ry > NEAR_Y) return 0;
  const cx = CX0 + CW / 2 + CW * Math.min(CG.length - 1, Math.floor((rx - CX0) / CW));
  const pool = (x: number, y: number, a: number, b: number) => Math.max(0, 1 - ((rx - x) / a) ** 2 - ((ry - y) / b) ** 2);
  return Math.min(1, 0.25 + Math.max(pool(cx, 128, 39, 74), pool(cx, PLATE_Y - 6, 32, 28), pool(cx, 97, 30, 30) * 0.9));
}

// ── what does not move, drawn once for each size, cage and light: everything behind the arm, and what is in front ──
type Stage = { key: string; back: Uint32Array; front: Uint32Array; hub: { x: number; y: number }; foot: { x: number; z: number };
  sign: number[]; signs: { x0: number; y0: number; x1: number; y1: number }; lamp: number; batLit: number; mLit: number; signLift: number };
let stage: Stage | null = null;

function paintStage(W: number, H: number, k: number, dusk: number): Stage {
  const c = CG[k], P = camera(W, H), F = H / 2 / TAN_HALF, cs = Math.cos(TILT), sn = Math.sin(TILT), night = dusk / 0.84;
  const b: Px = { d: new Uint32Array(W * H), w: W, h: H };
  const nightK = (lit: number) => dusk * (1 - 0.88 * lit);
  // where a dot of the view meets the ground (the room's x and y), or null above the horizon
  const zRow = (sy: number) => { const q = (H / 2 - sy) / F, den = sn - q * cs; return den <= 0.002 ? Infinity : CAM.z + (CAM.h * (cs + q * sn)) / den; };
  const dRow = (z: number) => (z - CAM.z) * cs + CAM.h * sn;
  // the arm's hub on screen: put so that the room's arm, at the moment it lets go, has its cup where the pitch starts
  const R = cupAt(c, REL), pr = P(R.x, R.z, R.h), to = tipOff(REL);
  const hub = { x: Math.round(pr.x - to.x), y: Math.round(pr.y - to.y) };
  const mTop = { x: hub.x - PIVOT[0], y: hub.y - PIVOT[1] };
  const mFootS = { x: mTop.x + 16, y: mTop.y + 35 };
  const zf = zRow(mFootS.y + 0.5), foot = { x: ((mFootS.x + 0.5 - W / 2) / F) * dRow(zf), z: zf };
  const mDx = foot.x - 4, mRy = PLATE_Y - foot.z;                    // (the machine's dirt goes round where its picture stands)

  // the sky, behind the pines (and at night its stars)
  const hz = H / 2 - F * Math.tan(TILT);
  for (let y = 0; y < H; y++) {
    const f = ((y - hz + 26) / 26) * 4;
    for (let x = 0; x < W; x++) {
      const bb = Math.max(0, Math.min(3, Math.floor(f + BAYER[(y & 3) * 4 + (x & 3)] / 16 - 0.5)));
      b.d[y * W + x] = night > 0.35 && ih(x, y, 77) % 53 === 0 ? pk([232, 236, 255]) : dk(SKY[bb], dusk);
    }
  }
  // the ground, dot by dot: the bank behind, the lawn round about, and in the cages the turf, the dirt, the chalk
  for (let y = 0; y < H; y++) {
    const z = zRow(y + 0.5);
    if (!isFinite(z) || z > 900) continue;
    const d = dRow(z), ry = PLATE_Y - z, ryA = PLATE_Y - zRow(y), ryB = PLATE_Y - zRow(y + 1);
    const seam = Math.floor((ryA - BACK_Y) / 34) !== Math.floor((ryB - BACK_Y) / 34);
    for (let x = 0; x < W; x++) {
      const rx = c.cx + ((x + 0.5 - W / 2) / F) * d, xL = c.cx + ((x - W / 2) / F) * d, xR = c.cx + ((x + 1 - W / 2) / F) * d;
      let col: RGB3;
      if (ry < BACK_Y) {
        col = GREENS[GRASS[y & 31][x & 31]];
        if (noise(rx, ry, 18, 200) > 0.25 && ih(x, y, 201) % 3) col = mix(col, [20, 14, 40], 0.12);
        if (ry < BACK_Y - 1 && ry > BACK_Y - 5 && ih(x, y, 202) % 3 === 0) col = mix(col, [20, 14, 40], 0.3);   // (the net's shade at its foot)
      } else if (rx < CX0 || rx >= CX1 || ry > NEAR_Y) {
        col = GREENS[GRASS[y & 31][x & 31]];
      } else {
        const kk = Math.floor((rx - CX0) / CW), x0 = CX0 + kk * CW, cx = x0 + CW / 2;
        const hh = ih(x, y, 100 + kk) % 100;
        let i = hh < 60 ? 2 : hh < 76 ? 1 : hh < 92 ? 3 : hh < 96 ? 0 : 4;
        if (seam) i = Math.max(0, i - 1);                                 // the seams between the rolls of turf
        if (Math.floor((rx - x0) / 10) % 2 && i === 2 && (x + y) % 3 === 0) i = 3;      // the nap, brushed in stripes
        col = TURF[i];
        const db = Math.max(Math.abs(rx - cx) / 34, Math.abs(ry - (PLATE_Y + 2)) / 22) + noise(rx, ry, 6, 110 + kk) * 0.12;
        const dm = Math.hypot((rx - cx - 4 - mDx) / 22, (ry - mRy - 6) / 16) + noise(rx, ry, 5, 120 + kk) * 0.15;
        const dp = Math.abs(rx - cx - 2) / (4.5 + (ry - BACK_Y - 26) * 0.012) + noise(rx, ry, 4, 130 + kk) * 0.3;
        if (db < 1 || dm < 1) {
          let j = ih(x, y, 140 + kk) % 5 ? 2 : ih(x, y, 141) % 2 ? 1 : 3;
          if (db < 1 && Math.abs(rx - (cx - 17)) < 7 && Math.abs(ry - 202) < 5) j = (x + y) % 3 ? 1 : 0;     // the holes dug by back feet
          col = DIRT[j];
          if ((db > 0.9 && db < 1) || (dm > 0.9 && dm < 1)) col = mix(col, TURF[1], 0.5);                     // the turf's ragged edge
        } else if (dp < 1 && ry > mRy + 22 && ry < PLATE_Y - 18 && ih(x, y, 150) % 3) col = mix(col, rgb('#8a9a5a'), 0.45);   // worn where the balls skip
        // the batter's boxes in chalk: one dot thick however near, faded and scuffed
        for (const bx0 of [cx - 26, cx + 8]) {
          const inX = rx > bx0 - 0.5 && rx < bx0 + 19.5, inY = ry > PLATE_Y - 10.5 && ry < PLATE_Y + 11.5;
          const onX = (xL <= bx0 + 0.5 && bx0 + 0.5 < xR) || (xL <= bx0 + 18.5 && bx0 + 18.5 < xR);
          const onY = (ryA <= PLATE_Y - 9.5 && PLATE_Y - 9.5 < ryB) || (ryA <= PLATE_Y + 10.5 && PLATE_Y + 10.5 < ryB);
          if (((onX && inY) || (onY && inX)) && ih(x, y, 170 + kk) % 5) col = mix(rgb('#f2efe6'), col, 0.25 + 0.3 * (ih(x, y, 171) % 2));
        }
      }
      const lit = lightAt(rx, ry), q = Math.min(1, Math.floor(lit * 3 + BAYER[(y & 3) * 4 + (x & 3)] / 16) / 3);
      b.d[y * W + x] = dk(col, nightK(q));
    }
  }
  const kAt = (x: number, z: number) => nightK(lightAt(c.cx + x, PLATE_Y - z));
  // the plate: a white pentagon, its point toward me
  const plate = [[-4.5, 3.5], [4.5, 3.5], [4.5, -0.5], [0, -4.5], [-4.5, -0.5]].map(([x, z]) => P(x, z, 0));
  polyPart(b, plate, PLATE, 'tl', 'rb', kAt(0, 0));
  // balls gathered along the foot of the nets, and strays
  const stray = (x: number, z: number, j: number) => {
    const q = P(x, z, 0), kq = kAt(x, z), X = Math.round(q.x), Y = Math.round(q.y);
    put(b, X, Y, dk([244, 242, 234], kq)); put(b, X + 1, Y, dk(j % 3 ? [216, 212, 202] : [216, 40, 46], kq));
    put(b, X, Y + 1, dk([184, 180, 170], kq)); put(b, X + 1, Y + 1, dk([58, 106, 58], kq));
  };
  for (let n = 0; n < CG.length; n++) {
    const x0 = CX0 + n * CW - c.cx;
    for (let j = 0; j < 9; j++) { stray(x0 + 2 + (ih(j, 1, 180 + n) % 5), PLATE_Y - (BACK_Y + 4) - (ih(j, 2, 180 + n) % 6), j); stray(x0 + CW - 4 - (ih(j, 3, 180 + n) % 5), PLATE_Y - (BACK_Y + 4) - (ih(j, 4, 180 + n) % 6), j); }
    for (let j = 0; j < 10; j++) for (const sx of [x0 + 2, x0 + CW - 4]) if (ih(j, sx, 191) % 3 === 0) stray(sx, PLATE_Y - (BACK_Y + 20 + (ih(j, sx, 190) % 130)), j);
  }

  // the pines behind (where the room has them), the furthest first
  const PINES = [[118, 40, 1], [170, 30, 2], [222, 42, 1], [282, 34, 1], [330, 44, 2], [384, 32, 1], [420, 44, 1], [452, 22, 2], [512, 16, 1], [488, 10, 2], [66, 36, 2], [22, 28, 1], [-24, 38, 2], [560, 34, 1]];
  if (picsReady & 1) for (const [tx, ty, v] of [...PINES].sort((p, q) => p[1] - q[1])) {
    const q = P(tx - c.cx, PLATE_Y - ty, 0), im = pics[`pine${v}`];
    shadow(b, q.x + 3, q.y + 0.5, im.w * 0.35, 1.6, 0.3, 210 + tx);
    blit(b, im, q.x - im.w / 2, q.y - im.h + 2, dusk);
  }

  // the back nets across all the cages: chain link over the pines, its rails, its posts; the HOME RUN boards on them
  const far = PLATE_Y - BACK_Y, nt = P(0, far, NET_H).y, nf = P(0, far, 0).y;
  const xa = P(CX0 - c.cx, far, 0).x, xb = P(CX1 - c.cx, far, 0).x;
  for (let y = Math.max(0, Math.ceil(nt)); y < Math.min(H, nf); y++) for (let x = Math.max(0, Math.floor(xa)); x < Math.min(W, xb); x++) {
    if ((((x + y) % 4 === 0) || ((x - y + 4000) % 4 === 0)) && ih(x, y, 300) % 7) { const v = b.d[y * W + x]; b.d[y * W + x] = pk(mix(un(v), dkc((x + y) % 8 < 4 ? MESH_A : MESH_B, dusk * 0.9), 0.55)); }
  }
  const backK = dusk * 0.92;
  for (const [h0, h1] of [[NET_H - 1.6, NET_H], [0, 1.6]]) {
    const y0 = P(0, far, h1).y, y1 = P(0, far, h0).y;
    part(b, xa, y0, xb, y1, (x, y) => x >= xa && x < xb && y + 0.5 >= y0 && y + 0.5 < Math.max(y0 + 1, y1), STEEL, 't', 'b', backK);
  }
  for (let n = 0; n <= CG.length; n++) {
    const X = CX0 + n * CW - c.cx;
    polyPart(b, [P(X - 1.5, far, 0), P(X + 1.5, far, 0), P(X + 1.5, far, NET_H), P(X - 1.5, far, NET_H)], STEEL, 'l', 'r', backK);
  }
  let signs = { x0: 0, y0: 0, x1: 0, y1: 0 }, signLift = 0;
  CG.forEach((cg, n) => {
    const sx0 = cg.sign[0] - c.cx, sx1 = sx0 + cg.sign[2], h1 = BACK_Y - cg.sign[1], h0 = h1 - cg.sign[3];
    const A = P(sx0, far - 0.5, h1), B = P(sx1, far - 0.5, h0);
    const lift = Math.max(0, Math.round(B.y) - 1 - (hub.y - PIVOT[1] - 2));
    if (n === k) signLift = lift;
    const x0 = Math.round(A.x), y0 = Math.round(A.y) - lift, x1 = Math.round(B.x) - 1, y1 = Math.round(B.y) - 1 - lift;
    if (x1 < -2 || x0 > W + 2) return;
    if (n === k) signs = { x0, y0, x1, y1 };
    for (const hx of [x0 + 3, x1 - 3]) for (let y = y0 - 3; y < y0; y++) put(b, hx, y, dk([42, 42, 48], backK));      // the ties it hangs by
    part(b, x0, y0, x1, y1, (x, y) => x >= x0 && x <= x1 && y >= y0 && y <= y1, CREAM, 'tl', 'rb', backK);
    part(b, x0 + 1, y0 + 1, x1 - 1, y1 - 1, (x, y) => x > x0 && x < x1 && y > y0 && y < y1, RED, 'tl', 'rb', backK, false);
    const text = x1 - x0 >= 35 ? 'HOME RUN' : x1 - x0 >= 16 ? 'HR' : '';
    const tw = text.length * 4 - 1, tx = Math.round((x0 + x1 + 1) / 2 - tw / 2), ty = Math.round((y0 + y1 + 1) / 2 - 2.5);
    [...text].forEach((ch, i) => TINY[ch].split(' ').forEach((row, ry) => [...row].forEach((bit, rx) => {
      if (bit !== '1') return;
      put(b, tx + i * 4 + rx + 1, ty + ry + 1, dk([90, 12, 12], backK));
      put(b, tx + i * 4 + rx, ty + ry, dk([255, 255, 255], backK));
    })));
  });

  // the pieces in a cage: the machine (its arm at rest, for the cages next door), its buckets, the rake, the L-screen
  const cageHub = (n: number) => { const pn = P(R.x + (n - k) * CW, R.z, R.h); return { x: Math.round(pn.x - to.x), y: Math.round(pn.y - to.y) }; };
  const machineAt = (n: number, into: Px, arm: boolean) => {
    const hb = n === k ? hub : cageHub(n), top = { x: hb.x - PIVOT[0], y: hb.y - PIVOT[1] }, fx = top.x + 16, fy = top.y + 35;
    const zq = zRow(fy + 0.5), xq = ((fx + 0.5 - W / 2) / F) * dRow(zq);
    const kq = kAt(xq, zq);
    shadow(into, fx + 3, fy + 1, 15, 3, 0.35, 310 + n);
    // buckets of balls beside it (and on every other cage a rake against the net), as the room has them
    const at = (dx: number, dz: number, key: string) => {
      const q = P(xq + dx, zq + dz, 0), im = pics[key];
      if (key !== 'rake') shadow(into, q.x + 2, q.y + 1, im.w * 0.45, 2.2, 0.3, 330 + n + dx);
      blit(into, im, q.x - Math.floor(im.w / 2), q.y - im.h + 1, kq);
    };
    const items: [number, number, string][] = [[-30, -2, 'bucket']];
    if (n % 2 === 0) items.push([26, -9, n === 0 ? 'bucket' : 'bucket2']); else items.push([CW / 2 - 6 - (xq - (n - k) * CW), -20, 'rake']);
    for (const [dx, dz, key] of items.filter(([, dz]) => dz >= 0)) at(dx, dz, key);
    blit(into, pics.machine, top.x, top.y, kq);
    if (arm && armPics.length) blit(into, armPics[Math.round(0.9 * ARM_N) % ARM_N], hb.x - ARM_CELL / 2, hb.y - ARM_CELL / 2, kq);
    for (const [dx, dz, key] of items.filter(([, dz]) => dz < 0)) at(dx, dz, key);
    return { x: xq, z: zq, k: kq };
  };
  const screenAt = (n: number, into: Px, m: { x: number; z: number; k: number }) => {
    const q = P(m.x + 1, m.z - 36, 0), im = pics.screen;
    shadow(into, q.x + 3, q.y + 1, 17, 2.5, 0.35, 320 + n);
    blit(into, im, q.x - Math.floor(im.w / 2), q.y - im.h + 1, m.k);
  };
  // the side nets between the cages, from the outside in: chain link, and posts with their feet on the turf
  const walls = Array.from({ length: CG.length + 1 }, (_, n) => CX0 + n * CW - c.cx).sort((p, q) => Math.abs(q) - Math.abs(p));
  const wall = (X: number) => {
    const z0 = CAM.z + 12, z1 = far, kw = dusk * 0.9;
    const mesh = (a: V3, q: V3) => { const A = P(a.x, a.z, a.h), B = P(q.x, q.z, q.h); line(A, B, (x, y) => { if (ih(x, y, 310) % 7 && x >= 0 && y >= 0 && x < W && y < H) { const v = b.d[y * W + x]; b.d[y * W + x] = pk(mix(un(v), dkc((x + y) % 10 < 5 ? MESH_A : MESH_B, kw), 0.5)); } }); };
    for (let s = Math.ceil((z0 + 0) / 5) * 5; s <= z1 + NET_H; s += 5) {                        // z + h = s
      const hl = Math.max(0, s - z1), hh = Math.min(NET_H, s - z0);
      if (hl < hh) mesh({ x: X, z: s - hl, h: hl }, { x: X, z: s - hh, h: hh });
    }
    for (let s = Math.ceil((z0 - NET_H) / 5) * 5; s <= z1; s += 5) {                           // z - h = s
      const hl = Math.max(0, z0 - s), hh = Math.min(NET_H, z1 - s);
      if (hl < hh) mesh({ x: X, z: s + hl, h: hl }, { x: X, z: s + hh, h: hh });
    }
    for (const z of Math.abs(X) > HALF + 1 ? [PLATE_Y - (BACK_Y + 120), PLATE_Y - (BACK_Y + 60)] : [PLATE_Y - (BACK_Y + 60)]) {      // (mine: not the one by me, a beam across the view)
      const kq = kAt(X, z);
      shadow(b, P(X, z, 0).x + 2, P(X, z, 0).y + 1, 3 * P(X, z, 0).s, 1.2 * P(X, z, 0).s, 0.3, 340 + z);
      polyPart(b, [P(X - 1.5, z, 0), P(X + 1.5, z, 0), P(X + 1.5, z, NET_H), P(X - 1.5, z, NET_H)], STEEL, 'l', 'r', kq);
    }
  };
  let own = { x: 0, z: 0, k: 0 };
  if (picsReady & 1) {
    for (const X of walls.filter((X) => Math.abs(X) > HALF + 1)) wall(X);
    for (const n of [k - 1, k + 1].filter((n) => n >= 0 && n < CG.length)) { const m = machineAt(n, b, true); screenAt(n, b, m); }
    for (const X of walls.filter((X) => Math.abs(X) <= HALF + 1)) wall(X);
    own = machineAt(k, b, false);
  }
  // in front of the arm: my cage's L-screen, and the lamp hung under the roof (lit at night)
  const fr: Px = { d: new Uint32Array(W * H), w: W, h: H };
  if (picsReady & 1) screenAt(k, fr, own);
  const lz = 72, lq = P(0, lz, NET_H - 3.5), lx = Math.round(lq.x), ly = Math.round(lq.y);
  if (ly + 2 < signs.y0 || lx + 7 < signs.x0 || lx - 7 > signs.x1) {
    for (let y = ly - 9; y < ly - 4; y++) put(fr, lx - 1, y, dk([58, 61, 70], dusk));
    part(fr, lx - 6, ly - 4, lx + 5, ly, (x, y) => (y === ly - 4 ? x >= lx - 4 && x <= lx + 3 : x >= lx - 6 && x <= lx + 5) && y >= ly - 4 && y <= ly, LAMP, 't', 'b', dusk * 0.7);
    for (let x = lx - 5; x <= lx + 4; x++) put(fr, x, ly + 1, night > 0.25 ? pk([255, 246, 216]) : dk([255, 246, 216], dusk));
    if (night > 0.25) for (let y = ly; y <= ly + 4; y++) for (let x = lx - 8; x <= lx + 7; x++) if (!get(fr, x, y) && (x + y) % 2 === 0 && Math.abs(x - lx + 0.5) / 8 + (y - ly) / 4.5 < 1) { const v = get(b, x, y); if (v) put(fr, x, y, pk(mix(un(v), [255, 236, 190], 0.45 * night))); }
  }
  return { key: '', back: b.d, front: fr.d, hub, foot, sign: [signs.x0, signs.y0, signs.x1, signs.y1], signs, lamp: ly, batLit: nightK(0.9), mLit: own.k, signLift };
}

// ── the batter, side on, as the app draws people (their own sheet's armless side row, at twice the room's dot), with
// the arms and the bat drawn to fit by the same code as a Nerf gun is held (draw/avatar.ts aimArms, by
// way of nerf.tsx aimLayers) ──
const SCALE = 2;
const CXF = 24, FEETF = 44;
/** The sweet spot, this many dots back along the bat from its end. */
const SWEET = 4;
/** An ImageData (aimLayers': AIM_PAD wider each side than a frame, with SPRITE_UP of headroom) over the frame at SCALE,
 *  darkened by k, its frame's top-left at (x0, y0). */
function blitLayer(b: Px, im: ImageData, x0: number, y0: number, k: number) {
  const a = im.data;
  for (let y = 0; y < im.height; y++) for (let x = 0; x < im.width; x++) {
    const i = (y * im.width + x) * 4;
    if (a[i + 3] < 128) continue;
    const v = dk([a[i], a[i + 1], a[i + 2]], k);
    const tx = x0 + (x - AIM_PAD) * SCALE, ty = y0 + (y - SPRITE_UP) * SCALE;
    for (let j = 0; j < SCALE; j++) for (let q = 0; q < SCALE; q++) put(b, tx + q, ty + j, v);
  }
}
/** Draw me at bat into the frame, side on (facing the plate, as I stand in the room): where the bat meets a pitch at the
 *  hit is `C` (on the picture). */
function drawBatter(b: Px, C: { x: number; y: number }, ts: number | null, k: number) {
  const u = useStore.getState().users[myId()];
  if (!u) return;
  const body = sideOf(sheetOf(u));
  if (!body) return;
  let lay: ReturnType<typeof aimLayers>, hit: [number, number];
  try { lay = batLayers(u, batAng(ts)); hit = aimLayers(u, 'side', false, 0, BAT_STYLE, true).muzzle; } catch { return; }
  // the frame is put so that at the hit (the bat level, pointing across the plate) its sweet spot is on the ball
  const O = { x: Math.round(C.x - SCALE * (hit[0] - SWEET)), y: Math.round(C.y - SCALE * hit[1]) };
  shadow(b, O.x + CXF * SCALE + 2, O.y + FEETF * SCALE + 1, 13, 2.6, 0.35, 77);
  blitLayer(b, lay.behind, O.x, O.y, k);
  blit(b, body, O.x, O.y - SPRITE_UP * SCALE, k, SCALE);
  blitLayer(b, lay.front, O.x, O.y, k);
}

/** The ball, as a dot picture: round, lit from the top left, its seams once it is big enough, a dark rim. */
function ballPx(b: Px, cx: number, cy: number, r: number, k: number) {
  r = Math.max(1.05, r);
  const R = Math.ceil(r + 1.5), x0 = Math.floor(cx), y0 = Math.floor(cy);
  const ink = dk([40, 36, 52], k * 0.6), base = dk([244, 242, 234], k * 0.6), hi = dk([255, 255, 255], k * 0.6), lo = dk([189, 184, 172], k * 0.6), seam = dk([200, 40, 44], k * 0.6);
  for (let y = y0 - R; y <= y0 + R; y++) for (let x = x0 - R; x <= x0 + R; x++) {
    const dx = x + 0.5 - cx, dy = y + 0.5 - cy, dd = Math.hypot(dx, dy);
    if (dd <= r) {
      let v = dx + dy > r * 0.55 ? lo : dx + dy < -r * 0.6 ? hi : base;
      if (r >= 2.6 && Math.abs(dd - r * 0.68) < 0.5 && Math.abs(dx - dy) > r * 0.7) v = seam;
      put(b, x, y, v);
    } else if (dd <= r + 1) put(b, x, y, ink);
  }
}

/** Draw the view: the still parts, then the arm, the ball (its shadow, its trail), me with the bat, the sign lighting
 *  up, a net rippling, the two marks, and where the ball was when I clicked. */
const FRAME: { img: ImageData | null; cv: HTMLCanvasElement | null } = { img: null, cv: null };
function drawView(g: CanvasRenderingContext2D, W: number, H: number, s: number, k: number, r: Round | null, t: number, dusk: number) {
  askPics();
  const c = CG[k], P = camera(W, H);
  const key = `${W}x${H}:${k}:${Math.round(dusk * 40)}:${picsReady}`;
  if (!stage || stage.key !== key) { stage = paintStage(W, H, k, dusk); stage.key = key; }
  const st_ = stage;
  if (!FRAME.img || FRAME.img.width !== W || FRAME.img.height !== H) {
    FRAME.img = new ImageData(W, H);
    FRAME.cv = document.createElement('canvas'); FRAME.cv.width = W; FRAME.cv.height = H;
  }
  const d = new Uint32Array(FRAME.img.data.buffer), b: Px = { d, w: W, h: H };
  d.set(st_.back);
  // the arm: winding for the pitch coming, else the one just thrown
  const n = r ? current(r) : -1, p = r ? (n >= 0 ? r.p[n] : r.p[PITCHES - 1]) : null;
  const a = p && r && !r.end ? armAngle(t - p.at) : -0.1 + 0.01 * Math.sin(t / 300);
  if (armPics.length) blit(b, armPics[Math.round((((a % 1) + 1) % 1) * ARM_N) % ARM_N], st_.hub.x - ARM_CELL / 2, st_.hub.y - ARM_CELL / 2, st_.mLit);
  const ball = r ? ballIn(k, r, t) : null;
  if (ball?.cup) { const tt = tipOff(a); ballPx(b, st_.hub.x + tt.x + 0.5, st_.hub.y + tt.y + 0.5, 1.6, st_.mLit); }
  for (let i = 0; i < d.length; i++) { const v = st_.front[i]; if (v) d[i] = v; }

  // the last pitch that is over, and its flight (for the sign, the nets)
  let qi = -1;
  if (r) for (let i = r.p.length - 1; i >= 0; i--) if (r.p[i].out) { qi = i; break; }
  const q = r && qi >= 0 ? r.p[qi] : null;
  const fl = r && q && !(q.out === 'whiff' || q.out === 'take') ? flightOf(c, k, q, `${r.id}:${qi}`) : null, ft = fl ? t - fl.t0 : -1;
  // the HOME RUN board alight: flashing, bulbs chasing round it, sparks off it
  if (fl && fl.sign >= 0 && ft >= fl.sign && ft < fl.sign + 1600) {
    const e = ft - fl.sign, [x0, y0, x1, y1] = st_.sign, on = Math.floor(e / 90) % 2 === 0 && e < 1300;
    if (on) for (let y = y0 + 1; y < y1; y++) for (let x = x0 + 1; x < x1; x++) { const v = get(b, x, y); if (v) put(b, x, y, pk(mix(un(v), [255, 232, 140], 0.45))); }
    const per: number[][] = [];
    for (let x = x0 - 1; x <= x1 + 1; x++) per.push([x, y0 - 2]);
    for (let y = y0 - 1; y <= y1 + 1; y++) per.push([x1 + 2, y]);
    for (let x = x1 + 1; x >= x0 - 1; x--) per.push([x, y1 + 2]);
    for (let y = y1 + 1; y >= y0 - 1; y--) per.push([x0 - 2, y]);
    const sh = Math.floor(e / 45);
    per.forEach(([x, y], i) => { if ((i + sh) % 3 === 0) put(b, x, y, pk((i + sh) % 9 === 0 ? [255, 140, 70] : [255, 240, 170])); });
    for (let i = 0; i < 18; i++) {
      const ang = (ih(i, 7, 9) / 65536) * Math.PI * 2, sp = (0.4 + (ih(i, 3, 9) / 65536) * 0.6) * (x1 - x0) * 0.7 * Math.min(1, e / 600);
      const sx = Math.round((x0 + x1) / 2 + Math.cos(ang) * sp), sy = Math.round((y0 + y1) / 2 + Math.sin(ang) * sp * 0.6 + (e / 1000) ** 2 * 30);
      if (e < 1100 && (i + Math.floor(e / 60)) % 4) put(b, sx, sy, pk(i % 3 ? [255, 216, 96] : [255, 250, 220]));
    }
  }
  // a net rippling where the ball hit it
  if (fl && fl.net && ft >= fl.net.t && ft < fl.net.t + 700) {
    const e = (ft - fl.net.t) / 700, far = c.plate[1] - GEO.back;
    const hx = fl.net.x - c.cx, hz = c.plate[1] - fl.net.y, hh = Math.max(4, flightAt(fl, fl.net.t).h);
    const side = Math.abs(Math.abs(hx) - HALF) < 6 && hz < far - 3;
    for (const rr of [e * 9, e * 9 - 3]) {
      if (rr <= 0) continue;
      for (let i = 0; i < 40; i++) {
        const an = (i / 40) * Math.PI * 2;
        const pt = side ? P(Math.sign(hx) * HALF, hz + Math.cos(an) * rr, hh + Math.sin(an) * rr) : P(hx + Math.cos(an) * rr, far, hh + Math.sin(an) * rr);
        const X = Math.floor(pt.x), Y = Math.floor(pt.y);
        if (ih(X, Y, Math.floor(e * 8)) % 100 < 100 * (1 - e)) { const v = get(b, X, Y); if (v) put(b, X, Y, pk(mix(un(v), [236, 240, 246], 0.75))); }
      }
    }
  }

  // me with the bat, and the ball before or after (whichever is nearer me is drawn last)
  const ss = r ? swingStart(r) : null;
  const pc = p ?? { at: 0, ms: CAGES[k].ms, hi: 0, wob: 0 };
  const cb = vPitch(c, k, { ...pc, hi: 0, wob: 0, ms: CAGES[k].ms }, 1), C = P(cb.x, cb.z, cb.h);
  const drawBall = () => {
    if (!ball || ball.cup || !r) return;
    const bq = P(ball.x, ball.z, ball.h);
    if (bq.d < 7) return;
    // a home run goes up to the board where the picture has it (raised clear of the machine), and drops from there
    if (fl && fl.sign >= 0 && ft >= 0 && st_.signLift) bq.y -= st_.signLift * (ft < fl.sign ? (ft / fl.sign) ** 2 : Math.max(0, 1 - (ft - fl.sign) / 500));
    const kb = st_.batLit * Math.min(1, 0.6 + Math.max(0, ball.z) / 300);
    // its shadow on the turf, darker and tighter the lower it is
    if (ball.z > NEAR_Z && ball.z < c.plate[1] - GEO.back && Math.abs(ball.x) < HALF) {
      const sh = P(ball.x, ball.z, 0), rr = Math.max(1, BALL_R * sh.s * (1 + Math.max(0, ball.h) / 40));
      shadow(b, sh.x, sh.y, rr + 0.5, Math.max(0.8, rr * 0.45), Math.max(0.15, 0.5 - Math.max(0, ball.h) / 80), 7);
    }
    const rr = Math.max(1.5, BALL_R * bq.s);
    // a little trail behind it at speed: every other dot, fainter further back
    for (let i = 3; i >= 1; i--) {
      const pb = ballIn(k, r, t - i * 12);
      if (!pb || pb.cup) continue;
      const qb = P(pb.x, pb.z, pb.h);
      if (qb.d < 7 || Math.hypot(qb.x - bq.x, qb.y - bq.y) < rr) continue;
      const tr = Math.max(0.8, rr * (1 - i * 0.2));
      for (let y = Math.floor(qb.y - tr); y <= qb.y + tr; y++) for (let x = Math.floor(qb.x - tr); x <= qb.x + tr; x++)
        if (Math.hypot(x + 0.5 - qb.x, y + 0.5 - qb.y) <= tr && (x + y + i) % (i + 1) === 0) { const v = get(b, x, y); if (v) put(b, x, y, pk(mix(un(v), [250, 248, 240], 0.6 - i * 0.12))); }
    }
    ballPx(b, bq.x, bq.y, rr, kb);
  };
  const drawMe = () => drawBatter(b, C, ss == null ? null : t - ss, st_.batLit);
  if (ball && !ball.cup && ball.z < -2) { drawMe(); drawBall(); } else { drawBall(); drawMe(); }

  // the two marks: the ball between them, dead centre, is a swing bang on
  const zc = cupAt(c, REL).z * (BAT_MS / (p?.ms ?? CAGES[k].ms)), cq = P(0, zc, onAxis(zc));
  const br = Math.max(1.5, BALL_R * cq.s), gap = Math.ceil(br) + 2, len = Math.round(W * 0.07), tk = Math.ceil(br) + 1;
  const cx = W / 2, cy = H / 2;
  const cream = pk([253, 246, 216]), ink = pk([18, 16, 30]);
  for (const dir of [-1, 1]) {
    const xs = dir < 0 ? [cx - gap - len, cx - gap - 1] : [cx + gap, cx + gap + len - 1];
    const tx = dir < 0 ? [cx - gap - 2, cx - gap - 1] : [cx + gap, cx + gap + 1];
    const inMark = (x: number, y: number) => (x >= xs[0] && x <= xs[1] && y >= cy - 1 && y <= cy) || (x >= tx[0] && x <= tx[1] && y >= cy - tk && y <= cy + tk - 1);
    for (let y = cy - tk - 1; y <= cy + tk; y++) for (let x = xs[0] - 1; x <= xs[1] + 1; x++) {
      if (inMark(x, y)) put(b, x, y, cream);
      else if (inMark(x + 1, y) || inMark(x - 1, y) || inMark(x, y + 1) || inMark(x, y - 1)) put(b, x, y, ink);
    }
  }
  // where the ball was when I clicked: a ring, gold if bang on, against the marks
  if (r && mine && mine.rid === r.id && t - mine.t < 1600 && r.p[mine.k]) {
    const pp = r.p[mine.k], e = mine.t + BAT_MS - pp.at - pp.ms, age = (t - mine.t) / 1600;
    const gb = vPitch(c, k, pp, (mine.t - pp.at) / pp.ms), gq = P(gb.x, gb.z, gb.h);
    const a2 = Math.abs(e) / CAGES[k].win, col: RGB3 = a2 <= 17 ? [255, 214, 74] : a2 <= 52 ? [138, 255, 160] : [255, 140, 120];
    const rr = Math.max(1.5, BALL_R * gq.s) * 1.25 + 1.5;
    for (let y = Math.floor(gq.y - rr - 2); y <= gq.y + rr + 2; y++) for (let x = Math.floor(gq.x - rr - 2); x <= gq.x + rr + 2; x++) {
      const dd = Math.hypot(x + 0.5 - gq.x, y + 0.5 - gq.y);
      if (age > 0.6 && (x + y) % 2) continue;                          // (fading: every other dot)
      if (Math.abs(dd - rr) < 0.55) put(b, x, y, pk(col));
      else if (Math.abs(dd - rr - 1) < 0.5) put(b, x, y, ink);
    }
  }
  const fc = FRAME.cv!.getContext('2d')!;
  fc.putImageData(FRAME.img, 0, 0);
  g.imageSmoothingEnabled = false;
  g.drawImage(FRAME.cv!, 0, 0, W * s, H * s);
}

// ── the page ──
export function Room({ layout, mini, seated }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Cages | undefined;
  const me = useStore((s) => s.me);
  const users = useStore((s) => s.users);
  const presence = useStore((s) => (s.me ? s.presence[s.me.id] : undefined));
  const [light, setLight] = useState(() => daylight(new Date()));
  const [, tick] = useState(0);
  const [panel, setPanel] = useState(false);
  const [view, setView] = useState(true);
  const armEls = useRef<(HTMLElement | null)[]>([]);
  const ballEls = useRef<(HTMLElement | null)[]>([]);
  const shadowEls = useRef<(HTMLElement | null)[]>([]);
  const batEls = useRef<(HTMLCanvasElement | null)[]>([]);
  const batFront = useRef<(HTMLCanvasElement | null)[]>([]);
  const batKeys = useRef<string[]>([]);
  const glowEls = useRef<(HTMLElement | null)[]>([]);
  const tokenEl = useRef<HTMLElement>(null);
  const shakeEl = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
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
    const c = [42, 74, 44].map((v, i) => Math.round(v + ([8, 14, 34][i] - v) * dusk));
    document.documentElement.style.setProperty('--cages-bg', `rgb(${c.join(',')})`);
    return () => { document.documentElement.style.removeProperty('--cages-bg'); };
  }, [dusk]);

  // stood in a cage's box with no round going: ten pitches (once each time I arrive)
  const box_ = mini ? -1 : myBox();
  const mineNow = myRound(st);
  const batting = !!mineNow && !mineNow.r.end;
  useEffect(() => {
    if (mini || !st || !me) return;
    const id = window.setInterval(() => {
      const k = myBox(), s = cagesState();
      if (k < 0) { started.current = ''; return; }
      const key = `${k}`;
      if (started.current === key || !s) return;
      const r = s.rounds[k];
      if (r && r.by !== me.id && !r.end) { started.current = key; toast(`${nameOf(r.by)} is batting in this cage.`); return; }
      started.current = key;
      send({ t: 'fit', id: ID, op: 'start', cage: k });
    }, 200);
    return () => window.clearInterval(id);
  }, [mini, !!st, me?.id]);
  // walked out of the box mid-round: the round is over
  useEffect(() => {
    if (mini || !batting || !mineNow) return;
    const away = () => { const s = useStore.getState(), p = s.me ? s.presence[s.me.id] : undefined; return !p || p.floor !== ID || p.at?.seat !== `b${CG[mineNow.k].spot}`; };
    if (!away()) return;
    const t = window.setTimeout(() => { if (away()) send({ t: 'fit', id: ID, op: 'stop' }); }, 1200);
    return () => window.clearTimeout(t);
  }, [batting, mini, presence?.floor, presence?.at?.seat, mineNow?.k]);
  // the keys while I am in a box: Space swings (or, between rounds, asks for another), Esc steps out
  const inBox = box_ >= 0 && (!mineNow || mineNow.k === box_);
  useEffect(() => {
    if (mini || !inBox) return;
    const down = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement | null)?.closest?.('input, textarea, select, [contenteditable]') || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.code === 'Space') {
        e.preventDefault(); e.stopPropagation();
        if (e.repeat) return;
        const m = myRound(cagesState());
        if (m && !m.r.end) swing(); else { const k = myBox(); if (k >= 0) send({ t: 'fit', id: ID, op: 'start', cage: k }); }
      } else if (e.key === 'Escape') { e.preventDefault(); stepOut(); }
    };
    window.addEventListener('keydown', down, true);
    return () => window.removeEventListener('keydown', down, true);
  }, [inBox, mini]);
  const stepOut = () => {
    const m = myRound(cagesState());
    if (m && !m.r.end) send({ t: 'fit', id: ID, op: 'stop' });
    const k = m?.k ?? myBox();
    if (k >= 0) send({ t: 'place', place: 'here', x: CG[k].gate[0], y: CG[k].gate[1] + 6 });
  };
  // the records' panel: shut by Esc or a click anywhere else
  useEffect(() => {
    if (!panel) return;
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); setPanel(false); } };
    const down = (e: PointerEvent) => { const el = e.target as HTMLElement | null; if (!el?.closest?.('.cages-panel, .cages-scorehot')) setPanel(false); };
    window.addEventListener('keydown', key, true); window.addEventListener('pointerdown', down, true);
    return () => { window.removeEventListener('keydown', key, true); window.removeEventListener('pointerdown', down, true); };
  }, [panel]);

  // every frame: the arms, the balls and their shadows, the bats, the signs, the shaking nets, the token, my view
  useEffect(() => {
    let raf = 0, lastT = 0;
    const loop = (tm: number) => {
      raf = requestAnimationFrame(loop);
      if (mini && tm - lastT < 90) return;
      lastT = tm;
      const s = cagesState();
      if (!s) return;
      const t = now();
      CG.forEach((c, k) => {
        const arm = armEls.current[k], ball = ballEls.current[k], sh = shadowEls.current[k], bat = batEls.current[k], batF = batFront.current[k], glow = glowEls.current[k];
        if (!arm || !ball || !sh || !bat || !batF || !glow) return;
        const r = s.rounds[k];
        let a = -0.1, b: P3 | null = null, size = 2, signLit = false;
        if (r) {
          const n = current(r), p = n >= 0 ? r.p[n] : null;
          // the arm: winding for the pitch coming, else the one just thrown
          const ap = p ?? r.p[PITCHES - 1];
          const tp = t - ap.at;
          a = r.end ? -0.1 : armAngle(tp);
          // the last pitch that is over, and its flight
          let q = -1;
          for (let i = r.p.length - 1; i >= 0; i--) if (r.p[i].out) { q = i; break; }
          const pq = q >= 0 ? r.p[q] : null, f = pq ? flightOf(c, k, pq, `${r.id}:${q}`) : null, ft = f ? t - f.t0 : 0;
          if (p && tp >= 0) {                                              // the pitch on its way in (and on past, unswung)
            const u = tp / p.ms;
            const mineSw = mine && mine.rid === r.id && mine.k === n ? mine.t : null;
            if (mineSw != null && u >= 1 && t - mineSw < 350) b = pitchAt(c, k, p, 1);        // (held at the bat till the word comes)
            else if (u <= 1) b = pitchAt(c, k, p, u);
            else { const mf = flightOf(c, k, { ...p, out: 'take' }, `${r.id}:${n}:miss`); b = flightAt(mf, Math.min(tp - p.ms, mf.total)); }
            size = Math.min(4, Math.max(0, Math.floor(u * 4.2)));
            if (!heard.has(`${r.id}:${n}:p`)) { heard.add(`${r.id}:${n}:p`); if (!mini && tp < 300) pitchSound(0); }
          } else if (f && pq && ft < f.total) {                            // the last one, off the bat (or past it)
            b = ft >= 0 ? flightAt(f, ft) : pitchAt(c, k, pq, Math.min(1, (t - pq.at) / pq.ms));
            size = Math.max(2, 4 - Math.floor(Math.max(0, ft) / 450));
          } else if (p && tp < 0 && tp > -WIND_MS) {                       // in the arm's cup, winding up
            const tip = armTip(c.pivot, a); b = { x: tip.x, y: c.pivot[1] + 24, h: c.pivot[1] + 24 - tip.y }; size = 1;
          } else if (f && ft < f.total + 2500) { b = flightAt(f, f.total); size = 2; }    // lying where it came to rest
          if (f && pq && !heard.has(`${r.id}:${q}`) && !mini) {
            heard.add(`${r.id}:${q}`);
            outSound(pq.out!, f.t0 - t);
            if (f.sign >= 0) ding(f.t0 + f.sign - t);
            if (f.pad >= 0) thud(f.t0 + f.pad - t);
            if (f.net) {
              rattle(f.t0 + f.net.t - t);
              shakes.push({ x: f.net.x, y: f.net.y - 30, at: performance.now() + Math.max(0, f.t0 + f.net.t - t), w: 4, h: 30 });
            }
            if (f.pad >= 0) {
              shakes.push({ x: c.cx, y: GEO.near - 30, at: performance.now() + Math.max(0, f.t0 + f.pad - t), w: 20, h: 28 });
            }
          }
          if (f && f.sign >= 0 && ft >= f.sign && ft < f.sign + 1400) signLit = true;
        }
        // place them
        const fr = Math.round((((a % 1) + 1) % 1) * ARM_N) % ARM_N;
        arm.style.backgroundPosition = `${-fr * ARM_CELL}px 0`;
        if (b) {
          const px = BALL_SIZES[Math.max(0, Math.min(BALL_SIZES.length - 1, size))];
          const sx = b.x, sy = b.y - b.h;
          ball.style.display = ''; sh.style.display = '';
          ball.style.transform = `translate(${(sx - BALL_CELL / 2).toFixed(1)}px, ${(sy - BALL_CELL / 2).toFixed(1)}px)`;
          ball.style.backgroundPosition = `${-BALL_SIZES.indexOf(px) * BALL_CELL}px 0`;
          ball.style.zIndex = String(Math.round(b.y) + 1);
          const lift = Math.max(0, b.h);
          sh.style.transform = `translate(${(b.x - 2.5).toFixed(1)}px, ${(b.y - 1).toFixed(1)}px) scale(${Math.max(0.45, 1 - lift / 70).toFixed(2)})`;
          sh.style.opacity = String(Math.max(0.12, 0.5 - lift / 110));
          sh.style.zIndex = String(Math.round(b.y));
        } else { ball.style.display = 'none'; sh.style.display = 'none'; }
        // the arms and the bat in the batter's hands (whoever is stood in the box, batting or not), side on as their
        // body is drawn (pose): one layer under them, one over, as a Nerf gun is drawn (nerf.tsx aimLayers)
        const who = r?.by ?? Object.entries(useStore.getState().presence).find(([, pp]) => pp && pp.floor === ID && pp.place === 'here' && pp.at?.seat === `b${c.spot}`)?.[0];
        const at = who ? drawn.get(who) : undefined, user = who ? useStore.getState().users[who] : undefined;
        if (who && at && user && at.row === 'aim_side' && Math.abs(at.x - c.bat[0]) < 2 && Math.abs(at.y - c.bat[1]) < 2) {
          const ss = r && r.by === who ? swingStart(r) : null;
          const ang = batAng(ss == null ? null : t - ss);
          const key = `${who}|${user.look ?? ''}|${user.color}|${Math.round(ang / AIM_STEP)}`;
          if (batKeys.current[k] !== key) {
            batKeys.current[k] = key;
            try {
              const lay = batLayers(user, ang);
              bat.getContext('2d')?.putImageData(lay.behind, 0, 0);
              batF.getContext('2d')?.putImageData(lay.front, 0, 0);
            } catch { batKeys.current[k] = ''; }
          }
          const tr = `translate(${Math.round(at.x) - 24 - AIM_PAD}px, ${Math.round(at.y) - 45 - SPRITE_UP}px)`;
          bat.style.display = ''; batF.style.display = '';
          bat.style.transform = tr; batF.style.transform = tr;
          bat.style.zIndex = String(Math.round(at.y) - 1); batF.style.zIndex = String(Math.round(at.y) + 1);
        } else { bat.style.display = 'none'; batF.style.display = 'none'; batKeys.current[k] = ''; }
        glow.style.opacity = signLit ? '1' : '0';
      });
      // the nets shaking where a ball hit them
      const sk = shakeEl.current;
      if (sk) {
        const pn = performance.now();
        while (shakes.length && pn - shakes[0].at > 900) shakes.shift();
        const live = shakes.filter((x) => pn >= x.at);
        sk.replaceChildren(...live.map((x) => {
          const el = document.createElement('i');
          el.className = 'cages-shake';
          const j = Math.sin((pn - x.at) / 22) * (1 - (pn - x.at) / 900) * 1.2;
          Object.assign(el.style, { left: `${x.x - x.w / 2 + j}px`, top: `${x.y}px`, width: `${x.w}px`, height: `${x.h}px`, zIndex: String(GEO.near + 1) });
          return el;
        }));
      }
      // the token dropping into the tray
      const te = tokenEl.current;
      if (te) {
        const e = performance.now() - tokenAt;
        if (tokenAt && e < 4000) {
          const tr = T.token.tray as number[];
          const y = e < 380 ? tr[1] - 10 + (e / 380) ** 2 * 10 : tr[1];
          te.style.display = '';
          te.style.transform = `translate(${tr[0] - TOK_CELL / 2}px, ${(y - TOK_CELL / 2).toFixed(1)}px)`;
          te.style.backgroundPosition = `${-(e < 380 ? Math.floor(e / 60) % TOK_N : 0) * TOK_CELL}px 0`;
        } else te.style.display = 'none';
      }
      // my view from the plate
      const cv = canvas.current, m = myRound(s), bx = myBox();
      const vk = m ? m.k : bx;
      if (cv && cv.parentElement && vk >= 0 && !mini) {
        // a whole number of screen pixels to each of the art's dots (never a blur): as many as make them about the room's
        // size of dot, the room's zoom and the screen's pixel ratio included (measured every frame)
        const rc = cv.parentElement.getBoundingClientRect(), dpr = window.devicePixelRatio || 1;
        const dw = rc.width * dpr, dh = rc.height * dpr;
        if (dw > 16 && dh > 16) {
          const sc = Math.max(1, Math.round(dh / VIEW.h));
          const W = Math.max(64, Math.floor(dw / sc) & ~1), H = Math.max(36, Math.floor(dh / sc) & ~1);
          if (cv.width !== W * sc || cv.height !== H * sc) { cv.width = W * sc; cv.height = H * sc; }
          const pw = `${(((W * sc) / dw) * 100).toFixed(3)}%`, ph = `${(((H * sc) / dh) * 100).toFixed(3)}%`;
          if (cv.style.width !== pw || cv.style.height !== ph) { cv.style.width = pw; cv.style.height = ph; }
          const g = cv.getContext('2d');
          if (g) drawView(g, W, H, sc, vk, m && m.k === vk ? m.r : null, t, Math.min(0.84, (1 - daylight(new Date())) * 0.84));
        }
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
  const holes = layout.lights.map((l) => hole(l.x, l.y, l.rx * 1.15, l.ry * 1.15, 0.25)).join(', ');
  const short = (id: string, n = 7) => (users[id]?.name ?? st.cards[id]?.name ?? '?').slice(0, n).toUpperCase();
  const clickCage = (k: number) => (e: ReactMouseEvent) => {
    e.stopPropagation();
    const r = st.rounds[k], c = CG[k];
    if (r && !r.end && r.by !== me?.id) return toast(`${nameOf(r.by)} is batting in the ${CAGES[k].name} cage.`);
    if (seated[c.spot] && box_ !== k) return toast(`Somebody is stood in the ${CAGES[k].name} cage's box.`);
    if (box_ === k) { if (!batting) send({ t: 'fit', id: ID, op: 'start', cage: k }); return; }
    started.current = '';
    send({ t: 'place', place: 'here', x: SEATS[c.spot].x, y: SEATS[c.spot].y, seat: `b${c.spot}` });
    toast(`Into the ${CAGES[k].name} cage: ten pitches come when you are in the box. Click (or Space) to swing.`);
  };
  const m = mineNow;
  const word = (r: Round | null) => {
    if (!r) return null;
    let q = -1;
    for (let i = r.p.length - 1; i >= 0; i--) if (r.p[i].out) { q = i; break; }
    if (q < 0) return null;
    const p = r.p[q], f = flightOf(CG[r.cage], r.cage, p, `${r.id}:${q}`), e = t - f.t0;
    return e > -80 && e < 1700 ? { id: `${r.id}:${q}`, out: p.out!, e: p.e } : null;
  };

  return (
    <>
      {/* every cage: the arm, the ball and its shadow, the bat, the sign lighting up, the bulbs round the board */}
      {CG.map((c, k) => {
        const r = st.rounds[k];
        const w = word(r);
        const going = !!r && !r.end;
        return (
          <div key={k}>
            <i ref={(el) => { armEls.current[k] = el; }} className="cages-arm" style={{ left: c.pivot[0] - ARM_CELL / 2, top: c.pivot[1] - ARM_CELL / 2, width: ARM_CELL, height: ARM_CELL, backgroundSize: `${ARM_CELL * ARM_N}px ${ARM_CELL}px`, zIndex: c.pivot[1] + 24 }} />
            <i ref={(el) => { shadowEls.current[k] = el; }} className="cages-ball-shadow" style={{ display: 'none' }} />
            <i ref={(el) => { ballEls.current[k] = el; }} className="cages-ball" style={{ width: BALL_CELL, height: BALL_CELL, backgroundSize: `${BALL_CELL * BALL_SIZES.length}px ${BALL_CELL}px`, display: 'none' }} />
            <canvas ref={(el) => { batEls.current[k] = el; }} className="cages-bat" width={48 + 2 * AIM_PAD} height={48 + SPRITE_UP} style={{ display: 'none' }} />
            <canvas ref={(el) => { batFront.current[k] = el; }} className="cages-bat" width={48 + 2 * AIM_PAD} height={48 + SPRITE_UP} style={{ display: 'none' }} />
            <i ref={(el) => { glowEls.current[k] = el; }} className="cages-signglow" style={{ ...box([c.sign[0] - 3, c.sign[1] - 3, c.sign[2] + 6, c.sign[3] + 6]), zIndex: lit ? 2984 : GEO.back }} />
            <span className={`cages-bulbs${going ? ' fast' : ''}${lit ? ' lit' : ''}`} style={{ zIndex: lit ? 2984 : GEO.near + 2 }}>
              {c.bulbs.map(([x, y], j) => <i key={j} style={{ left: x, top: y, animationDelay: `${-((j % 12) * (going ? 0.05 : 0.12)).toFixed(2)}s` }} />)}
            </span>
            {going && <b className="cages-count" style={{ left: c.board[0] + c.board[2] - 2, top: c.board[1] - 6, zIndex: lit ? 2985 : GEO.near + 3 }}>{Math.min(PITCHES, current(r!) < 0 ? PITCHES : current(r!) + 1)}/{PITCHES}{r!.hr ? ` · ${r!.hr} HR` : ''}</b>}
            {w && <b key={w.id} className={`cages-word ${w.out}`} style={{ left: c.cx, top: c.board[1] - 12, zIndex: 3500 }}>{WORD[w.out]}{SOLID[w.out] && r!.run > 2 ? ` x${r!.run}` : ''}</b>}
            {r?.end && <b className="cages-sum" style={{ left: c.cx, top: 120, zIndex: 3500 }}>{short(r.by, 8)}<br />{r.hits}/{PITCHES} hits · {r.hr} HR</b>}
            {!mini && !(batting && m?.k === k) && <i className="cages-hot" title={going ? `${nameOf(r!.by)} is batting at ${CAGES[k].name}` : `The ${CAGES[k].name} cage: click to step in and bat`} style={{ ...box(c.hit), zIndex: 2990 }} onClick={clickCage(k)} />}
          </div>
        );
      })}
      <div ref={shakeEl} className="cages-shakes" />
      {/* the token machine's tray */}
      <i ref={tokenEl} className="cages-token" style={{ width: TOK_CELL, height: TOK_CELL, backgroundSize: `${TOK_CELL * TOK_N}px ${TOK_CELL}px`, zIndex: T.token.z, display: 'none' }} />
      {/* the scoreboard: who is batting where, and the records */}
      <div className={`cages-score${lit ? ' lit' : ''}`} style={{ ...box(T.score.panel), zIndex: lit ? 2984 : T.score.z }}>
        {CG.map((_, k) => {
          const r = st.rounds[k];
          const n = r ? (current(r) < 0 ? PITCHES : current(r) + 1) : 0;
          return <span key={k}><em>{['SLOW', '50K', '70', '90'][k]}</em>{r ? <>{short(r.by)}<b>{r.end ? 'DONE' : `${n}/${PITCHES}`}</b><i>{r.hr}HR</i></> : <s>{lead.speed[k][0] ? `${short(lead.speed[k][0][0], 6)} ${lead.speed[k][0][1].hr[k]}` : '-'}</s>}</span>;
        })}
        <span className="rec"><em>BEST</em>{lead.round[0] ? <>{short(lead.round[0][0])}<b>{ptsOf(lead.round[0][1])}</b><i>PTS</i></> : <s>NO HR YET</s>}</span>
        <span className="rec"><em>RUN</em>{lead.run[0] ? <>{short(lead.run[0][0])}<b>{lead.run[0][1].run}</b><i>ROW</i></> : <s>-</s>}</span>
      </div>
      {/* night: dark, with the lamps' pools let through, the lamps glowing, the shack's window */}
      <i className="cages-dusk" style={{ inset: -DUSK_OVER, opacity: dusk, zIndex: 2980, maskImage: holes, WebkitMaskImage: holes } as CSSProperties} />
      {night > 0.3 && (T.lamps as number[][]).map(([x, y], j) => <i key={`g${j}`} className="cages-glow" style={{ left: x - 14, top: y - 8, width: 28, height: 16, zIndex: 2982, opacity: Math.min(1, (night - 0.3) * 2) }} />)}
      {night > 0.3 && (T.windows as number[][]).map((rr, j) => <i key={`w${j}`} className="cages-window" style={{ ...box(rr), zIndex: 2983, opacity: Math.min(0.85, (night - 0.3) * 1.6) }} />)}
      {st.last && t - st.lastAt < 7000 && <b className="cages-last" style={{ zIndex: 3500 }}>{st.last}</b>}
      {/* clicks: swinging while I bat; the token machine; the scoreboard */}
      {!mini && batting && <i className="cages-catch" title="Swing! (click, or Space)" style={{ inset: 0, zIndex: 2995 }} onClick={(e) => { e.stopPropagation(); swing(); }} />}
      {!mini && <i className="cages-hot" title={`The token machine: get a token${myCard?.tokens ? ` (you have ${myCard.tokens})` : ''}`} style={{ ...box(T.token.box), zIndex: 2990 }}
        onClick={(e) => {
          e.stopPropagation();
          send({ t: 'fit', id: ID, op: 'token' });
          const p = me ? drawn.get(me.id) : undefined, f = T.token.foot as number[];
          if (!p || Math.hypot(p.x - f[0], p.y - f[1]) > 26) send({ t: 'place', place: 'here', x: f[0], y: f[1] });
        }} />}
      {!mini && <i className="cages-hot cages-scorehot" title={panel ? 'Shut the records' : 'The scoreboard: click for the records'} style={{ ...box(T.score.box), zIndex: 2990 }} onClick={(e) => { e.stopPropagation(); setPanel((p) => !p); }} />}
      {/* my view from the plate, while I am in a box */}
      {!mini && inBox && (() => {
        const vk = m ? m.k : box_, r = m?.r ?? null;
        const w = r ? word(r) : null;
        const off = (e?: number) => (e == null ? '' : Math.abs(e) < 8 ? 'right on it' : `${Math.abs(e)} ms ${e < 0 ? 'early' : 'late'}`);
        return (
          <div className={`cages-view${view ? '' : ' small'}`} style={{ zIndex: 3600 }} onClick={(e) => { e.stopPropagation(); if (batting) swing(); }}>
            {view && (
              <div className="cv-screen">
                <canvas ref={canvas} />
                {batting && r && !r.p.some((q) => q.sw != null) && <i className="cv-hint">Swing as the ball passes between the marks: click or Space</i>}
                {w && <b key={w.id} className={`cv-big ${w.out}`}>{WORD[w.out]}<small>{w.out === 'take' ? 'no swing' : off(w.e)}</small></b>}
                {(!r || r.end) && <div className="cv-done">{r ? (r.hits === PITCHES ? 'PERFECT ROUND!' : `${r.hits} hit${r.hits === 1 ? '' : 's'}, ${r.hr} home run${r.hr === 1 ? '' : 's'}: ${r.pts ?? 0} pts`) : `${CAGES[vk].name}: ten pitches, ${CAGES[vk].pts} point${CAGES[vk].pts > 1 ? 's' : ''} a home run`}
                  <button type="button" onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'start', cage: vk }); }}>{r ? 'Again' : 'Start'} (Space)</button></div>}
              </div>
            )}
            <div className="cv-bar">
              <span className="cv-cage">{CAGES[vk].board}</span>
              <span className="cv-pips" title="This round's pitches">{Array.from({ length: PITCHES }, (_, j) => {
                const o = r?.p[j]?.out, now_ = r && !r.end && current(r) === j;
                return <i key={j} className={o ? (o === 'homer' ? 'hr' : HIT[o] ? 'hit' : o === 'foul' || o === 'tip' ? 'foul' : 'miss') : now_ ? 'now' : ''} />;
              })}</span>
              <span>Pitch <b>{r ? Math.min(PITCHES, current(r) < 0 ? PITCHES : current(r) + 1) : 0}/{PITCHES}</b></span>
              <span>HR <b>{r?.hr ?? 0}</b></span>
              <span>Pts <b>{r?.pts ?? 0}</b></span>
              <span title="Barrels in a row: line drives and home runs">Run <b>{r?.run ?? 0}</b></span>
              <button type="button" onClick={(e) => { e.stopPropagation(); setView((v) => !v); }}>{view ? 'Hide view' : 'Show view'}</button>
              <button type="button" onClick={(e) => { e.stopPropagation(); stepOut(); }}>Step out (Esc)</button>
            </div>
            {!view && (!r || r.end) && <div className="cv-done cv-done-small"><button type="button" onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'start', cage: vk }); }}>{r ? 'Again' : 'Start'} (Space)</button></div>}
          </div>
        );
      })()}
      {panel && !mini && (
        <div className="cages-panel" style={{ zIndex: 3800 }} onClick={(e) => { e.stopPropagation(); setPanel(false); }} title="Click (or Esc) to shut">
          <h4>Best round (home runs: slow 1, 50 2, 70 3, 90 4 pts)</h4>
          {lead.round.length ? lead.round.slice(0, 5).map(([id, c], i) => <span key={id} className={id === me?.id ? 'me' : ''}><em>{i + 1}</em>{users[id]?.name ?? c.name}<b>{ptsOf(c)}</b><i>{new Date(c.roundAt).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}</i></span>)
            : <span className="none">Nobody has hit one out yet.</span>}
          <h4>Longest run of barrels (line drives and home runs)</h4>
          {lead.run.length ? lead.run.slice(0, 5).map(([id, c], i) => <span key={id} className={id === me?.id ? 'me' : ''}><em>{i + 1}</em>{users[id]?.name ?? c.name}<b>{c.run}</b></span>) : <span className="none">-</span>}
          <h4>Career home runs</h4>
          {lead.career.length ? lead.career.slice(0, 6).map(([id, c, n], i) => <span key={id} className={id === me?.id ? 'me' : ''}><em>{i + 1}</em>{users[id]?.name ?? c.name}<b>{n}</b><i>{c.hr.map((h, j) => `${['S', '50', '70', '90'][j]}:${h}`).join(' ')}</i></span>) : <span className="none">-</span>}
          {myCard && <p>You: {myCard.rounds} rounds, {myCard.hits} hits from {myCard.swings} swings{myCard.perfect ? `, ${myCard.perfect} perfect` : ''}. {myCard.tokens} token{myCard.tokens === 1 ? '' : 's'} in your pocket.</p>}
        </div>
      )}
    </>
  );
}
