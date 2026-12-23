# Kiwix

Kiwix opens **ZIM files**: one compressed file that the Kiwix apps (desktop, Android) open with no server, and that
kiwix-serve (on Internet-in-a-Box too) puts on a network. Every published release of a game gets one, for the whole
game: `<game>-<version>.zim` ([MAKING_GAMES.md](../MAKING_GAMES.md), "release": leave `"zim"` out of its `"files"` to
leave it out). To make one yourself, install Python's libzim package:

```bash
pip install libzim
edugame build my-game --zim
# dist/<name>-<version>.zim
```

(libzim has ready-made packages for Linux, macOS and Windows on common computers, including the
Raspberry Pi.)

**One file for the whole game.** A game with packages (lessons, maps, levels) and a menu page gets its standalone copy
([GITHUB_PAGES.md](GITHUB_PAGES.md)): it opens on the menu, with every package and language behind one `index.html`.
A game without packages is the game itself. (A game with packages but no menu page has no page to open on, so it gets
one ZIM per package; `--package` and `--lang` also make one for what they ask for.)

## Opening it

- **Kiwix apps** (desktop, Android): open the `.zim` file.
- **kiwix-serve** (including Internet-in-a-Box): add the file to the server's library. On
  Internet-in-a-Box, copy it to `/library/zims/content/` and run `sudo iiab-make-kiwix-lib`.

The game opens at its start page (or its menu). The ZIM has the game's title, description, and languages, and its
icon as the picture Kiwix's library shows (48 pixels, and 96 for sharper screens; it needs rsvg-convert, as the other
pictures do, [ICONS.md](../ICONS.md); without it, a square of the game's colour).

## Saves

The helper saves in the **browser** (or the Kiwix app), on that device only. With kiwix-serve,
saves belong to the server's address: they're lost if the address changes.

Games need JavaScript, which kiwix-serve and the current Kiwix apps run. Some older Kiwix apps
don't run JavaScript in ZIM files.
