import { useMemo, useRef, useState } from 'react';
import { api, upload } from '../api';
import { playSound } from '../sfx';
import { send, setPrefs, toast, toggleFav, useStore } from '../store';
import { Icon, Star, SureButton } from './ui';
import { doubleTap } from '../touch';
import type { Me } from '../types';

// ───────── soundboard (bottom dock) ─────────
// Sounds live on the server: whoever adds one, everybody gets the button.

/** Uploads a clip as my own entrance or exit sound: not a button, nobody else can pick it, and it is mine at once. */
export async function uploadOwnSound(file: File, which: 'entrance' | 'exit', name = file.name.replace(/\.[^.]+$/, '')) {
  const f = await upload(file, 'sound');
  const { me } = await api<{ me: Me }>('/sounds', { name: name.slice(0, 24), fileId: f.id, mine: which });
  useStore.setState({ me });
  toast(`“${name.slice(0, 24)}” is now your ${which} sound.`);
}

export function SoundDock() {
  const everySound = useStore((s) => s.sounds);
  const sounds = useMemo(() => everySound.filter((x) => !x.entranceFor), [everySound]);        // (a person's own entrance clip is not a button)
  const users = useStore((s) => s.users);
  const inVoice = useStore((s) => s.voice.channelId != null);
  const soundVol = useStore((s) => s.prefs.soundVol);
  const playingNow = useStore((s) => s.soundBusy);
  const favs = useStore((s) => s.prefs.favSounds);
  // Starred ones first, in the order they were starred, above a line; the rest after it, as before.
  const [starred, rest] = useMemo(() => [
    sounds.filter((x) => favs[x.id]).sort((a, b) => favs[a.id] - favs[b.id]),
    sounds.filter((x) => !favs[x.id]),
  ], [sounds, favs]);
  const open = useStore((s) => s.prefs.dockOpen);
  const dockH = useStore((s) => s.prefs.dockH);
  const list = useRef<HTMLDivElement>(null);
  // The top edge can be dragged: up for more rows of buttons, down for fewer. Double-click fits them all in.
  const tallest = () => Math.round(window.innerHeight * 0.7);
  const fit = () => { if (list.current) setPrefs({ dockH: Math.max(40, Math.min(tallest(), list.current.scrollHeight + 2)) }); };
  const grab = (e: React.PointerEvent) => {
    // (from the height it is drawn at: the column on the right can hold it taller than dockH, and a drag must move it at once)
    const y0 = e.clientY, h0 = list.current?.clientHeight ?? dockH;
    const move = (ev: PointerEvent) => setPrefs({ dockH: Math.round(Math.max(40, Math.min(tallest(), h0 + y0 - ev.clientY))) });
    const stop = () => {
      window.removeEventListener('pointermove', move);
      window.removeEventListener('pointerup', stop);
      document.body.classList.remove('dragging');
    };
    window.addEventListener('pointermove', move);
    window.addEventListener('pointerup', stop);
    document.body.classList.add('dragging');
    e.preventDefault();
  };
  const me = useStore((s) => s.me)!;
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState<{ file: File; name: string; emoji: string } | null>(null);
  const [busy, setBusy] = useState(false);

  async function save() {
    if (!draft) return;
    setBusy(true);
    try {
      const f = await upload(draft.file, 'sound');
      await api('/sounds', { name: draft.name, emoji: draft.emoji, fileId: f.id });
      setDraft(null);
    } catch (e: any) { toast(e.message); }
    setBusy(false);
  }
  // The same file as my own entrance or exit sound instead: just for me, not a button
  async function saveMine(which: 'entrance' | 'exit') {
    if (!draft) return;
    setBusy(true);
    try { await uploadOwnSound(draft.file, which, draft.name.trim() || which); setDraft(null); } catch (e: any) { toast(e.message); }
    setBusy(false);
  }

  const button = (s: (typeof sounds)[number]) => (
    <span key={s.id} className="sound">
      <button className={(playingNow[s.id] ?? 0) > Date.now() ? 'playing' : ''} disabled={(playingNow[s.id] ?? 0) > Date.now()} title={(playingNow[s.id] ?? 0) > Date.now() ? 'Playing: it can be pressed again when it has finished' : `Added by ${users[s.userId]?.name ?? 'someone'}`}
        onClick={() => (inVoice ? send({ t: 'sound', id: s.id }) : void playSound(s))}>{s.name}</button>
      <button className={`fav${favs[s.id] ? ' on' : ''}`} title={favs[s.id] ? 'Take it out of your favorites' : 'Add to your favorites (just for you)'} aria-pressed={!!favs[s.id]}
        onClick={() => toggleFav(s.id)}><Star on={!!favs[s.id]} /></button>
      {editing && (s.userId === me.id || me.role === 'admin') &&
        <SureButton className="del" title="Delete for everyone" onSure={() => void api(`/sounds/${s.id}`, undefined, 'DELETE')}><Icon name="close" size={8} /></SureButton>}
    </span>
  );

  // Opened and shut from my own row in the voice chat (the left panel), and by the X here. Shut, or out of the voice
  // chat, there is nothing of it on the page: the room has the height.
  if (!open || !inVoice) return null;
  return (
    <div className="dock">
      <div className="dock-grip" onPointerDown={grab} {...doubleTap(fit)} title="Drag to make the soundboard taller or shorter. Double-click to fit every sound." />
      {draft ? (
        <div className="dock-draft">
          <input autoFocus maxLength={24} value={draft.name} onChange={(e) => setDraft({ ...draft, name: e.target.value })} aria-label="Name"
            onKeyDown={(e) => { if (e.key === 'Enter' && draft.name.trim()) void save(); }} />
          <button className="primary" disabled={busy || !draft.name.trim()} onClick={save}>{busy ? 'Adding…' : 'Add for everyone'}</button>
          <button disabled={busy} title="Plays for everyone in voice when you join. Not a soundboard button." onClick={() => void saveMine('entrance')}>My entrance sound</button>
          <button disabled={busy} title="Plays for the people you leave behind in voice. Not a soundboard button." onClick={() => void saveMine('exit')}>My exit sound</button>
          <button onClick={() => setDraft(null)}>Cancel</button>
        </div>
      ) : (
        <div className="dock-sounds" ref={list} style={{ minHeight: dockH }}>
          {starred.map(button)}
          {starred.length > 0 && <div className="dock-favs"><span>favorites</span></div>}
          {rest.map(button)}
          {!sounds.length && <span className="empty">No sounds yet. Add one and the whole group gets it.</span>}
        </div>
      )}
      {/* the right-hand column: what it is, then the volume, then the buttons, each on its own line, so the sounds have
          all the width there is */}
      <div className="dock-side">
        <button className="icon dock-x" title="Close the soundboard" onClick={() => setPrefs({ dockOpen: false })}><Icon name="close" /></button>
        <b>Soundboard</b>
        <small>Everyone in voice hears it</small>
        <label className="dock-vol" title="Soundboard volume (just for you)"><Icon name="speaker" />
          <input type="range" min={0} max={1} step={0.02} value={soundVol} onChange={(e) => setPrefs({ soundVol: Number(e.target.value) })} />
        </label>
        <div className="dock-tools">
        <label className="btn" title="Add a sound for the whole group, or as your own entrance or exit sound"><Icon name="plus" />Add
          <input type="file" accept="audio/*,.mp3,.wav,.ogg,.m4a,.flac" hidden onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) setDraft({ file, name: file.name.replace(/\.[^.]+$/, '').slice(0, 24), emoji: 'note' });
            e.target.value = '';
          }} />
        </label>
        {sounds.length > 0 && <button className={editing ? 'primary' : ''} onClick={() => setEditing(!editing)}>{editing ? 'Done' : 'Edit'}</button>}
        </div>
      </div>
    </div>
  );
}
