// The motel pool's numbers and rules, shared by the page (client/src/basement/motel.tsx) and the server
// (server/basement/motel.ts). No DOM here.
import { houseFormat } from '../clock.ts';

export const ID = 'motel';

export type Motel = {
  now: number;
  /** whether the sign's NO is lit (switched at the office) */
  no: boolean;
};

/** The pool: a wide oval with a bite out of its near side (as scripts/basement/motel.py draws it). Under 1: in it. */
export function kidneyD(pool: { c: number[]; bite: number[] }, x: number, y: number) {
  const [cx, cy, rx, ry] = pool.c, [bx, by, brx, bry] = pool.bite;
  const a = Math.hypot((x - cx) / rx, (y - cy) / ry);
  const b = 2 - Math.hypot((x - bx) / brx, (y - by) / bry);
  const k = 0.35, h = Math.max(k - Math.abs(a - b), 0) / k;
  return Math.max(a, b) + (h * h * k) / 4;
}

/** Where a ring drifts at time t round its middle (each in its own slow loop). */
export function ringAt(c: number[], k: number, t: number): [number, number] {
  const s = t / 1000;
  return [c[0] + 9 * Math.sin(s / 7.3 + k * 2.1) + 3 * Math.sin(s / 2.9 + k), c[1] + 4 * Math.sin(s / 5.1 + k * 1.3) + 1.5 * Math.cos(s / 3.3 + k)];
}

const EASTERN_H = () => houseFormat('motel-logic1', { hour: 'numeric', hour12: false }, 'en-US');
/** Whether it is night out (the house's clock), for the night swim. */
export function nightAt(t: number) {
  const h = Number(EASTERN_H().format(new Date(t))) % 24;
  return h >= 21 || h < 5;
}

/** What the clerk says when somebody rings the office bell (nobody ever comes). */
export const CLERK = [
  'A voice from the back: "Be right with you!"',
  'A television laughs somewhere behind the office.',
  '"We got ice, we got towels, we got no lifeguard."',
  '"Checkout is eleven. Pool closes when I fall asleep."',
  'Nobody comes. A fan turns slowly behind the counter.',
  '"If it\'s about the ice machine, it does that."',
  '"No diving. And that means you."',
  'A cat looks at you through the window and goes back to sleep.',
];
/** What is heard through a room's door when somebody knocks. */
export const KNOCKS = [
  '"Housekeeping? We said no housekeeping!"',
  'The curtain twitches. Nobody answers.',
  '"Not now, Darlene."',
  'A television turned up louder.',
  '"Who is it?" ... silence.',
  'Snoring.',
  '"If that\'s the pizza, leave it by the door."',
  'A dog barks once, then thinks better of it.',
];
