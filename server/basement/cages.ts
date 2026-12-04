// The batting cages (scripts/basement/cages.py draws them; client/src/basement/cages.tsx is the page; the rules both
// share are in client/src/basement/cages-logic.ts).
//
// Somebody stood in a cage's box asks for a round ('start'): if the cage is free the server lays out its ten pitches
// (when each leaves the arm, how fast, how high, by the server's clock) and tells everybody, so every page draws the
// same arm winding and the same ball coming in. The batter clicks to swing ('swing', with how long after the pitch left
// the arm, by their page's reading of the server's clock); the server checks that against its own clock, judges it
// from how far off the ball's arrival it was, and says what came of it for everybody to draw. A pitch not swung at is
// a strike, taken. After the tenth the round is summed up: home runs in it, the run of hits, and the records.
//
// Kept and saved (cards): home runs at each speed, the most in a round, the longest run of hits, perfect rounds,
// tokens. A perfect round (ten hits from ten) is announced to everybody.
//
// No reset(): what is kept must come back after a restart. A round whose batter has gone (left the cages, gone
// offline) is dropped in the tick; so is a run of hits once they have stopped batting for a while.
import { CAGES, current, HIT, judge, makePitches, newCard, PITCHES, ptsOf, SHOW_MS, SOLID, TAKE_MS, AFTER_MS, BAT_MS, WORD } from '../../client/src/basement/cages-logic.ts';
import type { Card, Cages, Round } from '../../client/src/basement/cages-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';

/** How far a page's "swung at" may be from the server's own reading: behind it (the click took a while to arrive) and
 *  ahead of it (its clock runs a little fast). Outside that, the server's own reading is used. */
const LAG_BEHIND = 450, LAG_AHEAD = 250;
/** A run of hits carries over to the next round in the same cage if it starts within this long of the last ending. */
const CARRY_MS = 90_000;
const TOKEN_GAP = 700, TOKEN_CAP = 99;

let out: FitOut;
let rounds: (Round | null)[] = CAGES.map(() => null);
let cards: Record<string, Card> = {};
/** The run of hits each batter has going, and in which cage, and when they last batted. */
const runs = new Map<string, { cage: number; n: number; at: number }>();
let roundId = 0;
let last = '', lastAt = 0;
const tokenAt = new Map<string, number>();
let dirty = false;

function state(): Cages {
  return { rounds, cards, last, lastAt, now: Date.now() };
}
const tell = () => out.all({ state: state() });
const say = (s: string) => { last = s; lastAt = Date.now(); };
const card = (uid: string) => {
  const c = (cards[uid] ??= newCard(out.nameOf(uid)));
  c.name = out.nameOf(uid) || c.name;
  if (!Array.isArray(c.hr) || c.hr.length !== CAGES.length) c.hr = CAGES.map((_, k) => Number(c.hr?.[k]) || 0);
  return c;
};
const keep = () => { out.save('cards', cards); dirty = false; };
const batting = (uid: string) => rounds.findIndex((r) => !!r && r.by === uid && !r.end);

function message(uid: string, d: Record<string, unknown>) {
  const now = Date.now();
  if (!out.present().includes(uid)) return;                     // (only somebody at the cages, online)
  const who = out.nameOf(uid);
  switch (d.op) {
    case 'start': {                                             // stood in a cage's box: ten pitches, please
      const k = typeof d.cage === 'number' ? d.cage : NaN;
      if (!Number.isInteger(k) || k < 0 || k >= CAGES.length) return;
      const r = rounds[k];
      if (r && r.by !== uid && !r.end) { out.to(uid, { op: 'note', text: `${out.nameOf(r.by)} is batting in that cage.` }); return; }
      if (r && r.by === uid && !r.end) return;                  // (already going)
      const was = batting(uid);
      if (was >= 0) rounds[was] = null;                         // (batting in another cage: that round is dropped)
      const c = card(uid);
      const tok = c.tokens > 0;
      if (tok) { c.tokens--; dirty = true; }
      const run = runs.get(uid);
      const carry = run && run.cage === k && now - run.at < CARRY_MS ? run.n : 0;
      rounds[k] = { id: ++roundId, by: uid, cage: k, t0: now, p: makePitches(k, now), hr: 0, hits: 0, run: carry, best: carry, tok };
      runs.set(uid, { cage: k, n: carry, at: now });
      say(`${who} stepped in to the ${CAGES[k].name} cage${tok ? ' (a token in the slot)' : ''}`);
      if (dirty) keep();
      return tell();
    }
    case 'swing': {
      const k = batting(uid);
      if (k < 0) return;
      const r = rounds[k]!;
      const n = typeof d.k === 'number' ? d.k : NaN;
      if (!Number.isInteger(n) || n !== current(r)) return;     // (only at the pitch coming, once)
      const p = r.p[n];
      const own = now - p.at, said = Number(d.ms);
      if (own < 0) return;                                      // (the arm has not let go yet)
      const ms = Number.isFinite(said) && said >= 0 && said <= own + LAG_AHEAD && said >= own - LAG_BEHIND ? said : own;
      const e = ms + BAT_MS - p.ms;
      const j = e > 200 ? { out: 'whiff' as const, dir: 0, d: 0 } : judge(e, k);
      Object.assign(p, { sw: Math.round(ms), e: Math.round(e), out: j.out, dir: j.dir, d: j.d, done: now });
      score(r, uid);
      return tell();
    }
    case 'stop': {                                              // stepped out of the box
      const k = batting(uid);
      if (k < 0) return;
      rounds[k] = null;
      say(`${who} stepped out of the cage`);
      return tell();
    }
    case 'token': {                                             // the token machine: a token drops in the tray
      if (now - (tokenAt.get(uid) ?? 0) < TOKEN_GAP) return;
      tokenAt.set(uid, now);
      const c = card(uid);
      if (c.tokens >= TOKEN_CAP) { out.to(uid, { op: 'note', text: 'Your pockets are full of tokens.' }); return; }
      c.tokens++;
      keep();
      out.all({ op: 'token', by: uid });
      return tell();
    }
  }
}

/** A pitch is over (the latest to be): the round's tally, the run of hits, the batter's card. */
function score(r: Round, uid: string) {
  const c = card(uid);
  const q = [...r.p].reverse().find((x) => x.out)!;
  if (q.out !== 'take') c.swings++;
  if (q.out && HIT[q.out]) {
    r.hits++; c.hits++;
    if (q.out === 'homer') { r.hr++; r.pts = (r.pts ?? 0) + CAGES[r.cage].pts; c.hr[r.cage]++; achieve.count(uid, 'cagesHR'); if (r.cage === CAGES.length - 1) achieve.award(uid, 'cages90'); }
  }
  if (q.out && SOLID[q.out]) {
    r.run++;
    if (r.run > r.best) r.best = r.run;
    if (r.run > c.run) {
      const record = r.run >= 5 && Object.entries(cards).every(([id, o]) => id === uid || o.run < r.run);
      c.run = r.run; c.runAt = Date.now();
      if (record && r.run % 5 === 0) say(`${c.name} has barrelled ${r.run} in a row: the cages' longest run!`);
    }
  } else r.run = 0;
  runs.set(uid, { cage: r.cage, n: r.run, at: Date.now() });
  if (q.out === 'homer') say(`${c.name}: ${WORD.homer}${r.hr > 1 ? ` (${r.hr} this round)` : ''}`);
  dirty = true;
}

/** Four times a second: pitches not swung at are taken, finished rounds are summed up and then cleared away, rounds of
 *  batters who have gone are dropped, and old runs of hits forgotten. */
function tick() {
  const now = Date.now(), here = new Set(out.present());
  let changed = false;
  rounds.forEach((r, k) => {
    if (!r) return;
    if (!here.has(r.by)) { rounds[k] = null; changed = true; return; }
    if (r.end) { if (now - r.end > SHOW_MS) { rounds[k] = null; changed = true; } return; }
    const n = current(r);
    if (n >= 0) {
      const p = r.p[n];
      if (now > p.at + p.ms + TAKE_MS) { Object.assign(p, { out: 'take', dir: 0, d: 0, done: now }); score(r, r.by); changed = true; }
      return;
    }
    const lastP = r.p[PITCHES - 1];
    if (now < Math.max(lastP.at + lastP.ms, lastP.done ?? 0) + AFTER_MS) return;
    r.end = now;
    finish(r);
    changed = true;
  });
  for (const [id, run] of runs) if (!here.has(id) || (now - run.at > CARRY_MS && batting(id) < 0)) runs.delete(id);
  if (dirty) keep();
  if (changed) tell();
}

/** A round summed up: rounds and best round on the card; a perfect one told to everybody. */
function finish(r: Round) {
  const c = card(r.by);
  c.rounds++;
  const pts = r.pts ?? 0;
  let line = `${c.name}'s round in the ${CAGES[r.cage].name} cage: ${r.hits} hit${r.hits === 1 ? '' : 's'}, ${r.hr} home run${r.hr === 1 ? '' : 's'}${pts ? ` (${pts} point${pts === 1 ? '' : 's'})` : ''}`;
  if (r.hr > c.round) c.round = r.hr;
  if (pts > ptsOf(c)) {
    const record = pts >= 6 && Object.entries(cards).every(([id, o]) => id === r.by || ptsOf(o) < pts);
    c.pts = pts; c.roundAt = Date.now();
    line += record ? ': the best round ever!' : ': a best.';
  }
  if (r.hits === PITCHES) {
    c.perfect++;
    if (r.cage >= 2) achieve.award(r.by, 'cagesPerfect');         // (ten for ten off the slow arms is no feat: nearly any swing touches those)
    line = r.hr === PITCHES ? `${c.name} hit TEN HOME RUNS from ten in the ${CAGES[r.cage].name} cage!` : `${c.name} went ten for ten in the ${CAGES[r.cage].name} cage: a perfect round!`;
    out.all({ op: 'note', text: line, perfect: true });
  }
  say(line);
  keep();
}

const game: FitGame = {
  start(o) {
    out = o;
    const saved = o.load<Record<string, Card>>('cards', {});
    cards = saved && typeof saved === 'object' ? saved : {};
    for (const c of Object.values(cards)) {
      if (!Array.isArray(c.hr) || c.hr.length !== CAGES.length) c.hr = CAGES.map((_, k) => Number(c.hr?.[k]) || 0);
      for (const f of ['round', 'roundAt', 'run', 'runAt', 'rounds', 'perfect', 'swings', 'hits', 'tokens'] as const) c[f] = Number(c[f]) || 0;
    }
    setInterval(tick, 250).unref?.();
  },
  hello: () => state(),
  message,
  // (never out.present() here: the server asks this while it works out who is present)
  playing: (uid) => (rounds.some((r) => !!r && r.by === uid && !r.end) ? { game: 'Batting cages', waiting: false, says: 'in the batting cage' } : null),
  going: () => (rounds.some((r) => !!r && !r.end) ? 'Batting cages' : null),
};
export default game;
