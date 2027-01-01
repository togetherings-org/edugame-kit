# Notes for working on this repository

- {{title}} is a **{{type}} Game** made with Edugame Kit (github.com/togetherings-org/edugame-kit). Read the kit's
  docs/MAKING_GAMES.md, docs/HELPER.md (saving) and docs/SCORING.md (scores) before changing saving or scoring.
- The game's files are at the top of the repository; `exclude` in `edugame.json` keeps the README, tests and other
  repository files out of the zip.
- Plain JavaScript that runs on old phones: no build step, no libraries loaded from other servers.
- Games run in sandboxed frames (Kolibri): no forms that submit, `alert()`, pop-ups or downloads, and no
  `focus()` without a tap. Save as the learner plays: a save made as they leave may never arrive.
- 0 is a value: never test a time, index, level or score for truth (`if (!value)`).
- High contrast where it matters, in both themes: text 4.5:1, things to press 3:1 (`edugame check` notes the rest).
  Size text in `rem`, so the kit's Text size option reaches it. The About panel (ⓘ) shows `about` and `credits`
  from `lang/`.
- **ACCESSIBILITY.md** says what the game does for the keyboard, screen readers, colour, text size, motion, and
  touch, and what it doesn't do yet (the kit's docs/ACCESSIBILITY.md explains each). Keep it true: when a change adds
  or breaks one of these, update its checklist and "Known gaps" in the same pull request.
- Every word players see is in `lang/*.json`, in every language. Sentence case for everything (titles, buttons,
  labels too), plain words, active voice, and the Oxford comma in English lists.
- **Every language has a spreadsheet for translators**, `docs/translations/<code>.csv`: run `edugame review .` whenever words change, and
  save them. A language no fluent speaker has checked has `"_draft"` in its `lang/` file: players never see that, so never
  say it in the game or on its page (the kit's docs/LANGUAGES.md, "The standard for every game").
- Every update: put what it changes in files of its own in `changes/` (`my-change.new.md` in plain words, `my-change.change.md` for the
  details; never in CHANGELOG.md itself), and run `edugame check .` and `python -m tests.e2e_browser`. GitHub also plays
  it in a real Kolibri and on the Edugame Hub games page.
- **Test pictures never go in the repository or the game's zip** (`screenshots/`, `kolibri-screenshots/`,
  `games-page-screenshots/`): `.gitignore` and `exclude` in `edugame.json` keep them out.
- **The version changes only in the first pull request after a release is published**, never again before the next
  release (check the latest release first), with `edugame next-version X.Y.Z`: a significant update bumps the minor
  number (0.6.0 to 0.7.0), a smaller one only the patch (0.6.0 to 0.6.1).
- **One pull request for each feature**, from `main`. If it conflicts with another open one, merge that one's branch into
  the newer one, fix it, and say "Includes #N" at the top of its description (the kit's docs/RELEASING.md).
- Changes reach `main` through pull requests only; the owner merges, and publishes the draft release that GitHub makes.
