// The city park (scripts/basement/park.py draws it; client/src/basement/park.tsx is the page; the rules both share are
// in client/src/basement/park-logic.ts).
//
// The server only says when the swan comes to the pond (now and then, while somebody is here), so every page sees him
// at the same time. Everything else in the park runs from the clock on each page: the wind and the flag, the ducks'
// loops, the swings (they swing by themselves under whoever sits on them), the fountain.
//
// (2026-11-24, the polish list: the kites, the ducks' bread and the swan's feeders, the fountain's coins, the slide,
// the bandstand's note, the seesaw and the roundabout are scenery now, and their boards, counts and achievements gone.)
import { SWAN_UP } from '../../client/src/basement/park-logic.ts';
import type { Park } from '../../client/src/basement/park-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';

let out: FitOut | null = null;
let swan: Park['swan'] = null;
let nextSwan = Date.now() + 3 * 60_000;
let lastTold = 0;

function state(): Park { return { swan, now: Date.now() }; }
function tell() { lastTold = Date.now(); out?.all({ state: state() }); }

function tick() {
  if (!out) return;
  const now = Date.now();
  const here = out.present().length;
  let changed = false;
  if (swan && now > swan.until) { swan = null; nextSwan = now + (5 + Math.random() * 9) * 60_000; changed = true; }
  if (!swan && here && now >= nextSwan) { swan = { from: now + 2000, until: now + 2000 + SWAN_UP }; changed = true; }
  if (!here && now >= nextSwan) nextSwan = now + 60_000;
  if (changed || now - lastTold > 20_000) tell();
}

const game: FitGame = {
  start(o) {
    out = o;
    setInterval(tick, 1000).unref?.();
  },
  hello: () => state(),
};
export default game;
