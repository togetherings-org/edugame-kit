# Every screen, one button away

The **screens page** opens a game at any of its screens: a new player's start, halfway through a round, a win, a loss. Buttons choose the
screen, and the theme, language, text size, and screen size. Use it to look at a change, to try a game on a phone, or to show people
around without playing through it all.

```bash
edugame screens my-game                                  # opens it in your browser
edugame screens my-game --check                          # opens every screen at every size, and fails on a problem
edugame screens my-game --check --screenshots pictures   # and keeps a picture of each
edugame screens my-game --out folder                     # makes the page in a folder, to share
```

`edugame preview` links to it too (**Every screen**).

**It's never in the game.** The page has a copy of the game, with two more scripts: the kit's and your list of screens. The zips don't have
them, and neither does the game on its website.

**Nothing is saved.** The copy's browser storage is a pretend one, in memory. So nothing anyone does there touches their progress.

**Each address opens one thing.** The page's address holds the screen, theme, language, and sizes, and **Copy link** copies it. Put it in a
bug report, and others see what you see.

## Listing a game's screens

With no list, a game has **Start** (a new player), **How to play**, **Options**, and **About** (those its header has). Add your own in
`tests/screens.js`, in the game's folder:

```js
EduGameScreens.add("solved", {
  name: "Solved",                                          // on its button
  save: { level: 3 },                                      // what EduGame.save() had kept
  steps: ["#btn-start", { type: "speak" }, { press: "Enter" }, { wait: "#done" }],
  fits: true                                               // --check: it must fit without scrolling down
});
```

| Setting | What it is |
|---|---|
| `name` | The words on its button |
| `save` | The game's save, as `EduGame.save()` gets it |
| `results` | For a Scored Game, the results kept: `{ "main": { "score": 7, "seconds": 48 } }`, a board at a time |
| `steps` | What to do, in order (below) |
| `setup` | A function to run once the page has loaded, before the game is ready: to give `EduGame.scoreboard` sample players, say |
| `date` | The date and time it starts at, like `"2027-03-01T09:00:00"`. Without it, 15 January 2027 at 10:00 |
| `random` | The first numbers `Math.random()` gives, like `[0.41]`, to choose the question |
| `fits` | `true` when `--check` should fail if it needs scrolling down. Every screen fails if it's too wide |
| `packages` | For a game with packages, the ids of those it's in |

`save`, `results`, and `steps` can be functions. They get `{ language, package, config }` and run once the game's own scripts have loaded.

**Steps:**

| Step | What it does |
|---|---|
| `"#btn-start"` | Waits until it shows and isn't disabled, then clicks it |
| `{ press: "Enter" }` | Presses a key (names as in `KeyboardEvent.key`) |
| `{ type: "speak" }` | Presses a key for each letter |
| `{ fill: ["#guess", 50] }` | Puts text in a box |
| `{ wait: "#done" }` | Waits until it shows. Or a function that returns true |
| `{ pause: 300 }` | Waits that many milliseconds |
| `function (context) { ... }` | Anything else. It may return a Promise |

A step that waits more than 10 seconds says so on the page, and fails `--check`. A screen called `start`, `how-to-play`, `options`, or `about`
comes in place of the kit's.

**The same every time.** The date and the "random" numbers start the same each time, so a question or a daily puzzle looks the same too.

**A game on a canvas** has no buttons to click. Start from a `save`, then use `press`, and a function for taps.

## On the game's website

```json
"pages": { "screens": true }
```

The site then has the page at `screens/`, and "Download {game}" on the game's page ends with a link to it ("See every screen of ..."). The page's own buttons are in
English only. It shows answers and endings, so leave it off for a game that those would spoil.

## Games with packages

Each package is a copy of its own, so the page has only the first one unless you name others. A list shows on the page to choose from:

```json
"pages": { "screens": { "packages": ["lesson-01", "review-1"] } }
```

## Checking on GitHub

Add it to the browser tests in `build.yml`:

```yaml
      browser-tests: python -m tests.e2e_browser && edugame screens . --check --screenshots screenshots/screens
```

`--check` opens every screen in both themes, every language, and six sizes, so 10 screens in 2 languages are 240 pictures: about a minute
or two. It only checks normal text size.
