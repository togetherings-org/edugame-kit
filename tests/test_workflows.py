"""The workflows games use (game.yml, game-pages.yml, game-quick.yml) and the starter's calls to them."""
import os
import re

from edugame import __version__, cli

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKFLOWS = os.path.join(ROOT, ".github", "workflows")
STARTER = os.path.join(ROOT, "edugame", "templates", "github")
RELEASE = "v" + __version__


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


def test_the_game_workflows_install_this_release_of_the_kit():
    # A game calling game.yml@v0.3.0 must get kit 0.3.0: bump these with __version__.
    for name in ("game.yml", "game-pages.yml", "game-quick.yml"):
        assert re.search(r"^  KIT_REF: %s\b" % re.escape(RELEASE), read(WORKFLOWS, name), re.M), name


def test_the_starter_calls_this_release():
    for name, workflow in (("build.yml", "game.yml"), ("pages.yml", "game-pages.yml"), ("quick.yml", "game-quick.yml")):
        text = read(STARTER, name)
        refs = re.findall(r"togetherings-org/edugame-kit/\.github/workflows/([\w.-]+)@(\S+)", text)
        assert refs == [(workflow, RELEASE)], (name, refs)


def test_workflows_use_actions_on_node_24():
    old = {"actions/checkout": 5, "actions/setup-python": 6, "actions/upload-artifact": 6,
           "actions/upload-pages-artifact": 4, "actions/deploy-pages": 5}
    for folder in (WORKFLOWS, STARTER):
        for name in os.listdir(folder):
            for action, major in re.findall(r"uses: (actions/[\w-]+)@v(\d+)", read(folder, name)):
                assert int(major) >= old.get(action, 0), (name, action, major)


def test_new_games_get_dependabot(tmp_path):
    folder = str(tmp_path / "game")
    cli.main(["new", folder, "--github"])
    config = read(folder, ".github", "dependabot.yml")
    assert "package-ecosystem: github-actions" in config
    assert os.path.isfile(os.path.join(folder, ".github", "workflows", "pages.yml"))


def test_the_game_workflows_do_what_the_starter_promises():
    build = read(WORKFLOWS, "game.yml")
    assert "edugame check" in build and "gh release upload" in build and "edugame kolibri-test" in build
    pages = read(WORKFLOWS, "game-pages.yml")
    assert "edugame pages" in pages and "vars.GOATCOUNTER_CODE" in pages and "actions/deploy-pages" in pages


def test_browser_jobs_split_the_browser_test():
    build = read(WORKFLOWS, "game.yml")
    assert "browser-jobs:" in build and "needs.changes.outputs.browser-parts" in build
    assert "EDUGAME_PART: ${{ inputs.browser-jobs > 1 && format('{0}/{1}', matrix.part, inputs.browser-jobs) || '' }}" in build
    assert "browser-screenshots${{ inputs.browser-jobs > 1" in build, "each job's screenshots under its own name"
    assert "browser-jobs: 3" in read(STARTER, "build.yml")


def test_releases_are_made_by_edugame_release():
    build = read(WORKFLOWS, "game.yml")
    assert "edugame release" in build and "gh release upload \"$GITHUB_REF_NAME\" release/*" in build
    assert "pip install libzim" in build
    # rsvg-convert before the first zip, so every zip has rachel-icon.png
    assert build.index("librsvg2-bin") < build.index('edugame build "${{ inputs.folder }}" -o dist')


def test_the_quick_checks_skip_documents_and_run_when_there_is_nothing_to_compare_with():
    quick = read(WORKFLOWS, "game-quick.yml")
    assert "edugame check" in quick and "inputs.tests" in quick
    assert 'git diff --name-only "$BEFORE" HEAD' in quick and "edugame changes --files changed.txt" in quick
    # A new branch (before is all zeros) or a force push whose old commit can't be fetched: the checks run.
    assert '[ -z "${BEFORE//0/}" ]' in quick and 'if ! git fetch' in quick
    # The same files count as documents as in game.yml.
    default = re.compile(r'skip-for:.*?default: "([^"]*)"', re.S)
    assert default.search(quick).group(1) == default.search(read(WORKFLOWS, "game.yml")).group(1)
    starter = read(STARTER, "quick.yml")
    assert "branches: [develop]" in starter and "cancel-in-progress: true" in starter


def test_new_games_work_on_main_unless_asked(tmp_path):
    plain, develop = str(tmp_path / "plain"), str(tmp_path / "develop")
    cli.main(["new", plain, "--github"])
    cli.main(["new", develop, "--github", "--develop"])
    assert not os.path.exists(os.path.join(plain, ".github", "workflows", "quick.yml"))
    for name in ("README.md", "CLAUDE.md"):
        assert "develop" not in read(plain, name), name
    assert read(develop, ".github", "workflows", "quick.yml") == read(STARTER, "quick.yml")
    readme = read(develop, "README.md")
    assert "## Working on it: the develop branch" in readme and "protect-develop.json" in readme
    assert readme.index("## Working on it: the develop branch") < readme.index("## Releasing")
    assert readme.index("protect-develop.json") < readme.index("- **Topics**")
    claude = read(develop, "CLAUDE.md")
    assert "first commit on `develop` after a release" in claude
    assert "pull request in only" not in claude and "pull requests only" not in claude
    assert "<!--" not in readme + claude and "{{" not in readme + claude


def test_develop_needs_github(tmp_path):
    import pytest
    with pytest.raises(SystemExit):
        cli.main(["new", str(tmp_path / "game"), "--develop"])
    assert not os.path.exists(tmp_path / "game")


def test_the_develop_ruleset_only_keeps_develop_from_being_deleted():
    import json
    ruleset = json.loads(read(ROOT, "docs", "rulesets", "protect-develop.json"))
    assert ruleset["conditions"]["ref_name"]["include"] == ["refs/heads/develop"]
    assert [r["type"] for r in ruleset["rules"]] == ["deletion"]
