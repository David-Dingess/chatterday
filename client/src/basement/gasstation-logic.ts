// The gas station's numbers and rules, shared by the page (client/src/basement/gasstation.tsx) and the server
// (server/basement/gasstation.ts). No DOM here.
//
// Stop the pump on $20.00: four nozzles (two islands, a dispenser each, a hose either side). Take one and squeeze: after
// the clunk the dollars run up fast, the flow surging and easing a little as a real pump's does (each fill its own pace,
// picked when the nozzle is lifted, and kept on the server: the page is sent where the dollars are a few times a second
// and runs on between). Let go to stop: that is the whole of it, and the fill is scored the moment you let go. Dead on
// $20.00 is the prize: perfect stops are kept per person, and the closest miss (within NEAR), with names.
//
// Scratch-offs: three free tickets a day each from the clerk (the day by the house's clock). The server decides the ticket
// when it is handed over (match three amounts to win that amount); the page scratches the silver off to show it.
//
// The slushie machine: three drums; click one for a full cup of that flavour, and drink it. Three sips too quick and it
// is brain freeze, said over you for everybody.
import { houseFormat } from '../clock.ts';
export const ID = 'gasstation';

// ── the pump ──
export const PUMPS = 4;
/** The prize: $20.00, in cents. */
export const TARGET = 2000;
/** The pump shuts itself off here (cents), or after FLOW_MAX ms of squeezing. */
export const CUTOFF = 4500;
export const FLOW_MAX = 14_000;
/** The clunk before anything flows, and how long the flow takes to come up to its pace (ms). */
export const CLUNK = 340, RAMP = 620;
/** Price per gallon, in tenths of a cent (3.499): for the gallons on the display. */
export const PPG = 3499;
/** Each fill's pace and surge, picked when the nozzle is lifted: r cents a ms, a its surge (a share of r), p its period
 *  in ms, ph where in it the flow starts. */
export type Flow = { r: number; a: number; p: number; ph: number };
export const FLOW_R: [number, number] = [0.46, 0.58];
export const FLOW_A: [number, number] = [0.08, 0.17];
export const FLOW_P: [number, number] = [800, 1500];
const STEP = 4;
/** How many cents have gone in `ms` after the squeeze (the same sum on the page and the server). */
export function pumped(f: Flow, ms: number): number {
  if (!(ms > CLUNK)) return 0;
  let sum = 0;
  const end = Math.min(ms, FLOW_MAX) - CLUNK;
  for (let t = 0; t < end; t += STEP) {
    const dt = Math.min(STEP, end - t), u = t + dt / 2;
    const up = Math.min(1, u / RAMP);
    sum += f.r * up * (1 + f.a * Math.sin((2 * Math.PI * u) / f.p + f.ph)) * dt;
  }
  return Math.min(CUTOFF, Math.floor(sum));
}
/** When the flow will reach the cut-off (ms after the squeeze), for the server's tick. */
export function cutoffAt(f: Flow): number {
  for (let ms = CLUNK; ms < FLOW_MAX; ms += 50) if (pumped(f, ms) >= CUTOFF) return ms;
  return FLOW_MAX;
}
/** A miss only counts as near (the closest-miss record) within this many cents of $20.00. */
export const NEAR = 100;
/** How far off the server's own clock a squeeze or a let-go may say it was made (a slow line), early and late. */
export const LAG_BEHIND = 250, LAG_AHEAD = 60;
/** A nozzle left lifted with nothing happening is hung back up after this; a result is shown over the pump this long. */
export const IDLE_MS = 90_000, SHOW_MS = 9_000;
/** How often the server tells the pages where a running pump's dollars are (ms). */
export const SYNC_MS = 120;

export type PumpPhase = 'ready' | 'flow' | 'done';
/** A pump as the pages see it: no flow (that stays on the server, so no page can work out the exact moment); while it
 *  runs, `c` cents at `cat` going up at `cr` cents a ms, for the page to run on from. */
export type Pump = {
  by: string; name: string; phase: PumpPhase; t0: number; cents: number; last: number; at: number; c: number; cr: number; cat: number;
  /** done: how it came out */
  res?: 'perfect' | 'under' | 'over';
};
export type PumpRow = { name: string; perfect: number; fills: number; best: number };
export type Miss = { uid: string; name: string; cents: number; at: number };
export type PumpEnd = { k: number; by: string; name: string; cents: number; res: 'perfect' | 'under' | 'over'; at: number; closest: boolean };

export const money = (c: number) => `$${(Math.max(0, c) / 100).toFixed(2)}`;
export const gallons = (c: number) => ((c * 10) / PPG).toFixed(3);
/** How far off $20.00, in words ('3 cents under', 'a cent over'). */
export function offBy(c: number): string {
  const d = c - TARGET, n = Math.abs(d);
  if (!d) return 'dead on';
  const amt = n >= 100 ? money(n) : n === 1 ? 'a cent' : `${n} cents`;
  return `${amt} ${d < 0 ? 'under' : 'over'}`;
}

// ── scratch-offs ──
export const FREE_TICKETS = 3;
/** The amounts on a ticket (dollars), and how often a ticket wins each (out of ODDS_OF). */
export const PRIZES: [number, number][] = [[1, 2300], [2, 1100], [5, 600], [10, 240], [20, 100], [50, 38], [100, 12], [500, 6], [10_000, 4]];
export const ODDS_OF = 10_000;
export const JACKPOT = 10_000;
export const AMOUNTS = PRIZES.map(([d]) => d);
export const amountWord = (d: number) => (d >= JACKPOT ? 'JACKPOT' : `$${d}`);
export type Ticket = { id: number; by: string; cells: number[]; prize: number; at: number; done: boolean };
export type Winnings = { name: string; won: number; tickets: number; best: number };
/** The day, by the house's clock ('2026-11-23'): three free tickets each a day. */
export const dayOf = (t: number) => houseFormat('gasstation-logic1', { year: 'numeric', month: '2-digit', day: '2-digit' }, 'en-CA').format(new Date(t));
/** Whether nine cells hold three of one amount (the prize), and which. */
export function tripleOf(cells: number[]): number {
  const n = new Map<number, number>();
  for (const c of cells) n.set(c, (n.get(c) ?? 0) + 1);
  for (const [c, k] of n) if (k >= 3) return c;
  return 0;
}

// ── the slushie machine ──
export const FLAVOURS: { key: string; name: string; col: string; hi: string }[] = [
  { key: 'blue', name: 'Blue raspberry', col: '#2a7cf0', hi: '#7ab8ff' },
  { key: 'cherry', name: 'Cherry', col: '#e0263c', hi: '#ff7a8a' },
  { key: 'lime', name: 'Lime', col: '#4ccc3a', hi: '#a8f08a' },
];
export const isFlavour = (k: unknown): k is string => typeof k === 'string' && FLAVOURS.some((f) => f.key === k);
export const FLAV = Object.fromEntries(FLAVOURS.map((f) => [f.key, f]));
/** Layers in a cup (all one flavour); sips are a layer each. */
export const CUP = 6;
/** Three sips inside this long is brain freeze, which lasts FREEZE_MS (no sipping till it passes). */
export const FREEZE_WINDOW = 2600, FREEZE_N = 3, FREEZE_MS = 5000;
/** A cup nobody has touched for this long is thrown away. */
export const CUP_MS = 30 * 60_000;
export type Cup = { layers: string[]; sips: number[]; freeze: number; at: number };
/** How far from a thing somebody may be and still use it (dots, from where the page says they stand). */
export const REACH = 34;
/** A person's place the page reports with a request: [x, y], each finite and in the scene. */
export const near = (p: unknown, x: number, y: number, r = REACH) => Array.isArray(p) && p.length === 2 && p.every((v) => typeof v === 'number' && Number.isFinite(v)) && Math.hypot((p[0] as number) - x, (p[1] as number) - y) <= r;

// ── the payphone ──
/** It rings now and then (a gap picked in RING_GAP ms) for RING_MS, while anybody is here. */
export const RING_GAP: [number, number] = [70_000, 200_000];
export const RING_MS = 16_000;
export type Ring = { at: number; until: number; by: string; name: string };

export type Station = {
  now: number; pumps: (Pump | null)[]; club: Record<string, PumpRow>; closest: Miss | null;
  wins: Record<string, Winnings>; jackpot: { name: string; at: number } | null; used: Record<string, number>; day: string;
  cups: Record<string, Cup>; ring: Ring | null; pets: number;
};
