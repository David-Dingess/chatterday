// Bowling's turns and scoresheet (the lane is in the game room, scripts/basement/gameroom.py; client/src/basement/bowling.tsx is the page;
// client/src/basement/bowling.ts the physics and the scoring).
//
// One to four bowl a game of ten frames, in turn: one frame each, then the next player. A throw arrives as where they
// stood, the board they picked at the arrows, the hook they chose, the power (how high they took the backswing) and the
// release (how far off the bottom of the swing they let go: 0 on time). No hand is that steady, so here it is made
// human (hand()): a release off time pulls or pushes the line and costs some of the hook, a little of everything wanders
// at random (more of a big hook, and of a ball thrown flat out), and the ball is rolled once, for everybody. Every
// number from the page is checked (finite, in range) before it is used.
//
// Tuned with a simulation of whole throws (where to stand and aim, the hook, the presses with a person's timing, then
// this hand): a bowler who has found a line and presses within about 25ms strikes about a third of the time and leaves
// mostly makeable spares; careless throws still knock most of the pins down; gutters come from lines that are wrong.
//
// While the bowler lines up, their page sends where they stand, aim and how much hook (op 'aim', a few times a
// second), passed on to everybody else to draw; the swing is not sent. Strikes, spares and splits (kept per ball, in
// `splits`, to be circled on the sheet), the tenth frame's extra balls, and the pins reset between frames: as at a real
// alley. Saved across restarts; a fresh lane after five minutes nobody has bowled (reset; server/floor.ts).
import { ARROWS_Y, FRAME_MS, LANE_HALF, roll, scores, STAND_MAX } from '../../client/src/basement/bowling.ts';
import type { Throw } from '../../client/src/basement/bowling.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';

type Bowl = { players: string[]; rolls: number[][]; turn: number; frame: number; ball: number; standing: boolean[]; on: boolean; over: boolean; busyUntil: number; last: string; splits: number[][] };
const fresh = (): Bowl => ({ players: [], rolls: [], turn: 0, frame: 0, ball: 0, standing: Array(10).fill(true), on: false, over: false, busyUntil: 0, last: '', splits: [] });
let aimAt = 0;                                       // (the last 'aim' passed on: no more than about six a second)
const gauss = () => { let u = 0, v = 0; while (!u) u = Math.random(); while (!v) v = Math.random(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); };
const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));

/** How far a release a whole unit off time turns the line (radians): early pulls it left, late pushes it right. */
const REL_ANGLE = 0.026;
/** The bowler's hand: what they meant (stand, target at the arrows, power, hook) and when they let go, made into the
 *  throw that is rolled. Exported for the simulation that tuned it. */
export function hand(x: number, target: number, power: number, hook: number, release: number): Throw {
  const off = clamp(release, -2, 1), fast = Math.max(0, power - 0.85) / 0.15;                 // (flat out: wilder)
  // (however late or early, it is the same arm swinging: a wild release costs its turn more than its line)
  const angle = Math.atan2(target - x, ARROWS_Y) + clamp(off, -0.6, 0.6) * REL_ANGLE + gauss() * (0.0012 + 0.003 * fast);
  const p = clamp(power + gauss() * (0.02 + 0.04 * fast), 0, 1);
  // off time, the fingers come out of the ball wrong and some of the turn is lost; a big hook is harder to repeat
  const h = clamp(hook * (1 - 0.35 * Math.min(1, Math.abs(off))) + gauss() * (0.035 + 0.05 * Math.max(0, Math.abs(hook) - 0.6) / 0.4), -1, 1);
  return { x, angle, power: p, hook: h };
}

let out: FitOut;
let g: Bowl = fresh();
const tell = () => { out.save('bowl', { ...g, busyUntil: 0 }); out.all({ state: g }); };
/** The pins by number, for saying what was left ("the 7-10"). */
const pinsLeft = (s: boolean[]) => s.map((up, i) => (up ? i + 1 : 0)).filter(Boolean).join('-');

function nextBowler() {
  g.ball = 0;
  g.standing = Array(10).fill(true);
  g.turn++;
  if (g.turn >= g.players.length) { g.turn = 0; g.frame++; }
  if (g.frame >= 10) { g.over = true; g.on = false; }
}

function message(uid: string, d: Record<string, unknown>) {
  const at = g.players.indexOf(uid);
  switch (d.op) {
    case 'join': {
      if (at >= 0 || g.players.length >= 4 || (g.on && !g.over)) return;
      if (g.over) g = { ...fresh(), players: g.players, rolls: g.players.map(() => []), splits: g.players.map(() => []) };      // (a new game, with whoever played the last)
      g.players.push(uid); g.rolls.push([]); g.splits.push([]);
      return tell();
    }
    case 'leave': {
      if (at < 0) return;
      g.players.splice(at, 1); g.rolls.splice(at, 1); g.splits.splice(at, 1);
      if (!g.players.length) g = fresh();
      else if (g.on && g.turn >= at) { if (g.turn > at) g.turn--; else { g.turn--; nextBowler(); } }
      return tell();
    }
    case 'start': {
      if (at < 0 || (g.on && !g.over)) return;
      g = { ...fresh(), players: g.players, rolls: g.players.map(() => []), splits: g.players.map(() => []), on: true };
      return tell();
    }
    case 'aim': {
      const x = Number(d.x), aim = Number(d.aim), hook = Number(d.hook ?? 0), now = Date.now();
      if (!g.on || g.over || at !== g.turn || now < g.busyUntil || now - aimAt < 150) return;
      if (![x, aim, hook].every(Number.isFinite) || Math.abs(x) > LANE_HALF || Math.abs(aim) > LANE_HALF + 4 || Math.abs(hook) > 1) return;
      aimAt = now;
      out.all({ op: 'aim', who: uid, x, aim, hook });
      return;
    }
    case 'bowl': {
      if (!g.on || g.over || at !== g.turn || Date.now() < g.busyUntil) return;
      const x = Number(d.x), power = Number(d.power), hook = Number(d.hook);
      // the target at the arrows; a page from before it was asked for sends the angle of its line instead
      const target = d.target !== undefined ? Number(d.target) : x + Math.tan(Number(d.angle)) * ARROWS_Y;
      // (and has no release: an ordinary hand's, then)
      const release = d.release !== undefined ? Number(d.release) : clamp(gauss() * 0.3, -2, 1);
      if (![x, target, power, hook, release].every(Number.isFinite) || Math.abs(x) > STAND_MAX + 0.01 || Math.abs(target) > LANE_HALF + 0.01
        || power < 0 || power > 1 || Math.abs(hook) > 1 || release < -3 || release > 1) return;
      const r = roll(hand(x, target, power, hook, release), g.standing);
      const before = g.standing.filter(Boolean).length, knocked = r.down.length;
      g.rolls[at].push(knocked);
      for (const i of r.down) g.standing[i] = false;
      const split = r.split && before === 10;
      if (split) (g.splits[at] ??= []).push(g.rolls[at].length - 1);
      const who = out.nameOf(uid), left = pinsLeft(g.standing);
      const tenth = g.frame === 9 ? g.rolls[at].slice(g.rolls[at].length - g.ball - 1) : [];
      const all = knocked === before;
      g.last = r.gutter ? `${who}: gutter ball.` : all && before === 10 ? `${who}: STRIKE!` : all ? `${who}: spare!`
        : `${who}: ${knocked || 'no'} pin${knocked === 1 ? '' : 's'}${split ? `, the ${left} split` : before === 10 && knocked ? `, leaving the ${left}` : ''}.`;
      if (g.frame < 9) {
        if (g.ball === 0 && !all) g.ball = 1;
        else nextBowler();
      } else {                                               // the tenth: a strike or a spare earns a third ball, on a fresh rack
        const [a, b] = tenth;
        if (g.ball === 0) { g.ball = 1; if (a === 10) g.standing = Array(10).fill(true); }
        else if (g.ball === 1) {
          if (a === 10 || a + b === 10) { g.ball = 2; if (g.standing.every((s) => !s)) g.standing = Array(10).fill(true); }
          else nextBowler();
        } else nextBowler();
      }
      achieve.streak(uid, 'strike', all && before === 10); if (r.gutter) achieve.award(uid, 'gutter');      // (achievements)
      if (g.over) g.players.forEach((p, k) => { if ((scores(g.rolls[k]).at(-1) ?? 0) >= 200) achieve.award(p, 'bowl200'); });
      const ms = r.frames.length * FRAME_MS;
      g.busyUntil = Date.now() + ms + 500;
      out.save('bowl', { ...g, busyUntil: 0 });
      out.all({ op: 'roll', who: uid, frames: r.frames, ms: FRAME_MS, after: g });
      return;
    }
  }
}

const game: FitGame = {
  start(o) {
    out = o; g = o.load<Bowl>('bowl', g); g.busyUntil = 0;
    // (a game saved before splits were kept: none marked, one list per player)
    if (!Array.isArray(g.splits)) g.splits = [];
    g.splits = g.players.map((_, k) => (Array.isArray(g.splits[k]) ? g.splits[k] : []));
  },
  hello: () => g,
  reset() { g = fresh(); tell(); },
  going: () => (g.on && !g.over ? 'Bowling' : null),
  playing: (uid) => (g.players.includes(uid) ? { game: 'Bowling', waiting: !g.on || g.over } : null),
  message,
};
export default game;
