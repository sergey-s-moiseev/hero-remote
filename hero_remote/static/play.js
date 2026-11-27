const el = (id) => document.getElementById(id);
const status = (message, tone = "idle") => {
  const indicator = el("connection");
  if (indicator.textContent !== message) indicator.textContent = message;
  indicator.dataset.tone = tone;
};
const error = (message) => { el("error").textContent = message; };
const randomId = () => crypto.randomUUID();
const tab = randomId();
const TICKS_PER_SECOND = 4;
let version, state, seq = 0, requestBusy = false;
let signFeedback = null;
let frameTime = performance.now();
const canvas = el("map");
const ctx = canvas.getContext("2d");
const minimap = el("minimap");
const mini = minimap.getContext("2d");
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
const originalSounds = ["hit", "heal", "lightning"];
const effects = [
  "steps", "scroll", "quest", "reward", "coins", "loot", "rare_loot", "equip", "break", "chest",
  "potion", "encounter", "victory", "defeat", "portal", "bless", "curse", "wind", "forge", "prayer",
];
const sounds = Object.fromEntries([
  ...originalSounds.map(name => [name, new Audio(`/sound/${name}`)]),
  ...effects.map(name => [name, new Audio(`/effects/${name}.wav`)]),
]);
const music = {
  town: new Audio("/music/town.mp3"),
  exploration: new Audio("/music/exploration.mp3"),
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
  clerk: ["Milena", 0, 0.94, 1.02],
  innkeeper: ["Milena", 1, 0.88, 0.93],
  caretaker: ["Yuri", 2, 0.83, 0.86],
  guard: ["Milena", 3, 0.99, 1.12],
  guild_registrar: ["Yuri", 0, 1.04, 1.03],
  guild_instructor: ["Milena", 4, 1.02, 1.08],
  guild_ranker: ["Yuri", 1, 0.90, 0.89],
  guild_pet_trainer: ["Yuri", 3, 1.13, 1.04],
  blacksmith: ["Yuri", 4, 0.75, 0.94],
  tavern_server: ["Milena", 5, 1.18, 1.10],
  guild_server: ["Yuri", 5, 0.94, 0.96],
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
  if (completed) finishedDialogueSeq = playback.conversation.seq;
  stopDialogue();
  if (!document.hidden) heartbeat();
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
  const [family, slot, pitch, rate] = npcVoices[conversation.npc] ?? ["Milena", 0, 1, 1];
  const matching = voices.filter(candidate => voiceFamilies[family].test(candidate.name));
  const choices = matching.length ? matching : voices;
  const utterance = new SpeechSynthesisUtterance(conversation.line);
  utterance.voice = choices[slot % choices.length];
  utterance.lang = "ru-RU";
  utterance.pitch = pitch;
  utterance.rate = rate;
  utterance.volume = Number(dialogueVolume.value);
  playback.cancel = () => speech.cancel();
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
  } catch {
    if (activeDialogue === playback) playBrowserDialogue(playback, russianVoices());
  } finally {
    clearTimeout(deadline);
  }
}

function syncDialogue() {
  const conversation = state?.conversation;
  const canPlay = soundEnabled && !document.hidden && Number(dialogueVolume.value);
  if (activeDialogue && (!canPlay || conversation?.seq !== spokenDialogue.seq)) {
    stopDialogue();
    if (document.hidden) spokenDialogue = undefined;
  }
  if (!canPlay || !conversation?.line || spokenDialogue?.seq === conversation.seq) return;
  const voices = russianVoices();
  if (!dialogueContext && !voices.length) return;

  spokenDialogue = conversation;
  const playback = {conversation};
  activeDialogue = playback;
  applyVolume();
  playback.timeout = setTimeout(() => finishDialogue(playback, false), 24000);
  if (dialogueContext) playNeuralDialogue(playback);
  else playBrowserDialogue(playback, voices);
  if (activeDialogue === playback) heartbeat();
}

function zoneMix(zone) {
  return Object.fromEntries(Object.keys(music).map(name => [name, name === zone ? 1 : 0]));
}

function applyVolume() {
  const level = Number(volume.value);
  for (const sound of Object.values(sounds)) sound.volume = level * (activeDialogue ? .46 : .82);
  for (const [name, track] of Object.entries(music)) track.volume = Math.sqrt(musicMix[name]) * level;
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

function updateMusic(zone, underground) {
  const nextZone = underground ? "dungeon" : zone === "town" || zone === "guild" ? "town" : "exploration";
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
speech?.addEventListener("voiceschanged", syncDialogue);
window.addEventListener("pagehide", stopDialogue);
document.addEventListener("visibilitychange", syncAudio);

const actionCues = {
  travel_started: "steps", chest_examined: "scroll", chest_opened: "chest", equipped: "equip",
  gear_repaired: "forge", gear_replaced: "equip", potion_used: "potion", prayer: "prayer",
  trade: "coins", smith_trade: "coins", adventurer_trade: "coins", tavern_drink: "potion",
};
const eventCues = {
  encounter_started: "encounter", victory: "victory", defeat: "defeat", recovered: "prayer",
  quest_available: "scroll", quest_accepted: "quest", quest_objective: "quest", quest_reward: "reward",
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
  recovered: "Герой пришёл в себя в храме.",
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
  pot_lid: "shield", starter_outfit: "outfit", fine_outfit: "outfit",
  ironbound_rolling_pin: "rolling-pin", guard_outfit: "outfit",
};
const qualityNames = {
  gray: "Хлам", white: "Обычное", green: "Необычное",
  blue: "Редкое", purple: "Эпическое", gold: "Легендарное",
};
const skillLabels = {attack: "Атака", strike: "Удар", magic: "Магия", defend: "Защита", healing: "Лечение"};
const gearGlyphs = {
  sword: "⚔", rapier: "⚔", sabre: "⚔", dagger: "†", axe: "⚒", double_axe: "⚒",
  halberd: "⚒", hammer: "⚒", mace: "✣", spear: "↟", staff: "✧", wand: "✦",
  bow: "➶", crossbow: "➴", sling: "⤴", focus: "◇", tome: "▤", lantern: "♢",
};
const signStatus = {
  ward: "Оберег", frailty: "Уязвимость", foe_exposed: "Ослаблен противник", foe_barrier: "Оберег противника",
};

function itemStats(item) {
  if (!item?.level) return [];
  return [
    `${item.level} ур.`, item.damage ? `Урон ${item.damage}` : "",
    item.armor ? `Броня ${item.armor}` : "",
    ...Object.entries(item.bonuses || {}).map(([skill, value]) => `${skillLabels[skill]} +${value}`),
  ].filter(Boolean);
}

const equipmentPanel = el("equipment");
const equipmentModel = el("equipment-model");
const equipmentSlots = {main_hand: "Оружие", off_hand: "Щит", outfit: "Одежда", accessory: "Аксессуар"};
let wornItemsKey = "";
let wornListKey = "";
let displayedModelKey = "";

function renderEquipment(snapshot) {
  const equipment = snapshot.equipment || {};
  const details = snapshot.equipment_details || {};
  const visuals = Object.fromEntries(Object.entries(details).filter(([, item]) => item.visual)
    .map(([slot, item]) => [slot, {visual: item.visual}]));
  const key = JSON.stringify({gender: snapshot.gender, equipment, details: visuals});
  wornItemsKey = key;
  const listKey = JSON.stringify([key, snapshot.durability, snapshot.equipment_rarity, details]);
  if (wornListKey !== listKey) {
    wornListKey = listKey;
    el("worn-items").replaceChildren(...Object.entries(equipmentSlots).flatMap(([slot, label]) => {
      const item = equipment[slot];
      if (!item && slot === "accessory") return [];
      const term = document.createElement("dt");
      term.textContent = label;
      const name = document.createElement("dd");
      const description = details[slot];
      name.textContent = item ? description?.name || itemNames[item] || item : "Свободно";
      const condition = snapshot.durability?.[slot];
      if (item && condition) {
        const durability = document.createElement("span");
        durability.className = "item-durability";
        durability.classList.toggle("worn", condition.current * 2 <= condition.max);
        durability.textContent = `${condition.current}/${condition.max}`;
        durability.title = "Прочность";
        durability.setAttribute("aria-label", `Прочность ${condition.current} из ${condition.max}`);
        name.append(" ", durability);
      }
      const rarity = snapshot.equipment_rarity?.[slot];
      if (item && rarity) {
        const quality = document.createElement("span");
        quality.className = "item-quality";
        quality.dataset.itemRarity = rarity;
        quality.textContent = [qualityNames[rarity], ...itemStats(description)].filter(Boolean).join(" · ");
        name.append(quality);
      }
      return [term, name];
    }));
  }
  equipmentModel.hidden = displayedModelKey !== key;
  window.heroRemoteEquipmentPreview = equipmentPanel.open ? key : "";
}

equipmentPanel.addEventListener("toggle", () => {
  if (state) renderEquipment(state);
});
const rarities = {
  epic: {mark: "✦", label: "Эпическое", color: "#69408d"},
  legendary: {mark: "✹", label: "Легендарное", color: "#884708"},
};

let questListKey;
function renderQuests(quests) {
  const key = JSON.stringify(quests);
  if (questListKey === key) return;
  questListKey = key;
  const active = quests.filter(quest => quest.status !== "rewarded");
  const completed = quests.filter(quest => quest.status === "rewarded");
  const questRow = quest => {
    const row = document.createElement("li");
    row.dataset.status = quest.status;
    row.dataset.rarity = quest.rarity || "common";
    const title = document.createElement("strong");
    title.textContent = quest.level ? `[${quest.level}] ${quest.title}` : quest.title;
    const rarity = rarities[quest.rarity];
    if (rarity) {
      const mark = document.createElement("span");
      mark.className = "rarity-mark";
      mark.textContent = rarity.mark;
      mark.title = rarity.label;
      mark.setAttribute("role", "img");
      mark.setAttribute("aria-label", rarity.label);
      title.append(" ", mark);
    }
    const objective = document.createElement("p");
    objective.textContent = {
      available: "Ждёт добровольца",
      accepted: quest.objective,
      objective_complete: "✓ Сдать отчёт в приёмной гильдии",
    }[quest.status] || "";
    row.append(title);
    if (objective.textContent) row.append(objective);
    if (quest.xp && quest.status !== "rewarded") {
      const reward = document.createElement("p");
      reward.textContent = [`+${quest.xp} опыта`, quest.group_required ? "Нужны соучастники" : ""].filter(Boolean).join(" · ");
      row.append(reward);
    }
    return row;
  };
  el("active-quests").replaceChildren(...active.map(questRow));
  el("active-quests").hidden = active.length === 0;
  el("no-quests").hidden = active.length + completed.length > 0;
  el("quest-history").replaceChildren(...completed.map(questRow));
  el("completed-count").textContent = completed.length;
  el("completed-quests").hidden = completed.length === 0;
}

function renderBackpack(items, capacity) {
  el("item-count").textContent = `${items.length} / ${capacity}`;
  el("items").replaceChildren(...Array.from({length: capacity}, (_, index) => {
    const slot = document.createElement("li");
    const item = items[index];
    if (!item) {
      slot.setAttribute("aria-hidden", "true");
      return slot;
    }
    slot.className = "occupied";
    const quality = qualityNames[item.rarity];
    if (quality) {
      slot.dataset.itemRarity = item.rarity;
      slot.title = [quality, ...itemStats(item)].filter(Boolean).join(" · ");
    }
    const icon = document.createElement("span");
    icon.className = "item-icon";
    const glyph = gearGlyphs[item.shape] || (item.slot === "accessory" ? "◆" : "");
    if (glyph) {
      icon.classList.add("gear-glyph");
      icon.textContent = glyph;
    } else {
      icon.dataset.item = itemIcons[item.item] || (item.slot === "off_hand" ? "shield" : item.slot) || "junk";
    }
    icon.setAttribute("aria-hidden", "true");
    const name = document.createElement("span");
    name.textContent = item.name || itemNames[item.item] || item.item;
    if (item.quantity > 1) {
      const quantity = document.createElement("span");
      quantity.className = "quantity";
      quantity.textContent = ` ×${item.quantity}`;
      name.append(quantity);
    }
    slot.append(icon, name);
    return slot;
  }));
}

let smithStockKey = "";
function renderSmithStock(items) {
  const panel = el("smith-stock");
  panel.hidden = !items.length;
  const key = items.map(item => item.item).join(",");
  if (key === smithStockKey) return;
  smithStockKey = key;
  el("smith-items").replaceChildren(...items.map(item => {
    const row = document.createElement("li");
    row.textContent = `${item.name} · ${item.price} золотых`;
    row.title = itemStats(item).join(" · ");
    return row;
  }));
}

const journalClock = new Intl.DateTimeFormat("ru-RU", {hour: "2-digit", minute: "2-digit", hourCycle: "h23"});
const routineEvents = new Set([
  "action_blocked", "route_blocked", "hunt_started", "trip_finished", "sign_interpreted", "prayer",
  "rest_started", "rested", "tavern_drink", "guild_chat", "chest_examined", "chest_bypassed",
]);

function updateJournalFact(content, text, items) {
  const key = JSON.stringify([text, items]);
  if (content.dataset.key === key) return;
  content.dataset.key = key;
  const parts = [];
  let cursor = 0;
  for (const item of items) {
    const index = text.indexOf(item.name, cursor);
    if (index < 0) continue;
    let start = index;
    let end = index + item.name.length;
    if (start > cursor && text[start - 1] === "«" && text[end] === "»") {
      start--;
      end++;
    }
    const label = document.createElement("span");
    label.className = "event-item";
    if (item.rarity) label.dataset.itemRarity = item.rarity;
    label.textContent = [text.slice(start, end), `${item.level} ур.`, qualityNames[item.rarity]]
      .filter(Boolean).join(" · ");
    parts.push(text.slice(cursor, start), label);
    cursor = end;
  }
  content.replaceChildren(...parts, text.slice(cursor));
}

function updateJournalText(entry, event) {
  const text = event.text || messages[event.kind] || "";
  const speech = event.speech ? `${event.speech.speaker}. «${event.speech.line}»` : "";
  const content = entry.querySelector(".event-text");
  const quote = entry.querySelector(".event-speech");
  updateJournalFact(content, text, event.items || []);
  if (quote.textContent !== speech) quote.textContent = speech;
  quote.hidden = !speech;
}

function journalItems(events) {
  return events.flatMap(event => {
    if (!event.text && !messages[event.kind] && !event.speech) return [];
    const li = document.createElement("li");
    li.dataset.seq = event.seq;
    li.toggleAttribute("data-routine", routineEvents.has(event.kind));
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
      const negative = event.details?.kind_of_sign === "negative";
      li.dataset.divine = negative ? "negative" : "positive";
      const icon = document.createElement("span");
      icon.className = "divine-mark";
      icon.setAttribute("role", "img");
      icon.setAttribute("aria-label", negative ? "Отрицательный божественный знак" : "Положительный божественный знак");
      icon.textContent = negative ? "ϟ" : "☀";
      li.append(icon, " ");
    }
    const content = document.createElement("span");
    content.className = "event-text";
    const quote = document.createElement("span");
    quote.className = "event-speech";
    li.append(content, quote);
    updateJournalText(li, event);
    return [li];
  });
}

const eventFeed = el("event-feed");
const eventList = el("event-list");
const FEED_LIMIT = 24;
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");

function updateEventFeed(events, previousSeq) {
  if (previousSeq !== undefined) {
    const updates = new Map(events.filter(event => event.seq <= previousSeq)
      .map(event => [String(event.seq), event]));
    const lists = journal.open ? [eventList, el("journal-log")] : [eventList];
    for (const list of lists) {
      for (const entry of list.children) {
        const event = updates.get(entry.dataset.seq);
        if (event) updateJournalText(entry, event);
      }
    }
  }
  const entries = journalItems(events.filter(event => event.seq > (previousSeq ?? 0)))
    .slice(-FEED_LIMIT).reverse();
  if (!entries.length) return;
  eventList.prepend(...entries);
  while (eventList.childElementCount > FEED_LIMIT) eventList.lastElementChild.remove();
  eventFeed.scrollTo({
    top: 0,
    behavior: previousSeq === undefined || reducedMotion.matches ? "instant" : "smooth",
  });
}

const journal = el("journal");
const openJournal = el("open-journal");
const olderJournal = el("older-journal");
let journalBefore;
let journalLoad = 0;

async function loadJournal() {
  const load = ++journalLoad;
  olderJournal.disabled = true;
  const feedback = el("journal-status");
  const log = el("journal-log");
  feedback.textContent = "Загружаем дневник…";
  try {
    let entries = [];
    do {
      const page = await api(journalBefore ? `/api/journal?before=${journalBefore}` : "/api/journal");
      if (!journal.open || load !== journalLoad) return;
      journalBefore = page.before;
      entries = journalItems(page.events);
    } while (!entries.length && journalBefore);
    log.append(...entries);
    feedback.textContent = log.children.length ? "" : "Дневник пока пуст.";
    olderJournal.hidden = !journalBefore;
  } catch (err) {
    if (!journal.open || load !== journalLoad) return;
    feedback.textContent = err.message;
    olderJournal.textContent = "Повторить загрузку";
    olderJournal.hidden = false;
  } finally {
    if (load === journalLoad) olderJournal.disabled = false;
  }
}
openJournal.addEventListener("click", () => {
  journalBefore = null;
  el("journal-log").replaceChildren();
  olderJournal.hidden = true;
  olderJournal.textContent = "Показать более ранние записи";
  journal.show();
  el("close-journal").focus();
  journal.scrollTop = 0;
  loadJournal();
});
journal.addEventListener("close", () => {
  if (!journal.open) openJournal.focus();
});
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && journal.open && !event.defaultPrevented) {
    event.preventDefault();
    journal.close();
  }
});
olderJournal.addEventListener("click", () => {
  olderJournal.textContent = "Показать более ранние записи";
  loadJournal();
});

const statusBadge = el("hero-status");
const statusBadgeContainer = statusBadge.parentElement;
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
  const {hero, prana, paused, travel, tick, sign_pending, recovery_end_tick} = snapshot;
  const cooling = Math.max(0, Math.ceil((snapshot.sign_ready_tick - tick) / TICKS_PER_SECOND));
  const negativeUnavailable = hero.hp <= 1 && hero.gold === 0;
  const blocked = requestBusy || paused || sign_pending || cooling > 0 || prana < 25;
  el("positive").disabled = Boolean(blocked);
  el("negative").disabled = Boolean(blocked || negativeUnavailable);
  const [icon, text] = signFeedback ? ["!", signFeedback.text]
    : requestBusy ? ["…", "Отправляем знак"]
    : paused ? ["Ⅱ", "Мир на паузе"]
    : sign_pending ? ["…", "Осмысливает знак"]
    : cooling ? ["◷", `Следующий знак через ${cooling} с`]
    : prana < 25 ? ["◇", "Прана восстанавливается молитвой в храме"]
    : negativeUnavailable ? ["◇", "Отрицательный знак недоступен при 1 HP и без золота"]
    : travel ? ["➜", "В пути · знаки доступны"]
    : recovery_end_tick ? ["+", "Приходит в себя в храме"]
    : ["⏵", "Действует самостоятельно"];
  el("hero-status-icon").textContent = icon;
  el("hero-status-text").textContent = text;
  statusBadgeContainer.toggleAttribute("data-alert", Boolean(signFeedback));
}

function render(snapshot) {
  if (state && snapshot.revision < state.revision) return;
  frameTime = performance.now();
  const previousEventSeq = state?.event_seq;
  playEventAudio(state, snapshot);
  state = snapshot;
  syncDialogue();
  window.heroRemoteSnapshot = JSON.stringify(snapshot);
  el("welcome").hidden = true;
  el("game").hidden = false;
  usage.hidden = false;
  el("sound-settings").hidden = false;
  updateEventFeed(state.events || [], previousEventSeq);
  status(state.paused ? "Пауза" : "Мир активен", state.paused ? "idle" : "live");
  const hero = state.hero;
  el("hero-heading").textContent = state.gender === "female" ? "Героиня" : "Герой";
  el("portrait").dataset.gender = state.gender;
  el("hero").textContent = state.name;
  el("condition").textContent = `Уровень ${hero.level}`;
  const health = el("health");
  health.max = hero.max_hp;
  health.value = hero.hp;
  el("health-value").textContent = `Здоровье ${hero.hp} / ${hero.max_hp}`;
  el("gold").textContent = hero.gold;
  el("specialization").textContent = "Класс · " + (state.hero_class || "графа пока пустая");
  const enemyNames = state.enemy_names || {};
  const rank = el("guild-rank");
  rank.textContent = state.guild_rank ? `Ранг гильдии · ${state.guild_rank}` : "";
  const skills = el("guild-skills");
  skills.hidden = !state.guild_skills?.length;
  skills.textContent = state.guild_skills?.join(" · ") || "";
  renderQuests(state.quests ?? (state.quest ? [state.quest] : []));
  const party = state.party || [];
  const waiting = state.guild_adventurers || [];
  el("party").hidden = party.length === 0;
  el("party").textContent = party.length
    ? `Спутники · ${party.map(member => `${member.name} · ${member.class || member.role} ${member.level} ур.${member.pet ? ` · питомец: ${enemyNames[member.pet]}${member.pet_rank ? `, «${member.pet_skill}» ${member.pet_rank} ур.` : ""}` : ""}`).join(", ")}` : "";
  const underground = state.delve_level != null;
  el("map-heading").textContent = underground ? `Подземелье · ${state.delve_level} ур.` : "Карта";
  const mapAdventurers = el("map-adventurers");
  mapAdventurers.hidden = underground || waiting.length + party.length === 0;
  mapAdventurers.textContent = [
    waiting.length ? `◆ Гильдия · ${waiting.map(member => `${member.name} (${(member.class || member.role).toLowerCase()})`).join(", ")}` : "",
    party.length ? `● Спутники · ${party.map(member => member.name).join(", ")}` : "",
  ].filter(Boolean).join("   ");
  const rareEnemies = state.rare_enemies || [];
  const mapRares = el("map-rares");
  mapRares.hidden = !underground || !rareEnemies.length;
  mapRares.replaceChildren(...rareEnemies.map(monster => {
    const label = document.createElement("span");
    label.dataset.rarity = monster.rarity;
    label.textContent = `${rarities[monster.rarity].mark} [${monster.level}] ${enemyNames[monster.kind]}`;
    return label;
  }));
  renderBackpack(state.inventory || [], state.inventory_capacity);
  renderSmithStock(state.smith_stock || []);
  renderEquipment(state);
  el("prana").textContent = `${state.prana} / 100`;
  el("prana-meter").value = state.prana;
  renderSignStatus(state);
  const nodes = new Map((state.known_map?.nodes || []).map(n => [n.id, n]));
  const place = nodes.get(state.location);
  updateMusic(place?.zone ?? "town", underground);
  const location = place?.label || state.location;
  const destination = nodes.get(state.travel?.destination)?.label ||
    (state.travel?.portal ? "Подземный спуск" : underground && state.travel ? "Неисследованный проход" : "");
  const position = destination ? `${location} → ${destination}` : location;
  el("location").textContent = position;
  el("map-location").textContent = position;
  const fight = state.combat;
  const enemyName = fight && (enemyNames[fight.enemy_id.split("-")[0]] || "Противник");
  const enemy = fight
    ? [fight.rarity ? rarities[fight.rarity].mark : "", fight.level ? `[${fight.level}]` : "", enemyName]
      .filter(Boolean).join(" ")
    : "";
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
  const conversation = spokenDialogue?.seq === state.conversation?.seq
    ? spokenDialogue : state.conversation;
  const pastime = {
    hunt_forest: "Охотится на Лесной меже", hunt_creek: "Охотится у ручья", hunt_quarry: "Охотится в каменоломне",
    tavern_drink: "Пьёт эль в таверне", guild_chat: "Болтает в гильдии",
  }[state.pastime?.action];
  const effects = Object.entries(state.sign_effects || {}).map(([id, hits]) => `${signStatus[id]} (${hits})`);
  const activeSigns = effects.length ? ` · ${effects.join(" · ")}` : "";
  const healingWait = Math.ceil((state.healing_ready_tick - state.tick) / TICKS_PER_SECOND);
  activity.textContent = conversation?.line ? `${conversation.speaker}. «${conversation.line}»`
    : state.sign_wait_until > state.tick ? "Ветер задержал героя. Возражения унесло."
    : state.travel?.portal
    ? (underground ? "Выходит на поверхность" : "Спускается в подземелье")
    : fight
    ? `Бой · раунд ${fight.round_id}. ${enemy} · здоровье ${fight.enemy_hp} / ${fight.enemy_max_hp}${threat}${skill ? ` · ${skill}` : ""}${aid}${activeSigns}`
    : destination ? ""
    : state.chest_visit?.phase === "approach" ? "Осматривает сундук"
    : state.praying ? "Молится в храме"
    : pastime ? pastime
    : state.auction ? `Аукцион · лот из ${state.auction.quantity} · ставка ${state.auction.price} золота`
    : state.recovery_end_tick ? "Приходит в себя в храме"
    : healingWait > 0 && hero.hp * 4 <= hero.max_hp ? `Ждёт восстановления · ${healingWait} с`
    : state.location === "guild_board" && waiting.some(member => member.looking_for_group)
      ? `Ищут группу · ${waiting.filter(member => member.looking_for_group).map(member => member.name).join(", ")}`
    : chest ? (chest.open ? "У открытого сундука" : "У закрытого сундука")
    : state.rest_until > state.tick ? "Отдыхает" : effects.join(" · ");
  activity.hidden = !activity.textContent;
  drawMinimap();
}

function atlas(layer, graph, detailed) {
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

  const line = (points, color, weight) => {
    art.strokeStyle = color;
    art.lineWidth = weight;
    art.beginPath();
    art.moveTo(...project(points[0]));
    for (const point of points.slice(1)) art.lineTo(...project(point));
    art.stroke();
  };
  const spot = (point, rx, ry, color) => {
    art.fillStyle = color;
    art.beginPath();
    art.ellipse(...project(point), rx, ry, 0, 0, Math.PI * 2);
    art.fill();
  };
  const paper = art.createLinearGradient(0, 0, width, height);
  paper.addColorStop(0, "#a9ae75");
  paper.addColorStop(.52, "#b8ba84");
  paper.addColorStop(1, "#839265");
  art.fillStyle = paper;
  art.fillRect(0, 0, width, height);
  art.lineCap = "round";
  art.lineJoin = "round";

  if (dungeon) {
    art.fillStyle = "#1c232a";
    art.fillRect(0, 0, width, height);
    const occupied = new Set(dungeon.tiles.map(tile => tile.join(",")));
    const fogEdges = new Set(dungeon.openings.map(edge => edge.join(",")));
    const stone = ["#626e67", "#53615e", "#596463", "#64695d"];
    for (const [x, y] of dungeon.tiles) {
      const [px, py] = project([x - .5, y - .5]);
      art.fillStyle = stone[(x * 11 + y * 13 + 600) % stone.length];
      art.fillRect(px, py, scale + .25, scale + .25);
      art.fillStyle = "#222d32";
      art.fillRect(px + scale * .41, py, .45, scale);
      for (const [dx, dy] of [[0, -1], [0, 1], [-1, 0], [1, 0]]) {
        if (occupied.has(`${x + dx},${y + dy}`)) continue;
        const [ex, ey] = project([x + dx * .5, y + dy * .5]);
        art.fillStyle = fogEdges.has([x, y, dx, dy].join(",")) ? "#2a383f" : "#89908b";
        art.fillRect(ex - (dx ? 1 : scale / 2), ey - (dy ? 1 : scale / 2),
                     dx ? 2 : scale, dy ? 2 : scale);
      }
    }
  }
  if (terrain) {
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
    for (const road of terrain.roads) {
      line(road, "#8b7956", scale * 2.0);
      line(road, "#d7c091", scale * 1.36);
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
      } else if (kind === "tree") {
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

  const places = new Map(nodes.map(node => [node.id, node]));
  const landmarks = ["square", "field", "forest", "creek", "quarry", "guild_gate", "dungeon_entry"];
  for (const node of nodes) {
    const [px, py] = project([node.x, node.y]);
    const building = node.id === "dungeon_entry" && terrain?.dungeon_lodge
      ? [terrain.dungeon_lodge[2] * 2] : terrain?.town_buildings[node.id];
    if (building) {
      const size = Math.max(2.5, building[0] * scale * .52);
      art.fillStyle = "#ead2a6";
      art.fillRect(px - size / 2, py - size / 4, size, size * .78);
      art.fillStyle = ({dungeon_entry: "#4d5650", temple: "#426e6c", town_hall: "#426e6c"})[node.id] || "#9f513a";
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
    if (detailed && (dungeon || landmarks.includes(node.id))) {
      art.font = "700 14px system-ui";
      art.textAlign = "center";
      art.lineWidth = 3;
      art.strokeStyle = dungeon ? "#1e2529" : "#3e4c38";
      art.fillStyle = "#fff1d5";
      art.strokeText(node.label, px, py + 18);
      art.fillText(node.label, px, py + 18);
    }
  }
  return {places, project};
}

function drawMinimap() {
  const full = state.known_map;
  if (!full) return;
  const underground = state.delve_level != null;
  const nodes = full.nodes.filter(node => (node.zone === "dungeon" && node.id !== "dungeon_entry") === underground);
  const graph = underground ? {nodes, dungeon: full.dungeon} : {nodes, terrain: full.terrain};
  const rooms = nodes.map(node => node.id).join(",");
  const mapKey = underground ? `${state.delve_id}:${rooms}:${full.dungeon.tiles.length}` : rooms;
  if (!mapKey || mapKey === mappedPlaces) return;
  mappedPlaces = mapKey;
  minimapView = atlas(mapLayer, graph, false);
  fallbackView = atlas(fallbackLayer, graph, true);
  lastMiniMarker = undefined;
}

function heroPosition(view, now) {
  const travel = state.travel;
  const origin = view.places.get(travel?.origin || state.location);
  if (!origin) return;
  const target = view.places.get(travel?.destination);
  if (!travel || travel.portal || (!target && !travel.path?.length)) return origin.arrival || [origin.x, origin.y];
  const path = travel.path?.length > 1 ? travel.path : [[origin.x, origin.y], [target.x, target.y]];
  const tick = state.tick + (state.paused ? 0 : Math.min(4, (now - frameTime) * TICKS_PER_SECOND / 1000));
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

function paintMarker(art, layer, view, point, color, radius) {
  art.drawImage(layer, 0, 0);
  const path = state.travel?.path;
  if (path?.length > 1 && state.delve_level == null) {
    art.save();
    art.strokeStyle = "#fcf1cbd9";
    art.lineWidth = 1.5;
    art.setLineDash([3, 3]);
    art.beginPath();
    art.moveTo(...view.project(path[0]));
    for (const waypoint of path.slice(1)) art.lineTo(...view.project(waypoint));
    art.stroke();
    art.restore();
  }
  art.fillStyle = "#25616b";
  art.strokeStyle = "#fff4d5";
  art.lineWidth = 1.4;
  for (const member of state.guild_adventurers || []) {
    if (!member.guild_position || state.delve_level != null) continue;
    const [x, y] = view.project(member.guild_position);
    art.beginPath();
    art.moveTo(x, y - 3);
    art.lineTo(x + 3, y);
    art.lineTo(x, y + 3);
    art.lineTo(x - 3, y);
    art.closePath();
    art.stroke();
    art.fill();
  }
  for (const [index] of (state.party || []).entries()) {
    art.beginPath();
    const side = index % 2 ? 1 : -1;
    art.arc(point[0] + side * radius * 1.15, point[1] + radius * 0.95, radius * 0.46, 0, Math.PI * 2);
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
  if (!state || document.hidden || !minimapView) return;
  const position = heroPosition(minimapView, now);
  if (!position) return;
  const [x, y] = minimapView.project(position);
  const color = state.combat ? "#c85238" : "#368646";
  const leg = state.travel?.start_tick;
  const partyKey = (state.party || []).map(member => member.id).join(",");
  const rareKey = (state.room_encounters || []).map(pack => `${pack.location}:${pack.count}`).join(",");
  if (!lastMiniMarker || x !== lastMiniMarker.x || y !== lastMiniMarker.y ||
      color !== lastMiniMarker.color || leg !== lastMiniMarker.leg ||
      partyKey !== lastMiniMarker.partyKey || rareKey !== lastMiniMarker.rareKey) {
    lastMiniMarker = {x, y, color, leg, partyKey, rareKey};
    paintMarker(mini, mapLayer, minimapView, [x, y], color, 5);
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
      const conversation = visible ? activeDialogue?.conversation : null;
      if (conversation) {
        message.dialogue_seq = conversation.seq;
        if (version >= 11) message.dialogue_line = conversation.line;
      }
      if (visible && finishedDialogueSeq === state.conversation?.seq) {
        message.dialogue_finished_seq = finishedDialogueSeq;
      }
    }
    const snapshot = await api("/api/heartbeat", message, !visible);
    render(snapshot);
    error("");
  } catch (err) {
    if (err.status === 409) {
      const current = await api("/api/version").catch(() => null);
      if (current && current.client_version !== version) {
        location.reload();
        return;
      }
    }
    status("Нет соединения", "error");
    error(err.message);
  }
}

const heroNames = {
  male: ["Бестолк", "Тихомир", "Прокоп", "Еремей", "Гордей", "Кузьма", "Фома", "Гаврила", "Пончик", "Храбрец"],
  female: ["Рыжуля", "Матрёна", "Василиса", "Забава", "Глафира", "Аксинья", "Фрося", "Пелагея", "Искра", "Кнопка"],
};

const createForm = el("create");
el("random-name").addEventListener("click", () => {
  const {name, gender} = createForm.elements;
  const choices = heroNames[gender.value].filter(candidate => candidate !== name.value.trim());
  name.value = choices[Math.floor(Math.random() * choices.length)];
  name.focus();
});

createForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = createForm.querySelector('button[type="submit"]');
  if (button.disabled) return;
  button.disabled = true;
  try {
    render(await api("/api/world", Object.fromEntries(new FormData(createForm))));
    await heartbeat();
  } catch (err) { error(err.message); }
  finally { button.disabled = false; }
});

el("reset-world").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  if (!window.confirm("Начать с новым героем? Прежний мир останется в сохранениях сервера, но вкладка его больше не откроет.")) return;
  button.disabled = true;
  try {
    await api("/api/world/reset", {});
    location.reload();
  } catch (err) {
    button.disabled = false;
    error(err.message);
  }
});

for (const kind of ["positive", "negative"]) {
  el(kind).addEventListener("click", async () => {
    requestBusy = true;
    signFeedback = null;
    let snapshot = state;
    renderSignStatus(state);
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

async function start() {
  try {
    version = (await api("/api/version")).client_version;
    const view = await api("/api/view");
    neuralSpeech = view.neural_speech;
    gameEffects = view.sound_effects;
    if (view.godot) {
      const scene = el("scene");
      window.addEventListener("message", (event) => {
        if (event.origin !== location.origin || event.source !== scene.contentWindow) return;
        if (event.data === "hero-remote-scene-ready") {
          scene.hidden = false;
          canvas.hidden = true;
        } else if (event.data?.type === "hero-remote-equipment-preview" &&
                   event.data.request === wornItemsKey &&
                   typeof event.data.image === "string" && event.data.image.startsWith("data:image/png;base64,")) {
          displayedModelKey = event.data.request;
          equipmentModel.src = event.data.image;
          equipmentModel.hidden = false;
        } else if (event.data === "hero-remote-impact") {
          playSound("hit");
        }
      });
      scene.src = view.scene_url;
    }
    try { render(await api("/api/world")); await heartbeat(); }
    catch (err) {
      if (err.status !== 404) throw err;
      el("welcome").hidden = false;
      status("Готово");
    }
    setInterval(() => { if (!document.hidden) heartbeat(); }, 1000);
    setInterval(refreshUsage, 5000);
    document.addEventListener("visibilitychange", () => heartbeat());
  } catch (err) {
    status("Ошибка загрузки", "error");
    error(err.message);
  }
}
requestAnimationFrame(draw);
start();
