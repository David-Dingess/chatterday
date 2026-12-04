// The gas station (scripts/basement/gasstation.py draws it; client/src/basement/gasstation.tsx is the page; the numbers
// both share are in client/src/basement/gasstation-logic.ts).
//
// The server keeps:
//   - the four nozzles (two islands, a hose either side). Somebody takes one (the page has walked them to it), squeezes,
//     lets go; the server works out from its own clock (the page's word on when is taken only within a slow line's reach)
//     how far the dollars got, and that is the fill, scored there and then. Each fill's flow (its pace and its surge)
//     never leaves the server: the pages are told where the dollars are a few times a second and run on from there, so
//     no page can work out the exact moment of $20.00. Dead on $20.00 is a perfect stop. The $20.00 Club (perfect stops per person) and the closest near miss are kept for good. The nozzle stays in
//     hand, its result showing, while its pumper stays; walking off hangs it up (the page says so).
//   - the scratch-offs: three free a day each (the house's clock), each ticket decided when the clerk hands it over and sent
//     to its owner only; scratched, its prize goes on the winnings (kept for good), and a big win is told to everybody.
//   - the slushie cups, everybody's (their layers are drawn over them for everybody), and brain freeze. Kept for good, so
//     a restart or a reload leaves your cup in your hand; thrown away only once you have been gone a while.
//   - the pay phone, which rings now and then while anybody is here (the first to answer hears a wrong number), and
//     the cat's purrs.
// FitOut says nothing of where people stand, so each request to use a thing (a nozzle, the clerk, the slushie machine,
// the phone, the cat) carries the page's word on where its sender stands, and it must be by the thing (REACH).
//
// No reset(): the club, the winnings, the day's tickets, open tickets and cups must come back after a restart. A fill is
// a few seconds and is not kept; a stale one is cleared by the tick (its pumper gone, or idle).
import {
  CUP, CUP_MS, CUTOFF, cutoffAt, dayOf, FLOW_A, FLOW_MAX, FLOW_P, FLOW_R, FREE_TICKETS, FREEZE_MS, FREEZE_N, FREEZE_WINDOW, IDLE_MS, isFlavour,
  JACKPOT, LAG_BEHIND, NEAR, near, ODDS_OF, PRIZES, pumped, PUMPS, REACH, RING_GAP, RING_MS, SYNC_MS, TARGET, tripleOf,
} from '../../client/src/basement/gasstation-logic.ts';
import type { Cup, Flow, Miss, Pump, PumpEnd, PumpRow, Ring, Station, Ticket, Winnings } from '../../client/src/basement/gasstation-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';
import { LAYOUT } from '../../client/src/basement/gasstation.gen.ts';

const T = LAYOUT.things as Record<string, any>;
/** Where somebody using each thing stands. */
const SPOTS = (T.pumps as { spot: number[] }[]).map((q) => q.spot);
const CLERK = T.clerk.foot as number[], SLUSH = T.slushie.foot as number[], PHONE = T.phone.foot as number[];
const CAT = [T.cat[0] + 8, T.dumpster[1] + T.dumpster[3] + 6];
/** Somebody gone this long loses their cup (and nobody does in the first minute after a start: people rejoin). */
const CUP_AWAY = 3 * 60_000, REJOIN = 60_000;

type InPump = Pump & { flow: Flow };
let out: FitOut | null = null;
const pumps: (InPump | null)[] = Array.from({ length: PUMPS }, () => null);
let club: Record<string, PumpRow> = {};
let closest: Miss | null = null;
let wins: Record<string, Winnings> = {};
let jackpot: Station['jackpot'] = null;
let day = '';
let used: Record<string, number> = {};
let open: Record<string, Ticket> = {};
let cups: Record<string, Cup> = {};
let ring: Ring | null = null;
let nextRing = 0;
let pets = 0;
let nextId = 1;
let lastTold = 0;
let startedAt = 0;
/** Who is here (as of the last tick: playing() must never ask out.present()), and when each was last seen here. */
let here = new Set<string>();
const seen = new Map<string, number>();
const lastAt = new Map<string, Map<string, number>>();

const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : NaN);
const nameOf = (uid: string) => out?.nameOf(uid) || club[uid]?.name || wins[uid]?.name || 'Somebody';
const between = ([lo, hi]: [number, number]) => lo + Math.random() * (hi - lo);
/** Held to one of `op` every `ms` each. */
function often(uid: string, op: string, ms: number, now: number) {
  let m = lastAt.get(uid);
  if (!m) lastAt.set(uid, (m = new Map()));
  if (now - (m.get(op) ?? 0) < ms) return false;
  m.set(op, now);
  return true;
}

/** A pump as the pages are told it: everything but its flow. */
const shown = (p: InPump | null): Pump | null => {
  if (!p) return null;
  const { flow: _flow, ...rest } = p;
  return rest;
};
function state(): Station {
  return { now: Date.now(), pumps: pumps.map(shown), club, closest, wins, jackpot, used: day === dayOf(Date.now()) ? used : {}, day, cups, ring, pets };
}
function tell() { lastTold = Date.now(); out?.all({ state: state() }); }
const keepCups = () => out?.save('cups', cups);

// ── the pumps ──

/** Which pump somebody has a nozzle out of, if any. */
const pumpOf = (uid: string) => pumps.findIndex((p) => p?.by === uid);

/** Where a running pump's dollars are just now, and how fast they are going (for the pages to run on from). */
function sync(p: InPump, now: number) {
  const ms = now - p.t0;
  p.c = pumped(p.flow, ms);
  p.cr = Math.max(0, (pumped(p.flow, ms + 40) - pumped(p.flow, Math.max(0, ms - 40))) / 80);
  p.cat = now;
}

/** A fill is over: how it came out, the club and the closest miss. */
function finish(k: number, now: number) {
  const p = pumps[k];
  if (!p || p.phase === 'done') return;
  const res = p.cents === TARGET ? 'perfect' : p.cents < TARGET ? 'under' : 'over';
  p.phase = 'done'; p.res = res; p.at = now; p.last = now;
  p.c = p.cents; p.cr = 0; p.cat = now;
  const row = (club[p.by] ??= { name: p.name, perfect: 0, fills: 0, best: 0 });
  row.name = p.name;
  row.fills++;
  const miss = Math.abs(p.cents - TARGET);
  if (res === 'perfect') row.perfect++;
  else if (miss <= NEAR && (!row.best || miss < Math.abs(row.best - TARGET))) row.best = p.cents;
  let isClosest = false;
  if (res !== 'perfect' && miss <= NEAR && (!closest || miss < Math.abs(closest.cents - TARGET))) { closest = { uid: p.by, name: p.name, cents: p.cents, at: now }; isClosest = true; }
  achieve.count(p.by, 'pumpFills');
  if (res === 'perfect') {
    achieve.award(p.by, 'pumpExact');
    achieve.count(p.by, 'pumpExact');
  }
  out?.save('club', club);
  out?.save('closest', closest);
  const end: PumpEnd = { k, by: p.by, name: p.name, cents: p.cents, res, at: now, closest: isClosest };
  out?.all({ op: 'pumped', end });
}

function newFlow(): Flow {
  return { r: between(FLOW_R), a: between(FLOW_A), p: between(FLOW_P), ph: Math.random() * Math.PI * 2 };
}
const fresh = (uid: string, now: number): InPump => ({ by: uid, name: nameOf(uid), phase: 'ready', flow: newFlow(), t0: 0, cents: 0, last: now, at: now, c: 0, cr: 0, cat: now });

function take(uid: string, k: number, now: number) {
  const mine = pumpOf(uid);
  const p = pumps[k];
  if (p && p.by !== uid) return out?.to(uid, { op: 'note', text: `${p.name} has that nozzle.` });
  if (mine >= 0 && mine !== k) {
    const q = pumps[mine]!;
    if (q.phase === 'flow') return out?.to(uid, { op: 'note', text: 'Let go of the nozzle you have first.' });
    pumps[mine] = null;
  }
  if (!p) pumps[k] = fresh(uid, now);
}

// ── scratch-offs ──

function newTicket(uid: string, now: number): Ticket {
  let r = Math.random() * ODDS_OF, prize = 0;
  for (const [d, w] of PRIZES) { if ((r -= w) < 0) { prize = d; break; } }
  // three of the prize (if any), and the rest of the nine with no amount three times
  const cells: number[] = prize ? [prize, prize, prize] : [];
  const pool = PRIZES.map(([d]) => d).filter((d) => d !== prize);
  const count = new Map<number, number>();
  while (cells.length < 9) {
    // (the small amounts most often, as on a real card; the jackpot now and then, as a tease)
    const d = pool[Math.min(pool.length - 1, Math.floor(Math.pow(Math.random(), 1.7) * pool.length))];
    if ((count.get(d) ?? 0) >= 2) continue;
    count.set(d, (count.get(d) ?? 0) + 1);
    cells.push(d);
  }
  for (let i = cells.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [cells[i], cells[j]] = [cells[j], cells[i]]; }
  return { id: nextId++, by: uid, cells, prize: tripleOf(cells), at: now, done: false };
}

function rollDay(now: number) {
  const d = dayOf(now);
  if (d !== day) { day = d; used = {}; out?.save('day', { day, used }); }
}

function scratched(uid: string, now: number) {
  const t = open[uid];
  if (!t || t.done) return;
  t.done = true;
  delete open[uid];
  out?.save('open', open);
  const w = (wins[uid] ??= { name: nameOf(uid), won: 0, tickets: 0, best: 0 });
  w.name = nameOf(uid);
  w.tickets++;
  w.won += t.prize;
  w.best = Math.max(w.best, t.prize);
  achieve.count(uid, 'scratch');
  if (t.prize >= 100) achieve.award(uid, 'scratchBig');
  if (t.prize >= JACKPOT) { achieve.award(uid, 'scratchJackpot'); jackpot = { name: w.name, at: now }; out?.save('jackpot', jackpot); }
  out?.save('wins', wins);
  out?.all({ op: 'won', by: uid, name: w.name, prize: t.prize, tid: t.id });
}

// ── the tick: running pumps, stale fills, cups, the phone ──

function tick() {
  if (!out) return;
  const now = Date.now();
  here = new Set(out.present());
  for (const uid of here) seen.set(uid, now);
  let changed = false, running = false;
  for (let k = 0; k < PUMPS; k++) {
    const p = pumps[k];
    if (!p) continue;
    if (!here.has(p.by)) { pumps[k] = null; changed = true; continue; }
    if (p.phase === 'flow') {
      if (now - p.t0 >= FLOW_MAX || pumped(p.flow, now - p.t0) >= CUTOFF) {
        p.cents = pumped(p.flow, Math.min(now - p.t0, cutoffAt(p.flow))); finish(k, now); changed = true; continue;
      }
      sync(p, now);
      running = true;
    }
    if (now - p.last > IDLE_MS && p.phase !== 'flow') {
      pumps[k] = null;
      changed = true;
    }
  }
  let cupsGone = false;
  for (const [uid, c] of Object.entries(cups)) {
    const away = !here.has(uid) && now - (seen.get(uid) ?? startedAt) > CUP_AWAY && now - startedAt > REJOIN;
    if (away || now - c.at > CUP_MS || (!c.layers.length && now - c.at > 4000)) { delete cups[uid]; changed = true; cupsGone = true; }
  }
  if (cupsGone) keepCups();
  // the pay phone: rings now and then while anybody is here
  if (ring && now > ring.until) { ring = null; changed = true; }
  if (!here.size) nextRing = 0;
  else if (!nextRing) nextRing = now + between(RING_GAP);
  else if (!ring && now >= nextRing) {
    ring = { at: now, until: now + RING_MS, by: '', name: '' };
    nextRing = now + RING_MS + between(RING_GAP);
    out.all({ op: 'ring', at: now });
    changed = true;
  }
  if (changed || (running && now - lastTold >= SYNC_MS - 10) || now - lastTold > 20_000) tell();
}

function message(uid: string, d: Record<string, unknown>) {
  if (!out) return;
  const now = Date.now();
  if (!out.present().includes(uid)) return;                     // (only somebody here, online)
  here.add(uid);
  seen.set(uid, now);
  // (a moment the page says it pressed or let go: no later than now, and no further back than a slow line's reach)
  const at = (v: unknown) => { const t = num(v); return Number.isFinite(t) ? Math.max(now - LAG_BEHIND, Math.min(now, t)) : now; };
  switch (d.op) {
    case 'take': {                                              // a nozzle lifted (the page walked me to it)
      const k = num(d.k);
      if (!Number.isInteger(k) || k < 0 || k >= PUMPS || !often(uid, 'take', 600, now)) return;
      if (!near(d.me, SPOTS[k][0], SPOTS[k][1], 12)) return out.to(uid, { op: 'note', text: 'Walk up to the pump first.' });
      take(uid, k, now);
      return tell();
    }
    case 'squeeze': {
      const k = pumpOf(uid), p = pumps[k];
      if (!p) return;
      if (p.phase === 'done') pumps[k] = fresh(uid, now);
      const q = pumps[k]!;
      if (q.phase !== 'ready') return;
      q.phase = 'flow'; q.t0 = at(d.at); q.last = now;
      sync(q, now);
      return tell();
    }
    case 'let': {
      const k = pumpOf(uid), p = pumps[k];
      if (!p || p.phase !== 'flow') return;
      const t = Math.max(p.t0, at(d.at));
      p.cents = pumped(p.flow, t - p.t0);
      p.last = now; p.c = p.cents; p.cr = 0; p.cat = now;
      finish(k, now);
      return tell();
    }
    case 'drop': {                                              // walked off: the nozzle goes back (a fill in hand is scored)
      const k = pumpOf(uid), p = pumps[k];
      if (!p) return;
      if (p.phase === 'flow') { p.cents = pumped(p.flow, now - p.t0); finish(k, now); }
      pumps[k] = null;
      return tell();
    }
    case 'ticket': {                                            // a free scratch-off from the clerk
      rollDay(now);
      if (!near(d.me, CLERK[0], CLERK[1])) return out.to(uid, { op: 'note', text: 'Ask at the counter.' });
      if (open[uid]) return out.to(uid, { op: 'ticket', tk: open[uid] });
      if (!often(uid, 'ticket', 1500, now)) return;
      if ((used[uid] ?? 0) >= FREE_TICKETS) return out.to(uid, { op: 'note', text: "That's your three for today. Come back tomorrow.", clerk: true });
      used[uid] = (used[uid] ?? 0) + 1;
      const t = newTicket(uid, now);
      open[uid] = t;
      out.save('day', { day, used });
      out.save('open', open);
      out.to(uid, { op: 'ticket', tk: t });
      out.all({ op: 'handed', by: uid, name: nameOf(uid), left: FREE_TICKETS - used[uid] });
      return tell();
    }
    case 'scratched': {                                         // scratched enough to see it: the prize is paid
      const t = open[uid];
      if (!t || num(d.tid) !== t.id) return;
      scratched(uid, now);
      return tell();
    }
    case 'pour': {                                              // a full cup of the flavour clicked (a new cup each time)
      if (!isFlavour(d.f) || !often(uid, 'pour', 600, now)) return;
      if (!near(d.me, SLUSH[0], SLUSH[1])) return out.to(uid, { op: 'note', text: 'Walk up to the slushie machine first.' });
      cups[uid] = { layers: Array.from({ length: CUP }, () => d.f as string), sips: [], freeze: 0, at: now };
      keepCups();
      return tell();
    }
    case 'sip': {
      const c = cups[uid];
      if (!c || !c.layers.length || now < c.freeze || !often(uid, 'sip', 200, now)) return;
      c.layers.pop();
      c.at = now;
      c.sips = [...c.sips.filter((s) => now - s < FREEZE_WINDOW), now];
      if (c.sips.length >= FREEZE_N) {
        c.freeze = now + FREEZE_MS; c.sips = [];
        out.all({ op: 'freeze', by: uid, name: nameOf(uid), at: now });
      }
      keepCups();
      return tell();
    }
    case 'bin': {                                               // the cup thrown away
      if (!cups[uid]) return;
      delete cups[uid];
      keepCups();
      return tell();
    }
    case 'answer': {
      if (!often(uid, 'answer', 1500, now)) return;
      if (!near(d.me, PHONE[0], PHONE[1])) return;
      if (ring && !ring.by && now <= ring.until) {
        ring.by = uid; ring.name = nameOf(uid); ring.until = now + 6000;
        out.to(uid, { op: 'line', n: Math.floor(Math.random() * 1000) });
        out.all({ op: 'answered', by: uid, name: ring.name });
        return tell();
      }
      return out.to(uid, { op: 'dial' });
    }
    case 'pet': {
      if (!often(uid, 'pet', 2500, now) || !near(d.me, CAT[0], CAT[1], REACH + 6)) return;
      pets++;
      out.all({ op: 'purr', by: uid, name: nameOf(uid), at: now, pets });
      if (pets % 10 === 0) out.save('pets', pets);
      return;
    }
  }
}

const game: FitGame = {
  start(o) {
    out = o;
    startedAt = Date.now();
    const c = o.load<Record<string, PumpRow>>('club', {});
    club = {};
    if (c && typeof c === 'object') {
      for (const [uid, r] of Object.entries(c)) {
        if (!r || typeof r !== 'object') continue;
        club[uid] = { name: typeof r.name === 'string' ? r.name : 'Somebody', perfect: Math.max(0, Math.floor(Number(r.perfect) || 0)), fills: Math.max(0, Math.floor(Number(r.fills) || 0)), best: Math.max(0, Math.floor(Number(r.best) || 0)) };
      }
    }
    const m = o.load<Miss | null>('closest', null);
    closest = m && typeof m.name === 'string' && typeof m.uid === 'string' && Number.isFinite(Number(m.cents)) && Math.abs(Number(m.cents) - TARGET) <= NEAR ? { uid: m.uid, name: m.name, cents: Number(m.cents), at: Number(m.at) || 0 } : null;
    const w = o.load<Record<string, Winnings>>('wins', {});
    wins = {};
    if (w && typeof w === 'object') {
      for (const [uid, r] of Object.entries(w)) {
        if (!r || typeof r !== 'object') continue;
        wins[uid] = { name: typeof r.name === 'string' ? r.name : 'Somebody', won: Math.max(0, Number(r.won) || 0), tickets: Math.max(0, Math.floor(Number(r.tickets) || 0)), best: Math.max(0, Number(r.best) || 0) };
      }
    }
    const j = o.load<Station['jackpot']>('jackpot', null);
    jackpot = j && typeof j.name === 'string' ? { name: j.name, at: Number(j.at) || 0 } : null;
    const dd = o.load<{ day: string; used: Record<string, number> } | null>('day', null);
    if (dd && typeof dd.day === 'string' && dd.used && typeof dd.used === 'object') {
      day = dd.day;
      used = {};
      for (const [uid, n] of Object.entries(dd.used)) used[uid] = Math.max(0, Math.min(FREE_TICKETS, Math.floor(Number(n) || 0)));
    }
    const op = o.load<Record<string, Ticket>>('open', {});
    open = {};
    if (op && typeof op === 'object') {
      for (const [uid, t] of Object.entries(op)) {
        if (!t || !Array.isArray(t.cells) || t.cells.length !== 9 || !t.cells.every((x) => Number.isFinite(x))) continue;
        // (its own id kept: a ticket half scratched before the restart can still be finished on the page that has it)
        const id = Number.isInteger(t.id) && t.id > 0 ? t.id : nextId;
        nextId = Math.max(nextId, id + 1);
        open[uid] = { id, by: uid, cells: t.cells.map(Number), prize: tripleOf(t.cells.map(Number)), at: Number(t.at) || Date.now(), done: false };
      }
    }
    const cs = o.load<Record<string, Cup>>('cups', {});
    cups = {};
    if (cs && typeof cs === 'object') {
      for (const [uid, c2] of Object.entries(cs)) {
        if (!c2 || !Array.isArray(c2.layers)) continue;
        const layers = c2.layers.filter(isFlavour).slice(0, CUP);
        if (layers.length) cups[uid] = { layers, sips: [], freeze: 0, at: Number(c2.at) || Date.now() };
      }
    }
    pets = Math.max(0, Math.floor(Number(o.load<number>('pets', 0)) || 0));
    setInterval(tick, SYNC_MS).unref?.();
  },
  hello: () => state(),
  message: (uid, d) => message(uid, d),
  // (never out.present() here: the server asks this while it works out who is present)
  playing: (uid) => {
    const k = pumps.findIndex((p) => p?.by === uid && p.phase !== 'done');
    return k >= 0 && here.has(uid) ? { game: 'The pump', waiting: pumps[k]!.phase === 'ready', says: 'at the pump' } : null;
  },
  going: () => (pumps.some((p) => p && p.phase === 'flow') ? 'The pump' : null),
};
export default game;
