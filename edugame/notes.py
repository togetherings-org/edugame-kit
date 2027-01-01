"""
Change notes: what each pull request changes, in small files of their own, joined at release time (docs/RELEASING.md).

    changes/report-a-problem.new.md       what anyone would want to know, in plain words
    changes/report-a-problem.games.md     what games need to do (for the kit)
    changes/report-a-problem.change.md    the details

So two pull requests never add to the same lines of CHANGELOG.md. The names are laid out as in towncrier
(https://towncrier.readthedocs.io), a Python program for the same job.

    edugame release-notes FOLDER          prints the next release's notes
    edugame draft-release FOLDER          puts them in a draft release on GitHub (the workflow runs it)
    edugame next-version 0.7.0 FOLDER     after a release: joins its notes into CHANGELOG.md, and starts the next version

Standard library only; draft-release runs GitHub's own `gh`.
"""
import collections
import hashlib
import json
import os
import re
import subprocess

FOLDER = "changes"
KINDS = collections.OrderedDict([("new", "What's new"), ("games", "What games need to do"), ("change", "Changes")])
NAME = re.compile(r"^[a-z0-9][a-z0-9_-]*\.(%s)\.md$" % "|".join(KINDS))
VERSION = re.compile(r"^\d+\.\d+\.\d+$")
#: At the end of a draft's notes: what they were when this made them, to tell whether the owner has changed them since.
MARK = re.compile(r"\n*<!-- edugame-notes ([0-9a-f]{16}) -->\s*$")


def root(folder):
    """The folder with CHANGELOG.md: the game's own, or the one above it (Sparkle's game is in game/)."""
    folder = os.path.abspath(folder)
    for place in (folder, os.path.dirname(folder)):
        if os.path.isfile(os.path.join(place, "CHANGELOG.md")):
            return place
    return folder


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def files(top):
    """The note files, in order."""
    place = os.path.join(top, FOLDER)
    return sorted(n for n in os.listdir(place) if NAME.match(n)) if os.path.isdir(place) else []


def problems(top):
    """Files in changes/ that would be missed, as a list of sentences."""
    place, out = os.path.join(top, FOLDER), []
    for n in sorted(os.listdir(place)) if os.path.isdir(place) else []:
        if n.startswith(".") or n == "README.md":
            continue
        if not NAME.match(n):
            out.append("changes/%s isn't used: a note's name is like my-change.new.md, and ends in %s."
                       % (n, " or ".join(".%s.md" % k for k in KINDS)))
        elif not _read(os.path.join(place, n)).strip():
            out.append("changes/%s is empty." % n)
    return out


def _bullets(text):
    """A note as list items: its own list, or one item made from its words."""
    text = text.strip()
    return text if re.match(r"[-*] ", text) else "- " + text.replace("\n", "\n  ").replace("\n  \n", "\n\n")


def section(text, version):
    """(start, end) of a version's section in CHANGELOG.md, after its heading, or None."""
    m = re.search(r"^## %s\b.*\n" % re.escape(version), text, re.M)
    if not m:
        return None
    after = re.search(r"^## ", text[m.end():], re.M)
    return m.end(), m.end() + after.start() if after else len(text)


def gather(top, version):
    """{kind: text}: what CHANGELOG.md already says about this version, then the notes in changes/."""
    found = collections.OrderedDict((k, []) for k in KINDS)
    path = os.path.join(top, "CHANGELOG.md")
    text = _read(path) if os.path.isfile(path) else ""
    at = section(text, version)
    if at:
        kind, names = "change", {v: k for k, v in KINDS.items()}
        for part in re.split(r"^(### .*)\n", text[at[0]:at[1]], flags=re.M):
            title = part[4:].strip() if part.startswith("### ") else None
            if title is not None:
                kind = names.get(title, "change")
                if title not in names:
                    found["change"].append("**%s**" % title)
            elif part.strip():
                found[kind].append(part.strip())
    for n in files(top):
        words = _read(os.path.join(top, FOLDER, n))
        if words.strip():
            found[n.split(".")[-2]].append(_bullets(words))
    return collections.OrderedDict((k, "\n".join(v) if k != "change" else _join(v)) for k, v in found.items() if v)


def _join(parts):
    """Lists one after another; a heading or a paragraph has an empty line around it."""
    out = parts[0]
    for a, b in zip(parts, parts[1:]):
        out += ("\n" if b.startswith("- ") and not a.startswith("**") else "\n\n") + b
    return out


def _sections(found):
    if list(found) == ["change"]:
        return found["change"]                     # nothing else: no headings needed
    return "\n\n".join("### %s\n\n%s" % (KINDS[k], v) for k, v in found.items())


def fold(top, version):
    """After a release: its notes go into CHANGELOG.md, and their files go. Returns how many there were."""
    used = files(top)
    if not used:
        return 0
    path = os.path.join(top, "CHANGELOG.md")
    text, words = _read(path) if os.path.isfile(path) else "# Changelog\n", _sections(gather(top, version))
    at = section(text, version)
    if at:
        text = text[:at[0]] + "\n" + words + "\n" + ("\n" + text[at[1]:] if text[at[1]:] else "")
    else:
        first = re.search(r"^## ", text, re.M)
        here = first.start() if first else len(text)
        before = text[:here].rstrip("\n") + "\n\n" if text[:here].strip() else ""
        text = before + "## %s\n\n%s\n" % (version, words) + ("\n" + text[here:] if text[here:] else "")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    for n in used:
        os.remove(os.path.join(top, FOLDER, n))
    return len(used)


def unwrap(text):
    """One line for each paragraph or list item: GitHub shows every line break in a release's notes."""
    out, code = [], False
    for line in text.split("\n"):
        fence = line.strip().startswith("```")
        starts = re.match(r"\s*([-*+] |\d+\. |#|\||>|<|```)", line)
        if out and not code and not fence and line.strip() and not starts and out[-1].strip() \
                and not re.match(r"\s*(#|\||<|```)", out[-1]):
            out[-1] = out[-1].rstrip() + " " + line.strip()
        else:
            out.append(line)
        code = code != fence
    return "\n".join(out)


def release_notes(top, version):
    """The notes for a release on GitHub: what's new first, and the details folded away when there's something above them."""
    found = gather(top, version)
    if not found:
        return ""
    if "change" in found and len(found) > 1:
        details = "<details>\n<summary>All the changes</summary>\n\n%s\n\n</details>" % found.pop("change")
        return unwrap(_sections(found) + "\n\n" + details) + "\n"
    return unwrap(_sections(found)) + "\n"


# ---------------------------------------------------------------- the draft on GitHub

def _gh(*args, data=None):
    p = subprocess.run(["gh", "api"] + list(args) + (["--input", "-"] if data is not None else []), text=True, encoding="utf-8",
                       input=json.dumps(data) if data is not None else None, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode:
        raise RuntimeError("GitHub said no: %s" % (p.stderr.strip() or p.stdout.strip()))
    return json.loads(p.stdout) if p.stdout.strip() else None


def _sum(text):
    return hashlib.sha256(text.replace("\r\n", "\n").strip().encode("utf-8")).hexdigest()[:16]


def untouched(body):
    """Whether a draft's notes are as draft() wrote them."""
    m = MARK.search((body or "").replace("\r\n", "\n"))
    return bool(m) and _sum(body.replace("\r\n", "\n")[:m.start()]) == m.group(1)


def draft(top, version, name, repo, branch="main", gh=_gh):
    """Makes the draft release for this version, or brings it up to date. Returns what it did, as a sentence.

    A published release, or a draft the owner has changed, is never touched."""
    tag, words = "v" + version, release_notes(top, version)
    releases = gh("repos/%s/releases?per_page=100" % repo) or []
    same = [r for r in releases if r["tag_name"] == tag]
    if [r for r in same if not r["draft"]]:
        return "%s is already published. The next change to the version starts the next draft." % tag
    if not words:
        return "There are no notes for %s yet, so there's no draft." % tag
    data = {"tag_name": tag, "target_commitish": branch, "name": "%s %s" % (name, version), "draft": True,
            "body": "%s\n<!-- edugame-notes %s -->" % (words, _sum(words))}
    if same and not untouched(same[0].get("body")):
        return "You've changed the draft for %s, so it's left as it is." % tag
    # The draft of a version that was raised before it was released (0.6.1, then 0.7.0) becomes this one's.
    old = same or [r for r in releases if r["draft"] and untouched(r.get("body"))]
    if old:
        gh("-X", "PATCH", "repos/%s/releases/%s" % (repo, old[0]["id"]), data=data)
        return "The draft for %s is up to date." % tag
    gh("-X", "POST", "repos/%s/releases" % repo, data=data)
    return "Made the draft for %s." % tag
