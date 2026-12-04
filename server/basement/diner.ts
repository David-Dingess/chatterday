// The diner (scripts/basement/diner.py draws it; client/src/basement/diner.tsx is the page; the numbers both share are in
// client/src/basement/diner-logic.ts).
//
// The server keeps the orders and the plates, the grill and its shift, and the Regulars' tally:
//   - Anybody sat at the counter or in a booth may order a dish (one at a time). The house cooks it (each dish its own few
//     seconds), the bell dings, and the plate is put in front of their seat. Off-the-grill dishes go to the cook as
//     tickets while somebody is working the grill, and come out as well or as badly as they were cooked.
//   - Bites are taken one at a time; a finished plate counts on the Regulars board (kept for good) and is cleared away.
//   - One person at a time works the grill: a shift of tickets, each piece cooking at its own pace, flipped and served
//     by a click in the good band. The server says what each click comes to, from its own clock (the page's word on when
//     it clicked is taken only within a slow line's reach of it). The best shift is kept.
//   - The bell (anybody may ding it), and the gumball machine (a gumball of a random colour, said to everybody).
//
// No reset(): the tally, the best shift and the plates must come back after a restart. A shift does not (it is a minute
// and a half); a stale one is cleared by the tick (its cook gone, or its time up).
import {
  AWAY_MS, BITES, CHAR, CLEAR_MS, CUSTOMERS, DISH, DISH_OF, done, gapAt, grade, touch, TOUCH, GUMS, isDish, KIND_ODDS, KIND_OF, LAG_AHEAD, LAG_BEHIND, outcome, PTS, RATE,
  SHIFT_MS, SLOTS, WAIT_MS,
} from '../../client/src/basement/diner-logic.ts';
import type { Diner, Item, Kind, Order, Plate, Shift, ShiftEnd, Tally, Ticket } from '../../client/src/basement/diner-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';
import { LAYOUT } from '../../client/src/basement/diner.gen.ts';

const T = LAYOUT.things as { stools: number[]; booths: { seats: number[] }[]; cook: number };
/** The seats one can eat at: the stools and the booths (not the cook's place at the grill). */
const EAT_SEATS = new Set<number>([...T.stools, ...T.booths.flatMap((b) => b.seats)]);

let out: FitOut | null = null;
let cook: string | null = null;
let shift: Shift | null = null;
let last: ShiftEnd | null = null;
let orders: Order[] = [];
let plates: Record<string, Plate> = {};
let tally: Record<string, Tally> = {};
let best: Diner['best'] = null;
let bell = 0;
let gum: Diner['gum'] = null;
let nextId = 1;
let nextTicket = 0;
let lastTold = 0;
/** Who is here (as of the last tick: playing() must never ask out.present()), where each says they sit, and when each
 *  was last seen here (a plate is kept a while for somebody who has stepped out). */
let here = new Set<string>();
const seatOf = new Map<string, number>();
const seen = new Map<string, number>();
const lastAt = new Map<string, Map<string, number>>();

const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : NaN);
const nameOf = (uid: string) => out?.nameOf(uid) || tally[uid]?.name || 'Somebody';
const pick = <X,>(a: X[]) => a[Math.floor(Math.random() * a.length)];
/** Held to one of `op` every `ms` each. */
function often(uid: string, op: string, ms: number, now: number) {
  let m = lastAt.get(uid);
  if (!m) lastAt.set(uid, (m = new Map()));
  if (now - (m.get(op) ?? 0) < ms) return false;
  m.set(op, now);
  return true;
}

function state(): Diner {
  return { now: Date.now(), cook, shift, last, orders, plates, tally, best, bell, gum };
}
function tell() { lastTold = Date.now(); out?.all({ state: state() }); }
const keep = () => { if (!out) return; out.save('tally', tally); out.save('best', best); out.save('plates', plates); };

// ── the kitchen ──

/** The bell on the pass: an order up, or somebody dinging it. */
function ding(now: number, by = '') { bell = now; out?.all({ op: 'ding', by, at: now }); }

/** An order is up: its plate in front of its seat (replacing whatever was there). */
function serve(o: Order, now: number, how: { burnt?: boolean; raw?: boolean; cook?: string } = {}) {
  orders = orders.filter((x) => x.id !== o.id);
  plates[String(o.seat)] = { by: o.by, dish: o.dish, at: now, bites: 0, ...how };
  ding(now);
  out?.save('plates', plates);
}

/** An order the cook will not be cooking after all (they burnt it, or left): back to the house, a little sooner. */
function toHouse(orderId: number | undefined, now: number) {
  const o = orders.find((x) => x.id === orderId);
  if (o) { o.grill = false; o.ready = now + DISH[o.dish].ms * 0.6; }
}

function newTicket(now: number): Ticket {
  let r = Math.random() * 100, kind: Kind = 'burger';
  for (const [k, w] of KIND_ODDS) { if ((r -= w) < 0) { kind = k; break; } }
  return { id: nextId++, kind, who: pick(CUSTOMERS), at: now };
}

/** A piece onto the flat-top for a ticket, in a free place, if there is one. */
function place(s: Shift, t: Ticket, now: number): boolean {
  const used = new Set(s.items.map((i) => i.slot));
  const free = Array.from({ length: SLOTS }, (_, k) => k).filter((k) => !used.has(k));
  if (!free.length) return false;
  const [lo, hi] = RATE[t.kind];
  s.items.push({ id: t.id, slot: pick(free), kind: t.kind, side: 1, t0: now, rate: lo + Math.random() * (hi - lo), g1: '', p1: 0, who: t.who, ...(t.for ? { for: t.for, order: t.order } : {}) });
  return true;
}

function word(s: Shift, slot: number, w: string, good: boolean, now: number) {
  s.words = [...s.words.filter((x) => now - x.at < 1500 && x.slot !== slot), { slot, word: w, good, at: now }];
}

/** The shift is over: its score, the record, and anybody's order still on the grill back to the house. */
function endShift(now: number) {
  if (!shift) return;
  const s = shift;
  for (const it of s.items) if (it.order) toHouse(it.order, now);
  for (const t of s.rail) if (t.order) toHouse(t.order, now);
  const rec = s.well > 0 && (!best || s.pts > best.pts);
  if (rec) best = { name: s.name, pts: s.pts, well: s.well, at: now };
  if (s.well >= 10) achieve.award(s.by, 'grillShift');
  if (s.pts >= 200) achieve.award(s.by, 'grill200');
  last = { by: s.by, name: s.name, pts: s.pts, well: s.well, raw: s.raw, burnt: s.burnt, dropped: s.dropped, perfect: s.perfect, at: now, best: rec };
  shift = null;
  cook = null;
  keep();
  out?.all({ op: 'shiftEnd', end: last });                      // (told to everybody: the pages say it, and the bell rings)
  ding(now);
}

function startShift(uid: string, now: number) {
  cook = uid;
  shift = { by: uid, name: nameOf(uid), start: now, end: now + SHIFT_MS, items: [], rail: [], well: 0, raw: 0, burnt: 0, dropped: 0, pts: 0, perfect: 0, words: [] };
  nextTicket = now + 800;
  // anybody's grill order already cooking in the house goes to the new cook
  for (const o of orders) {
    if (!DISH[o.dish].grill || o.ready - now < 2500) continue;
    o.grill = true;
    shift.rail.push({ id: nextId++, kind: KIND_OF[o.dish]!, who: nameOf(o.by), at: now, for: o.by, order: o.id });
  }
}

/** A click on a piece on the flat-top: a flip (side one) or serving it (side two). */
function flip(uid: string, slot: number, at: number, now: number) {
  const s = shift;
  if (!s || s.by !== uid || now > s.end) return;
  const it = s.items.find((i) => i.slot === slot);
  if (!it) return;
  const t = Number.isFinite(at) ? Math.max(now - LAG_BEHIND, Math.min(now + LAG_AHEAD, at)) : now;
  const d = done(it, t), g = grade(d), p = touch(d);
  if (p === TOUCH) { s.perfect++; achieve.count(uid, 'grillPerfect'); }
  const how = (what: string) => (p === TOUCH ? `Perfect ${what}! +${p}` : p >= 3 ? `Good ${what} +${p}` : `Close one +${p}`);
  if (it.side === 1) {
    it.g1 = g; it.p1 = p; it.side = 2; it.t0 = t;
    word(s, slot, g === 'good' ? how('flip') : g === 'raw' ? 'Too soon: raw' : 'Too late: burnt', g === 'good', now);
    return;
  }
  // served: the two clicks' points (each from 1 at the band's edge to TOUCH at the tick), a friend's order more
  s.items = s.items.filter((i) => i !== it);
  const res = outcome(it.g1 || 'good', g);
  const mine = !!it.for;
  if (res === 'well') { s.well++; s.pts += it.p1 + p + (mine ? PTS.mine : 0); if (mine && it.for !== uid) achieve.award(uid, 'grillFriend'); } else if (res === 'raw') { s.raw++; s.pts += PTS.raw; } else { s.burnt++; s.pts += PTS.burnt; }
  word(s, slot, res === 'well' ? (mine ? `${how('serve')} for ${nameOf(it.for!)}` : how('serve')) : res === 'raw' ? (g === 'raw' ? 'Raw: too soon' : 'Raw inside') : (g === 'burnt' ? 'Burnt: too late' : 'Burnt underneath'), res === 'well', now);
  if (it.order) {
    const o = orders.find((x) => x.id === it.order);
    if (o) serve(o, now, { burnt: res === 'burnt', raw: res === 'raw', cook: uid });
  } else ding(now);
}

function tick() {
  if (!out) return;
  const now = Date.now();
  here = new Set(out.present());
  for (const uid of here) seen.set(uid, now);
  let changed = false;
  for (const uid of [...seatOf.keys()]) if (!here.has(uid)) seatOf.delete(uid);
  // the house cooks what it has; an order whose diner has gone is dropped
  for (const o of [...orders]) {
    if (!here.has(o.by) && now - (seen.get(o.by) ?? 0) > 20_000) { orders = orders.filter((x) => x !== o); changed = true; continue; }
    if (!o.grill && now >= o.ready) { serve(o, now); changed = true; }
  }
  // plates: a finished one is cleared after a while, and one whose diner has gone for a while
  for (const [k, p] of Object.entries(plates)) {
    const gone = !here.has(p.by) && now - (seen.get(p.by) ?? 0) > AWAY_MS;
    if ((p.bites >= BITES && now - p.at > CLEAR_MS) || gone || now - p.at > 2 * 60 * 60_000) { delete plates[k]; changed = true; out.save('plates', plates); }
  }
  // the grill
  if (shift) {
    const s = shift;
    if (!here.has(s.by) || now >= s.end) { endShift(now); changed = true; }
    else {
      // tickets in; pieces onto the flat-top as there is room; a ticket waiting too long walks out; charcoal scraped off
      if (now >= nextTicket) {
        s.rail.push(newTicket(now));
        nextTicket = now + gapAt((now - s.start) / SHIFT_MS) * (0.8 + Math.random() * 0.4);
        changed = true;
      }
      s.rail.sort((a, b) => (a.for ? 0 : 1) - (b.for ? 0 : 1) || a.at - b.at);
      while (s.rail.length && place(s, s.rail[0], now)) { s.rail.shift(); changed = true; }
      for (const t of [...s.rail]) {
        if (now - t.at > WAIT_MS && !t.for) { s.rail = s.rail.filter((x) => x !== t); s.dropped++; s.pts += PTS.dropped; changed = true; }
      }
      for (const it of [...s.items]) {
        if (done(it, now) >= CHAR) {
          s.items = s.items.filter((i) => i !== it);
          s.burnt++; s.pts += PTS.burnt;
          word(s, it.slot, 'Charcoal! Scraped off', false, now);
          if (it.order) toHouse(it.order, now);
          changed = true;
        }
      }
    }
  } else if (cook) { cook = null; changed = true; }
  if (changed || now - lastTold > 20_000) tell();
}

function message(uid: string, d: Record<string, unknown>) {
  if (!out) return;
  const now = Date.now();
  if (d.op === 'sit') {                                         // where I sit (or that I got up): leaving clears it anyway
    const n = num(d.seat);
    if (Number.isInteger(n) && EAT_SEATS.has(n) && out.present().includes(uid)) {
      const taken = [...seatOf].some(([u, k]) => k === n && u !== uid && here.has(u));
      if (taken) { seatOf.delete(uid); return; }                // (one person to a seat: their plate is theirs)
      seatOf.set(uid, n);
    } else seatOf.delete(uid);
    return;
  }
  if (!out.present().includes(uid)) return;                     // (only somebody here, online)
  here.add(uid);
  seen.set(uid, now);
  switch (d.op) {
    case 'order': {
      const dish = d.dish;
      if (!isDish(dish)) return;
      const seat = seatOf.get(uid);
      if (seat === undefined) return out.to(uid, { op: 'note', text: 'Sit at the counter or in a booth to order.' });
      if (orders.some((o) => o.by === uid)) return out.to(uid, { op: 'note', text: 'Your order is on its way.' });
      if (!often(uid, 'order', 1500, now)) return;
      const o: Order = { id: nextId++, by: uid, dish, seat, at: now, ready: now + DISH[dish].ms, grill: false };
      orders.push(o);
      const kind = KIND_OF[dish];
      if (kind && shift && cook && shift.end - now > 6000) {
        o.grill = true;
        shift.rail.push({ id: nextId++, kind, who: nameOf(uid), at: now, for: uid, order: o.id });
      }
      out.all({ op: 'ordered', by: uid, dish, at: now, cook: o.grill ? cook : '' });
      return tell();
    }
    case 'bite': {
      const seat = num(d.seat);
      if (!Number.isInteger(seat)) return;
      const p = plates[String(seat)];
      if (!p || p.by !== uid || p.bites >= BITES || !often(uid, 'bite', 350, now)) return;
      p.bites++;
      if (p.bites >= BITES) {
        p.at = now;
        const t = (tally[uid] ??= { name: nameOf(uid), n: {} });
        t.name = nameOf(uid);
        t.n[p.dish] = (t.n[p.dish] ?? 0) + 1;
        achieve.note(uid, 'dinerDishes', p.dish);
        if (p.dish === 'pie') achieve.count(uid, 'dinerPie');
        keep();
      } else out.save('plates', plates);
      return tell();
    }
    case 'cook': {
      if (shift || cook) return out.to(uid, { op: 'note', text: `${nameOf(cook ?? '')} is working the grill.` });
      if (!often(uid, 'cook', 1500, now)) return;
      startShift(uid, now);
      return tell();
    }
    case 'flip': {
      const slot = num(d.slot);
      if (!Number.isInteger(slot) || slot < 0 || slot >= SLOTS) return;
      flip(uid, slot, num(d.at), now);
      return tell();
    }
    case 'stop': {
      if (shift?.by !== uid) return;
      endShift(now);
      return tell();
    }
    case 'bell': {
      if (!often(uid, 'bell', 1200, now)) return;
      ding(now, uid);
      return;
    }
    case 'gumball': {
      if (!often(uid, 'gumball', 2500, now)) return;
      const [colour, hex] = pick(GUMS);
      gum = { by: uid, name: nameOf(uid), colour, at: now };
      out.all({ op: 'gum', by: uid, name: gum.name, colour, hex, at: now });
      return;
    }
  }
}

const game: FitGame = {
  start(o) {
    out = o;
    const t = o.load<Record<string, Tally>>('tally', {});
    tally = {};
    if (t && typeof t === 'object') {
      for (const [uid, r] of Object.entries(t)) {
        if (!r || typeof r !== 'object' || typeof r.n !== 'object' || !r.n) continue;
        const n: Tally['n'] = {};
        for (const [k, v] of Object.entries(r.n)) if (isDish(k)) n[k] = Math.max(0, Math.floor(Number(v) || 0));
        tally[uid] = { name: typeof r.name === 'string' ? r.name : 'Somebody', n };
      }
    }
    const b = o.load<Diner['best']>('best', null);
    best = b && typeof b.name === 'string' && Number.isFinite(Number(b.pts)) ? { name: b.name, pts: Number(b.pts), well: Number(b.well) || 0, at: Number(b.at) || 0 } : null;
    const p = o.load<Record<string, Plate>>('plates', {});
    plates = {};
    if (p && typeof p === 'object') {
      for (const [k, v] of Object.entries(p)) {
        const n = Number(k);
        if (!EAT_SEATS.has(n) || !v || typeof v !== 'object' || typeof v.by !== 'string' || !isDish(v.dish)) continue;
        plates[k] = { by: v.by, dish: v.dish, at: Number(v.at) || Date.now(), bites: Math.max(0, Math.min(BITES, Math.floor(Number(v.bites) || 0))), ...(v.burnt ? { burnt: true } : {}), ...(v.raw ? { raw: true } : {}), ...(typeof v.cook === 'string' && v.cook ? { cook: v.cook } : {}) };
        seen.set(v.by, Date.now());                             // (time for them to come back after the restart)
      }
    }
    setInterval(tick, 200).unref?.();
  },
  hello: () => state(),
  message,
  // (never out.present() here: the server asks this while it works out who is present)
  playing: (uid) => (cook === uid && shift?.by === uid && here.has(uid) ? { game: 'The grill', waiting: false, says: 'working the grill' } : null),
  going: () => (shift ? 'The grill' : null),
};
export default game;
