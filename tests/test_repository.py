"""edugame check's notes on a game's repository, and what edugame new writes for Togetherings' own games."""
import json
import os

from edugame import cli, project as projects, repository


def new(tmp_path, *more):
    folder = str(tmp_path / "my-game")
    cli.main(["new", folder, "--github", "--title", "My game"] + list(more))
    return folder


def read(folder, name):
    with open(os.path.join(folder, name), encoding="utf-8") as f:
        return f.read()


def test_anyones_game_says_nothing_about_faya_games(tmp_path):
    folder = new(tmp_path, "--repo", "someone/my-game", "--id", "org.example.my-game")
    readme = read(folder, "README.md")
    assert readme.startswith('# <img src="icon.svg" alt="" width="32" height="32"> My game\n')
    assert "https://someone.github.io/my-game/" in readme
    assert "faya.games" not in readme and "Faya Games" not in readme
    assert "togetherings-org/plans" not in read(folder, "CLAUDE.md")
    assert repository.check(projects.load(folder)) == []


def test_togetherings_own_game_has_its_links_and_rules(tmp_path):
    folder = new(tmp_path, "--repo", "togetherings-org/my-game", "--id", "org.togetherings.my-game")
    readme = read(folder, "README.md")
    assert "**[Play it](https://faya.games/my-game/)**" in readme
    assert "/releases/latest) · [What's next](https://faya.games/plans/#my-game)\n" in readme
    assert readme.endswith("a project by [Togetherings](https://github.com/togetherings-org).\n")
    assert "{{" not in readme
    assert "from-owner" in read(folder, "CLAUDE.md")
    assert repository.check(projects.load(folder)) == []


def test_with_a_develop_branch_too(tmp_path):
    folder = new(tmp_path, "--repo", "togetherings-org/my-game", "--develop")
    claude = read(folder, "CLAUDE.md")
    assert claude.index("from-owner") < claude.index("Work goes to `develop`")
    assert claude.count("The version changes only") == 1


def test_what_is_missing_is_noted(tmp_path):
    folder = new(tmp_path, "--repo", "togetherings-org/my-game", "--id", "org.togetherings.my-game")
    os.remove(os.path.join(folder, "CHANGELOG.md"))
    with open(os.path.join(folder, "README.md"), "w", encoding="utf-8") as f:
        f.write("# My game\n")
    notes = repository.check(projects.load(folder))
    assert len(notes) == 4
    for bit in ("no CHANGELOG.md", "in the title", "what's next", "where the game belongs"):
        assert any(bit in n for n in notes), bit
    cli.main(["check", folder])                             # only notes: it doesn't stop


def test_a_folder_that_is_no_repository_gets_no_notes(tmp_path):
    folder = str(tmp_path / "plain")
    cli.main(["new", folder])
    os.remove(os.path.join(folder, "README.md"))
    assert repository.check(projects.load(folder)) == []


def test_test_pictures_never_ship(tmp_path):
    folder = new(tmp_path)
    path = os.path.join(folder, "edugame.json")
    data = json.loads(read(folder, "edugame.json"))
    data["exclude"] = [e for e in data["exclude"] if "screenshots" not in e]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    for name in ("games-page-screenshots", "kolibri-screenshots"):
        os.makedirs(os.path.join(folder, name))
        open(os.path.join(folder, name, "a.png"), "wb").close()
    assert not [f for f in projects.load(folder).files() if "screenshots" in str(f)]
