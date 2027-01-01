"""What `edugame check` notes about a game's repository on GitHub: its README and the files everyone looks for.

Only notes, never problems: a game plays the same without them. Nothing is said about a folder that isn't a repository
with GitHub workflows (.github), like the kit's own examples.
"""
import os
import re

from . import notes as change_notes

#: Togetherings' own games have a few things more (their ids start with this).
TOGETHERINGS = "togetherings-org"
OWN_ID = "org.togetherings."
FILES = ("LICENSE", "CHANGELOG.md", "ACCESSIBILITY.md")


def root(folder):
    """The repository a game's folder is in: the folder itself, or the one above it (Sparkle's game is in game/)."""
    folder = os.path.abspath(folder)
    for place in (folder, os.path.dirname(folder)):
        if os.path.isdir(os.path.join(place, ".github")):
            return place
    return None


def check(project):
    """Notes about the repository's README and files, as a list of sentences."""
    top = root(project.folder)
    if not top:
        return []
    notes = change_notes.problems(change_notes.root(project.folder))
    missing = [f for f in FILES if not os.path.exists(os.path.join(top, f))
               and not os.path.exists(os.path.join(project.folder, f))]
    if missing:
        notes.append("the repository has no %s." % ", ".join(missing))
    try:
        with open(os.path.join(top, "README.md"), encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return notes + ["the repository has no README.md."]
    title = re.search(r"^# .*$", text, re.M)
    if not title or "<img " not in title.group(0):
        notes.append('README.md: put the icon beside the name, in the title: # <img src="%s" alt="" width="32" '
                     'height="32"> %s' % (project.data.get("icon", "icon.svg"), project.title))
    if str(project.data.get("id", "")).startswith(OWN_ID):
        if "faya.games/plans/#" not in text:
            notes.append("README.md has no link to what's next: https://faya.games/plans/# and the repository's name.")
        if "A resource in [Faya Games](https://faya.games/)" not in text:
            notes.append("README.md doesn't end by saying where the game belongs: A resource in [Faya Games]"
                         "(https://faya.games/), a project by [Togetherings](https://github.com/togetherings-org).")
    return notes
