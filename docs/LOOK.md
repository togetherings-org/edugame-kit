# The bold look

A game chooses how it looks. The kit has two styles:

- **The plainer style**: the kit's header and panels in quiet colours, and the rest is the game's own CSS. It's what every
  game has unless it asks for the other.
- **The bold look**: the page, the header, the panels and the website's menu all in the game's own colours, big rounded
  letters for titles, gradient buttons (gold for the next thing to do, green for what's done), a badge for a goal
  reached, pictures that show how far the learner is, and a mascot that asks the questions. It began in
  [Singe Maps](https://github.com/togetherings-org/singe).

A game that doesn't choose the bold look gets exactly the `edugame.js` it got before: none of this is in its zip.

[Quick Sums](../examples/quick-sums) works in both, to compare them: change `"style"` in its `edugame.json` and run
`edugame preview examples/quick-sums`.

## Turn it on

```json
"look": { "style": "bold" }
```

in `edugame.json` is enough: the colours are worked out from the game's `"color"`, for the light and the dark theme. The
header, Options, How to play, About, the front page and the website's menu follow by themselves. Two things for the game's page:

- Load `edugame-config.js` and `edugame.js` **in the `<head>`**, so the page has its colours from the start. The look's
  styles go first in the head, so your own CSS comes after them and wins.
- Give your page's parts the classes below.

To go back, say `"style": "plain"` (or take `"look"` out).

Everything it can hold, all but `style` optional:

```json
"look": {
  "style": "bold",
  "colors": { "light": { "page": "#1f4e79" }, "dark": { "page": "#0b1b2b" } },
  "title_font": { "file": "fonts/title.woff2", "family": "Quick Sums title" },
  "progress": { "on": "art/hatched.svg", "off": "art/egg.svg", "most": 6 },
  "mascot": { "waiting": "art/chick-waiting.svg", "right": "art/chick-right.svg", "wrong": "art/chick-wrong.svg" },
  "badge": { "small": "art/badge.svg", "big": "art/badge-big.svg" }
}
```

It adds about 8 KB to a game's zip, plus its title font (10 to 15 KB) and its pictures. The pictures are held in
`edugame.js`, so nothing more is fetched while playing, and they needn't be in the zip as files too:
`"exclude": ["art/*"]`.

## Colours

Give none, a few, or all of them, for each theme. The rest follow from the ones you give (from `page` most of all), and
the dark theme from the light one. `edugame check` notes any that may be hard to read, at the lightest and the darkest part
of a gradient. The worked-out ones always pass.

| Colour | Where |
|---|---|
| `page`, `on_page` | the page and the header (one colour, with nothing between them), and text on it |
| `head`, `head_edge`, `head_focus` | the header's buttons, their edge, and the keyboard's outline there |
| `ring` | the thin ring around the game's icon |
| `paper` | the sheet the game is on (`eg-paper`) |
| `card` | boxes on the paper, the bubble, and the panels |
| `ink`, `title`, `quiet` | text on them; titles; less important text |
| `edge`, `focus` | the edges of boxes and buttons; the keyboard's outline |
| `tint` | behind a panel's choice under the mouse (may be see-through) |
| `plain` | a button |
| `next`, `on_next` | the button for the next thing to do (gold), and its text |
| `done`, `done_edge` | one that's done (green) |
| `chosen`, `on_chosen` | the one chosen out of several |
| `hover`, `on_hover` | any button under the mouse or with the keyboard on it |
| `tag`, `on_tag` | a small word on a button ("Next") |
| `right`, `on_right`, `wrong`, `on_wrong` | how the last answer went |

`plain`, `next`, `done`, `chosen` and `head` are gradients: a list from top to bottom, like
`["#fde08f", "#fbbf24 55%", "#f59e2c"]`, or one colour, which the kit makes into a gentle gradient. The others are one colour.

In your own CSS they're variables with hyphens: `var(--eg-paper)`, `var(--eg-on-next)`, and the gradients as whole
backgrounds: `background: var(--eg-next)`. There's also `--eg-title-font`, `--eg-body-font`, and `--eg-badge`
(the small badge, as a picture).

## The title font

The rest of the text is in the font [FONTS.md](FONTS.md) sets. Titles use a rounded font the device has, or one of yours. `edugame fonts --title` cuts a font to the letters the game's
words use in every language, so it's 10 to 15 KB (`pip install fonttools brotli`):

```bash
edugame fonts my-game --title Fredoka.ttf --family "My game title"
```

It writes `fonts/title.woff2`, puts together accented letters the font lacks (é from e and ´), and lists any it can't.
Then name it in `"title_font"`. `edugame fonts my-game --check` says when the words have letters added since. Use a font
whose licence allows this (the SIL Open Font License does), keep its licence beside it (`fonts/OFL.txt`), and credit it with
`"fonts": {"credits": [...]}` ([FONTS.md](FONTS.md#credits)). Words in a script the font doesn't have (Arabic, Japanese) use the device's own font.

## Buttons

**A button's words are in the font for reading, in bold, never the title font.** People have to read a button to use it, and title fonts differ a
lot from game to game: some are hard to read when small. The main button already stands out by its colour. `eg-button` does this, so a
game that uses the class has nothing to do. A game with buttons of its own should use `font: 700 1.1rem/1.2 var(--eg-body-font)` or like it.

The keys of a keyboard on the screen are buttons too, so their letters are in the font for reading. The exception is a game whose keys show the same
letters as something beside them, like Sparkle's keys and tiles: there, both have the same font.

The name of a lesson, a unit, or a level on its card is a title, even when the whole card can be pressed, so it can be in the title font.

## Pictures

SVG is best (it's sharp at every size, and small); PNG, WebP, JPEG and GIF work too. Rules for all of them:

- **They're decoration.** The kit gives each an empty `alt`, so a screen reader passes over it. The words beside it must say
  the same: "2 of 5 done" beside the progress pictures, "Right!" beside a happy face.
- **No words in them**: a picture is the same in every language.

**Progress pictures** (`progress`): one for a part that's done (`on`) and one for a part that isn't (`off`). In Singe Maps
they're candles, lit and unlit; in Quick Sums, eggs that hatch. Make them the same size, and different in shape, not only in
colour. Without your own, they're stars. With more parts than `most` (6), one picture stands for them all, lit at the end.

**The mascot** (`mascot`): a character's faces, all the same size and square. Only `waiting` is needed. A face that isn't
there uses the nearest one that is:

| Face | When | Without it |
|---|---|---|
| `waiting` | asking a question | (needed) |
| `right` | the answer was right | `waiting` |
| `wrong` | it was wrong | `waiting` |
| `shown` | the game showed the answer | `wrong` |
| `almost` | nearly right, or a hint | `waiting` |
| `won` | the results, with the goal reached | `right` |
| `lost` | the results, with the goal not reached yet | `wrong` |

Draw the faces from one drawing, changing only the parts that differ: the kit keeps what they share once, so five faces
take little more room than one. Without a mascot, the question is in its bubble alone.

**The badge** (`badge`): for a goal reached. `small` goes where a level's number was, and `big` on the results. Without your
own, it's the kit's gold badge with a check mark.

## Classes for the game's page

On the plainer style these do nothing, so one page can have both. `html[data-look]` is there only on the bold look: use it
(and `html:not([data-look])`) in your CSS for what's only for one of them.

| Class | What it is |
|---|---|
| `eg-paper` | the sheet the page's content is on |
| `eg-box` | a box on it |
| `eg-button` | a button, in bold in the font for reading ([Buttons](#buttons)). With `eg-next`: the next thing to do (one on a page). `eg-done`: one that's done. `eg-chosen`: the one chosen |
| `eg-tag` | a small word on a button |
| `eg-quiet` | less important text |
| `eg-results`, `eg-results-mascot`, `eg-results-words`, `eg-results-badge` | the results: the mascot, the words, and the badge |
| `eg-figures` | the figures on the results, each `<div>` with a word and a `<b>` |

And the game's row:

```html
<div id="bar">
  <div id="row" class="eg-row">
    <button type="button" class="eg-button eg-row-back" aria-label="Levels"><span class="eg-word">Levels</span></button>
    <div class="eg-ask">
      <img id="mascot" class="eg-mascot" alt="" hidden>
      <div class="eg-bubble">
        <span id="question" class="eg-question"></span>
        <span id="feedback" class="eg-answer"></span>
      </div>
    </div>
    <span id="progress" class="eg-row-end"></span>
  </div>
</div>
<div id="board" class="eg-paper" style="position: relative">
  <div id="over" class="eg-over"></div>
  ...
</div>
```

## `EduGame.look`

There on the bold look, and `undefined` on the plainer style, so a game that works in both asks first:
`if (EduGame.look) ...`.

```js
var look = EduGame.look;

// The row goes in the kit's header on a wide window or a phone on its side, and over the game elsewhere, so the game
// gets the most room. "over" is where the last answer goes on small screens.
var row = look.row({
  row: rowEl, home: barEl, area: board, answer: feedback, over: overEl,
  on: function () { return !playSection.hidden; },     // is the game showing?
  placed: function () { row.fill(); }                  // make the board fill the window
});
row.place();          // call it when the game shows or hides (window and text sizes are watched for you)
row.room();           // {w, h}: the room for the board
row.inHeader();       // true when it's in the header

look.face(mascotImg, "right");                 // "waiting", "right", "wrong", "shown", "almost", "won", "lost"
look.answer(feedback, "Not quite: it's 7.", "wrong");  // "right" adds a tick, "wrong" a cross
look.fit(question);                            // smaller letters until it fits two lines (the row does it for you)

look.mark(3, done);                            // a level's circle: 3, or the badge once it's done
look.badge();  look.badge(true);               // the badge: small, or big
look.progress(2, 5);                           // the progress pictures: two on, three off
look.result({ won: true, mascot: img, badge: el });  // the results: won, or lost with no badge. won: null = no goal
look.hasMascot;                                // false when the game has none
```

`look.row`'s other settings: `fit`, a function that sizes the question your own way, and `auto: false`, for a game
that calls `place()` itself when the window changes.

## The website's menu

The starter menu (`edugame menu`) follows the look by itself: gold for "Next", green with the badge for a package that's
done. Its styles are only on the website and in the standalone copy. The game's own `menu/menu.css` comes after them.

## Rules it keeps

- Text reaches 4.5:1 on what's behind it, and edges 3:1, in both themes: in the worst part of a gradient.
- Nothing is told by colour or a picture alone: the next level has its tag, a finished one its badge and the word you
  give it, an answer its tick or cross and its words.
- With "less motion" chosen on the device, the faces and the badge don't move.
- No shadows or raised edges.
