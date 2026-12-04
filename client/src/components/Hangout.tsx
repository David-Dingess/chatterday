import { useEffect, useRef, useState } from 'react';
import { setPrefs, toast, useStore } from '../store';
import { applyVolumes, setSeeing, setWatching, videoTrack } from '../voice';
import type { VideoKind } from '../voice';
import { Avatar, Icon } from './ui';
import { doubleTap } from '../touch';

// ───────── a live picture (a shared screen, or a camera), wherever it is shown ─────────

export function LiveVideo({ userId, kind = 'screen' }: { userId: string; kind?: VideoKind }) {
  const ref = useRef<HTMLVideoElement>(null);
  const rev = useStore((s) => s.voice.rev);
  // (my own camera is shown to me as a mirror would show it, as every camera app does; everybody else sees it the right way round)
  const mirror = useStore((s) => kind === 'cam' && userId === s.me?.id && !!s.voice.camMirror);
  useEffect(() => {
    const track = videoTrack(userId, kind);
    const el = ref.current;
    if (!track || !el) return;
    track.attach(el);
    return () => { track.detach(el); };
  }, [userId, kind, rev]);
  return <video ref={ref} className={mirror ? 'as-mirror' : undefined} autoPlay playsInline muted />;
}

/** One picture on the stage: whose it is, and whether it is their screen or their camera. */
type Item = { id: string; kind: VideoKind; key: string };

function StreamTile({ id, kind, big = false, onPick, column }: { id: string; kind: VideoKind; big?: boolean; onPick: () => void; column?: string }) {
  const user = useStore((s) => s.users[id]);
  const meId = useStore((s) => s.me?.id);
  const mediaVol = useStore((s) => s.prefs.mediaVol);
  const tile = useRef<HTMLDivElement>(null);
  const presence = useStore((s) => s.presence);
  const users = useStore((s) => s.users);
  const cam = kind === 'cam';
  // I have this screen (or camera) open: its owner is told. (Not for my own.)
  useEffect(() => {
    if (id === meId) return;
    const tell = cam ? setSeeing : setWatching;
    tell(id, true);
    return () => tell(id, false);
  }, [id, meId, cam]);
  const eyes = Object.keys(presence).filter((u) => u !== id && presence[u].state !== 'offline' && presence[u].voice?.[cam ? 'seeing' : 'watching']?.includes(id)).map((u) => users[u]?.name ?? 'someone');
  const full = () => void (document.fullscreenElement === tile.current ? document.exitFullscreen() : tile.current?.requestFullscreen());
  // The browser's own picture-in-picture: a small window that stays on top of everything, games included
  const pop = () => {
    const video = tile.current?.querySelector('video');
    if (!video) return;
    if (document.pictureInPictureElement === video) void document.exitPictureInPicture().catch(() => {});
    else void video.requestPictureInPicture().catch(() => toast('Could not pop this stream out.'));
  };
  return (
    <div className={`tile${big ? ' big' : ''}${cam ? ' cam' : ''}`} ref={tile} style={column ? { gridColumn: column } : undefined} {...doubleTap(full)}>
      <div className="frame" onClick={onPick} title={big ? 'Double-click for full screen' : 'Click to make it large, double-click for full screen'}><LiveVideo userId={id} kind={kind} /></div>
      <div className="tile-bar">
        <Avatar user={user} size={22} /><b>{cam && <Icon name="video" size={12} />} {user?.name}{id === meId ? ' (you)' : ''}</b>
        {id !== meId && !cam && (
          <label title="Volume of this stream's sound"><Icon name="speaker" />
            <input type="range" min={0} max={1} step={0.05} value={mediaVol[id] ?? 0.7}
              onChange={(e) => { setPrefs({ mediaVol: { ...mediaVol, [id]: Number(e.target.value) } }); applyVolumes(); }} />
          </label>
        )}
        <span className="eyes" title={eyes.length ? `Watching: ${eyes.join(', ')}` : 'Nobody is watching yet'}><Icon name="eye" size={12} />{eyes.length}</span>
        <button className="icon" title="Full screen (Esc to leave)" onClick={full}><Icon name="full" /></button>
        <button className="icon pop" title="Pop out: a small window that stays on top while you do something else" onClick={pop}><Icon name="up" /></button>
      </div>
    </div>
  );
}

const count = (n: number, one: string) => `${n} ${one}${n === 1 ? '' : 's'}`;

/** Every screen and camera at once, each as large as the room there is allows: the number of columns is whichever
 *  leaves the pictures largest (two side by side on a wide monitor, one over the other in a tall window), and is worked
 *  out again whenever the view changes size. */
function Tiles({ items, onPick }: { items: Item[]; onPick: (key: string) => void }) {
  const box = useRef<HTMLDivElement>(null);
  const n = items.length;
  const [cols, setCols] = useState(() => Math.ceil(Math.sqrt(n)));
  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const fit = () => {
      const w = el.clientWidth - 2 * TILES_PAD, h = el.clientHeight - 2 * TILES_PAD;
      if (w <= 0 || h <= 0) return;
      let best = 1, most = 0;
      for (let c = 1; c <= n; c++) {
        const rows = Math.ceil(n / c);
        // (how wide a 16:9 picture can be in a cell of this many columns and rows, its bar under it)
        const wide = Math.min((w - TILES_GAP * (c - 1)) / c, ((h - TILES_GAP * (rows - 1)) / rows - TILE_BAR) * 16 / 9);
        if (wide > most) { most = wide; best = c; }
      }
      setCols(best);
    };
    fit();
    const seen = new ResizeObserver(fit);
    seen.observe(el);
    return () => seen.disconnect();
  }, [n]);
  // A last row that is not full sits in the middle, not to the left: the grid has two half-columns to a picture, so
  // that row's first picture can start any number of halves in.
  const over = n % cols;
  return (
    <div className="tiles" ref={box} style={{ gridTemplateColumns: `repeat(${cols * 2}, minmax(0, 1fr))` }}>
      {items.map((x, i) => <StreamTile key={x.key} id={x.id} kind={x.kind} onPick={() => onPick(x.key)} column={over && i === n - over ? `${cols - over + 1} / span 2` : undefined} />)}
    </div>
  );
}
// (as in styles.css: .tiles' padding and gap, and about how tall a .tile-bar is)
const TILES_PAD = 12, TILES_GAP = 10, TILE_BAR = 36;

/** Like Discord's stream view: a grid of every screen and camera in the call, or one large with the rest in a strip. */
export function Stage() {
  const screens = useStore((s) => s.voice.screens);
  const cams = useStore((s) => s.voice.cams);
  const users = useStore((s) => s.users);
  // Everything at once, in a grid, unless one was picked to be large; whichever was chosen last is how the view opens
  // next time too (on this device). A picture by itself is large either way.
  const grid = useStore((s) => s.prefs.stageGrid);
  const [picked, setPicked] = useState<string | null>(null);
  const stage = useRef<HTMLElement>(null);
  const items: Item[] = [...screens.map((id) => ({ id, kind: 'screen' as const, key: `screen:${id}` })), ...cams.map((id) => ({ id, kind: 'cam' as const, key: `cam:${id}` }))];
  // (with nothing picked, or the one picked gone: the first screen, a screen being there to be read and a face not)
  const focused = items.length === 1 ? items[0] : grid ? null : items.find((x) => x.key === picked) ?? items[0];
  const others = focused ? items.filter((x) => x !== focused) : [];
  const setFocus = (key: string) => { setPicked(key); if (grid) setPrefs({ stageGrid: false }); };
  const setGrid = () => { if (!grid) setPrefs({ stageGrid: true }); };
  const title = focused ? `${users[focused.id]?.name}'s ${focused.kind === 'cam' ? 'camera' : 'screen'}`
    : [screens.length && count(screens.length, 'screen'), cams.length && count(cams.length, 'camera')].filter(Boolean).join(', ');
  return (
    <section className="stage" ref={stage}>
      <header className="bar">
        <h2><Icon name={screens.length ? 'screen' : 'video'} /> {title}</h2>
        {items.length > 1 && (
          <div className="seg">
            <button className={focused ? '' : 'active'} title="Every screen and camera at once" onClick={setGrid}>Grid</button>
            <button className={focused ? 'active' : ''} title="One large, the rest in a strip under it" onClick={() => setFocus((focused ?? items.find((x) => x.key === picked) ?? items[0]).key)}>Focus</button>
          </div>
        )}
        <button title="Fill the whole monitor (Esc to leave)" onClick={() => void (document.fullscreenElement && document.fullscreenElement !== document.documentElement ? document.exitFullscreen() : stage.current?.requestFullscreen())}><Icon name="full" /> Full screen</button>
        <button onClick={() => useStore.setState({ view: { kind: 'hangout' } })}>Back to the room</button>
      </header>
      {focused ? (
        <div className="focus-view">
          <StreamTile key={focused.key} id={focused.id} kind={focused.kind} big onPick={() => { if (items.length > 1) setGrid(); }} />
          {others.length > 0 && (
            <div className="filmstrip">
              {others.map((x) => (
                <button key={x.key} className="thumb" onClick={() => setFocus(x.key)} title={`Watch ${users[x.id]?.name}${x.kind === 'cam' ? "'s camera" : "'s screen"}`}>
                  <LiveVideo userId={x.id} kind={x.kind} /><span>{x.kind === 'cam' && <Icon name="video" size={12} />} {users[x.id]?.name}</span>
                </button>
              ))}
            </div>
          )}
        </div>
      ) : (
        <Tiles items={items} onPick={setFocus} />
      )}
    </section>
  );
}
