# Change notes and releases

## Each change says what it changes, in files of its own

A pull request doesn't add to CHANGELOG.md. It adds small files to `changes/`, so two pull requests never change the same lines:

| File | What goes in it |
|---|---|
| `changes/my-change.new.md` | What anyone would want to know, in a sentence or two of plain words, as you'd tell a teacher or a player |
| `changes/my-change.games.md` | What games need to do (for the kit) |
| `changes/my-change.change.md` | The details, for people who work on it |

- Name them after the change, like its branch: lower-case letters, digits, `-`, and `_`.
- A file holds a sentence, a paragraph, or a list (`- ` at the start of each item).
- A change nobody would notice needs only `.change.md`.
- A fix to something that isn't released yet changes that note, rather than adding one.

The names are laid out as in [towncrier](https://towncrier.readthedocs.io). `edugame release-notes` prints what the next release will say, and
`edugame check` says when a file's name won't be used. None of them goes in a game's zip.

## The next release is always ready, as a draft

After each change to `main`, the workflow makes a **draft release**, or updates it: the tag (`v` and the version), the title, and the notes. What's
new comes first, and the details are folded under **All the changes**.

To release:

1. On GitHub, open **Releases**. The draft is at the top, and only people who can change the repository see it.
2. Press the pencil, and read it. Change anything you like: once you've saved a change, the workflow leaves that draft alone.
3. Press **Publish release**. The files are attached a few minutes later.

There's no draft when the version on `main` is already published, or when there are no notes yet.

## After a release: the next version

The first pull request after a release changes the version, once:

```bash
edugame next-version 0.7.0          # a game
python tools/bump_version.py 0.13.0 # the kit
```

This also joins the released version's notes into CHANGELOG.md, and takes their files out of `changes/`. So a release's own files still have its
notes in `changes/`, and CHANGELOG.md gets them just after.

A significant update changes the middle number (0.6.0 to 0.7.0), and a smaller one only the last (0.6.0 to 0.6.1).

## Several pull requests at once

- **One for each feature,** each starting from `main`, whoever makes it. A fix to a feature that's still open goes in its own pull request.
- **Before opening or updating one,** try it with the others that are open: `git merge-tree --write-tree my-branch origin/other-branch` says
  whether they conflict, and changes nothing.
- **No conflict:** they stay separate, and can be merged in any order.
- **A conflict:** the newer one merges the older one's branch into its own, fixes it, and says at the top of its description, "Includes #73, so
  merging this merges both." Merging the newer one marks the older one as merged too.

## A game made before kit 0.12.0

Add `"changes/*"` to `exclude` in `edugame.json`, and start using `changes/`. If CHANGELOG.md already has a section for the version on its way,
leave it: the draft has both, and `next-version` joins them.

## A repository that isn't a game

Call the kit's workflow, with the project's name and a command that prints its version:

```yaml
name: Draft release
on:
  push:
    branches: [main]
permissions:
  contents: write
jobs:
  draft:
    uses: togetherings-org/edugame-kit/.github/workflows/draft-release.yml@v0.12.0
    with:
      name: Faya Spot
      version: cat VERSION
```
