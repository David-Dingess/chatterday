// The archery range (scripts/basement/archery.py draws it; client/src/basement/archery.tsx is the page; the rules both
// share are in client/src/basement/archery-logic.ts).
//
// Somebody stood at a lane's spot takes the lane ('lane', with the target they choose). Each arrow has a seed, given out
// before it is drawn, from which its hold sways (archery-logic.ts hold/sway): the page shows that sway, so what the
// archer sees is what the server will work out. 'draw' starts the clock (the server's own); 'loose' says how long the
// page held and where the sight was aimed. The server checks the time against its own reading, then works out where
// the arrow lands itself: the aim, plus the sway at that moment, plus the wind's drift at that moment (archery-logic.ts
// wind, a function of the server's clock), plus a little of its own (nobody looses quite cleanly). It scores it, stands
// it in the target for everybody, and after three arrows scores the end; the arrows are pulled a few seconds later.
//
// Kept and saved (cards): ends, arrows, tens and Xs (bullseyes), the best end, the best ten-end round at each distance,
// plates, apples, deer, scarecrows and Robin Hoods. A Robin Hood (an arrow into one already in the gold), a perfect end
// and the apple are told to everybody.
//
// No reset(): what is kept must come back after a restart. A lane whose archer has gone is dropped in the tick.
import { ARROWS, AIM_DRIFT, AIM_MAX, ENDS, drift, endTotal, flightMs, hold, HOLD_PAST, isFace, LANES, newCard, robinR, score, sway, TARGETS, wind, WORD } from '../../client/src/basement/archery-logic.ts';
import type { Archery, Arrow, Card, Lane } from '../../client/src/basement/archery-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';

/** How far a page's "held for" may be from the server's own reading: shorter than it (the loose took a while longer to
 *  arrive than the draw did) and longer (the draw took longer). Outside that, the server's own reading is used. */
const LAG_SHORT = 300, LAG_LONG = 220;
/** The arrows stand in the target this long after the end is scored, then they are pulled. */
const PULL_MS = 7000;
/** A novelty shot stays to be seen this long. */
const SHOT_MS = 5000;
/** A lane nobody has shot from for this long is let go. */
const IDLE_LANE_MS = 5 * 60_000;
/** How unclean a loose is: a little of the server's own, either way (mrad). */
const PLUCK = 0.55;

let out: FitOut;
let lanes: (Lane | null)[] = Array.from({ length: LANES }, () => null);
let cards: Record<string, Card> = {};
let laneId = 0;
let last = '', lastAt = 0;
let dirty = false;

const state = (): Archery => ({ lanes, cards, last, lastAt, now: Date.now() });
const tell = () => out.all({ state: state() });
const say = (s: string) => { last = s; lastAt = Date.now(); };
const seed = () => (Math.random() * 0x7fffffff) | 0;
const card = (uid: string) => {
  const c = (cards[uid] ??= newCard(out.nameOf(uid)));
  c.name = out.nameOf(uid) || c.name;
  for (const f of ['endBest', 'endX', 'endAt'] as const) if (!Array.isArray(c[f]) || c[f].length !== 3) c[f] = [0, 0, 0];
  return c;
};
const keep = () => { out.save('cards', cards); dirty = false; };
const laneOf = (uid: string) => lanes.findIndex((l) => !!l && l.by === uid);
const gauss = () => { let u = 0, v = 0; while (!u) u = Math.random(); while (!v) v = Math.random(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); };
const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : NaN);

function message(uid: string, d: Record<string, unknown>) {
  const now = Date.now();
  if (!out.present().includes(uid)) return;                     // (only somebody at the range, online)
  const who = out.nameOf(uid);
  switch (d.op) {
    case 'lane': {                                              // stood at a lane: it is mine, shooting at this target
      const k = num(d.lane), t = num(d.tgt);
      if (!Number.isInteger(k) || k < 0 || k >= LANES || !Number.isInteger(t) || t < 0 || t >= TARGETS.length) return;
      const l = lanes[k];
      if (l && l.by !== uid) { out.to(uid, { op: 'note', text: `${out.nameOf(l.by)} is shooting from lane ${k + 1}.` }); return; }
      const was = laneOf(uid);
      if (was >= 0 && was !== k) lanes[was] = null;             // (one lane at a time)
      if (l) {
        if (l.tgt === t) return;
        if (l.draw) return;                                     // (not with an arrow drawn)
        if (isFace(l.tgt) && l.arrows.length && !l.scored) { out.to(uid, { op: 'note', text: 'Finish this end first: three arrows.' }); return; }
        Object.assign(l, { tgt: t, arrows: [], ends: [], xs: 0, scored: undefined, shot: undefined, done: undefined, at: now });
        say(`${who} turned to the ${TARGETS[t].name.toLowerCase()} ${isFace(t) ? `target (${TARGETS[t].m} m)` : 'target'}`);
        return tell();
      }
      lanes[k] = { id: ++laneId, by: uid, tgt: t, seed: seed(), draw: 0, arrows: [], ends: [], xs: 0, at: now };
      say(`${who} took lane ${k + 1}`);
      return tell();
    }
    case 'draw': {                                              // pressed: the bow comes up
      const k = laneOf(uid);
      if (k < 0) return;
      const l = lanes[k]!;
      if (l.draw) return;
      if (l.scored) { l.arrows = []; l.scored = undefined; }    // (the last end's arrows pulled)
      const ax0 = num(d.ax), ay0 = num(d.ay);                   // (where it was aimed as the draw began: it may only move a little now)
      l.aim0 = [Math.max(-AIM_MAX, Math.min(AIM_MAX, Number.isFinite(ax0) ? ax0 : 0)), Math.max(-AIM_MAX, Math.min(AIM_MAX, Number.isFinite(ay0) ? ay0 : 0))];
      l.draw = now; l.at = now;
      return tell();
    }
    case 'loose': {                                             // let go: where does it land?
      const k = laneOf(uid);
      if (k < 0) return;
      const l = lanes[k]!;
      if (!l.draw) return;
      const own = now - l.draw, said = num(d.held);
      const held = Number.isFinite(said) && said >= 0 && said >= own - LAG_SHORT && said <= own + LAG_LONG ? said : own;
      const h = hold(l.seed);
      if (held > h.best + HOLD_PAST) { l.draw = 0; l.seed = seed(); out.to(uid, { op: 'note', text: 'Your arm gave out: the arrow was let down.' }); return tell(); }
      const a0 = l.aim0 ?? [0, 0];
      const ax = Math.max(a0[0] - AIM_DRIFT, Math.min(a0[0] + AIM_DRIFT, Number.isFinite(num(d.ax)) ? num(d.ax) : a0[0]));
      const ay = Math.max(a0[1] - AIM_DRIFT, Math.min(a0[1] + AIM_DRIFT, Number.isFinite(num(d.ay)) ? num(d.ay) : a0[1]));
      const T = TARGETS[l.tgt], sw = sway(h, held);
      const at = l.draw + held;
      const x = ax + sw.x + drift(wind(at), T.m) + gauss() * PLUCK;
      const y = ay + sw.y + gauss() * PLUCK;
      const sc = score(l.tgt, x, y);
      const arrow: Arrow = { x: Math.round(x * 100) / 100, y: Math.round(y * 100) / 100, s: sc.s, at: at + flightMs(T.m), out: sc.out, tgt: l.tgt, ...(sc.xx ? { xx: true } : {}), ...(sc.plate != null ? { plate: sc.plate } : {}) };
      l.draw = 0; l.seed = seed(); l.at = now;
      const c = card(uid);
      c.arrows++;
      if (isFace(l.tgt)) {
        if (sc.s >= 9 && l.arrows.some((a) => a.s >= 9 && Math.hypot(a.x - arrow.x, a.y - arrow.y) < robinR(T.m))) {
          arrow.rh = true; c.robin++;
          achieve.award(uid, 'archRobin');
          out.all({ op: 'note', text: `ROBIN HOOD! ${who} split an arrow in the gold at ${T.m} m!`, big: true });
          say(`${who} shot a Robin Hood at ${T.m} m`);
        }
        if (sc.s === 10) c.tens++;
        if (sc.xx) { c.xs++; achieve.count(uid, 'archX'); }
        l.arrows.push(arrow);
        if (l.arrows.length >= ARROWS) endOf(l, c, who, now);
      } else {
        l.shot = arrow;
        if (sc.out === 'plate') c.plates++;
        else if (sc.out === 'vital' || sc.out === 'body') c.deer++;
        else if (sc.out === 'apple') { c.apples++; achieve.award(uid, 'archApple'); out.all({ op: 'note', text: `${who} shot the apple off the scarecrow's head!`, big: true }); }
        else if (sc.out === 'crowhead' || sc.out === 'crow') c.crows++;
        if (sc.out === 'crowhead') say(`${who} shot the scarecrow in the head. He will live.`);
        else if (sc.out !== 'miss' && sc.out !== 'apple') say(`${who}: ${WORD[sc.out]}`);
      }
      dirty = true;
      keep();
      return tell();
    }
    case 'down': {                                              // let the arrow down without shooting
      const k = laneOf(uid);
      if (k < 0) return;
      const l = lanes[k]!;
      if (!l.draw) return;
      l.draw = 0; l.seed = seed();
      return tell();
    }
    case 'leave': {
      const k = laneOf(uid);
      if (k < 0) return;
      lanes[k] = null;
      return tell();
    }
  }
}

/** Three arrows in: the end scored, the round's tally, the card's records; a perfect end told to everybody; after ten
 *  ends, the round. */
function endOf(l: Lane, c: Card, who: string, now: number) {
  const total = endTotal(l.arrows), xs = l.arrows.filter((a) => a.xx).length;
  const T = TARGETS[l.tgt];
  l.scored = now + flightMs(T.m);
  l.ends.push(total); l.xs += xs;
  c.ends++;
  let line = `${who}: ${l.arrows.map((a) => (a.out === 'miss' ? 'M' : a.xx ? 'X' : a.s)).join(' ')} = ${total} at ${T.m} m`;
  if (total > c.best || (total === c.best && xs > c.bestX)) { c.best = total; c.bestX = xs; c.bestAt = Date.now(); c.bestTgt = l.tgt; }
  const k = l.tgt;                                              // (best ends are kept a distance at a time: a 30 at 18 m is not a 30 at 50 m)
  if (total > c.endBest[k] || (total === c.endBest[k] && xs > c.endX[k])) {
    const record = total >= 24 && Object.entries(cards).every(([, o]) => o === c || o.endBest[k] < total || (o.endBest[k] === total && o.endX[k] < xs));
    c.endBest[k] = total; c.endX[k] = xs; c.endAt[k] = Date.now();
    line += record ? `: the best end at ${T.m} m on the board!` : `: a best end at ${T.m} m`;
  }
  if (total === 30 && T.m >= 30) achieve.award(l.by, 'archPerfect');
  if (total === 30 && T.m >= 30) out.all({ op: 'note', text: `${who} shot a perfect end: 30 at ${T.m} m!`, big: true });
  if (l.ends.length >= ENDS) {
    const sum = l.ends.reduce((s, n) => s + n, 0);
    const k = l.tgt;
    line = `${who} finished a round at ${T.m} m: ${sum} of 300`;
    let best = false;
    if (sum > c.rounds[k]) {
      const record = Object.entries(cards).every(([, o]) => o === c || o.rounds[k] < sum);
      c.rounds[k] = sum; c.roundAt[k] = Date.now(); best = true;
      line += record ? ', the best round on the board!' : ', a best round';
    }
    l.done = { sum, at: now + flightMs(T.m), best };
    l.ends = []; l.xs = 0;
  }
  say(line);
}

/** Four times a second: lanes whose archer has gone are let go; a draw held past bearing is let down; scored ends
 *  are pulled; novelty shots cleared; idle lanes let go. */
function tick() {
  const now = Date.now(), here = new Set(out.present());
  let changed = false;
  lanes.forEach((l, k) => {
    if (!l) return;
    if (!here.has(l.by) || now - l.at > IDLE_LANE_MS) { lanes[k] = null; changed = true; return; }
    if (l.draw && now - l.draw > hold(l.seed).best + HOLD_PAST + 1500) {
      l.draw = 0; l.seed = seed(); changed = true;
      out.to(l.by, { op: 'note', text: 'Your arm gave out: the arrow was let down.' });
    }
    if (l.scored && now - l.scored > PULL_MS) { l.arrows = []; l.scored = undefined; changed = true; }
    if (l.shot && now - l.shot.at > SHOT_MS) { l.shot = undefined; changed = true; }
    if (l.done && now - l.done.at > PULL_MS) { l.done = undefined; changed = true; }
  });
  if (dirty) keep();
  if (changed) tell();
}

const game: FitGame = {
  start(o) {
    out = o;
    const saved = o.load<Record<string, Card>>('cards', {});
    cards = saved && typeof saved === 'object' ? saved : {};
    for (const [id, c] of Object.entries(cards)) {
      if (!c || typeof c !== 'object') { delete cards[id]; continue; }
      const fresh = newCard(String(c.name ?? ''));
      for (const f of ['ends', 'arrows', 'tens', 'xs', 'best', 'bestX', 'bestAt', 'bestTgt', 'plates', 'apples', 'deer', 'crows', 'robin'] as const) c[f] = Number(c[f]) || 0;
      c.rounds = fresh.rounds.map((_, k) => Number(c.rounds?.[k]) || 0);
      c.endBest = fresh.endBest.map((_, k) => Number(c.endBest?.[k]) || 0);
      c.endX = fresh.endX.map((_, k) => Number(c.endX?.[k]) || 0);
      c.endAt = fresh.endAt.map((_, k) => Number(c.endAt?.[k]) || 0);
      if (c.best > 0 && c.bestTgt < 3 && c.endBest.every((n) => !n)) { c.endBest[c.bestTgt] = c.best; c.endX[c.bestTgt] = c.bestX; c.endAt[c.bestTgt] = c.bestAt; }   // (a card from before ends were kept a distance at a time)
      c.roundAt = fresh.roundAt.map((_, k) => Number(c.roundAt?.[k]) || 0);
    }
    setInterval(tick, 250).unref?.();
  },
  hello: () => state(),
  message,
  // (never out.present() here: the server asks this while it works out who is present)
  playing: (uid) => (lanes.some((l) => !!l && l.by === uid) ? { game: 'Archery', waiting: false, says: 'shooting arrows' } : null),
  going: () => (lanes.some((l) => !!l) ? 'Archery' : null),
};
export default game;
