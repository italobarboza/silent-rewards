"use strict";

(async () => {
  const { DEFAULTS } = SilentRewards;
  const t = browser.i18n.getMessage;

  document.documentElement.lang = t("@@ui_locale").replace("_", "-");
  for (const el of document.querySelectorAll("[data-i18n]")) el.textContent = t(el.dataset.i18n);

  const radios = document.querySelectorAll('input[name="showOwn"]');
  const accounts = document.getElementById("accounts");
  const saved = document.getElementById("saved");
  let savedTimer;

  async function save(values) {
    try {
      await browser.storage.local.set(values);
      saved.textContent = t("saved");
    } catch (error) {
      saved.textContent = t("saveError", [error.message]);
    }
    clearTimeout(savedTimer);
    savedTimer = setTimeout(() => { saved.textContent = ""; }, 2500);
  }

  const data = await browser.storage.local.get({ ...DEFAULTS, twitchDetected: "", kickDetected: "" });

  for (const radio of radios) {
    radio.checked = radio.value === String(data.showOwn);
    radio.addEventListener("change", () => {
      accounts.disabled = radio.value === "false";
      save({ showOwn: radio.value === "true" });
    });
  }
  const debug = document.getElementById("debug");
  debug.checked = data.debug;
  debug.addEventListener("change", () => save({ debug: debug.checked }));

  // Accounts only matter when the user's own redemptions are shown.
  accounts.disabled = !data.showOwn;

  for (const site of ["twitch", "kick"]) {
    const input = document.getElementById(`${site}User`);
    const detected = data[`${site}Detected`];
    input.value = data[`${site}User`];
    input.addEventListener("change", () => {
      input.value = input.value.trim().replace(/^@/, "");
      save({ [input.id]: input.value });
    });
    document.getElementById(`${site}Status`).textContent = detected
      ? t("detected", [detected])
      : t("notDetected");
  }
})();
