// The front yard and the street, out of the front door (scripts/basement/street.py draws it; server/basement/street.ts
// keeps the game; the numbers and rules both share are in ./street-logic.ts).
//
// Drawn here, over the picture: what moves or changes. The traffic (the bus pulling in at the stop every couple of
// minutes and cars going by both ways: worked out from the clock, so everybody sees much the same, and each driven on
// this page, slowing for, steering round or stopping and honking at whoever is stood in the road). Hoops: the ball,
// the swinging marker over the shooter's head, the ball's flight and what it does at the rim (the net swishes), the
// word for it. The sprinkler, always on (scenery, not a tap to turn: 2026-11-24, as the mailbox and the chalk on
// the drive are): its fan of water sweeping back and forth, a rainbow in it by day, the lawn dark where it lands (none
// in winter: the outside tap is off). The mailbox's flag, down. And the night: dark, with light let through round the porch lanterns, the street lamps, the shelter and
// the windows, and the lamps glowing.
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, MouseEvent as ReactMouseEvent, RefObject } from 'react';
import { hooks, send, toast, useStore } from '../store';
import { busAsk, drawn } from './index';
import { busAt, busOffset, doorsOpen, RIDE, stopBus, visitAt } from './busride';
import type { FitLayout, FitPose, FitProps } from './index';
import { daylight } from './outside.tsx';
import { OutdoorFall, SeasonAir, useOutdoorSeason, useSceneArt } from '../season';
import { kit } from './yardkit.tsx';
import { ID, MADE, marker, SPOTS, WORD } from './street-logic';
import type { Hoops, Outcome, Shot } from './street-logic';
import { LAYOUT } from './street.gen';
import './street.css';

/** How far my clock is ahead of the server's: measured each time it sends the state. */
let skew = 0;
hooks.fit.push((d) => { if (d.id === ID && d.state?.now) skew = Date.now() - d.state.now; });
hooks.fit.push((d) => { if (d.id === ID && d.op === 'note') toast(String(d.text ?? '')); });

const T = LAYOUT.things as Record<string, any>;
const HOOP = T.hoop as { rim: number[]; net: number[]; board: number[]; box: number[]; ground: number[]; spots: number[] };
const SEATS = LAYOUT.seats as FitLayout['seats'];
const [NET_W, NET_H] = T.sheets.net as number[];
const BALL = T.sheets.ball as number;
const [CAR_W, CAR_H] = T.sheets.car as number[];
const [BUS_W, BUS_H] = T.sheets.bus as number[];
const [ROAD_Y0, ROAD_Y1] = T.road as number[];
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const inBox = (x: number, y: number, r: number[]) => x >= r[0] && x < r[0] + r[2] && y >= r[1] && y < r[1] + r[3];
const now = () => Date.now() - skew;
const nameOf = (id: string) => useStore.getState().users[id]?.name ?? 'Somebody';
const DUSK_OVER = 3;
/** Let go of the ball I hold, saying when (by the server's clock) after the swing began. */
function shoot() {
  const s = useStore.getState(), h = s.fits[ID] as Hoops | undefined;
  if (h?.aim && h.aim.by === s.me?.id) send({ t: 'fit', id: ID, op: 'shoot', ms: Math.round(now() - h.aim.t0) });
}

/** Which of the hoop's spots I am stood on just now (arrived, not on my way), or -1. */
function mySpot(): number {
  const s = useStore.getState(), p = s.me ? s.presence[s.me.id] : undefined;
  if (!p || p.floor !== ID || p.place !== 'here') return -1;
  const n = Number(/^b(\d+)$/.exec(p.at?.seat ?? '')?.[1] ?? -1);
  const k = HOOP.spots.indexOf(n);
  if (k < 0) return -1;
  const q = SEATS[n], at = s.me ? drawn.get(s.me.id) : undefined;
  return !at || (Math.abs(at.x - q.x) < 3 && Math.abs(at.y - q.y) < 3) ? k : -1;
}

// ── the ball's flight ──
type Seg = { t0: number; t1: number; a: number[]; b: number[]; h: number; g0: number; g1: number; z?: 'behind' };
/** A shot's path, as segments in ms from when it left the hand: each from point a to b (in the room's dots) with an arc
 *  of height h over the straight line, and where the ground under it is (for its shadow). 'behind': going down through
 *  the rim, behind the near half of it and the net. Also when it touches the rim and the net. */
function flight(s: Shot) {
  const q = SEATS[HOOP.spots[s.spot]], [rx, ry] = HOOP.rim, gy = HOOP.ground[1];
  const F = SPOTS[s.spot].flight, side = s.side || 0.3;
  const hand = [q.x + 3, q.y - 38];
  const segs: Seg[] = [];
  let t = 0;
  const add = (dt: number, a: number[], b: number[], h: number, g0: number, g1: number, z?: 'behind') => { segs.push({ t0: t, t1: t + dt, a, b, h, g0, g1, z }); t += dt; };
  /** Bounces along the ground from (x, y), dying away, rolling `dx` along. */
  const bounce = (x: number, y: number, dx: number, n = 3) => {
    let h = 9, cx = x;
    for (let k = 0; k < n; k++) { const nx = cx + dx / n; add(180 + 120 * h / 9, [cx, y], [nx, y + 1], h, y + 1, y + 1); cx = nx; h *= 0.45; }
    add(500, [cx, y + 1], [cx + dx * 0.4, y + 2], 0, y + 2, y + 2);
  };
  const arc = 24 + (q.y - ry) * 0.22;
  const o: Outcome = s.out;
  const target = o === 'board' ? [rx + side * 5, ry - 14] : o === 'long' ? [rx + side * 2, ry - 3] : o === 'short' ? [rx + side * 2, ry + 2] : o === 'air' ? [rx + side * 7, ry + 10] : [rx + side * 0.6, ry - 1];
  add(F, hand, target, arc, q.y, gy + 6);
  let contact = -1, through = -1;
  const floor = gy + 10;
  switch (o) {
    case 'swish':
      through = t;
      add(260, [rx, ry - 1], [rx, ry + 12], 0, gy + 6, gy + 6, 'behind');
      add(300, [rx, ry + 12], [rx - side * 2, floor], 0, gy + 6, floor);
      bounce(rx - side * 2, floor, (q.x - rx) * 0.5 + side * 4);
      break;
    case 'rattle':
      contact = t;
      add(240, [rx + side * 0.6, ry - 1], [rx - side * 2, ry - 1], 6, gy + 6, gy + 6);
      through = t;
      add(240, [rx - side * 2, ry - 1], [rx, ry + 12], 0, gy + 6, gy + 6, 'behind');
      add(300, [rx, ry + 12], [rx + side * 2, floor], 0, gy + 6, floor);
      bounce(rx + side * 2, floor, (q.x - rx) * 0.5);
      break;
    case 'rimout': {
      contact = t;
      add(260, [rx + side * 0.6, ry - 1], [rx - side * 3, ry - 2], 7, gy + 6, gy + 6);
      const ox = rx + (side < 0 ? -12 : 12);
      add(330, [rx - side * 3, ry - 2], [ox, ry + 2], 6, gy + 6, gy + 10);
      add(320, [ox, ry + 2], [ox + (side < 0 ? -6 : 6), floor + 6], 0, gy + 10, floor + 6);
      bounce(ox + (side < 0 ? -6 : 6), floor + 6, side < 0 ? -26 : 26);
      break;
    }
    case 'short':
      contact = t;
      add(300, target, [rx + side * 8, ry + 6], 7, gy + 6, gy + 12);
      add(360, [rx + side * 8, ry + 6], [rx + side * 12, floor + 10], 0, gy + 12, floor + 10);
      bounce(rx + side * 12, floor + 10, (q.x - rx) * 0.4 + side * 10);
      break;
    case 'long':
      contact = t;
      add(380, target, [rx + side * 10, ry + 2], 12, gy + 4, gy + 14);
      add(380, [rx + side * 10, ry + 2], [rx + side * 16, floor + 16], 0, gy + 14, floor + 16);
      bounce(rx + side * 16, floor + 16, (q.x - rx) * 0.4 + side * 12);
      break;
    case 'board':
      contact = t;
      add(340, target, [rx + side * 8, ry + 4], 4, gy + 2, gy + 10);
      add(380, [rx + side * 8, ry + 4], [rx + side * 11, floor + 8], 0, gy + 10, floor + 8);
      bounce(rx + side * 11, floor + 8, side * 18);
      break;
    case 'air':
      add(420, target, [rx + side * 9, floor + 4], 0, gy + 6, floor + 4);
      bounce(rx + side * 9, floor + 4, (q.x - rx) * 0.3 + side * 8);
      break;
  }
  return { segs, total: t, contact, through, land: segs.find((g) => g.h > 0 && g.g0 === g.g1 && g.t0 > F)?.t0 ?? -1 };
}
const flights = new Map<number, ReturnType<typeof flight>>();
function flightOf(s: Shot) {
  let f = flights.get(s.id);
  if (!f) { f = flight(s); flights.set(s.id, f); if (flights.size > 8) flights.delete(flights.keys().next().value as number); }
  return f;
}
function ballAt(f: ReturnType<typeof flight>, t: number) {
  const g = f.segs.find((s) => t >= s.t0 && t < s.t1) ?? f.segs[f.segs.length - 1];
  const u = Math.max(0, Math.min(1, (t - g.t0) / Math.max(1, g.t1 - g.t0)));
  return { x: g.a[0] + (g.b[0] - g.a[0]) * u, y: g.a[1] + (g.b[1] - g.a[1]) * u - g.h * 4 * u * (1 - u), ground: g.g0 + (g.g1 - g.g0) * u, behind: g.z === 'behind' };
}

// ── how a shooter is drawn: the ball held up, the arm through, and a cheer for a make ──
export function pose(uid: string, key: string): FitPose | null {
  const st = useStore.getState().fits[ID] as Hoops | undefined, m = /^b(\d+)$/.exec(key);
  if (!st || !m || !HOOP.spots.includes(Number(m[1]))) return null;
  if (st.aim?.by === uid) return { row: 'walk_up', first: 0, frames: 1, ms: 1000 };
  const s = st.shot;
  if (s?.by === uid) {
    const el = now() - s.at;
    if (el >= 0 && el < 380) return { row: 'walk_up', first: 2, frames: 1, ms: 1000 };
    const F = SPOTS[s.spot].flight;
    if (MADE[s.out] && el > F + 150 && el < F + 1700) return { row: 'cheer', first: 0, frames: 2, ms: 220 };
  }
  return null;
}

// ── sounds: the ball off the rim, through the net, on the road ──
function sounds(f: ReturnType<typeof flight>, s: Shot, from: number) {
  const k = kit(ID, true);
  if (!k) return;
  const at = (ms: number) => k.now + Math.max(0, ms - from) / 1000;
  if (f.contact >= from) k.tone(at(f.contact), 560, 380, 0.16, 0.14, 'square');
  if (s.out === 'board' && f.contact >= from) k.burst(at(f.contact), 0.12, 'lowpass', 600, 0.5);
  if (f.through >= from) k.burst(at(f.through), 0.3, 'highpass', 3200, 0.35);
  let n = 0;
  for (const g of f.segs) if (g.g0 === g.g1 && g.h > 0 && g.t0 >= from && n < 3) { k.tone(at(g.t0), 150, 60, 0.12, 0.3 * (1 - n * 0.3)); n++; }
}

// ── the traffic ──
// Cars both ways and the bus every couple of minutes, worked out from the clock (so everybody sees much the same) and
// each driven on this page. They keep to their own lanes, never pull across into the other (so two can never meet head
// on), and never wait long: one that finds somebody in the road ahead, or the car in front stopped, slows and stops,
// gives one toot, and if the way is still not clear after WAIT_MS turns off down a side street (fades out where it
// is). While anybody stands on one of the hoop's spots, the street gives the court room: no new cars come either way,
// a car already on its way west stops short of the court (and turns off if the game goes on), and the bus waits at its
// stop with its doors shut until the court is free. People sat on the kerb are not in the road.
type Car = { kind: 'bus' | 'car'; sheet: number; dir: 1 | -1; x: number; lane: number; v: number; top: number; el: HTMLElement; lamp: HTMLElement;
  honk: HTMLElement; door?: HTMLElement; w: number; h: number; stopUntil?: number; phase?: 'in' | 'stop' | 'out'; waited: number; honkAt: number; fade: number; id: string; ride?: boolean };
/** A well-mixed number in [0, 1) from two whole numbers (the same on every screen). */
const hash = (a: number, b: number) => {
  let h = Math.imul(a ^ 0x9e3779b9, 0x85ebca6b) ^ Math.imul((b + 0x632be5ab) | 0, 0xc2b2ae35);
  h ^= h >>> 16; h = Math.imul(h, 0x7feb352d); h ^= h >>> 15; h = Math.imul(h, 0x846ca68b); h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
};
const SLOT = 6000, BUS_EVERY = 120_000, CAR_V = 62, BUS_V = 44, W = LAYOUT.w;
/** The longest a car or the bus waits for the way to clear before it turns off (ms), and how long it takes to go. */
const WAIT_MS = 1400, FADE_MS = 900;
const [WEST, EAST] = T.lanes as number[];
const STOP_X = T.stopX as number;
/** The court's right edge (x): the hoop's spots and the chalk are left of it. */
const COURT_X = 172;
const KERB_SEATS = new Set<number>(T.kerb as number[]);
const SPOT_SEATS = new Set<number>(HOOP.spots);
const DOOR = T.sheets.door as number[];

/** Everybody out front just now, where they are (as the room draws them, or where they are going), and the seat they
 *  are in: for the traffic to keep out of their way. */
function people(): { x: number; y: number; seat: number }[] {
  const s = useStore.getState(), out: { x: number; y: number; seat: number }[] = [];
  for (const [id, p] of Object.entries(s.presence)) {
    if (!p || p.floor !== ID || p.place !== 'here' || p.state === 'offline' || !p.at) continue;
    const d = drawn.get(id), seat = Number(/^b(\d+)$/.exec(p.at.seat ?? '')?.[1] ?? -1);
    out.push({ x: d?.x ?? p.at.x, y: d?.y ?? p.at.y, seat });
  }
  return out;
}

function useTraffic(layer: RefObject<HTMLDivElement | null>, mini: boolean, ready: boolean) {
  useEffect(() => {
    const root = layer.current;
    if (!root) return;
    const cars: Car[] = [];
    let raf = 0, last = performance.now(), seenSlot = Math.floor(now() / SLOT) - 1, seenBus = Math.floor(now() / BUS_EVERY) - 1;
    let court = false;
    const make = (kind: 'bus' | 'car', sheet: number, dir: 1 | -1, x: number, id: string): Car => {
      const w = kind === 'bus' ? BUS_W : CAR_W, h = kind === 'bus' ? BUS_H : CAR_H;
      const el = document.createElement('i');
      el.className = 'street-car';
      el.style.width = `${w}px`; el.style.height = `${h}px`;
      const pic = document.createElement('i');                         // (its picture: the sheet's nose-left one, turned round to go east)
      pic.className = `street-pic${kind === 'bus' ? ' bus' : ''}${dir > 0 ? ' east' : ''}`;
      if (kind === 'car') { pic.style.backgroundPosition = `${-sheet * CAR_W}px 0`; pic.style.backgroundSize = `${CAR_W * (T.sheets.cars as number)}px ${CAR_H}px`; }
      else pic.style.backgroundSize = `${BUS_W}px ${BUS_H}px`;
      el.appendChild(pic);
      const lamp = document.createElement('i'); lamp.className = `street-beam${dir > 0 ? ' east' : ''}`;
      lamp.style.top = `${(kind === 'bus' ? (T.sheets.busLamp as number) : (T.sheets.carLamp as number)) - 6}px`;
      el.appendChild(lamp);
      const honk = document.createElement('b'); honk.className = 'street-honk'; honk.textContent = kind === 'bus' ? 'HONK' : 'BEEP'; el.appendChild(honk);
      let door: HTMLElement | undefined;
      if (kind === 'bus') {
        door = document.createElement('i'); door.className = 'street-door';
        Object.assign(door.style, { left: `${DOOR[0]}px`, top: `${DOOR[1]}px`, width: `${DOOR[2]}px`, height: `${DOOR[3]}px` });
        el.appendChild(door);
      }
      root.appendChild(el);
      const lane = dir < 0 ? WEST : EAST;
      return { kind, sheet, dir, x, lane, v: kind === 'bus' ? BUS_V : CAR_V * (0.85 + 0.3 * hash(sheet, Math.round(x))), top: kind === 'bus' ? BUS_V : CAR_V,
        el, lamp, honk, door, w, h, waited: 0, honkAt: 0, fade: 0, id, phase: kind === 'bus' ? 'in' : undefined };
    };
    /** The bus on its round, if a rider can get on it: coming in, or stood at the stop with more than a moment before it
     *  goes (one about to go, or held there by a game on the court, goes its way, and the ride's bus comes in behind). */
    const boardable = (c: Car) => c.kind === 'bus' && !c.ride && !c.fade && (c.phase === 'in' || (c.phase === 'stop' && now() < (c.stopUntil ?? 0) - 1500));
    const spawn = (t: number) => {
      // cars: one in some slots, at a point in it, either way (none in from the left past a game on the court)
      const slot = Math.floor(t / SLOT);
      for (let s = seenSlot + 1; s <= slot; s++) {
        if (hash(s, 1) > 0.5) continue;
        const at = s * SLOT + hash(s, 2) * SLOT;
        if (at > t + 50) { seenSlot = s - 1; return; }
        seenSlot = s;
        const dir: 1 | -1 = hash(s, 3) < 0.5 ? -1 : 1, sheet = Math.floor(hash(s, 4) * 4.4) % 4;
        if (court) continue;                                               // (a game on the court: the street is left to it)
        const run = Math.min(3000, t - at) / 1000 * CAR_V;
        const x = dir < 0 ? W + 10 - run : -CAR_W - 10 + run;
        if (!cars.some((c) => c.lane === (dir < 0 ? WEST : EAST) && Math.abs(c.x - x) < CAR_W + 10)) cars.push(make('car', sheet, dir, x, `c${s}`));
      }
      seenSlot = Math.max(seenSlot, slot);
      // the bus: in from the right every BUS_EVERY, to the stop, a few seconds there, and away to the left
      const b = Math.floor((t - 20_000) / BUS_EVERY);
      if (b > seenBus) {
        seenBus = b;
        // (where it is in its visit just now, for a page opened, or woken, part way through it)
        const at = b * BUS_EVERY + 20_000, el = t - at, IN = ((W + 10 - STOP_X) / BUS_V) * 1300, STAY = 7000;
        if (el < IN + STAY + 8000 && !cars.some((c) => c.kind === 'bus')) {
          if (el < IN) cars.push(make('bus', 0, -1, Math.max(STOP_X + 1, W + 10 - (el / 1000) * BUS_V), `b${b}`));
          else {
            const bus = make('bus', 0, -1, el < IN + STAY ? STOP_X : STOP_X - ((el - IN - STAY) / 1000) * BUS_V * 0.8, `b${b}`);
            bus.phase = el < IN + STAY ? 'stop' : 'out'; bus.stopUntil = at + IN + STAY; bus.v = el < IN + STAY ? 0 : BUS_V;
            cars.push(bus);
          }
        }
      }
    };
    /** Whether the way ahead of a car (x0 to x1 in its lane) has somebody stood in it, or a car going its way in it. People
     *  sat on the kerb are on the kerb, not in the road. */
    const blocked = (c: Car, x0: number, x1: number, who: ReturnType<typeof people>) => {
      for (const p of who) if (!KERB_SEATS.has(p.seat) && p.y > c.lane - 20 && p.y < c.lane + 6 && p.x > x0 && p.x < x1) return true;
      for (const o of cars) if (o !== c && o.lane === c.lane && !o.fade && o.x < x1 && o.x + o.w > x0) return true;
      return false;
    };
    const step = () => {
      raf = requestAnimationFrame(step);
      const tm = performance.now(), dt = Math.min(0.1, (tm - last) / 1000);
      if (mini && tm - last < 90) return;
      last = tm;
      const t = now(), who = people();
      court = who.some((p) => SPOT_SEATS.has(p.seat) || (p.x < COURT_X && p.y > ROAD_Y0 + 9 && p.y < ROAD_Y1));
      spawn(t);
      const night = 1 - daylight(new Date());
      // somebody on the bus, to here or from here (./busride.tsx): its bus, on the same few seconds as every other screen
      // (a bus on its round just now turns off down a side street: this one is theirs)
      // (one bus for everybody on it: a ride whose bus is the same visit, heard a moment apart, is the same bus; and the
      //  bus on its round, coming in or stood at the stop, is the one they get on)
      const rb = busAt(ID), rid = rb ? `r${rb.ride.at}` : '';
      const same = (c: Car) => !!rb && !!c.ride && Math.abs(Number(c.id.slice(1)) - rb.ride.at) < 400;
      if (rb && !cars.some(same)) {
        const round = cars.find(boardable);
        if (round) { round.ride = true; round.id = rid; }
        else {
          const bus = make('bus', 0, -1, STOP_X + busOffset(rb.e, W + 10 - STOP_X), rid);
          bus.ride = true; bus.phase = 'stop';
          cars.push(bus);
        }
      }
      for (const c of [...cars]) {
        if (c.ride) {
          if (rb && c.id !== rid && same(c)) c.id = rid;
          const x = rb ? STOP_X + busOffset(rb.e, W + 10 - STOP_X) : -1e9;
          if (!rb || c.id !== rid || x < -c.w - 40) { c.el.remove(); cars.splice(cars.indexOf(c), 1); continue; }
          c.x = x;
          c.el.style.transform = `translate(${c.x.toFixed(1)}px, ${(c.lane - c.h + 1).toFixed(1)}px)`;
          c.el.style.zIndex = String(Math.round(c.lane));
          c.lamp.style.opacity = night > 0.35 ? String(Math.min(1, (night - 0.35) * 2)) : '0';
          if (c.door) c.door.style.opacity = doorsOpen(rb.e) ? '1' : '0';
          continue;
        }
        const nose = c.dir < 0 ? c.x : c.x + c.w;
        const look = c.dir < 0 ? [nose - 40, nose + 2] : [nose - 2, nose + 40];
        let want = c.top;
        if (c.kind === 'bus' && c.phase !== 'out') {                        // in to the stop, and a wait there
          if (c.phase === 'in') {
            const left = c.x - STOP_X;
            if (left <= 0.5) { c.phase = 'stop'; c.stopUntil = t + 7000; c.v = 0; c.x = STOP_X; }
            else want = Math.max(8, Math.min(c.top, Math.sqrt(2 * 26 * left)));
          }
          // (it sets off again once its time is up, unless there is a game on the court in its way: then it waits, doors
          //  shut, and if the game goes on it gives up there and goes, as when its way is blocked)
          if (c.phase === 'stop') {
            want = 0;
            if (t > (c.stopUntil ?? 0) && !court) c.phase = 'out';
            else if (t > (c.stopUntil ?? 0) + 15_000 && !c.fade) c.fade = 0.001;
          }
        }
        // in its way: somebody stood in the road ahead, the car in front, or (going west) a game on the court
        const inWay = blocked(c, look[0], look[1], who) || (court && c.dir < 0 && look[0] < COURT_X && c.phase !== 'stop');
        if (inWay) want = 0;                                                 // (a car turning off is still held while they are in its way)
        if (inWay && c.v < 3 && !c.fade) {
          c.waited += dt * 1000;
          if (c.waited > 500 && !c.honkAt) { c.honkAt = t; honked(c, look, who); }
          if (c.waited > WAIT_MS) c.fade = Math.max(c.fade, 0.001);           // given up: off down a side street
        } else c.waited = 0;
        if (c.fade) { c.fade += (dt * 1000) / FADE_MS; if (!inWay) want = Math.max(want, c.top * 0.35); }
        c.v += Math.max(-110 * dt, Math.min(40 * dt, want - c.v));
        c.x += c.dir * c.v * dt;
        c.honk.style.opacity = c.honkAt && t - c.honkAt < 1100 ? '1' : '0';
        c.el.style.transform = `translate(${c.x.toFixed(1)}px, ${(c.lane - c.h + 1).toFixed(1)}px)`;
        c.el.style.zIndex = String(Math.round(c.lane));
        c.el.style.opacity = c.fade ? String(Math.max(0, 1 - c.fade)) : '';
        c.lamp.style.opacity = night > 0.35 ? String(Math.min(1, (night - 0.35) * 2)) : '0';
        if (c.door) c.door.style.opacity = c.phase === 'stop' && t < (c.stopUntil ?? 0) - 600 ? '1' : '0';
        if (c.fade >= 1 || c.x < -c.w - 40 || c.x > W + 40) { c.el.remove(); cars.splice(cars.indexOf(c), 1); }
      }
    };
    /** A toot: heard only by whoever is stood in its way (it is them it means). */
    const honked = (c: Car, look: number[], who: ReturnType<typeof people>) => {
      const me = useStore.getState().me?.id, p = me ? drawn.get(me) : undefined;
      if (mini || !p || !(p.y > c.lane - 20 && p.y < c.lane + 6 && p.x > look[0] - 6 && p.x < look[1] + 6) || !who.length) return;
      const k = kit(ID, true);
      if (!k) return;
      const f = c.kind === 'bus' ? [300, 360] : [420, 520];
      k.tone(k.now, f[0], f[0] * 0.98, 0.22, 0.12, 'square'); k.tone(k.now, f[1], f[1] * 0.98, 0.22, 0.08, 'square');
    };
    // (for somebody calling the bus here: the bus on its round, if it is coming in or stood at the stop with time to
    //  get on, is theirs, and how far into a visit it is: ./busride.tsx)
    if (!mini) stopBus[ID] = () => {
      const c = cars.find(boardable);
      if (!c) return null;
      if (c.phase === 'stop') return RIDE.OPEN - 200;
      const off = c.x - STOP_X, run = W + 10 - STOP_X;
      return off < run ? visitAt(off, run) : 0;
    };
    raf = requestAnimationFrame(step);
    return () => { cancelAnimationFrame(raf); for (const c of cars) c.el.remove(); if (!mini) delete stopBus[ID]; };
  }, [layer, mini, ready]);
}

// ── the sprinkler's water ──
const SPR = T.sprinkler as number[];
const SPR_BOX = [SPR[0] - 70, SPR[1] - 58, 140, 104];
const SPR_K = 3;
/** The tube's tilt just now (radians), from the clock: it sweeps one way, pauses, sweeps back. */
function tilt(t: number) {
  const p = ((t / 9000) % 1 + 1) % 1, s = Math.sin(p * Math.PI * 2);
  return 1.05 * Math.max(-1, Math.min(1, s * 1.25));
}
function drawWater(g: CanvasRenderingContext2D, t: number, light: number, rainbow: boolean) {
  g.clearRect(0, 0, g.canvas.width, g.canvas.height);
  const th = tilt(t), ox = SPR[0] - SPR_BOX[0], oy = SPR[1] - SPR_BOX[1];
  const reach = 44, high = 36;
  const dot = (x: number, y: number) => g.fillRect(Math.round(x) * SPR_K, Math.round(y) * SPR_K, SPR_K, SPR_K);
  const bright = 0.55 + 0.45 * light;
  const N = 13;
  for (let j = 0; j < N; j++) {
    const u = j / (N - 1) - 0.5, nx = ox + u * 16;
    const land = Math.sin(th) * reach * (0.94 + 0.06 * Math.cos(j * 1.7)), top = Math.cos(th) * high + 5;
    const spread = u * 40;
    const at = (s: number) => [nx + spread * s, oy - 3 + land * s * 0.62 - top * 4 * s * (1 - s)];
    // the jet: a thin stream, its droplets running along it in bursts
    g.fillStyle = `rgba(200,232,250,${0.42 * bright})`;
    for (let i = 0; i <= 40; i++) { const [x, y] = at(i / 40); dot(x, y); }
    g.fillStyle = `rgba(248,253,255,${0.95 * bright})`;
    for (let k = 0; k < 3; k++) {
      const s = (((t / 900 + j * 0.31 + k / 3) % 1) + 1) % 1, [x, y] = at(s);
      dot(x, y);
    }
    // where it comes down: splashes thrown up off the grass
    const [lx, ly] = at(1);
    if ((Math.floor(t / 80) + j) % 3 !== 0) { g.fillStyle = `rgba(235,248,255,${0.8 * bright})`; dot(lx + ((j * 7 + Math.floor(t / 70)) % 3) - 1, ly - ((j + Math.floor(t / 90)) % 2)); }
    if (rainbow && j > 1 && j < N - 2) {                              // a rainbow across the spray, the sun behind us
      const hue = ['#ff4a4a', '#ff8a3a', '#ffd84a', '#ffe84a', '#6ad84a', '#4ad0c0', '#4ab0ff', '#7a6aff', '#c06aff'][(j - 2) % 9];
      g.fillStyle = hue; g.globalAlpha = 0.45 * light;
      for (let i = 12; i <= 26; i++) { const [x, y] = at(i / 40); dot(x, y - 1); }
      g.globalAlpha = 1;
    }
  }
}

// ── the page ──
export function Room({ layout, mini, seated }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Hoops | undefined;
  const me = useStore((s) => s.me);
  const mine = useStore((s) => (s.me ? s.presence[s.me.id] : undefined));
  const season = useOutdoorSeason();
  const art = useSceneArt((layout as { seasons?: string[] }).seasons);
  const [light, setLight] = useState(() => daylight(new Date()));
  const [, tick] = useState(0);
  const traffic = useRef<HTMLDivElement>(null);
  const ballEl = useRef<HTMLElement>(null), shadowEl = useRef<HTMLElement>(null), netEl = useRef<HTMLElement>(null), markEl = useRef<HTMLElement>(null);
  const water = useRef<HTMLCanvasElement>(null);
  const heard = useRef(0);
  useTraffic(traffic, mini, !!st);
  useEffect(() => {
    const t = window.setInterval(() => tick((n) => n + 1), 250);
    const l = window.setInterval(() => setLight(daylight(new Date())), 30_000);
    return () => { window.clearInterval(t); window.clearInterval(l); };
  }, [mini]);
  useEffect(() => { if (st?.now && !skew) skew = Date.now() - st.now; }, [st]);
  const dusk = Math.min(0.8, (1 - light) * 0.66), night = 1 - light;
  // the panel round the scene darkens with the night, as the campsite's does
  useEffect(() => {
    const c = [42, 74, 44].map((v, i) => Math.round(v + ([8, 14, 34][i] - v) * dusk));
    document.documentElement.style.setProperty('--street-bg', `rgb(${c.join(',')})`);
    return () => { document.documentElement.style.removeProperty('--street-bg'); };
  }, [dusk]);

  // every frame: the ball, its shadow, the net, the marker over the shooter
  useEffect(() => {
    let raf = 0, lastT = 0;
    const loop = (tm: number) => {
      raf = requestAnimationFrame(loop);
      if (mini && tm - lastT < 90) return;
      lastT = tm;
      const s = useStore.getState().fits[ID] as Hoops | undefined, b = ballEl.current, sh = shadowEl.current, net = netEl.current;
      if (!s || !b || !sh || !net) return;
      const t = now();
      let x = 58, y = 202, ground = 203, behind = false, frame = 0, air = false, spin = false;
      if (s.aim) {                                                    // held up, ready
        const q = SEATS[HOOP.spots[s.aim.spot]];
        x = q.x + 5; y = q.y - 24; ground = q.y + 1; air = true;
        const mk = markEl.current;
        if (mk) mk.style.left = `${(marker(s.aim, t - s.aim.t0) + 1) * 50}%`;
      } else if (s.shot && t - s.shot.at < flightOf(s.shot).total) {
        const f = flightOf(s.shot), el = Math.max(0, t - s.shot.at), p = ballAt(f, el);
        x = p.x; y = p.y; ground = p.ground; behind = p.behind; air = f.land < 0 || el < f.land; spin = true;
        if (f.through >= 0 && el >= f.through) frame = el - f.through < 300 ? 1 : el - f.through < 900 ? 2 : 0;
        if (heard.current !== s.shot.id && !mini) { heard.current = s.shot.id; sounds(f, s.shot, el); }
      } else if (s.shot && t - s.shot.at < flightOf(s.shot).total + 6000) {
        const f = flightOf(s.shot), p = ballAt(f, f.total);       // where it came to rest, until it is picked up
        x = p.x; y = p.y; ground = p.ground;
      }
      b.style.transform = `translate(${(x - BALL / 2).toFixed(1)}px, ${(y - BALL / 2).toFixed(1)}px)`;
      b.style.zIndex = String(behind ? HOOP.ground[1] : air ? 2970 : Math.round(ground) + 1);
      const turn = spin ? 'running' : 'paused';                       // (it turns only on its way: held, or lying on the drive, it is still)
      if (b.style.animationPlayState !== turn) b.style.animationPlayState = turn;
      const lift = Math.max(0, ground - y - 3);
      sh.style.transform = `translate(${(x - 3).toFixed(1)}px, ${(ground - 1).toFixed(1)}px) scale(${Math.max(0.4, 1 - lift / 60).toFixed(2)})`;
      sh.style.opacity = String(Math.max(0.15, 0.5 - lift / 120));
      net.style.backgroundPosition = `${-frame * NET_W}px 0`;
      if (water.current) drawWater(water.current.getContext('2d')!, t, daylight(new Date()), daylight(new Date()) > 0.55 && season !== 'winter');
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [mini, season]);
  // keys while I hold the ball: space lets go, Escape puts it down
  const holding = !!st?.aim && st.aim.by === me?.id;
  useEffect(() => {
    if (!holding || mini) return;
    const k = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement | null)?.closest?.('input, textarea, [contenteditable]')) return;
      if (e.code === 'Space') { e.preventDefault(); shoot(); } else if (e.key === 'Escape') send({ t: 'fit', id: ID, op: 'drop' });
    };
    window.addEventListener('keydown', k);
    return () => window.removeEventListener('keydown', k);
  }, [holding, mini]);
  if (!st) return null;

  const t = now();
  const myId = me?.id ?? '';
  const spot = mySpot();
  const aimQ = st.aim ? SEATS[HOOP.spots[st.aim.spot]] : null;
  const aimW = st.aim ? SPOTS[st.aim.spot].window * (st.aim.win ?? 1) : 0;        // (narrower the longer the run)
  const myRun = st.pts?.[myId] ?? 0;
  const busy = !!st.shot && t - st.shot.at < SPOTS[st.shot.spot].flight + 1700;
  const hoopSay = st.aim ? (st.aim.by === myId ? 'Click to let go (or press Space)' : `${nameOf(st.aim.by)} is shooting`)
    : spot >= 0 ? `Shoot from ${SPOTS[spot].name} (${SPOTS[spot].pts} point${SPOTS[spot].pts > 1 ? 's' : ''}${myRun ? `; ${myRun} in your run` : ''}): click to take the ball, then click again to let go when the marker is in the middle`
      : 'The hoop: click to go to a spot in the street and shoot';
  const clickHoop = (e: ReactMouseEvent) => {
    e.stopPropagation();
    if (st.aim?.by === myId) return shoot();
    if (st.aim) return toast(`${nameOf(st.aim.by)} has the ball.`);
    if (spot >= 0) { if (busy) return; return void send({ t: 'fit', id: ID, op: 'aim', spot }); }
    // not on a spot: off to the nearest one nobody is stood on
    const p = me ? drawn.get(me.id) : undefined;
    const free = HOOP.spots.map((n, k) => ({ n, k, q: SEATS[n] })).filter(({ n }) => !seated[n])
      .sort((a, b) => (p ? Math.hypot(a.q.x - p.x, a.q.y - p.y) - Math.hypot(b.q.x - p.x, b.q.y - p.y) : a.k - b.k));
    const go = free[0];
    if (!go) return toast('All three spots are taken.');
    send({ t: 'place', place: 'here', x: go.q.x, y: go.q.y, seat: `b${go.n}` });
    toast(`Off to ${SPOTS[go.k].name}: click the hoop again when you are there.`);
  };

  const word = st.shot && t - st.shot.at > SPOTS[st.shot.spot].flight - 40 && t - st.shot.at < SPOTS[st.shot.spot].flight + 1900 ? st.shot : null;
  // (in winter the outside tap is shut off: no water, whatever was left set before the cold came)
  const wintry = season === 'winter' || art === '-snow';
  const sprinkling = !wintry, wetFor = sprinkling ? 1 : 0;
  const hole = (x: number, y: number, rx: number, ry: number, inner = 0) => `radial-gradient(${rx}px ${ry}px at ${x + DUSK_OVER}px ${y + DUSK_OVER}px, rgba(0,0,0,${inner}) 0%, rgba(0,0,0,${0.35 + inner * 0.5}) 45%, #000 100%)`;
  const holes = layout.lights.map((l) => hole(l.x, l.y, l.rx * 1.15, l.ry * 1.15, 0.25)).join(', ');
  const mb = T.mailbox as { box: number[]; flag: number[]; foot: number[] };
  const [FLAG_W, FLAG_H] = T.sheets.flag as number[];
  const bs = T.busStop as { rect: number[] };
  const clickStop = (e: ReactMouseEvent<HTMLElement>) => {
    const r = e.currentTarget.getBoundingClientRect(), x = bs.rect[0] + ((e.clientX - r.left) / r.width) * bs.rect[2], y = bs.rect[1] + ((e.clientY - r.top) / r.height) * bs.rect[3];
    if ((T.bench as number[]).some((n) => inBox(x, y, SEATS[n].hit) && y > SEATS[n].hit[1] + 14)) return;      // (the bench: sit on it)
    e.stopPropagation();
    busAsk.setState({ at: { x: bs.rect[0] - 40, y: bs.rect[1] - 6 } });
  };

  return (
    <>
      {/* the traffic, driven by useTraffic */}
      <div ref={traffic} className="street-traffic" />
      {/* the lawn dark where the sprinkler's water has come down */}
      {wetFor > 0 && <i className="street-wet" style={{ ...box([T.wet[0] - T.wet[2], T.wet[1] - T.wet[3], T.wet[2] * 2, T.wet[3] * 2]), opacity: 0.55 * wetFor }} />}
      {sprinkling && <canvas ref={water} className="street-water" width={SPR_BOX[2] * SPR_K} height={SPR_BOX[3] * SPR_K} style={{ ...box(SPR_BOX), zIndex: SPR[1] + 6 }} />}
      {/* the hoop: the net and the near half of the rim over the ball, the ball and its shadow */}
      <i ref={netEl} className="street-net" style={{ left: HOOP.net[0], top: HOOP.net[1], width: NET_W, height: NET_H, zIndex: HOOP.ground[1] + 1, backgroundSize: `${NET_W * 3}px ${NET_H}px` }} />
      <i ref={shadowEl} className="street-ball-shadow" />
      <i ref={ballEl} className="street-ball" style={{ width: BALL, height: BALL, backgroundSize: `${BALL * 4}px ${BALL}px` }} />
      {st.aim && aimQ && (
        <div className={`street-meter s${st.aim.spot}`} style={{ left: aimQ.x - 16, top: aimQ.y - 60, zIndex: 3500 }}>
          <i className="win" style={{ left: `${50 - aimW * 50}%`, width: `${aimW * 100}%` }} />
          <i className="pure" style={{ left: `${50 - aimW * 22.5}%`, width: `${aimW * 45}%` }} />
          <i ref={markEl} className="mark" />
        </div>
      )}
      {word && <b key={word.id} className={`street-word${MADE[word.out] ? ' made' : ''}`} style={{ left: HOOP.rim[0], top: HOOP.board[1] - 4, zIndex: 3500 }}>{WORD[word.out]}{MADE[word.out] && word.streak > 1 ? ` ${word.pts ?? word.streak}` : ''}</b>}
      {/* the mailbox's flag, down */}
      <i className="street-flag" style={{ left: mb.flag[0], top: mb.flag[1], width: FLAG_W, height: FLAG_H, zIndex: (mb.box[1] + mb.box[3]) + 1, backgroundPosition: `${-FLAG_W}px 0`, backgroundSize: `${FLAG_W * 2}px ${FLAG_H}px` }} />
      {/* night */}
      <i className="street-dusk" style={{ inset: -DUSK_OVER, opacity: dusk, zIndex: 2980, maskImage: holes, WebkitMaskImage: holes } as CSSProperties} />
      {night > 0.3 && layout.lights.map((l, j) => <i key={j} className="street-glow" style={{ left: l.x - l.rx * 1.2, top: l.y - l.ry * 1.2, width: l.rx * 2.4, height: l.ry * 2.4, zIndex: 2982, opacity: night * 0.55 * Math.min(1, l.a * 4) }} />)}
      {night > 0.3 && (T.lamps as number[][]).concat(T.lanterns).map(([x, y], j) => <i key={`l${j}`} className="street-bulb" style={{ left: x - 4, top: y - 4, zIndex: 2984, opacity: Math.min(1, (night - 0.3) * 2) }} />)}
      {night > 0.3 && (T.windows as number[][]).map((r, j) => <i key={`w${j}`} className="street-window" style={{ ...box(r), zIndex: 2983, opacity: Math.min(0.85, (night - 0.3) * 1.6) }} />)}
      {/* the season in the air (client/src/season.tsx): leaves, pollen, fireflies on a summer night, flurries */}
      <SeasonAir scene="backyard" w={layout.w} h={layout.h} light={light} dusk={dusk} airZ={2981} groundZ={1} />
      <OutdoorFall />
      {st.last && t - st.lastAt < 7000 && <b className="street-last" style={{ zIndex: 3500 }}>{st.last}</b>}
      {/* clicks */}
      {!mini && <i className="street-hot" title={hoopSay} style={{ ...box(HOOP.box), height: HOOP.box[3] - 14, zIndex: 2990 }} onClick={clickHoop} />}
      {!mini && holding && <i className="street-release" title="Let go!" style={{ inset: 0, zIndex: 3600 }} onClick={(e) => { e.stopPropagation(); shoot(); }} />}
      {!mini && <i className="street-hot" title="The bus stop: home is here; where to?" style={{ ...box(bs.rect), zIndex: 2989 }} onClick={clickStop} />}
    </>
  );
}

/** What pointing at a seat says. */
const SAYS: Record<number, string> = {};
HOOP.spots.forEach((n, k) => { SAYS[n] = `${SPOTS[k].name[0].toUpperCase()}${SPOTS[k].name.slice(1)}: stand here, then click the hoop to shoot`; });
(T.chairs as number[]).forEach((n) => { SAYS[n] = 'Sit in a lawn chair under the maple'; });
(T.bench as number[]).forEach((n) => { SAYS[n] = 'Sit in the shelter and wait for the bus'; });
(T.kerb as number[]).forEach((n) => { SAYS[n] = 'Sit on the kerb'; });
(T.step as number[]).forEach((n) => { SAYS[n] = 'Sit on the front step'; });
export const says = (seat: number) => SAYS[seat];
