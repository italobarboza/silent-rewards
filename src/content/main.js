"use strict";

(async () => {
  const { DEFAULTS, normalizeName } = SilentRewards;
  const ATTR = "data-silent-rewards";
  const DEBUG_ATTR = "data-silent-rewards-debug"; // on <html>, for hide.css
  const NOTICE_ATTR = "data-silent-rewards-notice";
  const site = /(^|\.)kick\.com$/.test(location.hostname) ? SilentRewards.kick : SilentRewards.twitch;
  const manualKey = `${site.id}User`;
  const detectedKey = `${site.id}Detected`;

  let settings = DEFAULTS;
  let ownNames = new Set();

  function refreshOwnNames() {
    const detected = site.detectUsers();
    // A manually entered name takes precedence over detection.
    const names = settings[manualKey] ? [settings[manualKey]] : detected;
    ownNames = new Set(names.map(normalizeName).filter(Boolean));
    return detected;
  }

  function noticeFor(author) {
    return author
      ? browser.i18n.getMessage("notice", [author])
      : browser.i18n.getMessage("noticeUnknown");
  }

  function setAttr(el, name, value) {
    if (value === null) el.removeAttribute(name);
    else if (el.getAttribute(name) !== value) el.setAttribute(name, value);
  }

  // Re-evaluates everything on each pass, since the chats reuse elements.
  function scan() {
    const marks = new Map(); // element → notice (null = hide without a notice)
    const own = new Set(); // the user's own redemptions, which stay visible
    document.documentElement.toggleAttribute(DEBUG_ATTR, settings.debug);
    for (const reward of site.findRewards()) {
      const { label, names } = site.authorOf(reward);
      if (settings.showOwn && names.some((name) => ownNames.has(normalizeName(name)))) {
        for (const el of site.elementsToHide(reward)) own.add(el);
        continue;
      }
      // The first element is the redemption row; the rest are visual extras.
      const [row, ...extras] = site.elementsToHide(reward);
      marks.set(row, settings.debug ? noticeFor(label) : null);
      for (const el of extras) marks.set(el, null);
    }
    for (const el of document.querySelectorAll(`[${ATTR}]`)) {
      if (marks.has(el) || own.has(el)) continue;
      el.removeAttribute(ATTR);
      el.removeAttribute(NOTICE_ATTR);
    }
    for (const [el, notice] of marks) {
      setAttr(el, ATTR, notice === null ? "hidden" : "debug");
      setAttr(el, NOTICE_ATTR, notice);
    }
    for (const el of own) {
      setAttr(el, ATTR, "own");
      setAttr(el, NOTICE_ATTR, null);
    }
    site.afterScan?.();
  }

  // Listens before the first read, so that no change made in between is lost.
  browser.storage.onChanged.addListener(async (changes, area) => {
    if (area !== "local" || !Object.keys(changes).some((key) => key in DEFAULTS)) return;
    settings = await browser.storage.local.get(DEFAULTS);
    refreshOwnNames();
    scan();
  });
  settings = await browser.storage.local.get(DEFAULTS);

  const detected = refreshOwnNames();
  // Only used by the options page to show which account was detected.
  // An iframe may lack access to the session, so only the top page clears the value.
  if (detected.length || window === window.top) {
    browser.storage.local.set({ [detectedKey]: detected[0] ?? "" });
  }
  scan();

  // The callback runs before paint, so the redemption never flashes on screen.
  new MutationObserver(scan).observe(document.body, {
    childList: true,
    subtree: true,
    characterData: true,
  });
})();
