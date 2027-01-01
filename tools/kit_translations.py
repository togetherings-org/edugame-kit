"""
The spreadsheets for translators of everything the kit itself says: the words in every game (Options, About, How to
play, Download ...), the agreed names (keys, languages, games), and the words of the starter games and the examples.

    python tools/kit_translations.py                  docs/translations/<code>.csv, for every language the kit has
    python tools/kit_translations.py --check          only checks they're up to date (a unit test does this too)
    python tools/kit_translations.py --apply fr.csv   puts a returned spreadsheet's changes back into the kit

They're the same spreadsheets as a game's (`edugame review`): a translator writes under Suggestion. Changed a word in
KIT_WORDS or KIT_NAMES (edugame/runtime/edugame.js), or in a starter's lang/? Run this again. Standard library only.
"""
import argparse
import collections
import csv
import json
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from edugame import project as projects, review  # noqa: E402

RUNTIME = os.path.join(ROOT, "edugame", "runtime", "edugame.js")
OUT = os.path.join(ROOT, "docs", "translations")
FILE = "edugame/runtime/edugame.js"
#: The words that are only on games' websites ("Report a problem")
REPORT = "edugame/runtime/report.js"
GAMES = ("edugame/templates/saved", "edugame/templates/scored", "examples/memory-match", "examples/number-hunt", "examples/quick-sums")
PAIR = re.compile(r'"(kit\.[^"]+)":\s*("(?:[^"\\]|\\.)*")')
NOTES = {
    "kit.keys_help": "The keys that open the panel, not words: leave it as it is.",
    "kit.keys_help_does": "What the ? key does, in the list of keys.",
    "kit.save_newer": "For someone whose progress was saved by a newer version of the game.",
    "kit.report_zip": "One of the answers to \"Where did it happen?\"",
    "kit.report_else": "One of the answers to \"Where did it happen?\"",
    "kit.screens": "The last link under \"Download {game}\" on a game's website, to a page for looking at each part of the game without playing it.",
    "kit.views": "At the bottom of a game's page on the website. {n} is a number.",
    "kit.views_stats": "A link, after \"Views for this page: 1,234\". {name} is the counter's name.",
}


def _text():
    with open(RUNTIME, encoding="utf-8") as f:
        return f.read()


def blocks(text):
    """{language: (start, end)}: where each language's words are in the helper."""
    first = text.index("var KIT_WORDS = {")
    last = text.index("\n  };", first)
    starts = [(m.group(1), m.start()) for m in re.finditer(r'^    "?([\w-]+)"?: \{', text[first:last], re.M)]
    ends = [s for _, s in starts[1:]] + [last - first]
    return collections.OrderedDict((code, (first + s, first + e)) for (code, s), e in zip(starts, ends))


def words(text, code):
    start, end = blocks(text)[code]
    return collections.OrderedDict((k, json.loads(v)) for k, v in PAIR.findall(text[start:end]))


def drafts(text):
    return json.loads(re.search(r"<drafts> (\{.*?\}) </drafts>", text).group(1))


def languages(text=None):
    return [c for c in blocks(text or _text()) if c != "en"]


def inherited(text, code, read):
    """What a regional language (pt-BR) says: its own, or its base language's (pt)."""
    out = {}
    if "-" in code and code.split("-")[0] in blocks(text):
        out.update(read(code.split("-")[0]))
    out.update(read(code))
    return out


def rows(code):
    text = _text()
    english, now = words(text, "en"), inherited(text, code, lambda c: words(text, c))
    names = projects.kit_names()
    named = inherited(text, code, lambda c: names.get(c, {}))
    out = []
    if code in drafts(text):
        out.append(review.draft_row(FILE, drafts(text)[code]))
    for key, value in english.items():
        out.append([FILE, key, value, now.get(key, ""), "", NOTES.get(key, "In every game: the header, Options, About, and other panels.")])
    with open(os.path.join(ROOT, *REPORT.split("/")), encoding="utf-8") as f:
        text = f.read()
    now = inherited(text, code, lambda c: words(text, c))
    for key, value in words(text, "en").items():
        out.append([REPORT, key, value, now.get(key, ""), "", NOTES.get(key, "In the \"Report a problem\" panel on games' websites.")])
    for group, terms in names["en"].items():
        for term in terms:
            out.append([FILE, "_names [%s]" % term, term, named.get(term, ""), "", review.NAME_NOTE % group])
    for folder in GAMES:
        game = projects.load(os.path.join(ROOT, *folder.split("/")))
        if code in game.languages:
            for row in review.rows(game, code):
                if row[1] != "_draft":
                    out.append([folder + "/" + row[0]] + row[1:])
    return out


def make(out_dir=OUT, check=False):
    """Writes (or with check, compares) the spreadsheets. Returns the ones that changed (or would)."""
    changed = []
    for code in languages():
        path, text, old = os.path.join(out_dir, code + ".csv"), review.csv_text(rows(code)), None
        if os.path.exists(path):
            with open(path, encoding="utf-8", newline="") as f:
                old = f.read()
        if old != text:
            changed.append(path)
            if not check:
                os.makedirs(out_dir, exist_ok=True)
                with open(path, "w", encoding="utf-8", newline="") as f:
                    f.write(text)
    return changed


def put_word(text, code, key, new):
    """The helper with one word changed in one language, or added after its last."""
    start, end = blocks(text)[code]
    block, value = text[start:end], json.dumps(new, ensure_ascii=False)
    found = re.search(r'("%s":\s*)"(?:[^"\\]|\\.)*"' % re.escape(key), block)
    if found:
        block = block[:found.start()] + found.group(1) + value + block[found.end():]
    else:
        at = list(PAIR.finditer(block))[-1].end()
        block = block[:at] + ', "%s": %s' % (key, value) + block[at:]
    return text[:start] + block + text[end:]


def put_name(text, code, term, new):
    first, last = text.index("/* <names> */") + len("/* <names> */"), text.index("/* </names> */")
    block = text[first:last]
    line = re.search(r'^(    "%s": )(\{.*\})(,?)$' % re.escape(code), block, re.M)
    names = json.loads(line.group(2), object_pairs_hook=collections.OrderedDict)
    names[term] = new
    block = block[:line.start()] + line.group(1) + json.dumps(names, ensure_ascii=False) + line.group(3) + block[line.end():]
    return text[:first] + block + text[last:]


def apply(path, code=None):
    """Puts a returned spreadsheet's changes in. Returns (changed rows, problems)."""
    code = code or os.path.splitext(os.path.basename(path))[0]
    text = _text()
    if code not in languages(text):
        raise ValueError("%s isn't one of the kit's languages (%s): keep the spreadsheet's name, or use --language."
                         % (code, ", ".join(languages(text))))
    with open(path, encoding="utf-8-sig", newline="") as f:
        table = list(csv.DictReader(f))
    if not table or any(c not in table[0] for c in review.COLUMNS[:5]):
        raise ValueError("%s isn't a review spreadsheet." % path)
    english, terms = words(text, "en"), {t for group in projects.kit_names()["en"].values() for t in group}
    now = inherited(text, code, lambda c: words(text, c))
    named = inherited(text, code, lambda c: projects.kit_names().get(c, {}))
    done, problems, games = [], [], collections.OrderedDict()
    for n, row in enumerate(table, start=2):
        rel, key = (row["File"] or "").strip(), (row["Key"] or "").strip()
        new = (row["Suggestion"] or "").strip() or (row["Translation"] or "").strip()
        if key == "_draft" or not new:
            continue
        if rel != FILE:
            folder = rel.rsplit("/lang/", 1)[0]
            if folder in GAMES:
                games.setdefault(folder, []).append(dict(row, File=rel[len(folder) + 1:]))
            else:
                problems.append("row %d: %s isn't one of the kit's files" % (n, rel))
            continue
        name = re.match(r"^_names \[(.*)\]$", key)
        if name and name.group(1) in terms:
            old = named.get(name.group(1), "")
            if new != old:
                text = put_name(text, code, name.group(1), new)
                done.append((rel, key, old, new))
        elif key in english:
            if new != now.get(key, ""):
                why = review.problems_with(new, english[key])
                if why:
                    problems.append("row %d (%s): %s" % (n, key, why))
                    continue
                text = put_word(text, code, key, new)
                done.append((rel, key, now.get(key, ""), new))
        else:
            problems.append("row %d: the kit has no word %s" % (n, key))
    if done:
        with open(RUNTIME, "w", encoding="utf-8") as f:
            f.write(text)
    for folder, part in games.items():
        with tempfile.TemporaryDirectory() as tmp:
            back = os.path.join(tmp, code + ".csv")
            with open(back, "w", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, review.COLUMNS, extrasaction="ignore")
                w.writeheader()
                w.writerows(part)
            made, wrong = review.apply(projects.load(os.path.join(ROOT, *folder.split("/"))), back)
        done += [(folder + "/" + r, k, a, b) for r, k, a, b in made]
        problems += ["%s: %s" % (folder, p) for p in wrong]
    return done, problems


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="only check they're up to date")
    p.add_argument("--apply", metavar="CSV", help="put a returned spreadsheet's changes in")
    p.add_argument("--language", help="its language, when the file's name isn't the language's code")
    args = p.parse_args()
    if args.apply:
        try:
            done, problems = apply(args.apply, args.language)
        except (OSError, ValueError) as e:
            sys.exit(str(e))
        for rel, key, old, new in done:
            print("  %s %s: %r -> %r" % (rel, key, old, new))
        for why in problems:
            print("  not changed: " + why)
        print("%d change(s) put in, %d row(s) left as they were." % (len(done), len(problems)))
        if done:
            print("Now run this again without --apply, to bring the spreadsheets up to date.")
        return
    changed = make(check=args.check)
    if args.check and changed:
        sys.exit("Out of date: %s. Run: python tools/kit_translations.py" % ", ".join(changed))
    print("Up to date." if not changed else "Made %s." % ", ".join(os.path.relpath(c, ROOT) for c in changed))


if __name__ == "__main__":
    main()
