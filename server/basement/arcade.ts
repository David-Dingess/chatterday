// The boardwalk arcade (scripts/basement/arcade.py draws it; client/src/basement/arcade.tsx is the page; the rules both
// share are in client/src/basement/arcade-logic.ts). On from the carnival, along the plank path.
//
// Three games, the server deciding every one and everybody seeing it:
//   skee-ball: three lanes, one player at each, nine balls a game. The page says how the ball was pulled back; the
//     server adds an unsteady hand, rolls it and says what it scored. Tickets by the score at the end; the best game is
//     kept;
//   the claw: the page says when the button went down and how long it was held, twice (across, then back); the server
//     works out where the claw is, sways it a little, and decides there and then whether it misses, grips and slips, or
//     wins the prize, which the pages play out by the clock. Who has won what is kept;
//   air hockey: one against one at the table's two ends (or against the house when alone), each page saying where its
//     player's mallet is going a few times a second, the server running the puck forty times a second and telling
//     everybody where it is, first to seven.
// Tickets are the carnival's (server/basement/carnival.ts: award and tickets), so they are spent at its prize stall.
//
// No reset(): what is kept must come back after a restart. A game whose player has gone, or that has been left, is
// cleared in the tick.
import { award } from './carnival.ts';
import {
  CLAW, CLAW_END, clawOutcome, HK, hkClamp, hkHome, hkStep, HOUSE, isRare, LANES, newCard, newPlush, PIN, pinFair, PLUSH, pullOf, SKEE, skeeDone, skeeOf,
  skeeTickets,
} from '../../client/src/basement/arcade-logic.ts';
import type { Arcade, Card, ClawGo, Hockey, Pile, PinGo, SkeeGo } from '../../client/src/basement/arcade-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';

/** How far a page's "how long" may be from the server's own reading: shorter (the let-go took a while to arrive) and
 *  longer (its clock runs a little fast). Outside that, the server's own reading is used. */
const LAG_BEHIND = 450, LAG_AHEAD = 60;

let out: FitOut | null = null;
let lanes: (SkeeGo | null)[] = Array.from({ length: LANES }, () => null);
let claw: ClawGo | null = null;
let pile: Pile[] = [];
let cards: Record<string, Card> = {};
let wins: Arcade['wins'] = [];
let last = '', lastAt = 0;
/** The pinball table: who is at it (the game is played on their page; its score is checked here). */
let pin: PinGo | null = null;
let goId = 0;
const laneTouched: number[] = Array.from({ length: LANES }, () => 0);
const paid = new Set<number>();
/** Claw goes whose outcome has been put into the pile. */
const applied = new Set<number>();
let dirty = false;

const hk0 = (): Hockey => ({ id: 0, sides: ['', ''], score: [0, 0], phase: 'wait', at: Date.now(), puck: [1, 0.5, 0, 0], mal: [hkHome(0), hkHome(1)], seen: 0 });
let hk: Hockey = hk0();
/** Where each end's player last said their mallet was going ([x, y, vx, vy] in table units, units/s) and when. */
const aim: ({ x: number; y: number; vx: number; vy: number; at: number } | null)[] = [null, null];
/** The mallets as the server moves them: [x, y, vx, vy]. */
const mals: number[][] = [[...hkHome(0), 0, 0], [...hkHome(1), 0, 0]];
/** Each game of skee-ball the lane plays a little its own way, as real machines do: a touch quick or slow (its power, a
 *  share either way) and a slight lean (its line, radians). Kept here, not sent: the first balls of a game are how a
 *  player finds it out. (One remembered pull, rolled every game, scored about 390 on average.) */
const SKEE_FEEL = { P: 0.06, A: 0.022 };
const feel = new Map<number, { p: number; a: number }>();
let hkSent = 0, houseAt = 0, houseGoal: number[] = hkHome(1), stillSince = 0, houseJab = 0, houseBack = 0;

const rnd = () => Math.random();
const gauss = () => { let u = 0, v = 0; while (u === 0) u = Math.random(); while (v === 0) v = Math.random(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); };
const r2 = (n: number) => Math.round(n * 100) / 100;
const r3 = (n: number) => Math.round(n * 1000) / 1000;
const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : NaN);

function state(): Arcade {
  return { lanes, claw, pile, hk: { ...hk, puck: hk.puck.map(r3), mal: mals.map((m) => [r3(m[0]), r3(m[1])]) }, cards, pin, wins, last, lastAt, now: Date.now() };
}
const tell = () => out?.all({ state: state() });
const say = (s: string) => { last = s; lastAt = Date.now(); };
const nameOf = (uid: string) => out?.nameOf(uid) || cards[uid]?.name || 'Somebody';
function card(uid: string): Card {
  const c = (cards[uid] ??= newCard(nameOf(uid)));
  const n = out?.nameOf(uid);
  if (n) c.name = n;
  return c;
}
const keep = () => { if (!out) return; out.save('cards', cards); out.save('pile', pile); out.save('wins', wins); dirty = false; };
const note = (uid: string, text: string) => out?.to(uid, { op: 'note', text });
/** The page's reading of how long something took, if it is near enough the server's own; else the server's own. */
function held(said: unknown, own: number) {
  const s = num(said);
  return Number.isFinite(s) && s >= 0 && s <= own + LAG_AHEAD && s >= own - LAG_BEHIND ? s : own;
}
function topUp() {
  if (pile.length >= CLAW.LOW) return false;
  while (pile.length < CLAW.FULL) {
    // (not on top of another: a few tries for a clear place)
    let p = newPlush(rnd);
    for (let t = 0; t < 12 && pile.some((q) => Math.hypot(q.x - p.x, q.y - p.y) < 0.09); t++) p = newPlush(rnd);
    pile.push(p);
  }
  return true;
}
const myLane = (uid: string) => lanes.findIndex((g) => !!g && g.by === uid && !g.end);
const hkOn = () => hk.phase === 'count' || hk.phase === 'play' || hk.phase === 'goal';
const sideOf = (uid: string) => hk.sides.indexOf(uid);

// ── air hockey ──
function hkServe(toward: number) {
  hk.puck = [toward ? HK.W * 0.75 : HK.W * 0.25, HK.H / 2, 0, 0];
}
function hkStart(now: number) {
  hk = { id: ++goId, sides: hk.sides, score: [0, 0], phase: 'count', at: now, puck: [HK.W / 2, HK.H / 2, 0, 0], mal: [hkHome(0), hkHome(1)], seen: now };
  for (const s of [0, 1]) { const h = hkHome(s); mals[s] = [h[0], h[1], 0, 0]; aim[s] = null; }
  hkServe(rnd() < 0.5 ? 0 : 1);
  stillSince = now;
  const [a, b] = hk.sides;
  say(a === HOUSE || b === HOUSE ? `${nameOf(a === HOUSE ? b : a)} takes on the house at air hockey` : `Air hockey: ${nameOf(a)} against ${nameOf(b)}`);
  tell();
}
/** The match is over: `win` the end that won (-1: given up, nobody). */
function hkEnd(now: number, win: number, why = '') {
  hk.phase = 'done'; hk.at = now; hk.win = win;
  const [a, b] = hk.sides;
  if (win >= 0) {
    const w = hk.sides[win], l = hk.sides[1 - win];
    const vsHouse = a === HOUSE || b === HOUSE;
    if (w !== HOUSE && !why) {
      const c = card(w);
      if (vsHouse) c.hkHouse++; else c.hkWins++;
      achieve.award(w, vsHouse ? 'hockeyHouse' : 'hockeyWin');
      award(w, vsHouse ? HK.HOUSE : HK.WIN, vsHouse ? 'beat the house at air hockey' : 'won at air hockey');
    }
    for (const u of [a, b]) if (u && u !== HOUSE && !why) card(u).hkPlayed++;
    say(why ? `${w === HOUSE ? 'The house' : nameOf(w)} wins: ${why}` : w === HOUSE ? `The house beat ${nameOf(l)} ${hk.score[win]}-${hk.score[1 - win]} at air hockey`
      : vsHouse ? `${nameOf(w)} beat the house at air hockey, ${Math.max(...hk.score)}-${Math.min(...hk.score)}` : `${nameOf(w)} won at air hockey, ${Math.max(...hk.score)}-${Math.min(...hk.score)}`);
    dirty = true;
  } else if (why) say(`Air hockey: ${why}`);
  hk.sides = hk.sides.map((u) => (u === HOUSE ? '' : u)) as [string, string];
  tell();
}
/** Where the house wants its mallet: back on guard, across to meet a puck coming at it, or through a puck on its side
 *  toward the far goal. It looks again only every so often, and not quite right. (Worked out as if the house had the
 *  right-hand end, and turned round if it has the left.) */
function houseThink(now: number, hs: number) {
  if (now - houseAt < 150) return;
  houseAt = now;
  const mx = (x: number) => (hs === 1 ? x : HK.W - x);
  const px = mx(hk.puck[0]), py = hk.puck[1], vx = hs === 1 ? hk.puck[2] : -hk.puck[2], vy = hk.puck[3];
  const err = () => gauss() * (0.03 + 0.05 * Math.hypot(vx, vy));
  const set = (x: number, y: number) => { houseGoal = [mx(x), y]; };
  if (px < HK.W / 2 - 0.05) { set(HK.W - 0.24, HK.H / 2 + (py - HK.H / 2) * 0.55 + err()); return; }
  if (vx > 0.3) {
    // where it will cross the house's line, bouncing off the rails
    const gx = HK.W - 0.2, t = (gx - px) / vx;
    let y = py + vy * t;
    const lo = HK.PR, hi = HK.H - HK.PR, span = hi - lo;
    y = ((((y - lo) % (2 * span)) + 2 * span) % (2 * span));
    y = lo + (y > span ? 2 * span - y : y);
    set(gx, y + err());
    return;
  }
  // slow, or on its way out. Hard against the house's end rail or in one of its corners nothing can get behind it: it
  // jabs at it from the table side (the puck comes back off the rail), then backs right off before it pins it
  const m = mx(mals[hs][0]), my = mals[hs][1];
  const reach = HK.MR + HK.PR;
  if (now < houseBack) { set(px - 0.32, HK.H / 2 + (py - HK.H / 2) * 0.3); return; }
  if (px > HK.W - reach - 0.05) {
    if (Math.hypot(px - m, py - my) < reach + 0.012 || now - houseJab > 650) { houseBack = now + 700; houseJab = now + 700; set(px - 0.32, HK.H / 2); return; }
    if (houseJab < now - 1400) houseJab = now;
    set(px + 0.02, py + (py < HK.H / 2 ? 0.03 : -0.03));                            // (into it: off the rail it comes)
    return;
  }
  // otherwise: go round behind it and hit it at the far goal
  const dx = 0 - px, dy = HK.H / 2 - py, d = Math.hypot(dx, dy) || 1;
  if (m < px + 0.04) set(Math.min(HK.W - HK.MR, px + 0.16), py + (py < HK.H / 2 ? 0.04 : -0.04));
  else set(px + (dx / d) * 0.3 + err(), py + (dy / d) * 0.3 + err());              // (right through it)
}
/** The house's top speed: quicker the more goals the player has put past it. */
function houseSpeed() {
  const hs = hk.sides.indexOf(HOUSE), theirs = hs < 0 ? 0 : hk.score[1 - hs];
  return Math.min(HK.HSPD + 0.9, HK.HSPD + 0.15 * theirs);
}
function hkTick() {
  if (!out || !hkOn()) return;
  const now = Date.now();
  // (the still-puck clock starts when play does: from the count, an opening serve to the house was re-served at once)
  if (hk.phase === 'count') { if (now - hk.at >= HK.COUNT) { hk.phase = 'play'; hk.at = now; stillSince = now; tell(); } }
  else if (hk.phase === 'goal') { if (now - hk.at >= HK.AFTER) { hk.phase = 'play'; hk.at = now; stillSince = now; tell(); } }
  // where each mallet is going
  const want: number[][] = [0, 1].map((s) => {
    if (hk.sides[s] === HOUSE) { houseThink(now, s); return hkClamp(s, houseGoal[0], houseGoal[1]); }
    const a = aim[s];
    if (!a) return hkClamp(s, mals[s][0], mals[s][1]);
    const lead = Math.min(HK.LEAD, (now - a.at) / 1000);
    return hkClamp(s, a.x + a.vx * lead, a.y + a.vy * lead);
  });
  const N = 3, dt = HK.TICK / 1000 / N;
  for (let k = 0; k < N; k++) {
    for (const s of [0, 1]) {
      const m = mals[s], top = (hk.sides[s] === HOUSE ? houseSpeed() : HK.MSPD) * dt;
      const dx = want[s][0] - m[0], dy = want[s][1] - m[1], d = Math.hypot(dx, dy);
      const f = d > top ? top / d : 1;
      m[2] = (dx * f) / dt; m[3] = (dy * f) / dt;
      m[0] += dx * f; m[1] += dy * f;
    }
    if (hk.phase !== 'play') continue;
    const r = hkStep(hk.puck, mals, dt);
    if (r.goal >= 0) {
      const scorer = 1 - r.goal;
      hk.score[scorer]++;
      hk.last = scorer;
      const u = hk.sides[scorer];
      if (u && u !== HOUSE) award(u, HK.GOAL_PAY, 'a goal');
      if (hk.score[scorer] >= HK.TO) { hkEnd(now, scorer); return; }
      hk.phase = 'goal'; hk.at = now;
      hkServe(r.goal);
      out.all({ op: 'hkgoal', id: hk.id, by: scorer });
      tell();
      break;
    }
  }
  // a puck dead still where neither can be bothered: nudged back into play
  // (on the house's half, after a few seconds, the house goes home and the puck is served again on its side; on a
  //  player's half, after longer, it is nudged)
  if (Math.hypot(hk.puck[2], hk.puck[3]) > 0.06) stillSince = now;
  else if (hk.phase === 'play') {
    const hs = hk.sides.indexOf(HOUSE), onHouse = hs >= 0 && (hs === 1 ? hk.puck[0] > HK.W / 2 : hk.puck[0] < HK.W / 2);
    if (onHouse && now - stillSince > 3000) {
      hkServe(hs); houseBack = now + 900; houseGoal = hkHome(hs); stillSince = now;
      const h0 = hkHome(hs); mals[hs] = [h0[0], h0[1], 0, 0];
      tell();
    } else if (now - stillSince > 9000) {
      const dir = hk.puck[0] < HK.W / 2 ? 1 : -1;
      hk.puck[2] = dir * (0.3 + rnd() * 0.3); hk.puck[3] = (rnd() - 0.5) * 0.4; stillSince = now;
    }
  }
  if (now - hkSent >= HK.SEND) {
    hkSent = now;
    out.all({ op: 'hk', id: hk.id, p: hk.puck.map(r3), m: mals.map((m) => [r3(m[0]), r3(m[1])]), at: now });
  }
}

function message(uid: string, d: Record<string, unknown>) {
  if (!out) return;
  const now = Date.now();
  if (!out.present().includes(uid)) return;                     // (only somebody at the arcade, online)
  const who = nameOf(uid);
  switch (d.op) {
    // ── skee-ball ──
    case 'skee': {                                              // stood at a lane: a game, please
      const n = num(d.lane);
      if (!Number.isInteger(n) || n < 0 || n >= LANES) return;
      const g = lanes[n];
      if (g && !g.end && g.by !== uid) { note(uid, `${nameOf(g.by)} is playing that lane.`); return; }
      if (g && !g.end && g.by === uid) return;
      const was = myLane(uid);
      if (was >= 0) lanes[was] = null;
      if (claw?.by === uid && claw.drop == null) claw = null;  // (one game at a time)
      lanes[n] = { id: ++goId, lane: n, by: uid, at: now, balls: [], score: 0 };
      feel.set(goId, { p: 1 + (rnd() * 2 - 1) * SKEE_FEEL.P, a: (rnd() * 2 - 1) * SKEE_FEEL.A });
      if (feel.size > 30) feel.delete(feel.keys().next().value as number);
      laneTouched[n] = now;
      card(uid);
      return tell();
    }
    case 'roll': {                                              // a ball let go
      const n = num(d.lane);
      if (!Number.isInteger(n) || n < 0 || n >= LANES) return;
      const g = lanes[n];
      if (!g || g.by !== uid || g.end || g.balls.length >= SKEE.BALLS) return;
      const px = num(d.px), py = num(d.py);
      if (!(Math.abs(px) <= 2 && Math.abs(py) <= 2) || Math.hypot(px, py) < SKEE.MIN) return;
      const prev = g.balls[g.balls.length - 1];
      if (prev && now < skeeDone(prev) - 150) return;             // (one at a time: the last is still rolling)
      const pull = pullOf(px, py);
      const f = feel.get(g.id) ?? { p: 1, a: 0 };
      const p = pull.p * f.p + gauss() * SKEE.SP, a = pull.a + f.a + gauss() * SKEE.SA;
      const res = skeeOf(p, a, rnd());
      g.balls.push({ px: r2(px), py: r2(py), p: r3(p), a: r3(a), x: r3(res.x), y: r3(res.y), pts: res.pts, kind: res.kind, at: now });
      g.score += res.pts;
      laneTouched[n] = now;
      if (res.pts === 100) card(uid).hundreds++;
      if (g.balls.length >= SKEE.BALLS) {
        g.end = skeeDone(g.balls[g.balls.length - 1]);
        feel.delete(g.id);
        g.tix = skeeTickets(g.score);
        const c = card(uid);
        c.skeeGames++;
        if (g.score > c.skee) { c.skee = g.score; g.best = true; }
        dirty = true;
      }
      return tell();
    }
    // ── the claw ──
    case 'claw': {                                              // stood at the claw machine: a go, please
      if (claw && claw.by !== uid && !claw.end) { note(uid, `${nameOf(claw.by)} is at the claw.`); return; }
      if (claw && claw.by !== uid && claw.end && now < claw.end) { note(uid, 'Wait for the claw to come home.'); return; }
      if (claw && claw.by === uid && !claw.end) return;
      if (claw && claw.end && now < claw.end) return;           // (mine, still playing out)
      const was = myLane(uid);
      if (was >= 0) lanes[was] = null;
      claw = { id: ++goId, by: uid, at: now };
      card(uid);
      return tell();
    }
    case 'press': {                                             // the button down
      const g = claw;
      if (!g || g.by !== uid || g.drop != null) return;
      if (g.x == null && g.p1 == null) g.p1 = now;
      else if (g.x != null && g.p2 == null) g.p2 = now;
      else return;
      return tell();
    }
    case 'release': {                                           // and up
      const g = claw;
      if (!g || g.by !== uid || g.drop != null) return;
      if (g.x == null && g.p1 != null) {
        const ms = Math.min(CLAW.HOLD_MAX, held(d.ms, now - g.p1));
        g.x = r3(Math.min(0.96, CLAW.HOME.x + (CLAW.SPEED * ms) / 1000));
        g.p1 = now - ms;
        return tell();
      }
      if (g.x != null && g.y == null && g.p2 != null) {
        const ms = Math.min(CLAW.HOLD_MAX, held(d.ms, now - g.p2));
        g.y = r3(Math.min(0.95, CLAW.HOME.y + (CLAW.SPEED * ms) / 1000));
        g.p2 = now - ms;
        dropClaw(g, now);
        return tell();
      }
      return;
    }
    // ── air hockey ──
    case 'hkjoin': {                                            // stood at one end of the table
      const s = num(d.side);
      if (s !== 0 && s !== 1) return;
      if (hkOn()) { if (sideOf(uid) < 0) note(uid, 'A match is on: wait for it to finish.'); return; }
      const other = hk.sides[s];
      if (other && other !== uid && other !== HOUSE) { note(uid, `${nameOf(other)} has that end.`); return; }
      if (hk.phase === 'done') { hk.phase = 'wait'; hk.at = now; hk.win = undefined; }
      if (hk.sides[1 - s] === uid) hk.sides[1 - s] = '';
      hk.sides[s] = uid;
      if (hk.sides[1 - s] === HOUSE) hk.sides[1 - s] = '';
      hk.seen = now;
      if (hk.sides[0] && hk.sides[1]) { hkStart(now); return; }
      return tell();
    }
    case 'hkgo': {                                              // play: the house (alone), or a rematch
      const s = sideOf(uid);
      if (s < 0 || hkOn()) return;
      if (hk.sides[1 - s] && hk.sides[1 - s] !== HOUSE) { hkStart(now); return; }
      if (d.house !== true) return;
      hk.sides[1 - s] = HOUSE;
      hkStart(now);
      return;
    }
    case 'hkleave': {                                           // stepped away from the table
      const s = sideOf(uid);
      if (s < 0) return;
      if (hkOn()) {
        const other = hk.sides[1 - s];
        hk.sides[s] = '';
        if (other) hkEnd(now, 1 - s, `${who} walked off`);
        else hkEnd(now, -1, 'nobody left at the table');
        hk.sides[s] = '';
        return;
      }
      hk.sides[s] = '';
      if (hk.sides[1 - s] === HOUSE) hk.sides[1 - s] = '';
      return tell();
    }
    case 'mal': {                                               // where my mallet is going, a few times a second
      const s = sideOf(uid);
      if (s < 0 || !hkOn()) return;
      const x = num(d.x), y = num(d.y), vx = num(d.vx), vy = num(d.vy);
      if (!(x >= -0.5 && x <= HK.W + 0.5 && y >= -0.5 && y <= HK.H + 0.5)) return;
      const ok = (v: number) => Number.isFinite(v) && Math.abs(v) <= 40;
      const [cx, cy] = hkClamp(s, x, y);
      aim[s] = { x: cx, y: cy, vx: ok(vx) ? vx : 0, vy: ok(vy) ? vy : 0, at: now };
      hk.seen = now;
      return;
    }
    // ── pinball (played on the player's page) ──
    case 'pin': {                                               // at the table: a game, please
      if (pin && pin.by !== uid) { note(uid, `${nameOf(pin.by)} is playing the pinball.`); return; }
      if (myLane(uid) >= 0 || (claw?.by === uid && claw.drop == null)) { note(uid, 'One game at a time.'); return; }
      pin = { id: ++goId, by: uid, at: now, score: 0, seen: now };
      card(uid);
      return tell();
    }
    case 'pinup': {                                             // the score so far (once a second or so)
      const n = num(d.score);
      if (!pin || pin.by !== uid || num(d.n) !== pin.id || !pinFair(n, now - pin.at) || n < pin.score) return;
      pin.score = n; pin.seen = now;
      return tell();
    }
    case 'pinend': {                                            // the last ball gone: the final score
      const n = num(d.score);
      if (!pin || pin.by !== uid || num(d.n) !== pin.id) return;
      const g = pin;
      pin = null;
      if (!pinFair(n, now - g.at)) { note(uid, 'The table could not count that game.'); return tell(); }
      const c = card(uid);
      c.pinGames++;
      const best = n > c.pin;
      if (best) c.pin = n;
      const tix = Math.min(PIN.TIX_MAX, Math.floor(n / PIN.TIX));
      if (tix) award(uid, tix, `pinball, ${n}`);
      note(uid, `Pinball: ${n}${best ? ', your best' : ''}${tix ? `, +${tix} ticket${tix === 1 ? '' : 's'}` : ''}.`);
      if (best && n >= 10000) say(`${who} scored ${n} at pinball: a best!`);
      keep();
      return tell();
    }
    case 'pinquit': {                                           // left the table mid-game
      if (pin && pin.by === uid) { pin = null; tell(); }
      return;
    }
    case 'quit': {                                              // walked away from a lane or the claw
      const n = myLane(uid);
      if (n >= 0) { lanes[n] = null; tell(); }
      if (claw?.by === uid && claw.drop == null) { claw = null; tell(); }
      return;
    }
  }
}
/** The claw comes down: where it really lands (a little sway), and what comes of it, decided now. */
function dropClaw(g: ClawGo, now: number) {
  g.drop = now;
  const x = Math.max(0.03, Math.min(0.97, (g.x ?? CLAW.HOME.x) + gauss() * CLAW.SWAY));
  const y = Math.max(0.03, Math.min(0.97, (g.y ?? CLAW.HOME.y) + gauss() * CLAW.SWAY));
  const res = clawOutcome(pile, x, y, rnd, gauss);
  g.res = { ...res, x: r3(res.x), y: r3(res.y), slip: r3(res.slip), nx: r3(res.nx), ny: r3(res.ny) };
  g.end = now + CLAW_END;
  card(g.by).clawGoes++;
  dirty = true;
}

/** Four times a second: games whose player has gone (or that have been left) are put away, finished ones cleared once
 *  they have been on show, tickets paid for a finished game of skee-ball, the claw's prize handed over, the hockey
 *  table cleared of anybody who has gone. */
function tick() {
  if (!out) return;
  const now = Date.now(), here = new Set(out.present());
  let changed = false;
  // skee-ball
  for (let n = 0; n < LANES; n++) {
    const g = lanes[n];
    if (!g) continue;
    if (g.end && now >= g.end && !paid.has(g.id)) {
      paid.add(g.id);
      if (g.tix) award(g.by, g.tix, `skee-ball, ${g.score}`);
      if (g.score >= 300) achieve.award(g.by, 'skee300');
      if (g.score >= 450) achieve.award(g.by, 'skee450');
      if (g.best) say(`${nameOf(g.by)} rolled ${g.score} at skee-ball: a best!`);
      else if (g.score >= 300) say(`${nameOf(g.by)} rolled ${g.score} at skee-ball`);
      keep();
      changed = true;
    }
    const over = g.end ? now - g.end > SKEE.SHOW : !here.has(g.by) || now - laneTouched[n] > SKEE.IDLE;
    if (over) { lanes[n] = null; changed = true; }
  }
  if (paid.size > 200) paid.clear();
  // the claw
  const g = claw;
  if (g) {
    if (g.drop == null) {
      const gone = !here.has(g.by);
      if (gone || (g.p1 == null && now - g.at > CLAW.WAIT1)) { claw = null; changed = true; if (!gone) note(g.by, 'The claw machine timed out.'); }
      else if (g.p1 != null && g.x == null && now - g.p1 > CLAW.HOLD_MAX + 1500) { g.x = r3(Math.min(0.96, CLAW.HOME.x + (CLAW.SPEED * CLAW.HOLD_MAX) / 1000)); g.p1 = now - CLAW.HOLD_MAX; changed = true; }
      else if (g.x != null && g.p2 == null && now - (g.p1 ?? g.at) > CLAW.WAIT2) { g.p2 = now; g.y = CLAW.HOME.y; dropClaw(g, now); changed = true; }
      else if (g.p2 != null && g.y == null && now - g.p2 > CLAW.HOLD_MAX + 1500) { g.y = r3(Math.min(0.95, CLAW.HOME.y + (CLAW.SPEED * CLAW.HOLD_MAX) / 1000)); g.p2 = now - CLAW.HOLD_MAX; dropClaw(g, now); changed = true; }
    } else if (g.end && now >= g.end && !applied.has(g.id) && g.res) {
      applied.add(g.id);
      const res = g.res, p = pile[res.i];
      if (res.kind === 'win' && p) {
        pile.splice(res.i, 1);
        const pl = PLUSH[p.k], c = card(g.by);
        c.claw[pl.id] = (c.claw[pl.id] ?? 0) + 1;
        wins.unshift({ by: g.by, k: p.k, at: now });
        achieve.award(g.by, 'clawWin');
        if (isRare(p.k)) achieve.award(g.by, 'clawRare');
        wins = wins.slice(0, 12);
        say(isRare(p.k) ? `RARE! ${nameOf(g.by)} won the ${pl.name.toLowerCase()} from the claw!` : `${nameOf(g.by)} won a ${pl.name.toLowerCase()} from the claw`);
        out.all({ op: 'clawwin', by: g.by, k: p.k, rare: isRare(p.k) });
      } else if (res.kind === 'slip' && p) { p.x = res.nx; p.y = res.ny; }
      topUp();
      keep();
      changed = true;
    } else if (g.end && now - g.end > CLAW.SHOW) { claw = null; changed = true; }
    if (applied.size > 200) applied.clear();
  }
  // the hockey table: whoever has gone leaves their end
  for (const s of [0, 1]) {
    const u = hk.sides[s];
    if (!u || u === HOUSE || here.has(u)) continue;
    if (hkOn()) { hk.sides[s] = ''; hkEnd(now, hk.sides[1 - s] ? 1 - s : -1, `${nameOf(u)} left`); }
    else { hk.sides[s] = ''; if (hk.sides[1 - s] === HOUSE) hk.sides[1 - s] = ''; }
    changed = true;
  }
  // the pinball table: whoever has gone, or has not been heard from in a while, leaves it
  if (pin && (!here.has(pin.by) || now - pin.seen > PIN.IDLE)) { pin = null; changed = true; }
  if (hkOn() && now - hk.seen > HK.IDLE) { hkEnd(now, -1, 'the match was left'); hk.sides = ['', '']; changed = true; }
  if (hk.phase === 'done' && now - hk.at > HK.SHOW) { hk.phase = 'wait'; hk.at = now; hk.win = undefined; changed = true; }
  if (hk.phase === 'wait' && (hk.sides[0] || hk.sides[1]) && now - hk.seen > HK.WAIT) { hk.sides = ['', '']; changed = true; }
  if (dirty) keep();
  if (changed) tell();
}

const game: FitGame = {
  start(o) {
    out = o;
    const saved = o.load<Record<string, Card>>('cards', {});
    cards = saved && typeof saved === 'object' ? saved : {};
    for (const c of Object.values(cards)) {
      for (const f of ['skee', 'skeeGames', 'hundreds', 'clawGoes', 'hkWins', 'hkHouse', 'hkPlayed', 'pin', 'pinGames'] as const) c[f] = Number(c[f]) || 0;
      if (!c.claw || typeof c.claw !== 'object') c.claw = {};
    }
    const p = o.load<Pile[]>('pile', []);
    pile = Array.isArray(p) ? p.filter((q) => q && Number.isInteger(q.k) && q.k >= 0 && q.k < PLUSH.length && Number.isFinite(q.x) && Number.isFinite(q.y))
      .map((q) => ({ k: q.k, x: q.x, y: q.y, r: Number(q.r) || 0 })) : [];
    topUp();
    const w = o.load<Arcade['wins']>('wins', []);
    wins = Array.isArray(w) ? w.filter((q) => q && typeof q.by === 'string' && Number.isInteger(q.k) && q.k >= 0 && q.k < PLUSH.length).slice(0, 12) : [];
    setInterval(tick, 250).unref?.();
    setInterval(() => { try { hkTick(); } catch (e) { console.error('[arcade] hockey:', e); } }, HK.TICK).unref?.();
  },
  hello: () => state(),
  message,
  // (never out.present() here: the server asks this while it works out who is present)
  playing: (uid) => {
    if (myLane(uid) >= 0) return { game: 'Skee-ball', waiting: false, says: 'in the arcade' };
    if (claw && claw.by === uid && (!claw.end || Date.now() < claw.end)) return { game: 'The claw', waiting: false, says: 'in the arcade' };
    const s = sideOf(uid);
    if (s >= 0) return { game: 'Air hockey', waiting: !hkOn(), says: 'in the arcade' };
    if (pin && pin.by === uid) return { game: 'Pinball', waiting: false, says: 'in the arcade' };
    return null;
  },
  going: () => (lanes.some((g) => g && !g.end) || (claw && !claw.end) || hkOn() || pin ? 'The arcade' : null),
};
export default game;
/** The match itself, live (for a test script to set the puck down somewhere). */
export const hockeyForTests = () => hk;
