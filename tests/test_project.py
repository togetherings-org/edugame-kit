import json
import os

import pytest

from edugame import project as projects
from tests.helpers import GAMES, copy_game


def edit(folder, **changes):
    path = os.path.join(folder, "edugame.json")
    data = json.load(open(path))
    for k, v in changes.items():
        if v is None:
            data.pop(k, None)
        else:
            data[k] = v
    json.dump(data, open(path, "w"))


def problems(folder):
    with pytest.raises(projects.ProjectError) as e:
        projects.load(folder)
    return " ".join(e.value.problems)


def test_examples_and_templates_are_valid_and_fully_translated():
    for folder in GAMES:
        p = projects.load(folder)
        assert p.type in ("saved", "scored") and p.title
        assert projects.missing_strings(p) == {}, folder
        assert "lang/en.json" not in p.files() and "edugame.json" not in p.files()


def test_the_type_decides_scoring(tmp_path):
    folder = copy_game("saved", tmp_path)
    edit(folder, type="server")
    assert "Server Games are made for Edugame Hub" in problems(folder)
    edit(folder, type="saved", scoring={"order": "asc"})
    assert "Saved Games don't keep scores" in problems(folder)
    edit(folder, type="scored", scoring=None)
    assert "Scored Games need a scoring section" in problems(folder)
    edit(folder, scoring={"order": "up", "grade": {"full": 1, "zero": 1}})
    found = problems(folder)
    assert "scoring.order" in found and "scoring.grade" in found


def test_languages_need_their_words(tmp_path):
    folder = copy_game("scored", tmp_path)
    edit(folder, languages=["en", "pt"])
    assert "lang/pt.json is missing" in problems(folder)
    edit(folder, languages=["EN"])
    assert "languages must list language codes" in problems(folder)
    edit(folder, languages=["fr", "en"])
    p = projects.load(folder)
    assert p.language == "fr" and p.title == "Mon jeu"
    with open(os.path.join(folder, "lang", "en.json"), "w") as f:
        json.dump({"title": "My game"}, f)
    assert "en" in projects.missing_strings(projects.load(folder))


def test_the_start_page_loads_the_helper_and_generated_files_arent_kept(tmp_path):
    folder = copy_game("saved", tmp_path)
    page = os.path.join(folder, "index.html")
    open(page, "w").write("<p>no scripts</p>")
    open(os.path.join(folder, "imsmanifest.xml"), "w").write("<x/>")
    found = problems(folder)
    assert "must load edugame.js" in found and "Remove imsmanifest.xml" in found


def test_hub_manifest_takes_words_from_the_default_language():
    p = projects.load(os.path.join(os.path.dirname(GAMES[0]), "number-hunt"))
    m = p.hub_manifest()
    assert m["type"] == "scored" and m["title"] == "Number Hunt" and m["languages"] == ["en", "fr"]
    score, time, plays = m["scoring"]["fields"]
    assert score == {"key": "score", "label": "Guesses", "unit": "guesses", "order": "asc", "min": 1, "max": 1000,
                     "source": "game", "total": "sum"}
    assert time["source"] == "time" and time["seconds"] and plays["source"] == "plays"
    assert m["scoring"]["rank_by"] == ["score", "time"] and m["scoring"]["counts"] == "first"
    assert "grade" not in m["scoring"]  # only for learning systems
    assert m["settings"][0]["key"] == "max"


def test_edugame_hub_accepts_every_kit_manifest():
    mf = pytest.importorskip("edugame_hub.manifest")
    for folder in GAMES:
        m = mf.validate(projects.load(folder).hub_manifest())
        assert m.in_channels
        if m.type == "scored":
            # In a channel, the plugin reads the kit's boards with the scoreboard built from scoring: the short
            # form's one score and time, or the fields in order (the scored starter: right, then time).
            scoring = projects.load(folder).data["scoring"]
            first = [f["key"] for f in scoring["fields"]][:2] if "fields" in scoring else ["score", "time"]
            assert [f["key"] for f in m.channel_spec["fields"]][:2] == first


# How each of our existing games scores, written as an edugame.json scoring section.
EXISTING = {
    # Lit Typing: accuracy, then speed, both higher is better; a board for each
    # lesson and one for them all; only passed lessons count (finish(..., {passed: false})).
    "lit": {
        "fields": [
            {"key": "acc", "label": "accuracy", "unit": "%", "order": "desc", "min": 0, "max": 100, "total": "average"},
            {"key": "wpm", "label": "speed", "unit": "wpm", "order": "desc", "total": "average"},
            {"key": "plays", "label": "times_played", "source": "plays"},
        ],
        "rank_by": ["acc", "wpm"],
        "counts": "best",
        "boards": {"label": "lesson", "total": {"label": "all_lessons", "count_label": "lessons_passed"}},
        "grade": {"field": "acc", "full": 100, "zero": 50},
    },
    # Singe Maps: accuracy (higher is better), then time (lower is better); a board
    # for each map and mode.
    "singe": {
        "fields": [
            {"key": "acc", "label": "accuracy", "unit": "%", "order": "desc", "total": "average"},
            {"key": "time", "label": "time", "source": "time", "order": "asc", "total": "sum"},
            {"key": "plays", "label": "times_played", "source": "plays"},
        ],
        "rank_by": ["acc", "time"],
        "counts": "best",
        "boards": {"label": "map", "names": {"sierra_leone": "sierra_leone", "sierra_leone_flags": "sierra_leone_flags"},
                   "total": True},
    },
    # Sparkle: points for each daily word, added up; no time at all; a board for each language
    # (English and French players aren't ranked together), and no total.
    "sparkle": {
        "fields": [
            {"key": "score", "label": "score_label", "unit": "score_unit", "order": "desc", "min": 0, "max": 10, "total": "sum"},
            {"key": "plays", "label": "days_played", "source": "plays"},
        ],
        "rank_by": ["score"],
        "counts": "total",
        "boards": {"label": "board_label", "names": {"en": "board.en", "fr": "board.fr"}},
    },
}


def test_the_kit_can_score_every_existing_game(tmp_path):
    mf = pytest.importorskip("edugame_hub.manifest")
    for name, scoring in EXISTING.items():
        folder = copy_game("scored", tmp_path / name)
        edit(folder, scoring=scoring)
        p = projects.load(folder)
        m = mf.validate(p.hub_manifest())
        spec = m.scoring
        assert spec["saved_data"]["format"] == "kit", name
        if name == "lit":
            assert [f["order"] for f in spec["fields"][:2]] == ["desc", "desc"] and spec["boards"]["total"]
            assert spec["fields"][0]["label"] == "accuracy"  # a word the template doesn't translate is used as is
        if name == "singe":
            assert [(f["key"], f["order"]) for f in spec["fields"][:2]] == [("acc", "desc"), ("time", "asc")]
        if name == "sparkle":
            assert [f["key"] for f in spec["fields"]] == ["score", "plays"] and spec["counts"] == "total"
            assert spec["rank_by"] == ["score"] and sorted(spec["boards"]["names"]) == ["en", "fr"]
            assert not spec["boards"]["total"]


def test_the_catalogue_section_is_checked(tmp_path):
    folder = copy_game("saved", tmp_path)
    good = {"category": "lesson", "kolibri": {"categories": ["digital_literacy"], "activities": ["practice"]},
            "themes": ["computers"], "players": "solo", "listed": True}
    edit(folder, catalogue=good)
    projects.load(folder)                                   # all fine
    edit(folder, catalogue={"category": "tool"})
    projects.load(folder)                                   # a tool needs no Kolibri categories
    edit(folder, catalogue={"category": "course", "kolibri": {"categories": ["music"], "subjects": ["x"]},
                            "colour": "red", "players": "many", "minutes": "10", "themes": ["Sierra Leone"],
                            "listed": "no"})
    found = problems(folder)
    for bit in ("catalogue.category must be lesson, game, or tool", "'colour' isn't a catalogue setting",
                "Kolibri's labels are", "catalogue.players", "catalogue.minutes isn't used any more", "catalogue.themes",
                "catalogue.listed"):
        assert bit in found, bit
    edit(folder, catalogue={"category": "game", "kolibri": {"categories": ["maths"]}})
    assert "'maths' isn't one of Kolibri's categories" in problems(folder)
    edit(folder, catalogue={"category": "game"})
    assert "give at least one of Kolibri's categories" in problems(folder)


def test_a_package_can_have_kolibri_labels_of_its_own(tmp_path):
    from edugame import catalogue
    game = {"category": "game", "kolibri": {"categories": ["social_sciences"], "activities": ["practice"]}, "players": "solo"}
    easy = {"id": "easy", "catalogue": {"kolibri": {"needs": ["for_beginners"], "levels": ["lower_primary"]}}}
    mixed = catalogue.for_package(game, easy)
    assert mixed["kolibri"] == {"categories": ["social_sciences"], "activities": ["practice"], "needs": ["for_beginners"],
                                "levels": ["lower_primary"]}
    assert mixed["players"] == "solo" and game["kolibri"] == {"categories": ["social_sciences"], "activities": ["practice"]}
    assert catalogue.for_package(game, {"id": "hard"}) == game        # no labels of its own: the game's
    found = []
    catalogue.check_package(easy["catalogue"], found, "packages[0]")
    assert found == []
    catalogue.check_package({"kolibri": {"needs": ["beginners"]}, "themes": ["x"]}, found, "packages[0]")
    assert any("'beginners' isn't one of Kolibri's needs" in p for p in found), found
    assert any("not 'themes'" in p for p in found), found


def test_a_game_or_a_package_can_say_it_never_finishes(tmp_path):
    from tests.test_languages import packaged
    folder = packaged(tmp_path)
    p = projects.load(folder)
    assert p.completes is True and "completes" not in p.config()        # nothing new in the builds of games that finish
    edit(folder, completes=False)
    p = projects.load(folder)
    assert p.config()["completes"] is False
    assert p.variant("lesson-01").config()["completes"] is False        # its packages too ...
    data = json.load(open(os.path.join(folder, "edugame.json"), encoding="utf-8"))
    data["packages"][0]["completes"] = True                              # ... unless they say otherwise
    edit(folder, packages=data["packages"])
    p = projects.load(folder)
    assert "completes" not in p.variant("lesson-01").config() and p.variant("lesson-02").completes is False
    data["packages"][1]["completes"] = "no"
    edit(folder, completes="never", packages=data["packages"])
    found = problems(folder)
    assert "completes must be true or false" in found and "packages[1].completes must be true or false" in found
