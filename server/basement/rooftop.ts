// The downtown rooftop (scripts/basement/rooftop.py draws it; client/src/basement/rooftop.tsx is the page; the numbers
// both share are in client/src/basement/rooftop-logic.ts).
//
// Fireworks: anybody here picks a shell and a colour at the crate and lights it; the server gives it a seed and a moment
// a little ahead on its clock and tells everybody, so every page draws the same rocket and the same burst together. One
// each FW_GAP. Three or more inside FINALE_WINDOW and the server answers with a finale of its own (at most once in
// FINALE_REST). On the hour after dark the city lets a few go itself, far off over the towers. Launches are counted per
// person for good.
//
// The wind: a spell of it every WIND_MS, for the flag on the parapet.
//
// Where people stand: a FitOut does not say (server/floor.ts), so the page sends its person's place with a launch and
// the server holds it to the crate. A doctored page could light from the bar, until floor.ts gives a scene
// out.where(uid).
//
// No reset(): the counts must come back after a restart. A launch that is over is dropped in the tick.
import {
  atCrate, COLOURS, FINALE_N, FINALE_REST, FINALE_SHOTS, FINALE_WINDOW, FW_GAP, LIFE_MS, RISE_MS, SHELLS, WIND_MS,
} from '../../client/src/basement/rooftop-logic.ts';
import type { Launch, Roof, Row, Wind } from '../../client/src/basement/rooftop-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';
import { houseFormat } from '../../client/src/clock.ts';

let out: FitOut | null = null;
let launches: Launch[] = [];
let rows: Record<string, Row> = {};
let wind: Wind = { v: 0, gust: 0.5, cross: 0, seed: 1, until: 0 };
let nid = 1;
let dirty = false;
let lastTold = 0;
let lastFinale = 0;
let cityHour = '';
/** Who is here (as of the last tick: playing() must never ask out.present()), and when each last lit. */
let here = new Set<string>();
const lastFw = new Map<string, number>();
const busy = new Map<string, { at: number }>();

const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : NaN);
const nameOf = (uid: string) => out?.nameOf(uid) || rows[uid]?.name || 'Somebody';
function row(uid: string): Row {
  const r = (rows[uid] ??= { name: nameOf(uid), n: 0 });
  const n = out?.nameOf(uid);
  if (n) r.name = n;
  return r;
}
function state(): Roof {
  return { launches, rows, wind, now: Date.now() };
}
function tell() { lastTold = Date.now(); out?.all({ state: state() }); }

/** The hour on the house's clock, and whether it is dark out. */
function eastern(now: number) {
  const p = houseFormat('rooftop1', { hour: 'numeric', minute: 'numeric', hour12: false }, 'en-US').formatToParts(new Date(now));
  const h = Number(p.find((q) => q.type === 'hour')?.value ?? 12) % 24, m = Number(p.find((q) => q.type === 'minute')?.value ?? 0);
  return { h, m, dark: h >= 20 || h < 6 };
}

/** A new spell of wind for the flag: steady from out over the city (+) or in off it (-), gusty, a little across. */
function newWind(now: number) {
  wind = { v: Math.round((Math.random() * 4.6 - 2) * 10) / 10, gust: Math.round((0.3 + Math.random() * 0.6) * 10) / 10, cross: Math.round((Math.random() * 2 - 1) * 10) / 10, seed: Math.floor(Math.random() * 1e6), until: now + WIND_MS };
}

function launch(l: Omit<Launch, 'id' | 'seed'> & { seed?: number }) {
  const x: Launch = { ...l, id: nid++, seed: l.seed ?? Math.floor(Math.random() * 1e9) };
  launches.push(x);
  out?.all({ op: 'fw', l: x });
  return x;
}

/** The finale: a volley along the parapet, after the last of the three has burst. */
function finale(now: number) {
  lastFinale = now;
  for (let k = 0; k < FINALE_SHOTS; k++) {
    launch({ shell: Math.floor(Math.random() * SHELLS.length), col: Math.floor(Math.random() * COLOURS.length), x: 120 + Math.random() * 300, at: now + RISE_MS + 600 + k * 280 + Math.random() * 120, by: '', fin: true });
  }
}

/** On the hour after dark: a few far off over the towers. */
function cityShow(now: number) {
  for (let k = 0; k < 8; k++) {
    launch({ shell: Math.floor(Math.random() * SHELLS.length), col: Math.floor(Math.random() * COLOURS.length), x: 20 + Math.random() * 488, at: now + 1000 + k * 2600 + Math.random() * 900, by: '', far: true });
  }
}

function tick() {
  if (!out) return;
  const now = Date.now();
  here = new Set(out.present());
  for (const [uid, b] of busy) if (!here.has(uid) || now - b.at > 30_000) busy.delete(uid);
  let changed = false;
  const n0 = launches.length;
  launches = launches.filter((l) => now - l.at < RISE_MS + LIFE_MS + 1000);
  if (launches.length !== n0) changed = true;
  if (now >= wind.until) { newWind(now); changed = true; }
  const e = eastern(now);
  const hourKey = `${new Date(now).toDateString()} ${e.h}`;
  if (e.dark && e.m === 0 && cityHour !== hourKey) { cityHour = hourKey; cityShow(now); }
  if (dirty) { dirty = false; out.save('rows', rows); }
  if (changed || now - lastTold > 20_000) tell();
}

function message(uid: string, d: Record<string, unknown>) {
  if (!out) return;
  const now = Date.now();
  if (!out.present().includes(uid)) return;                         // (only somebody here, online)
  here.add(uid);
  switch (d.op) {
    case 'launch': {
      const shell = num(d.shell), col = num(d.col), px = num(d.x), py = num(d.y);
      if (!atCrate(px, py)) return;                                   // (at the crate: see the note on positions at the top)
      if (!Number.isInteger(shell) || shell < 0 || shell >= SHELLS.length || !Number.isInteger(col) || col < 0 || col >= COLOURS.length) return;
      if (now - (lastFw.get(uid) ?? 0) < FW_GAP) return;
      lastFw.set(uid, now);
      busy.set(uid, { at: now });
      row(uid).n++;
      dirty = true;
      achieve.count(uid, 'fireworks');
      achieve.note(uid, 'fwShells', SHELLS[shell].key);
      launch({ shell, col, x: 158 + Math.random() * 8, at: now + 200, by: uid });
      const recent = launches.filter((l) => l.by && !l.fin && now - (l.at - 200) < FINALE_WINDOW);
      if (recent.length >= FINALE_N && now - lastFinale > FINALE_REST) {
        finale(now);
        for (const id of new Set(recent.map((l) => l.by))) achieve.award(id, 'fwFinale');
      }
      return tell();
    }
    case 'city': {                                                  // (the admin may set the city's own going, to try it)
      if (out.isAdmin(uid)) cityShow(now);
      return;
    }
  }
}

const game: FitGame = {
  start(o) {
    out = o;
    const r = o.load<unknown>('rows', {});
    rows = {};
    if (r && typeof r === 'object') {
      for (const [uid, v] of Object.entries(r as Record<string, Partial<Row>>)) {
        if (!v || typeof v !== 'object') continue;
        rows[uid] = { name: typeof v.name === 'string' ? v.name : 'Somebody', n: Math.max(0, Math.floor(Number(v.n) || 0)) };
      }
    }
    newWind(Date.now());
    setInterval(tick, 500).unref?.();
  },
  hello: () => state(),
  message,
  // (never out.present() here: the server asks this while it works out who is present)
  playing: (uid) => {
    const b = busy.get(uid);
    if (!b || !here.has(uid) || Date.now() - b.at > 30_000) return null;
    return { game: 'Fireworks', waiting: false, says: 'setting off fireworks' };
  },
};
export default game;
