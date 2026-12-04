// The hot springs' numbers, shared by the page (client/src/basement/springs.tsx) and the server
// (server/basement/springs.ts). No DOM here.

export const ID = 'springs';

/** The snowman's stage as it stands (scenery: finished, with its hat). */
export const SNOWMAN_DONE = 9;

export type Springs = { now: number };

/** Whether a point is in a pool ({ c: [cx, cy, rx, ry] }), as the picture draws it (a rounded oblong, a little in from
 *  its wobbly edge). */
export function inPoolC(c: number[], x: number, y: number, pad = 0.96) {
  const dx = Math.abs(x - c[0]) / c[2], dy = Math.abs(y - c[1]) / c[3];
  return Math.pow(Math.pow(dx, 2.6) + Math.pow(dy, 2.6), 1 / 2.6) < pad;
}
/** How far in from a pool's edge a point is: 0 at the edge, 1 in the middle. */
export function poolDepth(c: number[], x: number, y: number) {
  const dx = Math.abs(x - c[0]) / c[2], dy = Math.abs(y - c[1]) / c[3];
  return Math.max(0, 1 - Math.pow(Math.pow(dx, 2.6) + Math.pow(dy, 2.6), 1 / 2.6));
}
