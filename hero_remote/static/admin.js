"use strict";

const byId = id => document.getElementById(id);
const number = new Intl.NumberFormat("ru-RU");
const money = new Intl.NumberFormat("ru-RU", {maximumFractionDigits: 8});
const dateTime = new Intl.DateTimeFormat("ru-RU", {dateStyle: "short", timeStyle: "short", timeZone: "UTC"});
const eventTime = new Intl.DateTimeFormat("ru-RU", {
  day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", timeZone: "UTC",
});
const display = value => value == null ? "—" : number.format(value);
const gold = value => value == null ? "—" : `${display(value)} зол.`;
const statusNames = {watching: "Под наблюдением", active: "Без наблюдателя", limbo: "В лимбе", unavailable: "Недоступен"};
const shardNames = {shared: "Общий мир", demo: "Демо крепости", isolated: "Изолированный мир"};
const events = {victory: "Победа", defeat: "Поражение", quest_reward: "Выполнено поручение",
  local_quest_reward: "Выполнено местное задание", arena_finished: "Завершён поединок",
  auction_sold: "Продажа на аукционе", auction_bought: "Покупка на аукционе"};
let snapshot;
let page;
let heroPage = 0;
let heroActionPending = false;

function element(tag, content, className) {
  const node = document.createElement(tag);
  if (content != null) node.textContent = content;
  if (className) node.className = className;
  return node;
}

function summary(list, rows) {
  list.replaceChildren(...rows.map(([label, value]) => {
    const row = element("div");
    row.append(element("dt", label), element("dd", value));
    return row;
  }));
}

function panel(title) {
  const card = element("article");
  card.className = "panel";
  const header = element("div", null, "panel-head");
  header.append(element("h2", title));
  card.append(header);
  return card;
}

async function request(path, options) {
  const response = await fetch(path, options);
  const json = await response.json().catch(() => null);
  if (!response.ok) {
    const error = new Error(typeof json?.detail === "string" ? json.detail : `Ошибка ${response.status}`);
    error.status = response.status;
    throw error;
  }
  if (json === null) throw new Error("Сервер вернул пустой ответ.");
  return {json, revision: response.headers.get("ETag")};
}

function navigate(focusHeading = false) {
  const requested = location.hash.slice(1);
  page = byId(requested)?.dataset.page ? requested : "overview";
  for (const section of document.querySelectorAll("[data-page]")) section.hidden = section.id !== page;
  for (const link of document.querySelectorAll(".sidebar nav a")) {
    if (link.hash === `#${page}`) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  const title = byId("page-title");
  title.textContent = byId(page).dataset.page;
  byId("overview-error").hidden = !overviewError || page === "balance" || page === "usage";
  if (focusHeading) {
    title.focus({preventScroll: true});
    window.scrollTo(0, 0);
  }
  if (page === "balance" && !savedBalance) loadBalance();
  if (page === "usage" && !usageDays) loadUsage();
  if (page === "economy" && !goldReport) loadGold();
  if (page === "audit" && !auditData) loadAudit();
}

window.addEventListener("hashchange", () => navigate(true));

function shardTitle(shard) {
  return shard.name ? `${shardNames[shard.kind]} · ${shard.name}` : shardNames[shard.kind];
}

function openShardLink(shard, label) {
  const link = element("a", label);
  link.href = "#heroes";
  link.dataset.shard = shard.id;
  return link;
}

document.addEventListener("click", event => {
  const link = event.target.closest("a[data-shard]");
  if (!link || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  byId("hero-world").value = link.dataset.shard;
  byId("hero-search").value = "";
  byId("hero-status-filter").value = "";
  heroPage = 0;
  renderHeroes();
});

function renderOverview() {
  const {shards, heroes, economy, days, recent} = snapshot;
  const shared = shards[0];
  byId("world-state").textContent = shared.simulating ? "Симуляция активна" : "Ожидает героев";
  byId("world-dot").classList.toggle("ready", Boolean(shared.simulating));
  byId("world-tick").textContent = `Тик мира ${display(shared.tick)}`;
  summary(byId("world-summary"), Object.entries(shardNames).map(([kind, name]) => [
    kind === "isolated" ? "Изолированные миры" : name, display(shards.filter(shard => shard.kind === kind).length),
  ]));
  byId("stat-heroes").textContent = display(shared.heroes);
  byId("stat-viewers").textContent = display(shared.viewers);
  byId("stat-gold").textContent = display(economy.hero_gold);
  byId("stat-combat").textContent = display(heroes.filter(hero => hero.shard === shared.id && hero.in_combat).length);
  renderAlerts(snapshot.alerts, heroes);
  renderActivity(days);
  byId("recent").replaceChildren(...(recent.length ? recent.slice(0, 6).map(event => {
    const row = element("li");
    const button = element("button");
    button.type = "button";
    const name = element("span");
    const time = element("time", eventTime.format(event.at));
    time.dateTime = new Date(event.at).toISOString();
    time.title = `${dateTime.format(event.at)} UTC`;
    name.append(element("strong", event.name), events[event.kind]);
    button.append(name, time);
    button.addEventListener("click", () => openHero(heroes.find(hero => hero.id === event.hero_id)));
    row.append(button);
    return row;
  }) : [element("li", "В доступном журнале пока нет событий за этот период.")]));
}

function renderAlerts(alerts, heroes) {
  byId("alert-count").textContent = alerts.length ? `${display(alerts.length)} · показаны до 10` : "";
  const names = {
    unavailable: "Сохранение недоступно",
    simulation_lag: "Симуляция отстаёт",
    travel_lag: "Не завершён переход",
  };
  const items = alerts.slice(0, 10).map(alert => {
    const row = element("li");
    if (alert.kind === "defeat_spike") {
      row.textContent = `Доля поражений за 24 ч выросла с ${alert.baseline}% до ${alert.rate}% (${alert.current_total} исходов за последние 24 ч).`;
    } else {
      const hero = heroes.find(hero => hero.id === alert.hero_id);
      const link = element("button", hero.name);
      link.type = "button";
      link.addEventListener("click", () => openHero(hero));
      row.append(link, ` · ${names[alert.kind]}${alert.seconds ? ` на ${alert.seconds} с` : ""}`);
    }
    return row;
  });
  byId("alerts").replaceChildren(...(items.length ? items : [element("li", "Отклонений по текущему снимку нет.")]));
}

function renderActivity(days) {
  const keys = ["victories", "defeats", "quests"];
  const maximum = Math.max(1, ...days.flatMap(day => keys.map(key => day[key])));
  function describe(day) {
    return `${day.date.slice(8)}.${day.date.slice(5, 7)} · Победы — ${day.victories}, поражения — ${day.defeats}, задания — ${day.quests}`;
  }
  byId("activity-chart").replaceChildren(...days.map(day => {
    const button = element("button", null, "day");
    const bars = element("span", null, "bars");
    button.type = "button";
    button.setAttribute("aria-label", describe(day));
    bars.setAttribute("aria-hidden", "true");
    for (const key of keys) {
      const bar = element("i");
      bar.style.setProperty("--bar-size", `${day[key] / maximum * 100}%`);
      bars.append(bar);
    }
    button.append(bars, element("span", `${day.date.slice(8)}.${day.date.slice(5, 7)}`));
    for (const event of ["pointerenter", "focus", "click"]) {
      button.addEventListener(event, () => { byId("activity-detail").textContent = describe(day); });
    }
    return button;
  }));
  byId("activity-detail").textContent = describe(days.at(-1));
}

function renderWorlds() {
  const select = byId("hero-world");
  const selected = select.value;
  select.replaceChildren(new Option("Все миры", ""), ...snapshot.shards.map(shard =>
    new Option(shardTitle(shard), shard.id)));
  if (snapshot.shards.some(shard => shard.id === selected)) select.value = selected;
  byId("world-list").replaceChildren(...snapshot.shards.map(shard => {
    const card = panel(shardTitle(shard));
    const details = element("dl", null, "summary-list");
    summary(details, [["Тик симуляции", display(shard.tick)], ["Герои", display(shard.heroes)],
      ["Герои в симуляции", display(shard.simulating)],
      ["Под наблюдением", display(shard.viewers)]]);
    card.append(details, openShardLink(shard, "Посмотреть персонажей ↗"));
    return card;
  }));
  const trialHero = byId("trial-hero");
  if (!trialHero.disabled) {
    const previous = trialHero.value;
    const candidates = snapshot.heroes.filter(hero => hero.shard === "shared" && hero.status !== "limbo");
    trialHero.replaceChildren(new Option("Новый герой", ""), ...candidates.map(hero =>
      new Option(`${hero.name} · ур. ${hero.level}`, hero.id)));
    if (candidates.some(hero => hero.id === previous)) trialHero.value = previous;
    else if (previous) clearTrial();
  }
}

function renderHeroes() {
  if (!snapshot) return;
  const query = byId("hero-search").value.trim().toLowerCase();
  const world = byId("hero-world").value;
  const state = byId("hero-status-filter").value;
  const order = byId("hero-order").value;
  const size = 25;
  const visible = snapshot.heroes.filter(hero => (!world || hero.shard === world)
    && (!state || hero.status === state) && (!query || hero.name.toLowerCase().includes(query) || hero.id.includes(query)));
  const byName = (a, b) => a.name.localeCompare(b.name, "ru");
  visible.sort(order === "name" ? byName : (a, b) => (b[order] ?? -1) - (a[order] ?? -1) || byName(a, b));
  const pages = Math.max(1, Math.ceil(visible.length / size));
  heroPage = Math.min(heroPage, pages - 1);
  const shards = new Map(snapshot.shards.map(shard => [shard.id, shard]));
  byId("hero-rows").replaceChildren(...visible.slice(heroPage * size, (heroPage + 1) * size).map(hero => {
    const row = element("tr");
    const identity = element("td");
    const button = element("button", hero.name);
    button.type = "button";
    button.addEventListener("click", () => openHero(hero));
    identity.append(button, element("small", hero.class_name || hero.id.slice(0, 12)));
    const where = element("td", hero.shard ? shardNames[shards.get(hero.shard).kind] : "—");
    if (hero.location) where.append(element("small", hero.location));
    const status = element("td");
    status.append(element("span", statusNames[hero.status], `pill ${hero.status}`));
    if (hero.in_combat) status.append(element("small", "В бою"));
    row.append(identity, where, element("td", display(hero.level)),
      element("td", hero.hp == null ? "—" : `${hero.hp} / ${hero.max_hp}`), element("td", display(hero.gold)), status);
    return row;
  }));
  byId("heroes-status").textContent = visible.length ? `Найдено ${display(visible.length)} из ${display(snapshot.heroes.length)}`
    : snapshot.heroes.length ? "По этим фильтрам никого нет." : "Персонажей пока нет.";
  byId("hero-pagination").hidden = pages <= 1;
  byId("hero-page").textContent = `${heroPage + 1} / ${pages}`;
  byId("hero-prev").disabled = heroPage === 0;
  byId("hero-next").disabled = heroPage + 1 === pages;
}

for (const id of ["hero-search", "hero-world", "hero-status-filter", "hero-order"]) {
  byId(id).addEventListener(id === "hero-search" ? "input" : "change", () => {
    heroPage = 0;
    renderHeroes();
  });
}
for (const [id, step] of [["hero-prev", -1], ["hero-next", 1]]) {
  byId(id).addEventListener("click", () => {
    heroPage += step;
    renderHeroes();
  });
}

function renderEconomy() {
  const {economy: {hero_gold: heroGold, market, wallets}, levels} = snapshot;
  const cards = [
    ["Золото героев", gold(heroGold), "В кошельках персонажей"],
    ["Золото торговцев", gold(market?.trader_gold), "В аукционных кошельках NPC"],
    ["Комиссии аукциона", gold(market?.auction_fees), "Накоплено с начала учёта"],
    ["Лоты аукциона", display(market?.auction_lots),
      market ? (market.auction_open ? "Аукцион открыт" : "Аукцион закрыт") : "Рынок ещё не загружен"],
  ];
  byId("economy-stats").replaceChildren(...cards.map(([title, value, detail]) => {
    const card = element("article", null, "panel stat");
    card.append(element("h2", title), element("strong", value), element("small", detail));
    return card;
  }));
  summary(byId("wallet-summary"), [
    ["Медиана на героя", gold(wallets.median)], ["Самый крупный кошелёк", gold(wallets.maximum)],
    [`Доля золота у верхних 10%${wallets.top_count ? ` · героев: ${wallets.top_count}` : ""}`,
      wallets.top_share == null ? "—" : `${wallets.top_share}%`],
  ]);
  byId("level-distribution").replaceChildren(...(Object.keys(levels).length ? Object.entries(levels).map(([level, count]) => {
    const row = element("div", null, "distribution-row");
    const meter = element("meter");
    meter.max = snapshot.shards[0].heroes;
    meter.value = count;
    meter.setAttribute("aria-label", `Уровень ${level}, героев ${count}`);
    row.append(element("span", `Ур. ${level}`), meter, element("strong", display(count)));
    return row;
  }) : [element("p", "В общем мире пока нет персонажей.", "muted")]));
}

const goldPeriod = byId("gold-period");
const goldDay = byId("gold-day");
const goldStatus = byId("gold-status");
const goldSources = {
  starting: "Стартовое золото", combat: "Боевые награды", quest: "Задания", arena: "Арена",
  exploration: "Находки", divine: "Знамения", rest: "Отдых и возвраты", healing: "Лечение",
  leisure: "Досуг", training: "Обучение и смена класса", hiring: "Наём", trade: "Торговля",
  gear: "Снаряжение и ремонт", auction: "Аукцион", cards: "Карточные ставки", festival: "Праздники",
  season: "Награды сезона", defeat: "Потери при поражении",
};
const basketLabels = {
  potion: "Одно лечебное зелье", repair: "Ремонт 20 единиц прочности", gear: "Снаряжение",
  rest: "Один отдых в таверне",
};
let goldReport;
let goldRequest = 0;

function goldLine(name, {incoming, outgoing}) {
  const row = element("tr");
  const heading = element("th", name);
  heading.scope = "row";
  const net = incoming - outgoing;
  row.append(heading, element("td", display(incoming)), element("td", display(outgoing)),
    element("td", net > 0 ? `+${display(net)}` : display(net), net < 0 ? "out" : net > 0 ? "in" : ""));
  return row;
}

function renderGold() {
  const grouped = new Map();
  const total = {incoming: 0, outgoing: 0};
  for (const line of goldReport.rows) {
    if (goldDay.value && goldDay.value !== line.date) continue;
    const source = grouped.get(line.source) ?? {incoming: 0, outgoing: 0};
    for (const direction of ["incoming", "outgoing"]) {
      source[direction] += line[direction];
      total[direction] += line[direction];
    }
    grouped.set(line.source, source);
  }
  const rows = [...grouped].sort(([, a], [, b]) => b.incoming + b.outgoing - a.incoming - a.outgoing);
  byId("gold-rows").replaceChildren(...rows.map(([source, amounts]) => goldLine(goldSources[source] || source, amounts)));
  byId("gold-total").replaceChildren(...(rows.length ? [goldLine("Итого, зол.", total)] : []));
  if (!goldReport.first_day) goldStatus.textContent = "Движений золота пока нет. История записывается с момента обновления.";
  else if (!rows.length) goldStatus.textContent = `За выбранные даты движений нет. Первая запись — ${goldReport.first_day}.`;
  else goldStatus.textContent = `Первая запись — ${goldReport.first_day}. В отчёт попадают сохранённые операции.`;
  for (const bar of byId("gold-chart").children) bar.classList.toggle("selected", bar.dataset.day === goldDay.value);
}

function renderPrices(prices) {
  const {base, latest, changes} = prices;
  byId("price-index").textContent = display(latest.index);
  byId("price-total").textContent = `Корзина · ${gold(latest.total)}`;
  byId("price-reference").textContent = `База · ${dateTime.format(base.at)} UTC`;
  summary(byId("price-items"), Object.entries(basketLabels).map(([key, label]) => {
    const change = latest.basket[key] - base.basket[key];
    return [key === "gear" ? `${prices.gear_name} · ур. 3` : label,
      `${gold(latest.basket[key])}${change ? ` (${change > 0 ? "+" : ""}${display(change)} к базе)` : ""}`];
  }));
  byId("price-history").hidden = !changes.length;
  byId("price-history-rows").replaceChildren(...changes.map(row => {
    const line = element("tr");
    line.append(element("td", dateTime.format(row.at)), element("td", display(row.total)), element("td", display(row.index)));
    return line;
  }));
}

async function loadGold() {
  const ticket = ++goldRequest;
  goldStatus.textContent = "Загрузка отчёта…";
  goldDay.disabled = true;
  try {
    const {json} = await request(`/api/admin/economy?days=${goldPeriod.value}`);
    if (ticket !== goldRequest) return;
    goldReport = json;
    const previous = goldDay.value;
    const totals = new Map();
    if (json.first_day) {
      const start = new Date(`${json.first_day > json.from ? json.first_day : json.from}T00:00:00Z`);
      for (let date = start; date.toISOString().slice(0, 10) <= json.through; date.setUTCDate(date.getUTCDate() + 1)) {
        totals.set(date.toISOString().slice(0, 10), {incoming: 0, outgoing: 0});
      }
    }
    for (const row of json.rows) {
      const day = totals.get(row.date);
      day.incoming += row.incoming;
      day.outgoing += row.outgoing;
    }
    goldDay.replaceChildren(new Option("Весь период", ""), ...[...totals.keys()].reverse().map(date => new Option(date, date)));
    if (totals.has(previous)) goldDay.value = previous;
    goldDay.disabled = !totals.size;
    const peak = Math.max(1, ...[...totals.values()].flatMap(row => [row.incoming, row.outgoing]));
    const chart = byId("gold-chart");
    chart.replaceChildren(...[...totals].map(([date, amounts]) => {
      const group = element("span");
      group.dataset.day = date;
      group.title = `${date} · +${display(amounts.incoming)} / −${display(amounts.outgoing)}`;
      for (const key of ["incoming", "outgoing"]) {
        const bar = element("i");
        bar.style.setProperty("--bar-size", `${amounts[key] / peak * 100}%`);
        group.append(bar);
      }
      return group;
    }));
    chart.hidden = !totals.size;
    byId("gold-legend").hidden = !totals.size;
    renderGold();
    if (json.prices) renderPrices(json.prices);
  } catch (error) {
    if (ticket !== goldRequest) return;
    goldStatus.textContent = error.message;
  }
}

goldPeriod.addEventListener("change", loadGold);
goldDay.addEventListener("change", renderGold);

const dialog = byId("hero-dialog");
const confirmBox = byId("hero-confirm");
const confirmId = byId("confirm-id");
const confirmAction = byId("confirm-action");
const dialogStatus = byId("hero-dialog-status");
let selectedHero;
let command;

function openHero(hero) {
  selectedHero = hero;
  const shard = snapshot.shards.find(shard => shard.id === hero.shard);
  byId("hero-dialog-title").textContent = hero.name;
  summary(byId("hero-details"), [["Идентификатор", hero.id], ["Класс", hero.class_name || "—"],
    ["Мир", shard ? shardTitle(shard) : "—"], ["Локация", hero.location || "—"],
    ["Уровень", display(hero.level)], ["Здоровье", hero.hp == null ? "—" : `${hero.hp} / ${hero.max_hp}`],
    ["Золото", gold(hero.gold)], ["Состояние", statusNames[hero.status]],
    ["Последнее наблюдение", hero.last_seen_at == null ? "—" : `${dateTime.format(hero.last_seen_at * 1000)} UTC`]]);
  const actions = byId("hero-actions");
  actions.replaceChildren();
  const available = snapshot.fortress_demo_enabled && !hero.demo && hero.status !== "unavailable" &&
    hero.status !== "limbo" && !hero.in_combat;
  for (const [kind, text, style] of [["demo", "Запустить демо крепости", "secondary"], ["delete", "Удалить сохранение", "danger"]]) {
    if (kind === "demo" && !available) continue;
    const button = element("button", text, style);
    button.type = "button";
    button.addEventListener("click", () => {
      command = kind;
      confirmBox.hidden = false;
      confirmId.value = "";
      confirmAction.className = style;
      confirmAction.textContent = text;
      confirmAction.disabled = true;
      byId("confirm-description").textContent = kind === "demo"
        ? "Герой перейдёт в отдельный мир крепости. Для подтверждения введите его полный идентификатор."
        : "Сохранение героя будет удалено. Для подтверждения введите его полный идентификатор.";
      dialogStatus.textContent = "";
      confirmId.focus();
    });
    actions.append(button);
  }
  dialogStatus.textContent = "";
  confirmBox.hidden = true;
  if (!dialog.open) dialog.showModal();
}

confirmId.addEventListener("input", () => {
  confirmAction.disabled = confirmId.value.trim() !== selectedHero.id;
});
byId("confirm-cancel").addEventListener("click", () => {
  confirmBox.hidden = true;
  byId("hero-actions").querySelector("button").focus();
});
byId("hero-close").addEventListener("click", () => dialog.close());
dialog.addEventListener("cancel", event => {
  if (heroActionPending) event.preventDefault();
});
confirmAction.addEventListener("click", async () => {
  if (heroActionPending || confirmId.value.trim() !== selectedHero.id) return;
  const url = `/api/admin/heroes/${encodeURIComponent(selectedHero.id)}`;
  const demo = command === "demo";
  const controls = [...dialog.querySelectorAll("button, input")];
  heroActionPending = true;
  controls.forEach(control => { control.disabled = true; });
  dialogStatus.textContent = "Выполняем действие…";
  try {
    await request(demo ? `${url}/demo/fortress` : url, demo ? {
      method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({confirm: selectedHero.id}),
    } : {method: "DELETE"});
    auditData = null;
    goldReport = null;
    if (!demo) dialog.close();
    const updated = await loadOverview();
    if (demo) {
      const hero = updated && snapshot.heroes.find(hero => hero.id === selectedHero.id);
      if (hero) openHero(hero);
      else {
        confirmBox.hidden = true;
        byId("hero-actions").replaceChildren();
      }
      dialogStatus.textContent = "Герой переведён в демо крепости.";
    } else {
      byId("page-title").focus({preventScroll: true});
    }
  } catch (error) {
    dialogStatus.textContent = error.message;
  } finally {
    heroActionPending = false;
    controls.forEach(control => { control.disabled = false; });
    confirmAction.disabled = confirmBox.hidden || confirmId.value.trim() !== selectedHero.id;
    if (dialog.open && confirmBox.hidden) byId("hero-close").focus();
  }
});

let overviewError = "";
let pendingOverview;

function loadOverview() {
  if (pendingOverview) return pendingOverview;
  pendingOverview = (async () => {
    try {
      ({json: snapshot} = await request("/api/admin/overview"));
      renderOverview();
      renderWorlds();
      renderHeroes();
      renderEconomy();
      const stamp = byId("updated");
      stamp.dateTime = new Date(snapshot.generated_at * 1000).toISOString();
      stamp.textContent = `Снимок ${dateTime.format(snapshot.generated_at * 1000)} UTC`;
      overviewError = "";
      return true;
    } catch (error) {
      overviewError = `${snapshot ? "Снимок не обновлён" : "Снимок недоступен"} · ${error.message}`;
      if (!snapshot) byId("heroes-status").textContent = "Данные о персонажах недоступны.";
      return false;
    } finally {
      const notice = byId("overview-error");
      notice.textContent = overviewError;
      notice.hidden = !overviewError || page === "usage" || page === "balance";
      pendingOverview = null;
    }
  })();
  return pendingOverview;
}

const balanceGroups = {
  "Награды и цены": ["starting_gold", "tavern_rest_cost", "contract_base_gold", "first_boss_gold"],
  "Бой и восстановление": ["healing_cooldown_seconds", "min_expedition_hp_percent", "tavern_rest_seconds", "ordinary_gear_drop_percent"],
};
const balanceForm = byId("balance-form");
const fields = byId("fields");
const balanceStatus = byId("balance-status");
const balanceSave = byId("balance-save");
const balanceReset = byId("balance-reset");
const trialHero = byId("trial-hero");
const trialDuration = byId("trial-duration");
const trialRun = byId("trial-run");
const trialStatus = byId("trial-status");
let savedBalance;
let revision;
let pendingBalance = false;
let pendingTrial = false;
let balanceConflict = false;

function balanceInputs() {
  return [...fields.querySelectorAll("input")];
}

function balanceDirty() {
  return savedBalance && balanceInputs().some(input => input.value !== String(savedBalance[input.name]));
}

function draftBalance() {
  return Object.fromEntries(balanceInputs().map(input => [input.name, input.valueAsNumber]));
}

function updateBalanceControls() {
  const dirty = balanceDirty();
  const busy = pendingBalance || pendingTrial;
  balanceInputs().forEach(input => { input.disabled = busy; });
  balanceSave.disabled = trialRun.disabled = busy || balanceConflict || !dirty || !balanceForm.checkValidity();
  balanceReset.disabled = busy || !dirty;
  trialHero.disabled = trialDuration.disabled = pendingTrial;
}

function clearTrial() {
  byId("trial-results").hidden = true;
  trialStatus.textContent = balanceDirty() ? "Можно проверить правки перед сохранением."
    : "Измените параметры, чтобы сравнить варианты.";
}

async function loadBalance() {
  if (pendingBalance || pendingTrial) return;
  pendingBalance = true;
  balanceStatus.textContent = "Загрузка параметров…";
  updateBalanceControls();
  try {
    const result = await request("/api/admin/balance");
    const {values, fields: metadata} = result.json;
    savedBalance = values;
    revision = result.revision;
    balanceConflict = false;
    const groups = Object.entries(balanceGroups).map(([title, names]) => [title, names.filter(name => name in metadata)]);
    const extra = Object.keys(metadata).filter(name => !groups.some(([, names]) => names.includes(name)));
    if (extra.length) groups.push(["Другие параметры", extra]);
    fields.replaceChildren(...groups.filter(([, names]) => names.length).map(([title, names]) => {
      const card = panel(title);
      for (const name of names) {
        const spec = metadata[name];
        const label = element("label", spec.label);
        const input = element("input");
        Object.assign(input, {name, type: "number", min: spec.min, max: spec.max, required: true, step: 1, value: values[name]});
        label.append(input, element("small", `Допустимо от ${spec.min} до ${spec.max}`));
        card.append(label);
      }
      return card;
    }));
    balanceStatus.textContent = "Параметры загружены.";
    clearTrial();
  } catch (error) {
    balanceStatus.textContent = error.message;
  } finally {
    pendingBalance = false;
    updateBalanceControls();
  }
}

balanceForm.addEventListener("input", () => {
  if (!balanceConflict) balanceStatus.textContent = balanceDirty() ? "Есть несохранённые изменения." : "Правок нет.";
  clearTrial();
  updateBalanceControls();
});
balanceReset.addEventListener("click", () => {
  for (const input of balanceInputs()) input.value = savedBalance[input.name];
  if (!balanceConflict) balanceStatus.textContent = "Правки сброшены.";
  clearTrial();
  updateBalanceControls();
});
balanceForm.addEventListener("submit", async event => {
  event.preventDefault();
  if (balanceSave.disabled) return;
  const values = draftBalance();
  pendingBalance = true;
  balanceStatus.textContent = "Сохранение…";
  updateBalanceControls();
  try {
    const result = await request("/api/admin/balance", {method: "PUT",
      headers: {"Content-Type": "application/json", "If-Match": revision}, body: JSON.stringify(values)});
    savedBalance = result.json;
    revision = result.revision;
    balanceStatus.textContent = "Параметры сохранены для всех миров.";
    auditData = null;
    goldReport = null;
    clearTrial();
  } catch (error) {
    balanceConflict = error.status === 412;
    balanceStatus.textContent = error.message;
  } finally {
    pendingBalance = false;
    updateBalanceControls();
  }
});

function renderTrial(result) {
  const labels = {
    initial_gold: "Золото на старте", final_gold: "Золото в конце", gold_change: "Изменение золота",
    victories: "Победы", defeats: "Поражения", quests: "Выполненные задания", gear: "Подобранная экипировка",
    min_hp_percent: "Минимальное здоровье, %", level: "Уровень в конце",
  };
  byId("trial-rows").replaceChildren(...Object.entries(labels).map(([key, label]) => {
    const row = element("tr");
    const heading = element("th", label);
    heading.scope = "row";
    const current = result.current[key];
    const proposed = result.proposed[key];
    const delta = proposed - current;
    row.append(heading, element("td", display(current)), element("td", display(proposed)),
      element("td", `${delta > 0 ? "+" : ""}${display(delta)}`));
    return row;
  }));
  byId("trial-results").hidden = false;
  trialStatus.textContent = `${result.hero || "Новый герой"} · ${result.seconds / 60} мин. симуляции. Живой мир не изменился.`;
}

trialRun.addEventListener("click", async () => {
  const values = draftBalance();
  const trialRevision = revision;
  const params = new URLSearchParams({seconds: trialDuration.value});
  if (trialHero.value) params.set("hero_id", trialHero.value);
  pendingTrial = true;
  byId("trial-results").hidden = true;
  trialStatus.textContent = "Прогон выполняется…";
  updateBalanceControls();
  try {
    const {json} = await request(`/api/admin/balance/trial?${params}`, {method: "POST",
      headers: {"Content-Type": "application/json", "If-Match": trialRevision}, body: JSON.stringify(values)});
    if (savedBalance && !balanceConflict && revision === trialRevision) renderTrial(json);
    else trialStatus.textContent = "Баланс изменился во время прогона. Загрузите его и повторите сравнение.";
  } catch (error) {
    if (error.status === 412) balanceConflict = true;
    trialStatus.textContent = error.message;
  } finally {
    pendingTrial = false;
    updateBalanceControls();
  }
});

const usageMetric = byId("usage-metric");
let usageDays;
let usageSelected;
let pendingUsage = false;

function renderUsage() {
  if (!usageDays?.length) return;
  const isCost = usageMetric.value === "cost";
  const values = usageDays.map(day => isCost ? Number(day.cost_usd) : day.input_tokens + day.output_tokens);
  const format = value => isCost ? `${money.format(value)} USD` : `${display(value)} токенов`;
  const maximum = Math.max(0, ...values);
  const total = values.reduce((sum, value) => sum + value, 0);
  const missing = usageDays.reduce((sum, day) => sum + day.requests_without_tokens, 0);
  byId("usage-total").textContent = !isCost && missing
    ? `${format(total)} · запросов без полных данных — ${display(missing)}` : format(total);
  function showDay(index) {
    usageSelected = index;
    const day = usageDays[index];
    const pending = day.unconfirmed_requests ? ` · ожидают подтверждения ${display(day.unconfirmed_requests)} (резерв ${money.format(Number(day.reserved_usd))} USD)` : "";
    byId("usage-detail").textContent = `${day.date} · ${format(values[index])} · подтверждено запросов ${display(day.confirmed_requests)}${pending}`;
  }
  const chart = byId("usage-chart");
  chart.replaceChildren(...usageDays.map((day, index) => {
    const bar = element("button");
    const fill = element("span");
    bar.type = "button";
    bar.title = `${day.date} · ${format(values[index])}`;
    bar.setAttribute("aria-label", bar.title);
    for (const event of ["pointerenter", "focus", "click"]) bar.addEventListener(event, () => showDay(index));
    fill.style.setProperty("--bar-size", `${maximum ? values[index] / maximum * 100 : 0}%`);
    bar.append(fill);
    return bar;
  }));
  chart.hidden = false;
  byId("usage-dates").replaceChildren(element("small", usageDays[0].date), element("small", usageDays.at(-1).date));
  showDay(usageSelected);
}

async function loadUsage() {
  if (pendingUsage) return;
  pendingUsage = true;
  try {
    const {json} = await request("/api/admin/usage");
    usageDays = json.days;
    usageSelected = usageDays.length - 1;
    if (usageDays.length) renderUsage();
    else byId("usage-total").textContent = "Данных за период пока нет.";
  } catch (error) {
    byId("usage-total").textContent = error.message;
  } finally {
    pendingUsage = false;
  }
}
usageMetric.addEventListener("change", renderUsage);

const auditStatus = byId("audit-status");
const auditMore = byId("audit-more");
const restoreDialog = byId("restore-dialog");
const restoreSubmit = byId("restore-submit");
const restoreClose = byId("restore-close");
let auditData;
let auditBalance;
let auditRevision;
let pendingAudit = false;
let restoringEntry;
let pendingRestore = false;
const auditNames = {
  balance_updated: "Изменены параметры баланса",
  balance_restored: "Баланс восстановлен",
  hero_deleted: "Удалено сохранение героя",
  fortress_demo: "Запущено демо крепости",
};

function balanceDifferences(before, after) {
  return Object.keys(auditBalance.fields).filter(key => before[key] !== after[key])
    .map(key => [auditBalance.fields[key].label, `${before[key] ?? "—"} → ${after[key] ?? "—"}`]);
}

function openRestore(entry) {
  restoringEntry = entry;
  byId("restore-description").textContent = `Будут применены параметры, действовавшие до записи №${entry.id}.`;
  summary(byId("restore-changes"), balanceDifferences(auditBalance.values, entry.previous));
  byId("restore-status").textContent = "";
  restoreSubmit.disabled = false;
  restoreDialog.showModal();
}

function renderAudit() {
  const {entries, before} = auditData;
  byId("audit-list").replaceChildren(...entries.map(entry => {
    const row = element("li");
    const entryTop = element("div", null, "audit-entry");
    const title = element("h2", auditNames[entry.action] || entry.action);
    const time = element("time", `${dateTime.format(entry.at)} UTC · №${entry.id}`);
    time.dateTime = new Date(entry.at).toISOString();
    entryTop.append(title, time);
    row.append(entryTop);
    if (entry.previous) {
      const details = element("details");
      const changes = element("dl", null, "summary-list");
      details.append(element("summary", "Изменённые параметры"), changes);
      summary(changes, balanceDifferences(entry.previous, entry.current));
      row.append(details);
      if (entry.restored_from) row.append(element("small", `Откат к состоянию до записи №${entry.restored_from}`));
      if (balanceDifferences(auditBalance.values, entry.previous).length) {
        const restore = element("button", "Восстановить прежние параметры", "secondary");
        restore.type = "button";
        restore.addEventListener("click", () => openRestore(entry));
        row.append(restore);
      }
    } else if (entry.name) {
      row.append(element("p", entry.name), element("small", entry.hero_id));
    }
    return row;
  }));
  auditMore.hidden = !before;
  auditStatus.textContent = entries.length ? `Записей на экране — ${display(entries.length)}.` : "В журнале пока нет действий.";
}

async function loadAudit(older = false) {
  if (pendingAudit) return;
  const cursor = older && auditData?.before;
  pendingAudit = true;
  auditMore.disabled = true;
  auditStatus.textContent = "Загрузка журнала…";
  try {
    if (!cursor) {
      const now = await request("/api/admin/balance");
      auditBalance = now.json;
      auditRevision = now.revision;
    }
    const {json} = await request(cursor ? `/api/admin/audit?before=${cursor}` : "/api/admin/audit");
    auditData = {before: json.before, entries: cursor ? [...auditData.entries, ...json.entries] : json.entries};
    renderAudit();
  } catch (error) {
    auditStatus.textContent = error.message;
  } finally {
    pendingAudit = false;
    auditMore.disabled = false;
  }
}

auditMore.addEventListener("click", () => loadAudit(true));
restoreClose.addEventListener("click", () => restoreDialog.close());
restoreDialog.addEventListener("cancel", event => { if (pendingRestore) event.preventDefault(); });
restoreSubmit.addEventListener("click", async () => {
  pendingRestore = true;
  restoreSubmit.disabled = restoreClose.disabled = true;
  const status = byId("restore-status");
  status.textContent = "Применяем откат…";
  try {
    await request(`/api/admin/balance/restore/${restoringEntry.id}`, {
      method: "POST", headers: {"If-Match": auditRevision},
    });
    if (balanceDirty()) {
      balanceConflict = true;
      balanceStatus.textContent = "Баланс изменился после отката. Обновите параметры перед сохранением.";
      updateBalanceControls();
    } else {
      savedBalance = null;
    }
    clearTrial();
    restoreDialog.close();
    auditData = null;
    goldReport = null;
    await loadAudit();
    if (auditData) auditStatus.textContent = "Баланс восстановлен. Откат записан в журнал.";
    byId("page-title").focus({preventScroll: true});
  } catch (error) {
    status.textContent = error.message;
    restoreSubmit.disabled = error.status === 412;
  } finally {
    restoreClose.disabled = false;
    pendingRestore = false;
  }
});

const refresh = byId("refresh");
refresh.addEventListener("click", async () => {
  if (page === "balance" && pendingTrial) return;
  if (page === "balance" && balanceDirty() &&
      !window.confirm("Обновить параметры с сервера и сбросить несохранённые правки?")) return;
  refresh.disabled = true;
  try {
    if (page === "balance") await loadBalance();
    else if (page === "usage") await loadUsage();
    else if (page === "audit") await loadAudit();
    else if (page === "economy") await Promise.all([loadOverview(), loadGold()]);
    else await loadOverview();
  } finally {
    refresh.disabled = false;
  }
});

navigate();
loadOverview();
