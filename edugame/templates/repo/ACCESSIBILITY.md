# Accessibility

What {{title}} does so that everyone can play it, and what it doesn't do yet. If something stops you from playing,
please [open an issue](../../issues/new/choose) and say what you use (a keyboard, a screen reader, a phone ...):
we'd like to fix it.

## Every game made with Edugame Kit

These come with the kit, in every game:

- **Light, dark, and automatic themes**, in Options (⚙).
- **Text size**: Normal, Larger, and Largest, in Options.
- **High contrast** on the kit's header and panels: text 4.5:1 against its background, and 3:1 for the edges of
  things to press, in both themes.
- **How to play** (?, or the `?` key): the game's rules and its keyboard controls.
- **Screen reader names** for the header's buttons (? ⓘ ⚙), in the player's language, and panels that keep the
  keyboard inside while they're open (Escape closes them).
- **The player's language**, chosen in Options, with the words for the keys of that language's usual keyboard.

## What {{title}} does

(Tick what the game does, and say how. Edugame Kit's
[docs/ACCESSIBILITY.md](https://github.com/togetherings-org/edugame-kit/blob/main/docs/ACCESSIBILITY.md) explains
each one and how to check it.)

- [ ] **Keyboard:** everything a mouse or a finger can do, a key can do, and the keys are in the list of keys.
- [ ] **Screen readers:** right and wrong answers and new questions are read out (`EduGame.say`, `EduGame.prompt`),
  and every button that shows only a symbol has a name.
- [ ] **Colour:** colour never carries meaning alone (there's also a mark, a word, or a shape), and the colours that
  must be told apart stay apart with colour blindness.
- [ ] **Contrast:** `edugame check` notes no colours that are hard to see, in either theme.
- [ ] **Text size:** text is sized in `rem`, so the Text size option makes it bigger.
- [ ] **Motion:** anything that moves, flashes, or pulses stops when the device asks for less motion.
- [ ] **Touch:** things to tap are big enough, and labels stay on the screen near an edge.
- [ ] **Time:** no time limit, or a way to play without one.

## Known gaps

(What doesn't work yet, for whom, and whether there's a way around it. "None known" when there are none.)
