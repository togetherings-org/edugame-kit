"""Play steps for `edugame kolibri-test` and the kit's browser test (see Number Hunt's, and edugame/kolibri_test.py)."""
import re


def first_visit(game):
    # Level 1, all ten right
    game.click("button.level[data-level=to-10]")
    game.check(game.wait_for("!document.getElementById('play').hidden"), "the round started")
    for n in range(10):
        a, b = map(int, re.findall(r"\d+", game.text("#sum"))[:2])
        game.fill("#answer", a + b)
        game.press("Enter")
        if n < 9:
            game.wait_for("document.getElementById('answer').value === ''")
    game.check(game.wait_for("!document.getElementById('done').hidden"), "the round finished")
    game.check(game.text("#done-right") == "10 of 10", "all right: %s" % game.text("#done-right"))
    game.expect_complete = True


def came_back(game):
    game.wait_for("document.querySelector('button.level.passed') !== null")
    status = game.text("button.level[data-level=to-10] .status")
    game.check(status.startswith("Best: 10 of 10"), "came back with: %s" % status)
    game.check(game.js("document.querySelector('button.level.next').getAttribute('data-level')") == "to-20", "level 2 is next")
