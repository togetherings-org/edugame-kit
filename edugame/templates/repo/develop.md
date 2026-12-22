The parts "edugame new --github --develop" adds to a game's README.md and CLAUDE.md (each starts at its "<!-- name -->"
line). Without --develop, games get none of this.

<!-- readme -->
## Working on it: the develop branch

Changes go to the **`develop`** branch first, straight away, with no pull request. When an update is ready, a pull
request brings `develop` into `main` (merged with **Create a merge commit**, not squashed), and releases are made
from `main`. Edugame Kit's
[docs/DEVELOP.md](https://github.com/togetherings-org/edugame-kit/blob/main/docs/DEVELOP.md) explains this way of
working.

- **Each push to `develop`** runs the quick checks (`.github/workflows/quick.yml`): the game's own tests and
  `edugame check`, in about a minute. A newer push stops the older run, and a push that changes only documents skips
  them.
- **The pull request into `main`** runs the full checks (Build): the zips, a real Kolibri and the Edugame Hub games
  page. To run them on `develop` before that: Actions > Build > Run workflow, on `develop`.
- **Bigger or uncertain work** gets its own short branch off `develop`, merged into `develop` when it works.
- **Pull before you start**, since more than one person or chat may push.
- After Dependabot's kit updates are merged into `main`, merge `main` into `develop`.

<!-- readme-setup -->
- **The `develop` branch**: make it from `main` (`git switch -c develop`, then `git push -u origin develop`), and
  import `protect-develop.json` from the same folder as another ruleset, so that merging `develop` into `main` doesn't
  delete it. Keep **Settings > General > Pull Requests: Allow merge commits** ticked.

<!-- claude -->
- **Work goes to `develop`**, pushed directly (quick checks run on each push); bigger or uncertain work gets a short
  branch off `develop`. When an update is ready, a pull request brings `develop` into `main`, merged with a merge
  commit, not squashed. After Dependabot's kit updates are merged into `main`, merge `main` into `develop`. Pull
  before starting: more than one person or chat may push.
- **The version changes only in the first commit on `develop` after a release is published**, never again before
  the next release (check the latest release first): a significant update bumps the minor number (0.6.0 to 0.7.0), a
  smaller one only the patch (0.6.0 to 0.6.1). That commit starts the version's CHANGELOG section (a plain
  `## X.Y.Z` heading); later commits add to it.
- Changes reach `main` only through the pull request from `develop`; the owner merges and publishes releases (tag
  `vX.Y.Z`).
