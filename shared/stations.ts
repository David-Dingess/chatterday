// The radio stations of the scenes: each place's music player plays something that fits it (carnival music at the
// carnival, chiptune in the arcade). Shared by the server, which finds what to play (server/music.ts stationRadio), and
// the page, which names it (client/src/components/Music.tsx, client/src/basement/players.tsx).
//
// A station is two YouTube searches, not fixed videos: 24/7 live streams come and go and change their ids, so the
// server searches for them when somebody tunes in (kept for an hour). `live`: a search of live streams, kept only if the
// title matches `must`; `mix`: a search of long videos (over 20 minutes). Whatever turns up is the song and its
// stand-ins, in that order, with the lo-fi radio last, so a stream that will not play (or a search that finds nothing)
// falls through to the next and, at worst, to lo-fi. `video`: one fixed video, played before the searches'.
export type Station = { label: string; video?: string; live?: string; must?: RegExp; mix?: string; not?: RegExp };

export const STATIONS: Record<string, Station> = {
  street: { label: 'Indie radio', live: 'indie folk pop radio 24/7', must: /indie/i, mix: 'chill indie summer playlist' },
  gokart: { label: 'Classic rock', live: 'classic rock radio 24/7', must: /rock/i, mix: 'classic rock driving songs mix' },
  cages: { label: 'Ballpark organ', mix: 'vintage baseball stadium organ music', not: /highlights/i },
  archery: { label: 'Tavern music', live: 'medieval tavern music radio 24/7', must: /medieval|tavern|bard|celtic/i, mix: 'medieval tavern folk music' },
  tennis: { label: 'Lounge', live: 'lounge music radio 24/7', must: /lounge/i, mix: 'upbeat lounge bossa nova mix' },
  carnival: { label: 'Carnival organ', mix: 'carnival calliope band organ music', not: /creepy|spooky|horror|scary|doom|haunted/i },
  arcade: { label: 'Chiptune radio', live: 'chiptune radio 24/7', must: /chip|8.?bit/i, mix: 'chiptune mix' },
  beach: { label: 'Beach radio', live: 'tropical beach music radio 24/7', must: /tropical|surf|beach|island|summer/i, mix: 'surf rock beach party mix' },
  drivein: { label: 'Oldies radio', live: '1950s oldies radio 24/7', must: /oldies|50s|1950|doo.?wop/i, mix: '50s 60s oldies drive-in mix' },
  // (a real record, not a search for "50s jukebox", which finds made-up oldies: the American Graffiti soundtrack, 1973,
  // forty-one original hits of the fifties and early sixties)
  diner: { label: 'Fifties jukebox', mix: 'American Graffiti original soundtrack full album', not: /physical|zeppelin|\bAI\b|cover|remix|lo-?fi|slowed|karaoke/i },
  rooftop: { label: 'Night city jazz', live: 'late night jazz radio city', must: /jazz/i, mix: 'late night city jazz' },
  overlook: { label: 'Folk radio', live: 'acoustic indie folk radio 24/7', must: /folk|acoustic/i, mix: 'acoustic folk mountain playlist' },
  springs: { label: 'Spa radio', live: 'spa music radio 24/7', must: /\bspa\b|zen|onsen|meditation/i, mix: 'japanese onsen relaxing music' },
  gasstation: { label: 'Synthwave radio', live: 'synthwave radio 24/7', must: /synth/i, mix: 'late night synthwave drive mix' },
  motel: { label: 'Desert lounge', mix: 'desert surf guitar lounge', not: /horror/i },
  garden: { label: 'Koto and shakuhachi', live: 'koto shakuhachi music 24/7', must: /koto|shakuhachi/i, mix: 'koto shakuhachi japanese garden music' },
  lodge: { label: 'Fireside jazz', live: 'cozy fireplace jazz radio', must: /jazz/i, mix: 'cozy cabin fireplace jazz' },
  river: { label: 'Reggae radio', live: 'reggae radio 24/7', must: /reggae|dub/i, mix: 'summer reggae mix' },
  park: { label: 'Acoustic radio', live: 'acoustic guitar radio 24/7', must: /acoustic|guitar|folk/i, mix: 'easy acoustic afternoon playlist' },
  speakeasy: { label: 'Twenties jazz', live: '1920s 1930s swing jazz radio', must: /19[234]0s|swing|gramophone/i, mix: '1920s speakeasy jazz swing' },
  studio: { label: 'Hip-hop beats', live: 'boom bap hip hop instrumental radio', must: /hip.?hop|boom.?bap|beats/i, mix: 'hip hop instrumentals mix' },
  library: { label: 'Classical radio', live: 'classical music radio 24/7', must: /classical/i, mix: 'classical music for reading' },
  gym: { label: 'Workout radio', live: 'workout music radio 24/7', must: /workout|gym|fitness|edm/i, mix: 'gym workout music mix' },
  soccer: { label: 'Matchday radio', mix: 'retro football video game soundtrack songs', not: /\bAI\b|slowed|remix|lo-?fi/i },
};

/** What a radio on this floor asks the server for: the scene's own station, or the lo-fi anywhere else. */
export const stationOf = (floor: string | null | undefined) => (floor && STATIONS[floor] ? `radio:${floor}` : 'radio:lofi');
/** What it is called, for the radio's menu. */
export const stationLabel = (floor: string | null | undefined) => (floor && STATIONS[floor] ? STATIONS[floor].label : 'Lo-fi radio');
