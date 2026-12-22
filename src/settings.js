"use strict";

// Shared by the content scripts and the options page.
globalThis.SilentRewards = {
  DEFAULTS: {
    showOwn: false,
    // Shows a notice in place of each silenced redemption.
    debug: false,
    // Names entered manually, for when automatic detection fails.
    twitchUser: "",
    kickUser: "",
  },

  normalizeName(name) {
    return String(name ?? "").trim().replace(/^@/, "").toLowerCase();
  },
};
