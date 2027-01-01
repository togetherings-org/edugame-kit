# <img src="icon.svg" alt="" width="32" height="32"> {{title}}

**[Play it]({{site}})** · [Download {{title}}]({{releases}})

{{description}}

A {{type}} Game made with [Edugame Kit](https://github.com/togetherings-org/edugame-kit): one zip works in Kolibri
(through Kolibri Studio, with Edugame Hub scoreboards for Scored Games), in Moodle and other SCORM 1.2 learning
systems, and unzipped on RACHEL.

## How it plays

(What the learner does, what it teaches, and how it saves or scores. For a game with levels or lessons, a table of
them and their scoreboards.)

## Accessibility

[ACCESSIBILITY.md](ACCESSIBILITY.md) says what {{title}} does so that everyone can play it (the keyboard, screen
readers, colour, text size, motion, and touch), and what it doesn't do yet.

## Languages

{{languages}}. Every word is in `lang/<code>.json`; `edugame translate . es` adds a language to translate.

**Do you speak one of these languages well?** Each has a spreadsheet in [docs/translations](docs/translations), with the English beside the
translation. Open it in Excel, Google Sheets, or LibreOffice, write anything you'd change under **Suggestion**, and send it back
in an issue. You don't need to know how the game is made. (After changing words, `edugame review .` makes the spreadsheets again.)

## Download {{title}}

Anyone can use it: download the latest zip from the [releases]({{releases}}).

- **Kolibri**: upload it to a channel in Kolibri Studio as an HTML5 app.
- **Moodle** and other learning systems: add it as a SCORM package.
- **RACHEL**: unzip it into the modules folder.

(With packages and a menu page: Kolibri and Moodle get each package's zip on its own, and RACHEL the standalone zip.)

## Working on it

```bash
pip install git+https://github.com/togetherings-org/edugame-kit
edugame preview .                  # play it on the kit's test page
edugame check .                    # problems, and missing words
python -m tests.e2e_browser        # the browser test (pip install playwright)
edugame kolibri-test .             # play it in a real Kolibri (pip install kolibri playwright)
edugame build . -o dist            # the zip
```

On GitHub, the **Build** workflow checks, builds and plays the game on every pull request and every change to
`main`, and attaches the zips to each release. A pull request that changes only documents skips the slow checks.

### Setting up the repository (once)

- **Settings > Pages > Source: GitHub Actions**, for the game's web page.
- **Settings > General > Pull Requests: Automatically delete head branches.**
- **Settings > Rules > Rulesets > New ruleset > Import a ruleset**: `protect-main.json` from Edugame Kit's
  [docs/rulesets](https://github.com/togetherings-org/edugame-kit/tree/main/docs/rulesets). Changes then reach `main`
  only through pull requests, once **Checks passed** passes.
- **Topics**, so people find it on GitHub (the gear by **About** on the repository's page): `educational-game`,
  `edugame-kit`, `kolibri`, `moodle`, `rachel`, `scorm`, `offline-first`, and a few about what it teaches. With
  GitHub's `gh` tool: `gh repo edit --add-topic educational-game,edugame-kit,kolibri,moodle,rachel,scorm,offline-first`.

## Releasing

The version in `edugame.json` changes once after each release, in the first pull request that changes the game,
with a new section in `CHANGELOG.md`; later pull requests add to that section. When it's ready, **Releases > Draft
a new release** with a tag like `v0.1.0` that matches the version: the zips are attached to it.
