// The hot springs (scripts/basement/springs.py draws them; client/src/basement/springs.tsx is the page; the numbers both
// share are in client/src/basement/springs-logic.ts).
//
// The server keeps only the bathhouse bell: a ring heard by everybody here. The pools, the snowman, the snowy boughs
// and the barrel on its deck are scenery.
import type { Springs } from '../../client/src/basement/springs-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';

let out: FitOut | null = null;
const lastBell = new Map<string, number>();

function state(): Springs {
  return { now: Date.now() };
}

function message(uid: string, d: Record<string, unknown>) {
  if (!out) return;
  const now = Date.now();
  if (!out.present().includes(uid)) return;                                 // (only somebody here, online)
  if (d.op === 'bell') {
    if (now - (lastBell.get(uid) ?? 0) < 1500) return;
    lastBell.set(uid, now);
    out.all({ op: 'bell', by: uid, at: now });
  }
}

const game: FitGame = {
  start(o) { out = o; },
  hello: () => state(),
  message,
  playing: () => null,
};
export default game;
