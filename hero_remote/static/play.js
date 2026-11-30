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
const mapLayer = document.createElement("canvas");
mapLayer.width = minimap.width;
mapLayer.height = minimap.height;
let mappedPlaces;
const fallbackLayer = document.createElement("canvas");
fallbackLayer.width = canvas.width;
fallbackLayer.height = canvas.height;
let minimapView;
let fallbackView;
let lastMiniMarker;
const soundButton = el("sound");
const volume = el("volume");
const dialogueVolume = el("dialogue-volume");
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
const music = {
  town: new Audio("/music/town.mp3"),
  exploration: new Audio("/music/exploration.mp3"),
  night: new Audio("/music/night.mp3"),
  dungeon: new Audio("/music/dungeon.mp3"),
};
const musicTracks = Object.values(music);
const audioTracks = [...Object.values(sounds), ...musicTracks];
for (const track of audioTracks) track.preload = "none";
for (const track of musicTracks) track.loop = true;
let soundEnabled = false;
let musicZone = "town";
let musicMix = zoneMix(musicZone);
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

function russianVoices() {
  return speech?.getVoices().filter(voice => /^ru($|[-_])/i.test(voice.lang))
    .sort((a, b) => a.voiceURI.localeCompare(b.voiceURI)) ?? [];
}

function playBrowserDialogue(playback, voices) {
  if (!voices.length) {
    finishDialogue(playback, false);
    return;
  }
  const {conversation} = playback;
  const actor = conversation.npc === "hero" ? `hero_${state.gender}` : conversation.npc;
  const [family, slot, pitch, rate] = npcVoices[actor] ?? ["Milena", 0, 1, 1];
  const matching = voices.filter(candidate => voiceFamilies[family].test(candidate.name));
  const choices = matching.length ? matching : voices;
  const utterance = new SpeechSynthesisUtterance(conversation.line);
  utterance.voice = choices[slot % choices.length];
  utterance.lang = "ru-RU";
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
    if (!response.ok) throw new Error("Озвучка недоступна");
    const buffer = await dialogueContext.decodeAudioData(await response.arrayBuffer());
    if (activeDialogue !== playback) return;
    if (dialogueContext.state !== "running") throw new Error("Звук браузера приостановлен");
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
    if (activeDialogue === playback) playBrowserDialogue(playback, russianVoices());
  } finally {
    clearTimeout(deadline);
  }
}

function syncDialogue() {
  const scene = state?.conversation;
  const canPlay = soundEnabled && !document.hidden && Number(dialogueVolume.value);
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
  const voices = russianVoices();
  if (!dialogueContext && !voices.length) return;

  if (conversation.transient) spokenReactionSeq = conversation.seq;
  else spokenDialogue = conversation;
  const next = {conversation};
  activeDialogue = next;
  next.timeout = setTimeout(() => finishDialogue(next, false), 24000);
  if (dialogueContext) playNeuralDialogue(next);
  else playBrowserDialogue(next, voices);
  if (!conversation.transient && activeDialogue === next) heartbeat();
}

function zoneMix(zone) {
  return Object.fromEntries(Object.keys(music).map(name => [name, name === zone ? 1 : 0]));
}

function applyVolume() {
  const level = Number(volume.value);
  const talking = activeDialogue?.started;
  for (const sound of Object.values(sounds)) sound.volume = level * (talking ? .46 : .82);
  for (const [name, track] of Object.entries(music)) {
    track.volume = Math.sqrt(musicMix[name]) * level * (talking ? .48 : 1);
  }
}
applyVolume();

function syncAudio() {
  if (soundEnabled && !document.hidden) {
    // Start the elements on the sound gesture so later fades can overlap them.
    for (const track of musicTracks) track.play().catch(() => {});
  } else {
    cancelAnimationFrame(fadeFrame);
    fadeFrame = 0;
    musicMix = zoneMix(musicZone);
    applyVolume();
    audioTracks.forEach(track => track.pause());
  }
  syncDialogue();
}

function updateMusic(zone, underground, isNight) {
  const surfaceZone = zone === "town" || zone === "guild" ? "town" : "exploration";
  const nextZone = underground ? "dungeon" : isNight ? "night" : surfaceZone;
  if (musicZone === nextZone) return;
  musicZone = nextZone;
  const target = zoneMix(musicZone);
  if (nextZone === "dungeon" && musicMix.dungeon < .015) music.dungeon.currentTime = 0;
  cancelAnimationFrame(fadeFrame);
  if (!soundEnabled || document.hidden) {
    musicMix = target;
    applyVolume();
    return;
  }
  const start = musicMix;
  const started = performance.now();
  function fade(now) {
    const progress = Math.min(1, Math.max(0, (now - started) / 2200));
    const eased = progress * progress * (3 - 2 * progress);
    musicMix = Object.fromEntries(Object.keys(music).map(name =>
      [name, start[name] + (target[name] - start[name]) * eased]));
    applyVolume();
    fadeFrame = progress < 1 ? requestAnimationFrame(fade) : 0;
  }
  fadeFrame = requestAnimationFrame(fade);
}

soundButton.addEventListener("click", () => {
  soundEnabled = !soundEnabled;
  soundButton.setAttribute("aria-pressed", String(soundEnabled));
  soundButton.title = soundEnabled ? "Выключить звук" : "Включить звук";
  if (soundEnabled && neuralSpeech && DialogueAudioContext) {
    if (!dialogueContext) {
      dialogueContext = new DialogueAudioContext();
      dialogueGain = dialogueContext.createGain();
      dialogueGain.connect(dialogueContext.destination);
      dialogueGain.gain.value = Number(dialogueVolume.value);
    }
    dialogueContext.resume().catch(() => {});
  }
  syncAudio();
});
volume.addEventListener("input", () => {
  const level = Number(volume.value);
  soundButton.toggleAttribute("data-silent", level === 0);
  applyVolume();
});
dialogueVolume.addEventListener("input", () => {
  if (dialogueGain) dialogueGain.gain.value = Number(dialogueVolume.value);
  syncDialogue();
});
const savedMotion = localStorage.getItem("hero-remote-less-motion");
lessMotion.checked = savedMotion === null ? matchMedia("(prefers-reduced-motion: reduce)").matches : savedMotion === "true";
lessMotion.addEventListener("change", () => {
  localStorage.setItem("hero-remote-less-motion", String(lessMotion.checked));
  if (state) updateSceneSnapshot(state);
  syncEquipmentPreview();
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
  travel_started: "steps", chest_examined: "scroll", chest_opened: "chest", equipped: "equip",
  gear_repaired: "forge", gear_replaced: "equip", potion_used: "potion", first_aid: "potion", prayer: "prayer",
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
    if (event.seq <= before.event_seq) continue;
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
    throw Object.assign(new Error(typeof body.detail === "string" ? body.detail : "Ошибка соединения"), {status: result.status});
  }
  return result.json();
}

const usage = el("usage");
const tokenFormat = new Intl.NumberFormat("ru-RU");
const largeExperience = new Intl.NumberFormat("ru-RU", {notation: "scientific", maximumFractionDigits: 2});
const usdFormat = new Intl.NumberFormat("ru-RU", {
  style: "currency", currency: "USD", minimumFractionDigits: 2, maximumFractionDigits: 10,
});
let usageLoading = false;

async function refreshUsage() {
  if (!usage.open || document.hidden || usageLoading) return;
  usageLoading = true;
  try {
    const data = await api("/api/usage");
    const rows = Object.entries({jev: "Jev", deepseek: "DeepSeek"}).map(([provider, name]) => {
      const totals = data[provider];
      const row = document.createElement("tr");
      const heading = document.createElement("th");
      heading.scope = "row";
      heading.textContent = name;
      row.append(heading);
      const tokensUnknown = totals.requests_without_tokens > 0 &&
        totals.requests_without_tokens === totals.confirmed_requests;
      for (const count of [totals.input_tokens, totals.output_tokens]) {
        row.insertCell().textContent = tokensUnknown && !count ? "—" : tokenFormat.format(count);
      }
      const cost = row.insertCell();
      cost.textContent = usdFormat.format(totals.cost_usd);
      if (totals.unconfirmed_requests) {
        const reserve = document.createElement("small");
        reserve.textContent = `Резерв ${usdFormat.format(totals.reserved_usd)} · ${totals.unconfirmed_requests} зап.`;
        cost.append(reserve);
      }
      return row;
    });
    el("usage-rows").replaceChildren(...rows);
    const missing = Object.values(data).reduce((sum, totals) => sum + totals.requests_without_tokens, 0);
    const note = missing ? `Запросы без полных данных о токенах: ${missing}.` : "";
    if (el("usage-status").textContent !== note) el("usage-status").textContent = note;
  } catch (err) {
    el("usage-status").textContent = err.message;
  } finally {
    usageLoading = false;
  }
}
usage.addEventListener("toggle", refreshUsage);
usage.addEventListener("keydown", (event) => {
  if (event.key !== "Escape" || !usage.open) return;
  usage.open = false;
  usage.querySelector("summary").focus();
});

const messages = {
  recovered: "Герой пришёл в себя.",
  action_blocked: "Герой пересмотрел тактику после встречи с действительностью.",
  route_blocked: "Карта сулила проход. Местность подала возражение.",
};
const itemNames = {
  junk: "Добыча", potion: "Зелье", rolling_pin: "Скалка", fine_rolling_pin: "Улучшенная скалка",
  pot_lid: "Крышка-щит", starter_outfit: "Одежда", fine_outfit: "Улучшенная одежда",
  ironbound_rolling_pin: "Окованная скалка", guard_outfit: "Доспех дозорного",
};
const itemIcons = {
  potion: "potion", junk: "junk", rolling_pin: "rolling-pin", fine_rolling_pin: "rolling-pin",
  pot_lid: "shield", starter_outfit: "armor", fine_outfit: "armor",
  ironbound_rolling_pin: "rolling-pin", guard_outfit: "armor",
};
const qualityNames = {
  gray: "Хлам", white: "Обычное", green: "Необычное",
  blue: "Редкое", purple: "Эпическое", gold: "Легендарное",
};
const skillLabels = {attack: "Атака", strike: "Удар", magic: "Магия", defend: "Защита", healing: "Лечение"};
const gearIcons = {
  axe: "axe", double_axe: "axe", halberd: "axe", hammer: "axe", mace: "axe",
  bow: "bow", crossbow: "bow", sling: "bow",
  staff: "staff", wand: "staff", focus: "spark", tome: "book", lantern: "lantern",
  kettle: "kettle",
};
function itemStats(item) {
  if (!item?.level) return [];
  return [
    `${item.level} ур.`,
    item.damage ? `Урон ${item.damage}` : "",
    item.armor ? `Броня ${item.armor}` : "",
    ...Object.entries(item.bonuses || {}).map(([skill, value]) => `${skillLabels[skill]} +${value}`),
  ].filter(Boolean);
}

const equipmentPreview = el("equipment-preview");
const equipmentPortrait = el("equipment-portrait");
const equipmentModel = el("equipment-model");
const equipmentDrag = el("equipment-drag");
const equipmentLoading = el("equipment-loading");
const equipmentSlots = {
  main_hand: ["Оружие", "sword"], off_hand: ["Вторая рука", "shield"],
  outfit: ["Одежда и броня", "armor"], accessory: ["Аксессуар", "gem"],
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
  use.setAttribute("href", `/art/sheet-icons.svg?v=73#${name}`);
  svg.append(use);
  return svg;
}

function itemPicture(icon, art, directory = "items") {
  if (!art) return sheetIcon(icon);
  const image = document.createElement("img");
  image.src = `/art/${directory}/${art}.webp`;
  image.alt = "";
  image.width = image.height = 104;
  return image;
}

function sheetRow(icon, name, {label, detail, rarity, art, artDirectory, quantity, incompatible, recipe, inspect} = {}) {
  const row = document.createElement("li");
  row.className = "sheet-row";
  if (rarity) row.dataset.itemRarity = rarity;
  const tile = document.createElement("span");
  tile.className = "sheet-pictogram";
  tile.append(itemPicture(icon, art, artDirectory));
  if (quantity > 1) {
    const count = document.createElement("span");
    count.className = "sheet-quantity";
    count.textContent = `×${quantity}`;
    tile.append(count);
  }
  const copy = document.createElement("div");
  if (label) {
    const caption = document.createElement("span");
    caption.className = "sheet-label";
    caption.textContent = label;
    copy.append(caption);
  }
  const title = document.createElement("strong");
  title.className = "sheet-row-title";
  title.textContent = name;
  copy.append(title);
  if (detail) {
    const description = document.createElement("p");
    description.className = "sheet-note";
    description.textContent = detail;
    copy.append(description);
  }
  if (recipe?.origin_name) {
    const origin = document.createElement("p");
    origin.className = "sheet-note";
    origin.textContent = [recipe.origin_name, recipe.level && `Ранг ${recipe.level}`].filter(Boolean).join(" · ");
    copy.append(origin);
    const rule = document.createElement("p");
    rule.className = "sheet-note";
    rule.textContent = recipe.rule_active ? `${recipe.rule_text} · действует` : recipe.rule_text;
    if (recipe.rule_text) copy.append(rule);
  }
  for (const scar of recipe?.scars || []) {
    if (!scar.name) continue;
    const mark = document.createElement("p");
    mark.className = "sheet-note";
    mark.textContent = inspect && scar.note ? `${scar.name} — ${scar.note}` : scar.name;
    if (scar.note) mark.title = scar.note;
    copy.append(mark);
  }
  if (recipe?.caption) {
    const caption = document.createElement("p");
    caption.className = "sheet-note";
    caption.textContent = recipe.caption;
    copy.append(caption);
  }
  if (incompatible) {
    const restriction = document.createElement("p");
    restriction.className = "sheet-restriction";
    restriction.textContent = "Недоступно для класса";
    copy.append(restriction);
  }
  row.append(tile, copy);
  return row;
}

function itemIcon(item, details) {
  return gearIcons[details.shape || details.visual?.shape] || itemIcons[item] || equipmentSlots[details.slot]?.[1] || "junk";
}

const paintedIcons = new Set(["rolling-pin", "shield", "armor", "gem", "potion", "junk", "sword", "bow",
  "staff", "axe", "book", "lantern"]);
const shapeArt = {
  crossbow: "crossbow", hammer: "hammer", war_hammer: "hammer", mace: "hammer", great_axe: "axe",
  leather: "tunic", robe: "tunic", apron: "tunic", boot: "boots", barrel_lid: "pot-lid",
  medallion: "pendant", amulet: "pendant", relic: "pendant",
};
function itemArt(item, details, icon) {
  if (item === "pot_lid") return "pot-lid";
  if (["starter_outfit", "fine_outfit"].includes(item)) return "tunic";
  return shapeArt[details.shape || details.visual?.shape] || (paintedIcons.has(icon) ? icon : "");
}

function findCard(item, label) {
  const icon = itemIcon(item.item, item);
  return sheetRow(icon, item.name, {
    label, detail: itemStats(item).join(" · "), rarity: item.rarity, recipe: item, art: itemArt(item.item, item, icon),
  });
}

const discoveryDomains = {kitchen: "Кухня", household: "Дом", port: "Пристань", office: "Канцелярия",
  farm: "Поле", quarry: "Каменоломня", war: "Военное дело"};
let discoverySignature;
let selectedDiscovery;

function selectDiscovery(item, snapshot) {
  selectedDiscovery = item.silhouette;
  for (const button of el("discovery-domains").querySelectorAll("button[data-discovery]")) {
    button.setAttribute("aria-pressed", String(button.dataset.discovery === selectedDiscovery));
  }
  el("discovery-detail").hidden = false;
  el("discovery-empty").hidden = true;
  el("discovery-item").replaceChildren(findCard(item));
  const map = snapshot.known_map;
  const place = [...(map?.surface?.nodes || []), ...(map?.dungeon?.nodes || [])]
    .find(node => node.id === item.first_place)?.label ?? item.first_place_name;
  const phase = ((item.first_tick % snapshot.day_cycle_ticks) + snapshot.day_cycle_ticks) % snapshot.day_cycle_ticks;
  const minutes = Math.floor((60 * snapshot.dawn_hour + 1440 * phase / snapshot.day_cycle_ticks) % 1440);
  const time = Number.isFinite(minutes)
    ? `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}` : "";
  const marks = [...new Set((item.origins || []).map(origin => origin.name || origin.label).filter(Boolean))];
  el("discovery-location").textContent = [place, time && `Найдено в ${time}`, ...marks].filter(Boolean).join(" · ");
  el("discovery-location").hidden = !el("discovery-location").textContent;
  el("discovery-detail").parentElement.scrollTop = 0;
}

function renderDiscoveries(snapshot) {
  const catalog = snapshot.item_journal_catalog || [];
  const records = snapshot.item_journal || [];
  const total = snapshot.item_journal_total ?? catalog.length;
  el("discovery-count").textContent = `${records.length} / ${total}`;
  el("discovery-count").setAttribute("aria-label", `Найдено ${records.length} из ${total} силуэтов`);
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
      title.textContent = discoveryDomains[entry.domain] || "Снаряжение";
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
    if (art) slot.style.setProperty("--discovery-image", `url("/art/items/${art}.webp")`);
    if (item) {
      slot.type = "button";
      slot.dataset.discovery = entry.silhouette;
      slot.dataset.itemRarity = item.rarity || "";
      slot.title = item.name;
      slot.setAttribute("aria-label", [item.name, qualityNames[item.rarity]].filter(Boolean).join(" · "));
      slot.setAttribute("aria-pressed", "false");
      slot.setAttribute("aria-controls", "discovery-detail");
      slot.addEventListener("click", () => selectDiscovery({...entry, ...item}, snapshot));
    } else {
      slot.dataset.unknown = "";
      slot.setAttribute("aria-label", "Силуэт ещё не найден");
    }
    sections.get(entry.domain).lastElementChild.append(slot);
  }
  const scroll = domains.parentElement.scrollTop;
  domains.replaceChildren(...sections.values());
  domains.parentElement.scrollTop = scroll;
  const next = known.get(selectedDiscovery) || records.at(-1);
  if (next) selectDiscovery({...catalog.find(entry => entry.silhouette === next.silhouette), ...next}, snapshot);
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
  el("loot-showcase-item").replaceChildren(findCard(event.details.card, "Находка"));
  showcase.hidden = false;
  clearTimeout(showcaseTimer);
  showcaseTimer = setTimeout(() => { showcase.hidden = true; }, 5000);
}

const targetPortraits = new Map();

function renderTargetPortrait(kind) {
  const avatar = el("target-portrait");
  const image = avatar.querySelector("img");
  const source = targetPortraits.get(kind);
  if (source && image.getAttribute("src") !== source) image.src = source;
  image.hidden = !source;
  avatar.querySelector("span").hidden = Boolean(source);
  window.heroRemoteTargetPreview = source ? "" : kind;
}

const itemInspection = el("item-inspection");
let inspectedSlot;
function showItemDetails(entry) {
  const row = sheetRow(entry.icon, entry.name, {...entry, inspect: true});
  row.querySelector(".sheet-row-title").id = "inspected-item-name";
  el("inspected-item").replaceChildren(row);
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
      tile.title = entry.name;
      tile.addEventListener("click", () => {
        inspectedSlot = {list, key: entry.key};
        showItemDetails(entry);
        itemInspection.showModal();
      });
    }
    const picture = document.createElement("span");
    picture.className = "item-tile-picture";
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
      title.textContent = entry.shortName || entry.name;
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
    .map(([slot, item]) => [slot, {visual: item.visual, rarity: item.rarity}]));
  equipmentLook = {gender: snapshot.gender, appearance: snapshot.appearance, equipment, details: visuals};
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
        return {...position, key: slot, name: "Занята", detail: ["Двуручное оружие", stowed && `Убрано: ${stowed}`]
          .filter(Boolean).join(" · ")};
      }
      if (!item) return {...position, name: "Свободно"};
      const description = details[slot] || {slot};
      const condition = snapshot.durability?.[slot];
      const rarity = snapshot.equipment_rarity?.[slot] || description.rarity;
      const ammo = description.ammunition;
      const status = ammo?.quantity === 0 ? "Оружие разряжено" : "";
      const detail = [
        qualityNames[rarity], ...itemStats(description),
        condition && `Прочность ${condition.current}/${condition.max}`,
        ammo && `${ammo.name} ×${ammo.quantity}`,
        status,
      ].filter(Boolean).join(" · ");
      const glyph = itemIcon(item, description);
      return {...position, key: slot, icon: glyph, name: description.name || itemNames[item] || item,
        shortName: itemNames[item], art: itemArt(item, description, glyph), detail, rarity, status, recipe: description};
    };
    renderItemSlots(el("worn-left"), ["main_hand", "outfit"].map(entry));
    renderItemSlots(el("worn-right"), ["off_hand", "accessory"].map(entry));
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
  equipmentModel.src = `${creatorViewUrl}?equipment`;
  equipmentTimer = setTimeout(() => {
    equipmentLoading.textContent = "Не удалось загрузить модель.";
  }, 20000);
}

const rarities = {
  epic: {mark: "✦", label: "Эпическое", color: "#69408d"},
  legendary: {mark: "✹", label: "Легендарное", color: "#884708"},
};

const questBook = el("quest-book");
const questIndex = el("quest-index");
const questGroups = el("quest-groups");
const questPage = el("quest-page");
const questStatuses = {
  available: "Доступно", accepted: "В работе", objective_complete: "Готово к сдаче", rewarded: "Сдано",
};
let questListKey;
let selectedQuestId;

function questTitle(quest) {
  return quest.level ? `[${quest.level}] ${quest.title}` : quest.title;
}

function selectQuest(quest) {
  selectedQuestId = quest.quest_id;
  for (const button of questGroups.querySelectorAll("button")) {
    button.setAttribute("aria-pressed", String(button.dataset.questId === String(selectedQuestId)));
  }
  el("quest-page-title").textContent = questTitle(quest);
  el("quest-page-status").textContent = [questStatuses[quest.status], rarities[quest.rarity]?.label]
    .filter(Boolean).join(" · ");
  questPage.dataset.status = quest.status;
  el("quest-page-brief").hidden = !quest.description;
  el("quest-page-description").textContent = quest.description || "";
  el("quest-page-objective").textContent = quest.objective || "";
  const group = el("quest-page-group");
  group.hidden = !quest.group_required;
  group.textContent = quest.targets
    ? `Требуется группа. Побеждено противников ${quest.defeated}/${quest.targets}.`
    : "Для выполнения нужна группа.";

  const source = {board: "Доска ратуши", encounter: "Личная просьба", discovery: "Находка в пути"};
  const locations = [
    ["Источник", source[quest.source]],
    ["Квестодатель", quest.giver],
    ["Куда идти", quest.status !== "objective_complete" && quest.destination],
    ["Куда сдавать", quest.turn_in],
    ["Что выяснилось", quest.evidence?.join(" ")],
  ];
  el("quest-page-locations").replaceChildren(...locations.flatMap(([label, value]) => {
    if (!value) return [];
    const term = document.createElement("dt");
    const detail = document.createElement("dd");
    term.textContent = label;
    detail.textContent = value;
    return [term, detail];
  }));

  const rewards = [
    quest.xp > 0 && ["spark", `+${quest.xp} опыта`],
    quest.gold > 0 && ["coin", `+${quest.gold} золота`],
    quest.reward_item && ["key", quest.reward_item],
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
  questGroups.replaceChildren(...[["Активные", active], ["Доступные", available], ["Сданные", completed]]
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
        button.append(questTitle(quest));
        if (quest.status === "objective_complete") {
          const mark = document.createElement("span");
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
    const markerLabel = [rarity?.label || "Обычное", quest.group_required ? "групповое поручение" : "поручение"].join(" ");
    mark.className = "quest-difficulty-mark";
    mark.textContent = rarity?.mark || "!";
    mark.title = markerLabel;
    mark.setAttribute("role", "img");
    mark.setAttribute("aria-label", markerLabel);
    const title = document.createElement("strong");
    title.textContent = questTitle(quest);
    const objective = document.createElement("p");
    objective.textContent = quest.status === "objective_complete"
      ? (quest.turn_in ? `✓ Сдать · ${quest.turn_in}` : "✓ Сдать отчёт в приёмной гильдии")
      : quest.status === "available" ? "Можно взять" : quest.objective;
    if (quest.status === "available") mark.textContent = "◇";
    row.append(mark, title, objective);
    return row;
  }));
}

let backpackKey;
function renderBackpack(items, capacity, healingCooldown) {
  const potionCooldown = items.some(item => item.item === "potion") ? healingCooldown : 0;
  const key = JSON.stringify([items, capacity, potionCooldown]);
  if (backpackKey === key) return;
  backpackKey = key;
  const count = el("item-count");
  count.textContent = `${items.length} / ${capacity}`;
  count.setAttribute("aria-label", `Занято ${items.length} из ${capacity} ячеек рюкзака`);
  const stacks = new Map();
  const entries = items.map(item => {
    const stackType = JSON.stringify([item.item, item.rarity]);
    const stackIndex = stacks.get(stackType) ?? 0;
    stacks.set(stackType, stackIndex + 1);
    const label = equipmentSlots[item.slot]?.[0] || (item.item === "potion" ? "Расходуемое" : "На продажу");
    const incompatible = item.wearable === false;
    const detail = [
      qualityNames[item.rarity], ...itemStats(item),
      item.durability != null && `Прочность ${item.durability}`,
      item.ammunition && `${item.ammunition.name} ×${item.ammunition.quantity}`,
      item.item === "potion" && (potionCooldown > 0 ? `Лечение через ${potionCooldown} с` : "Восстанавливает здоровье"),
    ].filter(Boolean).join(" · ");
    const icon = itemIcon(item.item, item);
    return {key: item.uid == null ? `${stackType}:${stackIndex}` : `gear:${item.uid}`,
      icon, art: itemArt(item.item, item, icon), name: item.name || itemNames[item.item] || item.item, label, detail,
      shortName: itemNames[item.item],
      rarity: item.rarity, quantity: item.quantity, incompatible, status: incompatible ? "Недоступно для класса" : "",
      recipe: item};
  });
  renderItemSlots(el("items"), entries.concat(Array.from({length: Math.max(0, capacity - items.length)}, () => ({}))));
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
    name.textContent = item.item === "sling_stone" ? "Камни" : item.name;
    name.title = item.name;
    quantity.textContent = `×${item.quantity}`;
    row.append(itemPicture(...(ammoPictures[item.item] || ["bow"])), name, quantity);
    return row;
  }));
}

const classAbilities = {
  class_knight: ["sword", "knight", "Урон зависит от силы."],
  class_mage: ["spark", "mage", "Урон зависит от магии."],
  class_trickster: ["dash", "trickster", "Гарантирует побег в следующем раунде."],
  class_healer: ["heal", "healer", "Забота усиливает лечение. Максимум — 10% здоровья."],
  class_hunter: ["bow", "hunter", "Отвлекает противника. Охотник может приручать зверей."],
};
const lessonEffects = [
  ["sword", "strength", "Обычная атака", "Урон +1 за каждый урок гильдии."],
  ["shield", "guild-defense", "Защита", "Входящий урон в стойке −1."],
  ["potion", "guild-healing", "Зелья", "Лечение +1 в пределах лимита."],
];
const aptitudeEffects = [
  ["sword", "strength", "Сила", "Урон обычной атаки и веского удара."],
  ["spark", "magic", "Магия", "Урон бытового заклинания."],
  ["dash", "agility", "Ловкость", "Шанс сбежать из боя."],
  ["heal", "care", "Забота", "Эффект срочной перевязки."],
];

function renderSkillCards(list, entries) {
  const opened = new Set([...list.querySelectorAll("details[open]")].map(card => card.dataset.skill));
  const focused = list.contains(document.activeElement) ? document.activeElement.closest("[data-skill]")?.dataset.skill : null;
  list.replaceChildren(...entries.map(({id, icon, art, name, caption, score, detail, equipment}) => {
    const row = document.createElement("li");
    const card = document.createElement("details");
    card.className = "skill-card";
    card.dataset.skill = id;
    card.open = opened.has(id);
    const summary = document.createElement("summary");
    const picture = document.createElement("span");
    picture.className = "skill-picture";
    picture.append(itemPicture(icon, art, "skills"));
    const copy = document.createElement("span");
    copy.className = "skill-label";
    const title = document.createElement("strong");
    title.textContent = name;
    copy.append(title);
    if (caption) {
      const subtitle = document.createElement("span");
      subtitle.className = "sheet-counter";
      subtitle.textContent = caption;
      copy.append(subtitle);
    }
    summary.append(picture, copy);
    if (score != null) {
      const value = document.createElement("strong");
      value.className = "skill-score";
      value.textContent = score;
      summary.append(value);
    }
    const description = document.createElement("p");
    description.className = "skill-detail sheet-note";
    description.textContent = detail;
    card.append(summary, description);
    if (equipment) {
      const rules = document.createElement("p");
      rules.className = "skill-detail sheet-note";
      rules.textContent = `Снаряжение: ${equipment}.`;
      card.append(rules);
    }
    row.append(card);
    return row;
  }));
  if (focused) {
    const card = [...list.querySelectorAll("details")].find(card => card.dataset.skill === focused);
    (card?.querySelector("summary") || list.closest('[role="tabpanel"]')).focus({preventScroll: true});
  }
}

let skillsKey;
function renderHeroSkills(snapshot) {
  const {class_rules: rules, guild_rank: rank, guild_skills: lessons = [], skill_mastery: mastery = [], aptitudes = []} = snapshot;
  const {specialization, pet, pet_rank: petRank} = snapshot.hero;
  const key = JSON.stringify([specialization, rules, rank, lessons, mastery, aptitudes, pet, petRank]);
  if (skillsKey === key) return;
  skillsKey = key;
  el("no-class-ability").hidden = Boolean(rules);
  const [icon, art, effect] = classAbilities[specialization] || ["spark", "", ""];
  const expertise = mastery.find(({name}) => name === rules?.ability)?.rank || 0;
  const delay = mastery.some(({id, rank}) => id === "distract" && rank >= 2) &&
    ["class_trickster", "class_hunter"].includes(specialization) ? 3 : 4;
  const abilities = rules ? [{id: specialization, icon, art, name: rules.ability, detail: effect,
    caption: [`Раз в ${delay} раунда`, expertise && `Мастерство ${expertise}/3`].filter(Boolean).join(" · "),
    equipment: rules.equipment}] : [];
  const petSkill = pet && {id: `pet-${pet}`, icon: "paw", name: snapshot.enemy_names?.[pet] || pet,
    caption: `Подготовка ${petRank || 0}/3`,
    detail: petEffects[pet] || "Питомец героя."};
  renderSkillCards(el("class-ability"), abilities);
  el("skill-pet").hidden = !petSkill;
  renderSkillCards(el("skill-pet"), petSkill ? [petSkill] : []);
  el("guild-rank").textContent = rank || "";
  el("guild-rank").hidden = !rank;
  el("guild-skill-count").textContent = lessons.length;
  el("guild-skill-count").title = `Освоено навыков: ${lessons.length}`;
  el("no-guild-skills").hidden = lessons.length > 0;
  el("guild-skills").replaceChildren(...lessons.map((name, index) => {
    const [mark, art, label, detail] = lessonEffects[index] || ["book", "", name, ""];
    const row = sheetRow(mark, label, {detail, art, artDirectory: "skills"});
    row.title = name;
    return row;
  }));
  renderSkillCards(el("aptitudes"), aptitudes.map(({name, points}, index) => {
    const [icon, art, label, effect] = aptitudeEffects[index] || ["spark", "", name, ""];
    return {id: art || `aptitude-${index}`, icon, art, name: label, score: points, detail: effect};
  }));
}

const companionIcons = ["shield", "spark", "bow", "heal"];
const socialActivities = {
  tavern_drink: "Пьёт эль в таверне",
  tavern_chat: "Разговаривает в таверне",
  guild_chat: "Болтает в гильдии",
  guild_cards: "Играет в карты в гильдии",
};
const petEffects = {
  boar: "Снижает урон по герою.",
  bat: "Добавляет урон по защищающемуся врагу.",
  rat: "Добавляет урон к атакам спутников.",
};
let partyKey;
function renderHeroParty(party, enemyNames) {
  const key = JSON.stringify(party);
  if (partyKey === key) return;
  partyKey = key;
  el("empty-party").hidden = party.length > 0;
  const frames = el("party-frames");
  frames.hidden = !party.length;
  frames.replaceChildren(...party.map(member => {
    const frame = el("party-frame").content.firstElementChild.cloneNode(true);
    renderCharacterFrame(frame, member);
    return frame;
  }));
  el("party").replaceChildren(...party.flatMap(member => {
    const rows = [sheetRow(companionIcons[member.class_icon] || "profile", member.name, {
      label: member.role, detail: [`${member.level} ур.`, member.class,
        `${member.hp}/${member.max_hp} HP`, `${member.gold} золота`,
        member.earned_xp ? `${member.earned_xp} заработанного опыта` : ""].filter(Boolean).join(" · "),
    })];
    if (member.buff) {
      rows.push(sheetRow(member.buff.icon, member.buff.name, {
        label: `Навык · ${member.name}`, detail: member.buff.description,
      }));
    }
    if (member.fatigue) {
      rows.push(sheetRow(member.fatigue.icon, member.fatigue.name, {
        label: `Ночь · ${member.name}`, detail: member.fatigue.description,
      }));
    }
    if (member.pet) {
      const skill = member.pet_rank ? `«${member.pet_skill}» · ${member.pet_rank} ур. ${petEffects[member.pet] || ""}` : "";
      rows.push(sheetRow("paw", enemyNames[member.pet] || member.pet, {
        label: `Питомец · ${member.name}`, detail: skill,
      }));
    }
    return rows;
  }));
}

const sceneShops = {
  smithy: {npc: "blacksmith", name: "Семён", role: "кузнец", icon: "hammer", stock: "smith_stock"},
  market: {name: "Рыночная лавка", role: "торговец боеприпасами", icon: "bow", stock: "ammunition_stock"},
  tavern: {npc: "innkeeper", name: "Агата", role: "трактирщица", icon: "potion", stock: "tavern_stock"},
};
const tradeOperations = {buy: "Покупка", sell: "Продажа", repair: "Починка"};
function tradeItemRow(item) {
  const ammo = ammoPictures[item.item];
  const icon = ammo?.[0] || itemIcon(item.item, item);
  const stats = itemStats(item);
  if (item.restored != null) stats.push(`Прочность +${item.restored}`);
  const row = sheetRow(icon, item.name, {
    detail: stats.join(" · "),
    rarity: item.rarity,
    quantity: item.pack_size ?? item.quantity,
    art: ammo ? ammo[1] : itemArt(item.item, item, icon),
  });
  row.classList.add("trade-item");
  const price = document.createElement("span");
  price.className = "trade-price";
  price.append(sheetIcon("coin"), `${tradeOperations[item.operation || "buy"]} · ${item.price} зол.`);
  row.lastElementChild.append(price);
  return row;
}

let tradeLocation = "";
let tradeOfferKey = "";
function renderTradeOffer(snapshot) {
  const location = snapshot.travel ? "" : snapshot.location;
  const shop = sceneShops[location];
  const panel = el("trade-offer");
  const items = shop && snapshot[shop.stock];
  const seller = shop?.npc && snapshot.npcs?.find(actor => actor.id === shop.npc);
  if (!items || (seller && seller.location !== location)) {
    tradeLocation = "";
    panel.open = false;
    panel.hidden = true;
    return;
  }
  const offered = location === "smithy" && snapshot.is_night ? [] : items;
  const name = seller?.speaker_name ?? shop.name;
  const role = seller?.speaker_role ?? shop.role;
  const portraitUrl = speakerPortrait(seller?.look);
  const key = JSON.stringify([location, name, role, portraitUrl, offered]);
  panel.hidden = false;
  if (tradeLocation !== location) panel.open = true;
  tradeLocation = location;
  if (key === tradeOfferKey) return;
  tradeOfferKey = key;
  el("trade-name").textContent = name;
  el("trade-role").textContent = role;
  const portrait = el("trade-portrait");
  const fallback = sheetIcon(shop.icon);
  portrait.replaceChildren(fallback);
  if (portraitUrl) {
    const image = new Image(36, 36);
    image.alt = "";
    image.addEventListener("load", () => fallback.remove(), {once: true});
    image.addEventListener("error", () => image.remove(), {once: true});
    image.src = portraitUrl;
    portrait.append(image);
  }
  el("trade-greeting").hidden = offered.length > 0;
  el("trade-items").replaceChildren(...offered.map(tradeItemRow));
}

const journalClock = new Intl.DateTimeFormat("ru-RU", {hour: "2-digit", minute: "2-digit", hourCycle: "h23"});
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

function itemLabel(item, name = item.name) {
  const label = document.createElement("span");
  label.className = "event-item";
  if (item.rarity) label.dataset.itemRarity = item.rarity;
  label.textContent = [name, item.level ? `${item.level} ур.` : "", qualityNames[item.rarity]]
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
      ...(index ? [", "] : []), itemLabel(item, item.quantity > 1 ? `${item.name} ×${item.quantity}` : item.name),
    ]));
    parts.push(list);
  }
  content.replaceChildren(...parts);
}

function updateJournalText(entry, event) {
  const text = event.text || messages[event.kind] || "";
  const speech = event.speech ? `${event.speech.speaker}. «${event.speech.line}»` : "";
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
    const facts = [context && `Герой в это время ${context}`, conclusion && `Вывод · ${conclusion}`].filter(Boolean).join("\n");
    if (lesson.textContent !== facts) lesson.textContent = facts;
    lesson.hidden = !facts;
  }
}

function journalItems(events) {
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
      time.title = "Время старой записи неизвестно";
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
      label.textContent = negative ? "Плохой знак" : kind === "positive" ? "Хороший знак" : "Божественный знак";
      li.append(icon, " ", label, " · ");
    } else if (event.kind === "gear_choice") {
      const details = event.details;
      const icon = sheetIcon(itemIcon(details.item, details));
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
const olderJournal = el("older-journal");
const journalLog = el("journal-log");
const journalTabs = [...el("journal-tabs").querySelectorAll("[role=tab]")];
const hudPanels = [...document.querySelectorAll('details[name="hud-panel"]')];
const heroSheet = el("hero-sheet");
const heroSheetTabs = [...heroSheet.querySelectorAll("[role=tab]")];

el("hero-heading").addEventListener("click", () => {
  for (const panel of hudPanels) panel.open = false;
  closeJournal(false);
  closeStatusTooltip();
  heroSheet.showModal();
  syncEquipmentPreview();
});
heroSheet.addEventListener("close", syncEquipmentPreview);

el("quest-heading").addEventListener("click", () => {
  for (const panel of hudPanels) panel.open = false;
  closeJournal(false);
  questBook.showModal();
});

function selectHeroSheetTab(tab) {
  for (const candidate of heroSheetTabs) {
    const selected = candidate === tab;
    candidate.setAttribute("aria-selected", String(selected));
    candidate.tabIndex = selected ? 0 : -1;
    el(candidate.getAttribute("aria-controls")).hidden = !selected;
  }
  heroSheet.querySelector(".sheet-body").scrollTop = 0;
  syncEquipmentPreview();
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
  "victory", "defeat", "quest_reward", "local_quest_reward", "adventurer_solo_reward",
  "auction_sold", "trip_finished",
]);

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
  if (terminalEvents.has(event.kind) || event.details?.escaped?.length) return 3;
  if (event.episode?.feed) return 2;
  return event.episode?.detail ? 0 : 1;
}

function updateEpisode(group) {
  const events = [...group.events.values()].sort((a, b) => a.seq - b.seq);
  const ranked = events.filter(event => event.text || messages[event.kind]).reverse();
  const fact = ranked.reduce((best, event) => !best || summaryPriority(event) > summaryPriority(best) ? event : best, null);
  const overview = fact && summaryPriority(fact) > 0
    ? {...fact, speech: null}
    : {...events.at(-1), speech: null, text: ({battle: "Подробности боя", quest: "Путь по поручению",
        smith: "Визит к кузнецу"})[group.category] || "Подробности события"};
  const [summary] = journalItems([overview]);
  group.summary.replaceChildren(...summary.childNodes);
  group.body.replaceChildren(...journalItems(events));
  group.latest = events.at(-1).seq;
}

function mergeJournal(events, refresh = false) {
  const reading = journal.scrollTop > 12
    ? [...journalLog.children].find(node => !node.hidden && node.getBoundingClientRect().bottom > journal.getBoundingClientRect().top)
    : null;
  const previousTop = reading?.getBoundingClientRect().top;
  const changed = new Set();
  for (const event of events) {
    if (!event.text && !messages[event.kind] && !event.speech && !event.route_text) continue;
    const episode = event.episode || {id: `event:${event.seq}`, scope: "hero", category: "event"};
    let group = journalEpisodes.get(episode.id);
    if (!group) {
      const node = document.createElement("li");
      const details = document.createElement("details");
      details.className = "journal-episode";
      const summary = document.createElement("summary");
      const body = document.createElement("ol");
      details.append(summary, body);
      node.append(details);
      group = {node, summary, body, scope: episode.scope, category: episode.category, events: new Map()};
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
    ["sign", "possession_impulse", "gear_choice"].includes(event.kind) ? event : {...event, speech: null}));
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
  el("conversation-topic").textContent = thread.topic?.label || "Разговор";
  const entries = thread.turns.slice(-6).map(turn => {
    const item = document.createElement("li");
    const actor = document.createElement("strong");
    actor.textContent = turn.speaker_name ?? thread.participants?.find(person => person.id === turn.speaker)?.name;
    item.append(actor, ` · ${turn.line || turn.fact || ""}`);
    return item;
  });
  el("conversation-turns").replaceChildren(...entries);
  const promises = thread.promises?.map(promise => {
    const status = {fulfilled: "исполнено", broken: "нарушено"}[promise.state];
    return [promise.label, status].filter(Boolean).join(" · ");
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
  panel.textContent = lot ? `Торги · ${lot.name || lot.item} ×${lot.quantity || 1} · ${lot.price} золота`
    : auction.open ? `Торги открыты · в очереди ${auction.queued || 0}` : "Торги закрыты до утра";
}

async function loadJournal() {
  const load = ++journalLoad;
  olderJournal.disabled = true;
  const feedback = el("journal-status");
  feedback.textContent = "Загружаем дневник…";
  try {
    let found;
    do {
      const page = await api(journalBefore ? `/api/journal?before=${journalBefore}` : "/api/journal");
      if (journal.hidden || load !== journalLoad) return;
      journalBefore = page.before;
      found = mergeJournal(page.events);
    } while (!found && journalBefore);
    feedback.textContent = found ? "" : "Записей этого типа пока нет.";
    olderJournal.hidden = !journalBefore;
  } catch (err) {
    if (journal.hidden || load !== journalLoad) return;
    feedback.textContent = err.message;
    olderJournal.textContent = "Повторить загрузку";
    olderJournal.hidden = false;
  } finally {
    if (load === journalLoad) olderJournal.disabled = false;
  }
}

function closeJournal(restoreFocus) {
  if (journal.hidden) return;
  journal.hidden = true;
  openJournal.setAttribute("aria-expanded", "false");
  journalLoad++;
  if (restoreFocus) openJournal.focus();
}

openJournal.addEventListener("click", () => {
  if (!journal.hidden) {
    closeJournal(true);
    return;
  }
  for (const panel of hudPanels) panel.open = false;
  journalBefore = null;
  journalEpisodes.clear();
  journalLog.replaceChildren();
  filterJournal();
  olderJournal.hidden = true;
  olderJournal.textContent = "Показать более ранние записи";
  journal.hidden = false;
  openJournal.setAttribute("aria-expanded", "true");
  journal.scrollTop = 0;
  el("close-journal").focus();
  loadJournal();
});
el("close-journal").addEventListener("click", () => closeJournal(true));
for (const panel of hudPanels) {
  panel.addEventListener("toggle", () => {
    if (panel.open) closeJournal(false);
  });
}
document.addEventListener("keydown", event => {
  if (event.key !== "Escape" || event.defaultPrevented || heroSheet.open || questBook.open) return;
  if (!effectTooltip.hidden) closeEffectTooltip();
  else if (!journal.hidden) closeJournal(true);
  else {
    const panel = hudPanels.find(details => details.open);
    if (!panel) return;
    panel.open = false;
    panel.querySelector("summary").focus();
  }
  event.preventDefault();
});
olderJournal.addEventListener("click", () => {
  olderJournal.textContent = "Показать более ранние записи";
  loadJournal();
});
function selectJournalTab(tab) {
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
  else if (!olderJournal.disabled && journalBefore) loadJournal();
  else if (!olderJournal.disabled) el("journal-status").textContent = "Записей этого типа пока нет.";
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
const arenaButton = el("arena");
const arenaDialog = el("arena-confirm");
const arenaError = el("arena-error");
const arenaSend = el("arena-send");
let arenaRequest;

function renderArena(snapshot) {
  const cooling = Math.max(0, Math.ceil(((snapshot.arena_ready_at_tick || 0) - snapshot.tick) / TICKS_PER_SECOND));
  let remaining = "";
  if (cooling >= 3600) remaining = `${Math.floor(cooling / 3600)} ч ${Math.floor(cooling % 3600 / 60)} мин`;
  else if (cooling >= 60) remaining = `${Math.floor(cooling / 60)} мин ${cooling % 60} с`;
  else if (cooling) remaining = `${cooling} с`;
  const reason = snapshot.arena?.phase === "search" ? "Герой ищет соперника"
    : snapshot.arena ? "Идёт поединок"
    : cooling ? `Арена откроется через ${remaining}`
    : snapshot.arena_block || (snapshot.prana < 100 ? "Нужна полная прана" : "");
  arenaButton.disabled = Boolean(reason || arenaRequest || snapshot.arena_cooldown_ticks == null);
  const label = reason || "Отправить на арену";
  el("arena-control").title = label;
  arenaButton.setAttribute("aria-label", label);
}

arenaButton.addEventListener("click", () => {
  if (!state || arenaButton.disabled) return;
  arenaError.hidden = true;
  el("arena-prize").textContent = `Победа принесёт ${10 + 2 * state.hero.level} золота и +5 доверия. Шансы на вещь — 15% эпическая, 2% легендарная.`;
  arenaDialog.showModal();
});
arenaSend.addEventListener("click", async () => {
  if (arenaRequest) return;
  arenaRequest = randomId();
  arenaSend.disabled = true;
  renderArena(state);
  try {
    const next = await api("/api/world/arena", {request_id: arenaRequest});
    render(next);
    arenaDialog.close();
  } catch (error) {
    arenaError.textContent = error.message;
    arenaError.hidden = false;
  } finally {
    arenaRequest = null;
    arenaSend.disabled = false;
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
  const cooldownText = cooling < 60 ? `${cooling} с` : `${Math.floor(cooling / 60)} мин ${cooling % 60} с`;
  const negativeUnavailable = hero.hp <= 1 && hero.gold === 0;
  const blocked = requestBusy || possessionBusy || paused || sign_pending || cooling > 0 || prana < 25 ||
    divine_trust === 0 || snapshot.possession?.active || snapshot.arena;
  el("positive").disabled = Boolean(blocked);
  el("negative").disabled = Boolean(blocked || negativeUnavailable);
  const [icon, text] = signFeedback ? ["!", signFeedback.text]
    : snapshot.possession?.active ? ["◇", "Во время вселения знаки недоступны"]
    : snapshot.arena ? ["⚔", "Во время поединка знаки недоступны"]
    : requestBusy ? ["…", "Отправляем знак"]
    : paused ? ["Ⅱ", "Мир на паузе"]
    : divine_trust === 0 ? ["◇", "Наблюдайте за героем 30 секунд. Победа или сдача поручения вернёт доверие."]
    : sign_pending ? ["…", "Осмысливает знак"]
    : cooling ? ["◷", `Следующий знак через ${cooldownText}`]
    : prana < 25 ? ["◇", "Прана восстанавливается молитвой в храме"]
    : negativeUnavailable ? ["◇", "Отрицательный знак недоступен при 1 HP и без золота"]
    : travel ? ["➜", "В пути · знаки доступны"]
    : recovery_end_tick ? ["+", "Приходит в себя в госпитале"]
    : ["⏵", "Действует самостоятельно"];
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
  look: "Оглядеть окрестности и заметить интересное.",
  inspect: "Рассмотреть ближайший предмет или обратиться к человеку.",
  unwind: "Найти маленькую радость в этом месте.",
  hunt: "Сорваться в погоню за врагом. Вселение закончится.",
};
const impulseCosts = {look: 5, inspect: 4, unwind: 6, hunt: 8};
const possessionHints = new Map([possessionToggle, possessionExit, ...possessionButtons].map(button => [
  button, {button: button.parentElement, badge: button.parentElement, trigger: button,
    above: possessionPad.contains(button) ? possessionPad : null, details: {}},
]));

function renderPossession(snapshot) {
  const mode = snapshot.possession;
  const yours = Boolean(mode?.yours);
  const blocked = possessionBusy || requestBusy ? "Подождите" : yours ? ""
    : mode?.active ? "Вселение открыто в другой вкладке"
    : mode?.entry_block || "";
  possessionToggle.setAttribute("aria-pressed", yours);
  possessionToggle.disabled = Boolean(blocked);
  const action = yours ? "Выйти из тела" : "Вселиться";
  possessionToggle.setAttribute("aria-label", action);
  possessionToggle.removeAttribute("title");
  possessionEye.hidden = yours;
  possessionExitIcon.toggleAttribute("hidden", !yours);
  possessionHints.get(possessionToggle).details = {
    name: action, description: blocked || (yours ? "Вернуться к внешней камере." : "Посмотреть глазами героя."),
  };
  possessionExit.disabled = Boolean(blocked) || !yours;
  if (yours) possessionHints.get(possessionExit).details = possessionHints.get(possessionToggle).details;
  pranaMeter.title = yours ? "Прана расходуется, пока вы в теле героя" : "Стоимость знака — 25 праны";
  el("hero-dream").toggleAttribute("data-possessed", yours);
  el("hero-dream").toggleAttribute("data-sleeping", yours && mode.sleeping);
  el("location").toggleAttribute("data-possessed", yours);
  possessionPad.hidden = !yours;
  for (const button of possessionButtons) {
    const id = button.dataset.impulse;
    const entry = mode?.impulses?.[id];
    const availability = possessionBusy ? "busy" : entry?.state || "unavailable";
    const reason = possessionBusy ? "Подождите" : entry?.reason || "";
    const cost = `${entry?.cost ?? impulseCosts[id]} праны`;
    button.disabled = !yours || availability !== "ready";
    button.parentElement.dataset.state = availability;
    button.setAttribute("aria-label", [button.dataset.label, cost, reason].filter(Boolean).join(" · "));
    const status = button.parentElement.querySelector(".impulse-reason");
    status.textContent = reason;
    status.hidden = availability === "ready" || !reason;
    const hint = possessionHints.get(button);
    hint.details = {name: button.dataset.label, description: reason || impulseDescriptions[id],
      remaining: cost};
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
  photo.alt = "Открытка глазами героя";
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
  result.textContent = event.details.label;
  result.hidden = false;
  clearTimeout(impulseResultTimer);
  impulseResultTimer = setTimeout(() => { result.hidden = true; }, 5500);
}

function drawSignCooldown(now) {
  const arenaRemaining = Math.max(0, Math.min(1,
    ((state.arena_ready_at_tick || 0) - displayTick(now)) / (state.arena_cooldown_ticks || 1)));
  arenaButton.style.setProperty("--arena-cooldown", `${arenaRemaining}turn`);
  const remainingTicks = state.sign_ready_tick - displayTick(now);
  const duration = state.sign_cooldown_ticks ?? 10 * TICKS_PER_SECOND;
  const remaining = Math.max(0, Math.min(1, remainingTicks / duration));
  if (remaining === drawnCooldown) return;
  drawnCooldown = remaining;
  influence.style.setProperty("--sign-cooldown", `${remaining}turn`);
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
  effectTooltipName.textContent = name;
  effectTooltipDescription.textContent = description;
  effectTooltipMeta.textContent = [source && `Источник — ${source}`, remaining].filter(Boolean).join(" · ");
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
  ["ward", "Оберег героя", "по герою", "shield", "blessing"],
  ["foe_exposed", "Противник уязвим", "по противнику", "sword", "blessing"],
  ["frailty", "Уязвимость героя", "по герою", "frailty", "curse"],
  ["foe_barrier", "Оберег противника", "по противнику", "shield", "curse"],
  ["headwind", "Встречный ветер", "Задерживает героя на месте, пока действует знак.", "wind", "curse"],
].map(([id, name, description, icon, kind]) => Object.assign(effectBadge(icon, kind), {id, name, description}));
const effectIcons = {
  tipsy: "mug", drunk: "mug", legless: "mug", full: "meal",
  rested: "moon", broken_sleep: "moon", sleepless: "moon", night_fatigue: "moon",
  sunny: "sun", storm_fear: "storm", soaked: "drop", dungeon_chill: "drop",
};
const statusBadges = new Map();
const compactEffects = matchMedia("(max-width: 560px)");
const moreEffects = document.createElement("li");
moreEffects.className = "active-effect-more";
moreEffects.hidden = true;
const moreEffectsButton = document.createElement("button");
moreEffectsButton.type = "button";
moreEffectsButton.setAttribute("aria-expanded", "false");
moreEffects.append(moreEffectsButton);
activeEffects.append(moreEffects);
moreEffectsButton.addEventListener("click", () => {
  const expanded = activeEffects.toggleAttribute("data-expanded");
  moreEffectsButton.setAttribute("aria-expanded", String(expanded));
  limitEffectBadges();
});
compactEffects.addEventListener("change", limitEffectBadges);

function limitEffectBadges() {
  const entries = [...activeEffects.querySelectorAll(".active-effect:not([hidden])")];
  const expanded = activeEffects.hasAttribute("data-expanded");
  const limit = compactEffects.matches ? 3 : 5;
  entries.forEach((entry, index) => entry.toggleAttribute("data-overflow", !expanded && index >= limit));
  moreEffects.hidden = entries.length <= limit;
  moreEffectsButton.textContent = expanded ? "Свернуть" : `Ещё ${entries.length - limit}`;
  if (activeEffects.lastElementChild !== moreEffects) activeEffects.append(moreEffects);
}

function effectTime(seconds) {
  if (seconds < 60) return `${seconds} с`;
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

function updateEffectBadge(entry, count, details, level) {
  entry.details = details;
  entry.badge.hidden = false;
  entry.counter.hidden = !count;
  if (entry.counter.textContent !== count) entry.counter.textContent = count;
  const name = [details.name, ["", "Ⅰ", "Ⅱ", "Ⅲ"][level]].filter(Boolean).join(" ");
  if (entry.label.textContent !== name) entry.label.textContent = name;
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
      : `Урон следующих попаданий ${description} ${modifier > 0 ? "+" : "−"}${Math.abs(modifier)}.`;
    updateEffectBadge(entry, count, {name, description: effectDescription, source: "Божественный знак",
      remaining: timed ? `Осталось ${count}` : `Осталось попаданий — ${remaining}`});
  }
  const companionSkills = (snapshot.party || []).filter(member => member.buff?.id).map(member => ({
    ...member.buff, kind: "blessing", source: member.name, expires_tick: null, inactive: true,
  }));
  const rage = snapshot.rage?.until_tick > snapshot.tick ? [{
    id: "rage", name: "Ярость", description: "Герой только нападает. Урон обеих сторон повышен.",
    icon: "sword", kind: "blessing", tone: "neutral", source: "Охота", expires_tick: snapshot.rage.until_tick,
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
      remaining: effect.inactive ? "Применяется в бою · сейчас не действует"
        : permanent ? "Постоянный эффект" : `Осталось ${count}`,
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

const classMarks = ["⚔", "✦", "➶", "✚"];

function renderCharacterFrame(frame, character) {
  const part = selector => frame.querySelector(selector);
  renderHeroPortrait(part(".portrait"), character);
  const name = part(".hero-stats h3");
  name.textContent = name.title = character.name;
  const classIcon = part(".hero-class-icon");
  classIcon.textContent = classMarks[character.class_icon] ?? "◇";
  classIcon.dataset.classIcon = character.class_icon ?? "";
  const specialization = part(".hero-specialization");
  specialization.textContent = specialization.title = character.class || "Без класса";
  const level = part(".hero-level");
  level.textContent = character.level;
  level.title = `Уровень ${character.level}`;
  const health = part(".health meter");
  health.max = character.max_hp;
  health.value = character.hp;
  part(".health span").textContent = `${character.hp} / ${character.max_hp}`;
  const experience = part(".hero-experience meter");
  const threshold = character.next_level_xp;
  experience.max = threshold ?? 1;
  experience.value = threshold == null ? experience.max : character.xp;
  experience.setAttribute("aria-label", threshold == null
    ? "Достигнут максимальный уровень"
    : "Опыт до следующего уровня");
  const xpFormat = threshold >= 10_000_000 ? largeExperience : tokenFormat;
  const experienceValue = threshold == null
    ? "Макс. уровень" : `${xpFormat.format(character.xp)} / ${xpFormat.format(threshold)}`;
  experience.title = `Опыт · ${experienceValue}`;
  experience.setAttribute("aria-valuetext", experienceValue);
}

function adventurerName(member) {
  const label = document.createElement("span");
  label.className = "adventurer-name";
  if (classMarks[member.class_icon]) {
    const mark = document.createElement("span");
    mark.textContent = classMarks[member.class_icon];
    mark.setAttribute("aria-label", member.class);
    mark.setAttribute("role", "img");
    label.title = member.class;
    label.dataset.classIcon = member.class_icon;
    label.append(mark, " ");
  }
  if (member.looking_for_group && member.hire_price) {
    label.title = [label.title, `Найм — ${member.hire_price} золота за вылазку`].filter(Boolean).join(" · ");
  } else if (member.outing) {
    const activity = socialActivities[member.outing.pastime?.action] || "В одиночном походе";
    label.title = [label.title, activity].filter(Boolean).join(" · ");
  }
  label.append(member.name);
  return label;
}

function renderMapClock({tick, dawn_hour, day_cycle_ticks, is_night}) {
  const minutesPerDay = 24 * 60;
  const elapsedMinutes = Math.floor((tick % day_cycle_ticks) * minutesPerDay / day_cycle_ticks);
  const minutes = (dawn_hour * 60 + elapsedMinutes) % minutesPerDay;
  const time = [Math.floor(minutes / 60), minutes % 60].map(value => String(value).padStart(2, "0")).join(":");
  el("map-clock").toggleAttribute("data-night", Boolean(is_night));
  el("map-clock-tooltip").textContent = `${is_night ? "Ночь" : "День"} · ${time}`;
}

const dialoguePortrait = el("dialogue-portrait");
let dialogueTradeKey;
dialoguePortrait.addEventListener("load", () => { dialoguePortrait.hidden = false; });
dialoguePortrait.addEventListener("error", () => { dialoguePortrait.hidden = true; });

function renderSceneDialogue(snapshot) {
  const scene = snapshot.conversation;
  const conversation = scene && spokenDialogue?.seq === scene.seq
    ? spokenDialogue : scene ?? snapshot.reaction ?? snapshot.ambient_dialogue;
  const panel = el("scene-dialogue");
  panel.hidden = !conversation?.line;
  if (panel.hidden) return;

  const {npc: id, seq, line, speaker, speaker_name: speakerName, speaker_role: speakerRole} = conversation;
  const ownHero = id === "hero";
  const adventurer = [...(snapshot.party || []), ...(snapshot.guild_adventurers || []),
    ...(snapshot.shared_actors || [])].find(actor => actor.id === id);
  const npc = snapshot.npcs?.find(actor => actor.id === id);
  const look = ownHero ? snapshot : adventurer ?? npc?.look;
  const level = ownHero ? snapshot.hero.level : adventurer?.level;
  const icon = ownHero ? snapshot.hero_class_icon : adventurer?.class_icon;
  const className = ownHero ? snapshot.hero_class : adventurer?.class;

  const portraitUrl = speakerPortrait(look);
  if (dialoguePortrait.getAttribute("src") !== portraitUrl) {
    dialoguePortrait.hidden = true;
    if (portraitUrl) dialoguePortrait.src = portraitUrl;
    else dialoguePortrait.removeAttribute("src");
  }
  el("dialogue-speaker").textContent = ownHero ? snapshot.name : adventurer?.name ?? speakerName ?? speaker;
  const role = el("dialogue-role");
  role.textContent = speakerRole ?? "";
  role.hidden = !speakerRole;
  el("dialogue-character").hidden = level == null && !speakerRole;
  const classBadge = el("dialogue-class");
  classBadge.hidden = level == null;
  classBadge.textContent = classMarks[icon] ?? "◇";
  classBadge.title = className || "Без класса";
  classBadge.setAttribute("aria-label", classBadge.title);
  const levelBadge = el("dialogue-level");
  levelBadge.hidden = level == null;
  levelBadge.textContent = level == null ? "" : `${level} ур.`;

  const message = el("dialogue-line");
  const key = `${id}:${seq}`;
  if (message.textContent !== line || panel.dataset.message !== key) {
    message.textContent = line;
    el("scene-dialogue-scroll").scrollTop = 0;
    panel.dataset.message = key;
  }
  const tradeItems = scene?.seq === seq ? scene.trade_items || [] : [];
  const tradeKey = JSON.stringify(tradeItems);
  if (dialogueTradeKey !== tradeKey) {
    dialogueTradeKey = tradeKey;
    const list = el("dialogue-trade-items");
    list.hidden = !tradeItems.length;
    list.replaceChildren(...tradeItems.map(tradeItemRow));
  }
}

function updateSceneSnapshot(snapshot) {
  window.heroRemoteSnapshot = JSON.stringify({
    ...snapshot, less_motion: lessMotion.checked, combat_blood: combatBlood.checked,
  });
}

function render(snapshot) {
  if (state && snapshot.revision < state.revision) return;
  frameTime = performance.now();
  playEventAudio(state, snapshot);
  renderShowcase(snapshot, !state);
  renderImpulseResult(snapshot);
  state = snapshot;
  syncDialogue();
  updateSceneSnapshot(snapshot);
  el("welcome").hidden = true;
  el("game").hidden = false;
  usage.hidden = false;
  el("sound-settings").hidden = false;
  renderTradeOffer(state);
  renderConversationThread(state);
  renderMarketAuction(state);
  renderArena(state);
  updateEventFeed(state.feed || [], state.events || []);
  status(state.paused ? "Пауза" : "Мир активен", state.paused ? "idle" : "live");
  const hero = state.arena?.phase === "fight" ? {...state.hero,
    hp: state.arena.hero_hp ?? state.hero.hp, max_hp: state.arena.hero_max_hp ?? state.hero.max_hp} : state.hero;
  renderCharacterFrame(el("hero-card"), {
    ...hero, name: state.name, gender: state.gender, appearance: state.appearance,
    class: state.hero_class, class_icon: state.hero_class_icon,
  });
  el("hero-heading").setAttribute("aria-label", `Открыть карточку героя · ${el("condition").title}`);
  el("sheet-experience").textContent = el("experience").title;
  el("gold").textContent = hero.gold;
  renderHeroPortrait(el("sheet-portrait"), state);
  el("sheet-name").textContent = state.name;
  el("sheet-level").textContent = `Ур. ${hero.level}`;
  el("sheet-level").title = `Уровень ${hero.level}`;
  el("sheet-class").textContent = state.hero_class || "Без класса";
  el("sheet-class").dataset.classIcon = state.hero_class_icon ?? "";
  renderHeroSkills(state);
  renderQuests(state.quests ?? (state.quest ? [state.quest] : []));
  const party = state.party || [];
  const waiting = state.guild_adventurers || [];
  const enemyNames = state.enemy_names || {};
  renderHeroParty(party, enemyNames);
  const underground = state.delve_level != null;
  const fortress = state.fortress;
  el("map-heading").textContent = fortress?.floor
    ? `${state.known_map.dungeon.biome_name || "Горный Затвор"} · этаж ${fortress.floor}/${fortress.floors} · ${state.delve_level} ур.`
    : underground ? `${state.known_map.dungeon.biome_name || "Подземелье"} · ${state.delve_level} ур.`
    : fortress?.eligible && fortress.parts < fortress.total_parts
      ? `Карта · детали ключа ${fortress.parts}/${fortress.total_parts}` : "Карта";
  const mapAdventurers = el("map-adventurers");
  mapAdventurers.hidden = underground || waiting.length + party.length === 0;
  mapAdventurers.replaceChildren();
  for (const [group, prefix] of [[waiting.filter(member => member.guild_waiting ?? !member.outing), "◆ Гильдия"],
    [waiting.filter(member => !(member.guild_waiting ?? !member.outing)), "◆ В походе"], [party, "● Спутники"]]) {
    if (!group.length) continue;
    if (mapAdventurers.hasChildNodes()) mapAdventurers.append(" · ");
    mapAdventurers.append(prefix + " · ");
    group.forEach((member, index) => {
      if (index) mapAdventurers.append(", ");
      mapAdventurers.append(adventurerName(member));
    });
  }
  const rareEnemies = state.rare_enemies || [];
  const mapRares = el("map-rares");
  mapRares.hidden = !underground || !rareEnemies.length;
  mapRares.replaceChildren(...rareEnemies.map(monster => {
    const label = document.createElement("span");
    label.dataset.rarity = monster.rarity;
    label.textContent = `${rarities[monster.rarity].mark} [${monster.level}] ${enemyNames[monster.kind]}`;
    return label;
  }));
  renderBackpack(state.inventory || [], state.inventory_capacity ?? 0, state.healing_cooldown ?? 0);
  renderAmmunition(state.ammunition || []);
  renderEquipment(state);
  renderDiscoveries(state);
  el("prana").textContent = state.prana > 0 && state.prana < 1
    ? state.prana.toLocaleString("ru") : Math.floor(state.prana);
  pranaMeter.value = state.prana;
  const trust = state.divine_trust ?? 50;
  el("divine-trust").textContent = trust;
  el("divine-trust-meter").value = trust;
  renderSignStatus(state);
  renderPossession(state);
  drawSignCooldown(frameTime);
  renderActiveEffects(state);
  const nodes = new Map((state.known_map?.nodes || []).map(n => [n.id, n]));
  const place = nodes.get(state.location);
  updateMusic(place?.zone ?? "town", underground, state.is_night);
  const location = place?.label || state.location;
  const destination = nodes.get(state.goal_destination || state.travel?.destination)?.label ||
    (state.travel?.portal_direction === "stairs" ? "Лестница" : state.travel?.portal ? "Подземный спуск"
      : underground && state.travel ? "Неисследованный проход" : "");
  const position = destination ? `→ ${destination}` : location;
  el("location-label").textContent = position;
  el("location").title = position;
  renderMapClock(state);
  const rival = state.arena?.phase === "fight" ? state.arena.opponent : null;
  const fight = rival ? {enemy_id: "arena-opponent", enemy_hp: rival.hp, enemy_max_hp: rival.max_hp,
    level: rival.level, round_id: state.arena.round} : state.combat;
  const target = el("target-panel");
  target.hidden = !fight;
  if (fight) {
    const kind = fight.enemy_id.split("-")[0];
    const enemyName = rival?.name || enemyNames[kind] || "Противник";
    if (rival) {
      const portrait = el("target-portrait");
      const image = portrait.querySelector("img");
      const source = speakerPortrait(rival);
      if (source && image.getAttribute("src") !== source) image.src = source;
      image.hidden = !source;
      portrait.querySelector("span").hidden = Boolean(source);
      window.heroRemoteTargetPreview = "";
    } else {
      renderTargetPortrait(kind);
    }
    const mark = rarities[fight.rarity]?.mark;
    target.dataset.rarity = fight.rarity || "";
    el("target-name").textContent = mark ? `${mark} ${enemyName}` : enemyName;
    el("target-level").textContent = fight.level ? `${fight.elite ? "Элита · " : ""}Уровень ${fight.level}` : "";
    const health = el("target-health");
    health.max = fight.enemy_max_hp;
    health.value = fight.enemy_hp;
    el("target-health-value").textContent = `${fight.enemy_hp} / ${fight.enemy_max_hp}`;
  } else {
    window.heroRemoteTargetPreview = "";
  }
  const chest = state.chests?.find(entry => entry.location === state.location);
  const activity = el("activity");
  activity.dataset.rarity = fight?.rarity || "";
  const assistance = fight && state.events?.findLast(event =>
    event.kind === "round_resolved" && Object.hasOwn(event.details.choices || {}, fight.enemy_id));
  const helpers = party.filter(member => assistance?.details.assistance?.[member.id]);
  const aid = helpers.length ? ` · Помогают: ${helpers.map(member => member.name).join(", ")}` : "";
  const skill = {quake: "Готовит сокрушительный удар", mend: "Готовит самолечение"}[fight?.elite_skill];
  const pack = state.room_encounters?.find(entry => entry.location === state.location);
  const threat = pack?.count > 1 ? ` · Врагов в комнате: ${pack.count}` : "";
  const pastime = {
    hunt_forest: "Охотится на Лесной меже", hunt_creek: "Охотится у ручья", hunt_quarry: "Охотится в каменоломне",
    hunt_meadow_burrows: "Охотится у Луговых нор", hunt_old_cellar: "Охотится в Старом погребе",
    hunt_fallow_orchard: "Охотится в Заброшенном саду", hunt_birch_edge: "Охотится на Берёзовой опушке",
    hunt_river_stones: "Охотится у Прибрежных камней",
    hunt_supplies: "Охотится за припасами",
    ...socialActivities, tavern_sleep: "Идёт снять комнату",
    practice_ability: "Отрабатывает умение на чучеле",
  }[state.pastime?.action];
  const healingWait = Math.ceil((state.healing_ready_tick - state.tick) / TICKS_PER_SECOND);
  renderSceneDialogue(state);
  activity.textContent = state.arena?.phase === "search" ? "Ищет соперника на Сыпучем круге"
    : state.sign_wait_until > state.tick ? "Ветер задержал героя. Возражения унесло."
    : state.travel?.portal
    ? ({stairs: "Переходит на другой этаж", exit: "Выходит на поверхность",
        enter: "Входит в подземелье"}[state.travel.portal_direction] ?? "Идёт через переход")
    : fight
    ? `${rival ? "Арена" : "Бой"} · раунд ${fight.round_id}${fight.night_empowered ? " · Ночное усиление врага" : ""}${threat}${skill ? ` · ${skill}` : ""}${aid}`
    : state.travel ? state.travel.purpose || "В пути"
    : state.chest_visit?.phase === "approach" ? "Осматривает сундук"
    : state.praying ? "Молится в храме"
    : pastime ? pastime
    : state.is_night && state.location === "market" ? "Аукцион закрыт до утра"
    : state.auction && !state.is_night ? `Аукцион · лот из ${state.auction.quantity} · ставка ${state.auction.price} золота`
    : state.recovery_end_tick ? "Приходит в себя в госпитале"
    : healingWait > 0 && hero.hp * 4 <= hero.max_hp ? `Ждёт восстановления · ${healingWait} с`
    : state.location === "guild_board" && waiting.some(member => member.looking_for_group)
      ? `Наёмники · ${waiting.find(member => member.looking_for_group).hire_price} золота за спутника`
    : chest ? (chest.open ? "У открытого сундука" : "У закрытого сундука")
    : state.rest_until > state.tick ? "Спит в комнате таверны" : "";
  activity.title = activity.textContent;
  drawMinimap();
}

const mapArt = {};
for (const name of ["ground", "road", "landmarks"]) {
  const image = new Image();
  image.onload = () => {
    mapArt[name] = image;
    mappedPlaces = undefined;
    if (state) drawMinimap();
  };
  image.src = `/art/world/${name}.webp`;
}

// Sprite order follows the two rows of the landmark sheet, left to right.
const mapLandmarkIcons = new Map([
  ["square", 0], ["forest", 1], ["dungeon_entry", 2], ["guild_gate", 3],
  ["fortress_gate", 4], ["sea_pier", 5], ["crossroads", 6], ["ford", 7],
  ["old_cellar", 2], ["trade_port", 5], ["ferry", 5], ["forest_camp", 1], ["watch_oak", 1],
]);
const overviewLandmarks = new Set(["square", "forest", "dungeon_entry", "guild_gate", "fortress_gate", "sea_pier"]);
const atlasLabels = new Set(["field", "quarry_office", "quarry_upper", "west_post", "charcoal_camp", "east_post", "mountain_pass"]);

function atlas(layer, graph, detailed, showLabels = detailed) {
  const {nodes, terrain, dungeon} = graph;
  const art = layer.getContext("2d");
  const {width, height} = layer;
  const xs = nodes.map(node => node.x);
  const ys = nodes.map(node => node.y);
  const bounds = terrain?.bounds || dungeon?.bounds;
  if (bounds) {
    xs.push(bounds[0], bounds[2]);
    ys.push(bounds[1], bounds[3]);
  }
  const minX = Math.min(...xs), minY = Math.min(...ys);
  const dx = Math.max(1, Math.max(...xs) - minX), dy = Math.max(1, Math.max(...ys) - minY);
  const margin = detailed ? 24 : 7;
  const scale = Math.min((width - margin * 2) / dx, (height - margin * 2) / dy);
  const project = ([x, y]) => [(width - dx * scale) / 2 + (x - minX) * scale,
                               (height - dy * scale) / 2 + (y - minY) * scale];

  const trace = points => {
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
  const spot = (point, rx, ry, color) => {
    art.fillStyle = color;
    art.beginPath();
    art.ellipse(...project(point), rx, ry, 0, 0, Math.PI * 2);
    art.fill();
  };
  const paper = art.createLinearGradient(0, 0, width, height);
  paper.addColorStop(0, "#929663");
  paper.addColorStop(.52, "#a0a273");
  paper.addColorStop(1, "#7b865b");
  art.fillStyle = paper;
  art.fillRect(0, 0, width, height);
  art.lineCap = "round";
  art.lineJoin = "round";
  art.imageSmoothingQuality = "high";

  if (dungeon) {
    const [shadow, wall, ...stone] = ({
      bastion: ["#23222b", "#8f8197", "#625e6b", "#55525e", "#68606c", "#5b565e"],
      foundry: ["#2b2123", "#ab745b", "#76574d", "#5a4444", "#6c5050", "#845849"],
      depths: ["#1b2134", "#8497bb", "#4c567c", "#505474", "#465d76", "#5c6387"],
    })[dungeon.biome] || ["#1c232a", "#89908b", "#626e67", "#53615e", "#596463", "#64695d"];
    art.fillStyle = shadow;
    art.fillRect(0, 0, width, height);
    const occupied = new Set(dungeon.tiles.map(tile => tile.join(",")));
    const fogEdges = new Set(dungeon.openings.map(edge => edge.join(",")));
    for (const [x, y] of dungeon.tiles) {
      const [px, py] = project([x - .5, y - .5]);
      art.fillStyle = stone[(x * 11 + y * 13 + 600) % stone.length];
      art.fillRect(px, py, scale + .25, scale + .25);
      for (const [dx, dy] of [[0, -1], [0, 1], [-1, 0], [1, 0]]) {
        if (occupied.has(`${x + dx},${y + dy}`)) continue;
        const [ex, ey] = project([x + dx * .5, y + dy * .5]);
        art.fillStyle = fogEdges.has([x, y, dx, dy].join(",")) ? "#2a383f" : wall;
        art.fillRect(ex - (dx ? 1 : scale / 2), ey - (dy ? 1 : scale / 2),
                     dx ? 2 : scale, dy ? 2 : scale);
      }
    }
  }
  if (terrain) {
    if (mapArt.ground) {
      art.save();
      art.globalAlpha = .6;
      art.drawImage(mapArt.ground, 0, 0, width, height);
      art.restore();
    }
    if (terrain.coast) {
      const shore = terrain.coast.line;
      const top = project(shore[0]), bottom = project(shore.at(-1));
      const blue = art.createLinearGradient(0, 0, top[0] + 9, 0);
      blue.addColorStop(0, "#356777");
      blue.addColorStop(1, "#7ab4a9");
      art.fillStyle = blue;
      art.beginPath();
      art.moveTo(0, 0);
      art.lineTo(top[0], 0);
      for (const point of shore) art.lineTo(...project(point));
      art.lineTo(bottom[0], height);
      art.lineTo(0, height);
      art.closePath();
      art.fill();
      line([[shore[0][0], minY - 10], ...shore, [shore.at(-1)[0], minY + dy + 10]],
        "#aad3bb88", Math.max(1, scale * .55));
      const [left, z0, right, z1] = terrain.coast.deck;
      const [x0, y0] = project([left, z0]), [x1, y1] = project([right, z1]);
      art.fillStyle = "#835a3c";
      art.fillRect(x0, y0 - 1, x1 - x0, y1 - y0 + 2);
      art.fillStyle = "#c6a471";
      art.fillRect(x0 + 1, y0, x1 - x0 - 1, y1 - y0);
      if (showLabels) {
        const [edgeX] = project(shore[3]);
        art.save();
        art.translate(edgeX * .45, height * .24);
        art.rotate(-Math.PI / 2);
        art.font = "italic 700 16px Georgia";
        art.textAlign = "center";
        art.fillStyle = "#eff3d5";
        art.fillText(terrain.coast.label, 0, 0);
        art.restore();
      }
    }
    for (const [x, y, rx, ry] of terrain.groves) {
      const [px, py] = project([x, y]);
      const shade = art.createRadialGradient(px, py, rx * scale * .15, px, py, rx * scale);
      shade.addColorStop(0, "#4a6748aa");
      shade.addColorStop(1, "#4a674800");
      spot([x, y], rx * scale, ry * scale, shade);
    }
    if (terrain.lake) {
      const [x, y, radius] = terrain.lake;
      for (const [factor, color] of [[1, "#79936b"], [.91, "#7cb0a4"], [.72, "#58908d"]]) {
        spot([x, y], radius * factor * scale, radius * factor * scale * .86, color);
      }
    }
    for (const [x, y, radius, height] of terrain.mountains || []) {
      const [px, py] = project([x, y]);
      const r = radius * scale;
      art.fillStyle = "#6d7063";
      art.beginPath();
      art.moveTo(px - r, py + r * .45);
      art.lineTo(px + r * .14, py - height * scale * .52);
      art.lineTo(px + r, py + r * .47);
      art.closePath();
      art.fill();
      art.fillStyle = "#ddd9bd";
      art.beginPath();
      art.moveTo(px - r * .22, py - r * .34);
      art.lineTo(px + r * .14, py - height * scale * .52);
      art.lineTo(px + r * .39, py - r * .34);
      art.closePath();
      art.fill();
    }
    art.beginPath();
    for (const road of terrain.roads) trace(road);
    art.strokeStyle = "#76633e";
    art.lineWidth = Math.max(1.8, scale * 1.9);
    art.stroke();
    art.strokeStyle = "#c5a875";
    art.lineWidth = Math.max(1.15, scale * 1.5);
    art.stroke();
    if (mapArt.road && detailed) {
      const pattern = art.createPattern(mapArt.road, "repeat");
      const [originX, originY] = project([0, 0]);
      const ratio = scale * 18 / mapArt.road.width;
      pattern.setTransform(new DOMMatrix([ratio, 0, 0, ratio, originX, originY]));
      art.save();
      art.globalAlpha = .7;
      art.strokeStyle = pattern;
      art.stroke();
      art.restore();
    }
    line(terrain.river, "#53785d", scale * (terrain.river_radius * 2 + .65));
    line(terrain.river, "#629f94", scale * terrain.river_radius * 2);
    line(terrain.river, "#83b5a4", scale * terrain.river_radius);
    for (const [x, y] of terrain.bridges) {
      line([[x - 1.8, y], [x + 1.8, y]], "#726042", scale * terrain.bridge_width);
      line([[x - 1.8, y], [x + 1.8, y]], "#b99663", scale * (terrain.bridge_width - .65));
    }
    for (const [x, y, radius, kind] of terrain.scenery) {
      if (kind === "rock") {
        spot([x, y], Math.max(1, scale * radius), Math.max(1, scale * radius * .7), "#737462");
      } else if (kind === "idol") {
        spot([x, y], scale * .56, scale * .70, "#695746");
      } else if (kind === "bush") {
        spot([x, y], scale * .58, scale * .48, "#657942");
      } else if (kind === "tree" || kind === "pine") {
        const r = scale * (.65 + radius);
        spot([x + .16, y + .23], r, r, "#384f3d");
        spot([x, y], r * .87, r * .88, x % 2 > .8 ? "#718846" : "#537140");
      }
    }
    for (const point of terrain.town_trees) spot(point, scale * .88, scale * .86, "#587644");
    spot([0, -1], 8 * scale, 5.3 * scale, "#cdb78f");
    for (const [site, rim, floor] of [[terrain.guild, "#5b7469", "#b5ad99"]]) {
      if (!site) continue;
      const [x, y, radius] = site;
      spot([x, y], scale * radius, scale * radius, rim);
      spot([x, y], scale * (radius - .75), scale * (radius - .75), floor);
    }
  }

  for (const route of graph.routes || []) {
    if (route.path.length < 2) continue;
    line(route.path, "#607241", Math.max(2, scale * .68));
    line(route.path, "#d6d38b", Math.max(1, scale * .36));
  }

  const places = new Map(nodes.map(node => [node.id, node]));
  const labels = [], sprites = [];
  for (const node of nodes) {
    const [px, py] = project([node.x, node.y]);
    const icon = mapLandmarkIcons.get(node.id);
    const overview = overviewLandmarks.has(node.id);
    const hasSprite = terrain && mapArt.landmarks && icon != null && (detailed || overview);
    const walls = node.entrance ? terrain?.fortress_walls : node.id === "dungeon_entry" ? terrain?.dungeon_lodge :
      node.id === "old_cellar" ? terrain?.cellar_entrance : null;
    const building = walls ? [walls[2] * 2] : terrain?.town_buildings[node.id];
    if (hasSprite) {
      const size = detailed ? (overview ? 40 : 29) : 18;
      sprites.push({px, py, icon, size, locked: node.locked});
    } else if (building) {
      const size = Math.max(2.5, building[0] * scale * .52);
      art.fillStyle = "#ead2a6";
      art.fillRect(px - size / 2, py - size / 4, size, size * .78);
      art.fillStyle = ({dungeon_entry: "#4d5650", old_cellar: "#71634b", fortress_gate: node.locked ? "#555367" : "#94724c",
        temple: "#426e6c", town_hall: "#426e6c"})[node.id] || "#9f513a";
      art.beginPath();
      art.moveTo(px - size * .65, py);
      art.lineTo(px, py - size * .75);
      art.lineTo(px + size * .65, py);
      art.closePath();
      art.fill();
    } else if (dungeon) {
      spot([node.x, node.y], scale * .34, scale * .34, "#e5b270");
    } else if (node.zone !== "town" || node.id === "square") {
      spot([node.x, node.y], scale * .78, scale * .78, node.zone === "dungeon" ? "#715e64" : "#e5ce9b");
    }
    if (showLabels) {
      const priority = overview ? 2 : Number(icon != null || atlasLabels.has(node.id));
      labels.push({name: node.label, px, py: py + 5, priority});
    }
  }
  sprites.sort((a, b) => a.py - b.py);
  for (const {px, py, icon, size, locked} of sprites) {
    const cell = mapArt.landmarks.width / 4;
    if (locked) art.globalAlpha = .64;
    art.drawImage(mapArt.landmarks, (icon % 4) * cell, Math.floor(icon / 4) * cell, cell, cell,
      px - size / 2, py - size + 4, size, size);
    art.globalAlpha = 1;
  }
  art.font = "700 13px system-ui";
  art.textAlign = "center";
  art.textBaseline = "top";
  art.lineWidth = 3;
  art.strokeStyle = dungeon ? "#1e2529" : "#364330";
  art.fillStyle = "#fff1d5";
  const used = sprites.map(({px, py, size}) => [px - size / 2, py - size + 4, px + size / 2, py + 4]);
  labels.sort((a, b) => b.priority - a.priority);
  for (const {name, px, py} of labels) {
    const half = art.measureText(name).width / 2 + 4;
    const x = Math.min(width - half - 2, Math.max(half + 2, px));
    const box = [0, 16].map(offset => [x - half, py + offset, x + half, py + offset + 16]).find(([l, t, r, b]) =>
      b <= height && !used.some(([left, top, right, bottom]) => l < right && t < bottom && r > left && b > top));
    if (!box) continue;
    used.push(box);
    art.strokeText(name, x, box[1]);
    art.fillText(name, x, box[1]);
  }
  return {places, project};
}

function drawMinimap() {
  const full = state.known_map;
  if (!full) return;
  const underground = state.delve_level != null;
  const nodes = full.nodes.filter(node => (node.zone === "dungeon" && node.id !== "dungeon_entry") === underground);
  const routes = full.opened_routes || [];
  const graph = underground ? {nodes, dungeon: full.dungeon} : {nodes, terrain: full.terrain, routes};
  const rooms = nodes.map(node => node.id).join(",");
  const mapKey = underground ? `${state.delve_id}:${rooms}:${full.dungeon.tiles.length}`
    : `${rooms}:${routes.map(route => route.id).join(",")}:${nodes.find(node => node.entrance)?.locked}`;
  const showLabels = !state.possession?.yours;
  const displayKey = `${mapKey}:${showLabels}`;
  if (displayKey === mappedPlaces) return;
  mappedPlaces = displayKey;
  minimapView = atlas(mapLayer, graph, false);
  fallbackView = atlas(fallbackLayer, graph, true, showLabels);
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

function paintMarker(art, layer, view, point, color, radius) {
  art.drawImage(layer, 0, 0);
  const companions = (state.party || []).map((_, index) =>
    [point[0] + (index % 2 ? 1 : -1) * radius * 1.15, point[1] + radius * .95]);
  const occupied = [[...point, radius + 5], ...companions.map(center => [...center, radius * .46 + 5])];
  const members = state.delve_level == null ? state.guild_adventurers || [] : [];
  const markers = [];
  for (const member of members) {
    const position = adventurerMapPosition(member);
    if (!position) continue;
    const anchor = view.project(position);
    const center = freeMarkerPoint(anchor, occupied, art.canvas);
    occupied.push([...center, 8.5]);
    markers.push({anchor, center});
  }
  art.strokeStyle = "#344629b3";
  art.lineWidth = 1;
  for (const {anchor, center} of markers) {
    if (anchor === center) continue;
    art.beginPath();
    art.moveTo(...anchor);
    art.lineTo(...center);
    art.stroke();
  }
  art.fillStyle = "#25616b";
  art.strokeStyle = "#fff4d5";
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
  art.arc(...point, radius, 0, Math.PI * 2);
  art.fillStyle = color;
  art.fill();
  art.strokeStyle = "#fff5c9";
  art.lineWidth = 2;
  art.stroke();
}

function draw(now) {
  requestAnimationFrame(draw);
  if (!state || document.hidden) return;
  drawSignCooldown(now);
  if (state.possession?.yours) {
    const elapsed = (displayTick(now) - state.tick) / TICKS_PER_SECOND;
    pranaMeter.value = Math.max(0, state.prana - elapsed * state.possession.rate);
  }
  if (!minimapView) return;
  const position = heroPosition(minimapView, now);
  if (!position) return;
  const [x, y] = minimapView.project(position);
  const color = state.combat ? "#c85238" : "#368646";
  const leg = state.travel?.start_tick;
  const partyKey = (state.party || []).map(member => member.id).join(",") + "|" +
    (state.guild_adventurers || []).map(member => `${member.id}:${adventurerMapPosition(member)?.join(",") || ""}`).join(";");
  const rareKey = (state.room_encounters || []).map(pack => `${pack.location}:${pack.count}`).join(",");
  if (!lastMiniMarker || x !== lastMiniMarker.x || y !== lastMiniMarker.y ||
      color !== lastMiniMarker.color || leg !== lastMiniMarker.leg ||
      partyKey !== lastMiniMarker.partyKey || rareKey !== lastMiniMarker.rareKey) {
    lastMiniMarker = {x, y, color, leg, partyKey, rareKey};
    paintMarker(mini, mapLayer, minimapView, [x, y], color, 5);
    const size = radar.canvas.width;
    const viewSize = 108;
    radar.clearRect(0, 0, size, size);
    radar.drawImage(minimap, x - viewSize / 2, y - viewSize / 2, viewSize, viewSize, 0, 0, size, size);
  }
  if (!canvas.hidden) {
    paintMarker(ctx, fallbackLayer, fallbackView, fallbackView.project(position), color, 7);
  }
}

async function heartbeat(visible = !document.hidden) {
  if (!state) return;
  try {
    const message = {tab_id: tab, seq: ++seq, visible_ready: visible, client_version: version};
    if (version >= 10) {
      const awaitingSpeech = state.conversation?.pending && soundEnabled && Number(dialogueVolume.value) &&
        (dialogueContext || russianVoices().length);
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
    if (err.status === 404) {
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
    status("Нет соединения", "error");
  }
}

const createForm = el("create");
const creatorSections = [...createForm.querySelectorAll("[data-creator-section]")];
const creatorProfiles = [...createForm.querySelectorAll("[data-creator-gender]")];
const creatorScene = el("creator-scene");
const creatorLoading = el("creator-loading");
const creatorDrag = el("creator-drag");
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
const bodyPresets = {
  0: {torso: 0, arms: 0, legs: 0},
  1: {torso: 2, arms: 2, legs: 2},
  2: {torso: 1, arms: 1, legs: 1},
};
const creatorGroups = [
  ["build", "Телосложение", [[0, "Среднее"], [1, "Крепкое"], [2, "Стройное"]]],
  ["skin", "Тон кожи", [[0, "Тёплый", "#d58a60"], [1, "Светлый", "#e8ad86"],
    [2, "Медный", "#a56643"], [3, "Тёмный", "#764831"]]],
  ["torso", "Торс", [[0, "Средний"], [1, "Узкий"], [2, "Широкий"]]],
  ["arms", "Руки", [[0, "Средние"], [1, "Тонкие"], [2, "Крепкие"]]],
  ["legs", "Ноги", [[0, "Средние"], [1, "Тонкие"], [2, "Мощные"]]],
  ["traits", "Черты лица", [[0, "Спокойные"], [3, "Суровые"], [5, "Мягкие"]], "face"],
  ["head", "Форма головы", [[0, "Округлая"], [2, "Широкая"]]],
  ["style", "Причёска", [[0, "Короткая"], [1, "Без волос"], [2, "Длинные"], [8, "Кудри"]], "hair"],
  ["hair-color", "Цвет волос", [[0, "Тёмный каштан", "#332318"], [1, "Каштан", "#7c482d"],
    [2, "Рыжий", "#9c452b"], [3, "Медовый", "#c89451"]], "hair_color"],
];
const preview = {gender: "male",
  appearance: {model: "meshy", ...bodyPresets[0], skin: 0, head: 0, face: 0, hair: 2, hair_color: 1},
  angle: -0.32, close: false, still: reducedMotion.matches, portraitRevision: 0};
const choicesByPart = new Map();
let appearanceCatalog = null;
let paintedPortraits = false;
const picturedOptions = new Set(["build", "face", "hair"]);
let creatorTimer;
let creatorViewUrl = "";
let creatorPreviewReady = false;

function sendPreview() {
  const usePaintedPortrait = paintedPortraits && appearanceCatalog;
  window.heroRemoteCreator = JSON.stringify(usePaintedPortrait ? {...preview, portraitRevision: -1} : preview);
}

function creatorArt(gender) {
  return gender === "female" ? "/art/creator/female" : "/art/creator";
}

function portraitUrl(gender, {face, hair, skin = 0, hair_color = 1}) {
  const color = hair === 1 ? 1 : hair_color;
  const palette = skin === 0 && color === 1 ? "" : `-skin-${skin}-color-${color}`;
  return `${creatorArt(gender)}/portrait-face-${face}-hair-${hair}${palette}.webp`;
}

function hasPilotPortrait(appearance) {
  return appearance?.model === "meshy" && [0, 3, 5].includes(appearance.face)
    && [0, 1, 2, 8].includes(appearance.hair);
}

function speakerPortrait(look) {
  if (!look?.appearance) return null;
  const {gender, appearance} = look;
  if (appearance.model === "catalog") return paintedCataloguePortrait(gender, appearance);
  return hasPilotPortrait(appearance) ? portraitUrl(gender, appearance) : null;
}

function renderHeroPortrait(element, {gender, appearance}) {
  element.dataset.gender = gender;
  const fromCatalog = paintedPortraits || appearance?.model === "catalog";
  const illustrated = fromCatalog || hasPilotPortrait(appearance);
  element.classList.toggle("has-custom-portrait", illustrated);
  if (illustrated) {
    const image = fromCatalog ? cataloguePortrait(gender, appearance ?? {}) : portraitUrl(gender, appearance);
    element.style.setProperty("--hero-portrait", `url("${image}")`);
  } else {
    element.style.removeProperty("--hero-portrait");
  }
}

function catalogCard(gender, part, value) {
  return `/art/creator/catalog/${gender}/${part}-${value}.webp`;
}

function cataloguePortrait(gender, appearance = {}, fallbackPart = "face") {
  if (paintedPortraits) return paintedCataloguePortrait(gender, appearance);
  const {face = 0, hair = 2} = appearance;
  return catalogCard(gender, fallbackPart, fallbackPart === "hair" ? hair : face);
}

function paintedCataloguePortrait(gender, {face = 0, hair = 2, skin = 0, hair_color = 1}) {
  const color = hair === 1 ? 1 : hair_color;
  return `/art/creator/catalog/painted/${gender}/face-${face}-hair-${hair}-skin-${skin}-color-${color}.webp`;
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
    buildCreatorOptions();
    syncCreatorOptions();
  } catch {
    // The legacy editor remains available in builds without the catalog.
  }
}

function syncCreatorOptions() {
  const build = Number(Object.keys(bodyPresets).find(id =>
    Object.entries(bodyPresets[id]).every(([part, value]) => preview.appearance[part] === value)));
  for (const [part, choices] of choicesByPart) {
    for (const [value, button] of choices) {
      button.setAttribute("aria-pressed", String(value === (part === "build" ? build : preview.appearance[part])));
      if (part === "hair_color") button.disabled = preview.appearance.hair === 1;
      if (picturedOptions.has(part)) {
        const selected = {...preview.appearance, [part]: value};
        const image = button.querySelector("img");
        const source = part === "build" ?
          (appearanceCatalog ? catalogCard(preview.gender, part, value) : `${creatorArt(preview.gender)}/build-${value}.webp`) :
          (appearanceCatalog ? cataloguePortrait(preview.gender, selected, part) : portraitUrl(preview.gender, selected));
        if (image.getAttribute("src") !== source) image.src = source;
      }
    }
  }
  const portrait = el("creator-portrait");
  const source = appearanceCatalog ? cataloguePortrait(preview.gender, preview.appearance) :
    portraitUrl(preview.gender, preview.appearance);
  if (portrait.getAttribute("src") !== source) portrait.src = source;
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
    legend.textContent = label;
    const buttons = document.createElement("div");
    buttons.className = "creator-values";
    buttons.classList.toggle("colors", Boolean(values[0][2]));
    buttons.classList.toggle("creator-cards", picturedOptions.has(part));
    buttons.classList.toggle("creator-builds", part === "build");
    const choices = new Map();
    for (const [value, name, color] of values) {
      const button = document.createElement("button");
      button.type = "button";
      if (color) {
        const swatch = document.createElement("span");
        swatch.style.setProperty("--swatch", color);
        button.append(swatch);
        button.title = name;
        button.setAttribute("aria-label", name);
      } else if (picturedOptions.has(part)) {
        const image = document.createElement("img");
        image.alt = "";
        image.loading = "lazy";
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
buildCreatorOptions();
syncCreatorOptions();

for (const button of creatorProfiles) {
  button.addEventListener("click", () => {
    if (preview.gender === button.dataset.creatorGender) return;
    preview.gender = button.dataset.creatorGender;
    for (const option of creatorProfiles) {
      option.setAttribute("aria-pressed", String(option === button));
    }
    el("creator-title").textContent = preview.gender === "female" ? "Создать героиню" : "Создать героя";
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
    preview.close = button.dataset.creatorSection !== "body";
    sendPreview();
  });
}

const pick = values => values[Math.floor(Math.random() * values.length)];
el("creator-random").addEventListener("click", () => {
  const appearance = {model: preview.appearance.model, ...pick(Object.values(bodyPresets))};
  for (const part of ["skin", "head", "face", "hair", "hair_color"]) {
    appearance[part] = pick([...choicesByPart.get(part).keys()]);
  }
  if (Object.keys(appearance).every(part => appearance[part] === preview.appearance[part])) {
    appearance.face = pick([...choicesByPart.get("face").keys()].filter(value => value !== appearance.face));
  }
  setAppearance(appearance);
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
  syncEquipmentPreview();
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
  if (event.origin !== location.origin || event.source !== creatorScene.contentWindow || el("welcome").hidden) return;
  if (event.data?.type === "hero-remote-creator-portrait") {
    if (!(paintedPortraits && appearanceCatalog) && event.data.revision === preview.portraitRevision &&
        typeof event.data.image === "string" && event.data.image.startsWith("data:image/png;base64,")) {
      el("creator-portrait").src = event.data.image;
    }
    return;
  }
  if (event.data !== "hero-remote-creator-ready") return;
  clearTimeout(creatorTimer);
  creatorPreviewReady = true;
  creatorLoading.hidden = false;
  creatorLoading.textContent = "";
  creatorDrag.hidden = false;
});

function showCreator(view) {
  document.body.classList.add("creator-active");
  el("welcome").hidden = false;
  if (view.godot) {
    creatorLoading.textContent = "Загружаем трёхмерную модель…";
    creatorScene.hidden = false;
    creatorScene.src = `${view.scene_url}?creator`;
    creatorTimer = setTimeout(() => {
      if (!creatorPreviewReady) creatorLoading.textContent = "Не удалось загрузить трёхмерную модель.";
    }, 20000);
  } else {
    creatorLoading.textContent = "Трёхмерная модель недоступна.";
  }
}

function showWorld(snapshot) {
  document.body.classList.remove("creator-active");
  clearTimeout(creatorTimer);
  if (creatorScene.hasAttribute("src")) {
    creatorScene.hidden = true;
    creatorScene.removeAttribute("src");
  }
  render(snapshot);
  if (creatorViewUrl) el("scene").src = creatorViewUrl;
}

const heroNames = {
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
  const button = createForm.querySelector('button[type="submit"]');
  if (button.disabled) return;
  button.disabled = true;
  const feedback = el("creator-error");
  feedback.textContent = "";
  try {
    const name = el("hero-name").value;
    showWorld(await api("/api/world", {name, gender: preview.gender, appearance: preview.appearance}));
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
      if (!snapshot.intervention) failure = "Герой сейчас не может принять знак";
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
  hint.button.addEventListener("pointerenter", event => {
    if (state && event.pointerType !== "touch") showEffectTooltip(hint);
  });
  hint.button.addEventListener("pointerleave", hideEffectTooltipAfterPointerLeaves);
  button.addEventListener("focus", () => { if (state) showEffectTooltip(hint); });
  button.addEventListener("blur", hideEffectTooltipAfterPointerLeaves);
  hint.button.addEventListener("click", () => {
    if (state && button.disabled && !possessionBusy) {
      showEffectTooltip(hint);
      effectTooltipPinned = true;
    }
  });
}

async function start() {
  try {
    version = (await api("/api/version")).client_version;
    const [view, portraits] = await Promise.all([
      api("/api/view"), api("/art/creator/catalog/painted/catalog.json").catch(() => null),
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
    window.heroRemoteAnimation = ["legacy", "mixamo"].includes(animation) ? animation : view.animation ?? "legacy";
    if (view.godot) {
      const scene = el("scene");
      window.addEventListener("message", (event) => {
        if (event.origin !== location.origin || event.source !== scene.contentWindow) return;
        if (event.data === "hero-remote-scene-ready") {
          scene.hidden = false;
          canvas.hidden = true;
          if (state) renderPossession(state);
        } else if (event.data?.type === "hero-remote-target-preview" &&
                   typeof event.data.target === "string" && typeof event.data.image === "string" &&
                   event.data.image.startsWith("data:image/png;base64,")) {
          targetPortraits.set(event.data.target, event.data.image);
          if (state?.combat?.enemy_id.split("-")[0] === event.data.target) renderTargetPortrait(event.data.target);
        } else if (event.data === "hero-remote-impact") {
          playSound("hit");
        } else if (event.data?.type === "hero-remote-combat-sound" &&
                   (combatSounds.includes(event.data.cue) || event.data.cue === "portal")) {
          playSound(event.data.cue);
        } else if (event.data?.type === "hero-remote-resident-greeting" && typeof event.data.line === "string") {
          const greeting = el("resident-greeting");
          greeting.textContent = `«${event.data.line}»`;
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
      creatorViewUrl = view.scene_url;
      // Every scene, the creator and the equipment preview included, reads the saved placement corrections.
      window.heroRemoteFit = JSON.stringify(view.fit);
    }
    try { showWorld(await api("/api/world")); await heartbeat(); }
    catch (err) {
      if (err.status !== 404) throw err;
      if (view.godot) await loadCreatorCatalog(view.scene_url);
      showCreator(view);
      status("Готово");
    }
    setInterval(() => { if (!document.hidden) heartbeat(); }, 1000);
    setInterval(refreshUsage, 5000);
    document.addEventListener("visibilitychange", () => {
      syncEquipmentPreview();
      heartbeat();
    });
  } catch (err) {
    status("Ошибка загрузки", "error");
    console.error("Не удалось загрузить игру", err);
  }
}
requestAnimationFrame(draw);
start();
