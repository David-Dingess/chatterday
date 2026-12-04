// The drive-in's rules and numbers, the same on the page (./drivein.tsx) and the server (server/basement/drivein.ts):
// the programme (the feature reels and the intermission between them) and the shape of the state the server sends. No DOM here.

export const ID = 'drivein';

/** The features: each a little looping picture the page draws in code (drivein.tsx `REELS`). `marquee` is how the
 *  marquee's letters spell it. */
export const FEATURES = [
  { key: 'western', name: 'Dust Devils', marquee: 'DUST DEVILS', say: 'a western: a chase across the desert' },
  { key: 'creature', name: 'The Lake Thing', marquee: 'THE LAKE THING', say: 'a creature feature, in black and white' },
  { key: 'space', name: 'Rocket Ranger', marquee: 'ROCKET RANGER', say: 'a space serial: rockets and saucers' },
  { key: 'chase', name: 'Fast Lane', marquee: 'FAST LANE', say: 'a car chase through the city at night' },
  { key: 'romance', name: 'Moonlight Pier', marquee: 'MOONLIGHT PIER', say: 'a romance on a pier at sunset' },
] as const;
export type FeatureKey = (typeof FEATURES)[number]['key'];

// ── the programme ──
// One showing is a feature reel, then a short intermission (the dancing snacks), then the next feature in turn. Whenever
// somebody is sharing their screen, the share is on the screen in place of the reel (drivein.tsx); the programme keeps
// its time underneath.
export const REEL_MS = 50_000;
export const SNACK_MS = 8_000;
export const CYCLE_MS = REEL_MS + SNACK_MS;
/** The parts of a reel the page draws round its picture: the leader counting down, the title, THE END. */
export const LEADER_MS = 2_400;
export const TITLE_MS = 2_800;
export const END_MS = 2_600;

export type Show = { reel: number; at: number; n: number };
export type Phase = 'reel' | 'snack';
/** Where in its showing the programme is at server time t: the part, how far into it (ms), how far into the showing. */
export function phaseOf(show: Show, t: number): { phase: Phase; e: number; into: number } {
  const into = Math.max(0, t - show.at);
  if (into < REEL_MS) return { phase: 'reel', e: into, into };
  return { phase: 'snack', e: Math.min(SNACK_MS, into - REEL_MS), into };
}
/** The feature that follows `reel`. */
export const inTurn = (reel: number) => (reel + 1) % FEATURES.length;

/** What the server sends: the showing, and its clock. */
export type DriveIn = { show: Show; now: number };

// ── the horns, the headlamps and the popcorn ──
/** How often one person may honk, flash or throw (ms), as the server holds them to it. */
export const HONK_GAP = 1_500;
export const POP_GAP = 1_200;
/** How long a flash of headlamps lasts, and a handful of popcorn is in the air. */
export const FLASH_MS = 1_300;
export const POP_FLY = 1_000;
