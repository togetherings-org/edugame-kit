- **Change notes** (docs/RELEASING.md): small files in `changes/`, joined at release time, so pull requests don't conflict over CHANGELOG.md.
  `edugame check` says when one has a name that won't be used.
- **Draft releases:** `game.yml` makes or updates the draft after each change to `main`. It never touches a published release, or a draft you've
  changed. Repositories that aren't games can call `draft-release.yml`.
- `edugame next-version 0.7.0` changes a game's version after a release, and joins the released notes into CHANGELOG.md. `edugame release-notes`
  prints the notes so far.
