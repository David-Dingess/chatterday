// The mountain overlook (scripts/basement/overlook.py draws it; client/src/basement/overlook.tsx is the page; the rules
// both share are in client/src/basement/overlook-logic.ts).
//
// The echo: a shout from the echo point goes to everybody, who see it roll out over the valley and come back three
// times. The marmots: now and then one pops up by its rock while somebody is here, looks about and dives (scenery: it is
// not caught). The wind: a new strength every few minutes, for the cairn's sway. The cairn itself is the page's own,
// scenery that never changes.
//
// Where people stand: a FitOut does not say (server/floor.ts), so the page sends its person's place with a shout and the
// server holds it to the echo point (as the rooftop does).
import { atEcho, cleanShout, ECHO_GAP, ECHO_MS, MARMOT_MS } from '../../client/src/basement/overlook-logic.ts';
import type { Echo, Look, Marmot } from '../../client/src/basement/overlook-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';

const HOLES = 5;                                  // the marmots' burrows (the scene's MARMOTS)

let out: FitOut | null = null;
let echoes: Echo[] = [];
let marmot: Marmot | null = null;
let wind = 0.4;
let nid = 1;
let nextMarmot = Date.now() + 30_000;
let windAt = 0;
let lastTold = 0;
/** Who is here (as of the last tick). */
let here = new Set<string>();
const lastShout = new Map<string, number>();

const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : NaN);
const nameOf = (uid: string) => out?.nameOf(uid) || 'Somebody';
function state(): Look {
  return { echoes, marmot, wind, now: Date.now() };
}
function tell() { lastTold = Date.now(); out?.all({ state: state() }); }

function shout(uid: string, d: Record<string, unknown>, now: number) {
  if (!atEcho(num(d.x), num(d.y))) return;
  const text = cleanShout(d.text);
  if (!text) return;
  if (now - (lastShout.get(uid) ?? 0) < ECHO_GAP) { out?.to(uid, { op: 'hush' }); return; }   // (said, not dropped silently)
  lastShout.set(uid, now);
  const e: Echo = { id: nid++, by: uid, name: nameOf(uid), text, at: now + 150 };
  echoes.push(e);
  achieve.count(uid, 'echoes');
  out?.all({ op: 'echo', e });
}

function tick() {
  if (!out) return;
  const now = Date.now();
  here = new Set(out.present());
  let changed = false;
  const e0 = echoes.length;
  echoes = echoes.filter((e) => now - e.at < ECHO_MS);
  if (echoes.length !== e0) changed = true;
  if (marmot && now > marmot.until) { marmot = null; nextMarmot = now + 35_000 + Math.random() * 80_000; changed = true; }
  if (!marmot && here.size && now >= nextMarmot) {
    marmot = { id: nid++, hole: Math.floor(Math.random() * HOLES), at: now + 300, until: now + 300 + MARMOT_MS };
    changed = true;
  }
  if (!here.size && now >= nextMarmot) nextMarmot = now + 20_000;
  if (now - windAt > 4 * 60_000) { windAt = now; wind = Math.round((0.15 + Math.random() * 0.85) * 100) / 100; changed = true; }
  if (changed || now - lastTold > 20_000) tell();
}

function message(uid: string, d: Record<string, unknown>) {
  if (!out) return;
  const now = Date.now();
  if (!out.present().includes(uid)) return;                                 // (only somebody here, online)
  here.add(uid);
  if (d.op === 'echo') shout(uid, d, now);
}

const game: FitGame = {
  start(o) {
    out = o;
    setInterval(tick, 500).unref?.();
  },
  hello: () => state(),
  message,
  playing: () => null,
};
export default game;
