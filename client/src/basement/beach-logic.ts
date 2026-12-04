// The beach's rules and numbers, the same on the page (./beach.tsx) and the server (server/basement/beach.ts): the
// sandcastle (kicked over, and back again) and the tide, the bonfire's burning, the volleyball match (the court, the
// ball's flight, what makes a good touch), and the shape of the state the server sends.
// No DOM here.
import { LAYOUT } from './beach.gen.ts';
import { houseFormat } from '../clock.ts';

export const ID = 'beach';
const T = LAYOUT.things as Record<string, any>;

// ── the hour, on the house's clock (the house's clock, as every outdoor scene's daylight is) ──
const EASTERN = () => houseFormat('beach-logic1', { hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }, 'en-US');
/** The hour and minute on the house's clock at `t` (ms). */
export function eastern(t: number): { h: number; m: number } {
  const p = EASTERN().formatToParts(new Date(t));
  return { h: Number(p.find((q) => q.type === 'hour')?.value ?? 12) % 24, m: Number(p.find((q) => q.type === 'minute')?.value ?? 0) };
}

// ── the sandcastle ──
// One grand castle stands by the tide line. Anybody may kick it over; it lies flat for a while and then is built back
// up, a stage at a time, by nobody in particular (2026-11-24: the building game is gone, the castle stays).
export const STAGES = ['nothing', 'a mound of sand', 'a big heap', 'a packed base', 'low walls', 'battlements', 'two towers',
  'four towers', 'a keep', 'a keep with windows', 'flags flying', 'a moat dug round it', 'a moat full of water',
  'shells all over it', 'a gate and banners', 'a grand castle with a spire'] as const;
export const TOP_STAGE = STAGES.length - 1;
/** How near the castle one must be stood to kick it over, in dots from its foot. */
export const CASTLE_REACH = 34;
/** After a kick: flat for FLAT_MS, then back up a stage every GROW_MS. */
export const FLAT_MS = 150_000;
export const GROW_MS = 4_000;
/** The castle's stage at `t`, kicked over at `down` (0: never, or long since back). */
export function castleStage(down: number, t: number): number {
  if (!down) return TOP_STAGE;
  const e = t - down - FLAT_MS;
  return e < 0 ? 0 : Math.min(TOP_STAGE, 1 + Math.floor(e / GROW_MS));
}
/** It can be kicked over once it is a castle again (walls up). */
export const KICKABLE = 4;

// ── the tide ──
/** The tide comes in once a day, through this hour on the house's clock (4 pm): it rises for the first TIDE_RISE minutes,
 *  stays up, and goes out over the last TIDE_RISE (the sea's own show: it leaves the castle be). */
export const TIDE_HOUR = 16;
export const TIDE_RISE = 12;
/** How far in the tide is at `t`: 0 out, 1 right up (over the castle's plot). */
export function tideAt(t: number, hourOverride?: number): number {
  const { h, m } = eastern(t);
  const hh = hourOverride ?? h;
  if (hh !== TIDE_HOUR) return 0;
  const mm = hourOverride != null ? 30 : m;
  return Math.max(0, Math.min(1, mm / TIDE_RISE, (60 - mm) / TIDE_RISE));
}
/** How many dots further up the beach the water comes at the top of the tide. */
export const TIDE_UP = 30;

// ── the bonfire ──
/** Lit, it burns for LIGHT_MS; each armful of driftwood thrown on gives it ADD_MS more, up to MAX_MS ahead; out, its
 *  embers glow for EMBER_MS. */
export const LIGHT_MS = 20 * 60_000;
export const ADD_MS = 5 * 60_000;
export const MAX_MS = 45 * 60_000;
export const EMBER_MS = 120_000;
export const WOOD_EVERY = 15_000;
export type Fire = { lit: boolean; litAt: number; until: number; outAt: number };
export const burning = (f: Fire, now: number) => f.lit && now < f.until;

// ── the volleyball ──
// A match, one or two a side, played the way the tennis court's is: each player's page runs them about their own half
// (W A S D, or a click on it) and says where they are; the server keeps the ball. Each flight is its start (where from,
// how high, where to, when, how long) and where the ball is at any moment follows from that (ballAt), the same on every
// page and on the server. A touch is judged on the ball as it was when the click was made: how near the player stood to
// the spot under the ball (the server's own record of where they were), and how high the ball was (best at waist
// height, SWEET). A good touch goes where it was aimed (a click on their side: anywhere over there), a poor one wanders
// and may find the net. With two a side, a click on one's own side sets the ball up for a partner (once a side: the
// second touch must go over). Rally scoring: a point every rally, first to TO by two; the side that wins it serves.
export type Flight = { st: 'air'; x0: number; y0: number; h0: number; x1: number; y1: number; t0: number; dur: number; peak: number; by: string; side: 0 | 1; net?: boolean; set?: boolean };
export type Ball = { st: 'rest'; x: number; y: number } | Flight;
export const COURT = T.court as { x0: number; y0: number; x1: number; y1: number; net: number; posts: number[]; netH: number };
export const BALL0 = T.ball0 as number[];
/** Which side of the net a place is on: 0 the far (top) side, 1 the near. */
export const sideOf = (y: number): 0 | 1 => (y < COURT.net ? 0 : 1);
export const REACH = 17;
export const HMAX = 26;
export const SWEET = [6, 13] as const;
/** Hands' height, where a touch or a serve leaves them. */
export const HAND = 14;
/** How fast a player runs (dots a second). */
export const RUN = 78;
/** First to this many points, by two (and the first to CAP wins outright). */
export const TO = 11, CAP = 15;
export const matchWon = (a: number, b: number) => (Math.max(a, b) >= TO && Math.abs(a - b) >= 2) || Math.max(a, b) >= CAP;
/** Where each side's two players stand to begin with (one alone takes the first). */
export const SPOTS = [[{ x: 372, y: COURT.y0 + 18 }, { x: 418, y: COURT.y0 + 18 }], [{ x: 372, y: COURT.y1 - 14 }, { x: 418, y: COURT.y1 - 14 }]];
/** Where a side serves from: behind its baseline, in the middle. */
export const serveSpot = (side: 0 | 1) => ({ x: (COURT.x0 + COURT.x1) / 2, y: side === 0 ? COURT.y0 - 8 : COURT.y1 + 8 });
/** A place kept to a side's half (and a little out past its lines: one may chase a ball). */
export function clampTo(side: 0 | 1, x: number, y: number) {
  return {
    x: Math.max(COURT.x0 - 14, Math.min(COURT.x1 + 14, x)),
    y: side === 0 ? Math.max(COURT.y0 - 12, Math.min(COURT.net - 7, y)) : Math.max(COURT.net + 7, Math.min(COURT.y1 + 12, y)),
  };
}
export function ballAt(b: Ball, t: number): { x: number; y: number; h: number; u: number } {
  if (b.st === 'rest') return { x: b.x, y: b.y, h: 0, u: 1 };
  const u = Math.max(0, Math.min(1, (t - b.t0) / b.dur));
  return { x: b.x0 + (b.x1 - b.x0) * u, y: b.y0 + (b.y1 - b.y0) * u, h: b.h0 * (1 - u) + b.peak * 4 * u * (1 - u), u };
}
/** How good a touch is (0 to 1) by the ball's height when it was met. */
export function bumpQuality(h: number): number {
  if (h >= SWEET[0] && h <= SWEET[1]) return 1;
  const off = h < SWEET[0] ? SWEET[0] - h : h - SWEET[1];
  return Math.max(0, 1 - off / (h < SWEET[0] ? 6 : 13));
}
/** Whether the ball can be met at all just now (coming down, low enough, not yet down). */
export const bumpable = (p: { h: number; u: number }) => p.u >= 0.45 && p.u < 1 && p.h <= HMAX;
/** Where a side's half is, for aiming a ball into it. */
export function half(side: 0 | 1) {
  return side === 0 ? { x0: COURT.x0 + 6, x1: COURT.x1 - 6, y0: COURT.y0 + 6, y1: COURT.net - 10 } : { x0: COURT.x0 + 6, x1: COURT.x1 - 6, y0: COURT.net + 10, y1: COURT.y1 - 6 };
}
/** Whether a ball down at (x, y) is in (on the lines is in). */
export const inCourt = (x: number, y: number) => x >= COURT.x0 - 1 && x <= COURT.x1 + 1 && y >= COURT.y0 - 1 && y <= COURT.y1 + 1;
export type VMatch = {
  id: number;
  /** The points, side 0's and side 1's. */
  pts: [number, number];
  /** Who serves, and from which side; each side's serves go round its players in turn (srvAt: whose turn next). */
  srv: string; srvSide: 0 | 1; srvAt: [number, number];
  phase: 'serve' | 'rally' | 'point' | 'over';
  until?: number; winner?: 0 | 1;
  /** Times over the net this rally; touches this side has had; who touched it last. */
  rally: number; touches: number; last: string;
  best: number;
  /** The call on the point just played, where the ball was, and which side it went to. */
  call?: { text: string; x: number; y: number; at: number; to: 0 | 1 };
};
export type Volley = { sides: [string[], string[]]; match: VMatch | null };

// ── what the server sends ──
export type Records = {
  /** The longest volleyball rally (times over the net in one point), with the names of those in it. */
  rally: { n: number; names: string[]; at: number } | null;
  /** Volleyball matches won and lost, by each person. */
  vb: Record<string, { name: string; w: number; l: number }>;
};
export const newRecords = (): Records => ({ rally: null, vb: {} });
export type Beach = {
  now: number;
  fire: Fire;
  /** When the castle was last kicked over (0: never), and by whom. */
  castle: { down: number; by: string };
  /** How far in the tide is (0 to 1), by the server's reading of the hour. */
  tide: number;
  ball: Ball;
  vb: Volley;
  rec: Records;
  last: string; lastAt: number;
  whistle: { by: string; at: number } | null;
};

// ── in the water: how deep one stands, by where ──
/** The sea's still edge at x (scripts/basement/beach.py shore()). */
export const SHORE = (T.sea.shore as number[]);
export const PIER = T.pier as number[];
export function onPier(x: number, y: number) { return x >= PIER[0] - 2 && x <= PIER[2] + 2 && y <= PIER[3]; }
/** How many dots of a person standing at (x, y) are under the water (0 on the sand): to the knee in the shallows, to
 *  the shoulders out past the floats' first few yards. `tideUp` raises the sea's edge. */
export function depthAt(x: number, y: number, tideUp = 0): number {
  if (onPier(x, y)) return 0;
  const s = (SHORE[Math.max(0, Math.min(SHORE.length - 1, Math.round(x)))] ?? 98) + tideUp;
  const d = s - y;                                      // how far out from the edge
  if (d <= 0) return 0;
  if (d < 16) return Math.round(2 + d * 0.6);            // wading: to the shins, then the knees
  if (d < 40) return Math.min(19, Math.round(12 + (d - 16) * 0.45));   // to the waist, then the chest
  return 19;                                             // swimming: head and shoulders
}
/** How the room draws somebody that deep: lowered a little (no more than 4, or their shoulders go under too) and cut off at
 *  the water. Where the water meets them: `y - 4 + dy - d` (beach.tsx's ripples). */
export const waterBody = (d: number) => ({ dy: Math.min(4, Math.round(d * 0.3)), clip: 7 + d });
