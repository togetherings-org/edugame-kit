# Working on a develop branch (optional)

Some games go through many small changes before an update is ready, and a pull request for each one is slow. This
way of working gives them one long-lived **`develop`** branch where changes land straight away, and a pull request
into `main` when an update is ready. Games that prefer a pull request for every change keep working as they do: none
of this is needed.

`edugame new --github --develop` sets a new game up this way. An existing game can add the same files by hand (below).

## How it works

- **`main` stays protected** (the `protect-main.json` ruleset: a pull request and the full checks). Releases are made
  only from `main`.
- **`develop` takes pushes directly.** Big or uncertain work gets its own short branch off `develop`, merged into
  `develop` when it works.
- **Quick checks on each push to `develop`**: the game's own tests and `edugame check`, in about a minute, with no
  build, browser or Kolibri. A newer push stops the older run. A push that changes only documents (README, CHANGELOG,
  `docs/` ...) skips them: it's compared with the commit `develop` was on before the push. A new branch, or a force
  push whose old commit is gone, has nothing to compare with, so the checks run.
- **The full checks** (Build) run on the pull request from `develop` into `main`. To run them on `develop` before
  that: Actions > Build > Run workflow, on `develop`.
- **`develop` is merged into `main` with "Create a merge commit"**, not squashed. A squash puts the update on `main`
  as one new commit that `develop` doesn't have, so the next pull request would show the same changes again and
  conflict.
- **After Dependabot's kit updates** are merged into `main`, merge `main` into `develop` (on GitHub: a pull request
  from `main` into `develop`, or `git switch develop`, `git pull`, `git merge origin/main`, `git push`). Otherwise
  `develop` goes on using the older kit, and its next pull request into `main` undoes the update.
- **Pull before you start**, since more than one person or chat may push to `develop`.

## The version rule

The version still changes once per release, but on `develop`: **the first commit on `develop` after a release is
published changes the version**, with `edugame next-version X.Y.Z`. Each change has its notes in `changes/`. The pull request into
`main` brings them along, and GitHub then drafts the release for the owner to publish: [RELEASING.md](RELEASING.md).

## Setting up the repository

Besides the usual setup (README.md's "Setting up the repository (once)"):

1. **Make the branch**: `git switch -c develop`, then `git push -u origin develop`.
2. **Keep it from being deleted**: Settings > Rules > Rulesets > New ruleset > Import a ruleset, and pick
   [`protect-develop.json`](rulesets/protect-develop.json) (save it from GitHub first: **Download raw file**), then
   **Create**. Without it, **Automatically delete head branches** (which games turn on, so that finished pull request
   branches go away) deletes `develop` the first time its pull request into `main` is merged. GitHub doesn't delete a
   branch that a ruleset keeps from being deleted.
3. **Keep merge commits allowed**: Settings > General > Pull Requests, **Allow merge commits** ticked (it is, unless
   someone turned it off).

The ruleset only stops `develop` from being deleted: pushes, including force pushes, still work. To stop force
pushes as well, tick **Block force pushes** in the ruleset after importing it.

## The quick checks workflow

`.github/workflows/quick.yml` in the game calls the kit's `game-quick.yml`, at a kit release like the Build
workflow, so Dependabot moves it on too:

```yaml
name: Quick checks

on:
  push:
    branches: [develop]
  workflow_dispatch:

concurrency:                      # a newer push stops the older run
  group: quick-${{ github.ref }}
  cancel-in-progress: true

permissions:
  contents: read

jobs:
  kit:
    uses: togetherings-org/edugame-kit/.github/workflows/game-quick.yml@v0.8.1
    with:
      tests: node tests/run-tests.js   # the game's own tests, if it has any
```

Its inputs:

| Input | What it does | Default |
|---|---|---|
| `tests` | A command for the game's own tests | none |
| `folder` | The game's folder in the repository | `.` |
| `skip-for` | Files that never reach learners; a push that changes only these skips the checks (`""` never skips) | the same as `game.yml`'s |
| `kit` | What to pip install instead of this release of the kit | this release |

A game with more checks of its own (like Plenty Heaps' map maker) can add another job beside `kit` in the same file.

## Issues

In Togetherings' own games, an issue whose work goes to `develop` is `in progress` once that work is on `develop`,
and closed when the pull request into `main` merges (the plans repository's CLAUDE.md).
