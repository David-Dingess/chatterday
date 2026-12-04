// The drive-in (scripts/basement/drivein.py draws it; client/src/basement/drivein.tsx is the page; the numbers both
// share are in client/src/basement/drivein-logic.ts).
//
// The server keeps the programme and its clock: which feature is showing and when it began, so every page shows the
// same frame of it; after each feature a short intermission, then the next in turn. (Somebody's screen share goes up on
// the screen in place of the reel: that is the page's, from presence.)
//
// From a car: the horn and the headlamps (everybody sees and hears them), and popcorn at the screen. Each person is held
// to one of those every so often.
//
// Nothing is kept: a restart starts the programme afresh.
import { CYCLE_MS, FEATURES, HONK_GAP, inTurn, POP_GAP } from '../../client/src/basement/drivein-logic.ts';
import type { DriveIn, Show } from '../../client/src/basement/drivein-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { LAYOUT } from '../../client/src/basement/drivein.gen.ts';

/** Each car's seats (to hold a horn to whoever sits in that car), and how long a bucket of popcorn lasts (the drink's
 *  half hour). */
const CAR_SEATS = ((LAYOUT.things as { cars: { seats: number[] }[] }).cars).map((c) => new Set(c.seats));
const BUCKET_MS = 30 * 60_000;

let out: FitOut | null = null;
let show: Show = { reel: 0, at: 0, n: 0 };
/** Who is here (as of the last tick), and who is sat watching: kept here, for playing() (which must never ask
 *  out.present()). */
let here = new Set<string>();
const watching = new Set<string>();
/** The seat each watcher said they sat down in, and when each person took a bucket of popcorn from the machine. */
const seatOf = new Map<string, number>();
const bucket = new Map<string, number>();
const lastHonk = new Map<string, number>();
const lastPop = new Map<string, number>();
let lastTold = 0;

function state(): DriveIn {
  return { show, now: Date.now() };
}
function tell() { lastTold = Date.now(); out?.all({ state: state() }); }
const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : NaN);

/** On to the next showing: the next feature in turn. */
function advance(now: number) {
  const at = now - show.at > CYCLE_MS * 2 ? now : show.at + CYCLE_MS;
  show = { reel: inTurn(show.reel), at, n: show.n + 1 };
}

function tick() {
  if (!out) return;
  const now = Date.now();
  here = new Set(out.present());
  for (const uid of [...watching]) if (!here.has(uid)) { watching.delete(uid); seatOf.delete(uid); }
  for (const [uid, at] of bucket) if (now - at > BUCKET_MS) bucket.delete(uid);
  let changed = false;
  if (now >= show.at + CYCLE_MS) { advance(now); changed = true; }
  if (changed || now - lastTold > 20_000) tell();
}

function message(uid: string, d: Record<string, unknown>) {
  if (!out) return;
  const now = Date.now();
  if (d.op === 'watch') {                                       // sat down to watch, or got up (taken from anyone: leaving clears it)
    const seat = num(d.seat);
    if (d.on === true && out.present().includes(uid)) {
      watching.add(uid);
      if (Number.isInteger(seat) && seat >= 0 && seat < LAYOUT.seats.length) seatOf.set(uid, seat); else seatOf.delete(uid);
    } else { watching.delete(uid); seatOf.delete(uid); }
    return;
  }
  if (!out.present().includes(uid)) return;                     // (only somebody here, online)
  here.add(uid);
  switch (d.op) {
    case 'bucket': {                                            // a bucket of popcorn from the machine
      bucket.set(uid, now);
      return;
    }
    case 'honk': case 'flash': {
      const car = num(d.car);
      if (!Number.isInteger(car) || car < 0 || car >= CAR_SEATS.length) return;
      const s = seatOf.get(uid);
      if (s === undefined || !watching.has(uid) || !CAR_SEATS[car].has(s)) return;      // (only from a seat in that car)
      if (now - (lastHonk.get(uid) ?? 0) < HONK_GAP) return;
      lastHonk.set(uid, now);
      out.all({ op: d.op, car, by: uid, at: now });
      return;
    }
    case 'popcorn': {
      const x = num(d.x), y = num(d.y);
      if (!(x >= 0 && x <= 528 && y >= 0 && y <= 334)) return;
      if (now - (bucket.get(uid) ?? -Infinity) > BUCKET_MS) return;                         // (no popcorn, nothing to throw)
      if (now - (lastPop.get(uid) ?? 0) < POP_GAP) return;
      lastPop.set(uid, now);
      out.all({ op: 'popcorn', by: uid, x: Math.round(x), y: Math.round(y), at: now, seed: Math.floor(Math.random() * 1e6) });
      return;
    }
  }
}

const game: FitGame = {
  start(o) {
    out = o;
    show = { reel: Math.floor(Math.random() * FEATURES.length), at: Date.now(), n: 1 };
    setInterval(tick, 500).unref?.();
  },
  hello: () => state(),
  message,
  // (never out.present() here: the server asks this while it works out who is present)
  playing: (uid) => (watching.has(uid) && here.has(uid) ? { game: 'The drive-in', waiting: false, says: 'at the movies' } : null),
  going: () => FEATURES[show.reel]?.name ?? null,
};
export default game;
