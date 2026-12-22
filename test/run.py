"""Injects redemption rows into the real chats and checks what the extension hides.

The HTML mirrors the structure used by each site (and by 7TV/FFZ on Twitch).
"""
import concurrent.futures, json, os, sys, tempfile, time, zipfile
from selenium import webdriver
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UUID = "11111111-2222-4333-8444-555555555555"

def notice(header, body=""):
    return (f'<div class="wrapper" style="display: flex; margin: 4px 0"><div style="border-color: red" class="rail"></div><div data-test-selector="user-notice-line"><div>'
            f'<div class="channel-points-reward-line">{header}<div class="channel-points-reward-line__icon"></div>500</div></div>{body}</div></div>')

def line(user):
    return f'<div class="chat-line__message" data-a-user="{user}"><span class="chat-author__display-name">{user}</span>: hi</div>'

def card(user, tag="p", cls="line-clamp-2 break-all"):
    return (f'<div class="px-px"><div class="flex border-l-4 p-4" style="border-color:red"><svg></svg><div><div>'
            f'<button class="inline font-bold">{user}</button><{tag} class="{cls}">redeemed <span>Water</span></{tag}></div></div></div></div>')

# name: (html, observed selector, is a redemption, is mine)
TWITCH = {
    "native without text": (notice("Other redeemed Water"), "[data-test-selector]", True, False),
    "native without text, mine": (notice("MySelf redeemed Water"), "[data-test-selector]", True, True),
    "native with text": (notice("Redeemed: Water", line("other")), "[data-test-selector]", True, False),
    "native with text, mine": (notice("Redeemed: Water", line("myself")), "[data-test-selector]", True, True),
    "colored rail": (notice("Other redeemed Water"), ".rail", True, False),
    "wrapper margin": (notice("Other redeemed Water"), ".wrapper", True, False),
    "wrapper margin, mine": (notice("MySelf redeemed Water"), ".wrapper", True, True),
    "prefix of my name": (notice("MySelf2 redeemed Water"), "[data-test-selector]", True, False),
    "7TV": ('<div class="seventv-message"><span class="seventv-reward-message-container"><span class="reward-username">Other</span></span></div>', ".seventv-message", True, False),
    "7TV, mine": ('<div class="seventv-message"><span class="seventv-reward-message-container"><span class="reward-username"> MySelf </span></span></div>', ".seventv-message", True, True),
    "FFZ": ('<div class="ffz--points-line"><span class="chatter-name">Other</span></div>', ".ffz--points-line", True, False),
    "FFZ, mine": ('<div class="ffz--points-line"><span class="chatter-name">MySelf</span></div>', ".ffz--points-line", True, True),
    "regular message": (line("other"), ".chat-line__message", False, False),
    "subscription notice": ('<div data-test-selector="user-notice-line">Other subscribed</div>', "[data-test-selector]", False, False),
    "watch streak": (notice("Other Watch Streak"), "[data-test-selector]", False, False),
}
KICK = {
    "redemption": (card("Other"), ".border-l-4", True, False),
    "redemption, mine": (card("MySelf"), ".border-l-4", True, True),
    "other card": (card("Other", "div", ""), ".border-l-4", False, False),
    "regular message": ('<div class="msg"><button title="Other">Other</button><span>hi</span></div>', ".msg", False, False),
}
SITES = {
    "twitch": ("https://www.twitch.tv/popout/twitch/chat", '[role="log"]', TWITCH),
    "kick": ("https://kick.com/popout/gaules/chat", "#chatroom-messages", KICK),
}

FAKE_LOGIN = {
    "twitch": """
        document.cookie = "login=MySelf; path=/";
        const users = SilentRewards.twitch.detectUsers();
        document.cookie = "login=; path=/; max-age=0";
        return users;""",
    # Same format Next.js uses to embed the session in the page.
    "kick": r"""
        const script = document.createElement("script");
        script.type = "text/plain";
        script.textContent = String.raw`{\"session\":{\"status\":\"authenticated\",\"user\":{\"id\":1,\"username\":\"MySelf\"}}}`;
        document.body.append(script);
        const users = SilentRewards.kick.detectUsers();
        script.remove();
        return users;""",
}

# Imitates Kick's virtualized list: 30px rows, 2px gap, rows 4 to 8 and 10 hidden.
# Returns the space between visible neighbors in each stage.
KICK_GAPS = """
    const list = document.createElement("div");
    list.style.position = "relative";
    document.body.innerHTML = '<div id="chatroom-messages" style="height:150px;overflow:auto"></div>';
    const box = document.body.firstChild;
    box.append(list);
    const scrollTo = (value) => { box.scrollTop = value; box.dispatchEvent(new Event("scroll")); };
    const hidden = new Set([4, 5, 6, 7, 8, 10]);
    let top = 0;
    const rows = Array.from({ length: 14 }, (_, i) => {
      const row = document.createElement("div");
      row.dataset.index = i;
      row.style.cssText = `position:absolute;top:0;transform:translateY(${top}px)`;
      const height = hidden.has(i) ? 0 : 30;
      row.innerHTML = `<div style="height:${height}px"${hidden.has(i) ? ' data-silent-rewards="hidden"' : ""}></div>`;
      top += height + 2;
      return row;
    });
    list.style.height = `${top - 2}px`;
    list.append(...rows);
    const y = (i) => rows[i].getBoundingClientRect().top;
    const gaps = () => {
      const shown = rows.filter((r) => r.isConnected && r.offsetHeight).map((r) => r.getBoundingClientRect());
      return [...new Set(shown.slice(1).map((r, i) => r.top - shown[i].bottom))];
    };
    const result = {};
    scrollTo(1e6);
    const lastBefore = y(13);
    SilentRewards.kick.afterScan();
    result.closed = gaps();
    result.newestStays = y(13) === lastBefore;
    // A new redemption first gets an estimated height, which is later corrected.
    const added = rows[0].cloneNode(true);
    added.dataset.index = 14;
    added.style.cssText = `position:absolute;top:0;transform:translateY(${top}px)`;
    added.innerHTML = '<div style="height:0" data-silent-rewards="hidden"></div>';
    const arrive = (follow) => {
      const seen = [y(13)];
      list.append(added);
      for (const estimate of [75, 0]) {
        list.style.height = `${top + estimate}px`;
        SilentRewards.kick.afterScan();
        seen.push(y(13)); // the site may paint before scrolling
        if (follow) scrollTo(1e6);
        seen.push(y(13));
      }
      added.remove();
      list.style.height = `${top - 2}px`;
      SilentRewards.kick.afterScan();
      return seen.every((value) => value === seen[0]);
    };
    result.noBounce = arrive(true);
    // Messages that do not fill the chat stay at the top.
    box.style.height = "2000px";
    scrollTo(0);
    result.noBounceShort = arrive(true) && y(0) === box.getBoundingClientRect().top && gaps().join() === "2";
    box.style.height = "150px";
    scrollTo(1e6);
    scrollTo(50);
    result.noBounceReading = arrive(false);
    // Scrolling away while the height is still an estimate must not leave
    // messages pushed past the end of the list.
    scrollTo(1e6);
    list.append(added);
    list.style.height = `${top + 75}px`;
    SilentRewards.kick.afterScan();
    scrollTo(1e6);
    scrollTo(50);
    list.style.height = `${top}px`;
    SilentRewards.kick.afterScan();
    result.noOverflow = rows[13].getBoundingClientRect().bottom <= list.getBoundingClientRect().bottom
      && box.scrollHeight === list.offsetHeight;
    added.remove();
    list.style.height = `${top - 2}px`;
    scrollTo(1e6);
    scrollTo(50);
    SilentRewards.kick.afterScan();
    // Scrolling up unmounts the rows at the end; the others must not move.
    const before = y(2);
    rows.slice(6).forEach((r) => r.remove());
    list.style.height = "2000px";
    SilentRewards.kick.afterScan();
    result.noJump = y(2) === before;
    // Without hidden rows (debug mode, for example), nothing stays shifted.
    list.style.height = `${top - 2}px`;
    list.append(...rows.slice(6));
    scrollTo(1e6);
    list.querySelectorAll("[data-silent-rewards]").forEach((e) => e.removeAttribute("data-silent-rewards"));
    SilentRewards.kick.afterScan();
    result.restored = rows.every((r) => !r.style.translate);
    return result;"""

def messages(locale):
    with open(os.path.join(ROOT, "_locales", locale, "messages.json")) as f:
        return {k: v["message"] for k, v in json.load(f).items()}

def package(locale):
    """Builds the package with a single locale, to force Firefox to use it."""
    path = os.path.join(tempfile.mkdtemp(), "silent-rewards.xpi")
    with zipfile.ZipFile(path, "w") as z:
        manifest = json.load(open(os.path.join(ROOT, "manifest.json")))
        manifest["default_locale"] = locale
        z.writestr("manifest.json", json.dumps(manifest))
        z.write(os.path.join(ROOT, "_locales", locale, "messages.json"), f"_locales/{locale}/messages.json")
        for folder in ("src", "icons"):
            for base, _, files in os.walk(os.path.join(ROOT, folder)):
                for f in files:
                    full = os.path.join(base, f)
                    z.write(full, os.path.relpath(full, ROOT))
    return path

def wait(driver, script, *args, timeout=15):
    end = time.time() + timeout
    while time.time() < end:
        value = driver.execute_script(script, *args)
        if value:
            return value
        time.sleep(0.2)
    raise TimeoutError(script)

def run(site, locale):
    xpi, texts = package(locale), messages(locale)
    url, container, cases = SITES[site]
    failures = []
    opts = Options()
    opts.add_argument("-headless")
    opts.page_load_strategy = "eager"
    opts.set_preference("extensions.webextensions.uuids", f'{{"silent-rewards@barboza.dev":"{UUID}"}}')
    if os.path.exists("/Applications/Firefox.app"):
        opts.binary_location = "/Applications/Firefox.app/Contents/MacOS/firefox"
    # System access is required to open the options page.
    d = webdriver.Firefox(options=opts, service=Service(service_args=["--allow-system-access"]))
    try:
        d.set_page_load_timeout(20)
        d.install_addon(xpi, temporary=True)
        d.get(url)
        wait(d, "return document.querySelector(arguments[0])", container)
        # Login detection, in isolation: a fake session would make Twitch redirect.
        source = "".join(open(os.path.join(ROOT, "src", f)).read() + "\n" for f in ("settings.js", f"content/{site}.js"))
        users = d.execute_script(source + FAKE_LOGIN[site])
        ok = users == ["MySelf"]
        print(f"{'ok  ' if ok else 'FAIL'} {site} | login detection: {users}")
        if not ok:
            failures.append("login detection")
        if site == "kick":
            d.get("data:text/html,<!DOCTYPE html><body></body>")
            result = d.execute_script(source + KICK_GAPS)
            ok = result == {"closed": [2], "newestStays": True, "noBounce": True, "noOverflow": True, "noBounceShort": True, "noBounceReading": True, "noJump": True, "restored": True}
            print(f"{'ok  ' if ok else 'FAIL'} kick | row positions: {result}")
            if not ok:
                failures.append("row positions")
            d.get(url)
            wait(d, "return document.querySelector(arguments[0])", container)
        chat = d.current_window_handle
        # WebDriver cannot navigate to moz-extension://, so Firefox itself opens the tab.
        with d.context(d.CONTEXT_CHROME):
            d.execute_script("gBrowser.selectedTab = gBrowser.addTrustedTab(arguments[0])",
                             f"moz-extension://{UUID}/src/options/options.html")
        end = time.time() + 10
        while len(d.window_handles) < 2 and time.time() < end:
            time.sleep(0.2)
        options = next(h for h in d.window_handles if h != chat)

        def configure(show_own, user=None, debug=False):
            d.switch_to.window(options)
            wait(d, "return document.querySelector('input[name=showOwn]:checked')")
            if user is not None:
                d.execute_script("const i=document.getElementById(arguments[0]);i.value=arguments[1];"
                                 "i.dispatchEvent(new Event('change'))", f"{site}User", user)
            d.execute_script("document.querySelector(`input[name=showOwn][value=${arguments[0]}]`).click()", show_own)
            d.execute_script("const i=document.getElementById('debug');if(i.checked!==arguments[0])i.click()", debug)
            time.sleep(0.4)
            d.switch_to.window(chat)

        def check(show_own, debug=False):
            for name, (html, selector, reward, own) in cases.items():
                state = d.execute_script("""
                    const row = document.createElement('div');
                    row.innerHTML = arguments[1];
                    const isHidden = (el) => getComputedStyle(el).display === 'none';
                    document.querySelector(arguments[0]).append(row);
                    return new Promise(done => setTimeout(() => {
                      const el = row.querySelector(arguments[2]);
                      const notice = getComputedStyle(el, '::after').content.toLowerCase().includes(arguments[3].toLowerCase());
                      const emptied = [...el.children].every(isHidden) && getComputedStyle(el).fontSize === '0px';
                      done(isHidden(el) ? 'hidden' : notice && emptied ? 'notice' : notice ? 'notice with visible redemption' : 'visible');
                      row.remove();
                    }, 50));""", container, html, selector, texts["notice"].replace("$1", "MySelf2" if "prefix" in name else "MySelf" if own else "Other"))
                if site == "kick" and name == "redemption":
                    # Kick measures the row right after adding it, before the script runs.
                    first, final = d.execute_script("""
                        const row = document.createElement('div');
                        row.innerHTML = arguments[1];
                        document.querySelector(arguments[0]).append(row);
                        const first = row.offsetHeight;
                        return new Promise(done => setTimeout(() => { done([first, row.offsetHeight]); row.remove(); }, 50));""",
                        container, html)
                    ok = first == final and (first > 0) == debug
                    print(f"{'ok  ' if ok else 'FAIL'} kick |{' debug' if debug else ''} height when added: {first}, later: {final}")
                    if not ok:
                        failures.append("height when added")
                silenced = reward and not (own and show_own == "true")
                # The colored rail is fully hidden in debug mode too.
                # The wrapper must stay in debug mode, since it holds the notice.
                expected = ("visible" if not silenced or (debug and selector == ".wrapper")
                            else "notice" if debug and selector != ".rail" else "hidden")
                ok = state == expected
                print(f"{'ok  ' if ok else 'FAIL'} {site} | own={'show' if show_own == 'true' else 'hide'}{' debug' if debug else ''} | {name}: {state}")
                if not ok:
                    failures.append(name)

        d.switch_to.window(options)
        default = wait(d, "return document.querySelector('input[name=showOwn]:checked')?.value")
        ok = default == "false"
        print(f"{'ok  ' if ok else 'FAIL'} {site} | own redemptions shown by default: {default}")
        if not ok:
            failures.append("default option")
        configure("true", "@MySelf")
        d.switch_to.window(options)
        shown = d.execute_script("return Object.fromEntries([...document.querySelectorAll('[data-i18n]')].map(e=>[e.dataset.i18n,e.textContent]))")
        ok = len(shown) >= 11 and all(texts[k] == v for k, v in shown.items())
        print(f"{'ok  ' if ok else 'FAIL'} {site} | options in {locale}: {len(shown)} strings")
        if not ok:
            failures.append("translated options")
        d.switch_to.window(chat)
        wait(d, "return document.querySelector(arguments[0])", container)
        check("true")
        configure("false")
        check("false")
        configure("true", debug=True)
        check("true", debug=True)
        configure("true", debug=False)
        check("true")
        if os.environ.get("SHOTS"):
            configure("true", debug=True)
            d.execute_script("for (const h of arguments[1]) {const r=document.createElement('div');r.innerHTML=h;"
                             "document.querySelector(arguments[0]).append(r);r.scrollIntoView()}",
                             container, [c[0] for c in list(cases.values())[:2]])
            time.sleep(0.5)
            d.save_screenshot(os.path.join(os.environ["SHOTS"], f"{site}.png"))
            d.switch_to.window(options)
            d.save_screenshot(os.path.join(os.environ["SHOTS"], f"{site}-options.png"))
    finally:
        d.quit()
    return failures

if __name__ == "__main__":
    # All locales must have the same keys and the same parameters.
    locales = sorted(os.listdir(os.path.join(ROOT, "_locales")))
    base = {k: v.count("$1") for k, v in messages("en").items()}
    for loc in locales:
        assert {k: v.count("$1") for k, v in messages(loc).items()} == base, loc
    print("ok   locales:", ", ".join(locales))
    with concurrent.futures.ThreadPoolExecutor() as pool:
        results = list(pool.map(lambda job: run(*job), [("twitch", "pt_BR"), ("kick", "ja")]))
    sys.exit(1 if any(results) else 0)
