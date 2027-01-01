"""Change notes (changes/), the release notes made from them, and the draft release on GitHub."""
import json
import os

import pytest

from edugame import cli, notes, project as projects
from tests.helpers import copy_game


def write(top, **files):
    os.makedirs(os.path.join(str(top), "changes"), exist_ok=True)
    for name, text in files.items():
        with open(os.path.join(str(top), "changes", name.replace("__", ".") + ".md"), "w", encoding="utf-8") as f:
            f.write(text)


def changelog(top, text=None):
    path = os.path.join(str(top), "CHANGELOG.md")
    if text is not None:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    with open(path, encoding="utf-8") as f:
        return f.read()


OLD = "# Changelog\n\n## 0.1.0\n\n- The first version.\n"


def test_notes_join_the_changelog_after_a_release(tmp_path):
    changelog(tmp_path, OLD)
    write(tmp_path, b__change="- Second.\n- Third.\n", a__change="First, on\ntwo lines.", a__new="Something new.")
    assert notes.fold(str(tmp_path), "0.2.0") == 3
    assert changelog(tmp_path) == ("# Changelog\n\n## 0.2.0\n\n### What's new\n\n- Something new.\n\n### Changes\n\n- First, on\n  two lines.\n"
                                   "- Second.\n- Third.\n\n## 0.1.0\n\n- The first version.\n")
    assert notes.files(str(tmp_path)) == []
    before = changelog(tmp_path)
    assert notes.fold(str(tmp_path), "0.2.0") == 0 and changelog(tmp_path) == before      # a second time changes nothing


def test_a_section_already_on_its_way_is_kept_with_the_notes(tmp_path):
    changelog(tmp_path, "# Changelog\n\n## 0.2.0\n\n- Written before.\n\n## 0.1.0\n\n- The first version.\n")
    write(tmp_path, later__change="Written after.")
    assert "- Written before.\n- Written after." in notes.release_notes(str(tmp_path), "0.2.0")
    notes.fold(str(tmp_path), "0.2.0")
    assert changelog(tmp_path) == "# Changelog\n\n## 0.2.0\n\n- Written before.\n- Written after.\n\n## 0.1.0\n\n- The first version.\n"


def test_two_pull_requests_that_start_the_same_version_agree(tmp_path):
    """Both join the same notes, so git sees the same change twice, not a conflict."""
    made = []
    for name in ("one", "two"):
        top = tmp_path / name
        top.mkdir()
        changelog(top, OLD)
        write(top, x__new="New.", x__change="Detail.")
        notes.fold(str(top), "0.2.0")
        made.append(changelog(top))
    assert made[0] == made[1]


def test_release_notes_put_whats_new_first_and_fold_the_details(tmp_path):
    changelog(tmp_path, OLD)
    write(tmp_path, x__new="A page for\neveryone.", x__change="- **Detail** that goes\n  over two lines (#7).\n- Another.\n\n```bash\na\nb\n```")
    text = notes.release_notes(str(tmp_path), "0.2.0")
    assert text.startswith("### What's new\n\n- A page for everyone.\n\n<details>\n<summary>All the changes</summary>\n\n- **Detail** that goes over two lines (#7).\n- Another.\n")
    assert "```bash\na\nb\n```" in text                 # code keeps its lines
    assert "first version" not in text
    assert notes.release_notes(str(tmp_path), "0.1.0").count("<details>") == 1
    assert notes.release_notes(str(tmp_path / "nothing"), "0.1.0") == ""


def test_names_that_would_be_missed_are_noted(tmp_path):
    changelog(tmp_path, OLD)
    write(tmp_path, README="What this is.", good__new="Fine.", typo__news="Oops.", plain="Oops.", empty__change=" ")
    found = notes.problems(str(tmp_path))
    assert len(found) == 3 and all(n in " ".join(found) for n in ("typo.news.md", "plain.md", "empty.change.md"))


class GitHub:
    """Stands in for `gh api`."""
    def __init__(self, *releases):
        self.releases, self.sent = list(releases), []

    def __call__(self, *args, data=None):
        if data is None:
            return self.releases
        self.sent.append((args[1], args[2], data))


def test_the_draft_is_made_then_kept_up_to_date(tmp_path):
    changelog(tmp_path, OLD)
    write(tmp_path, x__new="New.")
    github = GitHub({"id": 1, "tag_name": "v0.1.0", "draft": False, "body": ""})
    assert "Made" in notes.draft(str(tmp_path), "0.2.0", "My game", "a/b", gh=github)
    method, path, data = github.sent[0]
    assert (method, path) == ("POST", "repos/a/b/releases")
    assert (data["tag_name"], data["name"], data["draft"], data["target_commitish"]) == ("v0.2.0", "My game 0.2.0", True, "main")
    # GitHub gives back Windows line endings; it's still untouched, so the next change updates it
    made = {"id": 2, "tag_name": "v0.2.0", "draft": True, "body": data["body"].replace("\n", "\r\n")}
    write(tmp_path, y__new="More.")
    github = GitHub(made)
    notes.draft(str(tmp_path), "0.2.0", "My game", "a/b", gh=github)
    assert github.sent[0][:2] == ("PATCH", "repos/a/b/releases/2") and "- New.\n- More." in github.sent[0][2]["body"]
    # a version raised before it's released keeps the one draft
    github = GitHub(made)
    notes.draft(str(tmp_path), "0.3.0", "My game", "a/b", gh=github)
    assert github.sent[0][1].endswith("/2") and github.sent[0][2]["tag_name"] == "v0.3.0"


@pytest.mark.parametrize("release, says", [
    ({"id": 1, "tag_name": "v0.2.0", "draft": False, "body": "x"}, "already published"),
    ({"id": 1, "tag_name": "v0.2.0", "draft": True, "body": "The owner's own words"}, "left as it is"),
    ({"id": 1, "tag_name": "v0.2.0", "draft": True, "body": "Changed\n<!-- edugame-notes 0123456789abcdef -->"}, "left as it is"),
])
def test_a_published_release_or_a_draft_the_owner_changed_is_never_touched(tmp_path, release, says):
    changelog(tmp_path, OLD)
    write(tmp_path, x__new="New.")
    github = GitHub(release)
    assert says in notes.draft(str(tmp_path), "0.2.0", "My game", "a/b", gh=github)
    assert github.sent == []


def test_no_notes_no_draft(tmp_path):
    changelog(tmp_path, OLD)
    github = GitHub()
    assert "no notes" in notes.draft(str(tmp_path), "0.2.0", "My game", "a/b", gh=github) and github.sent == []


def test_next_version_changes_the_game_and_joins_the_notes(tmp_path, capsys):
    folder = copy_game("saved", tmp_path)
    changelog(folder, OLD)
    write(folder, x__new="New.")
    assert not [f for f in projects.load(folder).files() if "changes" in f]               # never in a zip
    was = json.load(open(os.path.join(folder, "edugame.json"), encoding="utf-8"))
    cli.main(["next-version", "0.2.0", folder])
    now = json.load(open(os.path.join(folder, "edugame.json"), encoding="utf-8"))
    assert now == dict(was, version="0.2.0")
    assert "- New." in changelog(folder) and "1 change note(s)" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="already 0.2.0"):
        cli.main(["next-version", "0.2.0", folder])


def test_a_game_in_a_folder_of_its_repository(tmp_path):
    """Sparkle's game is in game/, and its CHANGELOG.md and changes/ are above it."""
    os.makedirs(str(tmp_path / "repo"))
    folder = copy_game("saved", tmp_path / "repo")
    if os.path.exists(os.path.join(folder, "CHANGELOG.md")):
        os.remove(os.path.join(folder, "CHANGELOG.md"))
    top = os.path.dirname(folder)
    changelog(top, OLD)
    assert notes.root(folder) == top


def test_the_kits_own_notes_are_all_used():
    top = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assert notes.problems(top) == []
