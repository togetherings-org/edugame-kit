# Notes for working on this repository

- This is **Edugame Kit**; the games page with scoreboards is **Edugame Hub** (was Kolibri Games until hub 0.3.0 /
  kit 0.6.0). Write "Edugame" in all text; the helper's JavaScript object stays `EduGame`. The hub's names that games
  meet: `__edugame_hub__/sdk.js`, `window.EdugameHub`, platform `"edugame-hub"`, `edugame-hub.json`.

- `edugame/` is the kit: `runtime/edugame.js` (the save helper every game loads), `runtime/test.html`
  (the test page), `project.py` (reads edugame.json and lang/), `platforms.py` (each platform's
  files), `build.py`, `cli.py` (the `edugame` command), `templates/` (`edugame new`).
- Standard library only in Python (libzim is optional, for ZIM files). The helper is plain ES5-style
  JavaScript with Promises, for old phones: no build step, no libraries.
- The bold look (docs/LOOK.md) is optional: `look.py` reads `"look"` in edugame.json, and the build adds `runtime/look.js` and
  `look.css` to `edugame.js` only for a game that chooses it (`look-menu.css` only on the website). **A game that doesn't
  choose it must build to the same files as without the look** (a test checks): never put any of it in `edugame.js`.
  `examples/quick-sums` works in both styles.
- **Fonts for reading** (docs/FONTS.md) are optional too: `textfonts.py` reads `"fonts"`, and the build adds `runtime/fonts.js` to
  `edugame.js` and the files a game's words need from `runtime/fonts/` (made by `tools/text_fonts.py`, never by hand).
- Scoring is in `scoring.py` (edugame.json's `scoring`: short form, or fields + rank_by + counts +
  boards + grade). The helper saves each board as a list of the fields' values in `fields` order
  ({"_v": 1, "_save": ..., "main": [...]}), which Edugame Hub reads (its `scoring.py`, `ranking.py`,
  `channel.py`). Change both together. `Project.hub_manifest` must pass the plugin's
  `manifest.validate` (a test checks, when edugame-hub is installed).
- Never send a score to Kolibri itself (it reads SCORM score.raw as how much is done). In Kolibri
  the helper only sets status `incomplete`, then `passed` (never `completed`).
- The kit must be able to score every existing game (Lit Typing, Singe Maps, Sparkle: `EXISTING` in
  tests/test_project.py). Bobo na Mi will be a Saved Game.
- Only Saved and Scored Games are made with the kit. Server Games belong to Edugame Hub (togetherings-org/edugame-hub).
- Examples (`examples/`) and templates must stay fully translated (a test checks).
- Agreed names (keys, languages, games: one name per language) are `KIT_NAMES` in `edugame.js`, plain JSON between
  `/* <names> */` markers that `project.kit_names()` reads; games add theirs in `_names`.
- **Translations** (docs/LANGUAGES.md, "The standard for every game"): every language has its spreadsheet for translators, and one no
  fluent speaker has checked is a `"_draft"`, which players never see. The kit's own are `docs/translations/`: run
  `python tools/kit_translations.py` after changing `KIT_WORDS`, `KIT_NAMES`, or a starter's or example's words (a test checks). New kit
  words need French too, never another new language without the owner's permission.
- Words live in `lang/<code>.json` (with `_language` and `_notes`), content in the folders under
  `content`, settings in edugame.json: docs/LANGUAGES.md. The helper owns the language choice, the
  header and the Options panel; games don't add their own title or settings page.
- The template repository (togetherings-org/edugame-template) is generated from `edugame/templates/` by
  `tools/make_template_repo.py` and pushed by the `Template repository` workflow: change the starter here, not there.
- Tests: `python -m pytest`; `python -m tests.e2e_browser` (Playwright; plays on the Edugame Hub
  games page too when edugame-hub is installed).
- Games call the kit's `.github/workflows/game.yml` and `game-pages.yml` (and `game-quick.yml` on a `develop`
  branch, docs/DEVELOP.md) at a release (`@vX.Y.Z`), and
  Dependabot moves them on (docs/UPDATING.md). Those workflows' `KIT_REF` and the starter's `@v...` must
  equal `v` + `__version__` (a test checks): change all of them with `python tools/bump_version.py X.Y.Z`.
  A `.games.md` change note says what games must change themselves.
- **This project's `status` issue has only its version, what's next, and what's done**, in under 2,000 characters.
  Anything still to do gets its own issue, and reference goes in `docs/` (togetherings-org/plans' README, "Current
  progress").
- **New issues** get the labels in togetherings-org/plans' README: `planned` or `idea`, `from-owner` or `from-claude`,
  and a kind when one fits (`bug`, `accessibility`, `translation`, `documentation`, `help wanted`).
- **Test pictures never go in the repository or a zip** (`screenshots/`, `kolibri-screenshots/`, `games-page-screenshots/`).
- **The version changes only in the first pull request after a release is published** (check the latest release),
  never again before the next one: a significant change bumps the minor number, a smaller one only the patch
  (`tools/bump_version.py X.Y.Z`, which also joins the released notes into CHANGELOG.md). Releases are published by a person, from
  the draft that GitHub keeps ready; the Release workflow builds and attaches the files. Claude sessions can't create tags or releases.
- **What a pull request changes goes in files of its own in `changes/`**, never in CHANGELOG.md: `my-change.new.md` (plain words for anyone),
  `.games.md` (what games need to do), and `.change.md` (the details). docs/RELEASING.md; `notes.py`.
- **One pull request for each feature**, from `main`. If it conflicts with another open one, merge that one's branch into the newer one, fix it,
  and say "Includes #N" at the top of its description.
- Writing style for anything users see: plain words, sentence case, active voice. "Download {game}", never
  "in your school" or "your teacher": anyone can use the games.
- `contrast.py` (edugame check's colour notes), `review.py` (edugame review), `fonts.py` (edugame fonts),
  `changes.py` (what a pull request changed), `repository.py` (edugame check's notes on the README and files). The helper's symbol font is made by `tools/symbol_font.py` (Noto,
  OFL: `edugame/runtime/OFL.txt`); add a symbol there and run it again, never edit the block by hand.
- The kit's own colours and the starters must pass `edugame check`'s contrast notes in both themes (a test checks).
