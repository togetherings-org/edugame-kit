/* The bold look: EduGame.look, for a game whose edugame.json chooses it ("look": {"style": "bold"}; docs/LOOK.md).
 * The build adds this to the end of edugame.js, with the look's styles, the game's colours, and its pictures in LOOK.
 * A game on the plainer style doesn't have it, and EduGame.look is undefined there, so a game that works in both asks:
 *
 *   if (EduGame.look) EduGame.look.face(document.getElementById("mascot"), "right");
 *
 *   look.badge(big)               the badge for a goal reached, as an <img> (big: with ribbons, for the results)
 *   look.mark(number, done)       a level's circle: its number, or the badge once it's done
 *   look.progress(done, total)    the game's progress pictures: one for each part, lit once it's done
 *   look.face(img, mood, still)   the mascot's face: "waiting", "right", "wrong", "shown", "almost", "won", "lost"
 *   look.answer(el, text, kind)   how the last answer went, with a tick ("right") or a cross ("wrong")
 *   look.fit(el, {height, least}) the biggest letters that fit the room
 *   look.row({row, home, on, ...}) the game's own row, in the kit's header where there's room: {place, room, fill}
 *   look.result({won, mascot, badge})  the results' mascot and badge
 *
 * Every picture is decoration (alt ""): the words beside it have to say the same.
 */
(function () {
  "use strict";
  var LOOK = "__EDUGAME_LOOK__";
  var root = document.documentElement;

  // ---- The styles: first in the head, so the game's own come after them
  // Fonts are named from this file's own address: a front page loads it from play/.
  var here = document.currentScript && document.currentScript.src ? document.currentScript.src.replace(/[^\/]*$/, "") : "";
  function url(picture) {
    return !picture ? "" : picture.charAt(0) === "<" ? "data:image/svg+xml," + encodeURIComponent(picture) : picture;
  }
  var style = document.createElement("style");
  style.id = "edugame-look";
  style.textContent = (LOOK.font ? '@font-face{font-family:"' + LOOK.font.family + '";src:url("' + here + LOOK.font.file +
    '");font-display:swap}' : "") + ':root{--eg-badge:url("' + url(LOOK.badge.small) + '")}' + LOOK.css;
  var head = document.head || root;
  head.insertBefore(style, head.firstChild);
  root.setAttribute("data-look", "bold");

  function picture(src, className) {
    var img = document.createElement("img");
    img.alt = "";
    img.className = className;
    img.src = src;
    return img;
  }

  // ---- The badge, a level's circle, and the progress pictures
  function badge(big) { return picture(url(big ? LOOK.badge.big : LOOK.badge.small), big ? "eg-badge-big" : "eg-badge"); }

  function mark(number, done) {
    if (done) return badge();
    var circle = document.createElement("span");
    circle.className = "eg-mark";
    circle.textContent = number;
    return circle;
  }

  // One picture for each part, the ones done first. More parts than the pictures suit ("most"): one picture for them all,
  // lit at the end. Screen readers don't get it: write "2 of 5 done" beside it.
  function progress(done, total) {
    var box = document.createElement("span"), one = total > LOOK.progress.most, n = one ? 1 : total;
    var lit = one ? (done >= total ? 1 : 0) : done;
    box.className = "eg-progress";
    box.setAttribute("aria-hidden", "true");
    for (var k = 0; k < n; k++) box.appendChild(picture(url(k < lit ? LOOK.progress.on : LOOK.progress.off), ""));
    return box;
  }

  // ---- The mascot. A mood without a face of its own uses the nearest one.
  var NEAREST = { won: "right", lost: "wrong", shown: "wrong", almost: "waiting", right: "waiting", wrong: "waiting" };
  var faceUrls = {};
  function faceUrl(mood) {
    var name = mood;
    while (name && !LOOK.faces[name]) name = NEAREST[name];
    if (!name) return "";
    if (!faceUrls[name]) {
      var f = LOOK.faces[name];
      faceUrls[name] = url(typeof f === "string" ? f : f.map(function (k) { return LOOK.parts[k]; }).join(""));
    }
    return faceUrls[name];
  }
  function pop(el, on) {
    el.classList.remove("eg-pop");
    void el.offsetWidth;                                 // (so it starts again)
    if (on) el.classList.add("eg-pop");
  }
  function face(img, mood, still) {
    var src = faceUrl(mood);
    if (!img) return;
    img.hidden = !src;                                   // (a game with no mascot)
    if (!src) return;
    img.alt = "";
    if (img.getAttribute("src") !== src) img.src = src;
    img.setAttribute("data-face", mood);
    pop(img, !still && mood !== "waiting");
  }

  // ---- The words in the row
  function answer(el, text, kind) {
    text = text || "";
    el.textContent = text;
    el.classList.toggle("eg-right", kind === "right");
    el.classList.toggle("eg-wrong", kind === "wrong");
    el.classList.toggle("eg-long", text.length > 60);
    if (!text || (kind !== "right" && kind !== "wrong")) return;
    var sign = document.createElement("i");
    sign.setAttribute("aria-hidden", "true");
    sign.textContent = kind === "right" ? "\u2713" : "\u2717";
    el.insertBefore(sign, el.firstChild);
  }

  // As big as the style says, or smaller until it's no taller than height (38: two lines of the row) or least (12.5) is
  // reached: then it takes more lines.
  function fit(el, opts) {
    var most = (opts && opts.height) || 38, least = (opts && opts.least) || 12.5;
    el.style.fontSize = "";
    for (var size = parseFloat(getComputedStyle(el).fontSize);
         size > least && (el.offsetHeight > most || el.scrollWidth > el.clientWidth + 1); size -= 0.5) el.style.fontSize = size + "px";
  }

  // ---- The game's row, and the room under it
  // {row}      the row's element (class eg-row), which holds the mascot and the question (.eg-ask)
  // {home}     where it is when it's not in the header (default: where it is in the page)
  // {on}       a function: is it showing? (default: always)
  // {area}     what the game is drawn in: room() measures the window under its top, and fill() makes it that tall
  // {answer, over}  how the last answer went, moved from the bubble to over (class eg-over) on small screens
  // {fit}      a function that sizes the question again (default: look.fit on .eg-question)
  // {placed}   called each time it has been placed
  // {auto}     false: the game calls place() itself when the window changes size
  // Widths are in the page's font size, so a bigger text size counts as a smaller window.
  function row(o) {
    var el = o.row, home = o.home || el.parentNode, body = document.body, ask = el.querySelector(".eg-ask");
    var bubble = el.querySelector(".eg-bubble"), inHeader = false;
    function place() {
      var header = document.querySelector(".eg-header"), on = o.on ? !!o.on() : true, cl = body.classList;
      var em = parseFloat(getComputedStyle(root).fontSize) / 16 || 1, vw = window.innerWidth / em, vh = window.innerHeight;
      inHeader = on && !!header && (vw >= 1000 || (vh <= 480 && vw >= 600));      // (a wide window, or a phone on its side)
      if (inHeader) { if (el.parentNode !== header) header.insertBefore(el, header.querySelector(".eg-buttons")); }
      else if (el.parentNode !== home) home.insertBefore(el, home.firstChild);
      cl.toggle("eg-playing", on);
      cl.toggle("eg-one-row", inHeader);
      cl.toggle("eg-small", vw < 1000);
      cl.toggle("eg-narrow", vw < 600);
      cl.toggle("eg-no-name", inHeader && vw < 1000);
      el.classList.toggle("eg-tight", vw < 600);
      if (on) {
        if (o.answer && o.over) {
          var to = vw < 1000 ? o.over : bubble;
          if (o.answer.parentNode !== to) to.appendChild(o.answer);
        }
        // Too little room still (long words, big text): the game's name gives way first, then what eg-tight hides.
        if (inHeader && ask && ask.clientWidth < 420) cl.add("eg-no-name");
        if (el.scrollWidth > el.clientWidth + 1) el.classList.add("eg-tight");
        if (o.fit) o.fit();
        else if (el.querySelector(".eg-question")) fit(el.querySelector(".eg-question"));
      }
      if (o.placed) o.placed();
    }
    function room() {
      var b = o.area.getBoundingClientRect(), edge = window.innerWidth < 600 || window.innerHeight <= 480 ? 6 : 12;
      return { w: b.width, h: Math.max(200, window.innerHeight - (b.top + (window.pageYOffset || 0)) - edge) };
    }
    if (o.auto !== false) {
      window.addEventListener("resize", place);
      document.addEventListener("edugame:textsizechange", place);
      EduGame.on("languagechange", function () { setTimeout(place, 0); });      // (after the game's own words)
    }
    return { place: place, room: room, fill: function (box) { (box || o.area).style.height = room().h + "px"; },
             inHeader: function () { return inHeader; } };
  }

  // ---- The results: won is true, false, or null (a round with no goal: the mascot is pleased, and there's no badge)
  function result(o) {
    face(o.mascot, o.won === false ? "lost" : "won", true);
    if (!o.badge) return;
    var img = o.badge.querySelector("img");
    if (!img) { img = badge(true); o.badge.insertBefore(img, o.badge.firstChild); }
    img.alt = "";
    img.src = url(LOOK.badge.big);
    o.badge.hidden = !o.won;
    pop(o.badge, !!o.won);
  }

  EduGame.look = { style: "bold", badge: badge, mark: mark, progress: progress, face: face, answer: answer, fit: fit, row: row,
                   result: result, hasMascot: !!faceUrl("waiting") };
})();
