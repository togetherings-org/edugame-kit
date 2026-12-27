"""The "catalogue" section of edugame.json: how a games site (like faya.games) lists the game.

    "catalogue": {
      "category": "lesson",                 lesson, game, or tool (see docs/MAKING_GAMES.md, "Catalogue")
      "kolibri": {"categories": ["digital_literacy"], "activities": ["practice"]},
      "themes": ["computers"],              the site's themes (the site checks the names)
      "players": "solo",                    solo, group, or both
      "shelves": ["computers"],             only when the site's subjects from Kolibri's categories are wrong
      "listed": false                       to keep the game off the site for now
    }

The subtitle ("Typing lessons") is a word like the title: "subtitle" in each lang/<code>.json.

A package (one zip: one resource in Kolibri) can have Kolibri's labels of its own, which take the place of the game's, group by
group: the first lessons for beginners, say, and the rest not.

    "packages": [{"id": "lesson-1", "catalogue": {"kolibri": {"needs": ["for_beginners"], "levels": ["lower_primary"]}}}]

for_package() gives a package's whole catalogue section, for a site or a script that uploads to Kolibri Studio.

Kolibri's labels are Learning Equality's (le-utils, le_utils/constants/labels), written as their names in lower case:
the same ones Kolibri Studio sets and Kolibri's Learn page filters by.
"""

import re

CATEGORIES = ("lesson", "game", "tool")
PLAYERS = ("solo", "group", "both")
KEYS = ("category", "kolibri", "themes", "players", "shelves", "listed")
#: Settings that were here before 0.8.0.
GONE = ("minutes", "try_next")
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9.-]*$")

KOLIBRI_LABELS = {
    "categories": {
        "algebra", "anthropology", "arithmetic", "arts", "astronomy", "biology", "calculus", "chemistry",
        "civic_education", "computer_science", "current_events", "daily_life", "dance", "digital_literacy",
        "diversity", "drama", "earth_science", "entrepreneurship", "environment", "financial_literacy",
        "for_teachers", "foundations", "foundations_logic_and_critical_thinking", "geometry", "guides",
        "history", "industry_and_sector_specific", "language_learning", "learning_skills", "lesson_plans",
        "literacy", "literature", "logic_and_critical_thinking", "mathematics", "mechanical_engineering",
        "media_literacy", "mental_health", "music", "numeracy", "physics", "political_science",
        "professional_skills", "programming", "public_health", "reading_and_writing", "reading_comprehension",
        "school", "sciences", "skills_training", "social_sciences", "sociology", "statistics",
        "technical_and_vocational_training", "tools_and_software_training", "visual_art", "web_design", "work",
        "writing",
    },
    "levels": {"basic_skills", "lower_primary", "lower_secondary", "preschool", "professional", "tertiary",
               "upper_primary", "upper_secondary", "work_skills"},
    "activities": {"create", "explore", "listen", "practice", "read", "reflect", "watch"},
    "needs": {"for_beginners", "internet", "materials", "other_supplies", "paper_pencil", "peers", "people",
              "prior_knowledge", "special_software", "teacher"},
    "accessibility": {"alt_text", "audio_description", "captions_subtitles", "high_contrast", "sign_language",
                      "tagged_pdf"},
}


def kolibri_problems(kolibri, where, problems):
    """Adds what's wrong with a "kolibri" object of labels."""
    if not isinstance(kolibri, dict):
        problems.append('%s.kolibri must be like {"categories": ["music"], "activities": ["practice"]}.' % where)
        return False
    for group, names in kolibri.items():
        if group not in KOLIBRI_LABELS:
            problems.append("%s.kolibri: Kolibri's labels are %s, not %r." % (where, ", ".join(KOLIBRI_LABELS), group))
        elif not isinstance(names, list) or not names:
            problems.append("%s.kolibri.%s must be a list of Kolibri's %s." % (where, group, group))
        else:
            for n in names:
                if n not in KOLIBRI_LABELS[group]:
                    problems.append("%s.kolibri.%s: %r isn't one of Kolibri's %s (le-utils)." % (where, group, n, group))
    return True


def check_package(section, problems, where):
    """Adds what's wrong with a package's own catalogue section: only Kolibri's labels."""
    if not isinstance(section, dict):
        problems.append('%s.catalogue must be like {"kolibri": {"needs": ["for_beginners"]}}.' % where)
        return
    for key in section:
        if key != "kolibri":
            problems.append("%s.catalogue: a package can only have Kolibri's labels of its own (\"kolibri\"), not %r: "
                            "the rest is the game's." % (where, key))
    if "kolibri" in section:
        kolibri_problems(section["kolibri"], where + ".catalogue", problems)


def for_package(game, package):
    """A package's catalogue section: the game's, with the package's own Kolibri labels in place of the game's, group by
    group. game: edugame.json's "catalogue" (or None); package: its entry in "packages"."""
    out = dict(game or {})
    own = (package or {}).get("catalogue", {}).get("kolibri")
    if own:
        out["kolibri"] = dict(out.get("kolibri") or {}, **own)
    return out


def _names(value):
    return isinstance(value, list) and all(isinstance(v, str) and NAME_RE.match(v) for v in value)


def check(section, problems, where="catalogue"):
    """Adds what's wrong with a catalogue section to problems."""
    if not isinstance(section, dict):
        problems.append("%s must be an object, like {\"category\": \"game\"}." % where)
        return
    for key in section:
        if key in GONE:
            problems.append("%s.%s isn't used any more (since kit 0.8.0): take it out." % (where, key))
        elif key not in KEYS:
            problems.append("%s: %r isn't a catalogue setting (they are %s)." % (where, key, ", ".join(KEYS)))
    if section.get("category") not in CATEGORIES:
        problems.append("%s.category must be lesson, game, or tool: a lesson teaches step by step, a game is for "
                        "practice or play, and a tool is used with your own material." % where)
    kolibri = section.get("kolibri", {})
    if kolibri_problems(kolibri, where, problems):
        if section.get("category") in ("lesson", "game") and not kolibri.get("categories"):
            problems.append("%s.kolibri.categories: give at least one of Kolibri's categories (they decide the "
                            "game's subject on a games site)." % where)
    for key in ("themes", "shelves"):
        if key in section and not _names(section[key]):
            problems.append("%s.%s must be a list of names in lower case, like [\"sierra-leone\"]." % (where, key))
    if "players" in section and section["players"] not in PLAYERS:
        problems.append("%s.players must be solo, group, or both." % where)
    if "listed" in section and not isinstance(section["listed"], bool):
        problems.append("%s.listed must be true or false." % where)
