"use strict";

SilentRewards.kick = (() => {
  // Kick gives redemptions no class of their own. This is the card structure:
  //   .border-l-4 > … > button (user) + p.line-clamp-2 ("redeemed <reward>")
  // It does not depend on the text, so it works in any language.
  // hide.css uses the same selector to hide them before this script runs.
  const REWARD = "#chatroom-messages .border-l-4:has(button + p.line-clamp-2)";

  // The virtualized list reserves an estimated height for each new row and only
  // later notices that a hidden one is empty, so the chat would bounce on every
  // redemption. It also keeps a gap around empty rows, which adds up to a blank
  // space. Both are undone by moving the visible rows over the space of the
  // hidden ones, with the newest message kept at the bottom.
  const ROW = "#chatroom-messages [data-index]";
  const END_TOLERANCE = 150; // px; room for a row whose height is still an estimate
  const MAX_GAP = 10; // px; more than this around an empty row is an estimated height
  const shifts = new WeakMap(); // row → px it is moved by
  let list = null;
  let following = true; // whether the chat is scrolled to the newest message

  const topOf = (row) => Number(row.style.transform.match(/translateY\((-?[\d.]+)px\)/)?.[1] ?? NaN);

  function distanceToEnd() {
    const { scrollTop, clientHeight } = list.parentElement;
    return list.offsetHeight - scrollTop - clientHeight;
  }

  // Resize observers run right before paint, in creation order. Ours is created
  // after the site's, which measures the rows and scrolls in its own callback.
  // Observing again makes the callback run even without a resize.
  let beforePaint = null;
  let waiting = false;
  function recheckNextFrame() {
    if (waiting) return;
    waiting = true;
    requestAnimationFrame(() => {
      waiting = false;
      beforePaint.unobserve(list);
      beforePaint.observe(list);
    });
  }

  function watch(newList) {
    list = newList;
    following = distanceToEnd() < 5;
    beforePaint?.disconnect();
    beforePaint = new ResizeObserver(() => alignRows());
    beforePaint.observe(list);
    beforePaint.observe(list.parentElement);
    // The site corrects heights and positions by changing only these styles.
    new MutationObserver(() => alignRows()).observe(list, { attributes: true, attributeFilter: ["style"], subtree: true });
    list.parentElement.addEventListener("scroll", () => {
      if (!list.isConnected) return;
      following = distanceToEnd() < 5;
      if (following) alignRows();
    }, { passive: true });
  }

  function alignRows() {
    const rows = [...document.querySelectorAll(ROW)].sort((a, b) => a.dataset.index - b.dataset.index);
    if (!rows.length) return;
    if (rows[0].parentElement !== list) watch(rows[0].parentElement);
    const hidden = rows.map((row) => row.querySelector('[data-silent-rewards="hidden"]') !== null);
    if (!hidden.includes(true) && !rows.some((row) => shifts.get(row))) return;
    const newest = hidden.lastIndexOf(false);
    const tops = rows.map(topOf);
    if (newest === -1 || tops.some(Number.isNaN)) return;

    // Space taken by the hidden rows below each row.
    const height = list.offsetHeight;
    const below = new Array(rows.length).fill(
      newest === rows.length - 1 ? 0 : height - tops[newest] - rows[newest].offsetHeight,
    );
    for (let i = newest - 1; i >= 0; i--) {
      below[i] = below[i + 1] + (hidden[i + 1] ? tops[i + 2] - tops[i + 1] : 0);
    }
    // When reading older messages, the rows on screen keep their shift, so that
    // neither new redemptions nor unmounted rows make them move.
    const last = rows.length - 1;
    const atEnd = height - tops[last] < END_TOLERANCE;
    const atStart = rows[0].dataset.index === "0";
    const pinned = following && atEnd;
    const anchor = pinned ? -1 : rows.findIndex((row, i) => !hidden[i] && shifts.has(row));
    let base = 0;
    if (anchor !== -1) {
      base = shifts.get(rows[anchor]) - below[anchor];
      // Never past the ends of the list, which would change the scrollable area.
      if (atEnd) base = Math.min(base, 0);
      if (atStart) base = Math.max(base, -below[0]);
    } else {
      // The list has grown, but the site may not have scrolled to the end yet.
      const pending = Math.min(Math.max(distanceToEnd(), 0), below[newest]);
      // Messages that do not fill the chat stay at the top instead of the bottom.
      const view = Math.min(list.parentElement.clientHeight, height);
      const unfilled = atStart ? Math.max(view - (height - below[0]), 0) : 0;
      base = -pending - unfilled;
    }
    // Hidden rows at the end still have an estimated height: the site is about to
    // correct it and may scroll without changing any style, so check every frame.
    if (below[newest] > MAX_GAP * (last - newest)) recheckNextFrame();
    rows.forEach((row, i) => {
      // "translate" is separate from "transform", which belongs to the site.
      const shift = hidden[i] ? 0 : base + below[i];
      if ((shifts.get(row) ?? 0) !== shift) row.style.translate = shift ? `0 ${shift}px` : "";
      if (hidden[i]) shifts.delete(row);
      else shifts.set(row, shift);
    });
  }

  return {
    id: "kick",
    afterScan: alignRows,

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
