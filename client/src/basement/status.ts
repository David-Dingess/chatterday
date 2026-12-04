// What being in one of the newer scenes reads as in somebody's status ("At the go-kart track"): each scene says its own,
// in its layout (things.status, written by its script in scripts/basement/), so a new scene needs no change here or in
// components/ui.tsx. The older scenes have words of their own for where in them one is (campfire.ts, yard.ts, lake.ts),
// and are asked first.
const layouts = import.meta.glob<{ LAYOUT: { things?: { status?: string } } }>('./*.gen.ts', { eager: true });
const STATUS: Record<string, string> = {};
for (const [file, mod] of Object.entries(layouts)) {
  const s = mod.LAYOUT?.things?.status;
  if (typeof s === 'string' && s) STATUS[file.replace(/^\.\//, '').replace(/\.gen\.ts$/, '')] = s;
}

export function sceneText(p: { floor?: string } | undefined): string | null {
  return (p?.floor && STATUS[p.floor]) || null;
}
