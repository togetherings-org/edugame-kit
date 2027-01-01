- **Put what each pull request changes in a file of its own** in `changes/`, not in CHANGELOG.md (docs/RELEASING.md). Add `"changes/*"` to
  `exclude` in `edugame.json`, and say so in the game's CLAUDE.md and README. CHANGELOG.md's section for a version already on its way is still used.
- **For drafts of your releases,** `build.yml` needs `permissions: contents: write`, as the starter's has. Nothing else changes.
