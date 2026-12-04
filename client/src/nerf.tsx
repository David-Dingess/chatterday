// The Nerf guns (server/nerf.ts keeps who holds which, and the hearts). Six of them hang on a rack on the wall of the
// unfinished basement, each its own colour and shape; they all shoot the same: little neon orange darts.
//
// Take one off the rack and it stays in your other hand wherever you go. Right-click anywhere in the room to fire at
// the pointer: the dart flies straight from your hand, quick but not instant (you can see one coming and step out of
// the way), the way you clicked, and on until the first thing in its way (a piece of furniture, a wall, somebody).
// There it hops a little, any which way, and fades, like a wad of paper that missed. Somebody hit says
// "ow!". With two or more guns about, everybody armed has five hearts over their head (see the server).
//
// The page that fires works the dart out (`fire`, below), because only it knows where everybody is drawn right now.
import { useMemo } from 'react';
import { notify, send, useStore } from './store';

export { GUNS as STYLES } from './guns.ts';
import { GUNS, gunPic } from './guns.ts';
import { aimArms, AIM_PAD } from './draw/avatar.ts';
import type { AimView } from './draw/avatar.ts';
import { personFor } from './sprites';
import type { User } from './types';

/** One gun as pixel rectangles (a run of a row is one rectangle), `flip` pointing left. */
export function GunArt({ style, flip = false, className, title, onClick }: { style: number; flip?: boolean; className?: string; title?: string; onClick?: (e: React.MouseEvent) => void }) {
  const s = GUNS[style] ?? GUNS[0];
  const w = s.art[0].length;
  const rects = useMemo(() => {
    const out: [number, number, number, string][] = [];
    const col: Record<string, string> = { B: s.body, A: s.trim, D: '#2a2a30', O: '#ff7a1a' };
    s.art.forEach((row, y) => {
      for (let x = 0; x < row.length; x++) {
        const c = row[x];
        if (!col[c]) continue;
        let end = x;
        while (end + 1 < row.length && row[end + 1] === c) end++;
        out.push([x, y, end - x + 1, col[c]]);
        x = end;
      }
    });
    return out;
  }, [s]);
  return (
    <svg className={className} viewBox={`0 0 ${w} 8`} width={w} height={8} shapeRendering="crispEdges" onClick={onClick} style={flip ? { transform: 'scaleX(-1)' } : undefined}>
      {title && <title>{title}</title>}
      {rects.map(([x, y, n, c], k) => <rect key={k} x={x} y={y} width={n} height={1} fill={c} />)}
      {/* a highlight along the top of the body */}
      {rects.filter(([, , , c]) => c === s.body).slice(0, 1).map(([x, y, n], k) => <rect key={`h${k}`} x={x} y={y} width={n} height={1} fill="#fff" opacity={0.25} />)}
    </svg>
  );
}

// ── the rack, on the unfinished basement's back wall, between the hanging bulb and the washer ──
export const RACK = { x: 304, y: 40, w: 58, h: 48 };
const SLOTS: [number, number][] = [[4, 5], [32, 5], [4, 20], [32, 20], [4, 35], [32, 35]];

export function NerfRack({ mini }: { mini: boolean }) {
  const me = useStore((s) => s.me?.id ?? '');
  const guns = useStore((s) => s.nerf.guns);
  const users = useStore((s) => s.users);
  const holder = (style: number) => Object.entries(guns).find(([, n]) => n === style)?.[0];
  const mine = guns[me];
  const pick = (style: number, e: React.MouseEvent) => {
    e.stopPropagation();
    if (mini) return;
    const who = holder(style);
    if (who && who !== me) return;
    // (no walk to the rack: the gun lands in my hand where I stand, since nerf mode would only brisk-walk me there)
    send(who === me ? { t: 'nerf', op: 'drop' } : { t: 'nerf', op: 'take', style });
    if (who !== me && mine === undefined) notify(`${GUNS[style].name} in hand! Move with W A S D, click to fire. Hang it back on the rack to walk normally.`, 'Got it', () => {}, 8000);
  };
  return (
    <div className="nerf-rack" style={{ left: RACK.x, top: RACK.y, width: RACK.w, height: RACK.h, zIndex: RACK.y + RACK.h }}>
      <i className="nerf-rack-sign">NERF</i>
      {GUNS.map((s, k) => {
        const who = holder(k), [x, y] = SLOTS[k];
        return (
          <div key={k} className="nerf-slot" style={{ left: x, top: y }}>
            <i className="nerf-peg" /><i className="nerf-peg r" />
            {who ? (
              <i className={`nerf-empty${who === me ? ' mine' : ''}`} title={who === me ? `Hang your ${s.name} back up` : `${users[who]?.name ?? 'Somebody'} has the ${s.name}`} onClick={(e) => pick(k, e)} />
            ) : (
              <GunArt style={k} className="nerf-on-rack" title={mine !== undefined ? `Swap for the ${s.name}` : `Take the ${s.name} (W A S D to move, click to shoot)`} onClick={(e) => pick(k, e)} />
            )}
          </div>
        );
      })}
    </div>
  );
}

/** Which way somebody faces to point the way `ang` goes (radians on the picture): the walking row it is. */
export const faceFor = (ang: number) => { const deg = (ang * 180) / Math.PI; return deg > -45 && deg <= 45 ? 'walk_right' : deg > 45 && deg <= 135 ? 'walk_down' : deg > -135 && deg <= -45 ? 'walk_up' : 'walk_left'; };

// ── the arms and the gun in somebody's hands, drawn to fit (draw/avatar.ts aimArms), kept for each pose ──
/** Poses are drawn this far apart in angle (5 degrees). */
export const AIM_STEP = Math.PI / 36;
type Layers = { behind: ImageData; front: ImageData; muzzle: [number, number] };
const layersMade = new Map<string, Layers>();
const asImage = (cv: { w: number; tall: number; a: Uint8ClampedArray }) => new ImageData(new Uint8ClampedArray(cv.a), cv.w, cv.tall);
/** The two layers (under them, over them: AIM_PAD wider each side than their frame) for somebody holding gun `style`. */
export function aimLayers(user: User, view: AimView, sit: boolean, ang: number, style: number, right: boolean): Layers {
  const key = `${user.id}|${user.look ?? ''}|${user.color}|${view}|${sit ? 1 : 0}|${right ? 1 : 0}|${Math.round(ang / AIM_STEP)}|${style}`;
  let got = layersMade.get(key);
  if (!got) {
    const r = aimArms(personFor(user), { view, sit, ang, gun: gunPic(style), right });
    got = { behind: asImage(r.behind), front: asImage(r.front), muzzle: r.muzzle };
    layersMade.set(key, got);
    if (layersMade.size > 600) layersMade.delete(layersMade.keys().next().value!);
  }
  return got;
}
void AIM_PAD;

// ── firing ──
export const DART_SPEED = 240;            // dots a second: quick, but a dart from across the room can be dodged
export const RANGE = 900;                // further than any room is across: a dart flies until it hits something
const HAND_UP = 16;                       // how far above somebody's feet their hand (and a dart in flight) is
export type Body = { id: string; x: number; y: number };

/** Where a dart from somebody standing at `from` (their feet), aimed at `to` (a point in the picture), stops: the first
 *  person, piece of furniture or wall in its way (the point aimed at gives only the direction). */
export function fire(from: { x: number; y: number }, to: { x: number; y: number }, blocks: number[][], floor: number[], bodies: Body[], me: string, muzzle?: { x: number; y: number }) {
  const x0 = muzzle?.x ?? from.x, y0 = muzzle?.y ?? from.y - HAND_UP;
  let dx = to.x - x0, dy = to.y - y0;
  const want = Math.hypot(dx, dy);
  if (want < 1) { dx = 1; dy = 0; }
  const len = Math.hypot(dx, dy); dx /= len; dy /= len;
  const end = RANGE;      // (the click is only the direction: it flies on until it hits something)
  void want;
  const [fx0, fy0, fx1, fy1] = floor;
  // (what the shooter stands in, a rug's edge or the couch they sit on, is let go of until the dart is out of it: then
  // it counts like everything else. Nothing else is ever passed through: not a wall beside them.)
  const inside = (x: number, y: number, [a, b, c, d]: number[]) => x >= a && x <= c && y >= b && y <= d;
  let leaving = blocks.filter((k) => inside(from.x, from.y, k));
  let s = 0, hit = '';
  for (; s < end; s += 1) {
    const x = x0 + dx * s, y = y0 + dy * s, gx = x, gy = y + (from.y - y0);      // (the dart, and the floor under it)
    if (s > 6) {
      const body = bodies.find((b) => b.id !== me && Math.abs(x - b.x) <= 6 && y >= b.y - 34 && y <= b.y - 1);
      if (body) { hit = body.id; break; }
    }
    if (gx < fx0 || gx > fx1 || gy > fy1 + 4 || gy < fy0 - 2) break;      // a wall
    if (leaving.length) leaving = leaving.filter((k) => inside(gx, gy, k));
    if (blocks.some((k) => inside(gx, gy, k) && !leaving.includes(k))) break;      // furniture, an inside wall
  }
  const x1 = x0 + dx * s, y1 = y0 + dy * s;
  // the little hop afterwards: off whatever it hit, back the way it came and to one side; in the open, any which way
  const turn = (Math.random() - 0.5) * 2.2, back = s < end ? Math.PI : 0, a = Math.atan2(dy, dx) + back + turn, hop = 4 + Math.random() * 6;
  return { x0, y0, x1, y1, ms: Math.max(30, Math.round((s / DART_SPEED) * 1000)), hit, bx: Math.cos(a) * hop, by: Math.sin(a) * hop * 0.6 };
}

/** A dart, drawn in the room: flies from the hand, hops, lies there a moment and fades. */
export function drawDart(room: HTMLElement, d: { x0: number; y0: number; x1: number; y1: number; ms: number; bx: number; by: number }) {
  const el = document.createElement('i');
  el.className = 'nerf-dart';
  const angle = (Math.atan2(d.y1 - d.y0, d.x1 - d.x0) * 180) / Math.PI;
  el.style.cssText = `left:0;top:0;transform:translate(${d.x0}px,${d.y0}px) rotate(${angle}deg)`;
  room.append(el);
  const fly = el.animate([
    { transform: `translate(${d.x0}px,${d.y0}px) rotate(${angle}deg)` },
    { transform: `translate(${d.x1}px,${d.y1}px) rotate(${angle}deg)` },
  ], { duration: d.ms, easing: 'linear', fill: 'forwards' });
  fly.onfinish = () => {
    const spin = angle + (Math.random() - 0.5) * 300;
    const hop = el.animate([
      { transform: `translate(${d.x1}px,${d.y1}px) rotate(${angle}deg)` },
      { transform: `translate(${d.x1 + d.bx * 0.5}px,${d.y1 + d.by * 0.5 - 5}px) rotate(${(angle + spin) / 2}deg)`, offset: 0.45 },
      { transform: `translate(${d.x1 + d.bx}px,${d.y1 + d.by + 3}px) rotate(${spin}deg)` },
    ], { duration: 320, easing: 'ease-out', fill: 'forwards' });
    hop.onfinish = () => {
      const fade = el.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 900, delay: 900, fill: 'forwards' });
      fade.onfinish = () => el.remove();
    };
  };
}

/** Five hearts over somebody's head in a war; "OUT" while they sit one out. */
export function Hearts({ id }: { id: string }) {
  const n = useStore((s) => (s.nerf.war && s.nerf.guns[id] !== undefined ? s.nerf.hearts[id] ?? 5 : -1));
  const out = useStore((s) => (s.nerf.out[id] ?? 0) > Date.now());
  if (n < 0) return null;
  return (
    <span className={`nerf-hearts${out ? ' out' : ''}`} aria-label={out ? 'Knocked out' : `${n} hearts`}>
      {out ? 'OUT' : Array.from({ length: 5 }, (_, k) => <i key={k} className={k < n ? 'on' : ''} />)}
    </span>
  );
}


