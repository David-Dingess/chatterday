// The motel pool (scripts/basement/motel.py draws it; client/src/basement/motel.tsx is the page; the numbers both share
// are in client/src/basement/motel-logic.ts).
//
// The server keeps:
//   - The sign's NO, switched on and off at the office (kept).
//   - The small things everybody hears: the office bell (and what the clerk calls back), the ice machine, a knock on a
//     room's door (and what is heard through it).
//   - A night swim (an achievement).
// (The cannonball contest was taken out, 2026-11-24; its saved records are left alone and unread.)
import { CLERK, kidneyD, KNOCKS, nightAt } from '../../client/src/basement/motel-logic.ts';
import type { Motel } from '../../client/src/basement/motel-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';
import { LAYOUT } from '../../client/src/basement/motel.gen.ts';

const T = LAYOUT.things as { pool: { c: number[]; bite: number[] }; rooms: unknown[] };
const NROOMS = T.rooms.length;

let out: FitOut | null = null;
let no = true;
const lastAt = new Map<string, Map<string, number>>();

const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : NaN);
const nameOf = (uid: string) => out?.nameOf(uid) || 'Somebody';
/** Held to one of `op` every `ms` each. */
function often(uid: string, op: string, ms: number, now: number) {
  let m = lastAt.get(uid);
  if (!m) lastAt.set(uid, (m = new Map()));
  if (now - (m.get(op) ?? 0) < ms) return false;
  m.set(op, now);
  return true;
}

function state(): Motel {
  return { now: Date.now(), no };
}
function tell() { out?.all({ state: state() }); }

// ── messages ──

function message(uid: string, m: Record<string, unknown>) {
  if (!out) return;
  const now = Date.now();
  if (!out.present().includes(uid)) return;                     // (only somebody here, online)
  switch (m.op) {
    case 'no': {                                                 // the switch at the office
      if (!often(uid, 'no', 1200, now)) return;
      no = !no;
      out.save('no', no);
      out.all({ op: 'switch', by: uid, name: nameOf(uid), no });
      return tell();
    }
    case 'bell': {
      if (!often(uid, 'bell', 1500, now)) return;
      out.all({ op: 'bell', by: uid, line: Math.floor(Math.random() * CLERK.length) });
      achieve.count(uid, 'motelBell');
      return;
    }
    case 'ice': {
      if (!often(uid, 'ice', 2500, now)) return;
      out.all({ op: 'ice', by: uid, name: nameOf(uid) });
      return;
    }
    case 'knock': {
      const room = num(m.room);
      if (!Number.isInteger(room) || room < 1 || room > NROOMS || !often(uid, 'knock', 2000, now)) return;
      out.all({ op: 'knock', by: uid, room, line: Math.floor(Math.random() * KNOCKS.length) });
      return;
    }
    case 'swim': {                                               // in the water (said now and then): a night swim
      if (!often(uid, 'swim', 5000, now)) return;
      if (kidneyD(T.pool, num(m.x), num(m.y)) < 1 && nightAt(now)) achieve.award(uid, 'nightSwim');
      return;
    }
  }
}

const game: FitGame = {
  start(o) {
    out = o;
    no = o.load<boolean>('no', true) !== false;
  },
  hello: () => state(),
  message,
};
export default game;
