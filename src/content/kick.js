"use strict";

SilentRewards.kick = (() => {
  // Kick gives redemptions no class of their own. This is the card structure:
  //   .border-l-4 > … > button (user) + p.line-clamp-2 ("redeemed <reward>")
  // It does not depend on the text, so it works in any language.
  const REWARD = "#chatroom-messages .border-l-4:has(button + p.line-clamp-2)";

  return {
    id: "kick",

    findRewards: () => new Set(document.querySelectorAll(REWARD)),

    // Hides the content but keeps the [data-index] row: the virtualized list
    // measures that row and recalculates the position of the others.
    elementsToHide: (card) => [card],

    authorOf(card) {
      const label = card.querySelector("button:has(+ p.line-clamp-2)").textContent.trim();
      return { label, names: [label] };
    },

    // The session arrives serialized (with escaped quotes) in the page scripts.
    detectUsers() {
      for (const { textContent } of document.scripts) {
        const start = textContent.search(/\\*"status\\*":\\*"authenticated\\*",\\*"user\\*":\{/);
        if (start === -1) continue;
        const match = textContent.slice(start, start + 4000).match(/\\*"username\\*":\\*"([\w-]+)\\*"/);
        if (match) return [match[1]];
      }
      return [];
    },
  };
})();
