// Keystone front end. All rules live on the server (keystone/evaluate.py);
// this file only sends what was typed and shows the answer.
(() => {
  const $ = (id) => document.getElementById(id);
  const form = $("form"), user = $("username"), pw = $("password"), confirmPw = $("confirm");
  const STATE_WORDS = { idle: "not checked yet", pass: "done", fail: "not met", pending: "checking soon" };
  const LIVE_DELAY = 120, DEEP_DELAY = 900, TROUBLE_AFTER = 3;

  let seq = 0, liveTimer, deepTimer, rejections = 0, last = null;

  async function post(url, body) {
    const r = await fetch(url, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
    if (!r.ok) throw new Error("Server error " + r.status);
    return r.json();
  }

  async function check(mode) {
    const mine = ++seq;
    const result = await post("/api/check", {
      username: user.value, password: pw.value, confirm: confirmPw.value, mode,
    });
    if (mine !== seq) return null; // a newer keystroke already asked again
    render(result);
    return result;
  }

  function render(r) {
    last = r;
    r.checks.forEach((c, i) => {
      const li = document.querySelector(`.check[data-id="${c.id}"]`);
      li.dataset.state = c.state;
      li.querySelector(".state-word").textContent = ", " + STATE_WORDS[c.state];
      li.querySelector(".detail").textContent = c.detail;
      document.querySelector(`[data-seg="${i}"]`).classList.toggle("on", c.state === "pass");
    });
    $("progressText").textContent = `${r.done} of ${r.total} done`;
    $("nextText").textContent = r.next_step;
    $("nextStep").classList.toggle("good", r.done === r.total && r.problems.length === 0);
    $("trimRow").hidden = !r.problems.some((p) => p.id === "spaces");
    renderChips(r);
    updateMatch();
  }

  // ABC / abc / 123 / #! chips under the variety rule
  function renderChips(r) {
    const box = $("typeChips");
    const typing = Boolean(r.types && pw.value);
    const short = r.checks.find((c) => c.id === "variety").state === "fail"; // only flag missing kinds while the rule fails
    box.classList.toggle("off", Boolean(r.passphrase));
    box.querySelectorAll(".chip").forEach((chip) => {
      const has = typing && r.types[chip.dataset.type];
      chip.classList.toggle("have", has);
      chip.classList.toggle("need", typing && !has && short);
    });
  }

  function schedule() {
    clearTimeout(liveTimer); clearTimeout(deepTimer);
    liveTimer = setTimeout(() => check("live").catch(showOffline), LIVE_DELAY);
    deepTimer = setTimeout(() => check("deep").catch(showOffline), DEEP_DELAY);
  }

  function showOffline() {
    $("nextText").textContent = "Keystone lost its connection. Make sure the Keystone window is still running, then try again.";
  }

  // ---- confirm field: only judge once they've typed enough ----
  function updateMatch(final = false) {
    const m = $("confirmMatch");
    const a = pw.value, b = confirmPw.value;
    m.className = "match";
    if (!b) { m.textContent = ""; return; }
    if (a === b) { m.textContent = "Matches"; m.classList.add("ok"); return; }
    if (!final && a.startsWith(b)) { m.textContent = ""; return; }
    m.textContent = "Doesn't match the new password yet"; m.classList.add("no");
  }

  // ---- errors after pressing Change password ----
  function clearErrors() {
    $("errorSummary").hidden = true;
    ["username", "password", "confirm"].forEach(clearFieldError);
  }
  function clearFieldError(name) {
    $(name + "Field").classList.remove("has-error");
    const e = $(name + "Error"); e.hidden = true; e.textContent = "";
    // Once every flagged field has been edited, the summary is out of date.
    if (!document.querySelector(".field.has-error")) $("errorSummary").hidden = true;
  }

  function showErrors(problems) {
    const list = $("errorList");
    list.innerHTML = "";
    const n = problems.length;
    $("errorTitle").textContent = n === 1 ? "1 thing to fix" : `${n} things to fix`;
    const seenField = new Set();
    problems.forEach((p, i) => {
      const li = document.createElement("li");
      if (i === 0 && n > 1) {
        const tag = document.createElement("span");
        tag.className = "first-tag"; tag.textContent = "Fix this first";
        li.appendChild(tag);
      }
      const a = document.createElement("a");
      a.href = "#" + p.field; a.textContent = p.message;
      a.addEventListener("click", (e) => { e.preventDefault(); $(p.field).focus(); });
      li.appendChild(a);
      list.appendChild(li);

      if (!seenField.has(p.field)) { // one message per field, the most serious one
        seenField.add(p.field);
        $(p.field + "Field").classList.add("has-error");
        const fe = $(p.field + "Error");
        fe.textContent = p.message; fe.hidden = false;
      }
    });
    const box = $("errorSummary");
    box.hidden = false;
    box.focus();
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearTimeout(liveTimer); clearTimeout(deepTimer);
    const btn = $("submitBtn");
    btn.disabled = true;
    try {
      const r = await check("submit");
      if (!r) return;
      if (r.status === "accepted") {
        clearErrors();
        $("doneUser").textContent = user.value.trim();
        $("formView").hidden = true;
        $("doneView").hidden = false;
        $("doneView").focus();
        return;
      }
      rejections++;
      showErrors(r.problems.length ? r.problems
        : [{ field: "password", message: "Wait a second for the last checks to finish, then try again." }]);
      $("trouble").hidden = rejections < TROUBLE_AFTER;
    } catch (err) {
      showOffline();
    } finally {
      btn.disabled = false;
    }
  });

  // ---- typing ----
  pw.addEventListener("input", () => { clearFieldError("password"); schedule(); });
  user.addEventListener("input", () => { clearFieldError("username"); if (pw.value) schedule(); });
  confirmPw.addEventListener("input", () => { clearFieldError("confirm"); updateMatch(); });
  confirmPw.addEventListener("blur", () => updateMatch(true));
  user.addEventListener("keydown", (e) => { // Enter in username moves on instead of submitting half a form
    if (e.key === "Enter" && !pw.value) { e.preventDefault(); pw.focus(); }
  });

  // Caps Lock warning
  [pw, confirmPw].forEach((el) => {
    ["keydown", "keyup"].forEach((t) => el.addEventListener(t, (e) => {
      if (e.getModifierState) $("capsWarn").hidden = !e.getModifierState("CapsLock");
    }));
    el.addEventListener("blur", () => { $("capsWarn").hidden = true; });
  });

  // Show / hide
  $("togglePw").addEventListener("click", () => {
    const show = pw.type === "password";
    setShown(show);
    pw.focus();
  });
  function setShown(show) {
    pw.type = show ? "text" : "password";
    $("togglePw").textContent = show ? "Hide" : "Show";
    $("togglePw").setAttribute("aria-pressed", String(show));
    $("togglePw").setAttribute("aria-label", show ? "Hide password" : "Show password");
  }

  $("trimBtn").addEventListener("click", () => {
    pw.value = pw.value.trim();
    confirmPw.value = confirmPw.value.trim();
    pw.focus(); schedule();
  });

  // ---- passphrase helper ----
  async function suggest() {
    const r = await post("/api/suggest", { username: user.value });
    $("phrase").textContent = r.passphrase;
    $("suggestBox").hidden = false;
    $("announcer").textContent = "Suggested passphrase: " + r.passphrase.split("-").join(" dash ");
  }
  $("suggestBtn").addEventListener("click", () => suggest().catch(showOffline));
  $("anotherBtn").addEventListener("click", () => suggest().catch(showOffline));
  $("troubleSuggest").addEventListener("click", () => {
    suggest().then(() => $("useBtn").focus()).catch(showOffline);
  });
  $("useBtn").addEventListener("click", () => {
    pw.value = confirmPw.value = $("phrase").textContent;
    setShown(true);
    $("suggestBox").hidden = true;
    clearErrors();
    $("announcer").textContent = "Passphrase filled in both password fields. It's shown so you can save it.";
    pw.focus(); schedule();
  });

  // ---- start over ----
  $("againBtn").addEventListener("click", () => {
    form.reset(); setShown(false); clearErrors();
    rejections = 0; $("trouble").hidden = true; $("suggestBox").hidden = true;
    $("doneView").hidden = true; $("formView").hidden = false;
    check("live").catch(() => {});
    user.focus();
  });

  check("live").catch(showOffline);
})();
