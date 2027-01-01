# The save helper: `edugame.js`

Every game loads `edugame.js`, and uses the same few calls wherever it runs. The helper finds out
where it is and saves the best way there.

## Calls

```js
EduGame.ready().then(function (info) {
  // info.save       what you saved last time, or null
  // info.results    Scored Games: the learner's kept result on each level, {main: {score: 7, time: 41.5, plays: 3}}
  // info.best       the first ranked score of "main" (games without levels), or null
  // info.bestSeconds, info.plays
  // info.settings   the settings (from Edugame Hub, or the defaults in edugame.json)
  // info.language   the language chosen, like "fr"; info.languages: [{code, name, dir}]
  // info.theme      "light", "dark" or "auto"
  // info.platform   "edugame-hub", "scorm", "sugarizer" or "local"
  // info.canExit    true if the platform has a page to go back to (show a "back" button)
  // info.rules, info.challenge   Edugame Hub only: the coach's rules and challenge, or null
});

EduGame.save({ level: 3, stars: [1, 1, 0] });  // a Promise; call it after each step
EduGame.complete();                            // the learner has finished the activity
EduGame.on("leave", function () {              // the page is closing: the last save goes here
  EduGame.save(currentProgress());
});

// Scored Games (see SCORING.md)
EduGame.start();                       // a round begins: the helper starts timing it
EduGame.start({ board: "en-02" });     // ... on a level
EduGame.finish(12).then(function (r) { // the round's score
  // r.score, r.values, r.seconds, r.kept (the learner's result now), r.best, r.newBest
  // r.platform: on the Edugame Hub games page, the plugin's result ({attempt, standing}), else null
});
EduGame.finish({ acc: 97, wpm: 41 });           // several scores
EduGame.finish({ acc: 72, wpm: 9 }, { passed: false });  // played, but not a result
EduGame.finish({ acc: 97, wpm: 41 }, { complete: false }); // a result, but there's more to do: call complete() later

EduGame.abandon();              // the round ends without a result
EduGame.exit();                 // go back, where info.canExit

// Words and languages (see LANGUAGES.md)
EduGame.t("found", { n: 3 });   // the word "found" in the current language, with {n} filled in
EduGame.lines("help");          // a list of paragraphs
EduGame.number(1234.5, 1);      // written the way the language writes numbers
EduGame.translatePage();        // fill in data-t elements again (done for you when the language changes)
EduGame.language();             // "fr"
EduGame.setLanguage("en");      // change it, and remember the learner's choice
EduGame.on("languagechange", function (e) { /* make your own text again */ });

// Options (see LANGUAGES.md): the panel the header's Options button opens
EduGame.addOption({ key: "speed", label: "option_speed", choices: [{ value: "normal", label: "speed_normal" }] });
EduGame.option("speed");
EduGame.addHelpOption();                       // "Help: Until I know it / Always / Never", kept with the learner
EduGame.helpOn(best >= 9);                     // show hints? true until known (with "Until I know it")
EduGame.on("optionchange", function (e) {});   // e.key, e.value
EduGame.theme(); EduGame.setTheme("dark");     // <html data-theme="light|dark">
EduGame.openOptions();

// Content (see LANGUAGES.md)
EduGame.load("words/fr.json");                   // Promise of the data, or null
EduGame.loadLanguage("maps/us/lang");            // the current language's words over the default's
EduGame.loadLanguage("lessons/01", { merge: false });  // the nearest language's edition
EduGame.config.package;                          // {id, title, config} in a package's build

// A site with a menu (see platforms/GITHUB_PAGES.md): null in a zip
EduGame.site();                 // {language, package, home, next, links, languages: [...], packages: [...]}
EduGame.goTo(EduGame.site().next);   // another page of the site (also in its one-page standalone copy)
// <section data-eg="get"></section> on a site's page: the helper fills in "Download {game}"
// <footer data-eg="footer"></footer>: the kit's footer, where the website adds the page's views

// Accessibility (see ACCESSIBILITY.md)
EduGame.say("Right.");                           // screen readers read it out ({urgent: true} interrupts)
EduGame.prompt(questionEl, { controls: board, urgent: true });   // a new question: read first, tied to the board
if (EduGame.panelOpen(e)) return;                // a panel (Options, How to play, About, a dialog) has this key or click
var help = EduGame.dialog(panel, { close: closeButton });   // help.open(): holds the keyboard; Escape closes
EduGame.arrowNav(levelList, "button");           // arrow keys between buttons; Home, End; {numbers: true}: 1-9, 0 (10)
EduGame.addKeys({ id: "board", title: "keys.on_board", hint: "keys.hint", keys: [
  { keys: [".", ">"], label: "keys.k_skip", does: "keys.t_skip", run: skip }, { help: true }] });
                                                 // in How to play (? in the header, and the ? and / keys)
EduGame.addHowToPlay(function (box) { box.appendChild(examples()); });   // examples under the rules
EduGame.openHowToPlay();                         // open How to play from your own button (openKeys() too)
EduGame.setBack({ label: "back_to_games", run: showHome });   // a Back button in the header; setBack(null) hides it
EduGame.keyConflicts();                          // [{key: "1", parts: ["eg-menu", "levels"]}]: keys in two places

// The bold look (see LOOK.md): undefined on the plainer style
if (EduGame.look) EduGame.look.face(mascot, "right");

// Only do something on the Edugame Hub games page (safe to call anywhere):
EduGame.move("guess", { value: 42 });   // coaches see every move
EduGame.scoreboard({ board: "en-02" }); // Promise of {rows: [...], board, boards}, or null elsewhere
EduGame.on("timeup", function () {});   // the coach's time limit ran out
```

In HTML, `data-t="key"` fills an element's text, and `data-t-attr="aria-label:key"` fills an
attribute. See [LANGUAGES.md](LANGUAGES.md).

`EduGame.scoreboard({board})` answers with **another board's scoreboard when the board asked
for has nobody on it yet** (Edugame Hub shows the first board with results). Check `board` in
the answer before showing its rows:

```js
EduGame.scoreboard({ board: "fr" }).then(function (data) {
  var rows = data && (!data.board || data.board === "fr") ? data.rows : [];
});
```

## Where it saves

The helper checks, in this order:

| Where | How it knows | Saves | Scores |
|---|---|---|---|
| **Edugame Hub games page** | the game is served from the plugin's `play/` address | `EdugameHub.setState` (up to 64 KB), in the learner's account | the plugin's attempts: scoreboards, challenges, every move for coaches |
| **SCORM 1.2**: Kolibri Learn, Moodle, other learning systems | a SCORM `API` object in this page or a parent page (inside a frame, it waits up to 1.5 seconds for it, and keeps looking for 10: if it turns up later, the learner's own play since the page opened moves there, never what other learners left in the browser) | `cmi.suspend_data` (up to 4,096 characters) | kept in `cmi.suspend_data`; outside Kolibri, a 0-100 grade in `cmi.core.score.raw` |
| **Sugarizer** with sugar-web | built with `--sugar-lib` | the Journal entry of this activity | kept with the save |
| **Anywhere else**: RACHEL, Kiwix, a website | nothing above | the browser's `localStorage`, under `edugame:<id>` | kept with the save |

If a platform's connection fails to open, the helper saves in the browser instead, so the game
still works.

## What it saves

Outside Edugame Hub, the helper keeps one JSON object:

```json
{ "_v": 1, "_save": { "level": 3 }, "main": [12, 41.5, 4] }
```

- `_save` is what the game passed to `EduGame.save()`.
- Every other key (Scored Games) is a level, or `main` for a game without levels, holding the
  learner's kept result: one value for each of `scoring.fields`, in that order. For one score
  that's `[score, seconds, times played]`.

Edugame Hub reads these to show **scoreboards for Scored Games in Kolibri channels**, and
skips keys that start with `_`. In SCORM systems, the helper also sets `cmi.core.lesson_status` to
`incomplete` when the game opens and `passed` after `complete()` or a passed round (unless the round was finished with
`complete: false`; never `completed`, which Kolibri before 0.20 ignores), and `cmi.core.exit` to `suspend`, so systems keep the save for
next time (without it, Moodle and others may start a fresh attempt). **It never sends Kolibri a score**: Kolibri reads a SCORM score
as how much of a resource is done. Other learning systems get a grade when `scoring.grade` says
how (see [SCORING.md](SCORING.md)).

## Games that never finish

A daily puzzle, a sudoku with no last puzzle, or a farm that goes on for ever has no moment when it's done. Say so in `edugame.json`:

```json
"completes": false
```

A package can have its own (`"completes": false` in its entry in `packages`, or `true` in a game that says `false`), so a
game can have lessons that finish and an endless practice mode that doesn't.

- **In Kolibri,** the resource stays at nothing done, with no progress bar and no "Completed". The helper sets the status to
  `not attempted`, which Kolibri counts as 0. (With `incomplete`, Kolibri shows it half done for ever. With no status at
  all, Kolibri counts the time instead, and shows it as done after 5 minutes.) Someone who already had progress keeps it.
- **In Kolibri Studio,** choose **Reference** as its completion setting ([KOLIBRI.md](platforms/KOLIBRI.md#when-a-resource-is-done)).
- **In a Kolibri lesson,** coaches see "Started", never "Completed", so the lesson can't be finished. Such a game is
  better outside lessons.
- **In other learning systems** (Moodle and the rest), the status stays `incomplete`: SCORM 1.2 doesn't let a resource say `not attempted`.
- `EduGame.complete()` does nothing, and a passed round doesn't finish the activity. Saves, results, scoreboards, and
  grades work as usual.
- On the game's website, a package that never finishes is never marked as done. Give it `"optional": true` in its
  `config.menu`, so the menu doesn't keep offering it as the next one.

## Saving as the page closes

**Save as the learner plays: after every step that matters, or every few seconds while something
changes.** Don't count on a last save as the page closes. In Kolibri Learn it never arrives when the
learner goes back to the channel or to another resource: Kolibri stops listening and sends what it
has before it closes the game's page, so anything saved while the page closes is lost. (Kolibri also
waits about 2 seconds after a save before sending it, and sends it straight away when the learner
leaves, so a save made a moment before leaving is fine.)

The last save still helps elsewhere: when the learner closes the tab, and in other learning systems.
When the learner leaves (closes the page, goes back in Kolibri, follows a link), the browser fires
`pagehide`. The helper then calls the game's `EduGame.on("leave", ...)` handlers, and only after them
ends the learning system's session (SCORM `LMSFinish`, after which systems refuse saves). So:

- **Make the last save in `EduGame.on("leave", ...)`.** Once the helper is ready, `EduGame.save()`
  writes at once, so this save reaches the learning system (but not Kolibri Learn: see above).
- A save in your own `pagehide` listener arrives only if it runs before the helper's, so prefer
  `leave`. A save after that (for example in a `visibilitychange` that follows `pagehide` when a
  visible page closes) is refused, and its Promise says so.
- Phones may close a game in the background without `pagehide`: also save when the page is hidden
  (`visibilitychange`), as long as the page isn't already leaving.

## When a save can't be read

Sometimes what the platform kept can't be read: cut off on its way, damaged, or saved by a newer
version of the game (a device or channel with an older copy). The helper then never writes over
it, so the learner's progress isn't lost:

- `ready()` gives `save: null` and `saveProblem: "unreadable"` or `"newer"`, so the game starts
  afresh, and `EduGame.save()` resolves `false` without saving (nor do the language or options).
- Without anything from the game, the helper shows the learner a message over the game: **Play
  without saving**, or (for a damaged save) **Start over**, which starts saving again from nothing.
  A save from a newer version can't be started over here: the learner plays it where it was made.
- A game that shows its own message adds `EduGame.on("saveproblem", function (p) { ... })` before
  `ready()` finishes (`p.kind` is `"unreadable"` or `"newer"`), and calls `EduGame.startOver()`
  when the learner chooses to start over.
- A copy of what couldn't be read stays in that browser (`edugame:<id>:unreadable`).
- Try it in the test page with **Damage the save**; `edugame kolibri-test` checks it in a real Kolibri.

A game with its own save format should do the same with it: check it when it loads (a checksum
helps), and never save over one it couldn't read without asking the learner.

## Help that steps back

Many games show more help while a level is new: hints, colours, numbers round a clock face, a few words after a
wrong answer. `EduGame.addHelpOption()` adds a **Help** option to the Options panel, kept with the learner, with
three choices in the kit's words (English, French, Spanish and Portuguese): **Until I know it** (the default),
**Always** and **Never**. The game decides what "knowing it" means, and asks:

```js
EduGame.addHelpOption();                         // or {key: "clockHelp", label: "option.clock_help"}
var known = results[level] && results[level].right >= 9;
if (EduGame.helpOn(known)) showHints();          // true while not known, always with Always, never with Never
EduGame.on("optionchange", function (e) { if (e.key === "help") redraw(); });
```

The Scored Game starter shows a hint under each sum until the learner's best on that level has 9 right. Wick Clocks
colours the clock's hands and numbers the minutes until then.

## The header: How to play, About and Options

The kit's header has the game's icon (edugame.json's `icon`) and title, and up to three buttons, drawn with the kit's
symbol font so they look the same on every device: **? How to play**, **ⓘ About** and **⚙ Options**. They show only
their symbols; each has its name in the learner's language for screen readers and as a tooltip. On the Edugame Hub
games page, which shows the title and icon already, the header has only the buttons.

- `"options": {"buttons": ["about", "options"]}` in edugame.json picks the buttons (`how_to_play`, `about`,
  `options`); without it, all of them. `"options": {"panel": ["appearance", "text_size"]}` picks the parts of
  Options (`appearance`, `text_size`, `language`, `game`: the game's own options).
- Games without the header (`"header": false`, a full-screen game) open the panels from their own buttons:
  `EduGame.openAbout()`, `EduGame.openHowToPlay()`, and any element with `data-edugame-options`.

### How to play

**?** opens How to play: the game's rules, then its keys. It shows only the parts the game has, and with neither
there's no button.

- **The rules:** `"how_to_play"` in `lang/` (text, or a list of paragraphs).
- **Examples under them:** `EduGame.addHowToPlay(function (box) { ... })` puts anything into the panel under the
  rules, like Sparkle's three coloured letters. It runs each time the panel opens, so it's in the current language.
- **The keys:** `EduGame.addKeys(...)` ([ACCESSIBILITY.md](ACCESSIBILITY.md)). With rules above them, they have the
  heading Keyboard.

The `?` and `/` keys open it too (as long as the game has rules or keys), and so does `EduGame.openHowToPlay()`.
`EduGame.openKeys()`, its name before 0.7.0, still works.

### Back

`EduGame.setBack({label: "back_to_games", run: fn})` puts a Back button at the start of the header, looking like the
site's link to the menu: pressing it runs `fn`, the game's own way back (to its home screen, its list of levels).
`label` is a word in `lang/` (without it, the kit's Back). `EduGame.setBack(null)` takes it away. Call it as the
game's screen changes: set it on a screen with somewhere to go back to, clear it on the home screen. It works on
every platform, Kolibri and the zips too. On a site page, it takes the place of the link to the menu while it
shows.

### The footer

An element with `data-eg="footer"` gets the kit's footer: "Made with Edugame Kit." (a link on the website), and an
empty place, `data-eg="views"`, where the website shows the page's views ([platforms/GITHUB_PAGES.md](platforms/GITHUB_PAGES.md)).
A game can put another `<span data-eg="views"></span>` wherever a line of its own fits, like beside a map's credits.
On a game's own page on its website, the kit adds "Download {game}" and the footer at the bottom of the page by
itself, unless the page has its own `data-eg="get"` and `data-eg="footer"`, or edugame.json has
`"options": {"footer": false}` (or `"header": false`).

### About

The About panel shows, in the learner's language:

- the game's own words: `"about"` in `lang/` (text, or a list of paragraphs). Without it, the `description`.
- `"credits"` in `lang/` (a list): the people, data and pictures the game uses, with their licences. This is where
  attribution goes that a licence asks for (CC BY data, OFL fonts), so it reaches learners in every zip.
- `authors` and the version, from edugame.json.
- folded under **Credits**: the credits, the fonts in use ([FONTS.md](FONTS.md#credits)), the `license`, and "Made with Edugame Kit".

Keep `about` to two or three short paragraphs: what the game teaches, and what its name stands for. How to play it goes in
`how_to_play`, where people look for it.

```json
"about": ["Learn to read a clock with hands.", "Each level has its own scoreboard."],
"credits": ["Clock face: drawn for Wick Clocks (MIT).", "Maps: Natural Earth (public domain)."]
```

### Text size

Options has **Text size**: Normal, Larger (118.75%) and Largest (137.5%). It sets the page's root font size (and
`<html data-text-size>`), kept on this device for this game like the theme. Everything sized in `rem` or `em`
grows; sizes in `px` don't, so size a game's text in `rem`. `EduGame.textSize()` gives the choice, and the
`textsizechange` event says when it changes (a game that draws on a canvas can redraw).

### Key names

`EduGame.keyName(key)` is the name people use for a key in the learner's language, which is what's printed on it
when the key has words: `"Enter"` is Entrée in French, `"Shift"` is Maj, `"CapsLock"` is Verr. maj and Bloq Mayús
in Spanish, `"PageUp"` is Page préc. and Re Pág, arrows are ↑ ↓ ← →, and a letter is its capital. Many keys show
only a symbol (Backspace's ←, Shift's ⇧): their name is the one manuals and the computer itself use ("Retour
arrière"), since a symbol can't be read aloud. Labels differ between makers and countries. Like the kit's other
words, its names follow France, Latin America (Enter and Shift, as people there say and many keyboards print them)
and Portugal (with Brazil's few differences in `pt-BR`); a game can change any of them in its `_names` (a game for Spain might want Intro and Mayús).

A row of `EduGame.addKeys` with no `label` is named from its keys this way. The names are the Keys group of the
agreed names, and `EduGame.name(term)` gives any agreed name ("English" is anglais in French):
[LANGUAGES.md](LANGUAGES.md#names).

## Things to know

- **Kolibri channels** sync each learner's saved data between Kolibri servers, so a learner can
  carry on from another device that syncs.
- **Moodle** keeps saves per attempt. With "Force new attempt" turned on, every attempt starts
  afresh. See [platforms/MOODLE.md](platforms/MOODLE.md).
- **Forms:** Kolibri runs games in a sandboxed frame where the browser never submits a form, so
  Enter and submit buttons would do nothing. The helper sends a form's `submit` event itself, on
  every platform: handle `submit` and call `preventDefault()`, as usual, and it works everywhere.
  Kolibri's frame also blocks pop-ups and `alert()`; the test page is sandboxed the same way.
  Chromium warns about that sandbox on every page ("An iframe which has both allow-scripts and
  allow-same-origin ... can escape its sandboxing"): a browser test that fails on console warnings
  should skip that one (Lit Typing's `tests/e2e_browser.py` does).
- **The browser** keeps saves on that device only, and private browsing may drop them.
- Scores come from the game in the learner's browser, so they can be changed by someone who
  knows how. These are learning games, not tests.
