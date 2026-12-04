// Each scene's music player: the calliope at the carnival, the boombox on the beach, the gramophone in the library...
// (drawn by scripts/make-players.py, which also says where each one goes: ../basement/players-list.ts). Clicked, it is
// the house's Player like the boombox upstairs (./Music.tsx clickRadio), tuned to the scene's own station
// (shared/stations.ts); while the Player plays, it keeps the beat (its picture swaps to the playing one) and notes rise
// off it. Where a scene's own picture had a player already (the diner's jukebox, the drive-in's car speakers...), only
// the spot to click and the notes are added here, and only what the scene's own code does not do already.
//
// A player standing on the ground takes its floor out of the walkable grid (never a seat's or a standing spot's), so
// people walk round it; one on a table or up a pole leaves the floor alone. Who hears it is the Player's own rule (the
// main voice chat), unchanged.
import type { CSSProperties } from 'react';
import { useStore } from '../store';
import { FITS } from '../basement';
import type { Fit } from '../basement';
import { CELLS, PLACES, SHEET } from '../basement/players-list';
import sheetUrl from '../basement/players.png';
import { clickRadio, radioSays } from './Music';
import './ScenePlayer.css';

// ── take each standing player's floor out of its scene's walkable grid (once, as the page loads) ──
for (const [id, p] of Object.entries(PLACES)) {
  const fit = FITS[id];
  if (!fit || !p.block) continue;
  const c = fit.cell, [x0, y0, x1, y1] = p.block;
  const keep = new Set<string>();
  const near = (x: number, y: number) => keep.add(`${Math.floor(x / c)},${Math.floor(y / c)}`);
  fit.seats.forEach((s) => { near(s.ax, s.ay); near(s.x, s.y); });
  fit.stands.forEach((s) => near(s.x, s.y));
  near(fit.stairs.foot.x, fit.stairs.foot.y);
  for (let r = Math.floor(y0 / c); r <= Math.floor(y1 / c); r++) {
    const row = fit.grid[r];
    if (!row) continue;
    let out = row;
    for (let k = Math.floor(x0 / c); k <= Math.floor(x1 / c); k++) {
      if (!keep.has(`${k},${r}`) && out[k] === '.') out = out.slice(0, k) + '#' + out.slice(k + 1);
    }
    fit.grid[r] = out;                   // (the same array the scene's LAYOUT holds: the room walks on this one)
  }
}

const NOTE = ['♪', '♫', '♪'];

export function ScenePlayer({ fit, mini }: { fit: Fit; mini: boolean }) {
  const playing = useStore((s) => !!s.music.current && s.music.current.pausedAt == null);
  useStore((s) => s.music.current?.title);            // (the pointer's words say what is on)
  const p = PLACES[fit.id];
  if (!p) return null;
  const cell = p.kind === 'baked' ? null : CELLS[p.kind];
  const say = radioSays(p.name);
  const click = (x: number, y: number) => (e: React.MouseEvent) => { e.stopPropagation(); clickRadio(x, y, p.name); };
  const hots = cell && p.at ? [[p.at[0], p.at[1], cell.w, cell.h - 1]] : p.hot ?? [];
  return (
    <>
      {cell && p.at && (
        <i className={`scene-player${playing ? ' on' : ''}`} style={{
          left: p.at[0], top: p.at[1], width: cell.w, height: cell.h, zIndex: p.z,
          backgroundImage: `url(${sheetUrl})`, backgroundSize: `${SHEET.w}px ${SHEET.h}px`,
          '--a': `${-cell.x}px`, '--b': `${-(cell.x + cell.w)}px`,
        } as CSSProperties} />
      )}
      {playing && !p.noted && (p.notes ?? []).map(([x, y], k) => [0, 1, 2].map((j) => (
        <b key={`${k}-${j}`} className="scene-note" style={{ left: x - 2 + j * 2, top: y - 4, zIndex: 2992, animationDelay: `${-(j * 0.9 + k * 0.4)}s` }}>{NOTE[j]}</b>
      )))}
      {!mini && hots.map(([x, y, w, h], k) => (
        <i key={`h${k}`} className="scene-player-hot" title={say} style={{ left: x, top: y, width: w, height: h, zIndex: 2993 }}
          onClick={click(x + w + 2, y - 12)} />
      ))}
    </>
  );
}
