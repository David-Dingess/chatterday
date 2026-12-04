// The front yard's numbers and rules, shared by the server (server/basement/street.ts decides everything) and the page
// (client/src/basement/street.tsx draws it). No DOM in here.
//
// Hoops: three spots chalked in the street under the hoop at the end of the drive, each further out. Click the hoop
// from one and a marker starts swinging across a bar over your head, from one end to the other and back, at a speed
// and from a point the server picks; click again to let go. Where the marker is when you let go is the shot: dead in
// the middle is pure, off to the left is short, off to the right is long. The further out the spot, the quicker the
// swing and the narrower the middle that goes in. A make scores 1, 2 or 3 by the spot, and every make in a run quickens
// the swing and narrows the middle a little more, with no cap, so a run always ends: an easy spot is slow to score on,
// a far one quick but soon too hard, and moving between spots mid-run is the game. The record is the most points in one
// run. The server reads the marker from its own copy of the swing (marker() below), so the page only says when it let go.

export const ID = 'street';

/** The spots, nearest first: what each is called, how long one sweep of the marker takes there (ms, end to end), and
 *  how far either side of the middle still goes in (of the bar's half-width, 1). */
export const SPOTS = [
  { name: 'the close spot', short: 'close', sweep: 1150, window: 0.3, flight: 640, pts: 1 },
  { name: 'the free-throw line', short: 'free throw', sweep: 900, window: 0.2, flight: 780, pts: 2 },
  { name: 'downtown', short: 'downtown', sweep: 720, window: 0.12, flight: 960, pts: 3 },
] as const;

/** Each make in a run quickens the swing by RUN_QUICKEN and narrows the middle by RUN_NARROW (both compounding, no cap
 *  on the run, only on how far they go: SPEED_MAX times as quick, NARROW_MIN as wide). By the twentieth make at the close
 *  spot its window is as short as downtown's is at the start of a run (about 85 ms). */
export const RUN_QUICKEN = 1.035, RUN_NARROW = 0.965, SPEED_MAX = 2.6, NARROW_MIN = 0.3;
/** How the swing goes for somebody `run` makes into a run: its speed and its window, as multiples of the spot's own. */
export const runFeel = (run: number) => ({ speed: Math.min(SPEED_MAX, RUN_QUICKEN ** run), win: Math.max(NARROW_MIN, RUN_NARROW ** run) });
/** How long a swing may run before it is dropped (ms), and the time after a shot before the next can be lined up. */
export const AIM_MS = 9000, AFTER_MS = 1700;

/** A swing: who, from which spot, when it started (server time), its speed (sweeps a sweep-length, times this),
 *  where along its back-and-forth it started (0 to 2) and how wide its window is (of the spot's own, 1 = all of it). */
export type Aim = { by: string; spot: number; t0: number; speed: number; phase: number; win?: number };

/** Where the marker is (-1 the left end, 1 the right, 0 the middle) `ms` after the swing began. It runs at an even
 *  speed end to end, so no point of it can be waited on. */
export function marker(a: Pick<Aim, 'spot' | 'speed' | 'phase'>, ms: number): number {
  const sweep = SPOTS[a.spot]?.sweep ?? 900;
  const u = (((ms / sweep) * a.speed + a.phase) % 2 + 2) % 2;
  return u < 1 ? -1 + 2 * u : 3 - 2 * u;
}

/** How a shot ends: in clean, in off the rim, rolled round and out, off the front of the rim (short), off the back
 *  of it or the board (long), or nothing at all. */
export type Outcome = 'swish' | 'rattle' | 'rimout' | 'short' | 'long' | 'board' | 'air';
export const MADE: Record<Outcome, boolean> = { swish: true, rattle: true, rimout: false, short: false, long: false, board: false, air: false };
export type Shot = { by: string; spot: number; at: number; out: Outcome; side: number; m: number; streak: number; pts: number; id: number };

/** What a shot did, said for everybody. */
export const SAY: Record<Outcome, string> = {
  swish: 'Swish!', rattle: 'In off the rim.', rimout: 'In and out!', short: 'Front rim.', long: 'Off the back iron.', board: 'Off the backboard.', air: 'Airball!',
};
/** And the word that pops up over the hoop. */
export const WORD: Record<Outcome, string> = { swish: 'SWISH!', rattle: 'IN!', rimout: 'IN AND OUT', short: 'SHORT', long: 'LONG', board: 'BRICK', air: 'AIRBALL' };

export type Hoops = {
  aim: Aim | null; shot: Shot | null; streak: Record<string, number>; pts: Record<string, number>;
  last: string; lastAt: number; now: number;
};
