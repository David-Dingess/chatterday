// The Nerf guns (client/src/nerf.tsx draws them and works out each dart). A rack of them hangs on the wall of the
// unfinished basement: take one there, and it stays in your hand wherever you go (upstairs, the yard, the game room)
// until you hang it back up. Right-click in the room to fire at the pointer.
//
// THE PAGE THAT FIRES WORKS OUT THE DART. Only the shooter's page knows where everybody is drawn at that moment (the
// server keeps where people last walked to, not where they are mid-step), so it walks the dart across the room against
// the furniture, the walls and the people, and sends where it stopped and who it hit. Everyone here are friends: the
// server checks it is plausible (they hold a gun, they are not knocked out, the one hit is on the same floor and
// online, not too fast), and passes it on.
//
// THE WAR. With two or more people holding a gun (anywhere, online), everybody armed has five hearts over their head;
// a dart that lands takes one, and the last one knocks them out for a few seconds, then they are back with five. With
// one gun about, it is target practice: a hit still gets an "ow!", but there are no hearts.
//
// A gun nobody has fired (or taken) for ten minutes goes back on the rack by itself, so one left in the hand of
// somebody who wandered off or went offline is free for the next person.
//
// Kept on disk (kv 'nerf'): who holds which gun, their hearts and when each was last used, so a restart takes nobody's
// gun away.
import { getKV, setKV } from './db.ts';
import { achieve } from './achievements.ts';

export const STYLES = 6;              // how many guns hang on the rack (client/src/nerf.tsx draws each)
const HEARTS = 5;
const OUT_MS = 8000;                  // knocked out: this long before they are back in with full hearts
const GAP_MS = 280;                   // the quickest one gun fires
const RACK_FLOOR = 'unfinished';
const IDLE_MS = 10 * 60_000;          // unused this long, a gun goes back on the rack

type Saved = { guns: Record<string, number>; hearts: Record<string, number>; used: Record<string, number> };
const saved: Saved = (() => { try { const s = JSON.parse(getKV('nerf', '{}')) as Partial<Saved>; return { guns: s.guns ?? {}, hearts: s.hearts ?? {}, used: s.used ?? {} }; } catch { return { guns: {}, hearts: {}, used: {} }; } })();
const guns = new Map<string, number>(Object.entries(saved.guns).filter(([, n]) => Number.isInteger(n) && n >= 0 && n < STYLES));
const hearts = new Map<string, number>(Object.entries(saved.hearts));
// when each holder last took or fired their gun (one saved before this was kept counts from now)
const used = new Map<string, number>([...guns.keys()].map((id) => [id, Number(saved.used[id]) || Date.now()]));
const out = new Map<string, number>();
const lastShot = new Map<string, number>();
const save = () => setKV('nerf', JSON.stringify({ guns: Object.fromEntries(guns), hearts: Object.fromEntries(hearts), used: Object.fromEntries(used) }));

type Env = { send: (msg: unknown) => void; floorOf: (uid: string) => string; online: (uid: string) => boolean };
let env: Env | null = null;
/** index.ts hands over how to reach everybody, which floor somebody is on, and whether they are online. */
export function nerfInit(e: Env) { env = e; }

// every half minute: any gun unused for ten minutes is hung back up (online or not)
setInterval(() => {
  const now = Date.now();
  const idle = [...guns.keys()].filter((id) => now - (used.get(id) ?? now) >= IDLE_MS);
  if (!idle.length) return;
  for (const id of idle) { guns.delete(id); hearts.delete(id); out.delete(id); used.delete(id); }
  save(); tell();
}, 30_000).unref?.();

const armed = () => [...guns.keys()].filter((id) => env?.online(id));
const atWar = () => armed().length >= 2;
const isOut = (uid: string) => (out.get(uid) ?? 0) > Date.now();
let wasWar = false;

export function nerfState() {
  const now = Date.now();
  return { t: 'nerf', op: 'state', guns: Object.fromEntries(guns), hearts: Object.fromEntries(hearts), out: Object.fromEntries([...out].filter(([, t]) => t > now)), war: atWar() };
}
const tell = () => { wasWar = atWar(); env?.send(nerfState()); };

/** Somebody came or went: if that starts or ends a war, everybody is told (the hearts show or go). A war that starts
 *  starts everybody on full hearts. */
export function nerfPresence() {
  const war = atWar();
  if (war === wasWar) return;
  if (war) { for (const id of guns.keys()) hearts.set(id, HEARTS); out.clear(); save(); }
  tell();
}

export function nerfMessage(uid: string, d: Record<string, unknown>) {
  if (!env) return;
  if (d.op === 'take') {
    const style = Number(d.style);
    if (!Number.isInteger(style) || style < 0 || style >= STYLES || env.floorOf(uid) !== RACK_FLOOR) return;
    if ([...guns].some(([id, n]) => n === style && id !== uid)) return;      // (one of each: somebody else has that one)
    const war = atWar();
    guns.set(uid, style);
    hearts.set(uid, HEARTS);
    used.set(uid, Date.now());
    if (!war && atWar()) for (const id of guns.keys()) hearts.set(id, HEARTS);      // (the war starts: everybody on full hearts)
    save(); tell();
    achieve.award(uid, 'nerfArmed');
    achieve.note(uid, 'nerfStyles', String(style));
    return;
  }
  if (d.op === 'drop') {
    if (!guns.has(uid)) return;
    guns.delete(uid); hearts.delete(uid); out.delete(uid); used.delete(uid);
    save(); tell();
    return;
  }
  if (d.op !== 'shot' || !guns.has(uid) || isOut(uid)) return;
  const now = Date.now();
  if (now - (lastShot.get(uid) ?? 0) < GAP_MS) return;
  lastShot.set(uid, now);
  used.set(uid, now);
  const [x0, y0, x1, y1, fx, fy] = [d.x0, d.y0, d.x1, d.y1, d.fx, d.fy].map(Number);
  if (![x0, y0, x1, y1, fx, fy].every((v) => Number.isFinite(v) && v >= -50 && v <= 4000)) return;
  const ms = Math.max(20, Math.min(3000, Math.round(Number(d.ms) || 300)));
  const clamp = (v: unknown) => Math.max(-14, Math.min(14, Math.round((Number(v) || 0) * 10) / 10));
  const floor = env.floorOf(uid);
  const target = typeof d.hit === 'string' ? d.hit : '';
  const hit = target && target !== uid && env.floorOf(target) === floor && env.online(target) ? target : '';
  env.send({ t: 'nerf', op: 'shot', from: uid, floor, fx, fy, x0, y0, x1, y1, ms, hit, bx: clamp(d.bx), by: clamp(d.by) });
  if (!hit) return;
  // the dart lands when it gets there: the heart goes then, not when the trigger is pulled
  setTimeout(() => {
    achieve.count(uid, 'nerfHits');
    achieve.count(hit, 'nerfHurt');
    if (Math.hypot(x1 - x0, y1 - y0) >= 200) achieve.award(uid, 'nerfSnipe');
    if (floor !== RACK_FLOOR) achieve.award(uid, 'nerfAway');
    if (!atWar() || !guns.has(hit) || isOut(hit) || !guns.has(uid)) return;
    const left = Math.max(0, (hearts.get(hit) ?? HEARTS) - 1);
    hearts.set(hit, left);
    if (!left) {
      out.set(hit, Date.now() + OUT_MS);
      achieve.count(uid, 'nerfKO');
      if ((hearts.get(uid) ?? HEARTS) === HEARTS) achieve.award(uid, 'nerfFlawless');
      setTimeout(() => { if (!guns.has(hit)) return; out.delete(hit); hearts.set(hit, HEARTS); save(); tell(); }, OUT_MS);
    }
    save(); tell();
  }, ms);
}
