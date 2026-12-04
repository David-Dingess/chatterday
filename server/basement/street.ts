// The front yard and street (scripts/basement/street.py draws it; client/src/basement/street.tsx is the page; the numbers
// are in client/src/basement/street-logic.ts).
//
// Hoops: one ball. Somebody stood on one of the three spots in the street asks to shoot ('aim'): if the ball is free
// the server starts a swing for them (its speed and the point it starts from picked here, a little quicker for every
// make in their run), and everybody sees the marker swinging over their head. They let go ('shoot', saying how long
// after the swing began, by their clock): the server checks that against its own clock, reads the marker from its own
// copy of the swing, and decides the shot from how far off the middle it was and how far out the spot is (with the
// odd one that rims out). The shot goes to everybody to be drawn; each person's run is kept while they are out here
// (it ends when they leave the street), and the achievements count makes and runs. No records are kept: the sprinkler,
// the mailbox and the chalk on the drive are scenery (2026-11-24).
//
// A swing nobody lets go of is dropped after AIM_MS, and a swing or a run belonging to somebody who has left is cleared
// in the tick.
import { AFTER_MS, AIM_MS, MADE, marker, runFeel, SAY, SPOTS } from '../../client/src/basement/street-logic.ts';
import { achieve } from '../achievements.ts';
import type { Aim, Hoops, Outcome, Shot } from '../../client/src/basement/street-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';

/** How far a page's "let go at" may be from the server's own reading of the swing: behind it (the click took a while
 *  to arrive) and ahead of it (its clock runs a little fast). Outside that, the server's own reading is used. */
const LAG_BEHIND = 400, LAG_AHEAD = 250;

let out: FitOut;
let aim: Aim | null = null;
let shot: Shot | null = null;
let shotId = 0;
const streak: Record<string, number> = {};
/** Points in each person's run so far (1, 2 or 3 a make, by the spot). */
const runPts: Record<string, number> = {};
let last = '', lastAt = 0;
let lastShotBy = '', lastShotAt = 0;

function state(): Hoops {
  return { aim, shot, streak: { ...streak }, pts: { ...runPts }, last, lastAt, now: Date.now() };
}
const tell = () => out.all({ state: state() });
const say = (s: string) => { last = s; lastAt = Date.now(); };

/** The shot, from where the marker was (m, -1 to 1) and the spot: in clean near the middle, in off the rim a little
 *  further out (now and then it rolls round and out), a coin toss on the edge of the window, and past it short (let go
 *  early) or long (late). */
export function decide(m: number, spot: number, rand: () => number = Math.random, win = 1): Outcome {
  const w = SPOTS[spot].window * win, e = Math.abs(m);
  if (e <= w * 0.45) return rand() < 0.04 ? 'rattle' : 'swish';
  if (e <= w) return rand() < 0.14 ? 'rimout' : 'rattle';
  if (e <= w * 1.6) { const r = rand(); return r < 0.25 ? 'rattle' : r < 0.8 ? 'rimout' : m < 0 ? 'short' : 'long'; }
  if (m < 0) return e > 0.72 ? 'air' : 'short';
  return e > 0.72 ? 'board' : 'long';
}

function message(uid: string, d: Record<string, unknown>) {
  const now = Date.now();
  if (!out.present().includes(uid)) return;                     // (only somebody out front, online)
  const who = out.nameOf(uid);
  switch (d.op) {
    case 'aim': {                                               // stood on a spot, asking for the ball
      const spot = Number(d.spot);
      if (!Number.isInteger(spot) || spot < 0 || spot >= SPOTS.length) return;
      if (aim && aim.by !== uid) { out.to(uid, { op: 'note', text: `${out.nameOf(aim.by)} has the ball.` }); return; }
      if (shot && now - shot.at < SPOTS[shot.spot].flight + AFTER_MS) return;          // (the last one is still bouncing)
      const feel = runFeel(streak[uid] ?? 0);
      aim = { by: uid, spot, t0: now, speed: (0.88 + Math.random() * 0.24) * feel.speed, phase: Math.random() * 2, win: Math.round(feel.win * 1000) / 1000 };
      return tell();
    }
    case 'drop': {                                              // put the ball down without shooting
      if (aim?.by !== uid) return;
      aim = null;
      return tell();
    }
    case 'shoot': {
      if (!aim || aim.by !== uid) return;
      const own = now - aim.t0, said = Number(d.ms);
      const ms = Number.isFinite(said) && said >= 0 && said <= own + LAG_AHEAD && said >= own - LAG_BEHIND ? said : own;
      const m = marker(aim, ms);
      const spot = aim.spot, o = decide(m, spot, Math.random, aim.win ?? 1);
      aim = null;
      let line = `${who}, from ${SPOTS[spot].name}: ${SAY[o]}`;
      if (MADE[o]) {
        achieve.count(uid, 'hoopsMakes');
        if (spot === SPOTS.length - 1) achieve.award(uid, 'hoopsDowntown');
        const run = (streak[uid] ?? 0) + 1, pts = (runPts[uid] ?? 0) + SPOTS[spot].pts;
        streak[uid] = run; runPts[uid] = pts;
        achieve.best(uid, 'hoopsRun', pts);
        if (run > 1) line += ` ${pts} points in the run.`;
      } else {
        const was = runPts[uid] ?? 0;
        streak[uid] = 0; runPts[uid] = 0;
        if (was >= 5) line += ` The run ends on ${was}.`;
      }
      shot = { by: uid, spot, at: now, out: o, side: Math.round((Math.random() * 2 - 1) * 100) / 100, m: Math.round(m * 1000) / 1000, streak: streak[uid], pts: runPts[uid] ?? 0, id: ++shotId };
      lastShotBy = uid; lastShotAt = now;
      say(line);
      return tell();
    }
  }
}

/** Every second: a swing held too long or by somebody gone is dropped; runs of those who have gone end. */
function tick() {
  const now = Date.now(), here = new Set(out.present());
  let changed = false;
  if (aim && (now - aim.t0 > AIM_MS || !here.has(aim.by))) {
    if (here.has(aim.by)) out.to(aim.by, { op: 'note', text: 'You held on to it too long: the ball is back on the drive.' });
    aim = null; changed = true;
  }
  for (const id of Object.keys(streak)) if (!here.has(id) && streak[id]) { streak[id] = 0; runPts[id] = 0; changed = true; }
  if (lastShotBy && !here.has(lastShotBy)) lastShotBy = '';             // (gone in: no longer shooting hoops)
  if (changed) tell();
}

const game: FitGame = {
  start(o) {
    out = o;
    setInterval(tick, 1000).unref?.();
  },
  hello: () => state(),
  message,
  playing: (uid) => (aim?.by === uid || (lastShotBy === uid && Date.now() - lastShotAt < 60_000 && out?.present().includes(uid))
    ? { game: 'Hoops', waiting: false, says: 'shooting hoops' } : null),
  going: () => (aim || (shot && Date.now() - shot.at < 60_000) ? 'Hoops' : null),
};
export default game;
