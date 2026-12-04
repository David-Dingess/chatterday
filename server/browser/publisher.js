// The shared browser's publishing page: captures the page everybody is looking at, picture and sound, and sends both
// to the "browser" room; hands what the viewers send back (clicks, keys, addresses) to the program that runs it, and
// says to them what that program has to say (where the page is, where the driver's pointer is).
// The same file under both programs: host.cjs (Electron: `host` comes from preload.cjs) and chrome-host.cjs (the real
// Chrome: `host` comes from chrome-bridge.js).
/* global LivekitClient, host */

(async () => {
  const cfg = await host.settings();
  await new Promise((resolve, reject) => {
    const s = document.createElement('script');
    s.src = cfg.livekitJs;
    s.onload = resolve;
    s.onerror = () => reject(new Error('the voice library would not load'));
    document.head.appendChild(s);
  });
  const { Room, RoomEvent, Track, AudioPresets } = LivekitClient;
  const enc = new TextEncoder(), dec = new TextDecoder();

  let room = null;
  let stream = null;
  let leaving = false;
  let timer = 0;

  /** The page's picture and sound. (Which "screen" is not asked of anybody: Electron is told the page outright, and
   *  Chrome was started with the switch that picks its one tab.) Not out of the host's speakers as well. */
  const capture = () => navigator.mediaDevices.getDisplayMedia({
    video: { width: { ideal: cfg.width, max: cfg.width }, height: { ideal: cfg.height, max: cfg.height }, frameRate: { ideal: cfg.fps, max: cfg.fps } },
    audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false, channelCount: 2, suppressLocalAudioPlayback: true },
  });
  const letGo = () => { stream?.getTracks().forEach((t) => t.stop()); stream = null; };

  /** Starts (or starts again, after `ms`). Chrome hands its tab over only at a click, so there the program is asked to
   *  give one (it calls window.chatterdayStart); Electron needs none. */
  function again(ms) {
    if (leaving) return;
    clearTimeout(timer);
    timer = setTimeout(() => (host.askStart ? host.askStart(0) : void start()), ms);
  }

  async function connect() {
    // The picture first, while the click that allows it is fresh; then the room.
    stream = await capture();
    const video = stream.getVideoTracks()[0], audio = stream.getAudioTracks()[0];
    const r = new Room({ adaptiveStream: false, dynacast: false, disconnectOnPageLeave: false });
    r.on(RoomEvent.DataReceived, (payload, from) => { if (from) host.input(from.identity, from.name ?? '', dec.decode(payload)); });
    r.on(RoomEvent.Disconnected, () => {
      if (room !== r) return;
      room = null;
      letGo();
      host.live(false, 'disconnected');
      again(3000);
    });
    // If the capture ever ends by itself, the whole of it is begun again.
    video.addEventListener('ended', () => { if (!leaving && room === r) { host.log('the capture ended; starting it again'); void r.disconnect(); } });
    await r.connect(cfg.lk, cfg.token);
    room = r;
    await r.localParticipant.publishTrack(video, {
      source: Track.Source.ScreenShare, name: 'browser', simulcast: false, videoCodec: cfg.codec,
      screenShareEncoding: { maxBitrate: cfg.bitrate, maxFramerate: cfg.fps }, degradationPreference: 'balanced',
    });
    if (audio) await r.localParticipant.publishTrack(audio, { source: Track.Source.ScreenShareAudio, name: 'browser-audio', dtx: false, red: false, audioPreset: AudioPresets.musicHighQualityStereo });
    host.live(true, audio ? '' : 'no sound');
  }
  let starting = false;
  async function start() {
    if (leaving || starting || room) return;
    starting = true;
    try { await connect(); } catch (e) {
      host.log('could not start: ' + (e?.name ? e.name + ': ' : '') + (e?.message ?? e));
      host.live(false, 'connect');
      const r = room;
      room = null;
      letGo();
      try { await r?.disconnect(); } catch { /* it never was */ }
      again(3000);
    } finally { starting = false; }
  }

  host.onSay((text, reliable) => {
    if (!room || room.state !== 'connected' || room.remoteParticipants.size === 0) return;
    room.localParticipant.publishData(enc.encode(text), { reliable }).catch(() => {});
  });
  host.onBye(() => { leaving = true; clearTimeout(timer); letGo(); void room?.disconnect(); });

  window.chatterdayStart = () => void start();
  again(0);
})().catch((e) => host.log('failed: ' + (e?.message ?? e)));
