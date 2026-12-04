// The bus ride: from one stop on the route to another, seen by everybody at both ends.
//
// A click on a stop puts the rider at it at once (components/Clubhouse.tsx: no walk) and opens its menu; they pick where
// to go and their page sends { t: 'bus', to } straight away. The server tells everybody ({ t: 'fit', id: 'bus', op:
// 'ride', by, from, to }: server/index.ts), and from the moment each page hears it the same second or two plays out on
// every screen:
//
//   at the scene they leave:  the bus flies in to the stop, the rider gets on (is out of sight), the rider's own screen
//                             goes dark (Clubhouse's move), and the bus flies off to the left.
//   at the scene they go to:  the bus flies in a moment before they arrive and waits at the stop, its doors open; the
//                             rider is there beside it as the screen comes up, and it flies off to the left.
//
// (quick, 2026-11-24: "click and teleport to bus stop, click destination, bus flies in, fade out, fade into new
//  area, bus flies out of view to the left. Very quick transitions")
//
// The front yard's page drives its own bus in its own traffic (street.tsx); every other stop's is drawn here (BusRun),
// along the foot of the scene, its door at the stop. Nothing about a ride is kept: it is over in a few seconds.
import { useEffect, useRef } from 'react';
import { hooks } from '../store';
import type { FitLayout } from './index';
import { daylight } from './outside.tsx';
import './bus.css';

/** A ride's timetable (ms into a bus's visit to a stop: 0 = starting in from the right edge): IN to fly in, the doors
 *  open at OPEN, the rider is on at BOARD, the doors shut at SHUT, and it is drawn until GONE (off the edge by then, the
 *  front yard's long road too). The rider's screen goes dark at FADE (from when the ride began) and they are at the
 *  other end by DEPART: the other end's bus starts in IN before that, so it is stood there when they come in, and it
 *  waits HOLD more before its doors shut and it goes. */
export const RIDE = { IN: 450, OPEN: 380, BOARD: 560, SHUT: 800, GONE: 2700, FADE: 600, DEPART: 900, HOLD: 700 };

export type Ride = { by: string; from: string; to: string; at: number };
/** The rides heard of in the last minute, each with when its bus started in to the stop it leaves from (this page's
 *  clock): when it was heard, less the `lead` the rider's page sent (how far into its visit the bus they are getting
 *  on already was: another rider's bus still at the stop, or the front yard's bus on its round). */
export const rides: Ride[] = [];
hooks.fit.push((d) => {
  if (d?.id !== 'bus' || d.op !== 'ride' || typeof d.by !== 'string' || typeof d.from !== 'string' || typeof d.to !== 'string') return;
  const t = Date.now(), lead = Math.max(0, Math.min(RIDE.SHUT - 400, Number(d.lead) || 0));
  while (rides.length && t - rides[0].at > 60_000) rides.shift();
  rides.push({ by: d.by, from: d.from, to: d.to, at: t - lead });
});

/** A scene's own bus, if it has one about (the front yard's, on its round: street.tsx): how far into a visit to the stop
 *  it is (ms, on RIDE's timetable), or null if it is not coming in or stood there with time to get on. */
export const stopBus: Record<string, () => number | null> = {};
/** How far into a visit the bus somebody calling it at this stop just now would get on is: a bus already here for
 *  somebody else, with its doors not about to shut (one bus, everybody on it), or the scene's own; else 0, a new one. */
export function leadFor(scene: string, t = Date.now()) {
  const b = busAt(scene, t);
  if (b && b.e < RIDE.SHUT - 500) return b.e;
  return stopBus[scene]?.() ?? 0;
}

/** The bus at a scene just now, if one is on a ride there: which ride, and how far into its visit (ms, 0 = starting in).
 *  (Two riders on one bus have the same visit: the latest ride stands for it.) */
export function busAt(scene: string, t = Date.now()): { ride: Ride; e: number } | null {
  for (let k = rides.length - 1; k >= 0; k--) {
    const r = rides[k];
    if (r.from === scene && t - r.at >= 0 && t - r.at < RIDE.GONE) return { ride: r, e: t - r.at };
    if (r.to === scene) { const e = arrivingAt(t - r.at); if (e >= 0 && e < RIDE.GONE) return { ride: r, e }; }
  }
  return null;
}

/** How far into its visit the bus at the far end of a ride is, `since` ms after the ride began: in from the right to
 *  be stood at the stop at DEPART, and HOLD there (the visit's clock stopped) before it goes on as any other visit. */
export function arrivingAt(since: number) {
  const s = since - (RIDE.DEPART - RIDE.IN);
  return s < RIDE.IN ? s : RIDE.IN + Math.max(0, s - RIDE.IN - RIDE.HOLD);
}

/** Somebody's own ride from a scene, the latest (for their page to go dark on time). */
export const myRide = (id: string, from: string) => { for (let k = rides.length - 1; k >= 0; k--) if (rides[k].by === id && rides[k].from === from) return rides[k]; return null; };

/** Whether somebody is out of sight on the bus in this scene just now: got on and not yet gone, or not yet got off. */
export function onBus(id: string, scene: string, t = Date.now()) {
  for (let k = rides.length - 1; k >= 0; k--) {
    const r = rides[k];
    if (r.by !== id) continue;
    if (r.from === scene && t - r.at > RIDE.BOARD && t - r.at < RIDE.DEPART + 20_000) return true;
    if (r.to === scene && t - r.at < RIDE.DEPART + 100) return true;
  }
  return false;
}

/** Where the bus is in a visit to a stop (ms in), as how far short of the stop it is (dots, + still to come, - gone
 *  past), for a run of `run` dots in from the edge: flying in and braking hard to a stop, stood there, then away to the
 *  left, gathering speed (past the left edge of the front yard's long road in well under two seconds). */
export function busOffset(e: number, run: number) {
  if (e < RIDE.IN) { const p = 1 - e / RIDE.IN; return run * p * p * p; }
  if (e < RIDE.SHUT + 60) return 0;
  const s = (e - RIDE.SHUT - 60) / 1000;
  return -(420 * s * s + 120 * s);
}
/** The other way: how far into its visit (ms) a bus `off` dots short of the stop, coming in, is. */
export const visitAt = (off: number, run: number) => RIDE.IN * (1 - Math.cbrt(Math.max(0, Math.min(1, off / run))));
/** Whether the bus's doors are open (ms into its visit). */
export const doorsOpen = (e: number) => e >= RIDE.OPEN && e < RIDE.SHUT;

// The bus's picture, its door and its headlamp's height (the front yard's: client/public/basement/street/bus.png, nose left).
const BUS_W = 150, BUS_H = 72, DOOR = [21, 17, 14, 41], LAMP = 51;

/** The bus at a stop that is not the front yard's: on the scene's road (things.busLane, the y of its wheels; else just
 *  below the stop), in from the right, its door at the stop (the scene's way out, stairs.foot), away off the left.
 *  Drawn in front of whoever is stood at the stop, its headlamps on after dark. */
export function BusRun({ fit, mini }: { fit: FitLayout; mini: boolean }) {
  const node = useRef<HTMLElement>(null), door = useRef<HTMLElement>(null), lamp = useRef<HTMLElement>(null);
  useEffect(() => {
    const el = node.current, dr = door.current, lp = lamp.current;
    if (!el || !dr || !lp) return;
    const foot = fit.stairs.foot, lane = Number(fit.things.busLane) || foot.y + 37;
    const stopX = foot.x - DOOR[0] - DOOR[2] / 2, top = lane - BUS_H + 1, run = fit.w + 10 - stopX;
    let raf = 0, shown = false;
    const step = () => {
      raf = requestAnimationFrame(step);
      const b = busAt(fit.id);
      const x = b ? stopX + busOffset(b.e, run) : 0;
      if (!b || x < -BUS_W - 20) { if (shown) { shown = false; el.style.display = 'none'; } return; }
      if (!shown) { shown = true; el.style.display = ''; const night = 1 - daylight(new Date()); lp.style.opacity = night > 0.35 ? String(Math.min(1, (night - 0.35) * 2)) : '0'; }
      el.style.transform = `translate(${x.toFixed(1)}px, ${top}px)`;
      dr.style.opacity = doorsOpen(b.e) ? '1' : '0';
    };
    el.style.display = 'none';
    el.style.zIndex = String(Math.round(lane));
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [fit, mini]);
  return (
    <i className="bus-run" ref={node} style={{ width: BUS_W, height: BUS_H }} aria-hidden>
      <i className="bus-run-pic" />
      <i className="bus-run-lamp" ref={lamp} style={{ top: LAMP - 6 }} />
      <i className="bus-run-door" ref={door} style={{ left: DOOR[0], top: DOOR[1], width: DOOR[2], height: DOOR[3] }} />
    </i>
  );
}
