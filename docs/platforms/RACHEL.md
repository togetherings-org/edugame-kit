# RACHEL and OER2Go

On RACHEL, a game is a **module**: a folder on the server with a `rachel-index.php` that puts it
on RACHEL's home page. The game's zip already has that file.

## Which zip

| Game | Use | On RACHEL's home page |
|---|---|---|
| Without packages | its zip, `<game>-<version>.zip` | one entry |
| With packages and a menu page | **the standalone zip,** `<game>-standalone-<version>.zip` | one entry for the whole game, which opens its menu |
| With packages, when you want only some of them | those packages' own zips, from inside a bundle | one entry for each |

A game with many packages would fill RACHEL's home page with an entry for each, so the standalone zip is the one made for it.
There's no need for both: the same lessons would be listed twice. A game with packages but no menu page
has no standalone zip.

## Installing it

1. Unzip the zip into a folder named for the language and the game, like
   `en-number-hunt`.
2. Copy that folder into RACHEL's modules folder, usually `/var/www/modules/`. On
   Internet-in-a-Box, OER2Go modules go in `/library/www/html/modules/`.
3. Open RACHEL's home page: the game is listed with its icon, title and description. (If your
   RACHEL has an admin page for modules, turn the new one on there.)

**On Internet-in-a-Box,** the home page doesn't list a new module by itself: the game is at `/modules/<folder>/index.html`, and
needs a tile or a link of its own (`rachel-index.php` is only read by RACHEL's home page).

```bash
unzip number-hunt-1.0.0.zip -d en-number-hunt        # or my-game-standalone-1.0.0.zip -d en-my-game
sudo cp -r en-number-hunt /var/www/modules/
```

## Saves

RACHEL has no learner accounts, so the helper saves in each learner's **browser**: they carry on
next time on the same device and browser. Learners who share a device share its save. If learners
sign in elsewhere (Kolibri, Moodle), put the game there too for saves that follow them.

## Updating a game

Replace the folder with the new version's files. Saves stay in the browsers, because they're
kept under the game's `id`.
