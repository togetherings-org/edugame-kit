# Report a problem

A game's website has a **Report a problem** link in About and under "Download {game}". It opens a panel that shows what will be shared,
then a new issue on GitHub, in the game's repository, with it filled in.

- **On the website only.** It's a script of its own (`edugame-report.js`) that `edugame pages` adds. The zips don't have it: without
  the internet, a report has nowhere to go.
- **Nothing is sent by itself.** The person sees the text in the panel and again on GitHub, where they add what happened and send it.
- **What's filled in:** the game, its version and the kit's, the page, language, theme, text size, window size, browser, whether the saved
  progress could be read, and the last 5 errors on that page. Never what's in the save.
- **Problems somewhere else** (Kolibri, Moodle, RACHEL, a downloaded copy) can be reported here too. Then it leaves this browser's
  details out, and leaves room for the version (it's in the game's About) and the device.
- **Without a GitHub account,** people can copy the text, or send it by email if you give an address.

It needs `--repo`, as Download does (the workflow gives it).

## Settings

It works with none. To turn it off, or to choose a form or an email address, in `edugame.json`:

```json
"pages": { "report": false }
"pages": { "report": { "form": "problem.yml", "email": "us@example.org" } }
```

For all of an organization's games at once, set these on GitHub instead (**Settings > Secrets and variables > Actions > Variables**, in the
organization or a repository). A game's own setting comes first:

| Variable | What it is |
|---|---|
| `EDUGAME_ISSUE_FORM` | The file name of an [issue form](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-issue-forms) in `.github/ISSUE_TEMPLATE/`, like `problem.yml` |
| `EDUGAME_REPORT_EMAIL` | An address for people without a GitHub account. It's public, on every game's website |

- **With a form,** the fields with the ids `game`, `device`, `language`, and `more` are filled in, and the rest are for the person. The details go in
  `more`, so give the form a field with that id.
- **Without one,** it opens a blank issue with the details in it. (A repository with issue forms has to allow blank issues.)

## In a language the kit doesn't have

The panel's words come in the kit's languages. For another one, add the `kit.report` words (`edugame/runtime/report.js` has them all) to the
game's `lang/` file.
