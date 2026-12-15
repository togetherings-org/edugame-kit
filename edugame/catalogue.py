"""The "catalogue" section of edugame.json: how a games site (like faya.togetherings.org) lists the game.

    "catalogue": {
      "category": "lesson",                 lesson, game, or tool (see docs/MAKING_GAMES.md, "Catalogue")
      "kolibri": {"categories": ["digital_literacy"], "activities": ["practice"]},
      "themes": ["computers"],              the site's themes (the site checks the names)
      "players": "solo",                    solo, group, or both
      "minutes": 10,                        roughly how long one round or lesson takes
      "try_next": ["lit"],                  other games to try next, by their name on the site
      "shelves": ["computers"],             only when the site's subjects from Kolibri's categories are wrong
      "listed": false                       to keep the game off the site for now
    }

The subtitle ("Typing lessons") is a word like the title: "subtitle" in each lang/<code>.json.

Kolibri's labels are Learning Equality's (le-utils, le_utils/constants/labels), written as their names in lower case:
the same ones Kolibri Studio sets and Kolibri's Learn page filters by.
"""

import re

CATEGORIES = ("lesson", "game", "tool")
PLAYERS = ("solo", "group", "both")
KEYS = ("category", "kolibri", "themes", "players", "minutes", "try_next", "shelves", "listed")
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


def _names(value):
    return isinstance(value, list) and all(isinstance(v, str) and NAME_RE.match(v) for v in value)


def check(section, problems, where="catalogue"):
    """Adds what's wrong with a catalogue section to problems."""
    if not isinstance(section, dict):
        problems.append("%s must be an object, like {\"category\": \"game\"}." % where)
        return
    for key in section:
        if key not in KEYS:
            problems.append("%s: %r isn't a catalogue setting (they are %s)." % (where, key, ", ".join(KEYS)))
    if section.get("category") not in CATEGORIES:
        problems.append("%s.category must be lesson, game, or tool: a lesson teaches step by step, a game is for "
                        "practice or play, and a tool is used with your own material." % where)
    kolibri = section.get("kolibri", {})
    if not isinstance(kolibri, dict):
        problems.append('%s.kolibri must be like {"categories": ["music"], "activities": ["practice"]}.' % where)
    else:
        for group, names in kolibri.items():
            if group not in KOLIBRI_LABELS:
                problems.append("%s.kolibri: Kolibri's labels are %s, not %r." % (where, ", ".join(KOLIBRI_LABELS), group))
            elif not isinstance(names, list) or not names:
                problems.append("%s.kolibri.%s must be a list of Kolibri's %s." % (where, group, group))
            else:
                for n in names:
                    if n not in KOLIBRI_LABELS[group]:
                        problems.append("%s.kolibri.%s: %r isn't one of Kolibri's %s (le-utils)." % (where, group, n, group))
        if section.get("category") in ("lesson", "game") and not kolibri.get("categories"):
            problems.append("%s.kolibri.categories: give at least one of Kolibri's categories (they decide the "
                            "game's subject on a games site)." % where)
    for key in ("themes", "try_next", "shelves"):
        if key in section and not _names(section[key]):
            problems.append("%s.%s must be a list of names in lower case, like [\"sierra-leone\"]." % (where, key))
    if "players" in section and section["players"] not in PLAYERS:
        problems.append("%s.players must be solo, group, or both." % where)
    if "minutes" in section and not (isinstance(section["minutes"], int) and not isinstance(section["minutes"], bool)
                                     and 0 < section["minutes"] < 600):
        problems.append("%s.minutes must be a whole number of minutes." % where)
    if "listed" in section and not isinstance(section["listed"], bool):
        problems.append("%s.listed must be true or false." % where)
