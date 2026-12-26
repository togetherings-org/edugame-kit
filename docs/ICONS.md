# Icons

Every game, lesson, and tool has one icon: an SVG file named by `"icon"` in `edugame.json`. Games sites, the Faya
Spot's home page, Kolibri, Moodle, RACHEL, Sugarizer, Kiwix, and phones' home screens all show it, on light and dark
pages, from 32 pixels up. The kit checks it (`edugame check` and `edugame icons --check`) and makes every size and
shape those places need from it (`edugame icons`).

Each game's icon has a style of its own. What they share is the shape, and being clear wherever they're shown: that's what this
page is about.

## The shape

- **A square drawing,** `viewBox="0 0 64 64"` (any square works; 64 is the house size).
- **A rounded square fills it,** drawn first: `<rect width="64" height="64" rx="14" fill="..."/>`. Corners are
  about 22% of the side (14 on 64). The icon brings its own background, so it looks the same on any page.
- **The square's colour** is usually the game's `"color"` in `edugame.json`: a strong colour, mid-tone or deep (burnt
  orange `#c2410c`, forest green `#1e6b46`, slate `#475569`, ocean blue `#2d5d8a`, navy `#1f2a5c`).
- **It shows on light and dark pages:** the square (every part of it, if it's a gradient) needs at least 1.5:1 against a
  white page and against the kit's dark page (`#1d232b`). A very dark square (navy, near black) gets a lighter **edge**: draw it 1 unit in, with a 2-unit
  stroke of a lighter shade of the same colour:

  ```svg
  <rect x="1" y="1" width="62" height="62" rx="13" fill="#1f2a5c" stroke="#5a6593" stroke-width="2"/>
  ```

  A very light square (pale green) gets a darker edge the same way.

## The picture

- **One clear idea** that says what the game is about: a note in a flame (music), a book (reading), a phone (digital
  skills), puffs of smoke (a message passed on), a trail from A to Z (a race between articles).
- **Any style:** flat shapes, gradients, shadows, soft edges, and textures are all fine.
- **It stands out from the square:** light shapes on a strong colour, or dark ones on a pale one.
- **A warm amber or fire accent** is the family's mark where it fits: `#fbbf24`, `#ffb300`, `#f5a524`, `#e69f00`
  (a flame, a highlighted line, a star, the light of a beacon). It's an accent, not a rule.
- **Clear at 32 pixels:** a big main shape. Look at it small before deciding, since small details and soft edges can blur
  together.
- **Inside the safe area:** keep the important parts within about 6 to 58 on 64, so phones that cut icons into circles
  keep them (the kit's "maskable" shapes add room as well).
- **Colours that don't depend on red and green alone,** for colour-blind players. The Okabe-Ito colours (`#e69f00`,
  `#56b4e9`, `#009e73`, `#f0e442`, `#0072b2`, `#d55e00`, `#cc79a7`) are a safe set.
- **Pixel art is welcome** (Plenty Heaps, Bobo na Mi): draw it on the same rounded square, with
  `shape-rendering="crispEdges"`.

## Words and letters

- **No words:** names are shown beside the icon, in each language. The one exception is a game's own name drawn as a logo,
  when the name is the same in every language (Singe Maps): it can't be read at 32 pixels, so use it only when the logo
  matters more than that.
- **A letter or two is fine as part of the picture** (A and Z, a key on a keyboard), but **drawn as shapes**
  (`<path>`), never `<text>`: fonts differ between devices, so text looks different on each.

## Files

- **Everything inside the one file:** no pictures from other files, fonts, scripts, or links to other servers.
- **With a blur or a shadow, look at the PNGs too** (`edugame icons`). `rsvg-convert`, which makes them, leaves out anything past
  the picture's edge before it blurs, so a blurred frame round the outside comes out paler than in a browser. Blur something
  that's inside the picture instead: Flame Music's `tools/pictures.py` does.
- **Small:** a few kilobytes is plenty (pixel art can be more).
- Credit icons drawn from an icon set in `CREDITS.md`. Some permissive sets: [Lucide](https://lucide.dev)
  (ISC), [Tabler](https://tabler.io/icons) (MIT), [Phosphor](https://phosphoricons.com) (MIT), and
  [Material Symbols](https://fonts.google.com/icons) (Apache 2.0). Fill and recolour their shapes to match.

## What the kit makes

**Automatically, in every build** (with `rsvg-convert` installed, as it is on GitHub):
- **RACHEL:** each zip has `rachel-icon.png` (128 pixels), shown 96 pixels square beside the game's name on RACHEL's
  home page. Without `rsvg-convert`, the page shows `icon.svg` at the same size.
- **Kiwix:** each release's ZIM file uses the icon as its picture, at 48 and 96 pixels (a square of the game's colour without `rsvg-convert`).
- **The game's website** (`edugame pages`): a tab icon (`favicon.svg`, with `favicon-32.png`) and the icon phones keep
  when a visitor adds the site to their home screen (`apple-touch-icon.png`, 180 pixels), on every page.
- **Edugame Hub's games page and Sugarizer** use `icon.svg` itself.
- Moodle and other SCORM systems have no place for an icon.

**For places where you upload a picture yourself,** `edugame icons <folder>` writes to `dist/icons/` (`-o` for
another folder):

| File | For |
|---|---|
| `icon.svg` | the icon itself |
| `icon-32.png`, `-48`, `-64`, `-128`, `-180` | lists of apps (the Faya Spot's home page), and the sizes above |
| `icon-wide.svg`, `icon-wide-480x270.png`, `-960x540.png` | wide (16:9) cards: the thumbnail you upload in Kolibri Studio when adding the game to a channel, and the Faya Spot's cards. The icon sits on a band a little lighter (or darker) than its square |

### Your own wide pictures

The wide card is the square icon on a band unless the game has a wide picture of its own. Draw one as a 16:9 SVG (like
`viewBox="0 0 320 180"`) and name it in `edugame.json`. A game with packages can have one for each, so they're easy to
tell apart in Kolibri:

```json
"icon_wide": "art/wide.svg",
"packages": [
  { "id": "europe", "title": "package.europe", "icon_wide": "art/wide/europe.svg", "files": ["maps/europe/*"] }
]
```

`edugame icons` and each release's `<game>-<version>-icons.zip` then have `icon-wide.svg` (yours) and
`icon-wide-<package>.svg`, each with its two PNG sizes. A package without one uses the game's. These pictures are only
for uploading, so they're never in the game's zips. They can have more detail and more colours than the icon, but the
rules in "Files" above still apply, and so does "No words".

Sizes for sites that install as apps (192 and 512 pixels, "maskable" icons) come when a site has a web manifest; the
kit's sites don't yet.

PNG files need `rsvg-convert` (librsvg: `apt install librsvg2-bin`, `brew install librsvg`); without it the command
writes the SVG files only. `--zip DIR` also puts every file in one zip, `<game>-<version>-icons.zip`.

**On GitHub, nothing to install:** the kit's game workflow (`game.yml`) installs `rsvg-convert`, so every build has
the pictures above, and it attaches `<game>-<version>-icons.zip` to each published release beside the game's zips (it's
also in each run's `game-zips` artifact).

`edugame icons --check <folder>` only checks the icon, and fails when it doesn't follow this page; `edugame check`
lists the same notes without failing. A game without an icon gets the first letter of its title on its colour.

Tools and apps outside the kit (the Faya Spot's home page, the timetable tool) follow the same page and can run
the same command on a folder with an `edugame.json`.
