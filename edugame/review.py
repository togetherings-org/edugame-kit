"""Spreadsheets for reviewing a game's languages, and putting a reviewer's changes back.

    edugame review my-game                       docs/translations/<code>.csv for each language but the default
    edugame review my-game --languages es,pt     only these
    edugame review my-game --check               exits with an error when the spreadsheets are out of date
    edugame review my-game --apply es.csv        puts the reviewer's changes into the language files

Each spreadsheet has one row per piece of text: **File**, **Key**, **English** (the default language), the
**Translation** as it is now, an empty **Suggestion**, and the **Note for translators** (`_notes`). A language
expert needs nothing else: they open it in LibreOffice Calc, Excel or Google Sheets, and write a better wording in
Suggestion where the translation is wrong, missing or not how people say it. (Changing the Translation column itself
works too.) The rows cover the game's words (`lang/`), the words of its content's translations (`<folder>/lang/`,
like a map's place names), and the kit's own words when the kit doesn't have that language.

`--apply` reads a spreadsheet that came back and writes each changed row into its file, after checking that the
new text keeps every `{name}` the game fills in and its `**` pairs. Rows that fail are listed and left as they were.
Running it again with the same spreadsheet changes nothing, so a spreadsheet that comes back twice is safe.

Every game keeps a spreadsheet for each of its languages in its repository (docs/LANGUAGES.md, "The standard for every
game"): `edugame check` notes one that's missing or out of date.

**Editions** (a lesson written for each language, not translated: docs/LANGUAGES.md) have a row for each section, like a
whole introduction, when `"translations": {"sections": ...}` in edugame.json says which parts are words to check.

A language file with `"_draft"` (a note saying why: made without a fluent speaker, say) is a draft. Its spreadsheet
says so in its first row. Learners never see the mark, and it isn't in the zips; `edugame check` lists drafts, and
`--drafts` makes spreadsheets for them alone.

The kit's own words (Options, About ...) have spreadsheets in the kit's repository: tools/kit_translations.py.
Standard library only.
"""
import collections
import csv
import io
import json
import os
import re

from . import project as projects

COLUMNS = ["File", "Key", "English", "Translation", "Suggestion", "Note for translators"]
RUNTIME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runtime", "edugame.js")
PLACEHOLDER = re.compile(r"\{(\w+)\}")


DRAFT_ENGLISH = ("DRAFT: no fluent speaker has checked this language yet. Please read every row, and write a better "
                 "wording under Suggestion where one is needed.")
DRAFT_NOTE = "About the whole spreadsheet: nothing to translate in this row."
NEW_DRAFT = "No fluent speaker has checked this yet."


def draft_row(rel, note):
    """The first row of a draft's spreadsheet. (--apply passes over it.)"""
    return [rel, "_draft", DRAFT_ENGLISH, note if isinstance(note, str) else "", "", DRAFT_NOTE]


# ---------------------------------------------------------------- keys inside nested words

def flatten(value, key):
    """(key, text) pairs: a plural set, list or object becomes one row per part, named "key [one]", "key [2]"."""
    if isinstance(value, dict):
        for k, v in value.items():
            if str(k).startswith("_"):
                continue
            for pair in flatten(v, "%s [%s]" % (key, k)):
                yield pair
    elif isinstance(value, list):
        for i, v in enumerate(value):
            for pair in flatten(v, "%s [%d]" % (key, i)):
                yield pair
    elif isinstance(value, str):
        yield key, value


def split_key(key):
    """"regions [CA] [name]" -> ("regions", ["CA", "name"])."""
    m = re.match(r"^(.*?)((?: \[[^\]]*\])*)$", key)
    return m.group(1), re.findall(r" \[([^\]]*)\]", m.group(2))


def put(words, key, text, english):
    """Sets one row's text in a language file's words (an ordered dict), making the nesting the English has."""
    top, path = split_key(key)
    if not path:
        words[top] = text
        return
    shape = english.get(top)
    if top not in words or not isinstance(words[top], (dict, list)):
        words[top] = [] if isinstance(shape, list) else collections.OrderedDict()
    node, model = words[top], shape
    for i, part in enumerate(path):
        last = i == len(path) - 1
        model = (model[int(part)] if isinstance(model, list) and part.isdigit() and int(part) < len(model)
                 else model.get(part) if isinstance(model, dict) else None)
        if isinstance(node, list):
            idx = int(part)
            while len(node) <= idx:
                node.append("" if last else collections.OrderedDict())
            if last:
                node[idx] = text
            else:
                if not isinstance(node[idx], (dict, list)):
                    node[idx] = [] if isinstance(model, list) else collections.OrderedDict()
                node = node[idx]
        else:
            if last:
                node[part] = text
            else:
                if not isinstance(node.get(part), (dict, list)):
                    node[part] = [] if isinstance(model, list) else collections.OrderedDict()
                node = node[part]


# ---------------------------------------------------------------- the kit's own words

def kit_words_in(code):
    """The kit's words (kit.*) in one language, as the helper has them: {key: text} (a regional language: only its own)."""
    with open(RUNTIME, encoding="utf-8") as f:
        text = f.read()
    start = text.index("var KIT_WORDS = {")
    block = text[start:text.index("\n  };", start)]
    m = re.search(r'^    "?%s"?: \{' % re.escape(code), block, re.M)
    if not m:
        return {}
    rest = block[m.end():]
    end = re.search(r'^    "?[\w-]+"?: \{', rest, re.M)
    return {k: json.loads(v) for k, v in re.findall(r'"(kit\.[^"]+)":\s*("(?:[^"\\]|\\.)*")', rest[:end.start()] if end else rest)}


def kit_words():
    """The kit's English words (kit.*) and the languages it has them in: ({key: text}, [codes])."""
    with open(RUNTIME, encoding="utf-8") as f:
        text = f.read()
    start = text.index("var KIT_WORDS = {")
    block = text[start:text.index("\n  };", start)]
    langs = re.findall(r"^    \"?([\w-]+)\"?: \{", block, re.M)
    en = block[block.index("    en: {"):]
    m = re.search(r"\n    \w[\w-]*: \{", en[5:])
    en = en[:m.start() + 5] if m else en
    words = collections.OrderedDict()
    for k, v in re.findall(r'"(kit\.[^"]+)":\s*("(?:[^"\\]|\\.)*")', en):
        words[k] = json.loads(v)
    return words, langs


# ---------------------------------------------------------------- reading the files

def _read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=collections.OrderedDict)


def sources(project):
    """[(folder of language files, its default-language words)]: lang/, then each content translation."""
    out = [("lang", _read(os.path.join(project.folder, "lang", project.language + ".json")))]
    for d in project.content_dirs:
        for root, dirs, files in sorted(os.walk(os.path.join(project.folder, d))):
            dirs.sort()
            if os.path.basename(root) == "lang" and project.language + ".json" in files:
                rel = os.path.relpath(root, project.folder).replace(os.sep, "/")
                out.append((rel, _read(os.path.join(root, project.language + ".json"))))
    return out


# ---------------------------------------------------------------- editions, a section at a time

SECTION_NOTE = ("A whole section, written for this language: check that it reads well and teaches the right thing. It doesn't have "
                "to match the English line by line. Keep an empty line between its paragraphs.")


def sections(project):
    """[(folder of editions, {path of a part: its note})]: every folder under the ones "translations" names that has the
    default language's file (lessons/01 for "lessons")."""
    out = []
    for top, parts in ((project.data.get("translations") or {}).get("sections") or {}).items():
        notes = parts if isinstance(parts, dict) else {p: "" for p in parts}
        for root, dirs, files in sorted(os.walk(os.path.join(project.folder, top))):
            dirs.sort()
            if project.language + ".json" in files:
                out.append((os.path.relpath(root, project.folder).replace(os.sep, "/"), notes))
    return out


def section_texts(value, path):
    """[(key, text or list of paragraphs)] for one part of an edition: "advice", "intro.paragraphs" -> "intro [paragraphs]", and
    "lists[].name" -> "lists [0] [name]", "lists [1] [name]" ..."""
    found = [("", value)]
    for step in path.split("."):
        each, name, on = step.endswith("[]"), step[:-2] if step.endswith("[]") else step, []
        for key, v in found:
            v = v.get(name) if isinstance(v, dict) else None
            k = "%s [%s]" % (key, name) if key else name
            on += [("%s [%d]" % (k, i), x) for i, x in enumerate(v)] if each and isinstance(v, list) else [] if each else [(k, v)]
        found = on
    return [(k, v) for k, v in found if v and (isinstance(v, str) or isinstance(v, list) and all(isinstance(x, str) for x in v))]


def shown(value):
    """A section as one cell: its paragraphs with an empty line between them."""
    return value if isinstance(value, str) else "\n\n".join(value)


def section_rows(project, code):
    """The rows of the editions this language has. (Where it has none, the lesson isn't written in it yet: nothing to check.)"""
    out = []
    for folder, parts in sections(project):
        path = os.path.join(project.folder, folder, code + ".json")
        if not os.path.exists(path):
            continue
        english, own = _read(os.path.join(project.folder, folder, project.language + ".json")), _read(path)
        for part, note in parts.items():
            beside = dict(section_texts(english, part))
            for key, value in section_texts(own, part):
                out.append(["%s/%s.json" % (folder, code), key, shown(beside.get(key, "")), shown(value), "",
                            " ".join(n for n in (SECTION_NOTE if isinstance(value, list) else "", note) if n)])
    return out


def put_section(project, rel, key, new, files):
    """Puts one section's new text into an edition (read into files). Returns (what it was or None, why it can't go in or None)."""
    folder, code = rel.rsplit("/", 1)[0], rel.rsplit("/", 1)[-1][:-5]
    path = os.path.join(project.folder, rel)
    if not os.path.exists(path):
        return None, "there's no %s" % rel
    words = files.setdefault(rel, _read(path))
    now = dict(pair for part in dict(sections(project))[folder] for pair in section_texts(words, part))
    if key not in now:
        return None, "%s has no %s" % (rel, key)
    new = re.sub(r"\r\n?", "\n", new).strip()
    old = now[key]
    if re.sub(r"\s+", " ", new) == re.sub(r"\s+", " ", shown(old)) and (
            isinstance(old, str) or len(re.split(r"\n\s*\n", new)) == len(old)):
        return None, None
    why = problems_with(new, shown(old))
    if why:
        return None, why
    put(words, key, new if isinstance(old, str) else [p.strip() for p in re.split(r"\n\s*\n", new)], words)
    return shown(old), None


def layout(path):
    """How many spaces a JSON file is indented by, so that writing it again changes only the words."""
    with open(path, encoding="utf-8") as f:
        m = re.search(r"^( +)\S", f.read(), re.M)
    return len(m.group(1)) if m else 2


def is_draft(project, code):
    path = os.path.join(project.folder, "lang", code + ".json")
    try:
        return bool(_read(path).get("_draft"))
    except (OSError, ValueError):
        return False


def languages_to_review(project, only=None, drafts=False):
    base = project.language.split("-")[0]
    codes = [c for c in project.languages if c != project.language and c.split("-")[0] != base]
    if only:
        codes = [c for c in codes if c in only]
    if drafts:
        codes = [c for c in codes if is_draft(project, c)]
    return codes


def rows(project, code):
    """The spreadsheet's rows for one language."""
    out = []
    kit, kit_langs = kit_words()
    for folder, english in sources(project):
        path = os.path.join(project.folder, folder, code + ".json")
        own = _read(path) if os.path.exists(path) else {}
        notes = english.get("_notes", {}) if isinstance(english.get("_notes"), dict) else {}
        rel = "%s/%s.json" % (folder, code)
        if folder == "lang" and own.get("_draft"):
            out.append(draft_row(rel, own["_draft"]))
        for key, value in english.items():
            if key.startswith("_"):
                continue
            if isinstance(value, str) and isinstance(own.get(key), dict):
                # One text in English, a plural set here ("terminée", "terminées"): a row for each form.
                for k, text in flatten(own[key], key):
                    out.append([rel, k, value, text, "", notes.get(key, "")])
                continue
            for k, text in flatten(value, key):
                mine = dict(flatten(own.get(key), key)) if key in own else {}
                out.append([rel, k, text, mine.get(k, ""), "", notes.get(key, "")])
        if folder == "lang":
            out += name_rows(english, own, rel, code)
            # The kit's words: when the kit doesn't have this language, or the game says them its own way.
            kit_has = code in kit_langs or code.split("-")[0] in kit_langs
            for key, text in kit.items():
                if key in english:
                    continue
                if not kit_has or key in own:
                    out.append([rel, key, text, own.get(key, ""), "", "Edugame Kit's own word (the header, Options, "
                                "About and other panels)."])
    return out + section_rows(project, code)


NAME_NOTE = ("Agreed name (%s): write the name people use for it in this language, the same each time. "
             "For a key: what's printed on it when it has words, or else the name manuals use. Leave it as it is when it's the same as in English.")
KIT_GROUPS = ("Keys", "Languages")          # the kit's other names (games and apps) are the same in every language


def name_rows(english, own, rel, code):
    """Rows for the agreed names: the game's own (its "_names"), and the kit's when the kit doesn't have the language
    or the game names them its own way."""
    out, seen = [], set()
    mine = projects.name_map(own.get("_names"))
    for group, terms in projects.name_groups(english.get("_names")).items():
        for term in terms:
            if term not in seen:
                seen.add(term)
                out.append([rel, "_names [%s]" % term, term, mine.get(term, ""), "", NAME_NOTE % group])
    kit = projects.kit_names()
    kit_has = code in kit or code.split("-")[0] in kit
    for group, terms in kit["en"].items():
        for term in terms:
            if term in seen or (group not in KIT_GROUPS and term not in mine):
                continue
            if not kit_has or term in mine:
                seen.add(term)
                out.append([rel, "_names [%s]" % term, term, mine.get(term, ""), "",
                            NAME_NOTE % group + " Edugame Kit's own name."])
    return out


def place(project):
    """The folder of a game's spreadsheets: docs/translations in the game's folder or, for a game in a folder of its
    repository (like Sparkle's game/), beside it."""
    from . import repository
    inside = os.path.join(project.folder, *projects.TRANSLATIONS.split("/"))
    top = repository.root(project.folder)
    if os.path.isdir(inside) or not top:
        return inside
    return os.path.join(top, *projects.TRANSLATIONS.split("/"))


def standing(project):
    """([languages with no spreadsheet saved], [languages whose spreadsheet is out of date])."""
    folder = place(project)
    missing, old = [], []
    for path in make(project, folder, check=True):
        code = os.path.splitext(os.path.basename(path))[0]
        (old if os.path.exists(path) else missing).append(code)
    return missing, old


def csv_text(table):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLUMNS)
    w.writerows(table)
    return "﻿" + buf.getvalue()           # the mark spreadsheet programs need to read it as UTF-8


def make(project, out_dir, only=None, drafts=False, check=False):
    """Writes (or with check, compares) the spreadsheets. Returns the paths that changed (or would)."""
    changed = []
    for code in languages_to_review(project, only, drafts):
        path = os.path.join(out_dir, code + ".csv")
        text = csv_text(rows(project, code))
        old = None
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


# ---------------------------------------------------------------- putting changes back

def problems_with(new, english):
    """Why a new text can't go in, or None: it must keep the English's {names} and its ** pairs."""
    want, got = set(PLACEHOLDER.findall(english)), set(PLACEHOLDER.findall(new))
    if want != got:
        missing, extra = sorted(want - got), sorted(got - want)
        bits = []
        if missing:
            bits.append("missing " + ", ".join("{%s}" % m for m in missing))
        if extra:
            bits.append("unknown " + ", ".join("{%s}" % e for e in extra))
        return "; ".join(bits) + " (keep each {name} as it is: the game fills it in)"
    if english.count("**") % 2 == 0 and new.count("**") % 2:
        return "a ** without its pair (** marks bold words: keep them in pairs)"
    return None


def apply(project, csv_path):
    """Puts a returned spreadsheet's changes into the language files. Returns (changed rows, problems)."""
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        table = list(csv.DictReader(f))
    if not table or any(c not in table[0] for c in ("File", "Key", "English", "Translation", "Suggestion")):
        raise ValueError("%s isn't a review spreadsheet (it needs the columns %s)." % (csv_path, ", ".join(COLUMNS[:5])))
    english_of = {}
    for folder, english in sources(project):
        english_of[folder] = english
    kit, _ = kit_words()
    files, done, problems, editions = {}, [], [], {folder for folder, _ in sections(project)}
    for n, row in enumerate(table, start=2):
        rel, key = (row.get("File") or "").strip(), (row.get("Key") or "").strip()
        suggestion = (row.get("Suggestion") or "").strip()
        folder = rel.rsplit("/", 1)[0] if "/" in rel else ""
        if key == "_draft":
            continue
        if folder in editions and re.match(r"^[\w-]+\.json$", rel.rsplit("/", 1)[-1]):
            new = suggestion or (row.get("Translation") or "").strip()
            old, why = put_section(project, rel, key, new, files) if new else (None, None)
            if why:
                problems.append("row %d (%s, %s): %s" % (n, rel, key, why))
            elif old is not None:
                done.append((rel, key, old, new))
            continue
        if folder not in english_of or not re.match(r"^[\w-]+\.json$", rel.rsplit("/", 1)[-1]):
            if suggestion:
                problems.append("row %d: %s isn't one of the game's language files" % (n, rel))
            continue
        path = os.path.join(project.folder, rel)
        if rel not in files:
            files[rel] = _read(path) if os.path.exists(path) else collections.OrderedDict()
        words = files[rel]
        top, path = split_key(key)
        if top == "_names" and len(path) == 1 and folder == "lang":
            term, new = path[0], suggestion or (row.get("Translation") or "").strip()
            names = words.get("_names")
            if isinstance(names, list):
                names = collections.OrderedDict((n, n) for n in names)
            elif not isinstance(names, dict):
                names = collections.OrderedDict()
            if new and names.get(term) != new:
                done.append((rel, key, names.get(term, ""), new))
                names[term] = new
                words["_names"] = names
            continue
        now = dict(flatten(words.get(top), top)).get(key, "") if top in words else ""
        new = suggestion or (row.get("Translation") or "").strip()
        if not new or new == now:
            continue
        english = dict(flatten(english_of[folder].get(top), top)).get(key) if top in english_of[folder] else None
        if english is None and path and isinstance(english_of[folder].get(top), str) and isinstance(words.get(top), dict):
            english = english_of[folder][top]       # a plural set only this language has
        if english is None and folder == "lang":
            english = kit.get(key)
        if english is None:
            problems.append("row %d: %s has no word %s in English" % (n, rel, key))
            continue
        why = problems_with(new, english)
        if why:
            problems.append("row %d (%s, %s): %s" % (n, rel, key, why))
            continue
        put(words, key, new, english_of[folder])
        done.append((rel, key, now, new))
    for rel in sorted({d[0] for d in done}):
        file = os.path.join(project.folder, rel)
        spaces = layout(file) if os.path.exists(file) else 2
        with open(file, "w", encoding="utf-8") as f:
            json.dump(files[rel], f, ensure_ascii=False, indent=spaces)
            f.write("\n")
    return done, problems


def drafts(project):
    """The game's draft languages: [(code, note)]."""
    out = []
    for code in project.languages:
        path = os.path.join(project.folder, "lang", code + ".json")
        try:
            note = _read(path).get("_draft")
        except (OSError, ValueError):
            continue
        if note:
            out.append((code, note if isinstance(note, str) else ""))
    return out
