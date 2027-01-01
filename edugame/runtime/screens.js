/* Edugame Kit: opens a game at one of its screens (docs/SCREENS.md).
 *
 * It's only ever in the copy of a game that edugame.screens makes, for the game's screens page: never in a game's zip, nor in the game
 * on its website. It loads before edugame.js, and the game's own list (tests/screens.js) just after it. This page's address says
 * what to show: #screen=solved&theme=dark&lang=fr&text=larger&words=long&small=yes
 *
 * It plays the real game from outside: it gives it a sample save, a fixed date, and the same "random" numbers every time, then
 * presses the game's own buttons and keys. Browser storage is a pretend one, kept in memory, so nobody's progress is touched. */
(function () {
  "use strict";
  var config = window.EDUGAME_CONFIG || {};
  var asked = {}, own = [], chosen = null, packageId = config.package ? config.package.id : null;
  location.hash.slice(1).split("&").forEach(function (p) {
    var at = p.indexOf("=");
    if (at > 0) try { asked[p.slice(0, at)] = decodeURIComponent(p.slice(at + 1)); } catch (e) { /* not an address of ours */ }
  });
  var root = document.documentElement;

  // Long words (pseudo-localization): every word about 40% longer, by doubling its vowels ("Plaay agaain"), to find text that won't
  // fit in a language that needs more room. {names}, tags, and lone letters stay as they are. Not the content files' words.
  function longer(text) {
    if (typeof text === "object" && text) {
      Object.keys(text).forEach(function (k) { text[k] = longer(text[k]); });
      return text;
    }
    if (typeof text !== "string" || text.length < 3) return text;
    return text.split(/(\{[^}]*\}|<[^>]*>|&\w+;)/).map(function (part, i) {
      return i % 2 ? part : part.replace(/[^\s*]{3,}/g, function (word) {
        var extra = Math.ceil(word.length * 0.4), vowels = (word.match(/[aeiouyàâäáãéèêëíîïóôöõúûùü]/gi) || []).length;
        if (!vowels) return word;
        return word.replace(/[aeiouyàâäáãéèêëíîïóôöõúûùü]/gi, function (v) {
          var add = Math.ceil(extra / vowels);
          extra -= add; vowels -= 1;
          return v + new Array(add + 1).join(v.toLowerCase());
        });
      });
    }).join("");
  }
  if (asked.words === "long") {
    var kitWords = window.EDUGAME_KIT_WORDS || {};
    Object.keys(config.strings || {}).forEach(function (code) {
      var mine = config.strings[code], kit = kitWords[code] || {};
      Object.keys(kit).forEach(function (k) { if (mine[k] === undefined) mine[k] = kit[k]; });
      Object.keys(mine).forEach(function (k) { if (k.charAt(0) !== "_") mine[k] = longer(mine[k]); });
    });
  }

  // ------------------------------------------------------------- the screens
  function button(name) { return ".eg-" + name + "-button"; }
  // Every game with the kit's header has these. A game's own screen with the same id comes in place of the kit's.
  var KIT = [
    { id: "start", name: "Start" },
    { id: "how-to-play", name: "How to play", button: button("how"), steps: [button("how")] },
    { id: "options", name: "Options", button: button("options"), steps: [button("options")] },
    { id: "about", name: "About", button: button("about"), steps: [button("about")] }
  ];
  function all() {
    var mine = own.filter(function (s) { return !s.packages || s.packages.indexOf(packageId) >= 0; });
    function without(list) {
      return list.filter(function (k) { return !own.some(function (s) { return s.id === k.id; }); });
    }
    return without(KIT.slice(0, 1)).concat(mine, without(KIT.slice(1)));
  }
  function list() {
    return all().filter(function (s) { return !s.button || document.querySelector(s.button); }).map(function (s) {
      return { id: s.id, name: s.name || s.id, fits: !!s.fits };
    });
  }
  function screen() {
    if (chosen) return chosen;
    var found = all(), want = found.filter(function (s) { return s.id === asked.screen; })[0];
    chosen = want || found[0];
    return chosen;
  }
  function context() {
    return { language: asked.lang || (config.languages || ["en"])[0], package: packageId, config: config };
  }
  function value(v) { return typeof v === "function" ? v(context()) : v; }

  // --------------------------------------------- pretend storage, date and random numbers
  // What the save helper would have kept: {"_v": 1, "_save": the game's save, "main": [the result's values, in order]}.
  function record() {
    var s = screen(), save = value(s.save), results = value(s.results) || {};
    var fields = (config.scoring && config.scoring.fields) || [], out = { _v: 1 };
    if (save !== undefined && save !== null) out._save = save;
    Object.keys(results).forEach(function (board) {
      out[board] = fields.map(function (f) { var v = results[board][f.key]; return v === undefined ? 0 : v; });
    });
    return JSON.stringify(out);
  }
  function memory(first) {
    var kept = {}, seeded = false;
    function seed() { if (!seeded) { seeded = true; first(kept); } }
    return {
      getItem: function (k) {
        seed();
        if (typeof kept[k] === "function") kept[k] = kept[k]();      // the save: made when it's first read, once the game has loaded
        return kept.hasOwnProperty(k) ? kept[k] : null;
      },
      setItem: function (k, v) { seed(); kept[k] = String(v); },
      removeItem: function (k) { seed(); delete kept[k]; },
      clear: function () { seeded = true; kept = {}; },
      key: function (i) { seed(); return Object.keys(kept)[i] || null; },
      get length() { seed(); return Object.keys(kept).length; }
    };
  }
  function replace(name, store) {
    try { Object.defineProperty(window, name, { configurable: true, get: function () { return store; } }); } catch (e) {
      /* An old browser: the copy has an id of its own, so it still can't reach the game's save. */
    }
  }
  var key = "edugame:" + config.id;
  replace("localStorage", memory(function (kept) {
    kept[key] = record;
    if (asked.lang) kept[key + ":language"] = asked.lang;
    if (asked.theme) kept[key + ":theme"] = asked.theme;
    if (asked.text) kept[key + ":text-size"] = asked.text;
  }));
  replace("sessionStorage", memory(function () { /* empty */ }));

  // The clock starts at the same moment each time, then runs as usual.
  var RealDate = window.Date, opened = RealDate.now(), startsAt = null;
  function now() {
    if (startsAt === null) startsAt = new RealDate(screen().date || "2027-01-15T10:00:00").getTime();
    return startsAt + RealDate.now() - opened;
  }
  function FixedDate() {
    if (!(this instanceof FixedDate)) return new RealDate(now()).toString();
    if (!arguments.length) return new RealDate(now());
    return new (Function.prototype.bind.apply(RealDate, [null].concat(Array.prototype.slice.call(arguments))))();
  }
  FixedDate.prototype = RealDate.prototype;
  FixedDate.now = now;
  FixedDate.parse = RealDate.parse;
  FixedDate.UTC = RealDate.UTC;
  window.Date = FixedDate;

  // The same "random" numbers each time (mulberry32). A screen's own first ones come from its `random` list.
  var turn = 0, state = 20270115;
  Math.random = function () {
    var first = screen().random || [];
    if (turn < first.length) return first[turn++];
    state = (state + 0x6D2B79F5) | 0;
    var x = Math.imul(state ^ (state >>> 15), 1 | state);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };

  // --------------------------------------------------------------- the steps
  function pause(ms) { return new Promise(function (done) { setTimeout(done, ms); }); }
  function shown(el) { return !!el && el.getClientRects().length > 0 && !el.disabled; }
  function until(test, what) {
    return new Promise(function (done, fail) {
      var end = RealDate.now() + 10000;
      (function look() {
        var found = null;
        try { found = test(); } catch (e) { return fail(e); }
        if (found) return done(found);
        if (RealDate.now() > end) return fail(new Error("waited 10 seconds for " + what));
        setTimeout(look, 30);
      })();
    });
  }
  function find(selector) {
    return until(function () { var el = document.querySelector(selector); return shown(el) ? el : null; }, selector);
  }
  var CODES = { Enter: 13, Escape: 27, Backspace: 8, Tab: 9, " ": 32, ArrowLeft: 37, ArrowUp: 38, ArrowRight: 39, ArrowDown: 40 };
  function press(name) {
    var letter = /^[a-z]$/i.test(name), digit = /^[0-9]$/.test(name);
    var code = letter ? "Key" + name.toUpperCase() : digit ? "Digit" + name : name === " " ? "Space" : name;
    var number = CODES[name] || (name.length === 1 ? name.toUpperCase().charCodeAt(0) : 0);
    ["keydown", "keyup"].forEach(function (type) {
      var e = new KeyboardEvent(type, { key: name, code: code, bubbles: true, cancelable: true });
      Object.defineProperty(e, "keyCode", { get: function () { return number; } });       // canvas games often read this one
      Object.defineProperty(e, "which", { get: function () { return number; } });
      (document.activeElement || document.body).dispatchEvent(e);
    });
    return pause(20);
  }
  function fill(selector, text) {
    return find(selector).then(function (el) {
      el.value = text;
      ["input", "change"].forEach(function (type) { el.dispatchEvent(new Event(type, { bubbles: true })); });
    });
  }
  function step(s) {
    if (typeof s === "function") return Promise.resolve(s(context()));
    if (typeof s === "string") return find(s).then(function (el) { el.click(); });
    if (s.press) return press(s.press);
    if (s.type) return s.type.split("").reduce(function (p, c) { return p.then(function () { return press(c); }); }, Promise.resolve());
    if (s.fill) return fill(s.fill[0], String(s.fill[1]));
    if (s.pause) return pause(s.pause);
    if (typeof s.wait === "function") return until(s.wait, "a step's own test");
    if (s.wait) return find(s.wait);
    return Promise.reject(new Error("a step the kit doesn't know: " + JSON.stringify(s)));
  }

  // ----------------------------------------------------------- small buttons
  // A box around anything to press that's under 44 pixels a side (WCAG 2.5.5), dashed under 24 (2.5.8). Links in a line of text don't count.
  var PRESSED = "button,a[href],input:not([type=hidden]),select,textarea,summary,[role=button],[role=link],[role=checkbox],[role=radio]";
  function small() {
    var layer = document.createElement("div"), last = "";
    layer.id = "edugame-screens-small";
    layer.setAttribute("aria-hidden", "true");
    layer.style.cssText = "position:fixed;left:0;top:0;width:0;height:0;z-index:2147483647;pointer-events:none";
    document.body.appendChild(layer);
    setInterval(function () {
      var found = [];
      Array.prototype.forEach.call(document.querySelectorAll(PRESSED), function (el) {
        var label = el.tagName === "INPUT" && el.closest && el.closest("label"), r = (label || el).getBoundingClientRect();
        if (!r.width || !r.height || getComputedStyle(el).visibility === "hidden") return;
        if (el.tagName === "A" && getComputedStyle(el).display === "inline") return;
        if (r.bottom < 0 || r.right < 0 || r.top > innerHeight || r.left > innerWidth) return;
        var side = Math.round(Math.min(r.width, r.height));
        if (side < 44) found.push([Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height), side]);
      });
      if (JSON.stringify(found) === last) return;
      last = JSON.stringify(found);
      layer.innerHTML = "";
      found.forEach(function (f) {
        var b = document.createElement("div");
        b.style.cssText = "position:absolute;box-sizing:border-box;left:" + (f[0] - 3) + "px;top:" + (f[1] - 3) + "px;width:" + (f[2] + 6) +
          "px;height:" + (f[3] + 6) + "px;border:3px " + (f[4] < 24 ? "dashed" : "solid") + " #e5007d;box-shadow:0 0 0 1px #fff";
        layer.appendChild(b);
      });
      tell({ small: found.length, tiny: found.filter(function (f) { return f[4] < 24; }).length });
    }, 300);
  }

  // ------------------------------------------------------------------ going
  function tell(what) {
    what.edugameScreens = true;
    if (window.parent !== window) window.parent.postMessage(what, "*");
  }
  function failed(e) {
    var why = (e && e.message) || String(e);
    root.setAttribute("data-screen-error", why);
    tell({ error: why, screens: list() });
  }
  window.addEventListener("error", function (e) { if (e.message) tell({ problem: e.message }); });
  window.addEventListener("unhandledrejection", function (e) { tell({ problem: String((e.reason && e.reason.message) || e.reason) }); });
  document.addEventListener("DOMContentLoaded", function () {
    var s;
    if (asked.small) small();
    try { s = screen(); if (s.setup) s.setup(context()); } catch (e) { return failed(e); }
    window.EduGame.ready().then(function () {
      if (asked.screen && asked.screen !== s.id) throw new Error("there's no screen called " + asked.screen);
      return (value(s.steps) || []).reduce(function (p, one) { return p.then(function () { return step(one); }); }, pause(50));
    }).then(function () {
      return document.fonts && document.fonts.ready;
    }).then(function () { return pause(50); }).then(function () {
      root.setAttribute("data-screen", s.id);          // edugame screens --check waits for this
      tell({ shown: s.id, screens: list() });
    }).catch(failed);
  });

  window.EduGameScreens = {
    /** add(id, {name, save, results, steps, setup, date, random, fits, packages}): one of the game's screens. */
    add: function (id, options) {
      var s = { id: id };
      Object.keys(options || {}).forEach(function (k) { s[k] = options[k]; });
      own = own.filter(function (o) { return o.id !== id; }).concat([s]);
    },
    list: list
  };
})();
