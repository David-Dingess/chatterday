// The guns, as pixel art pointing right (no page, no React: the room draws them in people's hands with
// draw/avatar.ts's aimArms, and a script can lay every one out to look at). B the body, A its trim, D the dark parts, O
// the orange muzzle. `grip`: where the hand holds it; `fore`: on a long gun, where the other hand does (dots of the art).
import type { GunPic } from './draw/avatar.ts';
/** Not a Nerf gun: the batting cages' bat (client/src/basement/cages.tsx), drawn in the hands by the same code. W the
 *  wood, w its shade, k the tape on the handle. */
export const BAT_STYLE = 100;
const BAT_TONES: Record<string, string> = { W: '#8a5a34', w: '#5c3a20', k: '#1e1e24', h: '#aab0bc' };
const BAT_ART = [
  '....................',
  '.............wWWWw..',
  'k........wWWWWWWWWW.',
  'kkkkkWWWWWWWWWWWWWWW',
  'kkkkkWWWWWWWWWWWWWWW',
  'k........wwwwwwwwww.',
  '.............wwwww..',
  '....................'];

export type Gun = { name: string; body: string; trim: string; art: string[]; grip: [number, number]; fore?: [number, number] };
export const GUNS: Gun[] = [
  { name: 'Blaster', body: '#3a7bd5', trim: '#ff8a1f', grip: [2, 5], art: [
    '....AAAAAA........',
    '.BBBBBBBBBBBBBBBOO',
    '.BBBBBBBBBBBBBBBOO',
    '.BBBDDDBBBBBBA....',
    '.BBB.D.D..........',
    '.ABB..DD..........',
    '.AAB..............',
    '.AA...............'] },
  { name: 'Longshot', body: '#f2d22e', trim: '#3a3a44', grip: [7, 5], fore: [14, 3], art: [
    '........DDDD..........',
    'AA......D..D..........',
    'ABBBBBBBBBBBBBBBBBBBOO',
    'AABBBBBBBBBBBBBBBBBB..',
    '..AAA.BBDDBB..........',
    '......BB.D............',
    '......AA..............',
    '......AA..............'] },
  { name: 'Pump-Action', body: '#3fbf63', trim: '#ff8a1f', grip: [5, 5], fore: [14, 4], art: [
    '......................',
    '..BBBBBBBBBBBBBBBBBBOO',
    'BBBBBBBBBBBBBBBBBBBBOO',
    'BBBBBDDBBBBAAAAAA.....',
    'BB..BB.D...AAAAAA.....',
    '....BB.DD.............',
    '....AA................',
    '....AA................'] },
  { name: 'Drum Mag', body: '#e5484d', trim: '#f4f1e9', grip: [3, 5], art: [
    '....DDDDDD..........',
    '..BBBBBBBBBBBBBBBBOO',
    '..BBBBBBBBBBBBBBBBOO',
    '..BBBDBAAAABBBB.....',
    '..BBB.DAAAAAA.......',
    '..ABB.DAAAAAA.......',
    '..AA...AAAAA........',
    '..AA................'] },
  { name: 'Pocket', body: '#ff6fb5', trim: '#7a2ce0', grip: [2, 5], art: [
    '.............',
    '.BBBBBBBBBOO.',
    '.BBBBBBBBBOO.',
    '.BBDDBA......',
    '.BB.D........',
    '.AA..........',
    '.AA..........',
    '.............'] },
  { name: 'Rival', body: '#8a4ad8', trim: '#26262e', grip: [5, 6], fore: [11, 4], art: [
    '..DDDDDDDDDD........',
    '..BBBBBBBBBBBBBBBB..',
    'BBBBBBBBBBBBBBBBBBOO',
    'BBBBBBBBBBBBBBBBBBOO',
    'BBBBDDDBBBBB........',
    'BB..BD.D............',
    '....BBDD............',
    '....AA..............'] },
];

/** A gun as aimArms wants it. */
export function gunPic(style: number): GunPic {
  if (style === BAT_STYLE) return { art: BAT_ART, tones: { ...BAT_TONES, B: BAT_TONES.W, A: BAT_TONES.W, O: BAT_TONES.h, D: BAT_TONES.k }, grip: [3, 4] };
  const g = GUNS[style] ?? GUNS[0];
  return { art: g.art, tones: { B: g.body, A: g.trim, D: '#2a2a30', O: '#ff7a1a' }, grip: g.grip, ...(g.fore ? { fore: g.fore } : {}) };
}
