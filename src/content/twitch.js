"use strict";

SilentRewards.twitch = (() => {
  const NOTICE = '[data-test-selector="user-notice-line"], .user-notice-line';
  const MARKER = [
    ".channel-points-reward-line",
    ".channel-points-reward-line__icon",
    ".chat-line__message-body--highlighted",
    ".ffz--points-line", // FrankerFaceZ
    ".seventv-reward-message-container", // 7TV
  ].join(",");
  // Author of the message sent with the redemption, or the name in the notice itself.
  const AUTHOR = [
    ".chat-author__display-name",
    ".chat-author__intl-login",
    ".chatter-name",
    ".reward-username",
    ".seventv-chat-user-username",
  ].join(",");
  // The "watch streak" notice may include the points icon, but it is not a redemption.
  const WATCH_STREAK = /watch[\s-]streak/i;

  function headerOf(row) {
    return row.querySelector(".channel-points-reward-line")
      ?? row.querySelector(".channel-points-reward-line__icon")?.parentElement
      ?? null;
  }

  return {
    id: "twitch",

    findRewards() {
      const rows = new Set();
      for (const marker of document.querySelectorAll(MARKER)) {
        const row = marker.closest(NOTICE)
          ?? marker.closest(".ffz--points-line, .seventv-message, .chat-line__message")
          ?? marker;
        if (!WATCH_STREAK.test(headerOf(row)?.textContent ?? "")) rows.add(row);
      }
      return rows;
    },

    // The notice's colored rail is an empty sibling of the row, inside the same wrapper.
    elementsToHide(row) {
      if (!row.matches(NOTICE)) return [row];
      const rails = [...(row.parentElement?.children ?? [])].filter(
        (el) => el !== row && !el.textContent.trim() && /border/.test(el.getAttribute("style") ?? ""),
      );
      return [row, ...rails];
    },

    // label is the displayed name; names are the forms compared with the user's account.
    authorOf(row) {
      const login = (row.closest("[data-a-user]") ?? row.querySelector("[data-a-user]"))?.dataset.aUser;
      const label = row.querySelector(AUTHOR)?.textContent.trim() || login;
      if (login) return { label, names: [login] };
      // Localized names appear as "表示名 (login)".
      if (label) return { label, names: label.split(/[\s()]+/) };

      // Without a message, Twitch writes "<user> redeemed <reward>" as plain text.
      // In Japanese, for example, the name is joined to the text, hence \w+ (ASCII only) first.
      const text = headerOf(row)?.textContent.trim() ?? "";
      const name = text.match(/^\w+|^\S+/)?.[0];
      // "Redeemed: <reward>" does not include the user.
      if (!name || /^\s*[:：]/.test(text.slice(name.length)) || /[:：]$/.test(name)) return { label: "", names: [] };
      return { label: name, names: [name] };
    },

    detectUsers() {
      return document.cookie
        .split("; ")
        .filter((cookie) => /^(login|name)=/.test(cookie))
        .map((cookie) => {
          const value = cookie.slice(cookie.indexOf("=") + 1);
          try { return decodeURIComponent(value); } catch { return value; }
        });
    },
  };
})();
