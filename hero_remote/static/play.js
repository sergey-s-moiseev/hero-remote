const el = (id) => document.getElementById(id);
const status = (message, tone = "idle") => {
  const indicator = el("connection");
  if (indicator.textContent !== message) indicator.textContent = message;
  indicator.dataset.tone = tone;
};
const randomId = () => crypto.randomUUID();
const tab = randomId();
const TICKS_PER_SECOND = 4;
let version, state, seq = 0, requestBusy = false;
let signFeedback = null;
let possessionBusy = false;
let frameTime = performance.now();
const canvas = el("map");
const ctx = canvas.getContext("2d");
const minimap = el("minimap");
const mini = minimap.getContext("2d");
const radar = el("radar").getContext("2d");
const radarWindow = 216;
const radarLayer = document.createElement("canvas");
radarLayer.width = minimap.width * 2 + radarWindow;
radarLayer.height = minimap.height * 2 + radarWindow;
const mapLayer = document.createElement("canvas");
mapLayer.width = minimap.width;
mapLayer.height = minimap.height;
let mappedPlaces;
const fallbackLayer = document.createElement("canvas");
fallbackLayer.width = canvas.width;
fallbackLayer.height = canvas.height;
let minimapView;
let radarView;
let fallbackView;
let lastMiniMarker;
const soundButton = el("sound");
const menuSoundButton = el("menu-sound");
const volume = el("volume");
const dialogueVolume = el("dialogue-volume");
const settingsOpen = el("settings-open");
const settingsDialog = el("settings-dialog");
const lessMotion = el("less-motion");
const combatBlood = el("combat-blood");
const combatSounds = ["whoosh_light", "whoosh_heavy", "impact_wood", "shield_block",
  "projectile_hit", "cast_charge", "combat_heal", "status", "cellar_drip", "cellar_splash", "rage", "auction_gavel"];
const originalSounds = ["hit", "heal", "lightning"];
const effects = [
  "steps", "scroll", "quest", "reward", "coins", "loot", "rare_loot", "equip", "break", "chest",
  "potion", "encounter", "victory", "defeat", "portal", "bless", "curse", "wind", "forge", "prayer", "thunder",
  ...combatSounds,
];
const sounds = Object.fromEntries([
  ...originalSounds.map(name => [name, new Audio(`/sound/${name}`)]),
  ...effects.map(name => [name, new Audio(`/effects/${name === "combat_heal" ? "heal" : name}.wav`)]),
]);
const musicPlaylists = {
  menu: ["menu-four-note-jest", "menu-plucked-lutes-secret"],
  exploration: ["exploration", "road-woodland-path", "road-wandering-motif"],
  riverside: ["riverside-morning", "riverside-morning-alt"],
  town: ["town"],
  night: ["night"],
  dungeon: ["dungeon"],
};
const music = Object.fromEntries(Object.entries(musicPlaylists).map(([zone, names]) =>
  [zone, names.map(name => {
    const track = new Audio(`/music/${name}.mp3`);
    track.loop = names.length === 1;
    return track;
  })]));
const riversideMusicSpots = new Set(["creek", "ferry", "ford", "river_stones"]);
const musicFadeMs = 2200;
// Локация -> фоновый луп окружения; подземелья покрываются флагом underground.
const ambienceSpots = {
  sea: ["sea_pier", "trade_port", "ferry", "ford", "coast_road"],
  fire: ["tavern", "tavern_upper", "smithy"],
  wind: ["quarry", "quarry_office", "quarry_upper", "mountain_pass", "fortress_gate", "arena"],
  forest: ["forest", "creek", "charcoal_camp", "cold_kiln", "forest_camp", "forest_cairn",
           "watch_oak", "west_post", "east_post", "signal_tower", "crossroads", "field",
           "guild_gate", "meadow_burrows", "fallow_orchard", "birch_edge", "river_stones"],
  dungeon: ["old_cellar"],
};
const ambience = {
  sea: new Audio("/effects/amb_sea.wav"),
  dungeon: new Audio("/effects/amb_dungeon.wav"),
  fire: new Audio("/effects/amb_fire.wav"),
  forest: new Audio("/effects/amb_forest.wav"),
  wind: new Audio("/effects/amb_wind.wav"),
};
const musicTracks = Object.values(music).flat();
const ambienceTracks = Object.values(ambience);
const audioTracks = [...Object.values(sounds), ...musicTracks, ...ambienceTracks];
for (const track of audioTracks) track.preload = "none";
for (const track of ambienceTracks) track.loop = true;
let soundEnabled = localStorage.getItem("hero-remote-sound") !== "false";
let audioUnlocked = false;
let musicZone = "menu";
const musicPositions = Object.fromEntries(Object.keys(music).map(zone => [zone, 0]));
let musicMix = new Map([[music.menu[0], 1]]);
let musicRequest = 0;
let ambienceZone = null;
let ambienceMix = Object.fromEntries(Object.keys(ambience).map(name => [name, 0]));
let ambienceFadeFrame = 0;
let nightAmbienceDamp = 1;
let fadeFrame = 0;
let gameEffects = false;
const speech = window.speechSynthesis;
const DialogueAudioContext = window.AudioContext || window.webkitAudioContext;
let neuralSpeech = false;
let dialogueContext;
let dialogueGain;
// Voice family, stable slot within that family, pitch and speaking rate.
const npcVoices = {
  hero_male: ["Yuri", 0, 1.00, .98],
  hero_female: ["Milena", 0, 1.00, .97],
  clerk: ["Yuri", 1, 1.11, 1.01],
  innkeeper: ["Milena", 1, 0.88, 0.93],
  caretaker: ["Yuri", 2, 0.83, 0.86],
  physician: ["Milena", 2, 1.08, .91],
  guard: ["Milena", 3, 0.99, 1.12],
  guild_registrar: ["Yuri", 0, 1.04, 1.03],
  guild_instructor: ["Milena", 4, 1.02, 1.08],
  guild_ranker: ["Yuri", 1, 0.90, 0.89],
  guild_pet_trainer: ["Yuri", 3, 1.13, 1.04],
  blacksmith: ["Yuri", 4, 0.75, 0.94],
  tavern_server: ["Milena", 5, 1.18, 1.10],
  guild_server: ["Yuri", 5, 0.94, 0.96],
  ferryman: ["Milena", 6, .86, 1.00],
  quarry_master: ["Yuri", 5, .99, .96],
  harbor_master: ["Milena", 4, .96, .94],
  dockworker: ["Yuri", 8, .88, 1.01],
  west_ranger: ["Yuri", 6, 1.06, 1.01],
  charcoal_burner: ["Milena", 7, 1.00, .95],
  forest_keeper: ["Yuri", 7, 1.10, .90],
  east_lookout: ["Milena", 8, 1.08, .99],
  party_taya: ["Milena", 6, 1.28, 1.15],
  party_klim: ["Yuri", 6, 0.98, 0.85],
  party_vara: ["Milena", 7, 0.91, 1.15],
  party_miron: ["Yuri", 7, 0.81, 0.99],
  party_lada: ["Milena", 8, 1.11, 1.19],
  party_neveya: ["Milena", 5, 0.92, 0.88],
  party_velmir: ["Yuri", 6, 1.09, 1.03],
  party_zlata: ["Milena", 4, 0.96, 1.11],
};
const voiceFamilies = {
  Milena: /milena|милена|irina|ирина|tatyana|татьяна|svetlana|светлана|dariya|дарья|alena|ал[её]на/i,
  Yuri: /yuri|yury|юрий|pavel|павел|dmitri|дмитрий|maksim|maxim|максим|ivan|иван/i,
};
let spokenDialogue;
let spokenReactionSeq = 0;
let finishedDialogueSeq;
let activeDialogue;

function stopDialogue() {
  const playback = activeDialogue;
  if (!playback) return;
  activeDialogue = undefined;
  applyVolume();
  clearTimeout(playback.timeout);
  playback.cancel?.();
}

function finishDialogue(playback, completed) {
  if (activeDialogue !== playback) return;
  const transient = playback.conversation.transient;
  if (completed && !transient) finishedDialogueSeq = playback.conversation.seq;
  stopDialogue();
  if (!transient && !document.hidden) heartbeat();
  syncDialogue();
}

function beginDialogue(playback, timeout = 24000) {
  playback.started = true;
  clearTimeout(playback.timeout);
  playback.timeout = setTimeout(() => finishDialogue(playback, false), timeout);
  applyVolume();
}

function dialogueVoices(language) {
  return speech?.getVoices().filter(voice => voice.lang.toLowerCase().split(/[-_]/)[0] === language)
    .sort((a, b) => a.voiceURI.localeCompare(b.voiceURI)) ?? [];
}

function playBrowserDialogue(playback, voices = dialogueVoices(playback.language)) {
  if (!voices.length) {
    finishDialogue(playback, false);
    return;
  }
  const {conversation} = playback;
  const actor = conversation.npc === "hero" ? `hero_${state.gender}` : conversation.npc;
  const [family, slot, pitch, rate] = npcVoices[actor] ?? ["Milena", 0, 1, 1];
  const matching = voices.filter(candidate => voiceFamilies[family].test(candidate.name));
  const choices = matching.length ? matching : voices;
  const utterance = new SpeechSynthesisUtterance(playback.line);
  utterance.voice = choices[slot % choices.length];
  utterance.lang = utterance.voice.lang;
  utterance.pitch = pitch;
  utterance.rate = rate;
  utterance.volume = Number(dialogueVolume.value);
  playback.cancel = () => speech.cancel();
  utterance.onstart = () => {
    if (activeDialogue === playback) beginDialogue(playback);
  };
  utterance.onend = () => finishDialogue(playback, true);
  utterance.onerror = () => finishDialogue(playback, false);
  speech.speak(utterance);
}

async function playNeuralDialogue(playback) {
  const controller = new AbortController();
  const deadline = setTimeout(() => controller.abort(), 4000);
  playback.cancel = () => controller.abort();
  try {
    const {seq, line} = playback.conversation;
    const response = await fetch("/api/dialogue/audio", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({seq, line}), signal: controller.signal,
    });
    if (response.status === 404) {
      finishDialogue(playback, false);
      return;
    }
    if (!response.ok) throw new Error(t("Озвучка недоступна"));
    const buffer = await dialogueContext.decodeAudioData(await response.arrayBuffer());
    if (activeDialogue !== playback) return;
    if (dialogueContext.state !== "running") throw new Error(t("Звук браузера приостановлен"));
    const source = dialogueContext.createBufferSource();
    source.buffer = buffer;
    source.connect(dialogueGain);
    playback.cancel = () => {
      source.onended = null;
      source.stop();
      source.disconnect();
    };
    source.onended = () => finishDialogue(playback, true);
    source.start();
    beginDialogue(playback, Math.ceil(buffer.duration * 1000) + 1500);
  } catch {
    if (activeDialogue === playback) playBrowserDialogue(playback);
  } finally {
    clearTimeout(deadline);
  }
}

function syncDialogue() {
  if (digestDialog.open) {
    stopDialogue();
    return;
  }
  const scene = state?.conversation;
  const canPlay = soundEnabled && audioUnlocked && !document.hidden && Number(dialogueVolume.value);
  const playback = activeDialogue;
  const current = playback?.conversation;
  const leftSpeaker = current?.transient && (current.location !== state?.location ||
    !state?.audible_speakers?.includes(current.npc));
  const superseded = current?.transient ? scene || leftSpeaker : scene?.seq !== current?.seq;
  if (playback && (!canPlay || (!playback.started && superseded))) {
    stopDialogue();
    if (document.hidden && !current.transient) spokenDialogue = undefined;
  }
  const conversation = scene ?? state?.reaction;
  if (!canPlay || activeDialogue || !conversation?.line || conversation.pending ||
      (conversation.transient ? conversation.seq <= spokenReactionSeq : spokenDialogue?.seq === conversation.seq)) return;
  const line = t(conversation.line);
  const language = gameLanguage === "en" && !/[А-Яа-яЁё]/.test(line) ? "en" : "ru";
  const voices = dialogueVoices(language);
  const useNeural = dialogueContext?.state === "running" && language === "ru";
  if (!useNeural && !voices.length) return;

  if (conversation.transient) spokenReactionSeq = conversation.seq;
  else spokenDialogue = conversation;
  const next = {conversation, line, language};
  activeDialogue = next;
  next.timeout = setTimeout(() => finishDialogue(next, false), 24000);
  if (useNeural) playNeuralDialogue(next);
  else playBrowserDialogue(next, voices);
  if (!conversation.transient && activeDialogue === next) heartbeat();
}

function selectedMusic() {
  return music[musicZone][musicPositions[musicZone]];
}

function syncMusic() {
  const choice = selectedMusic();
  const request = ++musicRequest;
  if (!soundEnabled || document.hidden) {
    cancelAnimationFrame(fadeFrame);
    fadeFrame = 0;
    for (const track of musicTracks) track.pause();
    musicMix = new Map([[choice, 1]]);
    applyVolume();
    return;
  }
  if (!musicMix.has(choice)) choice.volume = 0;
  choice.play().then(() => {
    if (request !== musicRequest) {
      if (!soundEnabled || document.hidden || (choice !== selectedMusic() && !musicMix.has(choice))) {
        choice.pause();
      }
      return;
    }
    if (!audioUnlocked) {
      audioUnlocked = true;
      syncDialogue();
    }
    cancelAnimationFrame(fadeFrame);
    fadeFrame = 0;
    if (musicMix.size === 1 && musicMix.get(choice) === 1) return;
    const start = new Map(musicMix);
    if (!start.has(choice)) start.set(choice, 0);
    const started = performance.now();
    function fade(now) {
      const progress = Math.min(1, Math.max(0, (now - started) / musicFadeMs));
      const eased = progress * progress * (3 - 2 * progress);
      musicMix = new Map([...start].map(([track, gain]) =>
        [track, gain + ((track === choice ? 1 : 0) - gain) * eased]));
      if (progress === 1) {
        for (const track of start.keys()) if (track !== choice) track.pause();
        musicMix = new Map([[choice, 1]]);
      }
      applyVolume();
      fadeFrame = progress < 1 ? requestAnimationFrame(fade) : 0;
    }
    fadeFrame = requestAnimationFrame(fade);
  }).catch(() => {});
}

function rotateMusic(track) {
  if (track.loop || track !== selectedMusic() || !soundEnabled || document.hidden) return;
  const playlist = music[musicZone];
  const position = (musicPositions[musicZone] + 1) % playlist.length;
  const next = playlist[position];
  next.currentTime = 0;
  musicPositions[musicZone] = position;
  syncMusic();
}

for (const track of musicTracks) {
  track.addEventListener("ended", () => rotateMusic(track));
  track.addEventListener("timeupdate", () => {
    if (track.duration > musicFadeMs / 1000 && track.duration - track.currentTime <= musicFadeMs / 1000) {
      rotateMusic(track);
    }
  });
}

function applyVolume() {
  const level = Number(volume.value);
  const talking = activeDialogue?.started;
  for (const sound of Object.values(sounds)) sound.volume = level * (talking ? .46 : .82);
  for (const [track, gain] of musicMix) {
    track.volume = Math.sqrt(gain) * level * (talking ? .48 : 1);
  }
  for (const [name, track] of Object.entries(ambience)) {
    track.volume = Math.sqrt(ambienceMix[name] || 0) * level * .55 * (talking ? .5 : 1) * nightAmbienceDamp;
  }
}
function renderVolume(input) {
  const percent = `${Math.round(Number(input.value) * 100)}%`;
  el(`${input.id}-value`).textContent = percent;
  input.setAttribute("aria-valuetext", percent);
}

function renderSoundIndicator() {
  soundButton.setAttribute("aria-pressed", String(soundEnabled));
  soundButton.title = soundEnabled ? t("Выключить звук") : t("Включить звук");
  menuSoundButton.setAttribute("aria-pressed", String(soundEnabled));
  menuSoundButton.setAttribute("aria-label", soundButton.title);
  menuSoundButton.title = soundButton.title;
  soundButton.toggleAttribute("data-silent", Number(volume.value) === 0 && Number(dialogueVolume.value) === 0);
  el("sound-state").textContent = soundEnabled ? t("Вкл.") : t("Выкл.");
}

for (const input of [volume, dialogueVolume]) {
  const saved = localStorage.getItem(`hero-remote-${input.id}`);
  if (saved !== null && Number.isFinite(Number(saved))) input.value = saved;
  renderVolume(input);
  input.addEventListener("input", () => {
    localStorage.setItem(`hero-remote-${input.id}`, input.value);
    renderVolume(input);
    renderSoundIndicator();
  });
}
renderSoundIndicator();
applyVolume();

function syncAudio() {
  syncMusic();
  if (soundEnabled && !document.hidden) {
    for (const [name, track] of Object.entries(ambience)) {
      if ((ambienceMix[name] || 0) > 0) track.play().catch(() => {});
    }
  } else {
    audioTracks.forEach(track => track.pause());
  }
  syncDialogue();
}

function updateAmbience(location, underground, isNight) {
  const next = underground ? "dungeon"
    : Object.keys(ambienceSpots).find(name => ambienceSpots[name].includes(location)) || null;
  nightAmbienceDamp = next === "forest" && isNight ? .2 : 1;
  if (ambienceZone === next) {
    applyVolume();
    return;
  }
  ambienceZone = next;
  const target = Object.fromEntries(Object.keys(ambience).map(name => [name, name === next ? 1 : 0]));
  cancelAnimationFrame(ambienceFadeFrame);
  ambienceFadeFrame = 0;
  if (next && soundEnabled && !document.hidden) ambience[next].play().catch(() => {});
  if (!soundEnabled || document.hidden) {
    ambienceMix = target;
    applyVolume();
    return;
  }
  const start = ambienceMix;
  const started = performance.now();
  function fade(now) {
    const progress = Math.min(1, Math.max(0, (now - started) / 2200));
    const eased = progress * progress * (3 - 2 * progress);
    ambienceMix = Object.fromEntries(Object.keys(ambience).map(name =>
      [name, start[name] + (target[name] - start[name]) * eased]));
    applyVolume();
    ambienceFadeFrame = progress < 1 ? requestAnimationFrame(fade) : 0;
  }
  ambienceFadeFrame = requestAnimationFrame(fade);
}

function updateMusic(zone, location, underground, isNight) {
  let nextZone = "exploration";
  if (underground) nextZone = "dungeon";
  else if (isNight) nextZone = "night";
  else if (riversideMusicSpots.has(location)) nextZone = "riverside";
  else if (zone === "town" || zone === "guild") nextZone = "town";
  if (musicZone === nextZone) return;
  musicZone = nextZone;
  if (nextZone === "dungeon" && (musicMix.get(music.dungeon[0]) || 0) < .015) {
    music.dungeon[0].currentTime = 0;
  }
  syncMusic();
}

function toggleSound() {
  soundEnabled = !soundEnabled;
  localStorage.setItem("hero-remote-sound", String(soundEnabled));
  renderSoundIndicator();
  syncAudio();
}

function resumeDialogueAudio() {
  if (!neuralSpeech || !DialogueAudioContext || dialogueContext?.state === "running") return;
  if (!dialogueContext) {
    dialogueContext = new DialogueAudioContext();
    dialogueGain = dialogueContext.createGain();
    dialogueGain.connect(dialogueContext.destination);
    dialogueGain.gain.value = Number(dialogueVolume.value);
  }
  dialogueContext.resume().then(syncDialogue).catch(() => {});
}

function unlockAudio(event) {
  if (!event.isTrusted || !soundEnabled) return;
  resumeDialogueAudio();
  if (!audioUnlocked) {
    audioUnlocked = true;
    syncAudio();
  }
}

soundButton.addEventListener("click", toggleSound);
menuSoundButton.addEventListener("click", toggleSound);
document.addEventListener("click", unlockAudio);
document.addEventListener("keydown", unlockAudio);
volume.addEventListener("input", applyVolume);
dialogueVolume.addEventListener("input", () => {
  if (dialogueGain) dialogueGain.gain.value = Number(dialogueVolume.value);
  syncDialogue();
});
const savedMotion = localStorage.getItem("hero-remote-less-motion");
lessMotion.checked = savedMotion === null
  ? navigator.maxTouchPoints > 0 || matchMedia("(prefers-reduced-motion: reduce), (max-width: 700px), (pointer: coarse)").matches
  : savedMotion === "true";
window.heroRemoteLightGraphics = lessMotion.checked;
lessMotion.addEventListener("change", () => {
  localStorage.setItem("hero-remote-less-motion", String(lessMotion.checked));
  window.heroRemoteLightGraphics = lessMotion.checked;
  el("scene").contentWindow?.postMessage("hero-remote-resize", location.origin);
  if (state) {
    updateSceneSnapshot(state);
    renderPossession(state);
  }
  syncSheetPreviews();
});
combatBlood.checked = localStorage.getItem("hero-remote-combat-blood") !== "false";
combatBlood.addEventListener("change", () => {
  localStorage.setItem("hero-remote-combat-blood", String(combatBlood.checked));
  if (state) updateSceneSnapshot(state);
});
speech?.addEventListener("voiceschanged", syncDialogue);
window.addEventListener("pagehide", stopDialogue);
document.addEventListener("visibilitychange", syncAudio);

const actionCues = {
  travel_started: "steps", chest_examined: "scroll", chest_opened: "chest", hidden_stash: "coins", equipped: "equip",
  gear_repaired: "forge", gear_replaced: "equip", potion_used: "potion", tonic_used: "potion",
  first_aid: "potion", prayer: "prayer",
  trade: "coins", smith_trade: "coins", adventurer_trade: "coins", tavern_drink: "potion",
};
const eventCues = {
  encounter_started: "encounter", victory: "victory", defeat: "defeat", recovered: "potion",
  hospital_treatment: "potion",
  quest_available: "scroll", quest_accepted: "quest", quest_objective: "quest", quest_reward: "reward",
  local_quest_clue: "scroll", local_quest_accepted: "quest", local_quest_evidence: "scroll", local_quest_objective: "quest",
  local_quest_reward: "reward", local_cache_found: "chest",
  guild_training: "quest", guild_rank: "reward", class_decision: "quest", party_formed: "quest",
  delve_started: "portal", mimic_revealed: "break", gear_broken: "break", auction_sold: "coins", loot: "loot",
};
const divineCues = {
  heal: "heal", lightning: "lightning", gold_gain: "coins", gold_loss: "curse", mend_gear: "bless",
  wear_gear: "curse", supply_potion: "bless", lost_potion: "curse", gift_gear: "rare_loot",
  boon_xp: "bless", ward: "bless", frailty: "curse", foe_exposed: "bless", foe_barrier: "curse", headwind: "wind",
};

function playSound(name) {
  if (!soundEnabled || document.hidden || !name || (!gameEffects && !originalSounds.includes(name))) return;
  const sound = sounds[name];
  if (!sound) return;
  sound.currentTime = 0;
  sound.play().catch(() => {});
}

function playEventAudio(before, after) {
  if (!soundEnabled || document.hidden || !before) return;
  let action, important, divine;
  for (const event of after.events || []) {
    if (event.seq <= before.event_seq || event.details.quiet_gear) continue;
    if (event.kind === "sign") {
      divine = divineCues[event.details.effect] ??
        (event.details.kind_of_sign === "positive" ? "bless" : "curse");
    } else if (event.kind === "status_applied") {
      divine = event.details.slot === "boss" ? "curse" : "bless";
    } else if (event.kind === "loot" && ["blue", "purple", "gold"].includes(event.details.rarity)) {
      important = "rare_loot";
    } else if (eventCues[event.kind]) {
      important = eventCues[event.kind];
    } else if (event.kind === "round_resolved" && el("scene").hidden && Object.keys(event.details.damage).length) {
      action = "hit";
    } else if (actionCues[event.kind]) {
      action = actionCues[event.kind];
    }
  }
  const cue = gameEffects ? important || action : action;
  if (divine && (gameEffects || originalSounds.includes(divine))) {
    playSound(divine);
    if (cue && cue !== divine) setTimeout(() => playSound(cue), 130);
  } else {
    playSound(cue);
  }
}

async function api(path, data, keepalive = false) {
  const opts = data === undefined ? {} : {
    method: "POST", headers: {"Content-Type":"application/json"},
    body: JSON.stringify(data), keepalive
  };
  const result = await fetch(path, opts);
  if (!result.ok) {
    const body = await result.json().catch(() => ({}));
    throw Object.assign(new Error(typeof body.detail === "string" ? t(body.detail) : t("Ошибка соединения")), {status: result.status});
  }
  return result.json();
}

const experienceFormat = new Intl.NumberFormat(gameLocale);
const largeExperience = new Intl.NumberFormat(gameLocale, {notation: "scientific", maximumFractionDigits: 2});

const messages = {
  recovered: t("Герой пришёл в себя."),
  action_blocked: t("Герой пересмотрел тактику после встречи с действительностью."),
  route_blocked: t("Карта сулила проход. Местность подала возражение."),
};
const itemNames = {
  junk: t("Добыча"), potion: t("Зелье"), rolling_pin: t("Скалка"), fine_rolling_pin: t("Улучшенная скалка"),
  pot_lid: t("Крышка-щит"), starter_outfit: t("Одежда"), fine_outfit: t("Улучшенная одежда"),
  ironbound_rolling_pin: t("Окованная скалка"), guard_outfit: t("Доспех дозорного"),
};
const itemIcons = {
  potion: "potion", junk: "junk", rolling_pin: "rolling-pin", fine_rolling_pin: "rolling-pin",
  pot_lid: "shield", starter_outfit: "armor", fine_outfit: "armor",
  ironbound_rolling_pin: "rolling-pin", guard_outfit: "armor",
};
const qualityNames = {
  gray: t("Хлам"), white: t("Обычное"), green: t("Необычное"),
  blue: t("Редкое"), purple: t("Эпическое"), gold: t("Легендарное"),
};
const skillLabels = {attack: t("Атака"), strike: t("Удар"), magic: t("Магия"), defend: t("Защита"), healing: t("Лечение")};
const gearIcons = {
  axe: "axe", double_axe: "axe", halberd: "axe", hammer: "axe", mace: "axe",
  bow: "bow", crossbow: "bow", sling: "bow",
  staff: "staff", wand: "staff", focus: "spark", tome: "book", lantern: "lantern",
  kettle: "kettle",
};
function itemStats(item) {
  const stats = [];
  if (item.level) stats.push([t("Уровень"), item.level]);
  if (item.damage) stats.push([t("Урон"), item.damage]);
  if (item.armor) stats.push([t("Броня"), item.armor]);
  for (const [skill, value] of Object.entries(item.bonuses || {})) {
    stats.push([skillLabels[skill] || skill, value > 0 ? `+${value}` : value]);
  }
  if (item.set) stats.push([item.set.name, `${item.set.count}/${item.set.total}`]);
  if (item.ammunition) stats.push([t("Боезапас"), `${item.ammunition.name} ×${item.ammunition.quantity}`]);
  return stats;
}

const equipmentPreview = el("equipment-preview");
const equipmentPortrait = el("equipment-portrait");
const equipmentModel = el("equipment-model");
const equipmentDrag = el("equipment-drag");
const equipmentLoading = el("equipment-loading");
const equipmentSlots = {
  main_hand: [t("Оружие"), "sword"], off_hand: [t("Вторая рука"), "shield"],
  outfit: [t("Одежда и броня"), "armor"], accessory: [t("Аксессуар"), "gem"],
  head: [t("Голова"), "helmet"], back: [t("Спина"), "cape"],
};
let equipmentLook;
let equipmentAngle = -0.30;
let wornListKey = "";
let equipmentTimer;

function sheetIcon(name) {
  const namespace = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(namespace, "svg");
  const use = document.createElementNS(namespace, "use");
  svg.setAttribute("aria-hidden", "true");
  use.setAttribute("href", assetUrl("/art/sheet-icons.svg") + "#" + name);
  svg.append(use);
  return svg;
}

function assetUrl(path) {
  return `${path}?v=${version}`;
}

function itemPicture(icon, art, directory = "items") {
  if (!art) return sheetIcon(icon);
  return artwork(icon, assetUrl(`/art/${directory}/${art}.webp`));
}

function artwork(icon, url) {
  const picture = document.createElement("span");
  picture.className = "asset-picture";
  const fallback = sheetIcon(icon);
  const image = document.createElement("img");
  image.alt = "";
  picture.append(fallback, image);
  setDecodedImage(image, url, fallback);
  return picture;
}

function setDecodedImage(image, source, placeholder) {
  const key = source || "";
  if (image.dataset.imageSource === key) return;
  image.dataset.imageSource = key;
  image.hidden = true;
  placeholder?.removeAttribute("hidden");
  if (!source) {
    image.removeAttribute("src");
    return;
  }
  image.src = source;
  image.decode().then(() => {
    if (image.dataset.imageSource !== key) return;
    image.hidden = false;
    placeholder?.setAttribute("hidden", "");
  }, () => {});
}

function sheetPictogram(icon, art, artDirectory, quantity) {
  const tile = document.createElement("span");
  tile.className = "sheet-pictogram";
  tile.append(itemPicture(icon, art, artDirectory));
  if (quantity > 1) {
    const count = document.createElement("span");
    count.className = "sheet-quantity";
    count.textContent = `×${quantity}`;
    tile.append(count);
  }
  return tile;
}

function sheetRow(icon, name, {label, detail, rarity, art, artDirectory, quantity} = {}) {
  const row = document.createElement("li");
  row.className = "sheet-row";
  if (rarity) row.dataset.itemRarity = rarity;
  const copy = document.createElement("div");
  if (label) {
    const caption = document.createElement("span");
    caption.className = "sheet-label";
    caption.textContent = label;
    copy.append(caption);
  }
  const title = document.createElement("strong");
  title.className = "sheet-row-title";
  title.textContent = t(name);
  copy.append(title);
  if (detail) {
    const description = document.createElement("p");
    description.className = "sheet-note";
    description.textContent = detail;
    copy.append(description);
  }
  row.append(sheetPictogram(icon, art, artDirectory, quantity), copy);
  return row;
}

function itemIcon(item, details) {
  if (tonicArt.has(item)) return "potion";
  return gearIcons[details.shape || details.visual?.shape] || itemIcons[item] || equipmentSlots[details.slot]?.[1] || "junk";
}

const paintedIcons = new Set(["rolling-pin", "shield", "armor", "gem", "potion", "junk", "sword", "bow",
  "staff", "axe", "book", "lantern"]);
const shapeArt = {
  crossbow: "crossbow", hammer: "hammer", war_hammer: "hammer", mace: "hammer", great_axe: "axe",
  leather: "tunic", robe: "tunic", apron: "tunic", boot: "boots", barrel_lid: "pot-lid",
  medallion: "pendant", amulet: "pendant", relic: "pendant",
};
const wearableArt = new Set(["vessel_helm", "bowl_helm", "soft_hood", "tall_hood", "brim_hat", "crown_helm",
  "cloth_cloak", "banner_cloak", "pack_cloak", "wing_cloak"]);
const tonicArt = new Set(["yarrow_extract", "bark_skin", "ember_tonic", "trail_draught", "clear_head"]);
function itemArt(item, details, icon) {
  if (details.thumbnail) return details.thumbnail;
  const recipe = typeof item === "string" && item.match(/^([a-z0-9_]+)\.([a-z0-9_]+)\.[a-z0-9_]+\.[1-5]$/);
  if (recipe) return `recipes/${recipe[1]}-${recipe[2]}`;
  if (tonicArt.has(item)) return item.replaceAll("_", "-");
  if (item === "pot_lid") return "pot-lid";
  if (item === "fine_rolling_pin") return "fine-rolling-pin";
  if (item === "ironbound_rolling_pin") return "ironbound-rolling-pin";
  if (["starter_outfit", "fine_outfit"].includes(item)) return "tunic";
  const model = details.model || details.visual?.model;
  if (wearableArt.has(model)) return model.replaceAll("_", "-");
  return shapeArt[details.shape || details.visual?.shape] || (paintedIcons.has(icon) ? icon : "");
}

function foundItemDetails(item, label) {
  const icon = itemIcon(item.item, item);
  return {icon, name: item.name, label, stats: itemStats(item), rarity: item.rarity, recipe: item,
    art: itemArt(item.item, item, icon)};
}

function itemCardSection(label, content) {
  const section = document.createElement("section");
  const heading = document.createElement("h4");
  heading.textContent = label;
  section.append(heading, ...content);
  return section;
}

function propertyText({text, text_en}) {
  return gameLanguage === "en" && text_en ? text_en : t(text);
}

function renderItemCard(card, entry, titleId) {
  const {icon, art, name, label, rarity, quantity, stats = [], notes = [], recipe, status} = entry;
  if (rarity) card.dataset.itemRarity = rarity;
  else delete card.dataset.itemRarity;
  const identity = document.createElement("div");
  const title = document.createElement("h3");
  if (titleId) title.id = titleId;
  title.className = "item-card-title";
  title.textContent = t(name);
  const meta = document.createElement("p");
  meta.className = "item-card-meta";
  meta.textContent = [t(label), qualityNames[rarity], t(recipe?.origin_name)].filter(Boolean).join(" · ");
  identity.append(title);
  if (meta.textContent) identity.prepend(meta);
  card.querySelector(".item-card-identity").replaceChildren(sheetPictogram(icon, art, undefined, quantity), identity);

  const body = card.querySelector(".item-card-body");
  const sections = [];
  if (stats.length) {
    const metrics = document.createElement("dl");
    metrics.className = "item-card-metrics";
    metrics.append(...stats.map(([key, value]) => {
      const metric = document.createElement("div");
      const term = document.createElement("dt");
      term.textContent = key;
      const amount = document.createElement("dd");
      amount.textContent = value;
      metric.append(term, amount);
      return metric;
    }));
    sections.push(itemCardSection(t("Характеристики"), [metrics]));
  }
  const lines = [...notes.map(text => ({text})), ...(recipe?.special_properties || [])];
  const properties = lines.map(property => {
    const paragraph = document.createElement("p");
    paragraph.textContent = propertyText(property);
    if (property.rare) {
      const label = document.createElement("strong");
      label.className = "item-property-rare";
      label.textContent = t("Редкое свойство");
      paragraph.prepend(label, " · ");
    }
    if (property.active === true) paragraph.classList.add("item-property-active");
    if (property.active === false) {
      paragraph.classList.add("item-property-inactive");
      const status = document.createElement("span");
      status.className = "visually-hidden";
      status.textContent = t(" (условие не выполнено)");
      paragraph.append(status);
    }
    return paragraph;
  });
  if (status) {
    const warning = document.createElement("p");
    warning.className = "sheet-restriction";
    warning.textContent = status;
    properties.push(warning);
  }
  if (properties.length) sections.push(itemCardSection(t("Свойства"), properties));
  if (recipe?.set) {
    const kit = recipe.set;
    const skill = skillLabels[kit.skill] || t("Отвлечение");
    const signature = {
      incoming: t`Входящий урон −${kit.power}`, magic: t`Магия +${kit.power}`,
      regen: t`Восстановление ${kit.power} % здоровья в минуту`,
      flee: t`Шанс побега +${kit.power} п. п.`, beast: t`Находчивость +10 и урон зверям +${kit.power}`,
    };
    const levels = document.createElement("ul");
    for (const [count, description] of [[2, `${skill} +1`], [4, t`${skill} ещё +1 и броня +1`],
      [6, signature[kit.effect]]]) {
      const step = document.createElement("li");
      step.textContent = `${count}/${kit.total} · ${description}`;
      if (kit.count >= count) step.classList.add("is-active");
      levels.append(step);
    }
    sections.push(itemCardSection(`${kit.name} · ${kit.count}/${kit.total}`, [levels]));
  }

  const marks = (recipe?.scars || []).filter(scar => scar.name);
  if (marks.length) {
    const traces = document.createElement("ul");
    traces.className = "item-card-traces";
    traces.append(...marks.map(scar => {
      const trace = document.createElement("li");
      trace.textContent = titleId && scar.note ? `${t(scar.name)} — ${t(scar.note)}` : t(scar.name);
      if (scar.note) trace.title = scar.note;
      return trace;
    }));
    sections.push(itemCardSection(t("Следы"), [traces]));
  }
  if (recipe?.caption) {
    const legend = document.createElement("blockquote");
    legend.className = "item-card-legend";
    legend.textContent = recipe.caption;
    sections.push(itemCardSection(t("Легенда"), [legend]));
  }
  body.replaceChildren(...sections);
  body.hidden = !sections.length;
}

const discoveryDomains = {kitchen: t("Кухня"), household: t("Дом"), port: t("Пристань"), office: t("Канцелярия"),
  farm: t("Поле"), quarry: t("Каменоломня"), war: t("Военное дело")};
let discoverySignature;
let selectedDiscovery;

function selectDiscovery(item) {
  selectedDiscovery = item.silhouette;
  for (const button of el("discovery-domains").querySelectorAll("button[data-discovery]")) {
    button.setAttribute("aria-pressed", String(button.dataset.discovery === selectedDiscovery));
  }
  el("discovery-detail").hidden = false;
  el("discovery-empty").hidden = true;
  renderItemCard(el("discovery-item"), foundItemDetails(item));
  el("discovery-detail").parentElement.scrollTop = 0;
}

function renderDiscoveries(snapshot) {
  const catalog = snapshot.item_journal_catalog || [];
  const records = snapshot.item_journal || [];
  const total = snapshot.item_journal_total ?? catalog.length;
  el("discovery-count").textContent = `${records.length} / ${total}`;
  el("discovery-count").setAttribute("aria-label", t`Найдено ${records.length} из ${total} силуэтов`);
  const signature = JSON.stringify([catalog.length, records]);
  if (signature === discoverySignature) return;
  discoverySignature = signature;
  const domains = el("discovery-domains");
  const focusedDiscovery = domains.contains(document.activeElement) ? document.activeElement.dataset.discovery : "";
  const known = new Map(records.map(item => [item.silhouette, item]));
  const sections = new Map();
  for (const entry of catalog) {
    if (!sections.has(entry.domain)) {
      const section = document.createElement("section");
      const title = document.createElement("h3");
      title.textContent = discoveryDomains[entry.domain] || t("Снаряжение");
      const grid = document.createElement("div");
      grid.className = "discovery-grid";
      section.append(title, grid);
      sections.set(entry.domain, section);
    }
    const item = known.get(entry.silhouette);
    const slot = document.createElement(item ? "button" : "span");
    slot.className = "discovery-slot";
    const icon = itemIcon(entry.item, entry);
    const art = item && itemArt(item.item, {...entry, ...item}, icon);
    slot.append(itemPicture(icon, art));
    if (art) slot.style.setProperty("--discovery-image", `url("${assetUrl(`/art/items/${art}.webp`)}")`);
    if (item) {
      slot.type = "button";
      slot.dataset.discovery = entry.silhouette;
      slot.dataset.itemRarity = item.rarity || "";
      enableItemTooltip(slot, foundItemDetails(item));
      slot.setAttribute("aria-label", [item.name, qualityNames[item.rarity]].filter(Boolean).join(" · "));
      slot.setAttribute("aria-pressed", "false");
      slot.setAttribute("aria-controls", "discovery-detail");
      slot.addEventListener("click", () => selectDiscovery({...entry, ...item}));
    } else {
      slot.dataset.unknown = "";
      slot.setAttribute("aria-label", t("Силуэт ещё не найден"));
    }
    sections.get(entry.domain).lastElementChild.append(slot);
  }
  const scroll = domains.parentElement.scrollTop;
  domains.replaceChildren(...sections.values());
  domains.parentElement.scrollTop = scroll;
  const next = known.get(selectedDiscovery) || records.at(-1);
  if (next) selectDiscovery({...catalog.find(entry => entry.silhouette === next.silhouette), ...next});
  else {
    el("discovery-detail").hidden = true;
    el("discovery-empty").hidden = false;
  }
  if (focusedDiscovery) {
    [...domains.querySelectorAll("button")].find(button => button.dataset.discovery === focusedDiscovery)
      ?.focus({preventScroll: true});
  }
}

let showcaseSequence = 0;
let showcaseTimer;
const showcase = el("loot-showcase");
el("loot-showcase-close").addEventListener("click", () => { showcase.hidden = true; });
function renderShowcase(snapshot, firstSnapshot) {
  const event = [...(snapshot.events || [])].reverse().find(event =>
    event.kind === "loot" && event.details?.showcase && event.details.card);
  if (!event || event.seq <= showcaseSequence) return;
  showcaseSequence = event.seq;
  if (firstSnapshot && snapshot.tick - event.tick > 5 * TICKS_PER_SECOND) return;
  renderItemCard(showcase, foundItemDetails(event.details.card, t("Находка")));
  showcase.hidden = false;
  el("loot-showcase-item").scrollTop = 0;
  clearTimeout(showcaseTimer);
  showcaseTimer = setTimeout(() => { showcase.hidden = true; }, 5000);
}

const targetPortraits = new Map();
const targetRanks = {
  elite: [t("Элита"), "rank-elite"], rare: [t("Редкий противник"), "gem"],
  epic: [t("Эпический противник"), "spark"], legendary: [t("Легендарный противник"), "sun"],
  boss: [t("Босс"), "rank-boss"],
};

function renderTargetRank(target, rank) {
  if (target.dataset.rank === rank) return;
  target.dataset.rank = rank;
  const badge = el("target-rank");
  const marker = targetRanks[rank];
  badge.hidden = !marker;
  if (!marker) return;
  const [label, icon] = marker;
  badge.title = label;
  badge.setAttribute("aria-label", label);
  badge.replaceChildren(sheetIcon(icon));
}

function renderTargetPortrait(kind) {
  const avatar = el("target-portrait");
  setDecodedImage(avatar.querySelector("img"), targetPortraits.get(kind), avatar.querySelector("span"));
  worldTarget = kind;
  syncTargetPreview();
}

const itemInspection = el("item-inspection");
const itemTooltip = el("item-tooltip");
let inspectedSlot;
let tooltipItem;

function hideItemTooltip(trigger = tooltipItem) {
  if (!tooltipItem || tooltipItem !== trigger) return;
  trigger.removeAttribute("aria-describedby");
  itemTooltip.hidePopover();
  tooltipItem = null;
}

function enableItemTooltip(trigger, item) {
  const show = () => {
    hideItemTooltip();
    const title = document.createElement("strong");
    title.textContent = t(item.name);
    const summary = document.createElement("p");
    summary.textContent = item.stats?.length ? item.stats.map(pair => pair.join(" ")).join(" · ")
      : item.notes?.[0] || item.label;
    itemTooltip.replaceChildren(title, ...(summary.textContent ? [summary] : []));
    itemTooltip.showPopover();
    tooltipItem = trigger;
    trigger.setAttribute("aria-describedby", itemTooltip.id);
    const anchor = trigger.getBoundingClientRect();
    const {offsetWidth: width, offsetHeight: height} = itemTooltip;
    const left = Math.max(8, Math.min(anchor.left, document.documentElement.clientWidth - width - 8));
    const top = anchor.bottom + height + 14 <= window.innerHeight
      ? anchor.bottom + 6 : Math.max(8, anchor.top - height - 6);
    itemTooltip.style.left = `${left}px`;
    itemTooltip.style.top = `${top}px`;
  };
  trigger.addEventListener("pointerenter", event => { if (event.pointerType !== "touch") show(); });
  trigger.addEventListener("pointerleave", () => {
    if (!trigger.matches(":focus-visible")) hideItemTooltip(trigger);
  });
  trigger.addEventListener("focus", show);
  trigger.addEventListener("blur", () => hideItemTooltip(trigger));
  trigger.addEventListener("click", () => hideItemTooltip(trigger));
}

function showItemDetails(entry) {
  renderItemCard(itemInspection, entry, "inspected-item-name");
}

function focusItemSlot(list, key) {
  const buttons = [...list.querySelectorAll("button[data-slot]")];
  const fallback = el(list.closest("[role=tabpanel]").getAttribute("aria-labelledby"));
  (buttons.find(button => button.dataset.slot === key) || buttons[0] || fallback).focus({preventScroll: true});
}

itemInspection.addEventListener("close", () => {
  if (inspectedSlot) focusItemSlot(inspectedSlot.list, inspectedSlot.key);
  inspectedSlot = null;
});

function renderItemSlots(list, entries) {
  if (tooltipItem && list.contains(tooltipItem)) hideItemTooltip();
  const focusedSlot = list.contains(document.activeElement) ? document.activeElement.dataset.slot : null;
  list.replaceChildren(...entries.map(entry => {
    const slot = document.createElement("li");
    if (entry.rarity) slot.dataset.itemRarity = entry.rarity;
    if (!entry.key) slot.dataset.empty = "";
    const tile = document.createElement(entry.key ? "button" : "span");
    tile.className = "item-tile";
    if (entry.key) {
      tile.type = "button";
      tile.dataset.slot = entry.key;
      tile.setAttribute("aria-haspopup", "dialog");
      tile.setAttribute("aria-controls", itemInspection.id);
      enableItemTooltip(tile, entry);
      tile.addEventListener("click", () => {
        inspectedSlot = {list, key: entry.key};
        showItemDetails(entry);
        itemInspection.showModal();
        el("inspected-item").scrollTop = 0;
      });
    }
    const picture = document.createElement("span");
    picture.className = "item-tile-picture";
    if (entry.cooldown) picture.dataset.cooldown = entry.cooldown;
    if (entry.icon) picture.append(itemPicture(entry.icon, entry.art));
    if (entry.quantity > 1) {
      const quantity = document.createElement("span");
      quantity.className = "sheet-quantity";
      quantity.textContent = `×${entry.quantity}`;
      picture.append(quantity);
    }
    if (entry.status) {
      const warning = document.createElement("span");
      warning.className = "item-tile-status";
      warning.title = entry.status;
      const accessibleStatus = document.createElement("span");
      accessibleStatus.className = "visually-hidden";
      accessibleStatus.textContent = entry.status;
      warning.append(sheetIcon("alert"), accessibleStatus);
      picture.append(warning);
    }
    const copy = document.createElement("span");
    copy.className = "item-tile-copy";
    if (entry.summaryLabel) {
      const label = document.createElement("span");
      label.className = "sheet-label";
      label.textContent = entry.summaryLabel;
      copy.append(label);
    }
    if (entry.name) {
      const title = document.createElement("span");
      title.className = "item-tile-name";
      title.textContent = t(entry.shortName || entry.name);
      copy.append(title);
    }
    tile.append(picture, copy);
    slot.append(tile);
    return slot;
  }));
  if (focusedSlot) focusItemSlot(list, focusedSlot);
  if (inspectedSlot?.list === list && itemInspection.open) {
    const entry = entries.find(item => item.key === inspectedSlot.key);
    if (entry) showItemDetails(entry);
    else itemInspection.close();
  }
}

function renderEquipment(snapshot) {
  const equipment = snapshot.equipment || {};
  const details = snapshot.equipment_details || {};
  const visuals = Object.fromEntries(Object.entries(details).filter(([, item]) => item.visual)
    .map(([slot, item]) => [slot, {visual: item.visual, rarity: item.rarity, set: item.set}]));
  equipmentLook = {gender: snapshot.gender, appearance: snapshot.appearance, equipment, details: visuals,
    level: snapshot.hero.level};
  const listKey = JSON.stringify([equipmentLook, snapshot.durability, snapshot.equipment_rarity, details]);
  if (wornListKey !== listKey) {
    wornListKey = listKey;
    renderHeroPortrait(equipmentPortrait, snapshot);
    const entry = slot => {
      const [label, icon] = equipmentSlots[slot];
      const item = equipment[slot];
      const position = {label, summaryLabel: label, icon};
      if (slot === "off_hand" && details.main_hand?.visual?.two_handed && details.main_hand.usable !== false) {
        const stowed = item && (details[slot]?.name || itemNames[item] || item);
        return {...position, key: slot, name: t("Занята"), notes: [t("Двуручное оружие"), stowed && t`Убрано: ${stowed}`]
          .filter(Boolean)};
      }
      if (!item) return {...position, name: t("Свободно")};
      const description = details[slot] || {slot};
      const condition = snapshot.durability?.[slot];
      const rarity = snapshot.equipment_rarity?.[slot] || description.rarity;
      const ammo = description.ammunition;
      const status = ammo?.quantity === 0 ? t("Оружие разряжено") : "";
      const stats = itemStats(description);
      if (condition) stats.push([t("Прочность"), `${condition.current}/${condition.max}`]);
      const glyph = itemIcon(item, description);
      return {...position, key: slot, icon: glyph, name: description.name || itemNames[item] || item,
        shortName: itemNames[item], art: itemArt(item, description, glyph), stats, rarity, status, recipe: description};
    };
    renderItemSlots(el("worn-left"), ["head", "main_hand", "outfit"].map(entry));
    renderItemSlots(el("worn-right"), ["accessory", "off_hand", "back"].map(entry));
  }
  syncEquipmentPreview();
}

function syncEquipmentPreview() {
  const visible = equipmentLook && creatorViewUrl && !document.hidden &&
    heroSheet.open && !el("sheet-gear").hidden;
  window.heroRemoteEquipment = visible ?
    JSON.stringify({...equipmentLook, angle: equipmentAngle, still: reducedMotion.matches || lessMotion.checked,
      less_motion: lessMotion.checked}) : "";
  if (!visible) return;
  if (equipmentModel.hasAttribute("src")) return;
  equipmentModel.hidden = false;
  equipmentLoading.hidden = false;
  equipmentModel.src = `${creatorViewUrl}profile/`;
  equipmentTimer = setTimeout(() => {
    equipmentLoading.textContent = t("Не удалось загрузить модель.");
  }, 90000);
}

const rarities = {
  epic: {mark: "✦", label: t("Эпическое"), color: "#69408d"},
  legendary: {mark: "✹", label: t("Легендарное"), color: "#884708"},
};

const questBook = el("quest-book");
const questIndex = el("quest-index");
const questGroups = el("quest-groups");
const questPage = el("quest-page");
const questStatuses = {
  available: t("Доступно"), accepted: t("В работе"), objective_complete: t("Готово к сдаче"), rewarded: t("Сдано"),
};
let questListKey;
let selectedQuestId;
let questMapTarget;
let selectedQuestArt;

function questArt(quest) {
  if (quest.template?.startsWith("fortress_")) return "keep";
  if (quest.source || quest.template === "forest" || quest.template === "quarry") return "road";
  if (quest.destination_id && quest.destination_id !== "field") return "archive";
  return "guild";
}

function showQuestMap(point) {
  questMapTarget = point.id;
  const label = el("quest-map-mark");
  label.textContent = t(point.label);
  label.hidden = false;
  questBook.close();
  el("minimap").closest("details").open = true;
  drawMinimap();
  el("minimap").focus();
}

el("minimap").closest("details").addEventListener("toggle", event => {
  if (event.target.open || !questMapTarget) return;
  questMapTarget = null;
  el("quest-map-mark").hidden = true;
  if (state) drawMinimap();
});

function questTitle(quest) {
  return quest.level ? `[${quest.level}] ${t(quest.title)}` : t(quest.title);
}

function selectQuest(quest) {
  selectedQuestId = quest.quest_id;
  for (const button of questGroups.querySelectorAll("button")) {
    button.setAttribute("aria-pressed", String(button.dataset.questId === String(selectedQuestId)));
  }
  el("quest-page-title").textContent = questTitle(quest);
  const illustration = questArt(quest);
  if (illustration !== selectedQuestArt) {
    selectedQuestArt = illustration;
    el("quest-page-art").replaceChildren(artwork("scroll", assetUrl(`/art/quests/${illustration}.webp`)));
  }
  el("quest-page-status").textContent = [questStatuses[quest.status], rarities[quest.rarity]?.label]
    .filter(Boolean).join(" · ");
  questPage.dataset.status = quest.status;
  el("quest-page-brief").hidden = !quest.description;
  el("quest-page-description").textContent = t(quest.description) || "";
  el("quest-page-objective").textContent = t(quest.objective) || "";
  const group = el("quest-page-group");
  group.hidden = !quest.group_required;
  group.textContent = quest.targets
    ? t`Требуется группа. Побеждено противников ${quest.defeated}/${quest.targets}.`
    : t("Для выполнения нужна группа.");

  const source = {board: t("Доска ратуши"), encounter: t("Личная просьба"), discovery: t("Находка в пути")};
  const locations = [
    [t("Источник"), source[quest.source]],
    [t("Квестодатель"), quest.giver],
    [t("Куда идти"), quest.status !== "objective_complete" && quest.destination, quest.destination_id],
    [t("Куда сдавать"), quest.turn_in, quest.turn_in_id],
    [t("Что выяснилось"), quest.evidence?.map(t).join(" ")],
  ];
  el("quest-page-locations").replaceChildren(...locations.flatMap(([label, value, pointId]) => {
    if (!value) return [];
    const term = document.createElement("dt");
    const detail = document.createElement("dd");
    term.textContent = label;
    const nodes = state?.known_map?.nodes || [];
    const point = nodes.find(node => node.id === pointId);
    if (point) {
      const link = document.createElement("a");
      link.href = "#minimap";
      link.textContent = t(value);
      link.title = t("Показать на карте");
      link.addEventListener("click", event => { event.preventDefault(); showQuestMap(point); });
      detail.append(link);
    } else {
      detail.textContent = t(value);
      if (pointId && questArt(quest) === "archive") {
        const entrance = nodes.find(node => node.id === "dungeon_entry");
        if (entrance) {
          const link = document.createElement("a");
          link.href = "#minimap";
          link.className = "quest-map-entrance";
          link.textContent = t("Вход на карте");
          link.addEventListener("click", event => { event.preventDefault(); showQuestMap(entrance); });
          detail.append(link);
        }
      }
    }
    return [term, detail];
  }));

  const rewards = [
    quest.xp > 0 && ["spark", t`+${quest.xp} опыта`],
    quest.gold > 0 && ["coin", t`+${quest.gold} золота`],
    quest.reward_item && ["key", t(quest.reward_item)],
  ].filter(Boolean);
  el("quest-page-rewards").hidden = quest.status === "rewarded" || !rewards.length;
  el("quest-rewards").replaceChildren(...rewards.map(([icon, text]) => {
    const item = document.createElement("li");
    item.append(sheetIcon(icon), text);
    return item;
  }));
  questPage.hidden = false;
}

function renderQuests(quests) {
  const key = JSON.stringify(quests);
  if (questListKey === key) return;
  questListKey = key;
  const active = quests.filter(quest => ["accepted", "objective_complete"].includes(quest.status));
  const available = quests.filter(quest => quest.status === "available");
  const completed = quests.filter(quest => quest.status === "rewarded");
  const focusedId = questGroups.contains(document.activeElement) ? document.activeElement.dataset.questId : null;
  const scroll = questIndex.scrollTop;
  questGroups.replaceChildren(...[[t("Активные"), active], [t("Доступные"), available], [t("Сданные"), completed]]
    .flatMap(([label, entries]) => {
      if (!entries.length) return [];
      const group = document.createElement("section");
      const heading = document.createElement("h3");
      heading.textContent = label;
      const list = document.createElement("ul");
      for (const quest of entries) {
        const row = document.createElement("li");
        const button = document.createElement("button");
        button.type = "button";
        button.dataset.questId = quest.quest_id;
        button.dataset.status = quest.status;
        const illustration = artwork("scroll", assetUrl(`/art/quests/thumbs/${questArt(quest)}.webp`));
        const name = document.createElement("span");
        name.className = "quest-index-label";
        name.textContent = questTitle(quest);
        button.append(illustration, name);
        if (quest.status === "objective_complete") {
          const mark = document.createElement("span");
          mark.className = "quest-index-complete";
          mark.textContent = "✓";
          mark.setAttribute("aria-label", questStatuses[quest.status]);
          button.append(mark);
        }
        button.addEventListener("click", () => {
          selectQuest(quest);
          questPage.scrollTop = 0;
        });
        row.append(button);
        list.append(row);
      }
      group.append(heading, list);
      return [group];
    }));
  const current = quests.find(quest => quest.quest_id === selectedQuestId) || active[0] || available[0] || completed[0];
  el("no-quests").hidden = Boolean(current);
  questPage.hidden = !current;
  if (current) selectQuest(current);
  const buttons = [...questGroups.querySelectorAll("button")];
  if (focusedId) (buttons.find(button => button.dataset.questId === focusedId) ||
    buttons.find(button => button.getAttribute("aria-pressed") === "true"))?.focus({preventScroll: true});
  questIndex.scrollTop = scroll;

  const tracked = active.length ? [
    ...active.filter(quest => quest.status === "objective_complete"),
    ...active.filter(quest => quest.status === "accepted"),
  ].slice(0, 9) : available.slice(0, 3);
  el("quest-tracker").hidden = false;
  el("quest-tracker-empty").hidden = tracked.length > 0;
  const tracker = el("tracked-quests");
  tracker.hidden = tracked.length === 0;
  tracker.replaceChildren(...tracked.map(quest => {
    const row = document.createElement("li");
    row.dataset.status = quest.status;
    row.dataset.rarity = quest.rarity || "common";
    row.dataset.group = String(Boolean(quest.group_required));
    const rarity = rarities[quest.rarity];
    const mark = document.createElement("span");
    const markerLabel = [rarity?.label || t("Обычное"), quest.group_required ? t("групповое поручение") : t("поручение")].join(" ");
    mark.className = "quest-difficulty-mark";
    mark.textContent = rarity?.mark || "!";
    mark.title = markerLabel;
    mark.setAttribute("role", "img");
    mark.setAttribute("aria-label", markerLabel);
    const title = document.createElement("strong");
    title.textContent = questTitle(quest);
    const objective = document.createElement("p");
    objective.textContent = quest.status === "objective_complete"
      ? (quest.turn_in ? t`✓ Сдать · ${quest.turn_in}` : t("✓ Сдать отчёт в приёмной гильдии"))
      : quest.status === "available" ? t("Можно взять") : t(quest.objective);
    if (quest.status === "available") mark.textContent = "◇";
    row.append(mark, title, objective);
    return row;
  }));
}

const backpackItems = el("items");
let backpackKey;
function renderBackpack(items, capacity) {
  const key = JSON.stringify([items, capacity]);
  if (backpackKey === key) return;
  backpackKey = key;
  const count = el("item-count");
  count.textContent = `${items.length} / ${capacity}`;
  count.setAttribute("aria-label", t`Занято ${items.length} из ${capacity} ячеек рюкзака`);
  const stacks = new Map();
  const entries = items.map(item => {
    const stackType = JSON.stringify([item.item, item.rarity]);
    const stackIndex = stacks.get(stackType) ?? 0;
    stacks.set(stackType, stackIndex + 1);
    const label = equipmentSlots[item.slot]?.[0] || (item.cooldown ? t("Расходуемое") : t("На продажу"));
    const stats = itemStats(item);
    if (item.durability != null) stats.push([t("Прочность"), item.durability]);
    const notes = item.description ? [item.description] : [];
    if (item.keepsake) notes.push(t("Памятная вещь"));
    const icon = itemIcon(item.item, item);
    return {key: item.uid == null ? `${stackType}:${stackIndex}` : `gear:${item.uid}`,
      icon, art: itemArt(item.item, item, icon), name: item.name || itemNames[item.item] || item.item, label, stats, notes,
      shortName: itemNames[item.item], cooldown: item.cooldown,
      rarity: item.rarity, quantity: item.quantity, status: item.wearable === false ? t("Недоступно для класса") : "",
      recipe: item};
  });
  renderItemSlots(backpackItems, entries.concat(Array.from({length: Math.max(0, capacity - items.length)}, () => ({}))));
}

let ammunitionKey = "";
const ammoPictures = {arrow: ["bow", "arrow"], bolt: ["bow", "crossbow"], sling_stone: ["gem"]};
function renderAmmunition(items) {
  el("ammunition-supplies").hidden = !items.length;
  const key = JSON.stringify(items);
  if (ammunitionKey === key) return;
  ammunitionKey = key;
  el("ammunition-items").replaceChildren(...items.map(item => {
    const row = document.createElement("li");
    const name = document.createElement("span");
    const quantity = document.createElement("strong");
    name.textContent = item.item === "sling_stone" ? t("Камни") : t(item.name);
    name.title = item.name;
    quantity.textContent = `×${item.quantity}`;
    row.append(itemPicture(...(ammoPictures[item.item] || ["bow"])), name, quantity);
    return row;
  }));
}

const classAbilities = {
  class_knight: ["sword", "knight", rank =>
    t`Усиленный удар игнорирует ${2 + rank} ед. брони. Каждый ранг даёт +1 к урону и пробитию.`],
  class_trickster: ["coins", "", rank =>
    t`+ ${2 + rank} зол. за победу и + ${3 + rank} за сундук. Каждая находка даёт опыт, каждый ранг — ещё 1 зол.`],
  class_healer: ["heal", "healer", rank =>
    t`Восстанавливает ${14 + 3 * rank}% здоровья. В раунд перевязки урон снижается вдвое. Забота усиливает лечение. Каждый ранг даёт ещё 3 п. п. к своему лечению и +2 здоровья при помощи союзнику.`],
  class_hunter: ["bow", "hunter", rank =>
    t`Снижает урон по герою на четверть в раунд манёвра. Следующий удар в ближайшем раунде обходит стойку защиты и наносит +${2 + 2 * rank} урона. Каждый ранг добавляет 2 урона, со второго ранга приём восстанавливается на раунд раньше.`],
};
const spellDetails = {
  class_mage: {magic: ["mage", rank => rank === 3
    ? t("Заклинание полностью обходит стойку защиты. Магия усиливает урон.")
    : t`Заклинание сохраняет ${4 + rank}/7 урона по врагу в стойке защиты. Каждый ранг усиливает урон, а на третьем заклинание полностью обходит стойку.`]},
  class_knight: {
    magic: ["magic", t("Наносит небольшой урон. Магия усиливает искру.")],
    first_aid: ["", t("Восстанавливает немного своего здоровья. Магия усиливает эффект. Максимум — 8% здоровья.")],
  },
};
const lessonEffects = [
  ["sword", "strength", t("Обычная атака"), t("Урон +1 за каждый урок гильдии.")],
  ["shield", "guild-defense", t("Защита"), t("Входящий урон в стойке −1.")],
  ["potion", "guild-healing", t("Зелья"), t("Лечение +1 в пределах лимита.")],
];
const aptitudeEffects = [
  ["sword", "strength", t("Сила"), t("Урон обычной атаки и веского удара.")],
  ["spark", "magic", t("Магия"), t("Сила боевых заклинаний.")],
  ["dash", "agility", t("Ловкость"), t("Шанс сбежать из боя.")],
  ["heal", "care", t("Забота"), t("Усиливает срочную перевязку лекаря.")],
];

function masteryCaption({rank, experience, next}, unit = t("применений")) {
  return [t`Мастерство ${rank}/3`, next && `${experience}/${next} ${unit}`].filter(Boolean).join(" · ");
}

function renderSkillCards(list, entries) {
  list.replaceChildren(...entries.map(({id, icon, art, name, caption, score, detail, equipment, hint, learned}) => {
    const card = document.createElement("li");
    card.className = "skill-card";
    card.dataset.skill = id;
    if (learned === false) card.dataset.skillState = "unlearned";
    if (hint) card.title = t(hint);
    const heading = document.createElement("div");
    heading.className = "skill-heading";
    const picture = document.createElement("span");
    picture.className = "skill-picture";
    picture.append(itemPicture(icon, art, "skills"));
    const copy = document.createElement("span");
    copy.className = "skill-label";
    const title = document.createElement("strong");
    title.textContent = t(name);
    copy.append(title);
    if (caption) {
      const subtitle = document.createElement("span");
      subtitle.className = "sheet-counter";
      subtitle.textContent = caption;
      copy.append(subtitle);
    }
    heading.append(picture, copy);
    if (score != null) {
      const value = document.createElement("strong");
      value.className = "skill-score";
      value.textContent = score;
      heading.append(value);
    }
    card.append(heading);
    if (detail) {
      const description = document.createElement("p");
      description.className = "skill-detail sheet-note";
      description.textContent = detail;
      card.append(description);
    }
    if (equipment) {
      const rules = document.createElement("p");
      rules.className = "skill-detail sheet-note";
      rules.textContent = t`Снаряжение: ${equipment}.`;
      card.append(rules);
    }
    return card;
  }));
}

let skillsKey;
let spellLibrary;
let spellBookKey;
const spellBookClasses = new Set(["class_mage", "class_healer"]);
const spellBookSize = 18;
const spellBookEntries = new Map();
const spellBook = el("spellbook");
const spellTip = el("spellbook-tooltip");
let spellSpread = 0;
let spellTipAnchor = null;
let spellTipPinned = false;
const spellEffects = {
  damage: "Прямой урон", pierce: "Обходит стойку защиты", swift: "Быстрый разряд",
  interrupt: "Прерывает восстановление элитного врага", ward: "Поглощает часть урона",
  heal: "Восстанавливает здоровье", renew: "Быстрое восстановление здоровья",
  aegis: "Усиленная защита", radiance: "Урон светом",
};
const combatPoolNames = {mana: "Мана", might: "Мощь"};

function resourceCaption(kind, cost) {
  return cost ? `${t(combatPoolNames[kind])} ${cost}` : "";
}

function hideSpellTip() {
  spellTipAnchor?.removeAttribute("aria-describedby");
  spellTipAnchor = null;
  spellTipPinned = false;
  spellTip.hidden = true;
}

function showSpellTip(anchor, spell, name, known) {
  if (spellTipAnchor !== anchor) hideSpellTip();
  spellTipAnchor = anchor;
  anchor.setAttribute("aria-describedby", spellTip.id);
  const title = document.createElement("strong");
  title.textContent = name;
  const detail = document.createElement("p");
  detail.textContent = t(spellEffects[spell.effect]);
  const stats = [
    ["rank-elite", t("Уровень"), spell.level],
    ["spark", t("Базовая сила"), spell.power],
    ["gem", t("Мана"), spell.mana_cost],
    ["hourglass", t("Перезарядка"), t`Раундов: ${spell.rounds}`],
  ];
  if (!known) stats.push(["coin", t("Цена урока"), `${spell.cost} ${t("зол.")}`]);
  const meta = document.createElement("dl");
  meta.className = "spellbook-stats";
  for (const [icon, label, value] of stats) {
    const stat = document.createElement("div");
    const term = document.createElement("dt");
    const number = document.createElement("dd");
    term.append(sheetIcon(icon), label);
    number.textContent = value;
    stat.append(term, number);
    meta.append(stat);
  }
  spellTip.replaceChildren(title, detail, meta);
  spellTip.hidden = false;
  const bounds = spellBook.getBoundingClientRect();
  const target = anchor.getBoundingClientRect();
  const left = target.left + (target.width - spellTip.offsetWidth) / 2 - bounds.left;
  const top = target.bottom - bounds.top + 5;
  spellTip.style.left = `${Math.max(8, Math.min(left, bounds.width - spellTip.offsetWidth - 12))}px`;
  const tipTop = top + spellTip.offsetHeight < bounds.height - 6 ?
    top : Math.max(6, target.top - bounds.top - spellTip.offsetHeight - 6);
  spellTip.style.top = `${tipTop + spellBook.scrollTop}px`;
}

function spellBookEntry(spell) {
  const card = document.createElement("li");
  const button = document.createElement("button");
  const name = gameLanguage === "en" ? spell.name_en : spell.name;
  button.type = "button";
  button.className = "spellbook-entry";
  const icon = document.createElement("img");
  icon.src = assetUrl(`/art/spells/${spell.school}-${spell.icon}.webp`);
  icon.alt = "";
  icon.width = 72;
  icon.height = 72;
  const caption = document.createElement("span");
  caption.textContent = name;
  button.append(icon, caption);
  const preview = () => showSpellTip(button, spell, name, !button.hasAttribute("data-unlearned"));
  button.addEventListener("pointerenter", event => { if (event.pointerType === "mouse") preview(); });
  button.addEventListener("pointerleave", () => {
    if (spellTipAnchor === button && !spellTipPinned && document.activeElement !== button) hideSpellTip();
  });
  button.addEventListener("focus", preview);
  button.addEventListener("blur", () => { if (spellTipAnchor === button) hideSpellTip(); });
  button.addEventListener("click", () => {
    if (spellTipPinned && spellTipAnchor === button) hideSpellTip();
    else {
      preview();
      spellTipPinned = true;
    }
  });
  card.append(button);
  return {card, button, name};
}

function renderSpellbook(hero) {
  const available = spellBookClasses.has(hero.specialization);
  el("spellbook-toggle").hidden = !available;
  const known = new Set(hero.learned_spells || []);
  const spells = spellLibrary?.[hero.specialization];
  const learned = [...known].filter(id => id.startsWith(hero.specialization?.slice(6) + "_")).length;
  const count = `${learned} / 50`;
  el("spellbook-count").textContent = count;
  el("spellbook-progress").textContent = `${t("Изучено")} ${count}`;
  if (!available && spellBook.open) spellBook.close();
  if (!spellBook.open || !spells) return;
  const key = JSON.stringify([hero.specialization, spellSpread, [...known]]);
  if (key === spellBookKey) return;
  spellBookKey = key;
  hideSpellTip();
  if (!spellBookEntries.has(spells[0].id)) {
    for (const spell of spells) spellBookEntries.set(spell.id, spellBookEntry(spell));
  }
  const entries = spells.slice(spellSpread * spellBookSize, (spellSpread + 1) * spellBookSize);
  for (const [page, list] of [["left", entries.slice(0, 9)], ["right", entries.slice(9)]]) {
    el(`spellbook-${page}`).replaceChildren(...list.map(spell => {
      const entry = spellBookEntries.get(spell.id);
      const learned = known.has(spell.id);
      entry.button.toggleAttribute("data-unlearned", !learned);
      entry.button.setAttribute("aria-label", `${entry.name} · ${t(learned ? "Изучено" : "Не изучено")}`);
      return entry.card;
    }));
  }
  const spreads = Math.ceil(spells.length / spellBookSize);
  el("spellbook-pagination").value = `${spellSpread + 1} / ${spreads}`;
  el("spellbook-prev").disabled = spellSpread === 0;
  el("spellbook-next").disabled = spellSpread === spreads - 1;
}

el("spellbook-toggle").addEventListener("click", async () => {
  spellBook.showModal();
  if (!spellLibrary) {
    const status = el("spellbook-status");
    status.hidden = false;
    status.textContent = t("Открываем книгу…");
    try {
      spellLibrary = await api("/api/spellbook");
      status.hidden = true;
    } catch (error) {
      status.textContent = error.message;
      return;
    }
  }
  if (state) renderSpellbook(state.hero);
});

function turnSpellPage(offset) {
  const turn = el(offset > 0 ? "spellbook-next" : "spellbook-prev");
  if (turn.disabled || !spellLibrary || !state) return;
  spellSpread += offset;
  renderSpellbook(state.hero);
}

el("spellbook-prev").addEventListener("click", () => turnSpellPage(-1));
el("spellbook-next").addEventListener("click", () => turnSpellPage(1));
spellBook.addEventListener("close", () => {
  hideSpellTip();
  if (!el("spellbook-toggle").hidden) el("spellbook-toggle").focus();
});
spellBook.addEventListener("cancel", event => {
  if (!spellTip.hidden) {
    event.preventDefault();
    hideSpellTip();
  }
});
spellBook.addEventListener("keydown", event => {
  if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
    turnSpellPage(event.key === "ArrowLeft" ? -1 : 1);
    event.preventDefault();
  }
});
window.addEventListener("resize", hideSpellTip);

function renderHeroSkills(snapshot) {
  const {class_rules: rules, guild_rank: rank, guild_skills: lessons = [], aptitudes = []} = snapshot;
  const {specialization, pet, pet_rank: petRank} = snapshot.hero;
  renderSpellbook(snapshot.hero);
  const key = JSON.stringify([specialization, rules, rank, lessons, aptitudes, pet, petRank]);
  if (skillsKey === key) return;
  skillsKey = key;
  el("no-class-ability").hidden = Boolean(rules);
  let classAbility;
  if (rules && classAbilities[specialization]) {
    const [icon, art, effect] = classAbilities[specialization];
    const timing = rules.rounds ? t`Раз в ${rules.rounds} раунда` : t("Пассивный навык");
    classAbility = {id: specialization, icon, art, name: rules.ability, detail: effect(rules.mastery.rank),
      caption: [timing, resourceCaption(rules.resource, rules.resource_cost),
        masteryCaption(rules.mastery, rules.rounds ? t("применений") : t("находок"))].filter(Boolean).join(" · "),
      equipment: rules.equipment};
  }
  const petSkill = pet && {id: `pet-${pet}`, icon: "paw", name: snapshot.enemy_names?.[pet] || pet,
    caption: t`Подготовка ${petRank || 0}/3`,
    detail: petEffects[pet] || t("Питомец героя.")};
  const abilityIsSpell = specialization === "class_healer";
  const abilities = [abilityIsSpell ? null : classAbility, petSkill].filter(Boolean);
  el("skill-ability").hidden = Boolean(rules) && abilities.length === 0;
  el("class-ability").hidden = abilities.length === 0;
  renderSkillCards(el("class-ability"), abilities);
  const spells = rules?.spells || [];
  el("skill-spells").hidden = !spells.length && !spellBookClasses.has(specialization);
  const spellCards = spells.map(({id, name, ready, mastery, resource_cost}) => {
    const [picture, detail] = spellDetails[specialization][id];
    const timing = specialization === "class_knight" ? t("Общее восстановление · 4 раунда") : t("Раз в 4 раунда");
    const caption = ready ? [timing, resourceCaption(rules.resource, resource_cost), masteryCaption(mastery)].filter(Boolean).join(" · ")
      : t("Не изучено");
    return {id, icon: id === "magic" ? "spark" : "heal", art: picture, name, caption,
      detail: typeof detail === "function" ? detail(mastery.rank) : detail, learned: ready};
  });
  if (abilityIsSpell && classAbility) spellCards.push(classAbility);
  renderSkillCards(el("spell-cards"), spellCards);
  el("guild-rank").textContent = rank || "";
  el("guild-rank").hidden = !rank;
  el("guild-skill-count").textContent = lessons.length;
  el("guild-skill-count").title = t`Освоено навыков: ${lessons.length}`;
  el("no-guild-skills").hidden = lessons.length > 0;
  el("guild-skills").hidden = lessons.length === 0;
  renderSkillCards(el("guild-skills"), lessons.map((hint, index) => {
    const [icon, art, name, detail] = lessonEffects[index] || ["book", "", hint, ""];
    return {id: `guild-${index}`, icon, art, name, detail, hint};
  }));
  renderSkillCards(el("aptitudes"), aptitudes.map(({name, points}, index) => {
    const [icon, art, label, effect] = aptitudeEffects[index] || ["spark", "", name, ""];
    return {id: art || `aptitude-${index}`, icon, art, name: label, score: points, detail: effect};
  }));
}

const socialActivities = {
  tavern_drink: t("Пьёт эль в таверне"),
  tavern_chat: t("Разговаривает в таверне"),
  guild_chat: t("Болтает в гильдии"),
  guild_cards: t("Играет в карты в гильдии"),
};
const petEffects = {
  boar: t("Снижает урон по герою."),
  bat: t("Добавляет урон по защищающемуся врагу."),
  rat: t("Добавляет урон к атакам спутников."),
};
const partyModels = el("party-models");
const partyAngles = [-0.30, 0.30];
const partySlots = partyAngles.map((_, index) => {
  const slot = el("party-slot").content.firstElementChild.cloneNode(true);
  enablePreviewRotation(slot.querySelector(".party-drag"), amount => {
    partyAngles[index] += amount;
    syncPartyPreview();
  });
  return slot;
});
el("party").append(...partySlots);
let partyLooks = [];
let partyPreviewRevision = 0;
let partyKey;

function setPartyModelReady(slot, ready) {
  slot.toggleAttribute("data-model-ready", ready);
  slot.querySelector(".party-drag").hidden = !ready;
}

function syncPartyPreview() {
  const visible = Boolean(creatorViewUrl && partyLooks.some(Boolean) && !document.hidden &&
    heroSheet.open && !el("sheet-party").hidden);
  window.heroRemoteParty = visible ? JSON.stringify({
    revision: partyPreviewRevision,
    members: partyLooks.map((look, index) => look && {
      ...look, angle: partyAngles[index], still: reducedMotion.matches || lessMotion.checked,
      less_motion: lessMotion.checked,
    }),
  }) : "";
  partyModels.hidden = !visible;
  if (visible && !partyModels.hasAttribute("src")) partyModels.src = `${creatorViewUrl}profile/?party`;
}

function fillPartySlot(slot, member, enemyNames) {
  const name = slot.querySelector(".party-name");
  const portrait = slot.querySelector(".party-portrait");
  const label = slot.querySelector(".party-class");
  const stats = slot.querySelector(".party-stats");
  const effects = slot.querySelector(".party-effects");
  name.textContent = member?.name || t("Свободное место");
  name.style.color = member?.class_color || "";
  slot.querySelector(".party-vacant-art").hidden = Boolean(member);
  portrait.hidden = label.hidden = stats.hidden = !member;
  effects.hidden = true;
  if (!member) return;

  renderHeroPortrait(portrait, member);
  label.textContent = [t`Ур. ${member.level}`, t(member.class), t(member.role)].filter(Boolean).join(" · ");
  slot.querySelector(".party-drag").setAttribute("aria-label",
    t`Повернуть модель клавишами влево и вправо или перетаскиванием · ${member.name}`);
  const meters = [
    ["hp", member.hp, member.max_hp],
    ["xp", member.xp, member.next_level_xp],
  ];
  for (const [kind, value, max] of meters) {
    const meter = slot.querySelector(`.party-${kind}-meter`);
    const capped = kind === "xp" && max == null;
    meter.parentElement.hidden = capped;
    meter.max = Math.max(1, max || 0);
    meter.value = value || 0;
    slot.querySelector(`.party-${kind}-value`).textContent = capped ? t("Макс. уровень") : `${value ?? 0} / ${max ?? 0}`;
  }
  slot.querySelector(".party-gold").textContent = member.gold ?? 0;
  const earned = slot.querySelector(".party-earned");
  earned.hidden = !member.earned_xp;
  earned.querySelector("dd").textContent = member.earned_xp ?? 0;

  const petSkill = member.pet_rank
    ? [member.pet_skill && `«${member.pet_skill}»`, t`${member.pet_rank} ур.`, petEffects[member.pet]].filter(Boolean).join(" · ")
    : "";
  const details = [
    member.buff && [member.buff.icon, member.buff.name, member.buff.description],
    member.fatigue && [member.fatigue.icon, member.fatigue.name, member.fatigue.description],
    member.pet && ["paw", enemyNames[member.pet] || member.pet, petSkill],
  ].filter(Boolean);
  effects.replaceChildren(...details.map(([icon, title, description]) => {
    const entry = document.createElement("li");
    const copy = document.createElement("div");
    const heading = document.createElement("strong");
    heading.textContent = title;
    copy.append(heading);
    if (description) {
      const note = document.createElement("p");
      note.textContent = description;
      copy.append(note);
    }
    entry.append(sheetIcon(icon), copy);
    return entry;
  }));
  effects.hidden = !effects.childElementCount;
}

function renderHeroParty(party, enemyNames) {
  const key = JSON.stringify(party);
  if (partyKey === key) return;
  partyKey = key;
  const frames = el("party-frames");
  frames.hidden = !party.length;
  frames.replaceChildren(...party.map(member => {
    const frame = el("party-frame").content.firstElementChild.cloneNode(true);
    renderCharacterFrame(frame, member);
    return frame;
  }));
  for (const [index, slot] of partySlots.entries()) fillPartySlot(slot, party[index], enemyNames);
  const looks = partySlots.map((_, index) => {
    const member = party[index];
    return member ? {id: member.id, gender: member.gender, level: member.level, appearance: member.appearance,
      equipment: member.equipment, details: member.equipment_details} : null;
  });
  if (JSON.stringify(looks) !== JSON.stringify(partyLooks)) {
    partyLooks = looks;
    partyPreviewRevision++;
    for (const slot of partySlots) setPartyModelReady(slot, false);
  }
  syncPartyPreview();
}

let partyInteractionsKey;
function renderPartyInteractions(snapshot) {
  const entries = (snapshot.party_interactions || []).filter(event => event.text);
  const key = JSON.stringify(entries);
  if (partyInteractionsKey === key) return;
  partyInteractionsKey = key;
  el("party-interactions-empty").hidden = entries.length > 0;
  el("party-interaction-list").replaceChildren(...entries.map(event => {
    const row = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.className = "party-interaction";
    const time = document.createElement("time");
    time.textContent = gameTime(event.tick, snapshot);
    if (time.textContent) time.dateTime = time.textContent;
    const summary = document.createElement("span");
    summary.className = "party-interaction-summary";
    summary.textContent = summary.title = t(event.text);
    const link = document.createElement("span");
    link.className = "party-interaction-journal";
    link.textContent = t("Дневник ›");
    button.append(sheetIcon("party"), time, summary, link);
    button.addEventListener("click", () => {
      heroSheet.close();
      showJournal(event.seq);
    });
    row.append(button);
    return row;
  }));
}

const tradeOperations = {buy: t("Покупка"), sell: t("Продажа"), repair: t("Починка"), barter: t("Обмен")};
function tradeItemRow(item) {
  const ammo = ammoPictures[item.item];
  const icon = ammo?.[0] || (item.cooldown ? "potion" : itemIcon(item.item, item));
  const stats = itemStats(item);
  if (item.restored != null) stats.push([t("Прочность"), `+${item.restored}`]);
  const row = sheetRow(icon, item.name, {
    label: item.seller_name,
    detail: item.description || stats.map(([label, value]) => `${label} ${value}`).join(" · "),
    rarity: item.rarity,
    quantity: item.pack_size ?? item.quantity,
    art: ammo ? ammo[1] : itemArt(item.item, item, icon),
  });
  row.classList.add("trade-item");
  const price = document.createElement("span");
  price.className = "trade-price";
  price.append(sheetIcon("coin"), t`${tradeOperations[item.operation || "buy"]} · ${item.price} зол.`);
  row.lastElementChild.append(price);
  return row;
}

let tradeReceiptKey;
function renderTradeReceipt(snapshot, trade) {
  const panel = el("trade-receipt");
  panel.hidden = !trade;
  if (!trade) return;

  const seller = snapshot.npcs?.find(actor => actor.id === trade.npc);
  const member = snapshot.guild_adventurers?.find(actor => actor.id === trade.npc);
  const portraitUrl = speakerPortrait(seller?.look ?? member);
  const name = trade.speaker_name ?? member?.name ?? trade.speaker;
  const role = trade.speaker_role ?? member?.class;
  const key = JSON.stringify([trade.seq, name, role, portraitUrl, trade.line, trade.trade_items]);
  if (key === tradeReceiptKey) return;
  tradeReceiptKey = key;
  el("trade-name").textContent = name;
  el("trade-role").textContent = t(role) ?? "";
  el("trade-role").hidden = !role;
  const portrait = el("trade-portrait");
  const fallback = sheetIcon("coin");
  portrait.replaceChildren(fallback);
  if (portraitUrl) {
    const image = new Image(36, 36);
    image.alt = "";
    portrait.append(image);
    setDecodedImage(image, portraitUrl, fallback);
  }
  const message = el("trade-line");
  message.textContent = t(trade.line) ?? "";
  message.hidden = !trade.line;
  el("trade-items").replaceChildren(...trade.trade_items.map(tradeItemRow));
  el("trade-scroll").scrollTop = 0;
}

const journalClock = new Intl.DateTimeFormat(gameLocale, {hour: "2-digit", minute: "2-digit", hourCycle: "h23"});
function journalNames(text, names) {
  let parts = [text];
  for (const name of names) {
    parts = parts.flatMap(part => {
      if (typeof part !== "string" || !part.includes(name)) return [part];
      return part.split(name).flatMap((chunk, index) => {
        if (!index) return [chunk];
        const label = document.createElement("span");
        label.className = "event-name";
        label.textContent = name;
        return [label, chunk];
      });
    });
  }
  return parts;
}

function itemLabel(item, name = t(item.name)) {
  const label = document.createElement("span");
  label.className = "event-item";
  if (item.rarity) label.dataset.itemRarity = item.rarity;
  label.textContent = [name, item.level ? t`${item.level} ур.` : "", qualityNames[item.rarity]]
    .filter(Boolean).join(" · ");
  return label;
}

function updateJournalFact(content, text, items, names) {
  const key = JSON.stringify([text, items, names]);
  if (content.dataset.key === key) return;
  content.dataset.key = key;
  const parts = [];
  const unlisted = [];
  let cursor = 0;
  for (const item of items) {
    const index = text.indexOf(item.name, cursor);
    if (index < 0) { unlisted.push(item); continue; }
    let start = index;
    let end = index + item.name.length;
    if (start > cursor && text[start - 1] === "«" && text[end] === "»") {
      start--;
      end++;
    }
    const quantity = ` ×${item.quantity}`;
    if (item.quantity > 1 && text.startsWith(quantity, end)) end += quantity.length;
    parts.push(...journalNames(text.slice(cursor, start), names), itemLabel(item, text.slice(start, end)));
    cursor = end;
  }
  parts.push(...journalNames(text.slice(cursor), names));
  if (unlisted.length) {
    const list = document.createElement("span");
    list.className = "event-items";
    list.append(...unlisted.flatMap((item, index) => [
      ...(index ? [", "] : []), itemLabel(item, item.quantity > 1 ? `${t(item.name)} ×${item.quantity}` : t(item.name)),
    ]));
    parts.push(list);
  }
  content.replaceChildren(...parts);
}

function updateJournalText(entry, event) {
  const text = t(event.text) || messages[event.kind] || "";
  const speech = event.speech ? `${event.speech.speaker}. «${t(event.speech.line)}»` : "";
  const content = entry.querySelector(".event-text");
  const quote = entry.querySelector(".event-speech");
  updateJournalFact(content, text, event.items || [], event.names || []);
  if (quote.textContent !== speech) quote.textContent = speech;
  quote.hidden = !speech;
  attachPostcard(entry, event);
  const lesson = entry.querySelector(".event-sign-lesson");
  if (lesson) {
    const context = event.details?.activity_label;
    const conclusion = event.details?.conclusion;
    const facts = [context && t`Герой в это время ${context}`, conclusion && t`Вывод · ${conclusion}`].filter(Boolean).join("\n");
    if (lesson.textContent !== facts) lesson.textContent = facts;
    lesson.hidden = !facts;
  }
}

const itemEventGlyphs = {
  gear_choice: "armor", equipped: "armor", gear_replaced: "armor",
  gear_repaired: "hammer", gear_broken: "hammer", loot: "bag", item_discovered: "gem",
  trade: "coin", auction_sold: "coin", auction_bought: "coin",
  tonic_bought: "coin", tonic_used: "potion",
};

function journalItems(events, {compact = false} = {}) {
  return events.flatMap(event => {
    if (!event.text && !messages[event.kind] && !event.speech) return [];
    const li = document.createElement("li");
    li.dataset.seq = event.seq;
    li.dataset.kind = event.kind;
    const timestamp = Number.isFinite(event.occurred_at_ms) ? new Date(event.occurred_at_ms) : null;
    const time = document.createElement(timestamp ? "time" : "span");
    time.className = "event-time";
    if (timestamp) {
      time.dateTime = timestamp.toISOString();
      time.textContent = `[${journalClock.format(timestamp)}]`;
    } else {
      time.textContent = "[—]";
      time.title = t("Время старой записи неизвестно");
    }
    li.append(time, " ");
    if (event.kind === "sign") {
      const kind = event.details?.kind_of_sign;
      const negative = kind === "negative";
      if (kind === "positive" || negative) li.dataset.divine = kind;
      const icon = document.createElement("span");
      icon.className = "divine-mark";
      icon.setAttribute("aria-hidden", "true");
      icon.textContent = negative ? "ϟ" : kind === "positive" ? "☀" : "◇";
      const label = document.createElement("span");
      label.className = "event-name";
      label.textContent = negative ? t("Плохой знак") : kind === "positive" ? t("Хороший знак") : t("Божественный знак");
      li.append(icon, " ", label, " · ");
    } else if (itemEventGlyphs[event.kind] || event.items?.length) {
      const item = event.items?.[0] || event.details;
      let icon;
      if (!compact && item?.item) {
        const glyph = itemIcon(item.item, item);
        icon = itemPicture(glyph, itemArt(item.item, item, glyph));
      } else {
        icon = sheetIcon(itemEventGlyphs[event.kind] || "bag");
      }
      icon.classList.add("event-gear-icon");
      li.append(icon, " ");
    }
    const content = document.createElement("span");
    content.className = "event-text";
    const quote = document.createElement("span");
    quote.className = "event-speech";
    li.append(content, quote);
    if (event.kind === "sign") {
      const lesson = document.createElement("span");
      lesson.className = "event-sign-lesson";
      li.append(lesson);
    }
    updateJournalText(li, event);
    return [li];
  });
}

const eventList = el("event-list");
const journal = el("journal");
const openJournal = el("open-journal");
const mobileJournal = el("mobile-journal");
const mobileInfluence = el("mobile-influence");
const narrowHud = matchMedia("(max-width: 600px)");
const phoneUserAgent = /iPhone|iPod|Android.*Mobile/i.test(navigator.userAgent);
const tabletUserAgent = /iPad|Tablet/i.test(navigator.userAgent);
const touchScreen = navigator.maxTouchPoints > 0;

function updateMobileHud() {
  const phone = phoneUserAgent || (touchScreen && Math.min(screen.width, screen.height) < 720);
  const tablet = tabletUserAgent || (touchScreen && !phone);
  const compact = !tablet && (phone || narrowHud.matches);
  const root = document.documentElement;
  if (root.hasAttribute("data-mobile-hud") === compact) return;
  root.toggleAttribute("data-mobile-hud", compact);
  setMobileInfluence(false);
  limitEffectBadges();
}
const olderJournal = el("older-journal");
const olderJournalLabel = olderJournal.querySelector("span");
const journalLog = el("journal-log");
const journalTabs = [...el("journal-tabs").querySelectorAll("[role=tab]")];
const hudPanels = [...document.querySelectorAll('details[name="hud-panel"]')];
const heroSheet = el("hero-sheet");
const heroSheetTabs = [...heroSheet.querySelectorAll("[role=tab]")];

function syncSheetPreviews() {
  syncEquipmentPreview();
  syncPartyPreview();
}

el("hero-heading").addEventListener("click", () => {
  for (const panel of hudPanels) panel.open = false;
  closeJournal(false);
  closeStatusTooltip();
  heroSheet.showModal();
  syncSheetPreviews();
});
heroSheet.addEventListener("close", () => {
  hideItemTooltip();
  syncSheetPreviews();
});
heroSheet.addEventListener("scroll", () => hideItemTooltip(), true);
heroSheet.addEventListener("keydown", event => {
  if (event.key !== "Escape" || !tooltipItem) return;
  event.preventDefault();
  hideItemTooltip();
});

el("quest-heading").addEventListener("click", () => {
  for (const panel of hudPanels) panel.open = false;
  closeJournal(false);
  questBook.showModal();
});
settingsOpen.addEventListener("click", () => {
  for (const panel of hudPanels) panel.open = false;
  closeJournal(false);
  closeStatusTooltip();
  closeEffectTooltip();
  settingsDialog.showModal();
});

function selectHeroSheetTab(tab) {
  for (const candidate of heroSheetTabs) {
    const selected = candidate === tab;
    candidate.setAttribute("aria-selected", String(selected));
    candidate.tabIndex = selected ? 0 : -1;
    el(candidate.getAttribute("aria-controls")).hidden = !selected;
  }
  heroSheet.querySelector(".sheet-body").scrollTop = 0;
  syncSheetPreviews();
}

for (const [index, tab] of heroSheetTabs.entries()) {
  tab.addEventListener("click", () => selectHeroSheetTab(tab));
  tab.addEventListener("keydown", event => {
    const count = heroSheetTabs.length;
    const next = {ArrowLeft: (index + count - 1) % count, ArrowRight: (index + 1) % count, Home: 0, End: count - 1}[event.key];
    if (next === undefined) return;
    event.preventDefault();
    selectHeroSheetTab(heroSheetTabs[next]);
    heroSheetTabs[next].focus();
  });
}

let journalFilter = "hero";
let journalBefore;
let journalLoad = 0;
const journalEpisodes = new Map();
const terminalEvents = new Set([
  "victory", "defeat", "arena_finished", "arena_cancelled",
  "quest_reward", "quest_expired", "local_quest_reward", "adventurer_solo_reward",
  "auction_sold", "auction_bought", "auction_returned", "trip_finished", "shared_expedition_outcome",
  "shared_expedition_ended", "beacon_progress", "chest_opened", "conversation_ended",
]);
const journalIcons = {
  battle: "sword", quest: "scroll", smith: "hammer", chest: "key", auction: "coin",
  conversation: "party", trip: "lantern", sign: "spark",
};

function journalIllustration(events) {
  for (const event of events) {
    const postcard = event.kind === "possession_impulse" && event.details?.postcard
      && (event.details?.postcard?.asset || postcards[postcardKey(event.seq)]);
    if (postcard) {
      const image = document.createElement("img");
      image.src = postcard;
      image.alt = "";
      image.loading = "lazy";
      return image;
    }
    const item = event.items?.find(item => item.item);
    if (!item) continue;
    const icon = itemIcon(item.item, item);
    const art = itemArt(item.item, item, icon);
    if (art) {
      return itemPicture(icon, art);
    }
  }
  const speaker = events.find(event => event.speech)?.speech;
  const name = speaker?.speaker_name || speaker?.speaker;
  if (!name || !state) return null;
  const adventurer = [...(state.party || []), ...(state.guild_adventurers || []), ...(state.shared_actors || [])]
    .find(actor => actor.name === name);
  const npc = state.npcs?.find(actor => actor.speaker_name === name);
  const src = speakerPortrait(name === state.name ? state : adventurer ?? npc?.look);
  return src ? artwork("profile", src) : null;
}

function matchesJournal(group) {
  if (journalFilter === "world") return group.scope === "world";
  if (group.scope !== "hero") return false;
  if (journalFilter === "battle") return group.category === "battle";
  if (journalFilter === "speech") return [...group.events.values()].some(event => event.speech);
  return true;
}

function filterJournal() {
  for (const group of journalEpisodes.values()) group.node.hidden = !matchesJournal(group);
}

function summaryPriority(event) {
  if (event.episode?.detail) return 0;
  if (terminalEvents.has(event.kind)) return 3;
  if (event.episode?.feed) return 2;
  return 1;
}

function episodeOverview(events, category) {
  const latest = events.at(-1);
  const ranked = events.filter(event => event.text || messages[event.kind]).reverse();
  const fact = ranked.reduce((best, event) =>
    !best || summaryPriority(event) > summaryPriority(best) ? event : best, null);
  let text = fact && summaryPriority(fact) > 0 ? fact.text || messages[fact.kind] : "";
  const arena = category === "battle" && events.some(event => event.kind.startsWith("arena_"));
  if (category === "battle" && !arena) {
    const opponent = events.find(event => event.opponent_name)?.opponent_name;
    const subject = opponent ? t`Бой. Противник — ${opponent}.` : t("Бой.");
    const escaped = events.find(event => event.kind === "round_resolved" && event.details?.escaped?.length);
    if (fact?.kind === "defeat") text = t`${subject} Поражение. ${text}`;
    else if (fact?.kind !== "victory") {
      const outcome = escaped ? escaped.details.escaped.includes("hero")
        ? t("Герой отступил.") : t("Противник сбежал.") : t("Бой идёт.");
      text = `${subject} ${outcome}`;
    }
  }
  if (!text) {
    text = arena ? t("Поединок на арене") : ({
      battle: t("Бой"), quest: t("Поручение"), smith: t("Визит к кузнецу"), chest: t("Сундук"),
      auction: t("Торги"), trip: t("Поход"), conversation: t("Разговор"),
    })[category] || t("Подробности события");
  }
  const loot = new Map();
  for (const event of events.filter(event => event.kind === "loot")) {
    for (const item of event.items ?? []) {
      const key = `${item.item}:${item.rarity ?? ""}`;
      loot.set(key, {...item, quantity: (loot.get(key)?.quantity ?? 0) + (item.quantity ?? 1)});
    }
  }
  const items = [...loot.values()];
  if (items.length) text += t` Добыча · ${items.map(item => item.quantity > 1
    ? `${item.name} ×${item.quantity}` : item.name).join(", ")}.`;
  return {...(fact || latest), text, speech: null, items: items.length ? items : fact?.items ?? []};
}

function updateEpisode(group) {
  const events = [...group.events.values()].sort((a, b) => a.seq - b.seq);
  const rows = journalItems(events);
  const expandable = rows.length > 1 || (rows.length > 0 && events.some(event => event.episode?.detail)
    && group.category !== "event");
  let overview = events[0];
  let [entry] = rows;
  if (expandable) {
    overview = episodeOverview(events, group.category);
    [entry] = journalItems([overview]);
    entry.querySelector(".journal-postcard")?.remove();
    entry.querySelector(".divine-mark")?.remove();
  }
  const category = overview.kind === "sign" ? "sign" : group.category;
  if (category !== "event") entry.querySelector(".event-gear-icon")?.remove();
  group.node.dataset.category = category;
  if (entry.dataset.divine) group.node.dataset.divine = entry.dataset.divine;
  else delete group.node.dataset.divine;
  const marker = sheetIcon(journalIcons[category] || (events.some(event => event.speech) ? "party" : "book"));
  marker.classList.add("journal-mark");
  const content = document.createElement("span");
  content.className = "journal-row-text";
  const image = entry.querySelector(".journal-postcard")
    ? null : journalIllustration([overview, ...events.slice().reverse()]);
  if (image) image.classList.add("journal-illustration");
  content.append(...entry.childNodes);

  let row = group.node.firstElementChild;
  if (expandable) {
    if (row?.tagName !== "DETAILS") {
      const details = document.createElement("details");
      details.className = "journal-episode";
      details.append(document.createElement("summary"), document.createElement("ol"));
      group.node.replaceChildren(details);
      row = details;
    }
    row.lastElementChild.replaceChildren(...rows);
    row = row.firstElementChild;
  } else if (row?.tagName !== "DIV") {
    row = document.createElement("div");
    group.node.replaceChildren(row);
  }
  row.className = "journal-row";
  row.replaceChildren(marker, content, ...(image ? [image] : []));
  group.latest = events.at(-1).seq;
}

function mergeJournal(events, refresh = false) {
  const reading = journal.scrollTop > 12
    ? [...journalLog.children].find(node => !node.hidden && node.getBoundingClientRect().bottom > journal.getBoundingClientRect().top)
    : null;
  const previousTop = reading?.getBoundingClientRect().top;
  const changed = new Set();
  for (const event of events) {
    const episode = event.episode || {id: `event:${event.seq}`, scope: "hero", category: "event"};
    let group = journalEpisodes.get(episode.id);
    if (!event.text && !messages[event.kind] && !event.speech && !event.route_text) {
      if (refresh && group?.events.delete(event.seq)) {
        if (group.events.size) changed.add(group);
        else {
          changed.delete(group);
          group.node.remove();
          journalEpisodes.delete(episode.id);
        }
      }
      continue;
    }
    if (!group) {
      const node = document.createElement("li");
      group = {node, scope: episode.scope, category: episode.category, events: new Map()};
      journalEpisodes.set(episode.id, group);
    }
    const previous = group.events.get(event.seq);
    const decorated = event.route_text ? {...event, text: event.route_text} : event;
    if (previous && (!refresh || JSON.stringify(previous) === JSON.stringify(decorated))) continue;
    group.events.set(event.seq, decorated);
    changed.add(group);
  }
  for (const group of changed) updateEpisode(group);
  if (changed.size) {
    const ordered = [...journalEpisodes.values()].sort((a, b) => b.latest - a.latest);
    for (const [index, group] of ordered.entries()) {
      const at = journalLog.children[index];
      if (at !== group.node) journalLog.insertBefore(group.node, at || null);
    }
    filterJournal();
    if (reading?.isConnected && !reading.hidden) {
      journal.scrollTop += reading.getBoundingClientRect().top - previousTop;
    }
  }
  return [...journalEpisodes.values()].some(matchesJournal);
}

function updateEventFeed(feed, events) {
  const rows = journalItems(feed.map(event =>
    ["sign", "possession_impulse", "gear_choice"].includes(event.kind) ? event : {...event, speech: null}), {compact: true});
  const existing = [...eventList.children];
  const unchanged = rows.length === existing.length && rows.every((row, index) => row.isEqualNode(existing[index]));
  if (!unchanged) eventList.replaceChildren(...rows);
  el("event-empty").hidden = rows.length > 0 || ["resident-greeting", "conversation-thread", "market-auction"]
    .some(id => !el(id).hidden);
  if (!journal.hidden && mergeJournal(events, true)) el("journal-status").textContent = "";
}

let conversationSignature;
function renderConversationThread(snapshot) {
  const panel = el("conversation-thread");
  const thread = snapshot.conversation?.thread ?? snapshot.reaction?.thread;
  panel.hidden = !thread?.turns?.length;
  if (panel.hidden) return;
  const signature = JSON.stringify(thread);
  if (signature === conversationSignature) return;
  conversationSignature = signature;
  el("conversation-topic").textContent = t(thread.topic?.label) || t("Разговор");
  const entries = thread.turns.slice(-6).map(turn => {
    const item = document.createElement("li");
    const actor = document.createElement("strong");
    actor.textContent = turn.speaker_name ?? thread.participants?.find(person => person.id === turn.speaker)?.name;
    item.append(actor, ` · ${t(turn.line || turn.fact || "")}`);
    return item;
  });
  el("conversation-turns").replaceChildren(...entries);
  const promises = thread.promises?.map(promise => {
    const status = {fulfilled: t("исполнено"), broken: t("нарушено")}[promise.state];
    return [t(promise.label), status].filter(Boolean).join(" · ");
  }) || [];
  el("conversation-promise").hidden = !promises.length;
  el("conversation-promise").textContent = promises.join(" · ");
}

function renderMarketAuction(snapshot) {
  const panel = el("market-auction");
  const auction = snapshot.market_auction;
  const near = ["square", "market"].includes(snapshot.location) && !snapshot.travel;
  panel.hidden = !auction || !near;
  if (panel.hidden) return;
  const lot = auction.lot;
  panel.textContent = lot ? t`Торги · ${t(lot.name) || lot.item} ×${lot.quantity || 1} · ${lot.price} золота`
    : auction.open ? t`Торги открыты · в очереди ${auction.queued || 0}` : t("Торги закрыты до утра");
}

let journalTarget = null;
async function loadJournal(targetSequence = journalTarget) {
  const load = ++journalLoad;
  olderJournal.disabled = true;
  olderJournalLabel.textContent = t("Раньше");
  olderJournal.setAttribute("aria-label", t("Более ранние записи"));
  olderJournal.removeAttribute("data-retry");
  const feedback = el("journal-status");
  feedback.textContent = t("Загружаем дневник…");
  try {
    let found;
    if (targetSequence) {
      const [episode, page] = await Promise.all([
        api(`/api/journal?party=${targetSequence}`), api("/api/journal"),
      ]);
      if (journal.hidden || load !== journalLoad) return;
      journalBefore = page.before;
      mergeJournal([...episode.events, ...page.events]);
      const group = [...journalEpisodes.values()].find(entry => entry.events.has(targetSequence));
      found = Boolean(group);
      if (group && journalFilter === "hero") {
        const details = group.node.querySelector("details");
        if (details) details.open = true;
        const target = details?.querySelector(`ol > [data-seq="${targetSequence}"]`) || group.node;
        const header = journal.querySelector(".journal-heading");
        target.tabIndex = -1;
        target.focus({preventScroll: true});
        journal.scrollTop += target.getBoundingClientRect().top - journal.getBoundingClientRect().top
          - header.offsetHeight - 8;
      }
      journalTarget = null;
    } else {
      do {
        const path = journalBefore ? `/api/journal?before=${journalBefore}` : "/api/journal";
        const page = await api(path);
        if (journal.hidden || load !== journalLoad) return;
        journalBefore = page.before;
        found = mergeJournal(page.events);
      } while (!found && journalBefore);
    }
    feedback.textContent = found ? "" : t("Записей этого типа пока нет.");
    olderJournal.hidden = !journalBefore;
  } catch (err) {
    if (journal.hidden || load !== journalLoad) return;
    feedback.textContent = err.message;
    olderJournalLabel.textContent = t("Повторить");
    olderJournal.setAttribute("aria-label", t("Повторить загрузку дневника"));
    olderJournal.setAttribute("data-retry", "");
    olderJournal.hidden = false;
  } finally {
    if (load === journalLoad) olderJournal.disabled = false;
  }
}

function closeJournal(restoreFocus) {
  if (journal.hidden) return;
  journal.hidden = true;
  openJournal.setAttribute("aria-expanded", "false");
  mobileJournal.setAttribute("aria-expanded", "false");
  journalLoad++;
  if (restoreFocus) (document.documentElement.hasAttribute("data-mobile-hud") ? mobileJournal : openJournal).focus();
}

function showJournal(targetSequence = null) {
  for (const panel of hudPanels) panel.open = false;
  journalBefore = null;
  journalTarget = targetSequence;
  journalEpisodes.clear();
  journalLog.replaceChildren();
  olderJournal.hidden = true;
  journal.hidden = false;
  openJournal.setAttribute("aria-expanded", "true");
  mobileJournal.setAttribute("aria-expanded", "true");
  if (targetSequence) selectJournalTab(el("journal-hero"), false);
  journal.scrollTop = 0;
  el("close-journal").focus();
  loadJournal(targetSequence);
}

openJournal.addEventListener("click", () => {
  if (!journal.hidden) {
    closeJournal(true);
    return;
  }
  showJournal();
});
el("close-journal").addEventListener("click", () => closeJournal(true));
function setMobileInfluence(open) {
  el("game").toggleAttribute("data-mobile-influence", open);
  mobileInfluence.setAttribute("aria-expanded", String(open));
}

mobileJournal.addEventListener("click", () => {
  setMobileInfluence(false);
  openJournal.click();
});
mobileInfluence.addEventListener("click", () => {
  closeJournal(false);
  setMobileInfluence(mobileInfluence.getAttribute("aria-expanded") !== "true");
});
el("mobile-character").addEventListener("click", () => {
  setMobileInfluence(false);
  el("hero-heading").click();
});
el("mobile-quests").addEventListener("click", () => {
  setMobileInfluence(false);
  el("quest-heading").click();
});
window.addEventListener("resize", updateMobileHud);
for (const panel of hudPanels) {
  panel.addEventListener("toggle", () => {
    if (panel.open) closeJournal(false);
  });
}
document.addEventListener("keydown", event => {
  if (event.key !== "Escape" || event.defaultPrevented || heroSheet.open || questBook.open ||
      settingsDialog.open || weatherDialog.open) return;
  if (!effectTooltip.hidden) closeEffectTooltip();
  else if (!journal.hidden) closeJournal(true);
  else if (mobileInfluence.getAttribute("aria-expanded") === "true") {
    setMobileInfluence(false);
    mobileInfluence.focus();
  }
  else {
    const panel = hudPanels.find(details => details.open);
    if (!panel) return;
    panel.open = false;
    panel.querySelector("summary").focus();
  }
  event.preventDefault();
});
olderJournal.addEventListener("click", () => loadJournal());
function selectJournalTab(tab, load = true) {
  journalFilter = tab.dataset.filter;
  for (const candidate of journalTabs) {
    const selected = candidate === tab;
    candidate.setAttribute("aria-selected", String(selected));
    candidate.tabIndex = selected ? 0 : -1;
  }
  el("journal-content").setAttribute("aria-labelledby", tab.id);
  filterJournal();
  journal.scrollTop = 0;
  if ([...journalEpisodes.values()].some(matchesJournal)) el("journal-status").textContent = "";
  else if (load && !olderJournal.disabled && journalBefore) loadJournal();
  else if (!olderJournal.disabled) el("journal-status").textContent = t("Записей этого типа пока нет.");
}

for (const [index, tab] of journalTabs.entries()) {
  tab.addEventListener("click", () => selectJournalTab(tab));
  tab.addEventListener("keydown", event => {
    const next = {
      ArrowLeft: (index + journalTabs.length - 1) % journalTabs.length,
      ArrowRight: (index + 1) % journalTabs.length,
      Home: 0,
      End: journalTabs.length - 1,
    }[event.key];
    if (next === undefined) return;
    event.preventDefault();
    selectJournalTab(journalTabs[next]);
    journalTabs[next].focus();
  });
}

const statusBadge = el("hero-status");
const statusBadgeContainer = statusBadge.parentElement;
const influence = el("positive").parentElement;
const signStatus = el("sign-status");
let drawnCooldown;
let drawnHealingCooldown;
const arenaButton = el("arena");
const arenaSummary = el("arena-summary-text");
let arenaRequest = null;
let arenaError = "";

function arenaReason(snapshot) {
  if (snapshot.arena?.phase === "search") {
    return snapshot.arena.arrived ? t("Герой ждёт соперника на арене") : t("Герой ищет соперника");
  }
  if (snapshot.arena) return t("Идёт поединок");
  return snapshot.arena_block || "";
}

function renderArena(snapshot) {
  const reason = arenaReason(snapshot);
  const busy = Boolean(arenaRequest);
  arenaButton.disabled = busy || Boolean(reason);
  arenaButton.style.setProperty("--button-cooldown", `${snapshot.arena_cooldown_fraction ?? 0}turn`);
  const trustCost = Math.min(15, snapshot.divine_trust ?? 50);
  const pranaCost = t`${snapshot.arena_prana_cost} праны`;
  const label = reason || (busy ? t("Отправляем…") : arenaError ||
    (trustCost ? t`${pranaCost} · −${trustCost} доверия` : pranaCost));
  if (arenaSummary.textContent !== label) arenaSummary.textContent = label;
}

arenaButton.addEventListener("click", async () => {
  if (!state || arenaRequest || arenaReason(state)) return;
  arenaError = "";
  arenaRequest = randomId();
  renderArena(state);
  try {
    const next = await api("/api/world/arena", {request_id: arenaRequest});
    render(next);
    if (!next.arena_call && !arenaReason(next)) {
      arenaError = t("Вызов не состоялся. Попробуйте ещё раз.");
    }
  } catch (error) {
    arenaError = error.message;
  } finally {
    arenaRequest = null;
    renderArena(state);
  }
});
function closeStatusTooltip() {
  statusBadge.setAttribute("aria-expanded", "false");
  statusBadgeContainer.setAttribute("data-dismissed", "");
}
statusBadge.addEventListener("click", () => {
  if (statusBadge.getAttribute("aria-expanded") === "true") closeStatusTooltip();
  else statusBadge.setAttribute("aria-expanded", "true");
});
statusBadge.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeStatusTooltip();
});
statusBadge.addEventListener("blur", closeStatusTooltip);
for (const event of ["focus", "pointerenter"]) {
  statusBadge.addEventListener(event, () => statusBadgeContainer.removeAttribute("data-dismissed"));
}

function renderSignStatus(snapshot) {
  const {hero, prana, paused, travel, tick, sign_pending, recovery_end_tick, divine_trust} = snapshot;
  const cooling = Math.max(0, Math.ceil((snapshot.sign_ready_tick - tick) / TICKS_PER_SECOND));
  const cooldownText = cooling < 60 ? t`${cooling} с` : t`${Math.floor(cooling / 60)} мин ${cooling % 60} с`;
  const negativeUnavailable = hero.hp <= 1 && hero.gold === 0;
  const blocked = requestBusy || possessionBusy || paused || sign_pending || cooling > 0 || prana < 25 ||
    divine_trust === 0 || snapshot.possession?.active || snapshot.arena;
  el("positive").disabled = Boolean(blocked);
  el("negative").disabled = Boolean(blocked || negativeUnavailable);
  const [icon, text] = signFeedback ? ["!", signFeedback.text]
    : snapshot.possession?.active ? ["◇", t("Во время вселения знаки недоступны")]
    : snapshot.arena ? ["⚔", t("Во время поединка знаки недоступны")]
    : requestBusy ? ["…", t("Отправляем знак")]
    : paused ? ["Ⅱ", t("Мир на паузе")]
    : divine_trust === 0 ? ["◇", t("Наблюдайте за героем 30 секунд. Победа или сдача поручения вернёт доверие.")]
    : sign_pending ? ["…", t("Осмысливает знак")]
    : cooling ? ["◷", t`Следующий знак через ${cooldownText}`]
    : prana < 25 ? ["◇", t("Прана восстанавливается молитвой в храме")]
    : negativeUnavailable ? ["◇", t("Отрицательный знак недоступен при 1 HP и без золота")]
    : travel ? ["➜", t("В пути · знаки доступны")]
    : recovery_end_tick ? ["+", t("Приходит в себя в госпитале")]
    : ["⏵", t("Действует самостоятельно")];
  el("hero-status-icon").textContent = icon;
  el("hero-status-text").textContent = text;
  const signText = blocked || negativeUnavailable || signFeedback ? text : "";
  if (signStatus.textContent !== signText) signStatus.textContent = signText;
  signStatus.classList.toggle("visually-hidden", !signFeedback && divine_trust !== 0);
  statusBadgeContainer.toggleAttribute("data-alert", Boolean(signFeedback));
}

const possessionToggle = el("possess");
const possessionEye = possessionToggle.querySelector(".possession-eye");
const possessionExitIcon = possessionToggle.querySelector(".possession-exit-icon");
const possessionExit = el("possession-exit");
const pranaMeter = el("prana-meter");
const possessionPad = el("possession-pad");
const possessionButtons = [...possessionPad.querySelectorAll("[data-impulse]")];
const impulseDescriptions = {
  look: t("Осмотреться в поисках находок."),
  inspect: t("Рассмотреть предмет или заговорить с человеком рядом."),
  unwind: t("Передохнуть."),
  hunt: t("Выйти из тела. Герой бросится за врагом."),
};
const impulseCosts = {look: 5, inspect: 4, unwind: 6, hunt: 8};
const possessionHints = new Map([possessionToggle, possessionExit, ...possessionButtons].map(button => [
  button, {button: button.parentElement, badge: button.parentElement, trigger: button,
    above: possessionPad.contains(button) ? possessionPad : null, details: {}},
]));

function renderPossession(snapshot) {
  const mode = snapshot.possession;
  const yours = Boolean(mode?.yours);
  const blocked = possessionBusy || requestBusy ? t("Подождите") : yours ? ""
    : mode?.active ? t("Вселение открыто в другой вкладке")
    : mode?.entry_block || "";
  possessionToggle.setAttribute("aria-pressed", yours);
  possessionToggle.disabled = Boolean(blocked);
  const action = yours ? t("Выйти из тела") : t("Вселиться");
  possessionToggle.setAttribute("aria-label", action);
  possessionToggle.removeAttribute("title");
  possessionEye.hidden = yours;
  possessionExitIcon.toggleAttribute("hidden", !yours);
  possessionHints.get(possessionToggle).details = {
    name: action, description: blocked || (yours ? t("Вернуться к внешней камере.") : t("Посмотреть глазами героя.")),
  };
  possessionExit.disabled = Boolean(blocked) || !yours;
  if (yours) possessionHints.get(possessionExit).details = possessionHints.get(possessionToggle).details;
  pranaMeter.title = yours ? t("Прана расходуется, пока вы в теле героя") : t("Стоимость знака — 25 праны");
  el("hero-dream").toggleAttribute("data-possessed", yours);
  el("hero-dream").toggleAttribute("data-sleeping", yours && mode.sleeping);
  const intoxication = el("intoxication-view");
  const intoxicationLevel = yours && !mode.sleeping && !el("scene").hidden ? snapshot.intoxication || 0 : 0;
  intoxication.hidden = intoxicationLevel < 1;
  intoxication.parentElement.style.setProperty("--intoxication-blur", `${intoxicationLevel * 0.85}px`);
  intoxication.toggleAttribute("data-still", lessMotion.checked);
  el("location").toggleAttribute("data-possessed", yours);
  possessionPad.hidden = !yours;
  el("mobile-pad").hidden = yours;
  if (yours && mobileInfluence.getAttribute("aria-expanded") === "true") setMobileInfluence(false);
  for (const button of possessionButtons) {
    const id = button.dataset.impulse;
    const entry = mode?.impulses?.[id];
    const availability = possessionBusy ? "busy" : entry?.state || "unavailable";
    const cost = t`${entry?.cost ?? impulseCosts[id]} праны`;
    button.disabled = !yours || availability !== "ready";
    button.parentElement.dataset.state = availability;
    const hint = possessionHints.get(button);
    hint.details = {name: button.dataset.label, description: impulseDescriptions[id],
      remaining: cost};
    if (button.disabled && tooltipEffect === hint && !effectTooltipPinned) closeEffectTooltip();
  }
  if (tooltipEffect?.above && !yours) closeEffectTooltip();
}

let impulseResultSeq = 0;
let impulseResultTimer;
const postcardStorage = "hero-remote-postcards";
let postcards = {};
try { postcards = JSON.parse(localStorage.getItem(postcardStorage)) || {}; } catch {}
function postcardKey(sequence) {
  return JSON.stringify([state?.seed, state?.name, sequence]);
}
function attachPostcard(row, event) {
  if (event.kind !== "possession_impulse" || !event.details?.postcard) return;
  const image = event.details.postcard.asset || postcards[postcardKey(event.seq)];
  if (!image || row.querySelector(".journal-postcard")?.getAttribute("src") === image) return;
  const photo = document.createElement("img");
  photo.className = "journal-postcard";
  photo.loading = "lazy";
  photo.alt = t("Открытка глазами героя");
  photo.src = image;
  row.querySelector(".journal-postcard")?.remove();
  row.append(photo);
}
function renderImpulseResult(snapshot) {
  const event = [...(snapshot.events || [])].reverse().find(event => event.kind === "possession_impulse");
  if (!event || event.seq <= impulseResultSeq || !event.details?.label) return;
  impulseResultSeq = event.seq;
  if (snapshot.tick - event.tick > 8 * TICKS_PER_SECOND) return;
  const result = el("impulse-result");
  result.textContent = t(event.details.label);
  result.hidden = false;
  clearTimeout(impulseResultTimer);
  impulseResultTimer = setTimeout(() => { result.hidden = true; }, 5500);
}

function drawCooldowns(now) {
  const tick = displayTick(now);
  const sign = Math.max(0, Math.min(1, (state.sign_ready_tick - tick) /
    (state.sign_cooldown_ticks ?? 10 * TICKS_PER_SECOND)));
  if (sign !== drawnCooldown) {
    drawnCooldown = sign;
    influence.style.setProperty("--sign-cooldown", `${sign}turn`);
  }
  const healing = Math.max(0, Math.min(1, ((state.healing_ready_tick ?? tick) - tick) /
    Math.max(1, state.healing_cooldown_ticks ?? 60 * TICKS_PER_SECOND)));
  if (healing !== drawnHealingCooldown) {
    drawnHealingCooldown = healing;
    backpackItems.style.setProperty("--healing-cooldown", `${healing * 100}%`);
  }
}

const activeEffects = el("active-effects");
const effectTooltip = el("effect-tooltip");
const effectTooltipName = el("effect-tooltip-name");
const effectTooltipDescription = el("effect-tooltip-description");
const effectTooltipMeta = el("effect-tooltip-meta");
let tooltipEffect;
let effectTooltipPinned = false;
let effectTooltipHideTimer;

function closeEffectTooltip() {
  clearTimeout(effectTooltipHideTimer);
  (tooltipEffect?.trigger || tooltipEffect?.button)?.removeAttribute("aria-describedby");
  tooltipEffect = undefined;
  effectTooltipPinned = false;
  effectTooltip.hidden = true;
}

function positionStatusTooltip(button, viewWidth, viewHeight) {
  const frame = activeEffects.getBoundingClientRect();
  const margin = 8;
  const gap = 6;
  const availableLeft = frame.left - gap - margin;
  if (availableLeft >= 150) {
    effectTooltip.style.maxWidth = `${availableLeft}px`;
    effectTooltip.style.maxHeight = `${viewHeight - margin * 2}px`;
    const top = Math.max(margin, Math.min(button.getBoundingClientRect().top,
      viewHeight - effectTooltip.offsetHeight - margin));
    effectTooltip.style.left = `${frame.left - effectTooltip.offsetWidth - gap}px`;
    effectTooltip.style.top = `${top}px`;
    return;
  }
  const below = viewHeight - frame.bottom - gap - margin;
  const above = frame.top - gap - margin;
  const useBelow = below >= above;
  effectTooltip.style.maxHeight = `${Math.max(0, useBelow ? below : above)}px`;
  const left = Math.max(margin, Math.min(frame.right - effectTooltip.offsetWidth,
    viewWidth - effectTooltip.offsetWidth - margin));
  effectTooltip.style.left = `${left}px`;
  effectTooltip.style.top = `${useBelow ? frame.bottom + gap : frame.top - effectTooltip.offsetHeight - gap}px`;
}

function positionEffectTooltip() {
  const {button, badge, details, above: panel} = tooltipEffect;
  if (badge.hidden || !badge.isConnected || !button.getClientRects().length) {
    closeEffectTooltip();
    return;
  }
  const {name, description, source, remaining} = details;
  effectTooltipName.textContent = t(name);
  effectTooltipDescription.textContent = t(description);
  effectTooltipMeta.replaceChildren();
  if (source) {
    const origin = document.createElement("span");
    origin.className = "effect-origin";
    const label = document.createElement("span");
    label.className = "visually-hidden";
    label.textContent = t("Источник") + " ";
    origin.append(sheetIcon("source"), label, t(source));
    effectTooltipMeta.append(origin);
  }
  if (remaining) effectTooltipMeta.append(source ? " · " + remaining : remaining);
  effectTooltip.dataset.kind = badge.dataset.kind;
  effectTooltip.dataset.tone = badge.dataset.tone;
  effectTooltip.hidden = false;
  effectTooltip.style.maxWidth = "";
  const {clientWidth: viewWidth, clientHeight: viewHeight} = document.documentElement;
  if (activeEffects.contains(badge)) {
    positionStatusTooltip(button, viewWidth, viewHeight);
    return;
  }
  const anchor = (panel || button).getBoundingClientRect();
  const margin = 8;
  const gap = 5;
  effectTooltip.style.maxHeight = panel ? `${Math.max(0, anchor.top - gap - margin)}px` : "";
  const {offsetWidth: width, offsetHeight: height} = effectTooltip;
  const left = Math.max(margin, Math.min(panel ? anchor.right - width : anchor.left, viewWidth - width - margin));
  const below = anchor.bottom + gap;
  const above = anchor.top - gap - height;
  const top = !panel && below + height <= viewHeight - margin ? below : Math.max(margin, above);
  effectTooltip.style.left = `${left}px`;
  effectTooltip.style.top = `${top}px`;
}

function showEffectTooltip(entry) {
  clearTimeout(effectTooltipHideTimer);
  if (tooltipEffect !== entry) {
    (tooltipEffect?.trigger || tooltipEffect?.button)?.removeAttribute("aria-describedby");
    tooltipEffect = entry;
    effectTooltipPinned = false;
  }
  positionEffectTooltip();
  (entry.trigger || entry.button).setAttribute("aria-describedby", effectTooltip.id);
}

function hideEffectTooltipAfterPointerLeaves() {
  if (!tooltipEffect || effectTooltipPinned || (tooltipEffect.trigger || tooltipEffect.button).matches(":focus-visible")) return;
  clearTimeout(effectTooltipHideTimer);
  effectTooltipHideTimer = setTimeout(closeEffectTooltip, 180);
}

effectTooltip.addEventListener("pointerenter", () => clearTimeout(effectTooltipHideTimer));
effectTooltip.addEventListener("pointerleave", hideEffectTooltipAfterPointerLeaves);
document.addEventListener("pointerdown", event => {
  if (tooltipEffect && !tooltipEffect.button.contains(event.target) && !effectTooltip.contains(event.target)) {
    closeEffectTooltip();
  }
});
window.addEventListener("resize", () => {
  if (tooltipEffect) positionEffectTooltip();
});
activeEffects.addEventListener("scroll", () => {
  if (tooltipEffect && activeEffects.contains(tooltipEffect.badge)) positionEffectTooltip();
});

function effectBadge(icon, kind) {
  const badge = document.createElement("li");
  badge.className = "active-effect";
  badge.dataset.kind = kind;
  badge.dataset.tone = kind === "curse" ? "debuff" : "buff";
  badge.hidden = true;
  const button = document.createElement("button");
  button.className = "effect-trigger";
  button.type = "button";
  const pictogram = document.createElement("span");
  pictogram.className = "effect-icon";
  pictogram.append(sheetIcon(icon));
  const counter = document.createElement("span");
  counter.className = "effect-remaining";
  counter.setAttribute("aria-hidden", "true");
  const label = document.createElement("span");
  label.className = "effect-name";
  button.append(pictogram, label, counter);
  badge.append(button);
  activeEffects.append(badge);
  const entry = {badge, button, counter, label};
  button.addEventListener("pointerenter", event => {
    if (event.pointerType !== "touch") showEffectTooltip(entry);
  });
  button.addEventListener("pointerleave", () => {
    if (tooltipEffect === entry) hideEffectTooltipAfterPointerLeaves();
  });
  button.addEventListener("focus", () => {
    if (button.matches(":focus-visible")) showEffectTooltip(entry);
  });
  button.addEventListener("blur", () => {
    if (tooltipEffect === entry && !button.matches(":hover") && !effectTooltip.matches(":hover")) {
      closeEffectTooltip();
    }
  });
  button.addEventListener("click", () => {
    if (tooltipEffect === entry && effectTooltipPinned) closeEffectTooltip();
    else {
      showEffectTooltip(entry);
      effectTooltipPinned = true;
    }
  });
  return entry;
}

const signBadges = [
  ["ward", t("Оберег героя"), t("по герою"), "shield", "blessing"],
  ["foe_exposed", t("Противник уязвим"), t("по противнику"), "sword", "blessing"],
  ["frailty", t("Уязвимость героя"), t("по герою"), "frailty", "curse"],
  ["foe_barrier", t("Оберег противника"), t("по противнику"), "shield", "curse"],
  ["headwind", t("Встречный ветер"), t("Задерживает героя на месте, пока действует знак."), "wind", "curse"],
].map(([id, name, description, icon, kind]) => Object.assign(effectBadge(icon, kind), {id, name, description}));
const effectIcons = {
  tipsy: "mug", drunk: "mug", legless: "mug", full: "meal",
  rested: "moon", broken_sleep: "moon", sleepless: "moon", night_fatigue: "moon",
  sunny: "sun", storm_fear: "storm", soaked: "drop", dungeon_chill: "drop",
};
const statusBadges = new Map();
const moreEffects = document.createElement("li");
moreEffects.className = "active-effect-more";
moreEffects.hidden = true;
const moreEffectsButton = document.createElement("button");
moreEffectsButton.type = "button";
moreEffects.append(moreEffectsButton);
activeEffects.append(moreEffects);
moreEffectsButton.addEventListener("click", event => {
  const firstHidden = activeEffects.querySelector(".active-effect[data-overflow] button");
  const expanded = activeEffects.toggleAttribute("data-expanded");
  limitEffectBadges();
  if (expanded && event.detail === 0) firstHidden?.focus();
  if (!expanded) activeEffects.scrollTop = 0;
});
updateMobileHud();

function limitEffectBadges() {
  const entries = [...activeEffects.querySelectorAll(".active-effect:not([hidden])")];
  const limit = document.documentElement.hasAttribute("data-mobile-hud") ? 3 : 5;
  const overflow = Math.max(0, entries.length - limit);
  if (!overflow) activeEffects.removeAttribute("data-expanded");
  const expanded = activeEffects.hasAttribute("data-expanded");
  entries.forEach((entry, index) => entry.toggleAttribute("data-overflow", !expanded && index >= limit));
  moreEffects.hidden = !overflow;
  moreEffectsButton.textContent = expanded ? "" : `+${overflow}`;
  moreEffectsButton.setAttribute("aria-expanded", String(expanded));
  moreEffectsButton.setAttribute("aria-label", expanded ? t("Свернуть эффекты") : t`Показать все эффекты (${entries.length})`);
  if (activeEffects.lastElementChild !== moreEffects) activeEffects.append(moreEffects);
  if (tooltipEffect?.badge.hasAttribute("data-overflow")) closeEffectTooltip();
}

function effectTime(seconds) {
  if (seconds < 60) return t`${seconds} с`;
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

function updateEffectBadge(entry, count, details, level) {
  entry.details = details;
  entry.badge.hidden = false;
  entry.counter.hidden = !count;
  if (entry.counter.textContent !== count) entry.counter.textContent = count;
  const name = [details.name, ["", "Ⅰ", "Ⅱ", "Ⅲ"][level]].filter(Boolean).join(" ");
  if (entry.label.textContent !== name) {
    entry.label.textContent = name;
    entry.button.setAttribute("aria-label", name);
  }
}

function renderActiveEffects(snapshot) {
  for (const entry of signBadges) {
    const {id, name, description, badge} = entry;
    const timed = id === "headwind";
    const remaining = timed
      ? Math.ceil((snapshot.sign_wait_until - snapshot.tick) / TICKS_PER_SECOND)
      : snapshot.sign_effects?.[id];
    badge.hidden = !(remaining > 0);
    if (badge.hidden) continue;
    const count = timed ? effectTime(remaining) : `×${remaining}`;
    const modifier = snapshot.sign_modifiers?.[id] ?? 0;
    const effectDescription = timed ? description
      : t`Урон следующих попаданий ${description} ${modifier > 0 ? "+" : "−"}${Math.abs(modifier)}.`;
    updateEffectBadge(entry, count, {name, description: effectDescription, source: t("Божественный знак"),
      remaining: timed ? t`Осталось ${count}` : t`Осталось попаданий — ${remaining}`});
  }
  const companionSkills = (snapshot.party || []).filter(member => member.buff?.id).map(member => ({
    ...member.buff, kind: "blessing", source: member.name, expires_tick: null, inactive: true,
  }));
  const rage = snapshot.rage?.until_tick > snapshot.tick ? [{
    id: "rage", name: t("Ярость"), description: t("Герой только нападает. Урон обеих сторон повышен."),
    icon: "sword", kind: "blessing", tone: "neutral", source: t("Охота"), expires_tick: snapshot.rage.until_tick,
  }] : [];
  const shown = new Set();
  for (const effect of [...(snapshot.status_effects || []), ...rage, ...companionSkills]) {
    if (shown.has(effect.id)) continue;
    const permanent = effect.expires_tick === null;
    const remaining = permanent ? 0 : Math.ceil((effect.expires_tick - snapshot.tick) / TICKS_PER_SECOND);
    if (!permanent && remaining <= 0) continue;
    shown.add(effect.id);
    if (!statusBadges.has(effect.id)) {
      statusBadges.set(effect.id, effectBadge(effectIcons[effect.id] || effect.icon || "spark", effect.kind));
    }
    const entry = statusBadges.get(effect.id);
    entry.badge.dataset.tone = effect.tone || (effect.kind === "curse" ? "debuff" : "buff");
    entry.badge.toggleAttribute("data-inactive", Boolean(effect.inactive));
    const count = permanent ? "" : effectTime(remaining);
    updateEffectBadge(entry, count, {
      name: effect.name, description: effect.description, source: effect.source,
      remaining: effect.inactive ? t("Действует в бою")
        : permanent ? t("Постоянный эффект") : t`Осталось ${count}`,
    }, effect.level);
  }
  for (const [id, {badge}] of statusBadges) {
    if (shown.has(id)) continue;
    badge.remove();
    statusBadges.delete(id);
  }
  limitEffectBadges();
  activeEffects.hidden = !shown.size && signBadges.every(({badge}) => badge.hidden);
  if (tooltipEffect) positionEffectTooltip();
}

const classMarks = ["class-tank", "class-mage", "class-trickster", "class-healer", "class-hunter"];
const godMarks = {
  helpful: ["sun", "Благосклонный"], harsh: ["storm", "Суровый"],
  mixed: ["moon", "Переменчивый"], unknown: ["spark", "Характер ещё неясен"],
};

function renderCombatPool(resource) {
  const pool = el("combat-pool");
  pool.hidden = !resource;
  if (!resource) return;
  if (pool.dataset.kind !== resource.kind) {
    pool.dataset.kind = resource.kind;
    el("combat-pool-icon").replaceChildren(sheetIcon(resource.kind === "mana" ? "gem" : "sword"));
  }
  const label = t(combatPoolNames[resource.kind]);
  const value = `${resource.current} / ${resource.max}`;
  const meter = el("combat-pool-meter");
  meter.max = resource.max;
  meter.value = resource.current;
  meter.setAttribute("aria-label", label);
  meter.setAttribute("aria-valuetext", value);
  pool.title = `${label} ${value}`;
  el("combat-pool-value").textContent = value;
}

function renderCharacterFrame(frame, character) {
  const part = selector => frame.querySelector(selector);
  renderHeroPortrait(part(".portrait"), character);
  const name = part(".hero-stats h3");
  name.textContent = name.title = character.name;
  const classIcon = part(".hero-class-icon");
  classIcon.replaceChildren(sheetIcon(classMarks[character.class_icon] ?? "profile"));
  classIcon.dataset.classIcon = character.class_icon ?? "";
  const specialization = part(".hero-specialization");
  const patron = part(".hero-patron");
  patron.hidden = !character.god_name;
  if (character.god_name) {
    const disposition = Object.hasOwn(godMarks, character.god_disposition) ? character.god_disposition : "unknown";
    if (patron.dataset.disposition !== disposition) {
      const [icon, label] = godMarks[disposition];
      patron.dataset.disposition = disposition;
      part(".hero-patron-icon").replaceChildren(sheetIcon(icon));
      patron.title = t(label);
    }
    part(".hero-patron-name").textContent = character.god_name;
  }
  specialization.textContent = specialization.title = t(character.class) || t("Без класса");
  const level = part(".hero-level");
  level.textContent = character.level;
  level.title = t`Уровень ${character.level}`;
  const health = part(".health meter");
  health.max = character.max_hp;
  health.value = character.hp;
  part(".health span").textContent = `${character.hp} / ${character.max_hp}`;
  const experience = part(".hero-experience meter");
  const threshold = character.next_level_xp;
  experience.max = threshold ?? 1;
  experience.value = threshold == null ? experience.max : character.xp;
  experience.setAttribute("aria-label", threshold == null
    ? t("Достигнут максимальный уровень")
    : t("Опыт до следующего уровня"));
  const xpFormat = threshold >= 10_000_000 ? largeExperience : experienceFormat;
  const experienceValue = threshold == null
    ? t("Макс. уровень") : `${xpFormat.format(character.xp)} / ${xpFormat.format(threshold)}`;
  experience.title = t`Опыт · ${experienceValue}`;
  experience.setAttribute("aria-valuetext", experienceValue);
}

function gameTime(tick, {dawn_hour, day_cycle_ticks}) {
  const minutesPerDay = 24 * 60;
  const elapsedMinutes = Math.floor((tick % day_cycle_ticks) * minutesPerDay / day_cycle_ticks);
  const minutes = ((dawn_hour * 60 + elapsedMinutes) % minutesPerDay + minutesPerDay) % minutesPerDay;
  return Number.isFinite(minutes) ? [Math.floor(minutes / 60), minutes % 60]
    .map(value => String(value).padStart(2, "0")).join(":") : "";
}

function renderMapClock(snapshot) {
  const {tick, is_night} = snapshot;
  el("map-clock").toggleAttribute("data-night", Boolean(is_night));
  el("map-clock-tooltip").textContent = `${is_night ? t("Ночь") : t("День")} · ${gameTime(tick, snapshot)}`;
}

const dialoguePortrait = el("dialogue-portrait");

function renderSceneDialogue(snapshot) {
  const scene = snapshot.conversation;
  const conversation = scene && spokenDialogue?.seq === scene.seq
    ? spokenDialogue : scene ?? snapshot.reaction ?? snapshot.ambient_dialogue;
  const receipt = snapshot.trade_receipt;
  const trade = scene?.trade_items?.length && scene.seq >= (receipt?.seq ?? 0)
    ? {...scene, line: conversation.line}
    : receipt && (!conversation || receipt.seq > conversation.seq) ? receipt : null;
  renderTradeReceipt(snapshot, trade);
  const panel = el("scene-dialogue");
  panel.hidden = Boolean(trade) || !conversation?.line;
  if (panel.hidden) return;

  const {npc: id, seq, line, speaker, speaker_name: speakerName, speaker_role: speakerRole} = conversation;
  const ownHero = id === "hero";
  const adventurer = [...(snapshot.party || []), ...(snapshot.guild_adventurers || []),
    ...(snapshot.shared_actors || [])].find(actor => actor.id === id);
  const npc = [...(snapshot.npcs || []), ...(snapshot.extras || [])].find(actor => actor.id === id);
  const look = ownHero ? snapshot : adventurer ?? npc?.look ?? snapshot.street_looks?.[id];
  const level = ownHero ? snapshot.hero.level : adventurer?.level;
  const icon = ownHero ? snapshot.hero_class_icon : adventurer?.class_icon;
  const className = ownHero ? snapshot.hero_class : adventurer?.class;

  setDecodedImage(dialoguePortrait, speakerPortrait(look));
  el("dialogue-speaker").textContent = ownHero ? snapshot.name : adventurer?.name ?? speakerName ?? speaker;
  const role = el("dialogue-role");
  role.textContent = t(speakerRole) ?? "";
  role.hidden = !speakerRole;
  el("dialogue-character").hidden = level == null && !speakerRole;
  const classBadge = el("dialogue-class");
  classBadge.hidden = level == null;
  classBadge.replaceChildren(sheetIcon(classMarks[icon] ?? "profile"));
  classBadge.title = t(className) || t("Без класса");
  classBadge.setAttribute("aria-label", classBadge.title);
  const levelBadge = el("dialogue-level");
  levelBadge.hidden = level == null;
  levelBadge.textContent = level == null ? "" : t`${level} ур.`;

  const message = el("dialogue-line");
  const key = `${id}:${seq}`;
  const displayLine = t(line);
  if (message.textContent !== displayLine || panel.dataset.message !== key) {
    message.textContent = displayLine;
    el("scene-dialogue-scroll").scrollTop = 0;
    panel.dataset.message = key;
  }

}

const festivalPreview = new URLSearchParams(location.search).get("season");
const festivalNames = {harvest: t("Праздник урожая"), fair: t("Ярмарка чужих грузов"),
  ship: t("Прибытие корабля"), cards: t("Ночной турнир по картам")};
const mapWeather = {
  clear: [t("Ясно"), "weather-clear"], cloudy: [t("Облачно"), "weather-cloud"],
  rain: [t("Дождь"), "weather-rain"], fog: [t("Туман"), "weather-fog"], storm: [t("Гроза"), "storm"],
};
const weatherDialog = el("weather-dialog");
const mapWeatherButton = el("map-weather-open");
const weatherWidget = el("map-weather");
mapWeatherButton.addEventListener("pointermove", () => {
  if (!weatherDialog.open) weatherWidget.removeAttribute("data-suppress-popup");
});
mapWeatherButton.addEventListener("blur", () => {
  if (!weatherDialog.open) weatherWidget.removeAttribute("data-suppress-popup");
});
mapWeatherButton.addEventListener("click", () => {
  if (!state || !shownFestival(state)) return;
  for (const panel of hudPanels) panel.open = false;
  closeJournal(false);
  closeStatusTooltip();
  closeEffectTooltip();
  renderWeatherCard(state);
  weatherWidget.setAttribute("data-suppress-popup", "");
  weatherDialog.showModal();
});
const honorDialog = el("honor-dialog");
const honorProfile = el("honor-profile");
const honorModel = el("honor-profile-model");
const honorDrag = el("honor-profile-drag");
const honorPortrait = el("honor-profile-portrait");
const honorMedals = ["gold", "silver", "bronze"];
const honorDay = new Intl.PluralRules(gameLocale);
let honorSeason = "current";
let honorRowsKey = "";
let honorSelection;
let honorLook;
let honorAngle = -.3;
let honorModelTimer;
let honorRevision = 0;

function shownFestival(snapshot) {
  return Object.hasOwn(festivalNames, festivalPreview)
    ? {id: festivalPreview, title: festivalNames[festivalPreview], description: t("Предпросмотр оформления.")}
    : snapshot.festival;
}

function renderMapWeather(snapshot) {
  const festival = shownFestival(snapshot);
  const weather = snapshot.surface_clock?.weather ?? snapshot.weather?.kind;
  const [name, icon] = mapWeather[weather] ?? [t("Погода неизвестна"), "weather-cloud"];
  el("map-weather-icon").setAttribute("href", `/art/sheet-icons.svg?v=${snapshot.client_version}#${icon}`);
  el("map-weather-name").textContent = name;
  const event = el("map-weather-festival");
  event.textContent = t(festival?.title) ?? "";
  event.hidden = !festival;
  el("map-weather").toggleAttribute("data-festival", Boolean(festival));
  mapWeatherButton.setAttribute("aria-disabled", String(!festival));
  mapWeatherButton.setAttribute("aria-label", festival ? t`О событии «${festival.title}»` : t("Текущая погода"));
  if (festival) {
    mapWeatherButton.setAttribute("aria-haspopup", "dialog");
    mapWeatherButton.setAttribute("aria-controls", "weather-dialog");
  } else {
    mapWeatherButton.removeAttribute("aria-haspopup");
    mapWeatherButton.removeAttribute("aria-controls");
  }
  if (weatherDialog.open) {
    if (festival) renderWeatherCard(snapshot);
    else weatherDialog.close();
  }
}

function renderWeatherCard(snapshot) {
  const festival = shownFestival(snapshot);
  const weather = snapshot.surface_clock?.weather ?? snapshot.weather?.kind;
  const weatherName = mapWeather[weather]?.[0] ?? t("Погода неизвестна");
  const art = el("weather-card-art");
  const src = assetUrl(`/art/events/${festival.id}.webp`);
  if (art.getAttribute("src") !== src) art.src = src;
  el("weather-card-kicker").textContent = t`Событие сезона · ${weatherName}`;
  el("weather-card-title").textContent = t(festival.title);
  el("weather-card-story").textContent = t(festival.story ?? festival.description);
  el("weather-card-benefits").hidden = !festival.benefit;
  el("weather-card-benefit").textContent = festival.benefit ?? "";
  el("weather-card-event-meta").hidden = !festival.place;
  el("weather-card-place").textContent = festival.place ?? "";
  const quest = festival.quest;
  const questLine = el("weather-card-quest");
  questLine.hidden = !quest;
  questLine.textContent = quest ? t`Поручение «${t(quest.title)}» · с ${quest.level}-го уровня${quest.place !== festival.place
    ? ` · ${t(quest.place)}` : ""}` : "";
}

function renderHonor(snapshot) {
  if (!honorDialog.open) return;
  const festival = shownFestival(snapshot);
  if (festival) {
    banner.textContent = t(festival.title);
    el("honor-festival-title").textContent = t(festival.title);
    el("honor-festival-note").textContent = t(festival.description);
  }
  el("honor-festival").hidden = !festival;
  const board = snapshot.honor;
  const panel = honorSeason === "previous" ? board?.previous : board;
  el("honor-season-title").textContent = panel ? t`Сезон ${panel.number}` : t("Прошлый сезон");
  const note = el("honor-season-note");
  const days = panel?.days_left;
  const dayLabel = gameLanguage === "en" ? {one: "day", other: "days"}
    : {one: "день", few: "дня", many: "дней", other: "дня"};
  note.textContent = panel?.prize ? t`Награда победителю · ${panel.prize} зол.`
    : days ? t`До конца ${days} ${dayLabel[honorDay.select(days)]}` : "";
  note.hidden = !note.textContent;

  const rows = panel?.rows || [];
  const key = JSON.stringify([honorSeason, board?.self, rows]);
  if (honorRowsKey === key) return;
  honorRowsKey = key;
  const list = el("honor-rows");
  const focused = list.contains(document.activeElement) && document.activeElement.dataset.honorActor;
  list.replaceChildren(...rows.map((participant, index) => {
    const {id, name, points} = participant;
    const row = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.honorActor = id;
    button.setAttribute("aria-haspopup", "dialog");
    button.setAttribute("aria-controls", "honor-profile");
    button.setAttribute("aria-label", t`${index + 1}-е место. ${name}. Очки: ${points}`);
    const rank = document.createElement("span");
    rank.className = "honor-rank";
    rank.setAttribute("aria-hidden", "true");
    if (honorMedals[index]) {
      const medal = document.createElement("img");
      medal.src = assetUrl(`/art/honor/${honorMedals[index]}.webp`);
      medal.alt = "";
      medal.width = medal.height = 36;
      rank.append(medal);
    } else {
      rank.textContent = index + 1;
    }
    const label = document.createElement("span");
    label.className = "honor-name";
    label.textContent = name;
    if (id === board?.self) {
      button.setAttribute("aria-current", "true");
      const you = document.createElement("small");
      you.textContent = t("Вы");
      label.append(you);
    }
    const score = document.createElement("span");
    score.className = "honor-score";
    score.textContent = points;
    const arrow = document.createElement("span");
    arrow.className = "honor-arrow";
    arrow.setAttribute("aria-hidden", "true");
    button.append(rank, label, score, arrow);
    button.addEventListener("click", () => openHonorProfile(participant, index + 1));
    row.append(button);
    return row;
  }));
  el("honor-columns").hidden = rows.length === 0;
  el("honor-empty").hidden = rows.length > 0;
  if (focused) [...list.querySelectorAll("button")].find(button => button.dataset.honorActor === focused)?.focus();
}

function openHonor() {
  if (!state || honorDialog.open) return;
  for (const panel of hudPanels) panel.open = false;
  honorDialog.showModal();
  renderHonor(state);
}

el("honor-open").addEventListener("click", openHonor);
for (const button of honorDialog.querySelectorAll("[data-honor-season]")) {
  button.addEventListener("click", () => {
    honorSeason = button.dataset.honorSeason;
    for (const item of honorDialog.querySelectorAll("[data-honor-season]")) {
      item.setAttribute("aria-pressed", String(item === button));
    }
    if (state) renderHonor(state);
  });
}

function syncHonorModel() {
  window.heroRemoteHonor = honorProfile.open && honorLook && !document.hidden
    ? JSON.stringify({...honorLook, revision: honorRevision, angle: honorAngle, still: reducedMotion.matches || lessMotion.checked,
      less_motion: lessMotion.checked}) : "";
}

function setHonorProfileStatus(message) {
  const status = el("honor-profile-status");
  status.textContent = message;
  status.hidden = !message;
}

async function openHonorProfile({id, name, points}, place) {
  const selection = {id, season: honorSeason};
  honorSelection = selection;
  honorRevision += 1;
  el("honor-profile-title").textContent = name;
  el("honor-profile-rank").textContent = t`${place}-е место · ${points} очк.`;
  const preview = id === state?.honor?.self ? state : state?.guild_adventurers?.find(member => member.id === id);
  setDecodedImage(honorPortrait, speakerPortrait(preview));
  el("honor-profile-view").hidden = false;
  for (const element of ["honor-profile-class", "honor-profile-stats", "honor-profile-archived"]) {
    el(element).hidden = true;
  }
  setHonorProfileStatus(t("Загружаем карточку…"));
  honorProfile.showModal();
  try {
    const entry = await api(`/api/honor/${encodeURIComponent(id)}?previous=${selection.season === "previous"}`);
    if (honorSelection !== selection || !honorProfile.open) return;
    el("honor-profile-rank").textContent = t`${entry.place}-е место · ${entry.points} очк.`;
    const {profile} = entry;
    if (!profile) {
      setHonorProfileStatus(t("В сезонной записи сохранились имя, место и очки."));
      return;
    }
    const summary = el("honor-profile-class");
    summary.textContent = [profile.class || profile.kind, t`${profile.level} ур.`].join(" · ");
    const god = profile.god_name ?? preview?.god_name;
    if (god) summary.textContent += " · " + god;
    summary.hidden = false;
    el("honor-profile-archived").hidden = !entry.archived;
    const stats = el("honor-profile-stats");
    const facts = [
      {label: t("Здоровье"), points: `${profile.hp} / ${profile.max_hp}`}, ...profile.aptitudes,
    ];
    stats.replaceChildren(...facts.map(({label, points}, index) => {
      const row = document.createElement("div");
      const term = document.createElement("dt");
      const value = document.createElement("dd");
      const [icon, art] = index ? aptitudeEffects[index - 1] : ["heal", ""];
      term.append(itemPicture(icon, art, "skills"), label);
      value.textContent = points;
      row.append(term, value);
      return row;
    }));
    stats.hidden = false;
    honorLook = {...profile.look, level: profile.level};
    honorAngle = -.3;
    setDecodedImage(honorPortrait, speakerPortrait(honorLook));
    el("honor-profile-view").hidden = false;
    setHonorProfileStatus("");
    if (creatorViewUrl) {
      syncHonorModel();
      honorModel.hidden = false;
      if (!honorModel.hasAttribute("src")) honorModel.src = `${creatorViewUrl}profile/?honor`;
      honorModelTimer = setTimeout(() => setHonorProfileStatus(t("Модель не загрузилась.")), 90000);
    }
  } catch {
    if (honorSelection === selection && honorProfile.open) setHonorProfileStatus(t("Не удалось открыть карточку."));
  }
}

honorProfile.addEventListener("close", () => {
  clearTimeout(honorModelTimer);
  const actor = honorSelection?.id;
  honorSelection = honorLook = null;
  syncHonorModel();
  honorDrag.hidden = honorModel.hidden = true;
  el("honor-profile-view").removeAttribute("data-ready");
  [...el("honor-rows").querySelectorAll("button")].find(button => button.dataset.honorActor === actor)?.focus();
});
honorDialog.addEventListener("close", () => { honorModel.removeAttribute("src"); });
enablePreviewRotation(honorDrag, amount => { honorAngle += amount; syncHonorModel(); });
document.addEventListener("visibilitychange", syncHonorModel);
lessMotion.addEventListener("change", syncHonorModel);
window.addEventListener("message", event => {
  if (event.origin !== location.origin || event.source !== honorModel.contentWindow ||
      event.data?.type !== "hero-remote-honor-ready" || event.data.revision !== honorRevision || !honorProfile.open) return;
  clearTimeout(honorModelTimer);
  setDecodedImage(honorPortrait, null);
  honorDrag.hidden = false;
  el("honor-profile-view").setAttribute("data-ready", "");
  setHonorProfileStatus("");
});

function updateSceneSnapshot(snapshot) {
  if (!creatorViewUrl) return;
  window.heroRemoteSnapshot = JSON.stringify({
    ...snapshot, language: gameLanguage, festival: shownFestival(snapshot),
    enemy_names: Object.fromEntries(Object.entries(snapshot.enemy_names ?? {}).map(([id, name]) => [id, t(name)])),
    less_motion: lessMotion.checked, combat_blood: combatBlood.checked,
  });
}

const digestDialog = el("absence-digest");
const digestTooltip = el("digest-reference");
const digestDate = new Intl.DateTimeFormat(gameLocale, {day: "numeric", month: "long", year: "numeric"});
let shownDigest;
let digestReference;
let worldTarget = "";

function syncTargetPreview() {
  const storyTarget = digestReference?.part.kind === "enemy" && digestReference.part.id;
  const kind = storyTarget || worldTarget;
  window.heroRemoteTargetPreview = targetPortraits.has(kind) ? "" : kind;
}

function digestActor(part, snapshot) {
  const actor = part.id === "hero" ? {...snapshot, ...snapshot.hero, class: snapshot.hero_class}
    : [...(snapshot.party || []), ...(snapshot.guild_adventurers || []), ...(snapshot.shared_actors || []),
      ...(snapshot.npcs || []), ...(snapshot.extras || [])]
      .find(person => part.id ? person.id === part.id : (person.name || person.speaker_name) === part.label);
  return actor;
}

function digestFacts(part, snapshot) {
  const stats = [];
  let art;
  let note;
  let label = part.label;
  if (part.kind === "actor") {
    const actor = digestActor(part, snapshot);
    label ||= actor?.name || actor?.speaker_name || actor?.label || t("Авантюрист");
    const source = speakerPortrait(actor?.look || actor);
    if (source) art = artwork("profile", source);
    if (actor?.class) stats.push(actor.class);
    if (actor?.god_name) stats.push(actor.god_name);
    if (actor?.level) stats.push(t`Ур. ${actor.level}`);
    if (actor?.hp != null) stats.push(t`Здоровье ${actor.hp}/${actor.max_hp}`);
  } else if (part.kind === "item") {
    const item = part.item;
    const icon = itemIcon(item.item, item);
    art = itemPicture(icon, itemArt(item.item, item, icon));
    if (item.slot && qualityNames[item.rarity]) stats.push(qualityNames[item.rarity]);
    stats.push(...itemStats(item).filter(pair => !String(pair[1]).startsWith("undefined"))
      .slice(0, 4).map(pair => pair.join(" ")));
    const property = item.special_properties?.[0];
    note = item.description || (property && propertyText(property));
  } else if (part.kind === "enemy") {
    art = targetPortraits.get(part.id);
    if (part.level) stats.push(t`Ур. ${part.level}`);
    if (part.hp != null) stats.push(t`Здоровье ${part.hp}`);
    if (part.attack != null) stats.push(t`Урон ${part.attack}`);
  } else if (part.kind === "festival") {
    if (Object.hasOwn(festivalNames, part.id)) art = assetUrl(`/art/events/${part.id}.webp`);
    if (part.place) stats.push(part.place);
    if (part.visitors != null) stats.push(t`Посетителей — ${part.visitors}`);
  } else if (part.kind === "place") {
    const place = snapshot.known_map?.nodes?.find(node => node.id === part.id);
    if (place?.zone === "dungeon") stats.push(t("Подземелье"));
    else if (place) stats.push(t("Окрестности Оракулова"));
  }
  return {label, art, stats, note};
}

function hideDigestReference() {
  if (!digestReference) return;
  digestReference.trigger.removeAttribute("aria-describedby");
  digestReference = null;
  digestTooltip.hidePopover();
  syncTargetPreview();
}

function showDigestReference(trigger, part, snapshot, pinned = false) {
  if (!digestDialog.open) return;
  if (digestReference?.trigger !== trigger) hideDigestReference();
  digestReference = {trigger, part, snapshot, pinned};
  const {label, art, stats, note} = digestFacts(part, snapshot);
  const picture = typeof art === "string" ? document.createElement("img") : art ||
    sheetIcon(part.kind === "enemy" ? "paw" : part.kind === "place" ? "lantern" : "party");
  if (typeof art === "string") {
    picture.src = art;
    picture.alt = "";
  }
  const title = document.createElement("strong");
  title.textContent = label;
  const details = document.createElement("div");
  details.append(title);
  for (const value of [stats.join(" · "), note].filter(Boolean)) {
    const line = document.createElement("p");
    line.textContent = value;
    details.append(line);
  }
  digestTooltip.replaceChildren(picture, details);
  if (!digestTooltip.matches(":popover-open")) digestTooltip.showPopover();
  trigger.setAttribute("aria-describedby", digestTooltip.id);
  const anchor = trigger.getBoundingClientRect();
  const {offsetWidth: width, offsetHeight: height} = digestTooltip;
  digestTooltip.style.left = `${Math.max(8, Math.min(anchor.left, document.documentElement.clientWidth - width - 8))}px`;
  digestTooltip.style.top = `${anchor.bottom + height + 14 <= innerHeight
    ? anchor.bottom + 6 : Math.max(8, anchor.top - height - 6)}px`;
  syncTargetPreview();
}

function appendDigestParts(container, parts, snapshot) {
  for (const part of parts) {
    if (typeof part === "string") {
      container.append(t(part));
      continue;
    }
    if (part.extra) {
      const detail = document.createElement("span");
      detail.className = "digest-extra";
      appendDigestParts(detail, part.extra, snapshot);
      container.append(detail);
      continue;
    }
    const trigger = document.createElement("a");
    trigger.href = "#digest-reference";
    trigger.className = "digest-reference";
    const actor = part.kind === "actor" && !part.label ? digestActor(part, snapshot) : null;
    trigger.textContent = (part.kind === "actor" ? part.label : t(part.label)) || actor?.name || actor?.speaker_name || t("Авантюрист");
    const show = (pinned = false) => showDigestReference(trigger, part, snapshot, pinned);
    trigger.addEventListener("pointerenter", event => { if (event.pointerType !== "touch") show(); });
    trigger.addEventListener("pointerleave", () => {
      if (digestReference?.trigger === trigger && !digestReference.pinned && !trigger.matches(":focus-visible")) hideDigestReference();
    });
    trigger.addEventListener("focus", () => { if (trigger.matches(":focus-visible")) show(); });
    trigger.addEventListener("blur", () => { if (digestReference?.trigger === trigger) hideDigestReference(); });
    trigger.addEventListener("click", event => {
      event.preventDefault();
      if (digestReference?.trigger === trigger && digestReference.pinned) hideDigestReference();
      else show(true);
    });
    container.append(trigger);
  }
}

function renderDigest(digest, snapshot) {
  if (!digest || digest.id === shownDigest || document.hidden) return;
  shownDigest = digest.id;
  hideDigestReference();
  el("absence-digest-duration").textContent = t`За ${digest.duration}`;
  const date = new Date(digest.published_at);
  const edition = el("absence-digest-date");
  edition.dateTime = date.toISOString();
  edition.textContent = digestDate.format(date);
  const lead = el("absence-digest-lead");
  lead.replaceChildren();
  appendDigestParts(lead, digest.lead, snapshot);
  el("absence-digest-stories").replaceChildren(...digest.stories.map(story => {
    const section = document.createElement("section");
    if (["expedition", "company", "town"].includes(story.kind)) {
      const engraving = document.createElement("img");
      engraving.className = "digest-engraving";
      engraving.src = assetUrl(`/art/gazette/${story.kind}.webp`);
      engraving.alt = "";
      engraving.width = 88;
      engraving.height = 60;
      section.append(engraving);
    }
    const title = document.createElement("h3");
    title.textContent = t(story.heading);
    const paragraph = document.createElement("p");
    appendDigestParts(paragraph, story.parts, snapshot);
    section.append(title, paragraph);
    return section;
  }));
  if (!digestDialog.open) digestDialog.showModal();
}

digestDialog.addEventListener("pointerdown", event => {
  if (!event.target.closest(".digest-reference")) hideDigestReference();
});
digestDialog.addEventListener("cancel", event => {
  if (digestReference) {
    event.preventDefault();
    hideDigestReference();
  }
});
digestDialog.addEventListener("close", () => {
  hideDigestReference();
  if (document.activeElement === document.body) el("hero-heading").focus();
  syncDialogue();
});
window.addEventListener("resize", hideDigestReference);

function render(snapshot) {
  if (state && snapshot.revision < state.revision) return;
  frameTime = performance.now();
  playEventAudio(state, snapshot);
  renderShowcase(snapshot, !state);
  renderImpulseResult(snapshot);
  state = snapshot;
  updateSceneSnapshot(snapshot);
  el("welcome").hidden = true;
  el("game").hidden = false;
  menuSoundButton.hidden = true;
  renderDigest(snapshot.digest, snapshot);
  syncDialogue();
  renderConversationThread(state);
  renderMarketAuction(state);
  renderHonor(state);
  renderArena(state);
  updateEventFeed(state.feed || [], state.events || []);
  status(state.paused ? t("Пауза") : t("Мир активен"), state.paused ? "idle" : "live");
  const hero = state.arena?.phase === "fight" ? {...state.hero,
    hp: state.arena.hero_hp ?? state.hero.hp, max_hp: state.arena.hero_max_hp ?? state.hero.max_hp} : state.hero;
  renderCharacterFrame(el("hero-card"), {
    ...hero, name: state.name, gender: state.gender, appearance: state.appearance,
    god_name: state.god_name, god_disposition: state.god_disposition,
    class: state.hero_class, class_icon: state.hero_class_icon,
  });
  renderCombatPool(state.arena?.phase === "fight" ? state.arena.hero_resource : state.combat_resource);
  el("hero-heading").setAttribute("aria-label", t`Открыть карточку героя · ${el("condition").title}`);
  el("sheet-experience").textContent = el("experience").title;
  el("gold").textContent = hero.gold;
  renderHeroPortrait(el("sheet-portrait"), state);
  el("sheet-name").textContent = state.name;
  el("sheet-level").textContent = t`Ур. ${hero.level}`;
  el("sheet-level").title = t`Уровень ${hero.level}`;
  el("sheet-class").textContent = t(state.hero_class) || t("Без класса");
  el("sheet-class").dataset.classIcon = state.hero_class_icon ?? "";
  renderHeroSkills(state);
  renderQuests(state.quests ?? (state.quest ? [state.quest] : []));
  const party = state.party || [];
  const waiting = state.guild_adventurers || [];
  const enemyNames = state.enemy_names || {};
  renderHeroParty(party, enemyNames);
  renderPartyInteractions(state);
  const underground = state.delve_level != null;
  const fortress = state.fortress;
  el("map-heading").textContent = fortress?.floor
    ? t`${state.known_map.dungeon.biome_name || t("Горный Затвор")} · этаж ${fortress.floor}/${fortress.floors} · ${state.delve_level} ур.`
    : underground ? t`${state.known_map.dungeon.biome_name || t("Подземелье")} · ${state.delve_level} ур.`
    : fortress?.eligible && fortress.parts < fortress.total_parts
      ? t`Карта · детали ключа ${fortress.parts}/${fortress.total_parts}` : t("Карта");
  const rareEnemies = state.rare_enemies || [];
  const mapRares = el("map-rares");
  mapRares.hidden = !underground || !rareEnemies.length;
  mapRares.replaceChildren(...rareEnemies.map(monster => {
    const label = document.createElement("span");
    label.dataset.rarity = monster.rarity;
    label.textContent = `${rarities[monster.rarity].mark} [${monster.level}] ${t(enemyNames[monster.kind])}`;
    return label;
  }));
  renderBackpack(state.inventory || [], state.inventory_capacity ?? 0);
  renderAmmunition(state.ammunition || []);
  renderEquipment(state);
  renderDiscoveries(state);
  el("prana").textContent = state.prana > 0 && state.prana < 1
    ? state.prana.toLocaleString(gameLocale) : Math.floor(state.prana);
  pranaMeter.value = state.prana;
  const trust = state.divine_trust ?? 50;
  el("divine-trust").textContent = trust;
  el("divine-trust-meter").value = trust;
  renderSignStatus(state);
  renderPossession(state);
  drawCooldowns(frameTime);
  renderActiveEffects(state);
  const nodes = new Map((state.known_map?.nodes || []).map(n => [n.id, n]));
  const place = nodes.get(state.location);
  updateMusic(place?.zone ?? "town", state.location, underground, state.is_night);
  updateAmbience(state.location, underground, state.is_night);
  const location = t(place?.label) || state.location;
  const destination = t(nodes.get(state.goal_destination || state.travel?.destination)?.label) ||
    (state.travel?.portal_direction === "stairs" ? t("Лестница") : state.travel?.portal ? t("Подземный спуск")
      : underground && state.travel ? t("Неисследованный проход") : "");
  const position = destination ? `→ ${destination}` : location;
  el("location-label").textContent = position;
  el("location").title = position;
  renderMapClock(state);
  renderMapWeather(state);
  const rival = state.arena?.phase === "fight" ? state.arena.opponent : null;
  const fight = rival ? {enemy_id: "arena-opponent", enemy_hp: rival.hp, enemy_max_hp: rival.max_hp,
    level: rival.level, round_id: state.arena.round} : state.combat;
  const target = el("target-panel");
  target.hidden = !fight;
  if (fight) {
    const kind = fight.enemy_id.split("-")[0];
    const enemyName = rival?.name || t(enemyNames[kind]) || t("Противник");
    if (rival) {
      const portrait = el("target-portrait");
      setDecodedImage(portrait.querySelector("img"), speakerPortrait(rival), portrait.querySelector("span"));
      worldTarget = "";
      syncTargetPreview();
    } else {
      renderTargetPortrait(kind);
    }
    renderTargetRank(target, fight.rank || fight.rarity || (fight.elite ? "elite" : ""));
    el("target-name").textContent = enemyName;
    el("target-level").textContent = fight.level ? t`Уровень ${fight.level}` : "";
    const health = el("target-health");
    health.max = fight.enemy_max_hp;
    health.value = fight.enemy_hp;
    el("target-health-value").textContent = `${fight.enemy_hp} / ${fight.enemy_max_hp}`;
  } else {
    worldTarget = "";
    syncTargetPreview();
  }
  const chest = state.chests?.find(entry => entry.location === state.location);
  const activity = el("activity");
  activity.dataset.rarity = fight?.rarity || "";
  const assistance = fight && state.events?.findLast(event =>
    event.kind === "round_resolved" && Object.hasOwn(event.details.choices || {}, fight.enemy_id));
  const helpers = party.filter(member => assistance?.details.assistance?.[member.id]);
  const aid = helpers.length ? t` · Помогают: ${helpers.map(member => member.name).join(", ")}` : "";
  const skill = {quake: t("Готовит сокрушительный удар"), mend: t("Готовит самолечение")}[fight?.elite_skill];
  const pack = state.room_encounters?.find(entry => entry.location === state.location);
  const threat = pack?.count > 1 ? t` · Врагов в комнате: ${pack.count}` : "";
  const pastime = {
    hunt_forest: t("Охотится на Лесной меже"), hunt_creek: t("Охотится у ручья"), hunt_quarry: t("Охотится в каменоломне"),
    hunt_meadow_burrows: t("Охотится у Луговых нор"), hunt_old_cellar: t("Охотится в Старом погребе"),
    hunt_fallow_orchard: t("Охотится в Заброшенном саду"), hunt_birch_edge: t("Охотится на Берёзовой опушке"),
    hunt_river_stones: t("Охотится у Прибрежных камней"),
    hunt_supplies: t("Охотится за припасами"),
    ...socialActivities, tavern_sleep: t("Идёт снять комнату"),
    practice_ability: t("Отрабатывает умение на чучеле"),
  }[state.pastime?.action];
  const healingWait = Math.ceil((state.healing_ready_tick - state.tick) / TICKS_PER_SECOND);
  renderSceneDialogue(state);
  activity.textContent = state.arena?.phase === "search"
    ? (state.arena.arrived ? t("Ждёт соперника на Сыпучем круге") : t("Готовится к переносу на Сыпучий круг"))
    : state.sign_wait_until > state.tick ? t("Ветер задержал героя. Возражения унесло.")
    : state.travel?.portal
    ? ({stairs: t("Переходит на другой этаж"), exit: t("Выходит на поверхность"),
        enter: t("Входит в подземелье")}[state.travel.portal_direction] ?? t("Идёт через переход"))
    : fight
    ? t`${rival ? t("Арена") : t("Бой")} · раунд ${fight.round_id}${fight.night_empowered ? t(" · Ночное усиление врага") : ""}${threat}${skill ? ` · ${skill}` : ""}${aid}`
    : state.travel ? state.travel.purpose || t("В пути")
    : state.chest_visit?.phase === "approach" ? t("Осматривает сундук")
    : state.praying ? t("Молится в храме")
    : pastime ? pastime
    : state.is_night && state.location === "market" ? t("Аукцион закрыт до утра")
    : state.auction && !state.is_night ? t`Аукцион · лот из ${state.auction.quantity} · ставка ${state.auction.price} золота`
    : state.recovery_end_tick ? t("Приходит в себя в госпитале")
    : healingWait > 0 && hero.hp * 4 <= hero.max_hp ? t`Ждёт восстановления · ${healingWait} с`
    : state.location === "guild_board" && waiting.some(member => member.looking_for_group)
      ? t`Наёмники · ${waiting.find(member => member.looking_for_group).hire_price} золота за спутника`
    : chest ? (chest.open ? t("У открытого сундука") : t("У закрытого сундука"))
    : state.rest_until > state.tick ? t("Спит в комнате таверны") : "";
  activity.title = activity.textContent;
  drawMinimap();
}

const mapArt = {};
let mapArtFrame = 0;
for (const name of ["ground", "road", "landmarks"]) {
  const image = new Image();
  image.onload = () => {
    mapArt[name] = image;
    if (mapArtFrame) return;
    mapArtFrame = requestAnimationFrame(() => {
      mapArtFrame = 0;
      mappedPlaces = undefined;
      if (state) drawMinimap();
    });
  };
  image.src = `/art/world/${name}.webp`;
}

// Sprite indices follow the rows of the illustrated landmark sheet.
const mapLandmarks = new Map([
  ["square", [0, t("Оракулово")]], ["forest", [1, t("Лесная межа")]], ["dungeon_entry", [2, t("Архив")]],
  ["guild_gate", [3, t("Гильдия")]], ["fortress_gate", [4, t("Горный Затвор")]], ["sea_pier", [5, t("Пристань")]],
  ["crossroads", [6]], ["ford", [7]], ["old_cellar", [2]], ["trade_port", [5]],
  ["ferry", [5]], ["forest_camp", [1]], ["watch_oak", [1]],
]);

function paintTerrainRelief(art, terrain, project, scale, sample) {
  const relief = document.createElement("canvas");
  relief.width = Math.ceil(art.canvas.width / sample);
  relief.height = Math.ceil(art.canvas.height / sample);
  const layer = relief.getContext("2d");
  const {width, height} = relief;
  const elevation = new Float32Array(width * height);
  const canopy = new Float32Array(elevation.length);

  const mound = (field, x, y, radiusX, radiusY, strength) => {
    const [centerX, centerY] = project([x, y]).map(value => value / sample);
    const rx = radiusX * scale / sample, ry = radiusY * scale / sample;
    const left = Math.max(0, Math.floor(centerX - rx)), right = Math.min(width - 1, Math.ceil(centerX + rx));
    const top = Math.max(0, Math.floor(centerY - ry)), bottom = Math.min(height - 1, Math.ceil(centerY + ry));
    for (let row = top; row <= bottom; row++) {
      const dy = ((row - centerY) / ry) ** 2;
      for (let col = left; col <= right; col++) {
        const weight = 1 - ((col - centerX) / rx) ** 2 - dy;
        if (weight > 0) field[row * width + col] += strength * weight * weight;
      }
    }
  };

  for (const [x, y, rx, ry] of terrain.groves || []) mound(canopy, x, y, rx, ry, .80);
  for (const [x, y, radius, peak] of terrain.mountains || []) {
    mound(elevation, x, y, radius * 1.62, radius * 1.35, peak);
  }
  const image = layer.createImageData(width, height);
  for (let row = 0; row < height; row++) {
    for (let col = 0; col < width; col++) {
      const at = row * width + col;
      const forest = Math.min(1, canopy[at]);
      const heightAt = elevation[at];
      const stone = Math.min(1, heightAt / 7);
      const west = row * width + Math.max(0, col - 1);
      const east = row * width + Math.min(width - 1, col + 1);
      const north = Math.max(0, row - 1) * width + col;
      const south = Math.min(height - 1, row + 1) * width + col;
      const slopeX = elevation[east] - elevation[west];
      const slopeY = elevation[south] - elevation[north];
      const aspect = slopeX + slopeY * .7;
      const contourHeight = Math.round(heightAt / 2.6) * 2.6;
      const contourDistance = Math.abs(heightAt - contourHeight);
      const contourSize = Math.max(.16, (Math.abs(slopeX) + Math.abs(slopeY)) * .30);
      const contour = contourHeight > 0 ? Math.max(0, 1 - contourDistance / contourSize) : 0;
      const light = Math.max(-21, Math.min(21, aspect * scale / sample * 12)) - 18 * contour;
      const pixel = at * 4;
      image.data[pixel] = 214 - 50 * forest - 17 * stone + light;
      image.data[pixel + 1] = 202 - 32 * forest - 18 * stone + light;
      image.data[pixel + 2] = 171 - 29 * forest - 12 * stone + light;
      image.data[pixel + 3] = 255;
    }
  }
  layer.putImageData(image, 0, 0);
  art.drawImage(relief, 0, 0, art.canvas.width, art.canvas.height);
}

function atlas(layer, graph, mode, showLabels) {
  const {nodes, terrain, dungeon} = graph;
  const art = layer.getContext("2d");
  const {width, height} = layer;
  const local = mode === "radar";
  const detailed = mode === "fallback";
  const xs = nodes.map(node => node.x);
  const ys = nodes.map(node => node.y);
  const bounds = terrain?.bounds || dungeon?.bounds;
  if (bounds) {
    xs.push(bounds[0], bounds[2]);
    ys.push(bounds[1], bounds[3]);
  }
  const minX = Math.min(...xs), minY = Math.min(...ys);
  const dx = Math.max(1, Math.max(...xs) - minX), dy = Math.max(1, Math.max(...ys) - minY);
  const margin = local ? radarWindow / 2 + 14 : detailed ? 24 : 10;
  const scale = Math.min((width - margin * 2) / dx, (height - margin * 2) / dy);
  const project = ([x, y]) => [(width - dx * scale) / 2 + (x - minX) * scale,
                               (height - dy * scale) / 2 + (y - minY) * scale];

  const trace = points => {
    if (!points.length) return;
    art.moveTo(...project(points[0]));
    for (const point of points.slice(1)) art.lineTo(...project(point));
  };
  const line = (points, color, weight) => {
    art.strokeStyle = color;
    art.lineWidth = weight;
    art.beginPath();
    trace(points);
    art.stroke();
  };
  const oval = (point, rx, ry) => {
    art.beginPath();
    art.ellipse(...project(point), rx, ry, 0, 0, Math.PI * 2);
  };
  art.fillStyle = terrain ? "#d6caab" : "#242b2d";
  art.fillRect(0, 0, width, height);
  art.lineCap = "round";
  art.lineJoin = "round";
  art.imageSmoothingQuality = "high";

  if (dungeon) {
    const [voidColor, floorColor, borderColor] = ({
      bastion: ["#242731", "#827967", "#b9a98c"],
      foundry: ["#2d282a", "#886a59", "#c59876"],
      depths: ["#222b3a", "#66778a", "#a8bcc8"],
      cellar: ["#262c2c", "#657267", "#a7aa88"],
    })[dungeon.biome] || ["#26292a", "#877c65", "#b7a78b"];
    art.fillStyle = voidColor;
    art.fillRect(0, 0, width, height);
    art.fillStyle = floorColor;
    const occupied = new Set(dungeon.tiles.map(tile => tile.join(",")));
    const fogEdges = new Set(dungeon.openings.map(edge => edge.join(",")));
    for (const [x, y] of dungeon.tiles) {
      const [px, py] = project([x - .5, y - .5]);
      art.fillRect(px, py, scale + .3, scale + .3);
    }
    art.beginPath();
    for (const [x, y] of dungeon.tiles) {
      for (const [sx, sy] of [[0, -1], [0, 1], [-1, 0], [1, 0]]) {
        if (occupied.has(`${x + sx},${y + sy}`) || fogEdges.has(`${x},${y},${sx},${sy}`)) continue;
        const ex = x + sx * .5, ey = y + sy * .5;
        trace([[ex - Math.abs(sy) * .5, ey - Math.abs(sx) * .5],
               [ex + Math.abs(sy) * .5, ey + Math.abs(sx) * .5]]);
      }
    }
    art.strokeStyle = borderColor;
    art.lineWidth = Math.max(.75, scale * .13);
    art.stroke();
  }

  if (terrain) {
    paintTerrainRelief(art, terrain, project, scale, detailed ? 2 : 1);
    if (mapArt.ground) {
      art.save();
      art.globalCompositeOperation = "multiply";
      art.globalAlpha = .22;
      art.drawImage(mapArt.ground, 0, 0, width, height);
      art.restore();
    }
    if (terrain.coast) {
      const shore = terrain.coast.line;
      const [top] = project(shore[0]), [bottom] = project(shore.at(-1));
      art.fillStyle = "#777f74";
      art.beginPath();
      art.moveTo(0, 0);
      art.lineTo(top, 0);
      for (const point of shore) art.lineTo(...project(point));
      art.lineTo(bottom, height);
      art.lineTo(0, height);
      art.closePath();
      art.fill();
      line([[shore[0][0], minY - 80], ...shore, [shore.at(-1)[0], minY + dy + 80]],
        "#545a50", Math.max(.85, scale * .17));
      const [left, z0, right, z1] = terrain.coast.deck;
      const dock = [[left, (z0 + z1) / 2], [right, (z0 + z1) / 2]];
      line(dock, "#655344", Math.max(1.4, scale * .66));
      if (showLabels && detailed) {
        art.save();
        art.translate(top * .46, height * .25);
        art.rotate(-Math.PI / 2);
        art.font = "italic 15px Georgia";
        art.textAlign = "center";
        art.fillStyle = "#e2e3d2";
        art.fillText(terrain.coast.label, 0, 0);
        art.restore();
      }
    }
    if (terrain.lake) {
      const [x, y, radius] = terrain.lake;
      const shoreline = Array.from({length: 40}, (_, index) => {
        const angle = index * Math.PI / 20;
        const distance = radius * (.95 + .047 * Math.cos(3 * angle) + .029 * Math.sin(5 * angle));
        return [x + distance * Math.cos(angle), y + distance * Math.sin(angle) * .88];
      });
      art.beginPath();
      trace(shoreline);
      art.closePath();
      art.fillStyle = "#7b8679";
      art.strokeStyle = "#566b60";
      art.lineWidth = Math.max(.7, scale * .18);
      art.fill();
      art.stroke();
    }
    for (const node of nodes) {
      const building = terrain.town_buildings?.[node.id];
      if (!building || node.id === "ferry") continue;
      const [x, y] = project([node.x, node.y]);
      const [span, depth, turn] = building;
      art.save();
      art.translate(x, y);
      art.rotate(turn);
      art.fillStyle = "#786858ac";
      art.fillRect(-span * scale * .12, -depth * scale * .12, span * scale * .24, depth * scale * .24);
      art.restore();
    }
    art.beginPath();
    for (const road of terrain.roads) trace(road);
    art.strokeStyle = "#8b7054";
    art.lineWidth = Math.max(1.1, scale * .37);
    art.stroke();
    if (mapArt.road && detailed) {
      const pattern = art.createPattern(mapArt.road, "repeat");
      const [originX, originY] = project([0, 0]);
      const ratio = scale * 18 / mapArt.road.width;
      pattern.setTransform(new DOMMatrix([ratio, 0, 0, ratio, originX, originY]));
      art.save();
      art.globalAlpha = .32;
      art.strokeStyle = pattern;
      art.stroke();
      art.restore();
    }
    line(terrain.river, "#6a7e73", Math.max(1.5, scale * terrain.river_radius * 1.30));
    line(terrain.river, "#9caa94", Math.max(.7, scale * terrain.river_radius * .63));
    for (const [x, y] of terrain.bridges) {
      line([[x - 1.8, y], [x + 1.8, y]], "#5d5146", Math.max(1.3, scale * terrain.bridge_width * .46));
      line([[x - 1.8, y], [x + 1.8, y]], "#c6aa80", Math.max(.65, scale * terrain.bridge_width * .22));
    }
    if (terrain.guild) {
      const [x, y, radius] = terrain.guild;
      oval([x, y], scale * radius, scale * radius);
      art.strokeStyle = "#74675179";
      art.lineWidth = Math.max(.6, scale * .13);
      art.stroke();
    }
  }

  for (const route of graph.routes || []) {
    if (route.path.length < 2) continue;
    line(route.path, "#4a5d50", Math.max(1.35, scale * .36));
    line(route.path, "#bac59c", Math.max(.65, scale * .15));
  }

  const places = new Map(nodes.map(node => [node.id, node]));
  const labels = [], sprites = [];
  for (const node of nodes) {
    const [px, py] = project([node.x, node.y]);
    const [icon, shortLabel] = mapLandmarks.get(node.id) || [];
    const hasSprite = terrain && mapArt.landmarks && icon != null && (detailed || shortLabel);
    if (hasSprite) {
      const size = local ? 32 : detailed ? (shortLabel ? 36 : 25) : 23;
      sprites.push({px, py, icon, size, locked: node.locked});
    } else if (dungeon || detailed || (node.zone !== "town" && node.zone !== "guild")) {
      const dot = local ? 1.6 : detailed ? 2.1 : 1.25;
      oval([node.x, node.y], dot, dot);
      art.fillStyle = dungeon ? "#e1cfac" : "#66523e";
      art.fill();
    }
    if (showLabels && (detailed || dungeon || shortLabel)) {
      labels.push({name: detailed || dungeon ? t(node.label) : shortLabel, px, py: py + 4,
        priority: shortLabel ? 2 : Number(icon != null)});
    }
  }
  sprites.sort((a, b) => a.py - b.py);
  for (const {px, py, icon, size, locked} of sprites) {
    const cell = mapArt.landmarks.width / 4;
    art.globalAlpha = locked ? .62 : .9;
    art.drawImage(mapArt.landmarks, (icon % 4) * cell, Math.floor(icon / 4) * cell, cell, cell,
      px - size / 2, py - size + 2, size, size);
  }
  art.globalAlpha = 1;
  art.font = `700 ${detailed ? 13 : 11}px Georgia, serif`;
  art.textAlign = "center";
  art.textBaseline = "top";
  art.lineWidth = detailed ? 2.4 : 2;
  art.strokeStyle = dungeon ? "#303333" : "#e3d6b9";
  art.fillStyle = dungeon ? "#f5e6cc" : "#403329";
  const used = sprites.map(({px, py, size}) => [px - size / 2, py - size + 2, px + size / 2, py + 2]);
  const rowHeight = detailed ? 15 : 13;
  labels.sort((a, b) => b.priority - a.priority);
  for (const {name, px, py} of labels) {
    const half = art.measureText(name).width / 2 + 4;
    const x = Math.min(width - half - 2, Math.max(half + 2, px));
    const box = [0, rowHeight].map(offset => [x - half, py + offset, x + half, py + offset + rowHeight])
      .find(([l, t, r, b]) => b <= height &&
        !used.some(([left, top, right, bottom]) => l < right && t < bottom && r > left && b > top));
    if (!box) continue;
    used.push(box);
    art.strokeText(name, x, box[1]);
    art.fillText(name, x, box[1]);
  }
  return {places, project, background: terrain ? "#d6caab" : "#26292a"};
}

function drawMinimap() {
  const full = state.known_map;
  if (!full) return;
  const underground = state.delve_level != null;
  const isDungeon = node => node.zone === "dungeon" && node.id !== "dungeon_entry";
  const nodesFor = inside => full.nodes.filter(node => isDungeon(node) === inside)
    .map(node => state.beacon_lit && node.id === "mountain_pass" ? {...node, label: t`${t(node.label)} · маяк горит`} : node);
  const nodes = nodesFor(underground);
  const routes = full.opened_routes || [];
  const graph = underground ? {nodes, dungeon: full.dungeon} : {nodes, terrain: full.terrain, routes};
  const rooms = nodes.map(node => node.id).join(",");
  const mapKey = underground ? `${state.delve_id}:${rooms}:${full.dungeon.tiles.length}`
    : `${rooms}:${routes.map(route => route.id).join(",")}:${nodes.find(node => node.entrance)?.locked}:${state.beacon_lit}`;
  const showLabels = !state.possession?.yours;
  const displayKey = `${mapKey}:${showLabels}:${questMapTarget || ""}`;
  if (displayKey === mappedPlaces) return;
  mappedPlaces = displayKey;
  const focus = full.nodes.find(node => node.id === questMapTarget);
  const overview = focus && isDungeon(focus) !== underground
    ? (isDungeon(focus) ? {nodes: nodesFor(true), dungeon: full.dungeon}
      : {nodes: nodesFor(false), terrain: full.terrain, routes})
    : graph;
  minimapView = atlas(mapLayer, overview, "overview", showLabels);
  radarView = atlas(radarLayer, graph, "radar", false);
  fallbackView = atlas(fallbackLayer, graph, "fallback", showLabels);
  lastMiniMarker = undefined;
}

function displayTick(now) {
  const elapsed = Math.max(0, now - frameTime);
  return state.tick + (state.paused ? 0 : Math.min(TICKS_PER_SECOND, elapsed * TICKS_PER_SECOND / 1000));
}

function heroPosition(view, now) {
  const travel = state.travel;
  const origin = view.places.get(travel?.origin || state.location);
  if (!origin) return;
  const target = view.places.get(travel?.destination);
  if (!travel || travel.portal || (!target && !travel.path?.length)) return origin.arrival || [origin.x, origin.y];
  const path = travel.path?.length > 1 ? travel.path : [[origin.x, origin.y], [target.x, target.y]];
  const tick = displayTick(now);
  const progress = Math.max(0, Math.min(1, (tick - travel.start_tick) / (travel.end_tick - travel.start_tick)));
  const segments = path.slice(1).map(([x, y], i) => Math.hypot(x - path[i][0], y - path[i][1]));
  let remaining = progress * segments.reduce((sum, length) => sum + length, 0);
  for (let i = 0; i < segments.length; i++) {
    const length = segments[i];
    if (length && remaining <= length) {
      return path[i].map((value, axis) => value + (path[i + 1][axis] - value) * remaining / length);
    }
    remaining -= length;
  }
  return path.at(-1);
}

function adventurerMapPosition(member) {
  return member.outing ? member.outing.standing_position ?? member.outing.position : member.guild_position;
}

function freeMarkerPoint(anchor, occupied, {width, height}) {
  // Work in canvas pixels so markers stay separate at both map scales.
  const margin = 4;
  for (let ring = 0; ring <= 3; ring++) {
    const slots = Math.max(1, ring * 6);
    for (let slot = 0; slot < slots; slot++) {
      const angle = slot * 2 * Math.PI / slots - Math.PI / 2;
      const x = anchor[0] + Math.cos(angle) * ring * 9;
      const y = anchor[1] + Math.sin(angle) * ring * 9;
      if (x >= margin && x <= width - margin && y >= margin && y <= height - margin &&
          occupied.every(([ox, oy, clearance]) => Math.hypot(x - ox, y - oy) >= clearance)) {
        return ring ? [x, y] : anchor;
      }
    }
  }
  return anchor;
}

function paintMarkers(art, view, point, color, radius) {
  const companions = (state.party || []).map((_, index) =>
    [point[0] + (index % 2 ? 1 : -1) * radius * 1.15, point[1] + radius * .95]);
  const occupied = [[...point, radius + 5], ...companions.map(center => [...center, radius * .46 + 5])];
  const members = state.delve_level == null ? state.guild_adventurers || [] : [];
  const markers = [];
  for (const member of members) {
    const position = adventurerMapPosition(member);
    if (!position) continue;
    const anchor = view.project(position);
    if (anchor[0] < 0 || anchor[0] > art.canvas.width || anchor[1] < 0 || anchor[1] > art.canvas.height) continue;
    const center = freeMarkerPoint(anchor, occupied, art.canvas);
    occupied.push([...center, 8.5]);
    markers.push({anchor, center});
  }
  art.strokeStyle = "#4d5548b3";
  art.lineWidth = 1;
  for (const {anchor, center} of markers) {
    if (anchor === center) continue;
    art.beginPath();
    art.moveTo(...anchor);
    art.lineTo(...center);
    art.stroke();
  }
  art.fillStyle = "#326565";
  art.strokeStyle = "#efe2c4";
  art.lineWidth = 1.4;
  for (const {center: [x, y]} of markers) {
    art.beginPath();
    art.moveTo(x, y - 3);
    art.lineTo(x + 3, y);
    art.lineTo(x, y + 3);
    art.lineTo(x - 3, y);
    art.closePath();
    art.stroke();
    art.fill();
  }
  for (const center of companions) {
    art.beginPath();
    art.arc(...center, radius * .46, 0, Math.PI * 2);
    art.stroke();
    art.fill();
  }
  for (const pack of state.room_encounters || []) {
    const place = view.places.get(pack.location);
    if (!place) continue;
    const [x, y] = view.project([place.x, place.y]);
    art.fillStyle = "#e07e68";
    for (let i = 0; i < pack.count; i++) {
      art.beginPath();
      art.arc(x + (i - (pack.count - 1) / 2) * 5, y - 7, 1.85, 0, Math.PI * 2);
      art.fill();
    }
  }
  art.save();
  art.textAlign = "center";
  art.textBaseline = "middle";
  art.font = "800 13px system-ui";
  art.lineWidth = 2.6;
  for (const monster of state.rare_enemies || []) {
    const place = view.places.get(monster.location);
    if (!place) continue;
    const [x, y] = view.project([place.x, place.y]);
    const {mark, color: rarityColor} = rarities[monster.rarity];
    art.fillStyle = rarityColor;
    art.strokeText(mark, x, y - 2);
    art.fillText(mark, x, y - 2);
  }
  art.restore();
  art.beginPath();
  art.arc(...point, radius + 2, 0, Math.PI * 2);
  art.strokeStyle = "#292f27";
  art.lineWidth = 1;
  art.stroke();
  art.beginPath();
  art.arc(...point, radius, 0, Math.PI * 2);
  art.fillStyle = color;
  art.fill();
  art.strokeStyle = "#fcf0d1";
  art.lineWidth = 1.8;
  art.stroke();
}

let lastDrawFrame = 0;
function draw(now) {
  requestAnimationFrame(draw);
  if (!state || document.hidden) return;
  if (lessMotion.checked && now - lastDrawFrame < 1000 / 30) return;
  lastDrawFrame = now;
  drawCooldowns(now);
  if (state.possession?.yours) {
    const elapsed = (displayTick(now) - state.tick) / TICKS_PER_SECOND;
    pranaMeter.value = Math.max(0, state.prana - elapsed * state.possession.rate);
  }
  if (!minimapView) return;
  const position = heroPosition(radarView, now);
  if (!position) return;
  const [x, y] = radarView.project(position);
  const color = state.combat ? "#ad493b" : "#325a47";
  const leg = state.travel?.start_tick;
  const partyKey = (state.party || []).map(member => member.id).join(",") + "|" +
    (state.guild_adventurers || []).map(member => `${member.id}:${adventurerMapPosition(member)?.join(",") || ""}`).join(";");
  const rareKey = (state.room_encounters || []).map(pack => `${pack.location}:${pack.count}`).join(",") + "|" +
    (state.rare_enemies || []).map(monster => `${monster.location}:${monster.rarity}`).join(",");
  if (!lastMiniMarker || x !== lastMiniMarker.x || y !== lastMiniMarker.y ||
      color !== lastMiniMarker.color || leg !== lastMiniMarker.leg ||
      partyKey !== lastMiniMarker.partyKey || rareKey !== lastMiniMarker.rareKey) {
    lastMiniMarker = {x, y, color, leg, partyKey, rareKey};
    mini.drawImage(mapLayer, 0, 0);
    const overviewPosition = heroPosition(minimapView, now);
    if (overviewPosition) paintMarkers(mini, minimapView, minimapView.project(overviewPosition), color, 4.5);
    if (questMapTarget) paintQuestMapPin();
    const size = radar.canvas.width;
    const [radarX, radarY] = radarView.project(position);
    const left = radarX - radarWindow / 2, top = radarY - radarWindow / 2;
    radar.fillStyle = radarView.background;
    radar.fillRect(0, 0, size, size);
    radar.drawImage(radarLayer, left, top, radarWindow, radarWindow, 0, 0, size, size);
    const projectedRadar = {places: radarView.places, project: location => {
      const [px, py] = radarView.project(location);
      return [(px - left) * size / radarWindow, (py - top) * size / radarWindow];
    }};
    paintMarkers(radar, projectedRadar, [size / 2, size / 2], color, 8);
  }
  if (!canvas.hidden) {
    ctx.drawImage(fallbackLayer, 0, 0);
    paintMarkers(ctx, fallbackView, fallbackView.project(position), color, 7);
  }
}

function paintQuestMapPin() {
  const place = minimapView.places.get(questMapTarget);
  if (!place) return;
  const [x, y] = minimapView.project([place.x, place.y]);
  mini.save();
  mini.lineWidth = 2;
  mini.strokeStyle = "#fff0ca";
  mini.fillStyle = "#94381e";
  mini.beginPath();
  mini.moveTo(x, y - 12);
  mini.lineTo(x + 6, y - 6);
  mini.lineTo(x, y);
  mini.lineTo(x - 6, y - 6);
  mini.closePath();
  mini.fill();
  mini.stroke();
  mini.restore();
}

async function heartbeat(visible = !document.hidden) {
  if (!state) return;
  try {
    const message = {tab_id: tab, seq: ++seq, visible_ready: visible, client_version: version};
    if (version >= 10) {
      const awaitingSpeech = state.conversation?.pending && soundEnabled && audioUnlocked &&
        Number(dialogueVolume.value) && (dialogueContext?.state === "running" || dialogueVoices(gameLanguage).length);
      const conversation = visible ? activeDialogue?.conversation ?? (awaitingSpeech ? state.conversation : null) : null;
      if (conversation && !conversation.transient) {
        message.dialogue_seq = conversation.seq;
        if (version >= 11 && !conversation.pending) message.dialogue_line = conversation.line;
      }
      if (visible && finishedDialogueSeq === state.conversation?.seq) {
        message.dialogue_finished_seq = finishedDialogueSeq;
      }
    }
    const snapshot = await api("/api/heartbeat", message, !visible);
    render(snapshot);
  } catch (err) {
    if (err.status === 404 || err.status === 401) {
      location.reload();
      return;
    }
    if (err.status === 409) {
      const current = await api("/api/version").catch(() => null);
      if (current && current.client_version !== version) {
        location.reload();
        return;
      }
    }
    if (el("connection").dataset.tone !== "error") {
      console.warn("Не удалось обновить состояние мира", err);
    }
    status(t("Нет соединения"), "error");
  }
}

const createForm = el("create");
const backstory = el("hero-backstory");
let suggestedBackstory = "";
el("backstory-label").textContent = window.godAccount.words.backstory;
el("backstory-hint").textContent = window.godAccount.words.backstoryHint;
backstory.placeholder = window.godAccount.words.backstoryPlaceholder;
el("generate-backstory").textContent = window.godAccount.words.suggest;
backstory.addEventListener("input", () => backstory.setCustomValidity(""));
el("generate-backstory").addEventListener("click", () => {
  rerollBackstory();
  backstory.focus();
});
el("account-logout").addEventListener("click", async () => {
  try {
    await window.godAccount.logout();
    location.reload();
  } catch (error) {
    el("error").textContent = window.godAccount.words.retry;
  }
});
const creatorSections = [...createForm.querySelectorAll("[data-creator-section]")];
const creatorProfiles = [...createForm.querySelectorAll("[data-creator-gender]")];
const creatorScene = el("creator-scene");
const creatorLoading = el("creator-loading");
const creatorDrag = el("creator-drag");
const creatorFrame = el("creator-frame");
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
const bodyPresets = {
  0: {torso: 0, arms: 0, legs: 0},
  1: {torso: 2, arms: 2, legs: 2},
  2: {torso: 1, arms: 1, legs: 1},
};
const creatorGroups = [
  ["build", t("Телосложение"), [[0, t("Среднее")], [1, t("Крепкое")], [2, t("Стройное")]]],
  ["skin", t("Тон кожи"), [[0, t("Тёплый"), "#d58a60"], [1, t("Светлый"), "#e8ad86"],
    [2, t("Медный"), "#a56643"], [3, t("Тёмный"), "#764831"]]],
  ["torso", t("Торс"), [[0, t("Средний")], [1, t("Узкий")], [2, t("Широкий")]]],
  ["arms", t("Руки"), [[0, t("Средние")], [1, t("Тонкие")], [2, t("Крепкие")]]],
  ["legs", t("Ноги"), [[0, t("Средние")], [1, t("Тонкие")], [2, t("Мощные")]]],
  ["traits", t("Черты лица"), [[0, t("Спокойные")], [3, t("Суровые")], [5, t("Мягкие")]], "face"],
  ["head", t("Форма головы"), [[0, t("Округлая")], [2, t("Широкая")]]],
  ["style", t("Причёска"), [[0, t("Короткая")], [1, t("Без волос")], [2, t("Длинные")], [8, t("Кудри")]], "hair"],
  ["hair-color", t("Цвет волос"), [[0, t("Тёмный каштан"), "#332318"], [1, t("Каштан"), "#7c482d"],
    [2, t("Рыжий"), "#9c452b"], [3, t("Медовый"), "#c89451"]], "hair_color"],
];
const preview = {gender: "male",
  appearance: {model: "meshy", ...bodyPresets[0], skin: 0, head: 0, face: 0, hair: 2, hair_color: 1},
  angle: -0.32, close: false, still: reducedMotion.matches, portraitRevision: 0};
const choicesByPart = new Map();
const creatorSelectionLabels = new Map();
let appearanceCatalog = null;
let paintedPortraits = false;
const picturedOptions = new Set(["build", "face", "hair"]);
let creatorTimer;
let creatorViewUrl = "";
let sceneExportUrl = "";
let sceneTimer;
let creatorPreviewReady = false;
const render3d = el("render-3d");
const savedSceneMode = localStorage.getItem("hero-remote-render-3d");
render3d.checked = savedSceneMode !== "false";
render3d.addEventListener("change", () => {
  localStorage.setItem("hero-remote-render-3d", String(render3d.checked));
  el("scene-mode-detail").textContent = t("Отключите, чтобы играть на карте и меньше загружать.");
  syncSceneMode();
});
el("scene-loader-map").addEventListener("click", () => {
  render3d.checked = false;
  render3d.dispatchEvent(new Event("change"));
});

function waitForScene() {
  clearTimeout(sceneTimer);
  sceneTimer = setTimeout(sceneLoadFailed, 45000);
}

function sceneLoadFailed() {
  render3d.checked = false;
  el("scene-mode-detail").textContent = t("3D не загрузилось. Можно играть на карте.");
  syncSceneMode();
}

function syncSceneMode() {
  const scene = el("scene");
  creatorViewUrl = render3d.checked ? sceneExportUrl : "";
  if (state && creatorViewUrl) {
    if (scene.getAttribute("src") !== creatorViewUrl) {
      updateSceneSnapshot(state);
      const art = el("scene-loader-art");
      if (!art.hasAttribute("src")) art.src = assetUrl("/art/branding/loading-orakulovo.webp");
      el("scene-loader-status").textContent = t("Загружаем город…");
      el("scene-loader-progress").removeAttribute("value");
      el("scene-loader").hidden = false;
      scene.inert = true;
      scene.src = creatorViewUrl;
      el("scene-mode-detail").textContent = t("Загружаем 3D. Пока можно играть на карте.");
      waitForScene();
    }
  } else {
    clearTimeout(sceneTimer);
    el("scene-loader").hidden = true;
    window.heroRemoteSnapshot = "";
    scene.hidden = true;
    scene.removeAttribute("src");
    canvas.hidden = false;
    for (const model of [equipmentModel, partyModels, honorModel]) {
      model.hidden = true;
      model.removeAttribute("src");
    }
    clearTimeout(equipmentTimer);
    clearTimeout(honorModelTimer);
    equipmentLoading.hidden = true;
    equipmentDrag.hidden = true;
    equipmentPortrait.hidden = false;
    equipmentPreview.removeAttribute("data-ready");
    honorDrag.hidden = true;
    el("honor-profile-view").removeAttribute("data-ready");
    if (honorProfile.open) setDecodedImage(honorPortrait, speakerPortrait(honorLook));
    for (const slot of partySlots) setPartyModelReady(slot, false);
  }
  if (state) {
    renderPossession(state);
    syncSheetPreviews();
  }
}

function sendPreview() {
  const usePaintedPortrait = paintedPortraits && appearanceCatalog;
  window.heroRemoteCreator = JSON.stringify(usePaintedPortrait ? {...preview, portraitRevision: -1} : preview);
}

function speakerPortrait(look) {
  return paintedPortraits && look?.appearance ? paintedCataloguePortrait(look.gender, look.appearance) : null;
}

function renderHeroPortrait(element, look) {
  let image = element.querySelector(".portrait-picture");
  if (!image) {
    image = document.createElement("img");
    image.className = "portrait-picture";
    image.alt = "";
    element.append(image);
  }
  setDecodedImage(image, speakerPortrait(look));
}

function catalogCard(gender, part, value) {
  return assetUrl(`/art/creator/catalog/${gender}/${part}-${value}.webp`);
}

function cataloguePortrait(gender, appearance = {}, fallbackPart = "face") {
  if (paintedPortraits) return paintedCataloguePortrait(gender, appearance);
  const {face = 0, hair = 2} = appearance;
  return catalogCard(gender, fallbackPart, fallbackPart === "hair" ? hair : face);
}

function paintedCataloguePortrait(gender, {face = 0, hair = 2, skin = 0, hair_color = 1}) {
  const profile = gender === "female" ? "female" : "male";
  const color = hair === 1 ? 1 : hair_color ?? 1;
  return assetUrl(`/art/creator/catalog/painted/${profile}/face-${face}-hair-${hair}-skin-${skin}-color-${color}.webp`);
}

async function loadCreatorCatalog(sceneUrl) {
  try {
    const catalog = await api(`${sceneUrl}creator-catalog.json`);
    if (!["male", "female"].every(profile =>
      catalog?.[profile]?.faces?.length === 10 && catalog?.[profile]?.hair?.length === 10)) return;
    appearanceCatalog = catalog;
    el("welcome").classList.add("catalog-creator");
    preview.appearance.model = "catalog";
    createForm.querySelector(".creator-details").hidden = true;
  } catch {
    // The legacy editor remains available in builds without the catalog.
  }
}

function syncCreatorOptions() {
  const build = Number(Object.keys(bodyPresets).find(id =>
    Object.entries(bodyPresets[id]).every(([part, value]) => preview.appearance[part] === value)));
  for (const [part, choices] of choicesByPart) {
    const choice = choices.get(part === "build" ? build : preview.appearance[part]);
    const selectedLabel = creatorSelectionLabels.get(part);
    if (selectedLabel) selectedLabel.textContent = choice?.title || "";
    for (const [value, button] of choices) {
      button.setAttribute("aria-pressed", String(value === (part === "build" ? build : preview.appearance[part])));
      if (part === "hair_color") button.disabled = preview.appearance.hair === 1;
      if (picturedOptions.has(part)) {
        const selected = {...preview.appearance, [part]: value};
        const image = button.querySelector("img");
        const source = !appearanceCatalog ? null : part === "build" ? catalogCard(preview.gender, part, value) :
          cataloguePortrait(preview.gender, selected, part);
        setDecodedImage(image, source);
      }
    }
  }
  const portrait = el("creator-portrait");
  setDecodedImage(portrait, speakerPortrait(appearanceCatalog ? preview : null));
  preview.portraitRevision += 1;
  sendPreview();
}

function setAppearance(appearance) {
  if (Object.keys(appearance).every(part => appearance[part] === preview.appearance[part])) return;
  preview.appearance = appearance;
  syncCreatorOptions();
}

function buildCreatorOptions() {
  for (const [group, label, baseValues, part = group] of creatorGroups) {
    const profile = appearanceCatalog?.[preview.gender];
    const values = profile && ["face", "hair"].includes(part) ?
      (part === "face" ? profile.faces : profile.hair).map((name, id) => [id, name]) : baseValues;
    const field = document.createElement("fieldset");
    field.className = "creator-option";
    const legend = document.createElement("legend");
    legend.textContent = t(label);
    const buttons = document.createElement("div");
    buttons.className = "creator-values";
    buttons.classList.toggle("colors", Boolean(values[0][2]));
    buttons.classList.toggle("creator-cards", picturedOptions.has(part));
    buttons.classList.toggle("creator-builds", part === "build");
    const portraits = picturedOptions.has(part) && part !== "build";
    buttons.classList.toggle("creator-portraits", portraits);
    if (portraits) {
      const current = document.createElement("output");
      current.className = "creator-selection";
      legend.append(current);
      creatorSelectionLabels.set(part, current);
    }
    const choices = new Map();
    for (const [value, sourceName, color] of values) {
      const name = t(sourceName);
      const button = document.createElement("button");
      button.type = "button";
      if (color) {
        const swatch = document.createElement("span");
        swatch.style.setProperty("--swatch", color);
        button.append(swatch);
        button.title = name;
        button.setAttribute("aria-label", name);
      } else if (picturedOptions.has(part)) {
        button.title = name;
        button.setAttribute("aria-label", name);
        const image = document.createElement("img");
        image.alt = "";
        image.decoding = "async";
        const caption = document.createElement("span");
        caption.textContent = name;
        button.append(image, caption);
      } else {
        button.textContent = name;
      }
      button.addEventListener("click", () => {
        const selection = part === "build" ? bodyPresets[value] : {[part]: value};
        setAppearance({...preview.appearance, ...selection});
      });
      buttons.append(button);
      choices.set(value, button);
    }
    choicesByPart.set(part, choices);
    field.append(legend, buttons);
    el(`creator-${group}`).replaceChildren(field);
  }
}
for (const button of creatorProfiles) {
  button.addEventListener("click", () => {
    if (preview.gender === button.dataset.creatorGender) return;
    preview.gender = button.dataset.creatorGender;
    for (const option of creatorProfiles) {
      option.setAttribute("aria-pressed", String(option === button));
    }
    el("creator-title").textContent = preview.gender === "female" ? t("Создать героиню") : t("Создать героя");
    if (!backstory.value.trim() || backstory.value === suggestedBackstory) rerollBackstory();
    if (appearanceCatalog) buildCreatorOptions();
    syncCreatorOptions();
  });
}

for (const button of creatorSections) {
  button.addEventListener("click", () => {
    for (const option of creatorSections) {
      option.setAttribute("aria-pressed", String(option === button));
      el(`creator-${option.dataset.creatorSection}`).hidden = option !== button;
    }
    setCreatorFraming(["face", "hair"].includes(button.dataset.creatorSection));
  });
}

function setCreatorFraming(close) {
  preview.close = close;
  creatorFrame.setAttribute("aria-pressed", String(close));
  creatorFrame.querySelector("span").textContent = close ? t("В полный рост") : t("Крупный план");
  sendPreview();
}
creatorFrame.addEventListener("click", () => setCreatorFraming(!preview.close));

const pick = values => values[Math.floor(Math.random() * values.length)];
function rerollBackstory() {
  const choices = window.godAccount.backstories(preview.gender);
  suggestedBackstory = pick(choices.filter(draft => draft !== backstory.value.trim()));
  backstory.value = suggestedBackstory;
  backstory.setCustomValidity("");
}

el("creator-random").addEventListener("click", () => {
  const appearance = {model: preview.appearance.model, ...pick(Object.values(bodyPresets))};
  for (const part of ["skin", "head", "face", "hair", "hair_color"]) {
    appearance[part] = pick([...choicesByPart.get(part).keys()]);
  }
  if (Object.keys(appearance).every(part => appearance[part] === preview.appearance[part])) {
    appearance.face = pick([...choicesByPart.get("face").keys()].filter(value => value !== appearance.face));
  }
  setAppearance(appearance);
  rerollBackstory();
});
function rotatePreview(amount) {
  preview.angle += amount;
  sendPreview();
}

function enablePreviewRotation(region, rotate) {
  region.addEventListener("keydown", event => {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    rotate(event.key === "ArrowRight" ? 0.35 : -0.35);
  });
  let dragX = null;
  region.addEventListener("pointerdown", event => {
    if (!event.isPrimary || event.button !== 0) return;
    region.setPointerCapture(event.pointerId);
    dragX = event.clientX;
  });
  region.addEventListener("pointermove", event => {
    if (!region.hasPointerCapture(event.pointerId) || dragX === null) return;
    rotate((event.clientX - dragX) * 0.012);
    dragX = event.clientX;
  });
  region.addEventListener("lostpointercapture", () => { dragX = null; });
}
enablePreviewRotation(creatorDrag, rotatePreview);
enablePreviewRotation(equipmentDrag, amount => {
  equipmentAngle += amount;
  syncEquipmentPreview();
});

reducedMotion.addEventListener("change", event => {
  preview.still = event.matches;
  sendPreview();
  syncSheetPreviews();
});

window.addEventListener("message", event => {
  if (event.origin !== location.origin || event.source !== equipmentModel.contentWindow ||
      event.data !== "hero-remote-equipment-ready") return;
  clearTimeout(equipmentTimer);
  equipmentLoading.hidden = true;
  equipmentPortrait.hidden = true;
  equipmentPreview.toggleAttribute("data-ready", true);
  equipmentDrag.hidden = false;
});

window.addEventListener("message", event => {
  if (event.origin !== location.origin || event.source !== partyModels.contentWindow ||
      event.data?.type !== "hero-remote-party-ready" || event.data.revision !== partyPreviewRevision) return;
  for (const [index, slot] of partySlots.entries()) {
    setPartyModelReady(slot, Boolean(partyLooks[index] && event.data.ready?.[index]));
  }
});

window.addEventListener("message", event => {
  if (event.origin !== location.origin || event.source !== creatorScene.contentWindow || el("welcome").hidden) return;
  if (event.data?.type === "hero-remote-creator-portrait") {
    if (!(paintedPortraits && appearanceCatalog) && event.data.revision === preview.portraitRevision &&
        typeof event.data.image === "string" && event.data.image.startsWith("data:image/png;base64,")) {
      setDecodedImage(el("creator-portrait"), event.data.image);
    }
    return;
  }
  if (event.data !== "hero-remote-creator-ready") return;
  clearTimeout(creatorTimer);
  creatorPreviewReady = true;
  creatorScene.classList.add("creator-ready");
  creatorLoading.hidden = true;
  creatorDrag.hidden = false;
  creatorFrame.hidden = false;
});

function showCreator(view) {
  document.body.classList.add("creator-active");
  if (!backstory.value.trim()) rerollBackstory();
  buildCreatorOptions();
  syncCreatorOptions();
  el("welcome").hidden = false;
  document.querySelector(".creator-tools").append(menuSoundButton, el("account-logout"));
  const canShowModel = Boolean(creatorViewUrl && document.createElement("canvas").getContext("webgl2"));
  el("welcome").classList.toggle("creator-flat-preview", !canShowModel);
  if (canShowModel) {
    creatorLoading.hidden = false;
    creatorLoading.textContent = t("Загружаем трёхмерную модель…");
    creatorScene.hidden = false;
    creatorScene.src = `${view.scene_url}?creator`;
    creatorTimer = setTimeout(() => {
      if (!creatorPreviewReady) creatorLoading.textContent = t("Не удалось загрузить трёхмерную модель.");
    }, 20000);
  } else {
    creatorLoading.hidden = true;
  }
}

function showWorld(snapshot) {
  document.body.classList.remove("creator-active");
  el("menu-sound-home").after(menuSoundButton);
  el("account-logout-home").after(el("account-logout"));
  el("settings-connection").append(el("connection"));
  clearTimeout(creatorTimer);
  if (creatorScene.hasAttribute("src")) {
    creatorScene.hidden = true;
    creatorScene.removeAttribute("src");
  }
  render(snapshot);
  syncSceneMode();
}

const heroNames = gameLanguage === "en" ? {
  male: ["Muddle", "Tikhomir", "Prokop", "Yeremey", "Gordey", "Kuzma", "Foma", "Gavrila", "Doughnut", "Braveheart"],
  female: ["Zabava", "Lada", "Vasilisa", "Marfa", "Ulyana", "Frosya", "Aksinya", "Agrafena", "Dunya", "Lyubava"],
} : {
  male: ["Бестолк", "Тихомир", "Прокоп", "Еремей", "Гордей", "Кузьма", "Фома", "Гаврила", "Пончик", "Храбрец"],
  female: ["Забава", "Лада", "Василиса", "Марфа", "Ульяна", "Фрося", "Аксинья", "Аграфена", "Дуня", "Любава"],
};
el("random-name").addEventListener("click", () => {
  const input = el("hero-name");
  input.value = pick(heroNames[preview.gender].filter(candidate => candidate !== input.value.trim()));
  input.focus();
});

createForm.addEventListener("submit", async event => {
  event.preventDefault();
  const story = backstory.value.trim();
  if (!story) {
    backstory.setCustomValidity(window.godAccount.words.backstoryRequired);
    backstory.reportValidity();
    return;
  }
  const button = createForm.querySelector('button[type="submit"]');
  if (button.disabled) return;
  button.disabled = true;
  const feedback = el("creator-error");
  feedback.textContent = "";
  try {
    const name = el("hero-name").value;
    showWorld(await api("/api/world", {name, gender: preview.gender, appearance: preview.appearance,
      backstory: story}));
    await heartbeat();
  } catch (err) { feedback.textContent = err.message; }
  finally { button.disabled = false; }
});

for (const kind of ["positive", "negative"]) {
  el(kind).addEventListener("click", async () => {
    requestBusy = true;
    signFeedback = null;
    let snapshot = state;
    renderSignStatus(state);
    renderPossession(state);
    let failure;
    try {
      snapshot = await api("/api/intervention", {kind, request_id:randomId()});
      if (!snapshot.intervention) failure = t("Герой сейчас не может принять знак");
    } catch (err) { failure = err.message; }
    finally {
      requestBusy = false;
      if (failure) {
        const feedback = {text: failure};
        signFeedback = feedback;
        setTimeout(() => {
          if (signFeedback !== feedback) return;
          signFeedback = null;
          renderSignStatus(state);
        }, 5000);
      }
      render(state.revision > snapshot.revision ? state : snapshot);
    }
  });
}

async function controlPossession(action, trigger, impulse) {
  possessionBusy = true;
  closeEffectTooltip();
  renderPossession(state);
  renderSignStatus(state);
  try {
    const control_id = action === "start" ? randomId() : state.possession.id;
    const request_id = action === "impulse" ? randomId() : undefined;
    render(await api("/api/possession", {tab_id: tab, control_id, action, impulse, request_id}));
  } catch (err) {
    const hint = possessionHints.get(trigger);
    possessionBusy = false;
    renderPossession(state);
    hint.details.description = err.message;
    showEffectTooltip(hint);
    effectTooltipPinned = true;
  } finally {
    possessionBusy = false;
    renderPossession(state);
    renderSignStatus(state);
  }
}

possessionToggle.addEventListener("click", () => {
  if (!state || possessionToggle.disabled) return;
  controlPossession(state.possession?.yours ? "stop" : "start", possessionToggle);
});
possessionExit.addEventListener("click", () => {
  if (!possessionExit.disabled) controlPossession("stop", possessionExit);
});
for (const button of possessionButtons) {
  button.addEventListener("click", () => controlPossession("impulse", button, button.dataset.impulse));
}
for (const [button, hint] of possessionHints) {
  const isImpulse = Boolean(button.dataset.impulse);
  hint.button.addEventListener("pointerenter", event => {
    if (state && event.pointerType !== "touch" && (!isImpulse || !button.disabled)) showEffectTooltip(hint);
  });
  hint.button.addEventListener("pointerleave", hideEffectTooltipAfterPointerLeaves);
  button.addEventListener("focus", () => { if (state) showEffectTooltip(hint); });
  button.addEventListener("blur", hideEffectTooltipAfterPointerLeaves);
  if (!isImpulse) hint.button.addEventListener("click", () => {
    if (state && button.disabled && !possessionBusy) {
      showEffectTooltip(hint);
      effectTooltipPinned = true;
    }
  });
}

async function loadClientVersion() {
  const {game_version, client_version} = await api("/api/version");
  const label = el("app-build");
  label.textContent = `${game_version} · ${t("Сборка")} ${client_version}`;
  label.hidden = false;
  return client_version;
}

const initialClientVersion = loadClientVersion().catch(() => null);

async function start() {
  try {
    if (!await window.godAccount.requireEntry(start)) return;
    el("account-logout").hidden = !window.godAccount.authenticated;
    el("account-logout").setAttribute("aria-label", window.godAccount.words.signOut);
    el("account-logout").title = window.godAccount.words.signOut;
    version = await initialClientVersion ?? await loadClientVersion();
    const [view, portraits] = await Promise.all([
      api("/api/view"), api(assetUrl("/art/creator/catalog/painted/catalog.json")).catch(() => null),
    ]);
    paintedPortraits = portraits?.version === 1 && portraits.portraits === 2960;
    neuralSpeech = view.neural_speech;
    gameEffects = view.sound_effects;
    const animation = new URLSearchParams(location.search).get("animation");
    if (view.godot && ["bench", "bench-legacy"].includes(animation)) {
      const scene = new URL(view.scene_url, location.origin);
      scene.searchParams.set("animation", animation);
      location.replace(scene);
      return;
    }
    window.heroRemoteAnimation = ["legacy", "mixamo"].includes(animation) ? animation : view.animation ?? "mixamo";
    if (view.godot) {
      const scene = el("scene");
      window.addEventListener("message", (event) => {
        if (event.origin !== location.origin || event.source !== scene.contentWindow) return;
        if (event.data === "hero-remote-scene-ready") {
          if (!creatorViewUrl) return;
          clearTimeout(sceneTimer);
          el("scene-mode-detail").textContent = t("Отключите, чтобы играть на карте и меньше загружать.");
          el("scene-loader").hidden = true;
          scene.hidden = false;
          scene.inert = false;
          scene.contentWindow.postMessage("hero-remote-resize", location.origin);
          canvas.hidden = true;
          if (state) renderPossession(state);
        } else if (event.data?.type === "hero-remote-scene-progress" && creatorViewUrl && scene.hidden) {
          const {current, total} = event.data;
          if (!Number.isFinite(current) || !Number.isFinite(total) || current < 0) return;
          waitForScene();
          if (total > 0) {
            el("scene-loader-progress").value = Math.min(100, 100 * current / total);
            if (current >= total) el("scene-loader-status").textContent = t("Запускаем сцену…");
          }
        } else if (event.data?.type === "hero-remote-scene-error" && creatorViewUrl) {
          sceneLoadFailed();
        } else if (event.data?.type === "hero-remote-target-preview" &&
                   typeof event.data.target === "string" && typeof event.data.image === "string" &&
                   event.data.image.startsWith("data:image/png;base64,")) {
          targetPortraits.set(event.data.target, event.data.image);
          if (digestReference?.part.kind === "enemy" && digestReference.part.id === event.data.target) {
            const {trigger, part, snapshot, pinned} = digestReference;
            showDigestReference(trigger, part, snapshot, pinned);
          }
          if (state?.combat?.enemy_id.split("-")[0] === event.data.target) renderTargetPortrait(event.data.target);
        } else if (event.data === "hero-remote-impact") {
          playSound("hit");
        } else if (event.data?.type === "hero-remote-combat-sound" &&
                   (combatSounds.includes(event.data.cue) || event.data.cue === "portal")) {
          playSound(event.data.cue);
        } else if (event.data?.type === "hero-remote-resident-greeting" && typeof event.data.line === "string") {
          const greeting = el("resident-greeting");
          greeting.textContent = `«${t(event.data.line)}»`;
          greeting.hidden = false;
          el("event-empty").hidden = true;
          clearTimeout(greeting.dismiss);
          greeting.dismiss = setTimeout(() => {
            greeting.hidden = true;
            el("event-empty").hidden = eventList.childElementCount > 0 ||
              !el("conversation-thread").hidden || !el("market-auction").hidden;
          }, 5200);
        } else if (event.data?.type === "hero-remote-postcard" && Number.isInteger(event.data.seq) &&
                   typeof event.data.image === "string" && event.data.image.length <= 70000 &&
                   event.data.image.startsWith("data:image/jpeg;base64,")) {
          const sequence = event.data.seq;
          const entry = state?.events?.find(item => item.seq === sequence);
          if (!entry?.details?.postcard) return;
          postcards[postcardKey(sequence)] = event.data.image;
          for (const key of Object.keys(postcards).slice(0, -20)) delete postcards[key];
          try { localStorage.setItem(postcardStorage, JSON.stringify(postcards)); } catch {}
          for (const row of document.querySelectorAll(`li[data-seq="${sequence}"]`)) attachPostcard(row, entry);
          api("/api/world/postcard", {seq: sequence, image: event.data.image.split(",")[1]}).catch(() => {});
        } else if (event.data?.type === "hero-remote-thunder") {
          const delay = Number(event.data.delay);
          if (!Number.isFinite(delay) || delay < 1000 || delay > 3000) return;
          const since = state?.weather?.since_tick;
          setTimeout(() => {
            if (state?.weather?.kind === "storm" && state.weather.since_tick === since) playSound("thunder");
          }, delay);
        }
      });
      sceneExportUrl = view.scene_url;
      // Every scene, the creator and the equipment preview included, reads the saved placement corrections.
      window.heroRemoteFit = JSON.stringify(view.fit);
    }
    render3d.disabled = !sceneExportUrl;
    syncSceneMode();
    try { showWorld(await api("/api/world")); await heartbeat(); }
    catch (err) {
      if (err.status !== 404) throw err;
      if (view.godot) await loadCreatorCatalog(view.scene_url);
      showCreator(view);
      status(t("Готово"));
    }
    if (soundEnabled && audioUnlocked) resumeDialogueAudio();
    syncAudio();
    setInterval(() => { if (!document.hidden) heartbeat(); }, 1000);
    document.addEventListener("visibilitychange", () => {
      syncSheetPreviews();
      syncAudio();
      heartbeat();
    });
  } catch (err) {
    status(t("Ошибка загрузки"), "error");
    console.error("Не удалось загрузить игру", err);
  }
}
requestAnimationFrame(draw);
start();
