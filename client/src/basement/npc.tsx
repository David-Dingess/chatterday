// Staff in a scene (a clerk, a barman, a dealer, a kiosk attendant) drawn exactly as people are: from a character sheet
// built by the same code as a guest's (../draw/avatar.ts), at the same size, with every row people have (walk, idle,
// sit, reach, cheer, drink...). Not baked into a scene's picture: a scene places one with <Npc> in its Room.
//
//   <Npc who={BARMAN} x={120} y={88} row="idle" />            feet at (120, 88) in the scene's dots, drawn over by y
//   const BARMAN = npcLook(31, { top: { kind: 'vest', color: '#1e1e24', pattern: 'plain', color2: '#ecebe4' } });
//
// The look is a made-up one (the same every time for a seed) with whatever is given laid over it, so staff can be
// dressed for the job. Ids for parts are in shared/look.ts (LOOK_OPTIONS).
import type { CSSProperties, MouseEvent as ReactMouseEvent } from 'react';
import { randomLook } from '../../../shared/look.ts';
import type { Look } from '../../../shared/look.ts';
import { sheetFor } from '../sprites';
import type { SpriteRow } from '../sprites';
import { Sprite } from '../components/ui';

export type NpcLook = { look: Look; color: string };

/** A character for staff: made up from `seed`, with `over` laid over it. `color` is their accent (as a person's). */
export function npcLook(seed: number, over: Partial<Look> = {}, color = '#9aa0b0'): NpcLook {
  return { look: { ...randomLook(seed), hat: { kind: 'none', color: '#000000' }, extras: [], ...over }, color };
}

/** One member of staff, feet at (x, y) in the scene's own dots, drawn in front of what is above them and behind what is
 *  below (zIndex y, as people are). flip turns a side-on row the other way. A click goes to onClick (with a pointer). */
export function Npc({ who, x, y, row = 'idle', first = 0, frames = 1, ms = 500, flip = false, z, title, onClick, style }: {
  who: NpcLook; x: number; y: number; row?: SpriteRow; first?: number; frames?: number; ms?: number; flip?: boolean;
  z?: number; title?: string; onClick?: (e: ReactMouseEvent) => void; style?: CSSProperties;
}) {
  const url = sheetFor(who.look, who.color);
  return (
    <div className="actor npc" title={title} onClick={onClick}
      style={{ transform: `translate(${Math.round(x) - 24}px, ${Math.round(y) - 45}px)`, zIndex: z ?? Math.round(y), cursor: onClick ? 'pointer' : undefined, pointerEvents: onClick ? 'auto' : 'none', ...style }}>
      <span style={{ display: 'block', transform: flip ? 'scaleX(-1)' : undefined }}>
        <Sprite url={url} row={row} first={first} frames={frames} ms={ms} scale={1} />
      </span>
    </div>
  );
}
