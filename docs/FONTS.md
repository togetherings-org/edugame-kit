# Fonts

Without a setting, a game's text is in whatever font the device has, so it looks different on each one. The kit has fonts
chosen for reading, which go inside the game: they work offline, on any device, with nothing to install.

```json
"fonts": { "text": "atkinson" }
```

in `edugame.json` is enough for the kit's own parts (the header, Options, How to play, About, and the website). In the game's CSS, use
the variable wherever it names a font:

```css
body { font: 1.125rem/1.5 var(--eg-text-font, system-ui, sans-serif); }
```

New games made with `edugame new` start with it. A game that doesn't choose a font has the same files as before.

## Which font for what

| Font | Use it for |
|---|---|
| **Atkinson Hyperlegible Next** (`"text": "atkinson"`) | Everything people read: explanations, questions, answers, buttons, scores, labels. It was made by the Braille Institute for people with low vision: letters that are easy to mix up (I l 1, O 0, B 8) each have a shape of their own. Its zero has a slash. |
| **Andika** (`"text": "andika"`) | The same, for people learning to read, in almost any language written with Latin letters. It was made by SIL, with simple shapes like the ones taught in schools (a one-storey a). |
| **Atkinson Hyperlegible Mono** (`"mono": true`) | Where every letter needs the same width: sentences to type, code, and columns of letters. In CSS: `var(--eg-mono-font)`. Not for ordinary text, which is slower to read in it. |
| **A title font of the game's own** | A few big, short words: the game's name, a lesson's title, "You passed!". Never a button. This is where a game gets its character. See [LOOK.md](LOOK.md#the-title-font). |
| **The kit's symbols** | ✓ ✗ ★ ⓘ ⚙ and arrows. They always come from the kit's symbol font, whatever font is beside them, so they look the same everywhere. |

**Some advice**

- **One font for reading, and at most one or two for titles.** More looks untidy, and makes the game bigger.
- **Never put a sentence in a title font.** Scripts and heavy fonts are hard to read below about 20 pixels.
- **There are two weights, regular (400) and bold (700).** Use bold for a word or a button, not for a paragraph.
- **Leave room.** Lines about 1.5 times the height of the letters, and short lines, help readers with dyslexia as much as the choice of
  font does. We found no good evidence that any font alone helps with dyslexia, so don't say that a game's font does.
- **Text in `rem`,** so Text size in Options reaches it.
- **Symbols of a subject** (♯ ♭ ♮ in music) should come from the font the game draws that subject with, so they match. Name
  that font first, with a `unicode-range` of only those characters.

## Languages

`"text": "atkinson"` uses Atkinson in every language whose letters it has: English, French, Spanish, Portuguese, and most others
in Europe. **The kit changes to Andika by itself** in a language with letters it lacks, so its words don't mix two fonts: Krio, Mende, and
Temne (ɛ ɔ ŋ), Hausa, Yoruba, Igbo, Ewe, Fula, Wolof, Vietnamese, and many more. A language neither has, like Arabic or Japanese, keeps the device's
font: [LANGUAGES.md](LANGUAGES.md#fonts-for-other-scripts) says how to add one.

A name or two from elsewhere doesn't change a language's font: only that letter is in the device's own.

Each zip gets only what its words and content need:

| | In each zip |
|---|---|
| Atkinson, for English, French, Spanish, or Portuguese | 22 KB |
| with more accented letters (ş, ł, ő) | 36 KB |
| Andika, for French or English | 27 KB |
| Andika, with African or Vietnamese letters | 97 KB |
| Mono, as well | 18 KB (31 KB with more letters) |

A browser loads only the files a page uses. Letters written in the game's JavaScript, not in `lang/` or its content, aren't
counted: put words in `lang/`.

## Credits

The fonts are free under the SIL Open Font License, which goes in each zip (`edugame-fonts/OFL.txt`). **The About panel names the
fonts in use by itself**, for the language shown. List the game's own fonts with that licence, like its title font, and they're in the
same line:

```json
"fonts": { "text": "atkinson", "credits": ["Besley (Owen Earl)"] }
```

A font with another licence goes in `"credits"` in `lang/`, with the licence's name.

## Changing the kit's fonts

`tools/text_fonts.py` cuts them from the originals and says where to get those. They have names of the kit's own in CSS (EduGame Text, EduGame Mono,
EduGame Reader), since a changed copy of Andika may not use its name.
