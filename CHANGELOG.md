# Changelog

## 0.11.3

### What games need to do

- **A game with the bold look and buttons of its own:** put their words in the font for reading, not the title font (docs/LOOK.md, "Buttons"). Buttons
  with the kit's `eg-button` class change by themselves: check that their words still fit.
- **A game that never finishes** (a daily puzzle, say) can have `"completes": false` in `edugame.json`, and Reference as its completion setting in
  Kolibri Studio (docs/HELPER.md, "Games that never finish").
- **Any game uploaded to Kolibri Studio by hand:** set its completion to **Determined by the resource**. Studio starts with a time, 5 minutes, and from
  Kolibri 0.20 that wins over what the game says (docs/platforms/KOLIBRI.md, "When a resource is done").
- **"Report a problem" appears on your game's website by itself.** To use a form of your own, or to give an email address for people without a
  GitHub account, set two variables on GitHub, once for all your games (docs/REPORTS.md). `"pages": {"report": false}` turns it off.
- **A game with packages and a menu page:** say in its README that its standalone zip is the one for RACHEL. If its `lang/` files have their own
  `kit.get_rachel`, or a language the kit doesn't have, add `kit.get_rachel_whole` and `kit.get_parts` (the website's Download section).

### Changes

- **Every screen of a game, one button away** (docs/SCREENS.md): a page that opens the game at any of its screens, in each theme, language, text size,
  and screen size, for testing and for showing people around. A game lists its screens in `tests/screens.js`, and it's never in the zip.
  `edugame screens` opens the page, and `--check` opens every screen at every size and fails if one doesn't fit or has an error. With
  `"pages": {"screens": true}`, the game's website has the page too, linked at the end of "Download {game}". The test page (`edugame preview`) also links to it.
  - It can show every screen in a grid, or light and dark side by side.
  - **More tools:** every word 40% longer (also `--check --long-words`), how it looks with each kind of color blindness, and boxes around small buttons.
- **Report a problem** (docs/REPORTS.md): a link on a game's website, in About and under Download, that opens an issue on GitHub with the version,
  device, settings, and any errors filled in. The person sees it all before sending it. It's never in a zip. `"pages": {"report": false}` turns it off.
- **The standalone zip is a RACHEL module** (#75): one entry on RACHEL's home page for the whole game, which opens its menu. Before, a game with
  packages could only be put there one package at a time, which still works.
- **Which zip is for what,** in the website's Download section, the bundles' and the standalone copy's README.txt, and the docs: each package's zip on
  its own for Kolibri and Moodle, so each can be a lesson, and the standalone zip for RACHEL and computers. A game without packages
  has one zip for all of them, as before.
- **`"completes": false` is for games that never finish.** Kolibri shows no progress for them, however long they're played, in place of half done or a
  "Completed" that isn't true. A package can have its own. A game without it works as before.
- `edugame kolibri-test` gives the game's channel the completion setting that Studio should have, and checks that a game that never finishes stays at nothing done.
- **Buttons are in the font for reading, in bold, on the bold look.** The gold button was in the title font, which went against docs/FONTS.md,
  and the others weren't bold. The Play button on a game's download page and the buttons in the kit's panels follow too. Names of lessons and
  levels on their cards are still in the title font.

## 0.11.2

### What games need to do

- **Nothing,** unless the game has editions: content written for each language, not translated, like Lit Typing's lessons. Then say which parts
  are words to check, with `"translations"` in `edugame.json` (docs/LANGUAGES.md, "Editions in the spreadsheets").

### Changes

- **Spreadsheets for translators can have a lesson's own text** (#69), a whole section to a row, beside the English one. A translation may have
  more or fewer paragraphs than the English. `edugame review . --apply` puts them back.
- `edugame review . --apply` keeps each file's own indentation.
- **French:** the Download section calls the reader "tu", like the rest of the kit (togetherings-org/plans#82).
- **A package can have Kolibri's labels of its own** (`"catalogue": {"kolibri": {...}}` in its entry in `packages`), in place of the
  game's, group by group: a set of easy maps, or the first lessons, marked for beginners (Kolibri's `for_beginners` need) and the rest
  not. `edugame check` checks them, and `edugame.catalogue.for_package()` gives a package's whole catalogue section, for a site or
  the script that uploads to Kolibri Studio.

## 0.11.1

### What games need to do

- **Save a spreadsheet for translators for every language:** run `edugame review .` and add `docs/translations/` to the repository. Until
  then `edugame check` says so, and GitHub's checks put a warning on pull requests. Nothing fails. A game that already has them should
  run it again, since a draft's spreadsheet now says so in its first row.
- **Mark a language no fluent speaker has checked,** French too: `"_draft": "No fluent speaker has checked this yet."` in its `lang/`
  file. Players never see it.

### Changes

- **A standard for translations** (docs/LANGUAGES.md, "The standard for every game"): words in language files, a spreadsheet for
  translators for every language, and drafts marked in the files but never shown to players.
- **`edugame check` says when a spreadsheet for translators is missing or out of date.**
- **The kit's own words have spreadsheets too** (docs/translations): Options, About, How to play, Download, the agreed names, and the words
  of the starter games and examples. A game's spreadsheet leaves the kit's words out, so nobody was asked to check them before.
  `python tools/kit_translations.py` makes them and puts changes back.
- **New games start with their French spreadsheet,** and their README asks people who speak the language to help. `edugame translate`
  marks a new language as a draft.
- **"Views for this page"** on the website is in French on French pages. It was always in English.
- **Spanish** has the five messages it lacked, for a save that can't be loaded. They were in English.
- French: "Choisis une langue dans Options" speaks to the player as the rest of the kit does.
- `_draft` and `_notes` are left out of the game's zips, and so is `docs/translations/`.
- A word with plural forms in a translation but not in English has a row for each form, not an empty one.

## 0.11.0

### What games need to do

- **Nothing.** A game that doesn't choose a font keeps the device's. To use the kit's, add `"fonts": {"text": "atkinson"}` to
  `edugame.json`, and `var(--eg-text-font, system-ui, sans-serif)` where its CSS names a font (docs/FONTS.md).
- **A browser test that reads the About panel** finds the licence and the credits folded under **Credits** now
  (`.eg-credits summary`).

### Changes

- **Fonts made for reading** (docs/FONTS.md, with advice on which to use where), inside the game, so its text looks the same on
  every device:
  - **Atkinson Hyperlegible Next** for text (`"fonts": {"text": "atkinson"}`), made for people with low vision.
  - **Andika**, made for people learning to read. The kit uses it by itself in a language with letters Atkinson lacks, like Krio,
    Hausa, or Vietnamese. A game can also choose it for every language.
  - **Atkinson Hyperlegible Mono** (`"mono": true`), where every letter needs the same width.
  - Each zip has only what its words need: 22 KB for English and French. New games and Quick Sums use Atkinson.
- **Check marks, crosses, stars, and arrows** always come from the kit's symbol font beside these fonts, so they look the same.
- **A tidier About panel:** what the game is comes first, then who made it and its version. The rest (credits, licence, and "Made
  with Edugame Kit") is folded under **Credits**.
- **About names the fonts in use** by itself, for the language shown. `"fonts": {"credits": [...]}` adds the game's own.
- **Icons and wide pictures can be in any style** (docs/ICONS.md): gradients, shadows, and blurs are fine, and `edugame check` and
  `edugame icons --check` have no notes about them any more. The guide says what to watch for with blurs in the PNGs.
- **An icon's square can be a gradient:** the check that it shows on light and dark pages counts the part that's hardest to see.

## 0.10.0

### What games need to do

- **Nothing.** A game that doesn't choose the bold look has the same files as before. To try it, add
  `"look": {"style": "bold"}` to `edugame.json` (docs/LOOK.md).

### Changes

- **The bold look, for games that choose it** (docs/LOOK.md), first made for Singe Maps:
  - **The game's colours**, light and dark, for the page, the header, Options, How to play, About, the front page and the
    website's menu. They're worked out from the game's `color`, or given in `edugame.json`.
  - **Gradient buttons and cards**: gold for the next thing to do, green for what's done.
  - **A title font** cut to the letters the game uses, with the accented ones it lacks put together:
    `edugame fonts --title`.
  - **The game's row in the header** where there's room, and over the game on a phone, so the game gets more of the window.
  - **Progress pictures**: a picture for each part done and one for each still to do. A game names its own (Singe Maps'
    are candles), or has the kit's stars.
  - **A mascot** with faces for each moment, from waiting to won, that asks the question in a bubble. A game names its own
    pictures (Singe Maps' is a monkey).
  - **A badge** where a level's number was, on the website's menu and on the results, once its goal is reached.
  - `EduGame.look` has the calls; it's `undefined` on the plainer style.
- **Quick Sums**, a new example that works in both styles.
- **`edugame check` reads gradients** in a game's CSS: text on one counts by its worst part. A game may see new notes about
  colours that were there before.

## 0.9.1

### What games need to do

- **Nothing.** A game that asks for more than one round before it's finished can use `complete: false` (below).

### Changes

- **A round can be kept without finishing the activity** (docs/SCORING.md, "Finishing takes more than one round"):
  `EduGame.finish(values, { complete: false })` keeps the result and sends it to scoreboards as before, but leaves the
  SCORM status at `incomplete` until the game calls `EduGame.complete()`. Before, any passed round marked a resource as
  100% done in Kolibri, so one map finished a whole set in Singe Maps.
- **`edugame kolibri-test` can check that a resource isn't done yet:** play steps set `game.expect_complete = False`.
  It's not checked until the steps say `True` or `False`.

## 0.9.0

### What games need to do

- **Nothing.** A game that wants its own wide pictures can add them (below).

### Changes

- **Wide pictures of a game's own** (docs/ICONS.md, "Your own wide pictures"): `"icon_wide"` in edugame.json names a 16:9
  SVG for the whole game, and each package can have one too. `edugame icons` and each release's icons zip then have
  `icon-wide.svg` and `icon-wide-<package>.svg` with their PNG sizes, to upload to Kolibri Studio. Before, every
  package shared one picture: the square icon on a band. They're never in the game's zips, and `edugame check` says
  when one isn't 16:9.

## 0.8.1

### What games need to do

- **Use this release, not 0.8.0:** update the workflows to `@v0.8.1`. 0.8.0's release files hold copies of each other.

### Changes

- **A release's files no longer hold each other.** The game workflow makes them in `release/`, inside the game's folder,
  and 0.8.0 put the files made so far into each new one. Flame Music's ZIM file was 122 MB instead of 0.4, and Singe
  Maps' build, with seven languages' bundles, never ended. They're now made outside the game and moved there at the
  end, and a `release/` left from an earlier run is never part of the game.

## 0.8.0

### What games need to do

- **Take `try_next` and `minutes` out of `"catalogue"`** in edugame.json, in the same pull request that updates the
  workflows to `@v0.8.0`. `edugame check` stops at them. Nothing else has to change, and a game with neither only
  updates the workflows (Dependabot does).
- **`edugame check` may have new notes** about the repository's README and files. They never fail a build.
- **A game with a menu page** made before 0.8.0 can change `color: #fff` in `.eg-menu-tag` (its `menu/menu.css`) to
  `color: var(--eg-on-accent, #fff)`, and `--m-accent-line: var(--m-accent)` to
  `--m-accent-line: var(--eg-accent-edge, var(--m-accent))`, as the starter now does. Only a light accent needs it,
  and every game's accent today is dark enough.
- **A game's own text on its accent** (a filled button) can use `var(--eg-on-accent)`, which is white or near-black,
  whichever can be read.
- **A game that wants a `develop` branch** (optional, #47) can follow docs/DEVELOP.md: a `quick.yml` that calls
  `game-quick.yml`, a ruleset, and merge commits into `main`. Games that don't want one change nothing.
- **Releases get a ZIM file** (Kiwix) of the whole game, from the next release on. To leave it out, list the files
  you want without it: `"release": {"files": ["game", "languages", "standalone", "icons"]}`.
- **Every game with packages gets bundles,** as Lit Typing, Singe Maps, Flame Music, and Faya Digital Skills chose with
  `release-bundles: true`. Today only Wick Clocks has packages without it: its releases go from one zip per level to
  the bundles (all languages, English, French, and the standalone copy). To keep one zip per level, add `"packages"`
  to its `"files"`.
- **A game without packages in several languages** (Bobo na Mi, Sparkle) also gets a zip in each language, beside the
  one with every language. To leave them out: `"release": {"files": ["game", "icons", "zim"]}`.
- The workflow's `release-bundles` and `each-language` inputs still work but aren't needed: `release-bundles`
  changes nothing now, and `each-language` adds a file for each language. They can come out of build.yml.

### Changes

- **One ZIM file for the whole game** (#53): `edugame build --zim` makes one ZIM for a game, `<game>-<version>.zim`,
  instead of one for each package (67 for Flame Music). A game with packages and a menu page gets its standalone
  copy, opening on the menu with every package and language behind one `index.html`; a game without packages is the
  game itself. Built today, the whole games are 0.1 MB (Wick Clocks) to 7 MB (Faya Digital Skills). `--package` and
  `--lang` still make a ZIM of just what they ask for.
- **The ZIM's picture is the game's icon again,** at 48 pixels and 96 for sharper screens. Since libzim 4 changed
  its call, ZIM files had no picture at all, without saying so.
- **`"release"` in edugame.json** says which files a published release gets: `"files"` lists the kinds (`game`,
  `languages`, `packages`, `standalone`, `icons`, `zim`), the same for a game with packages (bundles) or without
  (zips), and `"languages"` says which languages get a file of their own (docs/MAKING_GAMES.md). Left out, a release
  gets every kind that applies, but `packages`. `edugame release` makes those files, and `edugame check` checks the
  section.
- **The game workflow** makes a release's files with `edugame release` (they're in each run's Artifacts,
  release-files) and attaches them to a published release. It installs rsvg-convert before building the zips, so
  every zip now really has `rachel-icon.png` (since 0.6.7 only the icons zip had its PNGs), and libzim for the ZIM.

- **About no longer lists "More games"** (togetherings' other games). The list was getting long, and it couldn't
  stay complete. About keeps the game's words, its credits, version, licence and authors, and "Made with Edugame
  Kit". `"about": {"more_games": ...}` in an older edugame.json is left alone, so it still builds. The game
  descriptions the list used are gone from the kit's words; the agreed names of the games stay.
- **Text on a light accent can be read** (#56): the kit writes white on the game's accent colour, or near-black
  (`#111`) when white would be under 4.5:1, on the front page's Play buttons, the panels' main button (Apply), the
  header's and panels' buttons when hovered or focused, and the starter menu's tags. It works this out for the
  accent in use (edugame.json's `color`, or a game's own `--eg-accent` in each theme), again when the theme changes,
  as `--eg-on-accent`. In the light theme, the header's buttons are edged in the text's colour when the accent is
  under 3:1 against the page (`--eg-accent-edge`), as the dark theme already did. An accent that already passes
  looks the same. Today only Bobo na Mi's pink (`#ff7eb6`) changes: near-black on its Play buttons and on Apply in
  its dark theme, and dark edges on its front page's header buttons in the light theme.
- **`edugame check`** agrees: it no longer notes white text or a faint edge on the accent, and notes an accent only
  when neither white nor near-black text on it reaches 4.5:1. It reads a game's own `--eg-accent` in each theme.
- **A game can work on a `develop` branch** (optional, #47): changes are pushed straight to `develop`, and a pull
  request brings an update into `main`. docs/DEVELOP.md explains the setup, the two repository settings, merging
  `main` back into `develop` after Dependabot's kit updates, and the version rule.
  - **`game-quick.yml`**, a new workflow for each push to `develop`: the game's own tests and `edugame check`, in about
    a minute. A newer push stops the older run (in the game's `quick.yml`). A push that changes only documents skips
    the checks, by comparing with the commit before the push. A new branch or a force push, with nothing to compare
    with, runs them.
  - **`edugame new --github --develop`** adds the starter's `quick.yml` and the README and CLAUDE.md sections for
    this way of working. Without `--develop`, new games are made as before.
  - **`docs/rulesets/protect-develop.json`** keeps `develop` from being deleted, since "Automatically delete head
    branches" would otherwise delete it when its pull request into `main` merges.
- The website moved to **faya.games** (it was faya.togetherings.org, which still leads there), so links to it changed.
- **`try_next` and `minutes` are gone** from edugame.json's `"catalogue"`: the website no longer shows other games to
  try, and no game said how long a round takes.
- **`edugame check` looks at the game's repository too:** it notes when the README's title has no icon, and when
  `LICENSE`, `CHANGELOG.md`, or `ACCESSIBILITY.md` is missing. In Togetherings' own games, it also notes a README
  without a link to what's next or the line saying where the game belongs. These are only notes.
- **A new game's README has its icon beside its title.** With `--repo togetherings-org/<name>`, `edugame new` also adds
  what only Togetherings' own games need: the link to its plans, the last line of the README, and the rules about
  issues in CLAUDE.md. Other people's games get none of it.
- **Test pictures never go in a game's zip,** even when `exclude` forgets them (`games-page-screenshots/` and
  `kolibri-screenshots/`).
- **The starter's `plans.yml`** no longer talks about a project board: it only builds the plans page again.

## 0.7.0

### What games need to do

- **A full-screen game** (Bobo na Mi, Plenty Heaps): add `"pages": {"front": {...}}` to edugame.json to keep a front
  page on its website, choosing its buttons and the parts of Options that reach the game (below). Without it, the
  site now opens straight into the game, with no Download section. Its keys for the front page's How to play go in
  `pages.front.keys`.
- **Any other game without a menu page** (Sparkle, Wick Clocks until it has packages, the starters): its website now
  opens straight into the game, and the kit adds "Download {game}" and its footer at the bottom of the game's page.
  Check how it looks; put `<section data-eg="get"></section>` and `<footer data-eg="footer"></footer>` where they fit
  better, or turn them off with `"options": {"footer": false}`. Browser tests that clicked Play on the front page
  start at the bare address instead (old links to `play/` still work).
- **A game with packages but no menu page** (Talking Pages) keeps the front page listing its packages; give it a menu
  page (`edugame menu`) so it opens on that, like Lit Typing.
- **A game with a menu page** (Lit Typing, Flame Music, Singe Maps, Faya Digital Skills): add
  `<footer class="eg-footer" data-eg="footer"></footer>` to the menu page (the starter menu now has it) for the kit's
  footer and the page's views, and `<span data-eg="views"></span>` beside any line of its own on a lesson page where
  the views fit, like Singe Maps' credits under a map.
- **Every game with keys**: the header's ⌨ button is now ? How to play. Add `"how_to_play"` to `lang/` to give it the
  game's rules too. Browser tests that look for the row "? / This list" find "? / This panel" now (Singe Maps' does),
  and the button's name is How to play. The header shows the game's icon beside its title by itself.
- A game with its own Back and How to play buttons (Sparkle) can move them into the header: `EduGame.setBack(...)` and
  `"how_to_play"` (below).
- `edugame build` now refuses to write a release file that has GoatCounter's code or address in it. If a game's own
  files have it, take it out: counting belongs to the website, which `edugame pages` adds.

### New

- **The game's icon in the header**, beside its title (edugame.json's `icon`), in every build: Kolibri, the zips and
  the website. Hidden on the Edugame Hub games page, which shows it already, like the title.
- **How to play** (? in the header): one panel with the game's rules (`"how_to_play"` in `lang/`, text or a list of
  paragraphs), anything `EduGame.addHowToPlay(fn)` adds under them (examples, like Sparkle's coloured letters), then
  its keys, under the heading Keyboard. It shows only the parts a game has, and with neither there's no button. It
  takes the place of the ⌨ button and the list of keys; the `?` and `/` keys open it, and so do
  `EduGame.openHowToPlay()` and `EduGame.openKeys()`. The header is now How to play, About, Options. New kit words:
  `kit.how_to_play`, `kit.play`, `kit.play_in`, `kit.kept_saved`, `kit.kept_scored` (`kit.keys_button` is gone, and
  `kit.keys_help_does` is now "This panel").
- **A game's Back button in the header:** `EduGame.setBack({label, run})` puts it at the start of the header, looking
  like the site's link to the menu, and runs the game's own action; `EduGame.setBack(null)` takes it away. It works
  on every platform, and on a site page it takes the menu link's place while it shows.
- **Choosing the header's buttons and the parts of Options:** `"options": {"buttons": [...], "panel": [...]}`
  (`how_to_play`, `about`, `options`; `appearance`, `text_size`, `language`, `game`). `edugame check` checks them.
- **Most games' websites open straight into the game**, with "Download {game}" and the kit's footer at the bottom of
  the page (`data-eg="get"`, `data-eg="footer"`; the About panel's games are links there too). Only a full-screen
  game (`pages.front`) has a front page: the kit's header with the icon, title and the buttons it names, a Play
  button for each language, Download and the footer, all in the visitor's language, with the game's own How to play,
  About and Options, so a choice there reaches the game. docs/platforms/GITHUB_PAGES.md.
- **The page's views wherever there's a place for them:** with counting on, every page of a website is counted, and
  every `data-eg="views"` place shows "Views for this page: 1,234 · stats by GoatCounter": the kit's footer has one,
  and a game can add more (beside a map's credits). Places that appear later get it too. Never over a full-screen
  game.
- **No visit counting in any release file:** the counting script and the views line are added by `edugame pages`
  alone, and the zips, the Sugarizer and Kiwix files and the standalone copy are refused if they'd have GoatCounter's
  code or address (`build.check_no_counting`).
- The starter menu has the kit's footer. Memory Match has How to play words in English and French.

## 0.6.8

### What games need to do

- Nothing. A game with a long browser test can split it between several jobs that run at the same time (below).

### New

- **A long browser test in several jobs at once:** `browser-jobs: 3` in a game's build.yml runs the Browser job as
  three jobs at the same time ("Browser (1 of 3)" and so on), each with the `EDUGAME_PART` environment variable set
  ("1/3"). `edugame.testing.part(parts)` gives the parts of the test that job runs: list them by name, or as
  (name, seconds) so the jobs come out about the same length. Without `EDUGAME_PART` every part runs, as before.
  Each job's screenshots are in the run's Artifacts (`browser-screenshots-1` and so on). docs/MAKING_GAMES.md
  (Browser tests) shows how; the starter's build.yml and browser test mention it. It's like `kolibri-jobs`, for a
  test that plays a lot in real time: Flame Music's took over 20 minutes as one job.

## 0.6.7

### What games need to do

- Nothing. A game can describe how a games site lists it in a `catalogue` section of `edugame.json` (below).
- `edugame check` may now note that a game's icon doesn't follow docs/ICONS.md (no background square, a square that's
  hard to see on dark pages, letters as `<text>`). These are notes, not failures; fix them when you can.
- **Togetherings' own games:** add `secrets: inherit` under `uses:` in `.github/workflows/pages.yml` (as the starter
  now has), so the Faya Games website is built again whenever the game's site is published (below).

### New

- **Icons: a style guide, and every picture from one file.** docs/ICONS.md describes the house style, taken from the
  icons already drawn for Edugame games: a coloured rounded square (`rx="14"` on 64) with a flat picture in a few
  colours, often with a warm amber accent, that shows on light and dark pages (a lighter edge on very dark squares), and
  letters drawn as shapes, never `<text>`. `edugame/icons.py` (standard library; PNG files need `rsvg-convert`,
  librsvg) checks it and makes the pictures each place needs:
  - **In every build, automatically:** each zip has `rachel-icon.png` (128 pixels), which RACHEL's home page shows (96
    pixels square; `icon.svg` at that size without `rsvg-convert`); ZIM files use the icon as their picture; and game
    websites (`edugame pages`) get a tab icon (`favicon.svg`, `favicon-32.png`) and a home-screen icon for phones
    (`apple-touch-icon.png`) on every page.
  - **For uploading by hand:** `edugame icons <folder>` writes the icon's sizes (32 to 180 pixels) and a wide 16:9
    card (480×270, 960×540): Kolibri Studio's thumbnail, and the Faya Spot's home page. `--zip DIR` puts them in
    `<game>-<version>-icons.zip`.
  - **Checks:** `edugame icons --check` fails when the icon doesn't follow the guide; `edugame check` lists the same
    notes without failing.
- **Every build has the pictures:** the game workflow installs `rsvg-convert`, and attaches
  `<game>-<version>-icons.zip` to each published release with the game's zips (and with the bundles, for games with
  `release-bundles`). The kit's own unit tests install it too, so the PNG tests run.
- **The games' new names** (togetherings-org/plans#19): About's "More games" and the kit's agreed names say Lit
  Typing, Wick Clocks, Flame Music, and Bobo na Mi (were LIT, WICK, FLAME, and BoBo Na Mi), with the part after the
  name translated as for Singe Maps ("Horloges Wick" in French). The docs and notes use the new names too, and Wiki
  Blaze and Beacon Hunt. Ids, repositories, and addresses don't change.
- **The front page shows its views:** with GoatCounter on, the footer of a game's site ends with "Views for this
  page: 1,234 · stats by GoatCounter", read from GoatCounter's public counter, with the last part linking to the page
  on the dashboard. It stays hidden until the count loads, and needs GoatCounter's settings for a public dashboard and
  for visitor counts. Games get it by updating the kit. (togetherings-org/plans#37)
- **`edugame check` checks the `catalogue` section** of `edugame.json` (`edugame/catalogue.py`): `category` (`lesson`,
  `game`, or `tool`), Kolibri's labels (`kolibri.categories`, `levels`, `activities`, `needs`, `accessibility`, from
  le-utils), `themes`, `players`, `minutes`, `try_next`, `shelves`, and `listed`. A mistake there now shows up in the
  game's own pull request, not only when a games site is built. docs/MAKING_GAMES.md describes the section, and the
  subtitle as a `"subtitle"` word in `lang/`.
- **The Faya Games website follows Togetherings' games by itself:** after a game's site is published, `game-pages.yml`
  tells the website (togetherings-org.github.io, `repository_dispatch` "game-released"), which builds again and so
  shows the game's new description, or a new game, without anyone running it. The job runs only in togetherings-org
  repositories, uses the organization's "Togetherings plans" GitHub App (a token for the website's repository only),
  and needs `secrets: inherit` in the game's `pages.yml`; without them it says what's missing and passes.

## 0.6.6

### What games need to do

- Nothing. Games with `games-page: true` should take this release: their games page check now really opens the game
  a second time. A game whose `came_back()` play steps passed only because the game was still open may fail now: that
  failure is real (the game didn't come back as it should).
- Suggested: an **ACCESSIBILITY.md** of the game's own (copy `edugame/templates/repo/ACCESSIBILITY.md`, fill in its
  checklist and known gaps, and link it from the README). Togetherings' games: copy `edugame/templates/github/plans.yml`
  too.

### New in the starter (`edugame new` and Edugame Template)

- **ACCESSIBILITY.md**: what the game does so that everyone can play it. It lists what every game gets from the kit
  (themes, text size, contrast, the list of keys, screen reader names, the player's language), has a checklist for
  the game's own part (keyboard, screen readers, colour, contrast, text size, motion, touch, time), and a place for
  known gaps, with a link to report one. The README links to it, and the starter's CLAUDE.md asks for it to be kept
  true. docs/ACCESSIBILITY.md says so too.
- **Topics**: `edugame new --github` prints the command that adds the usual topics (`gh repo edit --add-topic
  educational-game,edugame-kit,kolibri,moodle,rachel,scorm,offline-first`), and the README's setup list and the
  template's README name them. Topics can't be set from a workflow without giving it control of the repository's
  settings, so they stay a one-minute step.
- **`.github/workflows/plans.yml`**: in Togetherings' own repositories (`togetherings-org`), issues go to the
  Togetherings project board and roadmap page. Anywhere else the job is skipped, and the file says it can be deleted.
- The template's README sends questions and problems to Edugame Kit's issues (the template is made from the kit).
- The starter's README describes releases with the version rule (the version changes once after each release),
  instead of "bump `version`" every time.

### Fixes

- **The games page check's second visit opened nothing new** (`edugame games-page-test`, the Games page job): it went
  to the same address as the first visit, and a change only after the "#" doesn't load the page again, so the play
  steps' `came_back()` ran on the first visit's game, still open. It now leaves the page first, and checks that the
  second visit's game isn't the first visit's ("the game was opened again"). Found with Bobo na Mi, whose title screen
  never came back.

## 0.6.5

### What games need to do

- The kit moved to the `togetherings-org` organization. Change every `togetherings/edugame-kit/...@vX.Y.Z` in your
  workflows to `togetherings-org/edugame-kit/...@v0.6.5`: GitHub doesn't follow a moved repository's redirect for
  reusable workflows, so the old address fails with "workflow was not found". In `.github/dependabot.yml`, change
  `togetherings/edugame-kit*` to `togetherings-org/edugame-kit*`.

### Changed

- Every address of the kit, Edugame Hub, Edugame Template and the games now uses `github.com/togetherings-org/`
  (workflows' kit installs, docs, the starter, the template repository's README, pyproject).
- The game sites in the About panel's "More games" list, and the docs' site links, are now at
  `https://faya.togetherings.org/<game>/`.

## 0.6.4

### What games need to do

- Games with the starter menu: copy the kit's `menu/menu.js` and `menu/menu.css` again to get sections and
  optional lessons.
- Games made from the starter: in your CLAUDE.md, replace "Every update: bump `version`" with the rule below.

### New

- **Sections in a card:** `"numbers": "heading"` in `pages.menu` makes each heading in a card a section of its own,
  for units with paths that a learner takes or leaves (FLAME's Clefs: Treble clef, Bass clef). Each section is
  numbered from 1, has its own "x of y done" by its heading (a card whose packages all have headings shows no total
  of its own), and the number keys act on the section you're in. `edugame check` allows it, and checks mark keys
  section by section.
- **Optional lessons:** `"optional": true` in a package's `config.menu`: "Optional" by its name, numbered on, left out
  of "x of y done", and never "Next". For lessons after a unit's review that a learner may take or leave.
  `edugame check` says when `optional` or `review` isn't true or false.

### Changed

- The starter's CLAUDE.md (and the kit's own) says when to change the version: only in the first pull request
  after a release is published, never again before the next release; a significant update bumps the minor number,
  a smaller one only the patch. It used to say to bump it on every update, which made version numbers grow for no
  reason.

## 0.6.3

### What games need to do

- Nothing.

### New

- **HTML pages in content folders:** a content folder can hold `.html` files as well as `.json`. The build makes a
  script of each (`page.html.js`), so `EduGame.load("sites/en/index.html")` gives the page's text, even when the
  game is opened straight from its folder. Pages in a language's folder (`sites/fr/...`) stay out of builds
  without that language. Faya Digital Skills uses it for its pretend websites.

### Fixed

- `edugame preview` and the test page's server found no file whose name has accents or spaces (`Forêt.html`):
  they now read the %-encoded names browsers send.

## 0.6.2

### What games need to do

- Nothing. A game with a site menu gets the new settings below by copying the kit's `menu/menu.js` again
  (`edugame menu` adds a menu only where there's none). Singe Maps does, and drops its own changes to it.

### New

- **A package's short name on the menu:** `"menu": {"name": "menu.france"}` (a word in `lang/`) shows "France"
  rather than its title ("Singe Maps: France", which Kolibri shows).
- **The headings' order:** `pages.menu.headings` lists the headings in the order they show in each card
  (`["menu.europe", "menu.asia", ...]`), so packages no longer need to be kept together by heading in
  `edugame.json`. Headings it doesn't list come after; packages with no heading come first.
- **A picture that can't load is left out**, not shown as a broken image.
- Numbers run on in the order the menu shows the packages (card by card); "Next" still follows `edugame.json`.
- `edugame check` says when a menu heading or name isn't a word in the first language, or a package's `heading`,
  `name` or `picture` isn't text.
- **SINGE is now Singe Maps** in About's "More games", in each language's agreed name ("Cartes Singe" in French,
  "Mapas Singe" in Spanish and Portuguese). About shows every game there by its agreed name.

## 0.6.1

### What games need to do

- **Games that check whether a panel is open** should ask `EduGame.panelOpen()` (or `EduGame.panelOpen(e)` for a
  key or click) instead of looking for the kit's elements. LIT and FLAME looked for any `.eg-overlay` or
  `[role=dialog]` on the page; SINGE looks around the event's target for `.eg-overlay`, which works but relies on a
  class name of the kit's.
- Nothing else: with this version LIT's check works again unchanged (below).

### Fixes

- **The list of keys and About leave the page when they close**, as Options always has. They used to stay, hidden,
  so a game that looked for an open panel on the page found one for the rest of the visit: in LIT, after the ⌨
  list or About had been opened once, typing did nothing; in FLAME the computer keyboard stopped playing the piano.

### New

- **`EduGame.panelOpen(e)`**: true while a modal panel shows (Options, the list of keys, About, the save problem, a
  game's `EduGame.dialog`, anything with `aria-modal="true"`), or, given an event, when it came from inside a
  dialog. The kit's own keys (`addKeys`, `arrowNav`) use it too.

## 0.6.0

**Kolibri Games is now Edugame Hub** (github.com/togetherings/edugame-hub, version 0.3.0, game API 3), and the
kit is **Edugame Kit**. Edugame Hub also runs on its own, without Kolibri. The kit follows the hub's new names, with
no fallbacks for the old ones.

### What games need to do

- **Games that check `info.platform`:** the hub's games page is now `"edugame-hub"` (was `"kolibri-games"`). The
  starters' `WHERE` lists in `game.js` use the new name: change yours the same way.
- **Games whose own tests talk to the hub** (like a scoreboard check in a games-page test): the SDK is
  `window.EdugameHub` (was `KolibriGames`), the hub's package is `edugame-hub` (`pip install "edugame-hub @
  git+https://github.com/togetherings/edugame-hub"`, import `edugame_hub`) and its settings are `EDUGAME_HUB_*`.
- Nothing else: zips made with 0.6.0 have an `edugame-hub.json` (was `kolibri-game.json`) for Edugame Hub 0.3 or
  later, and `game.yml`'s `games-page` job installs Edugame Hub.

### Changed

- The helper finds the hub's SDK at `__edugame_hub__/sdk.js` and uses `window.EdugameHub`; its platform is
  `"edugame-hub"`. `Project.hub_manifest` writes `edugame-hub.json` with `requires_platform: ">=0.3"`.
- `edugame games-page-test` plays the game on Edugame Hub's games page (`edugame_hub`, `EDUGAME_HUB_PATH`).
- "Edugame" in all text: Edugame Kit, Edugame Hub, Edugame Template (the JavaScript object is still `EduGame`).

## 0.5.2

### What games need to do

- Nothing, usually. Two fixes found while moving FLAME to 0.5.1, menu settings FLAME needed, and help for keys and
  screen readers. A game whose menu was made by `edugame menu` before 0.5.2 gets the new menu by copying the kit's
  `menu/menu.js` again (`edugame menu` adds a menu only where there's none).
- A browser test that uses `testing.watch` now fails when two rows of `EduGame.addKeys` in use have the same key and
  the kit runs one of them: the warning names the key and the parts. Give one of them another key, or a `when` so
  they're never in use together.

### New

- **Reviews in the menu:** `{"review": true}` in a package's `config.menu` takes the whole row (always starting a
  row of its own), shows a ★ (or its own `mark`), and leaves it out of "x of y done".
- **"Next" follows on from the last package done:** the first one not done after it (or else the first one not done),
  a review too. Before, it was the first one not done, so a skipped lesson stayed "Next" however far a learner went.
- **Numbers per card:** `"numbers": "card"` in `pages.menu` numbers each card from 1, for games whose cards are units
  of lessons, and the number keys 1-9 open the packages in the card you're in (with the keyboard's focus, or else
  the one with "Next"). The default (`"game"`) counts on through every card, as before. `edugame check` allows only
  these two.
- **0 opens the package numbered 10**, in the starter menu and in `EduGame.arrowNav` with `numbers: true`.
- **`"number_keys": false`** in `pages.menu` turns the number keys off. A package's own `mark` already shows in place
  of its number (and it has no number key).
- **`"mark_keys": true`** in `pages.menu`: a mark of one letter or sign is a key too ("A" or "a" opens the package
  marked A). Off by default. `edugame check` says when two packages would share one, or a mark is a number key.
- **The starter menu's keys are in the list of keys** (⌨, `?` and `/`).
- **Warnings for a key in two places at once:** two rows of `EduGame.addKeys` in use (or a row and the kit's `?`
  and `/`) with the same key, where the kit runs one of them, so only the first runs. Rows without `run` on both
  sides are the game's to route (SINGE's arrows), so they aren't warned about. A console warning, which `edugame.testing`'s browser
  tests fail on, `EduGame.keyConflicts()`, and `testing.key_conflicts(where)`; `testing.check_keys_list` checks too.
- **`EduGame.prompt(el, {controls, urgent, text})`** for screen readers: reads a new question out, after a line
  `EduGame.say` is about to read, in one breath ("Right. Find Ghana"); `urgent: true` reads it at once and drops
  polite lines still waiting, for timed games; `controls` makes it the description of the text field or board the
  keys go to, so a screen reader's "where am I" key reads it again. ACCESSIBILITY.md now says how screen readers take
  keys for themselves, and what to do about it (a real text field for typing, `role="application"` where a game
  takes letters).
- A row of `EduGame.addKeys` can have a `label` function giving its text.

### Fixes

- **The About panel is about the whole game:** in a package's zip its title said "About" and the package's title
  ("About Half notes", one of FLAME's lessons). It's the game's title now ("About FLAME").
- **`edugame check` doesn't read other people's code for words:** files in a `vendor/` or `lib/` folder, and `.min.js`
  files, are libraries (FLAME's abcjs has `t("continue")` in it, which looked like a missing word).

## 0.5.1

### What games need to do

- Nothing, unless the game has Portuguese: its `pt` should now be as Portugal and the African countries write it,
  with any Brazilian words in `pt-BR` (SINGE does this). Fixes found while moving LIT, SINGE, and WICK to 0.5.0.

### Fixes

- **`edugame check`'s colour notes** took a dark-theme rule's background for the page's (LIT's
  `:root[data-theme=dark] .side-image { background: #fff }` made the whole dark page white, so most dark notes were
  wrong). Only a rule for the page itself (`body`, `html`, `:root`) sets it now.
- **The Title Case note** allows an agreed name to start a label with a capital ("Îles Britanniques : régions", where
  the name is "îles Britanniques"), as French and Spanish names that start with a small letter do.
- **The Title Case note in a regional file** (`pt-BR`, `en-GB`), which has only the words that differ, counts the
  names its base language uses in sentences too ("Caribe: Pequenas Antilhas").
- **The About panel's list of games** says "Kolibri, Moodle, and RACHEL", with the Oxford comma.

### Portuguese

- **The kit's Portuguese (`pt`) is now as Portugal and the African Lusophone countries write it** (the 1990 spelling
  agreement), addressed as tu like the French: "Transferir {game}", "Escolhe um idioma nas Opções". **`pt-BR`** has
  the words Brazil says differently ("Baixar {game}", "Escolha um idioma em Opções"), and the rest come from `pt`.
  More speakers follow Portugal's spelling across more countries (Angola, Mozambique, Guinea-Bissau, Cabo Verde, São
  Tomé and Príncipe, East Timor), and their devices (`pt-AO`, `pt-MZ` ...) fall back to `pt` on their own.
- Portuguese now has the save problem panel's words too (they were in English).
- The kit's words and agreed names look in the learner's language first, then its base language, then English, so a
  regional set like `pt-BR` only needs what differs.

## 0.5.0

### What games need to do

- **Nothing has to change**, but every game gets the new header (⌨ ⓘ ⚙), the About panel and the text size choice.
  Check them once in each game, in both themes and at the largest text size.
- **Words for About:** add `"about"` (a paragraph, or a list of them) and, if the game uses other people's work,
  `"credits"` (a list) to `lang/`. Without `about`, the panel shows the game's `description`.
- **Text size** scales the page's root font size: sizes in `rem` and `em` grow, sizes in `px` don't. Change a
  game's `font: 18px` to `font: 1.125rem` (the starters did).
- **Contrast:** run `edugame check` and fix what it notes (text 4.5:1, things to press 3:1 against the page), in
  both themes. For green and orange text use `var(--eg-good-text)` and `var(--eg-bad-text)`.
- **"Use it in your school" is now "Download {game}"** (`kit.get_title`). Games that changed the kit's word
  (LIT's "Use LIT in your school") should change theirs. In the dark theme the header's buttons are edged in the
  text's colour, unless the game sets `--eg-accent-dark`.
- **Draft languages** need no mark where learners choose them: take "(draft)" out of `_language.name` and keep
  `"_draft"` in the file (SINGE). SINGE's keyboard key names can come out of `_names`: the kit has them. FLAME's `edugame.json` can
  say MIT to match its LICENSE. WICK can stop excluding `LICENSE` from its zip.
- A game with its own copy of the starter menu (SINGE) can move to the kit's, which now has cards, headings,
  pictures and "Coming soon".

### The header and the About panel

- **The header's buttons are symbols only:** ⌨ (the list of keys), **ⓘ** (About, new) and **⚙** (Options, which
  was the word "Options"). Each has its name in the learner's language for screen readers and as a tooltip.
- **A symbol font in the helper** (`tools/symbol_font.py`): ⓘ ⚙ ⌨ ✓ ✔ ✗ ✘ ★ ☆ arrows ⇄ ⌂ ⏎ ⇧ ⌫, cut from Noto
  fonts (SIL Open Font License, `edugame/runtime/OFL.txt`), 5.5 KB inside `edugame.js`. Old phones without these
  symbols show them, newer ones don't swap in coloured emoji, and they take the text's colour. Games can use it
  with `class="eg-symbol"`.
- **About (ⓘ, or `EduGame.openAbout()`):** the game's `about` words, its `credits`, its version, licence and
  authors (edugame.json), "Made with EduGame Kit", and for togetherings' games (ids starting
  `org.togetherings.`, or `"about": {"more_games": true}`), the other games with a line about each. On the website
  and in the standalone copy they're links; in a zip (Kolibri, Moodle, RACHEL), where the game runs offline and
  can't open links, their addresses are written out.

### Accessibility

- **High contrast by default where it matters:** the kit's panels, the starters, the starter menu and the examples
  reach 4.5:1 for text and 3:1 for the edges of things to press, in both themes. New colours for text:
  `--eg-good-text` and `--eg-bad-text` (darker in light, lighter in dark).
- **`edugame check` notes colours that may be hard to see** in either theme (`edugame/contrast.py`): text under
  4.5:1 against its background or the page's, things to press whose edge and fill are both under 3:1 against the
  page, and the game's `color` as the header's edge and under white text. It reads the CSS only.
- **Text size** in Options: Normal, Larger, Largest (118.75% and 137.5%), kept on the device like the theme
  (`EduGame.textSize()`, the `textsizechange` event). The kit's panels grow with it.
- A game's own styles for `input` no longer reach the radio buttons in the kit's panels.

### Languages

- **Review spreadsheets** (`edugame review`): one CSV per language (File, Key, English, Translation, Suggestion,
  Note for translators) for a language expert to open in any spreadsheet program, covering the game's words, its
  content's translations and, where the kit lacks the language, the kit's own words. `--check` for the Build
  workflow, `--drafts` for drafts only.
- **Putting a review back:** `edugame review my-game --apply es.csv` writes each Suggestion (or a changed
  Translation) into its file, after checking it keeps every `{name}` and its `**` pairs, and lists the rows it
  left. Running it twice with the same spreadsheet changes nothing.
- **Drafts:** `"_draft"` in a language file marks a draft for the people working on the game: `edugame check`
  lists drafts, and learners see nothing.
- **Agreed names:** one list of words with one name in each language, which keep their capitals: the kit's keys,
  languages, keyboards, and games and apps, and a game's own in `_names`, in groups in the default language
  (`{"Places": ["Sierra Leone"]}`) and as each language's name in the others (`{"Ivory Coast": "Côte d'Ivoire"}`).
  `EduGame.name("English")` is anglais in French; `EduGame.keyName("Enter")` is Entrée in French ... (a row of the
  list of keys with no `label` is named from its keys). The review spreadsheet has a row for each name, and
  `edugame check` notes a translation that words an agreed name its own way (short words in square
  brackets, like LIT's `[Backspace]`, are left alone). A key's name is what's printed on it when it has words, or
  else the name manuals use (Retour arrière for ←); a game can change any of them in its `_names`. A plain `_names` list still works.
- **The Title Case note knows French, Spanish and Portuguese** too, and leaves each language's agreed names alone.
- **Fonts for other scripts** (`edugame fonts`): cuts a font (Noto Sans JP, Arabic ...) to the characters the
  game's text uses and writes `fonts/<name>.woff2` with `fonts/fonts.css`; `--check` notices new characters.
  From SINGE's `tools/cjk_fonts.py`. Needs `fonttools`.

### Menu

- **Cards, headings, pictures and "Coming soon"** in the starter menu (`edugame menu`), from SINGE's: packages can
  have a `group` (any name: a card of its own titled by the word `menu.<group>_heading`, with its own "x of y done";
  `pages.menu.groups` can change the cards' order, title word and count), a `heading` inside it
  (one package alone under a heading takes the whole row), and a `picture` (a flag) in place of the number;
  `pages.menu.soon` lists greyed-out "Coming soon" lines. `edugame check` checks each card has its title word and that the packages
  named are there. In each button the text starts at the top and the circle or picture sits in the middle.

### Wording

- "Use it in your school" is now **"Download {game}"** (the site's section, the starter README, the front page),
  and the save problem panel no longer says "ask your teacher": anyone can use these games, at school or not.

### Also

- `edugame check`'s Title Case note leaves keyboard keys alone ("Tab or Arrows", "Page Up"), found on SINGE's list
  of keys (they're the agreed names' Keys group).
- **The starters' licence is MIT** (it was CC BY 4.0, picked without a reason when the kit began), like every
  togetherings game and the kit's examples. `edugame new` writes the matching MIT `LICENSE` file (with the year and
  the authors), and it goes in the zips: MIT asks for the notice to go with every copy. MAKING_GAMES.md has a
  section on licences, including Kolibri Studio's nearest choice to MIT, CC BY.

## 0.4.0

### What games need to do

- **Copy three things from the starter's `build.yml`** (Dependabot only moves the `@v...`; see "Moving to 0.4.0" in
  docs/UPDATING.md): `push:` only for `main`, so pull requests no longer run every check twice; the
  `concurrency:` section, so a newer push stops the older run; and `games-page: true`, to play the game on the
  Kolibri Games games page too.
- A game with many packages can add `kolibri-jobs: N` to play them in N jobs at once.
- A game with its own browser job (Sparkle, Bobo na Mi) can move it to the `browser-tests:` input, and its test
  to `edugame.testing` (`open_game`, `watch`, `saved`, `fits`, `play_steps`).
- Nothing else: a pull request that changes only documents now skips the slow checks by itself, and pull requests
  that change only some packages play only those.

### Checks (game.yml and the kit's own)

- **What changed:** a first job looks at a pull request's files. When they're all documents (`*.md`, `docs/`,
  `LICENSE`, `NOTICE`, `.github/dependabot.yml`: the `skip-for` input; `""` never skips), the Browser, Real Kolibri
  and Games page jobs are skipped; Build still runs, and **Checks passed** passes, so the ruleset doesn't change.
  `edugame changes --files changed.txt` does the deciding (it prints `game=true` or `game=false`).
- **Only the packages a pull request changes** are played in Kolibri (`kolibri-changed-only`, on by default): a
  change to a map or a lesson plays that package; a change shared by every package (the game's code, words,
  `edugame.json`, the play steps, the workflows) plays them as `kolibri-packages` says, as do changes to `main`
  and releases. `edugame kolibri-test --only-changed changed.txt`.
- **Several Kolibri jobs at once:** `kolibri-jobs: 3` splits the packages into three parts
  (`edugame kolibri-test --part 2/3`), shown as "Real Kolibri (2 of 3)".
- **Games page:** `games-page: true` plays the game's `tests/kolibri_play.py` on the Kolibri Games games page
  (`edugame games-page-test`): the save helper must use the plugin, the save must come back, and after a finished
  round of a Scored Game the learner must be on a scoreboard. Play steps get `game.where` ("kolibri",
  "games-page" or "test-page"). Number Hunt's play steps check its "already played" message there.
- Every job has a time limit (`timeout-minutes`), and pip's and Playwright's downloads are cached.
- The kit's own Tests workflow: the same "What changed" job (the unit tests always run), a newer push to a pull
  request stops the older run, and its Game workflow job plays Number Hunt on the games page.

### Browser tests

- **The test page says when the game is ready:** `<body data-game="open">` once the game it opened last has
  loaded ("opening", "closing" before). Each control reopens the game, and "Delete the save" only after the game
  has closed, so a test that clicked straight after changing them could click in a page on its way out (WICK's
  test failed now and then this way).
- **`edugame.testing`** has the parts of a browser test: `serve(folder)`, `watch(page_or_context)` (errors, and
  warnings but the test page's sandbox one), `open_game(page, base, mode, lang, kolibri, fresh)` (waits for the
  game), `saved(page, id)`, `fits(frame)` and `play_steps(page, base, folder)` (the Kolibri play steps on the test
  page first).
- **The starters have `tests/e2e_browser.py`:** every language opens and fits a phone, the play steps work, and
  the browser shows no errors. The starter's `build.yml` runs it (`browser-tests:`).

### Starters (`edugame new`)

- **Repository files:** `README.md` (starting with **Play it**, the game's web page, and **Download it for your
  school**, its latest release; `--repo owner/name` fills them in), `CHANGELOG.md` (from `## 0.1.0`), `CLAUDE.md`
  (the rules a game runs under), and `.gitignore`. `edugame.json`'s `exclude` keeps them, the tests and
  screenshots out of the zips. `edugame new --github` lists the repository's settings to make once (Pages,
  automatically delete head branches, the `protect-main.json` ruleset); so does the README.
- **The Scored Game starter has levels:** sums to 10, 20 and 100, each its own scoreboard, with a total board.
  The three screens most Scored Games need: the levels (best result, ✓ once passed, **Next** on the first not
  passed), a round, and the result (**Next level** only after a pass, **Play again**, **Levels**; "That's your
  best yet!" only when an earlier result was beaten). A round below the pass mark (8 of 10) isn't kept.
- **Help that steps back:** `EduGame.addHelpOption()` adds **Help: Until I know it / Always / Never** to Options
  (kept with the learner; words in English, French, Spanish and Portuguese), and `EduGame.helpOn(known)` says
  whether to show it. The Scored Game starter shows a hint until a level's best has 9 right.
- **Style:** the starters' `style.css` lists the kit's colour-blind-safe colours (Okabe-Ito: `--eg-good`,
  `--eg-bad` ...) with a dark theme; their `lang/en.json` has the writing style (`_style`): sentence case for
  everything players see, plain words, active voice, and the Oxford comma. `edugame check` notes English words
  in Title Case ("Play Again"); names keep their capitals (`_names` in the lang file, language names, and
  words the file capitalises in its sentences).

### Docs

- MAKING_GAMES.md: the starters, the words players see, browser tests, and "0 is a value" (WICK's 12 o'clock
  button did nothing because 12 o'clock was time 0).
- platforms/KOLIBRI.md: testing on the games page, many packages, documents-only pull requests, and Kolibri's
  "Resource completed" window, which covers the game after a round that completes it (play steps must stop
  there).
- HELPER.md: help that steps back. UPDATING.md: moving to 0.4.0. GITHUB_PAGES.md: the README's link and the
  repository's settings.

## 0.3.12

### What games need to do

- **The offline copy is now the standalone copy**: `<game>-standalone-<version>.zip`, whatever `pages.menu.offline`
  says. That setting does nothing now, so you can remove it from `edugame.json` (it's still allowed). If a page of
  your own reads `EduGame.site().links.offline`, it still works; `links.standalone` is the new name.
- If your `lang/` files change the word `kit.get_offline`, rename it `kit.get_standalone`.
- If a game has a language with packages of its own, list it in `separate_languages` (below).

### Changes

- **The standalone copy** (was "the offline copy"): the site in one zip, to use without Kolibri or another learning
  system, is always named `<game>-standalone-<version>.zip`, so every game's release reads the same way:
  `<game>-all-languages-...`, `<game>-<language>-...` and `<game>-standalone-...`. "Use it in your school" says
  "To use it without Kolibri or the internet, download ..." (the word `kit.get_standalone`), and now always
  names the file when the game has a menu, since `edugame bundle` always makes it.
- **Separate languages**: `"separate_languages": ["en-gallium"]` in `edugame.json` is for a language that has packages
  of its own, never offered for the others (LIT's Gallium keyboard). A package without `languages` is in every
  language but those; the all-languages bundle leaves them out, so they have only their own bundle; and on the site
  `EduGame.site().languages` marks them `separate`, so the starter menu never suggests one for another language's
  packages, or the other way round. `edugame check` makes sure each is one of the game's languages, not the
  default, and listed by some package.

## 0.3.11

### What games need to do

- Nothing.

### Changes

- **Fixed: `edugame kolibri-test` broke its own Kolibri when it played four or more packages.** It read and damaged
  the learner's record by starting a second Kolibri (`kolibri manage shell`) while the first was running; each one
  culls the process cache they share as it starts, and after a dozen of those the running Kolibri found its cache
  "malformed" and answered Learn with errors (500), so the fourth package's "no errors on the page" check failed,
  whatever the package (SINGE, with Asia as its fourth). The record is now read and damaged straight in Kolibri's
  database (`read_record` and `damage_record` in `kolibri_test.py`, with sqlite3), so no second Kolibri runs while it
  plays. `edugame/kolibri/read_record.py` and `damage_record.py` are gone; `setup_channel.py` still runs inside
  Kolibri, before it starts.

## 0.3.10

### What games need to do

- Nothing. The header's Options button is now inside `<div class="eg-buttons">`: a game whose own CSS styles
  `.eg-header > button` should style `.eg-header .eg-options-button` instead.

### Changes

- **`EduGame.addKeys`: a game's list of keys.** A game describes its keys in parts; the kit puts a ⌨ button
  beside Options, opens the list of keys with it and with `?` and `/` (lined up, a heading per part when more than
  one is in use, a row only where it applies), runs the keys given a `run`, matches digits by their place on the
  keyboard (for French keyboards), and shows a line of help the first time a key is pressed. Also
  `EduGame.openKeys()`, `closeKeys()`, `keysOpen()` and `showKeyHint(word)`. New kit words: `kit.keys_button`,
  `kit.keys_title`, `kit.keys_help`, `kit.keys_help_does`, `kit.keys_close` (in English, French, Spanish and
  Portuguese).
- **Colour starting points** in the kit's styles: `--eg-good`, `--eg-retry`, `--eg-bad` (Okabe-Ito), the pointing
  outline (`--eg-point`, `--eg-point-edge`, `.eg-point`, `.eg-point-edge`, `.eg-point-band`), `.eg-flash` (stops
  under "reduce motion") and `.eg-sr-only`.
- **Hover on the kit's buttons**: Options, the link to the menu and the Options panel's buttons fill with the accent
  colour on hover and with the keyboard alike, and a choice in the panel is shaded on hover.
- **`edugame.testing`**: checks for a game's browser test: the list of keys (`check_keys_list`) and any panel
  (`check_panel`: it has the keyboard, keeps it, closes with Escape and gives it back).
- docs/ACCESSIBILITY.md covers all of these.

## 0.3.9

### What games need to do

- Nothing. A game that made its menu with `edugame menu` before this release can add its keys with one line in
  its `menu/menu.js`: `EduGame.arrowNav(el("egMenuList"), ".eg-menu-item", { numbers: true, start: ".next" });`
  (and give each package button its `data-number`, as `edugame/templates/menu/menu/menu.js` does).

### Changes

- **docs/ACCESSIBILITY.md**: what the kit does and what a game must do for keyboard play, screen readers, colour
  blindness, motion and touch, with colour-blind-friendly palettes (Okabe-Ito, and Paul Tol's bright, vibrant,
  muted, light and high contrast, with every colour) and SINGE's colours as an example.
- **`EduGame.say(text)`**: screen readers read the text out (a hidden live region).
- **`EduGame.dialog(el, {close, focus})`**: a panel that holds the keyboard while it's open (Tab stays inside,
  Escape and its backdrop close it) and gives it back to whatever had it.
- **`EduGame.arrowNav(container, selector, {numbers, start})`**: the arrow keys move between buttons in a grid
  (to the nearest one that way), Home and End to the first and last, and 1-9 press numbered buttons.
- **Options: Enter on a choice applies**, as in most dialogs. Before, Enter did nothing until Apply had the keyboard.
- **The starter menu's keys**: the arrow keys go to the nearest package in that direction (from nowhere, to "Next"),
  Home and End to the first and last, and 1-9 open the package with that number. Tab and Enter work as before.

## 0.3.8

### What games need to do

- Nothing. Games used in learning systems should take this release.

### Changes

- **Fixed: a learner could get another learner's progress on a shared computer.** When a learning system's SCORM
  connection turned up late (more than 1.5 seconds after the game opened), the helper had started saving in the
  browser, and then copied everything the browser had kept into a learner with nothing saved yet, including what a
  previous learner left there. Now only what changed since the page opened goes across: the learner's own play
  while the connection was late. Found by a review of SINGE.

## 0.3.7

### What games need to do

- Nothing. A game with packages can add a menu with `edugame menu`, and a menu page can show "Use it in your
  school" with `<section data-eg="get"></section>`.

### Changes

- **`edugame menu`**: adds a starter menu (`menu.html` and `menu/`) to a game with packages and names it in
  `edugame.json`'s `pages.menu`. It lists the packages as buttons (a tick once done, the next one highlighted),
  "3 of 8 done", and "Use it in your school". A package's `config.menu` can make it take a whole row (`wide`), leave it
  out of the count (`count: false`) or show a mark in place of its number (`mark`).
- **"Use it in your school" from the helper**: an element with `data-eg="get"` on a site's page gets the download
  links, what the zips work in, the offline copy and the game's code, in the page's language (`kit.get_*` words in
  English, French, Spanish and Portuguese; games can change them).
- **`EduGame.site().links`**: the latest release and the code on GitHub (with `--repo`: `game-pages.yml` already gives
  it, and `game.yml` now gives it to `edugame bundle` for the offline copy), and the offline copy's file name.
- **`EduGame.site().packages[].done`**: a package is done once its page called `EduGame.complete()` (kept in the
  site's shared save).
- New kit words: `kit.menu_heading`, `kit.menu_done`, `kit.menu_next`, `kit.menu_more` and `kit.get_*`.

## 0.3.6

### What games need to do

- Nothing. Games with a menu page (`pages.menu`) should take this release: with 0.3.5 their GitHub Pages
  workflow never finished.

### Changes

- **Fixed: a site with a menu copied itself into itself.** `game-pages.yml` runs `edugame pages . -o _site`,
  so for a game at the repository's top the site was written inside the game's folder, and each page built
  after the first took the pages already written as game files (LIT's site reached gigabytes until the runner
  stopped). `edugame pages` now builds in a folder of its own and moves the site into place, and a `_site`
  folder is never part of a game (like `dist` and `bundles`).

## 0.3.5

### What games need to do

- Nothing. A game with packages can now have a site with its own menu page, and each package in
  each language at its own address (docs/platforms/GITHUB_PAGES.md, "A site with a menu").

### Changes

- **A site with a menu, for games with packages.** With `"pages": {"menu": {"page": "menu.html"}}`
  in `edugame.json`, `edugame pages` makes the menu in each language (`/en/`), each package in each
  language (`/en/lesson-03/`, `/en-gb/lesson-03/`), a bare address that goes to the menu in the
  visitor's language, and redirects from the old `play/<package>/` addresses. The menu page and the
  files it alone uses (`files`) are never in a zip.
- **The offline copy of the site**: `edugame bundle` also makes `<game>-<offline>-<version>.zip`
  (`"offline": "all-lessons"`), one page that shows every package at `#en/lesson-03`, since pages
  opened from a folder can't share a save in every browser. `release-bundles` attaches it.
- **The helper on a site's pages**: `EduGame.site()` (where the other pages are; `null` in a zip)
  and `EduGame.goTo(url)`. The header gets a link back to the menu (the word `kit.menu`), Options'
  language goes to the same package (or the menu) in that language, and each page has its own title.
- **Tests**: `tests/test_site.py`, and the browser test plays a site and its offline copy.
- **Docs:** docs/LANGUAGES.md gives `es-la` as the example code for Latin American Spanish (LIT's
  code), not `es-419`.

## 0.3.4

### What games need to do

- Nothing. Games with `release-bundles: true` should take this release before their next release.

### Changes

- **Fixed: bundles made inside the game's folder ended up inside each other.** The Build workflow
  runs `edugame bundle . -o bundles`, and each package zip made after the first bundle took the
  bundles already written as game files (LIT's Spanish bundle came to 16 MB, not 130 KB). A
  `bundles` folder is now never part of a game (like `dist`), and every package's zip is made
  before any bundle is written.

## 0.3.3

### What games need to do

- Nothing. A game with packages can attach a few bundles to its releases instead of every
  package's zip: `with: release-bundles: true` in `.github/workflows/build.yml`.

### Changes

- **`edugame bundle`**: for a game with packages, zips of zips for releases: one with every
  package's zip in every language (`<game>-all-languages-<version>.zip`), and one for each language
  with the packages that have it (`<game>-<language>-<version>.zip`), each with a README.txt
  listing its zips. (LIT will have 15 lessons or more in several languages: 75 files a release.)
- **`game.yml`**: a `release-bundles` input. The Build job also makes the bundles (in the run's
  Artifacts, release-bundles) and attaches them to a release instead of the separate zips.
- **Docs:** Chromium warns about the test page's sandboxed frame on every page; browser tests that
  fail on console warnings should skip that one (docs/HELPER.md). (Found running LIT's browser test
  through `browser-tests`.)

## 0.3.2

### What games need to do

- **Games with packages** (one zip per lesson, map or level pack): nothing, but the Real Kolibri
  job now plays every package's zip, which takes a few minutes each. To play fewer, add
  `kolibri-packages: 1` (or another number) to `with:` in `.github/workflows/build.yml`. Play steps
  (`tests/kolibri_play.py`) can see which package is playing in `game.package`.
- A game that builds one zip per language on its releases can now say so to `game.yml`:
  `with: each-language: true`. A game with its own browser tests (Playwright) can run them with
  the same kit release: `browser-tests: python -m tests.e2e_browser`, instead of a job of its own.
- A game that shows a scoreboard with `EduGame.scoreboard({board})` should check the answer's
  `board` (below).

### Changes

- **`edugame kolibri-test` plays a game with packages as its packages.** It used to build the game
  without a package, so the zip it played left out every package's own files: for LIT, a lesson
  with no lesson in it; for SINGE, a map game with no maps. It still "passed" without play steps.
  Now each package's zip gets a channel of its own in the same throwaway Kolibri, and each is
  played in turn: `--packages all` (the default), `--packages N` for the first N, or `--package ID`.
  (Found moving LIT to the kit's workflows.)
- **`game.yml`**: a `kolibri-packages` input (`"all"` by default, or a number); an
  `each-language` input: the Build job also makes one zip per language, and attaches them to a
  release with the others; and a `browser-tests` input: a **Browser** job runs the game's own
  browser tests with this kit release, Playwright and Chromium (screenshots/ in its Artifacts).
- **Docs:** a scoreboard for each language, with `scoring.boards` (docs/SCORING.md), and
  `EduGame.scoreboard({board})` answering with another board's scoreboard when the one asked for is
  empty on the Kolibri Games games page (docs/HELPER.md). Sparkle's scoring in the tests' `EXISTING` and
  in SCORING.md is now Sparkle 0.2.0's: a board for each language. (Found while moving Sparkle to the
  kit and adding French.)

## 0.3.1

### What games need to do

- Nothing.

### Changes

- **Test page:** **Delete the save** and **Damage the save** close the game first. A game that saves as it
  closes (on `leave`) used to write its save back straight after, so the save wasn't deleted or damaged.
  (Found while trying Plenty Heaps' message for a damaged save.)

## 0.3.0

### What games need to do

- **Once, to get kit updates as pull requests:** replace `.github/workflows/build.yml` and `pages.yml`
  with the starter's, which call the kit's workflows at this release, and add `.github/dependabot.yml`.
  See docs/UPDATING.md. From then on, Dependabot opens a pull request in the game for each kit release.
- **Save as the learner plays**, not only when the page closes: in Kolibri Learn a save made as the page
  closes is lost (below). Games that save after every step need nothing.
- Add `tests/kolibri_play.py` so the real-Kolibri test checks the game's saving (docs/platforms/KOLIBRI.md).
- **A game with its own save format** should check it when it loads, and never save over one it couldn't read
  without asking the learner (docs/HELPER.md, "When a save can't be read"). The kit now does this for its record.

### Changes

- **A save that can't be read is never written over.** When what the platform kept is damaged (not
  JSON) or from a newer version of the game, the helper used to treat it as no save, and the game's
  first save replaced it. Now `ready()` says `saveProblem` ("unreadable" or "newer"), nothing is saved
  over it, and the helper asks the learner (Play without saving, or Start over), unless the game shows
  its own message with `EduGame.on("saveproblem")` and `EduGame.startOver()`. The test page has a
  **Damage the save** button, and `edugame kolibri-test` checks a damaged save survives in a real
  Kolibri. (Found while looking at saving in Plenty Heaps.)
- **Kit updates reach games as pull requests.** Games' workflows now call the kit's own
  `.github/workflows/game.yml` (check, build, real Kolibri) and `game-pages.yml` (GitHub Pages) at a kit
  release (`@v0.3.0`), and the starter has a `.github/dependabot.yml`, so Dependabot opens a pull request
  in each game when the kit has a new release, with the game's checks run on it. docs/UPDATING.md says
  how, and how to move a game made earlier. `tools/bump_version.py` changes the version everywhere it's
  named. The template repository is now updated when a kit release is published, not on every change
  to main.
- **Languages:** the kit's own words (the Options panel) are no longer in Kiswahili; they're in English,
  French, Spanish and Portuguese.
- **GitHub actions on Node.js 24:** actions/checkout v7, setup-python v7, upload-artifact v7,
  upload-pages-artifact v5 and deploy-pages v5, in the kit's workflows and the starter's (GitHub stops
  running actions on Node.js 20). Dependabot keeps them up to date in the kit too.
- **Kolibri:** a game that isn't finished on the learner's first visit now shows as started. The
  helper sets `incomplete` when the game opens, but only if the status read "not attempted"; Kolibri
  answers "" for a status not set yet, so nothing was set. The test page's Kolibri box now answers
  like Kolibri. (Found by the real-Kolibri test in Bobo na Mi, the first game that isn't finished on
  its first visit.)
- **GitHub Pages:** the front page's "Play in" links name each language in itself ("English ·
  Français"), not by the game's title in that language, which many games keep the same in every
  language (they all read "Bobo na Mi"). (Found while putting Bobo na Mi on GitHub Pages.)
- **Docs:** in Kolibri Learn, a save made as the page closes (`pagehide`, `EduGame.on("leave")`) never
  arrives: Kolibri stops listening before it closes the game's page. HELPER.md and KOLIBRI.md now say
  to save as the learner plays. (Found by the real-Kolibri test in Plenty Heaps.)
- **SCORM:** the helper sets `cmi.core.exit` to `suspend`, so learning systems keep the save for next
  time (Moodle and others may start a fresh attempt without it).
- **Saving as the page closes:** a new event, `EduGame.on("leave", fn)`, runs when the page closes,
  before the helper ends the SCORM session, so the game's last save arrives. Once the helper is ready,
  `EduGame.save()` writes at once instead of after a Promise step. Saves after the session has ended
  are refused with a clear message. The test page now refuses saves after `LMSFinish`, like learning
  systems do.
- **`edugame kolibri-test`** plays a game in a real Kolibri: it adds the zip to a channel in a
  throwaway Kolibri, opens it in Learn as a learner, and checks the save reaches Kolibri, fits
  SCORM 1.2, comes back on the next visit, and that the resource counts as done when it should.
  The game's play steps go in `tests/kolibri_play.py` (never put in the zip). See
  docs/platforms/KOLIBRI.md.
- The starters come with play steps, and the starter's Build workflow has a **Real Kolibri** job
  (so the jobs are now **Build**, **Real Kolibri** and **Checks passed**). The kit's own tests play
  both starters and Number Hunt in a real Kolibri.
- **Forms work in Kolibri.** Kolibri's sandboxed frame never submits forms, so in Learn the
  Scored starter and Number Hunt couldn't take an answer (found by the new test). The helper now
  sends forms' `submit` events itself, on every platform. The test page's frame is sandboxed as
  Kolibri's is, so `edugame preview` shows problems like this.

## 0.2.0

- **Rulesets** for game repositories in `docs/rulesets/`: one for repositories with code (pull requests only, and
  the check **Checks passed** must pass), one for repositories a workflow writes to. The kit's tests and the
  starter's Build workflow have a **Checks passed** job, so new games fit the ruleset from the start.

- **Options:** the helper adds a header with the game's title and an Options button (only the
  button on the Kolibri Games games page). The panel lays over the game: Appearance (light, dark or
  auto, as `data-theme` on the page), Language (each in its own name), and options of the game's
  own (`EduGame.addOption`). Appearance and options show at once; the language changes on Apply;
  Back puts things back.
- **Languages:** the learner's choice is kept in their save, and comes before `?lang=`, the
  platform's language (Kolibri's, from the Kolibri Games plugin), the browser's and the default.
  Lang files take lists of paragraphs, plural sets, `_language` (the language's own name and
  direction) and `_notes` for translators. A regional file (`en-GB`) only needs the words that
  differ. New calls: `lines`, `number`, `language`, `languages`, `setLanguage`, `on("languagechange")`.
- **Content:** folders listed under `content` are built into small scripts the game loads when it
  needs them (`EduGame.load`, `EduGame.loadLanguage`), as translations or as editions. The build
  lists the files it put in, so the helper never asks for one that isn't there.
- **Packages:** several zips from one folder (`packages`, `package_files`), with `edugame build
  --package`, `--lang` and `--each-language`. The GitHub Pages site lists every package.
- `exclude` in `edugame.json` leaves files out of the game (tools, notes).
- `edugame check` lists words the code uses that the lang files don't have.
- The templates and examples use the header, the theme and translated words throughout. Memory
  Match has an option of its own.
- Guide: docs/LANGUAGES.md (it replaces TRANSLATING.md).
- **Template repository:** github.com/togetherings/edugame-template, made from the saved starter and kept up to
  date by a workflow, for making a game without installing anything.
- `edugame new --github` also adds a Build workflow: it checks the game, keeps the zips from each push, and attaches
  them to each release.

## 0.1.0

First version.

- **Saved Games and Scored Games**, made from a folder with `edugame.json`, `lang/` and web files.
- **The save helper** (`edugame.js`): saves progress and scores on the Kolibri Games games page
  (through its SDK), in SCORM 1.2 learning systems (Kolibri channels, Moodle and others), in
  Sugarizer's Journal (with sugar-web) or in the browser. Inside a frame it waits for a late SCORM
  connection, as Kolibri's can be.
- **Scores of every kind** (docs/SCORING.md): one score, or several `fields` each ranked its own
  way (`rank_by`: the first ranks, the next ones break ties), with or without a time; the first,
  best or latest round, or every round added up (`counts`); rounds that aren't passed; and levels,
  each with its own result and Kolibri Games scoreboard, plus a total scoreboard. The kit can
  describe the scoring of Lessons In Typing, Studies In Geography and Sparkle.
- **Kolibri gets no score** (it would read one as how much is done): only the status, `incomplete`
  then `passed`. Other learning systems get a 0-100 grade when `scoring.grade` says how.
- **The build tool** (`edugame`): `new`, `check`, `preview`, `build` and `translate`. `build`
  makes the universal zip (Kolibri, Kolibri Games, SCORM 1.2, RACHEL), and with `--sugarizer` and
  `--zim` a Sugarizer activity and a ZIM file for Kiwix.
- **Translations:** every game lists its languages; the helper picks the learner's language and
  fills in `data-t` text, and sets right-to-left for Arabic, Persian, Hebrew and Urdu.
- **The test page:** plays a game as a learning system or a website and shows what it saves.
- Templates for both kinds, and two examples moved from Kolibri Games: Number Hunt and Memory
  Match, now in English and French.
- **GitHub Pages:** `edugame pages` makes a site with a front page and the game, and
  `edugame new --github` adds a workflow that publishes it. Visits and rounds can be counted with
  GoatCounter (no cookies), only on the site, never in the zips. The kit publishes Number Hunt.
- Guides for Kolibri, Moodle, RACHEL, Sugarizer, Kiwix, GitHub Pages and other learning systems,
  and the plan for LTI 1.3.
