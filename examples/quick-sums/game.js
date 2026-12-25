/* Quick Sums: three levels of sums, ten in a round, eight right to pass. The kit's example of a game that works in both
   of its styles (docs/LOOK.md): with "look": {"style": "bold"} in edugame.json there's an EduGame.look, which draws the
   badge, the eggs that hatch, and the chick, and puts the game's row in the header; with "plain", or no "look", there
   isn't, and the page is what style.css makes of it. The rules, the words, and the scores are the same. */
(function () {
  "use strict";
  // A level's id is its scoreboard: never change one once learners have played.
  var LEVELS = [
    { id: "to-10", name: "level.to_10", most: 10 },
    { id: "to-20", name: "level.to_20", most: 20 },
    { id: "to-100", name: "level.to_100", most: 100 }
  ];
  var SUMS = 10, PASS = 8, KNOWN = 9;
  var t = EduGame.t, look = EduGame.look;      // look: only in the bold style
  var $ = function (id) { return document.getElementById(id); };

  var results = {};          // board -> the learner's kept result: {right, time, plays}
  var level = null, n = 0, right = 0, sum = null, said = null, last = null, row = null;

  EduGame.addHelpOption();   // Options: Help - Until I know it / Always / Never

  function screen(name) {
    ["levels", "play", "done"].forEach(function (id) { $(id).hidden = id !== name; });
    if (row) row.place();    // the row comes to the header, or leaves it
  }
  function passed(id) { return !!(results[id] && results[id].right >= PASS); }
  function following(lv) { return LEVELS[LEVELS.indexOf(lv) + 1] || null; }
  function clock(seconds) {
    var s = Math.round(seconds || 0);
    return Math.floor(s / 60) + ":" + (s % 60 < 10 ? "0" : "") + (s % 60);
  }
  function make(tag, className, text) {
    var e = document.createElement(tag);
    e.className = className;
    if (text) e.textContent = text;
    return e;
  }

  // The bold look's row: in the header where there's room. The board fills the window under it.
  if (look) {
    row = look.row({ row: $("row"), home: $("bar"), area: $("board"), answer: $("feedback"), over: $("over"),
      on: function () { return !$("play").hidden; },
      placed: function () { if (!$("play").hidden) row.fill(); } });
  }
  function face(mood) { if (look) look.face($("mascot"), mood); }

  // ---- The levels
  function showLevels(focusId) {
    var list = $("level-list"), next = null, done = 0;
    LEVELS.forEach(function (lv) {
      if (passed(lv.id)) done += 1;
      else if (!next) next = lv.id;
    });
    $("done-count").textContent = t("done_count", { n: done, total: LEVELS.length });
    if (look) $("done-count").insertBefore(look.progress(done, LEVELS.length), $("done-count").firstChild);
    list.textContent = "";
    LEVELS.forEach(function (lv, i) {
      var r = results[lv.id], ok = passed(lv.id), isNext = lv.id === next;
      var b = make("button", "level eg-button" + (ok ? " passed eg-done" : "") + (isNext ? " next eg-next" : ""));
      b.type = "button";
      b.setAttribute("data-level", lv.id);
      b.setAttribute("data-number", String(i + 1));
      var words = make("span", "words");
      words.appendChild(make("span", "name", t(lv.name)));
      if (ok || isNext) words.appendChild(make("span", "tag eg-tag", t(ok ? "passed_badge" : "next_badge")));
      words.appendChild(make("span", "status eg-quiet",
        r ? t("best", { right: r.right, total: SUMS, time: clock(r.time) }) : t("not_played")));
      b.appendChild(look ? look.mark(i + 1, ok) : make("span", "num", ok ? "\u2713" : String(i + 1)));
      b.appendChild(words);
      b.addEventListener("click", function () { startLevel(lv); });
      var li = document.createElement("li");
      li.appendChild(b);
      list.appendChild(li);
    });
    screen("levels");
    var f = focusId && list.querySelector('[data-level="' + focusId + '"]');
    if (f) f.focus();
  }
  EduGame.arrowNav($("level-list"), "button.level", { numbers: true });

  // ---- A round
  function startLevel(lv) {
    level = lv; n = 0; right = 0; said = null;
    EduGame.start({ board: lv.id }).then(function () { next(); screen("play"); $("answer").focus(); });
  }

  function next() {
    n += 1;
    var a = 1 + Math.floor(Math.random() * (level.most / 2)), b = 1 + Math.floor(Math.random() * (level.most - a));
    sum = { a: a, b: b, answer: a + b };
    showSum();
    $("answer").value = "";
    if (said) EduGame.say($("feedback").textContent);
    EduGame.prompt($("question"), { controls: $("answer") });
  }

  function showSum() {
    $("progress").textContent = t("progress", { n: n, total: SUMS });
    $("question").textContent = t("question", { a: sum.a, b: sum.b });
    $("sum").textContent = sum.a + " + " + sum.b + " =";
    $("hint").textContent = EduGame.helpOn(results[level.id] && results[level.id].right >= KNOWN)
      ? t("hint", { big: Math.max(sum.a, sum.b), small: Math.min(sum.a, sum.b) }) : "";
    // How the last answer went: a tick or a cross, so the colour never says it alone
    var words = !said ? "" : said.ok ? t("right") : t("wrong", { answer: said.answer });
    if (look) look.answer($("feedback"), words, said ? (said.ok ? "right" : "wrong") : "");
    else {
      $("feedback").textContent = words && (said.ok ? "\u2713 " : "\u2717 ") + words;
      $("feedback").className = "eg-answer " + (said && said.ok ? "good" : "bad");
    }
    face(!said ? "waiting" : said.ok ? "right" : "wrong");
    if (row && !$("play").hidden) row.place();       // (the question's letters fit the room again)
  }

  $("form").addEventListener("submit", function (e) {
    e.preventDefault();
    said = { ok: Number($("answer").value) === sum.answer, answer: sum.answer };
    if (said.ok) right += 1;
    if (n < SUMS) { next(); $("answer").focus(); return; }
    var id = level.id, hadOne = !!results[id], pass = right >= PASS;
    // passed: false keeps a round below the pass mark off the scoreboard, and the platform's status as it was.
    EduGame.finish({ right: right }, { passed: pass }).then(function (r) {
      if (r && r.kept) results[id] = r.kept;
      last = { right: right, seconds: r ? r.seconds : 0, passed: pass, newBest: hadOne && !!(r && r.newBest) };
      showDone();
      screen("done");
      EduGame.say($("pass-text").textContent + " " + t("result", { right: last.right, total: SUMS, time: clock(last.seconds) }));
      $(pass && following(level) ? "next-level" : "again").focus();
    });
  });

  // ---- The result
  function showDone() {
    if (!last) return;
    var more = last.passed && !!following(level);
    $("pass-text").textContent = last.passed ? t("passed") : t("not_passed", { pass: PASS });
    $("done-right").textContent = t("out_of", { right: last.right, total: SUMS });
    $("done-time").textContent = clock(last.seconds);
    $("new-best").hidden = !last.newBest;           // only when it beat an earlier result
    $("next-level").hidden = !more;
    $("again").classList.toggle("eg-next", !more);  // one gold button: the thing to do next
    if (look) look.result({ won: last.passed, mascot: $("done-mascot"), badge: $("done-badge") });
  }

  $("next-level").addEventListener("click", function () { startLevel(following(level)); });
  $("again").addEventListener("click", function () { startLevel(level); });
  $("to-levels").addEventListener("click", function () { showLevels(level.id); });
  function leave() { EduGame.abandon(); showLevels(level.id); }
  $("quit").addEventListener("click", leave);
  EduGame.addKeys({ id: "round", title: "keys.round", when: function () { return !$("play").hidden; }, keys: [
    { keys: ["Enter"], does: "keys.answer" },
    { keys: ["Escape"], does: "keys.levels", run: leave }] });
  EduGame.addKeys({ id: "levels", title: "keys.levels_page", when: function () { return !$("levels").hidden; }, keys: [
    { keys: ["1", "2", "3"], label: function () { return "1\u20133"; }, does: "keys.open_level" }] });

  EduGame.ready().then(function (info) {
    results = info.results || {};
    showLevels();
  });
  // The learner chose another language in Options: redo the words made here.
  EduGame.on("languagechange", function () {
    if (!$("levels").hidden) showLevels();
    else if (!$("done").hidden) showDone();
    else showSum();
  });
})();
