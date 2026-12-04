// The speakeasy (scripts/basement/speakeasy.py draws it; client/src/basement/speakeasy.tsx is the page; the rules and
// numbers both share are in client/src/basement/speakeasy-logic.ts). Play chips only: nothing here is money.
//
// The server decides everything and keeps:
//   - Everybody's chips, for good (saved): 1,000 to start; the cashier stakes anybody broke 100 once a day. The board
//     at the cage: the richest, and the biggest single wins (one each).
//   - Roulette: one table for everybody standing at it. A window for bets that opens with the first chip laid and
//     closes twenty seconds later; the number is drawn here as it closes, the wheel spins for all (every page runs the
//     same ball from the spin's start and the number: speakeasy-logic.ts ballAt), and the bets are paid. Again for as
//     long as anybody stands at the table.
//   - Blackjack: five seats against the house. Bets in a window, then the deal from a six-deck shoe; each seat acts in
//     turn with a time limit (hit, stand, double, split); the dealer stands on seventeen; a blackjack pays three to two.
//     The hole card is never sent until it is turned over.
//   - Three slot machines: the reels' stops are drawn here at the pull, the win paid at once (the page shows it when
//     the reels stop). Three sevens is the jackpot, announced to everybody there.
//   - Small things everybody sees: the password at the peephole (whatever it is, in you go, with a remark), the
//     drummer's rimshot, the alley cat, the cashier's bell.
//
// No reset(): the chips must come back after a restart. A restart in the middle of a spin or a hand gives every
// stake still on a table back to its owner (saved as it is laid: `pending`).
import crypto from 'node:crypto';
import {
  BET_MS, BJ_BET_MS, BJ_MAX, BJ_MIN, BJ_SEATS, BROKE, canDouble, canSplit, CUT, dayOf, DEALER_STEP, DECKS, DENOMS, isBet,
  isJackpot, isNatural, odds, PAY_MS, payOf, REEL_DONE, ROUL_MAX, SHOW_MS, SLOT_BETS, SPIN_MS, STAKE, START, total, TURN_MS, wins,
} from '../../client/src/basement/speakeasy-logic.ts';
import type { Bj, BjSeat, Board, Hand, Roul, Slot, Speak } from '../../client/src/basement/speakeasy-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';

const TOP = 8;
const SLOT_HOLD = 60_000;
let out: FitOut | null = null;
let lastTold = 0;
/** Who is here (as of the last tick: playing() must never ask out.present()). */
let here = new Set<string>();
const lastAt = new Map<string, Map<string, number>>();

type Wallet = { name: string; chips: number; staked: string };
let wallets: Record<string, Wallet> = {};
let bigWins: Record<string, { name: string; n: number; game: string }> = {};

const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : NaN);
const nameOf = (uid: string) => out?.nameOf(uid) || 'Somebody';
const rand = (n: number) => crypto.randomInt(n);
function often(uid: string, op: string, ms: number, now: number) {
  let m = lastAt.get(uid);
  if (!m) lastAt.set(uid, (m = new Map()));
  if (now - (m.get(op) ?? 0) < ms) return false;
  m.set(op, now);
  return true;
}

// ── chips ──

function wallet(uid: string): Wallet {
  let w = wallets[uid];
  if (!w) wallets[uid] = w = { name: nameOf(uid), chips: START, staked: '' };
  w.name = nameOf(uid);
  return w;
}
let dirty = false;
const keepWallets = () => { dirty = true; };
function flushWallets() {
  if (!dirty) return;
  dirty = false;
  out?.save('wallets', wallets);
}
/** Takes chips off somebody, if they have them. */
function spend(uid: string, n: number): boolean {
  const w = wallet(uid);
  if (!(n > 0) || w.chips < n) return false;
  w.chips -= n;
  keepWallets();
  return true;
}
function give(uid: string, n: number) {
  if (!(n > 0)) return;
  const w = wallet(uid);
  w.chips += n;
  keepWallets();
  if (w.chips >= 10_000) achieve.award(uid, 'highRoller');
}
/** A win to put on the board, if it is their best. */
function bigWin(uid: string, n: number, game: string) {
  if (!(n > 0)) return;
  const b = bigWins[uid];
  if (b && b.n >= n) return;
  bigWins[uid] = { name: nameOf(uid), n, game };
  out?.save('bigWins', bigWins);
}
const rich = (): Board => Object.entries(wallets).map(([uid, w]) => ({ uid, name: w.name, n: w.chips })).sort((a, b) => b.n - a.n || a.name.localeCompare(b.name)).slice(0, TOP);
const best = (): Board => Object.entries(bigWins).map(([uid, w]) => ({ uid, name: w.name, n: w.n, game: w.game })).sort((a, b) => b.n - a.n || a.name.localeCompare(b.name)).slice(0, TOP);

/** Stakes still on a table (given back if the server stops before they are settled). */
function pending(): { uid: string; amt: number }[] {
  const p: { uid: string; amt: number }[] = [];
  if (roul.phase === 'bet' || roul.phase === 'spin') for (const b of roul.bets) p.push({ uid: b.uid, amt: b.amt });
  for (const s of bj.seats) {
    if (!s) continue;
    if (s.bet > 0) p.push({ uid: s.uid, amt: s.bet });
    if (bj.phase === 'play' || bj.phase === 'dealer') for (const h of s.hands) if (!h.result) p.push({ uid: s.uid, amt: h.bet });
  }
  return p;
}
const keepPending = () => out?.save('pending', pending());
/** Chips somebody has on a table just now. */
const onTable = (uid: string) => pending().filter((p) => p.uid === uid).reduce((a, p) => a + p.amt, 0);

// ── roulette ──

let roul: Roul = { phase: 'idle', at: 0, ends: 0, n: null, bets: [], players: [], last: [], paid: [], spin: 0 };

function rjoin(uid: string) {
  if (roul.players.some((p) => p.uid === uid)) return;
  const used = new Set(roul.players.map((p) => p.col));
  let col = 0;
  while (used.has(col) && col < 7) col++;
  roul.players.push({ uid, col });
  if (roul.phase === 'idle') { roul.phase = 'bet'; roul.at = Date.now(); roul.ends = 0; }
}
function rleave(uid: string) {
  // (chips already on the layout stay there and are paid as ever)
  roul.players = roul.players.filter((p) => p.uid !== uid);
}
function rbet(uid: string, key: string, amt: number, now: number): string | null {
  if (roul.phase !== 'bet') return 'No more bets: the wheel is spinning.';
  if (roul.ends && now > roul.ends - 300) return 'No more bets.';
  if (!isBet(key) || !DENOMS.includes(amt)) return null;
  rjoin(uid);
  const mine = roul.bets.filter((b) => b.uid === uid).reduce((a, b) => a + b.amt, 0);
  if (mine + amt > ROUL_MAX) return `The table limit is ${ROUL_MAX.toLocaleString()} a spin.`;
  if (!spend(uid, amt)) return 'Not enough chips for that one.';
  const had = roul.bets.find((b) => b.uid === uid && b.key === key);
  if (had) had.amt += amt; else roul.bets.push({ uid, key, amt });
  if (!roul.ends) roul.ends = now + BET_MS;
  keepPending();
  return '';
}
function rclear(uid: string) {
  if (roul.phase !== 'bet') return;
  const mine = roul.bets.filter((b) => b.uid === uid);
  if (!mine.length) return;
  give(uid, mine.reduce((a, b) => a + b.amt, 0));
  roul.bets = roul.bets.filter((b) => b.uid !== uid);
  if (!roul.bets.length) roul.ends = 0;
  keepPending();
}
function roulTick(now: number): boolean {
  roul.players = roul.players.filter((p) => here.has(p.uid));
  if (roul.phase === 'bet' && roul.ends && now >= roul.ends) {
    roul.n = rand(37);
    roul.phase = 'spin'; roul.at = now; roul.ends = now + SPIN_MS; roul.spin++;
    out?.all({ op: 'spin', n: null });
    return true;
  }
  if (roul.phase === 'spin' && now >= roul.ends) {
    const n = roul.n!;
    const by = new Map<string, { stake: number; back: number }>();
    for (const b of roul.bets) {
      const r = by.get(b.uid) ?? { stake: 0, back: 0 };
      r.stake += b.amt;
      if (wins(b.key, n)) {
        r.back += b.amt * (odds(b.key) + 1);
        if (b.key[0] === 'n') achieve.award(b.uid, 'rouletteStraight');
      }
      by.set(b.uid, r);
    }
    roul.paid = [];
    for (const [uid, r] of by) {
      give(uid, r.back);
      roul.paid.push({ uid, net: r.back - r.stake, back: r.back });
      bigWin(uid, r.back - r.stake, 'roulette');
      achieve.count(uid, 'rouletteSpins');
    }
    roul.last = [n, ...roul.last].slice(0, 14);
    roul.phase = 'pay'; roul.at = now; roul.ends = now + PAY_MS;
    keepPending();
    out?.save('roulLast', roul.last);
    return true;
  }
  if (roul.phase === 'pay' && now >= roul.ends) {
    roul.bets = []; roul.paid = []; roul.n = null;
    roul.phase = roul.players.length ? 'bet' : 'idle'; roul.at = now; roul.ends = 0;
    return true;
  }
  if (roul.phase === 'bet' && !roul.players.length && !roul.bets.length) { roul.phase = 'idle'; return true; }
  return false;
}

// ── blackjack ──

let shoe: number[] = [];
let hole = -1;                                                  // the dealer's hole card, kept here until it is turned
let bj: Bj = { phase: 'idle', ends: 0, seats: Array(BJ_SEATS).fill(null), dealer: [], turn: null, left: 0, round: 0 };
let dealerAt = 0;

function shuffle() {
  shoe = [];
  for (let d = 0; d < DECKS; d++) for (let c = 0; c < 52; c++) shoe.push(c);
  for (let i = shoe.length - 1; i > 0; i--) { const j = rand(i + 1); [shoe[i], shoe[j]] = [shoe[j], shoe[i]]; }
}
const draw = () => { if (!shoe.length) shuffle(); return shoe.pop()!; };
const seatOf = (uid: string) => bj.seats.findIndex((s) => s?.uid === uid);
const inHand = (s: BjSeat | null) => !!s && s.hands.length > 0 && (bj.phase === 'play' || bj.phase === 'dealer');

function bjsit(uid: string, k: number): string | null {
  if (!Number.isInteger(k) || k < 0 || k >= BJ_SEATS) return null;
  const cur = seatOf(uid);
  if (cur === k) return '';
  const s = bj.seats[k];
  if (s && s.uid !== uid) {
    if (here.has(s.uid) || inHand(s) || s.bet > 0) return `${s.name} is sitting there.`;
  }
  if (cur >= 0) {
    const c = bj.seats[cur]!;
    if (inHand(c)) return 'Finish this hand first.';
    if (c.bet > 0) give(uid, c.bet);
    bj.seats[cur] = null;
  }
  bj.seats[k] = { uid, name: nameOf(uid), bet: 0, last: 0, hands: [] };
  if (bj.phase === 'idle') { bj.phase = 'bet'; bj.ends = 0; }
  keepPending();
  return '';
}
function bjleave(uid: string) {
  const k = seatOf(uid);
  if (k < 0) return;
  const s = bj.seats[k]!;
  if (inHand(s)) {
    // up in the middle of a hand: it stands where it is, and the seat is freed when the hand is settled
    for (const h of s.hands) h.done = true;
    gone.add(uid);
    if (bj.turn && bj.turn[0] === k) nextTurn(Date.now());
    return;
  }
  if (s.bet > 0) give(uid, s.bet);
  bj.seats[k] = null;
  keepPending();
}
/** Players who got up mid-hand: their seats are freed when it is settled. */
const gone = new Set<string>();

function bjbet(uid: string, amt: number, now: number): string | null {
  const k = seatOf(uid);
  if (k < 0) return 'Sit at the table first.';
  if (bj.phase !== 'bet' && bj.phase !== 'idle') return 'Wait for the next hand.';
  if (!Number.isInteger(amt) || amt < 0 || amt > BJ_MAX || (amt && amt < BJ_MIN) || amt % 5) return null;
  const s = bj.seats[k]!;
  if (s.bet > 0) give(uid, s.bet);
  s.bet = 0;
  if (amt && !spend(uid, amt)) { keepPending(); return 'Not enough chips for that.'; }
  s.bet = amt;
  if (amt) s.last = amt;
  bj.phase = 'bet';
  if (amt && !bj.ends) bj.ends = now + BJ_BET_MS;
  const sat = bj.seats.filter((x): x is BjSeat => !!x && here.has(x.uid));
  if (sat.length && sat.every((x) => x.bet > 0)) bj.ends = Math.min(bj.ends || now + 1200, now + 1200);      // everybody is in: deal
  if (!bj.seats.some((x) => x && x.bet > 0)) bj.ends = 0;
  keepPending();
  return '';
}

function deal(now: number) {
  if (shoe.length < CUT) { shuffle(); out?.all({ op: 'note', text: 'The dealer shuffles a fresh shoe.' }); }
  bj.round++;
  for (const s of bj.seats) if (s) s.hands = s.bet > 0 ? [{ cards: [], bet: s.bet, doubled: false, split: false, done: false }] : [];
  for (const s of bj.seats) if (s) s.bet = 0;
  const playing = bj.seats.filter((s): s is BjSeat => !!s && s.hands.length > 0);
  for (let r = 0; r < 2; r++) {
    for (const s of playing) s.hands[0].cards.push(draw());
    if (r === 0) bj.dealer = [draw()]; else hole = draw();
  }
  bj.dealer = [bj.dealer[0], -1];
  bj.phase = 'play';
  for (const s of playing) {
    achieve.count(s.uid, 'bjHands');
    if (isNatural(s.hands[0])) { s.hands[0].done = true; achieve.award(s.uid, 'bjNatural'); }
  }
  out?.all({ op: 'deal', round: bj.round });
  // the dealer looks under an ace or a ten for a blackjack
  const up = bj.dealer[0];
  if ((up % 13 === 0 || up % 13 >= 9) && total([up, hole]).n === 21) {
    bj.dealer = [up, hole];
    out?.all({ op: 'note', text: 'The dealer has blackjack.' });
    return settle(now);
  }
  bj.turn = null;
  nextTurn(now);
}
function nextTurn(now: number) {
  for (let k = 0; k < BJ_SEATS; k++) {
    const s = bj.seats[k];
    if (!s) continue;
    for (let h = 0; h < s.hands.length; h++) {
      if (!s.hands[h].done) { bj.turn = [k, h]; bj.ends = now + TURN_MS; return; }
    }
  }
  bj.turn = null;
  bj.phase = 'dealer';
  bj.dealer = [bj.dealer[0], hole];
  dealerAt = now + DEALER_STEP;
  bj.ends = 0;
}
function dealerTick(now: number): boolean {
  if (now < dealerAt) return false;
  const live = bj.seats.some((s) => s?.hands.some((h) => total(h.cards).n <= 21 && !isNatural(h)));
  if (live && total(bj.dealer).n < 17) {
    bj.dealer.push(draw());
    dealerAt = now + DEALER_STEP;
    return true;
  }
  settle(now);
  return true;
}
function settle(now: number) {
  const d = total(bj.dealer).n;
  const dealerBj = bj.dealer.length === 2 && d === 21;
  for (const s of bj.seats) {
    if (!s || !s.hands.length) continue;
    let back = 0, stake = 0, wonAll = s.hands.length > 1;
    for (const h of s.hands) {
      const p = total(h.cards).n;
      stake += h.bet;
      if (p > 21) { h.result = 'bust'; h.paid = 0; }
      else if (isNatural(h)) { h.result = dealerBj ? 'push' : 'bj'; h.paid = dealerBj ? h.bet : h.bet + Math.floor(h.bet * 1.5); }
      else if (dealerBj) { h.result = 'lose'; h.paid = 0; }
      else if (d > 21 || p > d) { h.result = 'win'; h.paid = h.bet * 2; }
      else if (p === d) { h.result = 'push'; h.paid = h.bet; }
      else { h.result = 'lose'; h.paid = 0; }
      if (h.result !== 'win' && h.result !== 'bj') wonAll = false;
      back += h.paid;
    }
    give(s.uid, back);
    bigWin(s.uid, back - stake, 'blackjack');
    if (wonAll) achieve.award(s.uid, 'bjSplitWin');
  }
  bj.turn = null;
  bj.phase = 'done';
  bj.ends = now + SHOW_MS;
  keepPending();
}
function bjTick(now: number): boolean {
  let changed = false;
  // seats whose player has gone (not in a hand): freed, their bet given back
  for (let k = 0; k < BJ_SEATS; k++) {
    const s = bj.seats[k];
    if (s && !here.has(s.uid) && !inHand(s)) {
      if (s.bet > 0) give(s.uid, s.bet);
      bj.seats[k] = null; gone.delete(s.uid); changed = true; keepPending();
    }
    // gone mid-hand: whatever is left of it stands
    else if (s && !here.has(s.uid) && inHand(s) && s.hands.some((h) => !h.done)) { for (const h of s.hands) h.done = true; gone.add(s.uid); if (bj.turn?.[0] === k) nextTurn(now); changed = true; }
  }
  if (bj.phase === 'bet') {
    if (bj.ends && now >= bj.ends) {
      if (bj.seats.some((s) => s && s.bet > 0)) deal(now); else { bj.ends = 0; }
      return true;
    }
    if (!bj.seats.some(Boolean)) { bj.phase = 'idle'; bj.ends = 0; return true; }
  }
  if (bj.phase === 'play' && bj.turn) {
    const [k, h] = bj.turn;
    const hand = bj.seats[k]?.hands[h];
    if (!hand) { nextTurn(now); return true; }
    if (now >= bj.ends) {                                             // out of time: it stands
      hand.done = true;
      out?.all({ op: 'note', text: `${bj.seats[k]!.name} runs out of time and stands.` });
      nextTurn(now);
      return true;
    }
  }
  if (bj.phase === 'dealer') return dealerTick(now) || changed;
  if (bj.phase === 'done' && now >= bj.ends) {
    for (let k = 0; k < BJ_SEATS; k++) {
      const s = bj.seats[k];
      if (!s) continue;
      s.hands = [];
      if (gone.has(s.uid) || !here.has(s.uid)) { bj.seats[k] = null; gone.delete(s.uid); }
    }
    bj.dealer = [];
    bj.phase = bj.seats.some(Boolean) ? 'bet' : 'idle';
    bj.ends = 0;
    return true;
  }
  return changed;
}
function bjact(uid: string, what: string, now: number): string | null {
  if (bj.phase !== 'play' || !bj.turn) return null;
  const [k, hi] = bj.turn;
  const s = bj.seats[k];
  if (!s || s.uid !== uid) return null;
  const h = s.hands[hi];
  if (what === 'stand') { h.done = true; nextTurn(now); return ''; }
  if (what === 'hit') {
    h.cards.push(draw());
    const t = total(h.cards).n;
    if (t >= 21) { h.done = true; nextTurn(now); } else bj.ends = now + TURN_MS;
    return '';
  }
  if (what === 'double') {
    if (!canDouble(h)) return null;
    if (!spend(uid, h.bet)) return 'Not enough chips to double.';
    h.bet *= 2; h.doubled = true;
    h.cards.push(draw());
    h.done = true;
    keepPending();
    nextTurn(now);
    return '';
  }
  if (what === 'split') {
    if (!canSplit(h, s.hands.length)) return null;
    if (!spend(uid, h.bet)) return 'Not enough chips to split.';
    const aces = h.cards[0] % 13 === 0;
    const a: Hand = { cards: [h.cards[0], draw()], bet: h.bet, doubled: false, split: true, done: aces };
    const b: Hand = { cards: [h.cards[1], draw()], bet: h.bet, doubled: false, split: true, done: aces };
    for (const x of [a, b]) if (total(x.cards).n === 21) x.done = true;
    s.hands.splice(hi, 1, a, b);
    keepPending();
    if (a.done) nextTurn(now); else bj.ends = now + TURN_MS;
    return '';
  }
  return null;
}
/** The table as it may be shown: the hole card face down until it is turned. */
const bjOut = (): Bj => ({ ...bj, left: shoe.length });

// ── slots ──

let slots: Slot[] = [0, 1, 2].map(() => ({ uid: null, name: '', seen: 0, spin: null }));
let pulls = 0;

function pull(uid: string, m: number, bet: number, now: number): string | null {
  if (!Number.isInteger(m) || m < 0 || m > 2 || !SLOT_BETS.includes(bet)) return null;
  const s = slots[m];
  if (s.uid && s.uid !== uid && here.has(s.uid) && now - s.seen < SLOT_HOLD) return `${s.name} is playing that one.`;
  if (s.spin && now - s.spin.at < REEL_DONE) return null;                  // (still spinning: nothing happens, and nobody hears a pull)
  const other = slots.findIndex((x, k) => k !== m && x.uid === uid);
  if (other >= 0) slots[other].uid = null;
  if (!spend(uid, bet)) return 'Not enough chips for a pull.';
  const stops = [rand(24), rand(24), rand(24)];
  const win = payOf(stops) * bet;
  s.uid = uid; s.name = nameOf(uid); s.seen = now;
  s.spin = { by: uid, at: now, stops, bet, win, n: ++pulls };
  give(uid, win);
  bigWin(uid, win - bet, 'the slots');
  achieve.count(uid, 'slotPulls');
  if (isJackpot(stops)) {
    achieve.award(uid, 'slotsJackpot');
    out?.all({ op: 'jackpot', m, by: uid, name: nameOf(uid), win, at: now });
  }
  return '';
}

// ── the state, the tick ──

function state(): Speak {
  const chips: Record<string, number> = {};
  for (const [uid, w] of Object.entries(wallets)) chips[uid] = w.chips;
  const today = dayOf(Date.now());
  return {
    now: Date.now(), chips, staked: Object.entries(wallets).filter(([, w]) => w.staked === today).map(([uid]) => uid),
    rich: rich(), wins: best(), roul, bj: bjOut(), slots,
  };
}
function tell() { lastTold = Date.now(); flushWallets(); out?.all({ state: state() }); }

function tick() {
  if (!out) return;
  const now = Date.now();
  here = new Set(out.present());
  let changed = roulTick(now);
  changed = bjTick(now) || changed;
  for (const s of slots) {
    if (s.uid && here.has(s.uid)) s.seen = Math.max(s.seen, s.spin?.at ?? 0);
    if (s.uid && (!here.has(s.uid) || now - s.seen > SLOT_HOLD)) { s.uid = null; changed = true; }
  }
  if (changed || now - lastTold > 30_000) tell();
  else flushWallets();
}

// ── messages ──

const REMARKS = [
  'Close enough. Get in, quick.', "That's last week's. Fine, fine: in you go.", 'Never heard it in my life. In.', 'Joe sent you? Inside.',
  "Louder, I can't hear you... Ah, forget it. Come in.", 'Wipe your feet.', 'Swell. Mind the step.', "That's not it, but you've got an honest face.",
  "Shh! Not so loud. In.", 'Who told you that one? Never mind. Hurry up.', 'Right you are, pal.', "The cops don't say please. In you get.",
];

function message(uid: string, d: Record<string, unknown>) {
  if (!out) return;
  const now = Date.now();
  if (!out.present().includes(uid)) return;                     // (only somebody here, online)
  here.add(uid);
  const say = (r: string | null) => { if (r) out!.to(uid, { op: 'note', text: r }); };
  switch (d.op) {
    case 'rjoin': { if (!often(uid, 'rj', 500, now)) return; rjoin(uid); return tell(); }
    case 'rleave': { if (!often(uid, 'rl', 500, now)) return; rleave(uid); return tell(); }
    case 'rbet': {
      if (!often(uid, 'rbet', 100, now)) return;
      const key = typeof d.key === 'string' ? d.key : '', amt = num(d.amt);
      const r = rbet(uid, key, amt, now);
      if (r === '') { out.all({ op: 'chip', by: uid, key }); return tell(); }
      return say(r);
    }
    case 'rclear': { if (!often(uid, 'rclear', 400, now)) return; rclear(uid); return tell(); }
    case 'bjsit': { if (!often(uid, 'bjsit', 600, now)) return; const r = bjsit(uid, num(d.seat)); say(r); return tell(); }
    case 'bjleave': { if (!often(uid, 'bjleave', 600, now)) return; bjleave(uid); return tell(); }
    case 'bjbet': { if (!often(uid, 'bjbet', 250, now)) return; const r = bjbet(uid, num(d.amt), now); say(r); return tell(); }
    case 'bj': {
      if (!often(uid, 'bj', 250, now)) return;
      const what = typeof d.what === 'string' ? d.what : '';
      const r = bjact(uid, what, now);
      if (r === '') out.all({ op: 'card', by: uid, what });
      say(r);
      return tell();
    }
    case 'pull': {
      if (!often(uid, 'pull', 400, now)) return;
      const r = pull(uid, num(d.m), num(d.bet), now);
      if (r === '') out.all({ op: 'pull', m: num(d.m), by: uid });
      say(r);
      return tell();
    }
    case 'slotleave': {
      const m = num(d.m);
      if (!Number.isInteger(m) || m < 0 || m > 2 || slots[m].uid !== uid) return;
      slots[m].uid = null;
      return tell();
    }
    case 'stake': {                                             // the cashier: broke, once a day
      if (!often(uid, 'stake', 1500, now)) return;
      const w = wallet(uid), today = dayOf(now);
      if (w.chips >= BROKE || onTable(uid) > 0) return say(`You have ${w.chips.toLocaleString()} chips. The cashier only stakes the broke.`);
      if (w.staked === today) return say('One stake a day, the cashier says. Come back tomorrow.');
      w.staked = today;
      give(uid, STAKE);
      achieve.award(uid, 'staked');
      out.all({ op: 'staked', by: uid, name: nameOf(uid) });
      return tell();
    }
    case 'chips': { wallet(uid); return tell(); }                  // (opening the cashier's window: a wallet, if none yet)
    case 'pw': {                                                // the password, at the peephole
      if (!often(uid, 'pw', 2500, now)) return;
      const text = (typeof d.text === 'string' ? d.text : '').replace(/[\u0000-\u001f]/g, '').trim().slice(0, 30);
      out.all({ op: 'pw', by: uid, name: nameOf(uid), text, remark: REMARKS[rand(REMARKS.length)], at: now });
      achieve.award(uid, 'speakPassword');
      return;
    }
    case 'rim': { if (!often(uid, 'rim', 1500, now)) return; out.all({ op: 'rim', by: uid, at: now }); return; }
    case 'cat': { if (!often(uid, 'cat', 2000, now)) return; out.all({ op: 'cat', by: uid, mood: rand(3), at: now }); return; }
    case 'ding': { if (!often(uid, 'ding', 1500, now)) return; out.all({ op: 'ding', by: uid, at: now }); return; }
  }
}

function load(o: FitOut) {
  const w = o.load<Record<string, Wallet>>('wallets', {});
  wallets = {};
  if (w && typeof w === 'object') {
    for (const [uid, v] of Object.entries(w)) {
      const chips = Number(v?.chips);
      if (typeof uid === 'string' && uid && Number.isFinite(chips)) wallets[uid] = { name: String(v.name ?? ''), chips: Math.max(0, Math.floor(chips)), staked: String(v.staked ?? '') };
    }
  }
  const b = o.load<typeof bigWins>('bigWins', {});
  bigWins = {};
  if (b && typeof b === 'object') {
    for (const [uid, v] of Object.entries(b)) if (v && Number.isFinite(Number(v.n))) bigWins[uid] = { name: String(v.name ?? ''), n: Math.floor(Number(v.n)), game: String(v.game ?? '') };
  }
  // stakes left on a table when the server last stopped: given back
  const p = o.load<{ uid: string; amt: number }[]>('pending', []);
  if (Array.isArray(p)) {
    for (const x of p) {
      const amt = Number(x?.amt);
      if (typeof x?.uid === 'string' && Number.isFinite(amt) && amt > 0 && amt <= 100_000) {
        const wl = wallets[x.uid] ?? (wallets[x.uid] = { name: '', chips: START, staked: '' });
        wl.chips += Math.floor(amt);
      }
    }
    if (p.length) { o.save('pending', []); o.save('wallets', wallets); }
  }
  const l = o.load<number[]>('roulLast', []);
  roul.last = Array.isArray(l) ? l.filter((n) => Number.isInteger(n) && n >= 0 && n <= 36).slice(0, 14) : [];
}

const game: FitGame = {
  start(o) {
    out = o;
    load(o);
    shuffle();
    setInterval(tick, 250).unref?.();
  },
  hello: () => state(),
  message,
  // (never out.present() here: the server asks this while it works out who is present)
  playing: (uid) => {
    if (!here.has(uid)) return null;
    if (seatOf(uid) >= 0) {
      const s = bj.seats[seatOf(uid)]!;
      return { game: 'Blackjack', waiting: !s.hands.length && !s.bet, says: 'playing blackjack' };
    }
    if (slots.some((s) => s.uid === uid)) return { game: 'The slots', waiting: false, says: 'on the slots' };
    if (roul.players.some((p) => p.uid === uid)) return { game: 'Roulette', waiting: !roul.bets.some((b) => b.uid === uid), says: 'at the roulette table' };
    return null;
  },
  going: () => (bj.phase === 'play' || bj.phase === 'dealer' ? 'Blackjack' : roul.phase === 'spin' ? 'Roulette' : null),
};
export default game;
