(() => {
  const copy = {
    en: {
      email: "Email address", entry: "Sign in", send: "Send code",
      inbox: "Check your email", code: "One-time code", verify: "Verify code",
      resend: "Send another code", change: "Use another email",
      name: "God name", naming: "Name your God", next: "Continue",
      hint: "Your hero and other adventurers will know this name.",
      sent: "Enter your sign-in code.",
      expired: "This code is invalid or expired.", taken: "That name is already taken.",
      invalid: "Enter a valid name.", retry: "Try again in a moment.",
      signOut: "Sign out", patron: name => `Serves ${name}`,
      backstory: "Backstory", suggest: "Suggest a story",
      backstoryHint: "Your hero will remember this past and draw on it when making choices.",
      backstoryPlaceholder: "Where did your hero come from, and what matters to them?",
      backstoryRequired: "Write or generate a backstory for your hero.",
      origins: {
        male: [
          "I grew up mending cartwheels in a workshop off the old road.",
          "I worked the ferry until a spring flood changed the river's course.",
          "I used to carry letters between villages. I knew their dogs better than their mayors.",
          "I worked at the quarry. One winter we spent more time clearing snow than cutting stone.",
          "I helped run a roadside inn. The travelers always knew when the harvest was good.",
        ],
        female: [
          "I apprenticed to a potter whose bowls outlasted every table they sat on.",
          "I kept the crossing's lamp lit through three winters.",
          "I helped a traveling healer carry bandages to isolated farms.",
          "I worked alongside the millers. An early frost sent me looking for work upriver.",
          "I spent my first summers tending sheep beyond the forest road.",
        ],
      },
      motives: [
        "In Orakulovo I hope to find an honest craft that can keep a roof over my head.",
        "I came to Orakulovo to repay a favor to the friends who once took me in.",
        "I want to explore the valleys beyond Orakulovo. Everyone draws the maps a little differently.",
        "I made a vow to bring my family back news from Orakulovo before the first frost.",
        "I want a life where I can choose my own road. Orakulovo is my first stop.",
        "I saved enough for the road to Orakulovo. This time I'm bringing spare supplies in case winter comes early.",
        "In Orakulovo I hope to meet the people who keep the old roads safe.",
        "I want to learn how the innkeepers in Orakulovo welcome travelers and start a place of my own someday.",
        "I came to Orakulovo to find out why nobody agrees on what lies beyond the watchtower.",
        "I left good people behind. I want to build a home in Orakulovo where they can always find me.",
      ],
    },
    ru: {
      email: "Электронная почта", entry: "Вход в игру", send: "Отправить код",
      inbox: "Проверьте почту", code: "Одноразовый код", verify: "Подтвердить код",
      resend: "Отправить новый код", change: "Указать другую почту",
      name: "Имя Бога", naming: "Назовите Бога", next: "Продолжить",
      hint: "Это имя будут знать ваш герой и другие авантюристы.",
      sent: "Введите код для входа.",
      expired: "Код неверен или срок его действия истёк.", taken: "Это имя уже занято.",
      invalid: "Введите допустимое имя.", retry: "Повторите попытку чуть позже.",
      signOut: "Выйти", patron: name => `Покровитель — ${name}`,
      backstory: "Предыстория", suggest: "Предложить историю",
      backstoryHint: "Герой запомнит своё прошлое и будет учитывать его в решениях.",
      backstoryPlaceholder: "Откуда пришёл герой и что для него важно?",
      backstoryRequired: "Напишите предысторию героя или выберите предложенную.",
      origins: {
        male: [
          "Я вырос в мастерской у старой дороги и с детства чинил тележные колёса.",
          "Я работал на переправе, пока весеннее половодье не изменило русло реки.",
          "Я носил письма между деревнями и знал местных собак лучше, чем старост.",
          "Я работал в каменоломне. В одну зиму мы больше расчищали снег, чем рубили камень.",
          "Я помогал держать постоялый двор. От проезжих всегда можно было узнать, удался ли урожай.",
        ],
        female: [
          "Я училась у гончара, чьи миски переживали любой стол, на который их ставили.",
          "Три зимы я зажигала фонарь у переправы, чтобы люди видели берег.",
          "Я помогала странствующей лекарке носить перевязки по дальним хуторам.",
          "Я работала с мельниками. После ранних заморозков пришлось искать заработок выше по реке.",
          "В детстве я каждое лето пасла овец за лесной дорогой.",
        ],
      },
      motives: [
        "В Оракулове я хочу найти ремесло, которое даст мне крышу над головой.",
        "В Оракулове я надеюсь отплатить добром друзьям, которые когда-то дали мне приют.",
        "Хочу исследовать долины за Оракуловом. У каждого встречного своя карта этих мест.",
        "Семья ждёт весть из Оракулова до первых заморозков. Для меня это вопрос долга.",
        "Хочу выбирать дорогу самостоятельно. Оракулово будет первой остановкой.",
        "Я собираюсь в Оракулово с запасом еды и тёплой одежды на случай ранней зимы.",
        "В Оракулове я хочу познакомиться с людьми, которые защищают старые дороги.",
        "Хочу узнать, как в Оракулове принимают путников, и когда-нибудь открыть свой постоялый двор.",
        "Мне хочется разгадать тайну дороги за сторожевой башней Оракулова. Сколько людей, столько версий.",
        "В Оракулове я хочу устроить дом, где те, кто мне дорог, всегда смогут меня найти.",
      ],
    },
  };
  let account;
  let email = "";
  const labels = () => {
    const requested = new URLSearchParams(location.search).get("lang");
    if (requested === "en" || requested === "ru") return copy[requested];
    return copy[document.documentElement.lang.startsWith("ru") ? "ru" : "en"];
  };

  async function request(path, method = "GET", data) {
    const response = await fetch(`/api/auth/${path}`, {
      method,
      cache: "no-store",
      ...(data ? {headers: {"Content-Type": "application/json"}, body: JSON.stringify(data)} : {}),
    });
    if (!response.ok) throw Object.assign(new Error("Account request failed"), {status: response.status});
    return response.status === 204 ? null : response.json();
  }

  function render(step, resume) {
    const section = document.querySelector("#auth-gate");
    const words = labels();
    const [title, label, action, type, autocomplete, inputMode, hint] = {
      email: [words.entry, words.email, words.send, "email", "email", "email", ""],
      code: [words.inbox, words.code, words.verify, "text", "one-time-code", "numeric", words.sent],
      name: [words.naming, words.name, words.next, "text", "off", "text", words.hint],
    }[step];
    const marks = {email: "scroll", code: "key", name: "shield"};
    section.querySelector("#auth-content").innerHTML = `<form class="auth-form" data-step="${step}">
      <div class="auth-heading">
        <svg aria-hidden="true" viewBox="0 0 24 24"><use href="/art/sheet-icons.svg#${marks[step]}"/></svg>
        <h2 id="auth-title">${title}</h2>
      </div>
      <label for="auth-entry">${label}</label>
      <div class="auth-field">
        <input id="auth-entry" aria-describedby="auth-hint auth-error" required type="${type}"
               autocomplete="${autocomplete}" inputmode="${inputMode}">
      </div>
      <p id="auth-hint" ${hint ? "" : "hidden"}>${hint}</p>
      <p id="auth-error" role="status"></p>
      <button class="auth-submit" type="submit">
        <svg aria-hidden="true" viewBox="0 0 24 24"><use href="/art/sheet-icons.svg#${step === "email" ? "scroll" : "key"}"/></svg>
        <span>${action}</span>
      </button>
      ${step === "code" ? `<div class="auth-options">
        <button type="button" data-change>${words.change}</button>
        <button type="button" data-resend>${words.resend}</button>
      </div>` : ""}
    </form>`;
    section.hidden = false;
    document.body.classList.add("auth-active");
    section.querySelector(".auth-tools").append(document.querySelector("#menu-sound"));
    const form = section.querySelector("form");
    const input = form.querySelector("input");
    const error = form.querySelector("#auth-error");
    if (step === "email") { input.value = email; input.maxLength = 254; }
    if (step === "code") { input.pattern = "[0-9]{4}|[0-9]{6}"; input.maxLength = 6; }
    if (step === "name") { input.minLength = 2; input.maxLength = 24; }
    if (step !== "email") input.focus({preventScroll: true});

    async function transact(run) {
      const controls = [...form.querySelectorAll("button,input")];
      for (const control of controls) control.disabled = true;
      error.textContent = "";
      delete error.dataset.tone;
      input.removeAttribute("aria-invalid");
      form.setAttribute("aria-busy", "true");
      try {
        await run();
      } catch (failure) {
        if (step === "code" && [401, 422].includes(failure.status)) error.textContent = words.expired;
        else if (step === "name" && failure.status === 409) error.textContent = words.taken;
        else if (step === "name" && failure.status === 422) error.textContent = words.invalid;
        else if (step === "name" && failure.status === 401) render("email", resume);
        else error.textContent = words.retry;
        if (error.textContent) {
          error.dataset.tone = "error";
          input.setAttribute("aria-invalid", "true");
        }
      } finally {
        form.removeAttribute("aria-busy");
        for (const control of controls) control.disabled = false;
      }
    }

    form.addEventListener("submit", event => {
      event.preventDefault();
      const value = input.value.trim();
      transact(async () => {
        if (step === "email") {
          email = value;
          await request("otp", "POST", {email});
          render("code", resume);
          return;
        }
        account = step === "code" ? await request("verify", "POST", {email, code: value})
          : await request("god", "PUT", {name: value});
        if (!account.god) {
          render("name", resume);
          return;
        }
        section.hidden = true;
        document.body.classList.remove("auth-active");
        document.querySelector("#menu-sound-home").after(document.querySelector("#menu-sound"));
        resume();
      });
    });
    form.querySelector("[data-resend]")?.addEventListener("click", () => transact(async () => {
      await request("otp", "POST", {email});
      error.textContent = words.sent;
    }));
    form.querySelector("[data-change]")?.addEventListener("click", () => render("email", resume));
  }

  window.godAccount = {
    get authenticated() { return Boolean(account?.enabled && account.authenticated); },
    get words() { return labels(); },
    backstories(gender) {
      const {origins, motives} = labels();
      return origins[gender].flatMap(origin => motives.map(motive => `${origin} ${motive}`));
    },
    async requireEntry(resume) {
      account = await request("session");
      if (!account.enabled || account.authenticated && account.god) return true;
      render(account.authenticated ? "name" : "email", resume);
      return false;
    },
    async logout() { await request("logout", "POST"); },
  };
})();
