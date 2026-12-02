(() => {
  const copy = {
    en: {
      email: "Email address", entry: "Enter The Wayward", send: "Send code",
      inbox: "Check your email", code: "One-time code", verify: "Verify code",
      resend: "Send another code", change: "Use another email",
      name: "God name", naming: "Name your God", next: "Continue",
      hint: "Your hero and other adventurers will know this name.",
      sent: "Enter the six-digit code sent to your email address.",
      expired: "This code is invalid or expired.", taken: "That name is already taken.",
      invalid: "Enter a valid name.", retry: "Try again in a moment.",
      signOut: "Sign out", patron: name => `Serves ${name}`,
      backstory: "Backstory (optional)", suggest: "Suggest a backstory",
      drafts: [
        "I used to mend wagon wheels. Now I want to see where the road beyond Orakulovo leads.",
        "I brought the family compass to Orakulovo. It only points to the nearest tavern.",
        "I owe someone at the crossing a favor. Word is they work with the guild now.",
      ],
    },
    ru: {
      email: "Электронная почта", entry: "Войти в Самовольцев", send: "Отправить код",
      inbox: "Проверьте почту", code: "Одноразовый код", verify: "Подтвердить код",
      resend: "Отправить новый код", change: "Указать другую почту",
      name: "Имя Бога", naming: "Назовите Бога", next: "Продолжить",
      hint: "Это имя будут знать ваш герой и другие авантюристы.",
      sent: "Введите шестизначный код, отправленный на вашу почту.",
      expired: "Код неверен или срок его действия истёк.", taken: "Это имя уже занято.",
      invalid: "Введите допустимое имя.", retry: "Повторите попытку чуть позже.",
      signOut: "Выйти", patron: name => `Покровитель — ${name}`,
      backstory: "Предыстория (необязательно)", suggest: "Предложить историю",
      drafts: [
        "Ещё недавно моей работой было чинить колёса. Теперь я хочу узнать, куда ведёт дорога за Оракуловом.",
        "Я взял в Оракулово семейный компас. Он указывает только на ближайшую таверну.",
        "На переправе я задолжал услугу. Говорят, этот человек теперь работает с гильдией.",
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
    section.innerHTML = `<form class="auth-form">
      <h2 id="auth-title">${title}</h2>
      <label for="auth-entry">${label}</label>
      <input id="auth-entry" aria-describedby="auth-hint auth-error" required type="${type}"
             autocomplete="${autocomplete}" inputmode="${inputMode}">
      <p id="auth-hint" ${hint ? "" : "hidden"}>${hint}</p>
      <p id="auth-error" role="status"></p>
      <button type="submit">${action}</button>
      ${step === "code" ? `<div class="auth-options">
        <button type="button" data-resend>${words.resend}</button>
        <button type="button" data-change>${words.change}</button>
      </div>` : ""}
    </form>`;
    section.hidden = false;
    const form = section.querySelector("form");
    const input = form.querySelector("input");
    const error = form.querySelector("#auth-error");
    if (step === "email") { input.value = email; input.maxLength = 254; }
    if (step === "code") { input.pattern = "[0-9]{6}"; input.maxLength = 6; }
    if (step === "name") { input.minLength = 2; input.maxLength = 24; }
    input.focus();

    async function transact(run) {
      const controls = [...form.querySelectorAll("button,input")];
      for (const control of controls) control.disabled = true;
      error.textContent = "";
      try {
        await run();
      } catch (failure) {
        if (step === "code" && [401, 422].includes(failure.status)) error.textContent = words.expired;
        else if (step === "name" && failure.status === 409) error.textContent = words.taken;
        else if (step === "name" && failure.status === 422) error.textContent = words.invalid;
        else if (step === "name" && failure.status === 401) render("email", resume);
        else error.textContent = words.retry;
      } finally {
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
    async requireEntry(resume) {
      account = await request("session");
      if (!account.enabled || account.authenticated && account.god) return true;
      render(account.authenticated ? "name" : "email", resume);
      return false;
    },
    async logout() { await request("logout", "POST"); },
  };
})();
