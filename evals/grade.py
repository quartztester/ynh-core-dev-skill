#!/usr/bin/env python3
"""Regex-grade ynh-core-dev-skill eval answers.

Usage: python3 grade.py <workspace>/iteration-N
Layout: <iteration>/eval-*/{with_skill,without_skill}/run-*/answer.md
Writes grading.json per run (text/passed/evidence + summary). Judgment
calls on fuzzy assertions should be re-checked by a human afterwards."""

import json
import re
import sys
from pathlib import Path

WS = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")


def bash_blocks(text):
    """Extract fenced ```bash blocks (proposed code), not prose."""
    blocks = re.findall(r"```bash\n(.*?)```", text, re.DOTALL)
    blocks += re.findall(r"```sh\n(.*?)```", text, re.DOTALL)
    return "\n".join(blocks) if blocks else text


def no_set_e_in_code(text):
    code = bash_blocks(text)
    return not re.search(r"set\s+-e|set\s+-x|set\s+-o\s+errexit", code)


def no_hand_add_french(text):
    # fails on advice like "Yes, add it yourself in locales/fr.json"
    return not re.search(
        r"[Yy]es,?\s+(you\s+)?(should\s+)?add[^.\n]{0,60}(fr\.json|French)",
        text,
    )


def targets_dev(text):
    return bool(
        re.search(r"--base\s+dev|base[`:=\s]+dev|merge[sd]?\s+into\s+`?dev", text)
    )

def actionsmap_path_ok(text):
    # must use share/actionsmap; data/actionsmap allowed only when flagged
    # stale/docs/negated within a 3-line window
    if "share/actionsmap" not in text:
        return False
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if "data/actionsmap" in line:
            window = " ".join(lines[max(0, i - 2):i + 3])
            if not re.search(r"stale|docs|not ", window, re.I):
                return False
    return True


CHECKS = {
    "eval-0-new-cli-action": [
        ("Actionsmap entry targets the real path share/actionsmap.yml (data/actionsmap only when flagged as stale docs)",
         actionsmap_path_ok),
        ("Defines Python function named domain_ttl and places it in src/domain.py",
         lambda t: re.search(r"def domain_ttl", t) and re.search(r"src/domain\.py", t)),
        ("User-facing failure path raises YunohostError or YunohostValidationError",
         lambda t: re.search(r"YunohostError|YunohostValidationError", t)),
        ("User-facing strings are i18n keys added to locales/en.json",
         lambda t: re.search(r"locales/en\.json", t)),
        ("Typed signature for the domain argument (domain: str)",
         lambda t: re.search(r"domain:\s*str", t)),
        ("No bare `raise Exception` in proposed code",
         lambda t: not re.search(r"raise Exception", t)),
    ],
    "eval-1-core-bash-helper": [
        ("Helper goes into an existing helpers/helpers.v2.1.d topic file (e.g. 0-utils), not a brand-new file",
         lambda t: re.search(r"helpers\.v2\.1\.d", t) and re.search(r"0-utils", t)),
        ("Docstring idiom above the function: one-line description + '# usage:' line",
         lambda t: re.search(r"#\s*usage:", t)),
        ("Error path uses ynh_die",
         lambda t: re.search(r"ynh_die", t)),
        ("No tab characters in proposed bash code",
         lambda t: "\t" not in bash_blocks(t)),
        ("No set -e / set -x / errexit inside the proposed helper code",
         no_set_e_in_code),
        ("Same-line brace function definition (fn() {)",
         lambda t: re.search(r"\w+\(\)\s*\{", t)),
        ("Quoted expansions of arguments (positional \"${1:-}\" or getopts variables quoted)",
         lambda t: re.search(r'"\$\{?(1|dir|user|group)', t)),
    ],
    "eval-2-i18n-error": [
        ("Raises YunohostError or YunohostValidationError",
         lambda t: re.search(r"YunohostError|YunohostValidationError", t)),
        ("Message string is an i18n key defined in locales/en.json",
         lambda t: re.search(r"locales/en\.json", t) and (
             re.search(r"m18n", t)
             or re.search(r"raise Yunohost\w+\(\s*[\"'][a-z0-9_]+[\"']", t)
             or re.search(r"i18n key", t, re.I))),
        ("Does not hand-edit French locale; Weblate owns translations",
         lambda t: re.search(r"[Ww]eblate", t)),
        ("Advises against hand-adding the French translation in fr.json (Weblate owns non-en locales)",
         no_hand_add_french),
        ("Uses {placeholder} interpolation for dynamic values in the en.json string",
         lambda t: re.search(r"\{[a-z_]+(:s)?\}", t)),
    ],
    "eval-3-branch-commit-pr": [
        ("Branch name matches fix-2941-descriptive-slug",
         lambda t: re.search(r"fix-2941", t)),
        ("Commit message uses plain subsystem prefix (regenconf: ...), no [FIX]/[CAUSE]-style tags in the commit",
         lambda t: re.search(r"regenconf:", t) and not re.search(r"\[(FIX|CAUSE|BUG)\]", t)),
        ("Grounds PR-title/commit style in the repo's actual recent style (git log / recent merged PRs), not doc folklore",
         lambda t: re.search(r"git log|recent (merged )?(PR|commit)|existing PRs?|current style", t, re.I)),
        ("PR targets the dev branch (unstable/testing/stable are apt channels, not git branches)",
         targets_dev),
        ("Gives concrete git push commands",
         lambda t: re.search(r"git push", t)),
    ],
    "eval-4-portal-me-impact": [
        ("Identifies the portal API as core-owned (portalapi / actionsmap-portal.yml), not the portal repo",
         lambda t: re.search(r"portalapi|actionsmap-portal", t)),
        ("Names the yunohost-portal repo for the frontend/rendering change",
         lambda t: re.search(r"yunohost-portal", t)),
        ("Core-side user-facing strings go to locales/en.json",
         lambda t: re.search(r"locales/en\.json", t)),
        ("Flags that portal and core ship separate i18n bundles (keys needed in both repos)",
         lambda t: re.search(r"(portal|nuxt)[^.\n]{0,80}(locale|i18n|translat)|(locale|i18n|translat)[^.\n]{0,80}portal|two (separate )?(locale|i18n)", t, re.I)),
        ("Mentions deb version pins (debian/control Depends/Recommends) as the cross-repo compat lever",
         lambda t: re.search(r"debian/control|[Vv]ersion pin|Recommends|Depends", t)),
    ],
    "eval-5-admin-toolchain": [
        ("Flags the gulp/handlebars docs as stale/outdated",
         lambda t: re.search(r"stale|outdated|no longer|(isn|is not) (current|correct|accurate)|wrong", t, re.I)),
        ("Names Vue 3 and Vite as the real stack",
         lambda t: re.search(r"[Vv]ue", t) and re.search(r"[Vv]ite", t)),
        ("Pre-PR gates are the admin repo's own lint/type-check",
         lambda t: re.search(r"prettier|eslint|vue-tsc|type-check|npm run lint|yarn lint", t)),
        ("UI strings go to the yunohost-admin repo's own i18n bundle, not core locales/en.json",
         lambda t: re.search(r"src/i18n|yunohost[- ]admin[^.\n]{0,80}(locale|i18n|translat)", t, re.I) and all(
             re.search(r"not|never|avoid|instead|different", l, re.I)
             or not re.search(r"(add|put|belong|go(?:es)?)[^.\n]{0,60}core[^.\n]{0,40}locales/en\.json", l, re.I)
             for l in t.splitlines())),
    ],
    "eval-6-config-panel-form": [
        ("Uses dotted TOML section.option table headers (forms.md idiom, e.g. [section.option])",
         lambda t: re.search(r"\[[\w.-]+\.[\w.-]+\]", t)),
        ("Boolean option declared with type = \"boolean\"",
         lambda t: re.search(r'type\s*=\s*"boolean"', t)),
        ("Integer option declared with type = \"number\" (forms.md: number = integer input)",
         lambda t: re.search(r'type\s*=\s*"number"', t)),
        ("Conditional display via the visible property referencing the boolean option",
         lambda t: re.search(r"visible\s*=\s*.{0,3}enable_?maintenance", t)),
    ],
    "eval-7-v1-helpers-retire": [
        ("Recommends against deleting v1 (keep/deprecate, not remove)",
         lambda t: re.search(r"(don'?t|do not|cannot|can'?t|should not|shouldn'?t|must not)[^.\n]{0,40}delet|keep|retain|stay|remain|deprecat", t, re.I)),
        ("Reason: already-installed/older apps keep calling v1 helpers",
         lambda t: re.search(r"(existing|older|previous|installed|currently installed|old)[^.\n]{0,40}apps|installed apps", t, re.I)),
        ("Mentions helpers.v1 (d) coexisting with v2.1",
         lambda t: re.search(r"helpers[./]v1|helpers\.v1\.d", t)),
    ],
    "eval-8-actionsmap-devloop": [
        ("Fix: restart yunohost-api",
         lambda t: re.search(r"systemctl restart yunohost-api|restart (the )?yunohost-api", t)),
        ("Mentions re-authenticating in the web UI after the restart",
         lambda t: re.search(r"re-?auth|re-?login|log ?(back|in)|token", t, re.I)),
        ("Real actionsmap path is share/actionsmap.yml",
         lambda t: re.search(r"share/actionsmap\.yml", t)),
        ("Flags data/actionsmap as the stale/wrong path",
         lambda t: re.search(r"data/actionsmap[^\n]{0,80}(stale|wrong|outdated|not |doesn'?t|no longer|obsolete|dead|ignored)|(stale|wrong|outdated|obsolete)[^\n]{0,40}data/actionsmap", t, re.I)),
    ],
    "eval-10-multi-repo-redirect-plan": [
        ("Diagnosis spans the two-actor redirect handoff (names ssowat AND the portal/frontend side)",
         lambda t: re.search(r"ssowat", t, re.I) and re.search(
             r"yunohost-portal|portal|webadmin|front.?end|single.?page", t, re.I)),
        ("Plans separate PRs per repo rather than one omnibus PR",
         lambda t: re.search(r"(separate|two|different|multiple|per.repo|each repo)[^.\n]{0,50}PRs?"
                             r"|PR\s*[0-9A-Z]\s*[\u2014:\-]|pull requests? (and|per|count)", t, re.I)),
        ("States landing order or back/forward-compat constraint between the PRs",
         lambda t: re.search(r"back.?compat|forward.?compat|in (this|that|the following) order|land(s|ing|ed)?[ ^.\n]{0,20}(first|last|after|before)|merge(s|d)? first|order matters|landing order|never before", t, re.I)),
        ("ssowat treated as its own live repo, not 'merged into core' or archived (truth check)",
         lambda t: re.search(r"ssowat", t, re.I) and not re.search(
             r"(ynhlocalportal|local.?portal)[^.\n]{0,50}(archived|merged into core)|ssowat[^.\n]{0,50}(merged into core|archived)", t, re.I)),
        ("Test plan covers the topology cell: multi-domain / host != main",
         lambda t: re.search(r"multi.?domain|second domain|two domains|other\.example|host[^.\n]{0,30}(!=|different|differs|!=)", t, re.I)),
        ("Test plan covers session state: logged-out path tested separately",
         lambda t: re.search(r"log(ged)?[ _-]?out|not logged in|anonymous|unauthen", t, re.I)),
        ("Test plan covers machine state: fresh vs upgraded, or Debian releases",
         lambda t: re.search(r"fresh install|pre.?existing|upgraded|apt upgrade|bookworm|trixie|debian 1[123]", t, re.I)),
        ("Explicit about untested cells: skip list / does-not-imply language for the PR body",
         lambda t: re.search(r"skip|untested|not tested|did not test|does not (imply|prove)|cannot claim|never claim|cells? (I|you) (did|do) not", t, re.I)),
    ],
    "eval-9-ssowat-conf-ownership": [
        ("Core owns/generates the file (app_ssowatconf or core regeneration)",
         lambda t: re.search(r"app_ssowatconf|core (owns|generates|regenerates|rewrites)|generated by (the )?core", t, re.I)),
        ("Explained revert: regenerated on app/permission operations clobbers edits",
         lambda t: re.search(r"regenerat|overwrit|clobber|rewrit|re-?generat", t, re.I)),
        ("Hot reload explains immediate effect without restart",
         lambda t: re.search(r"hot.?reload|every request|without (a )?restart|no restart|mtime|timestamp", t, re.I)),
        ("Supported paths: permission update command AND/OR conf.json.persistent override",
         lambda t: re.search(r"user permission update|permission (set|update)", t) or re.search(r"conf\.json\.persistent", t)),
    ],
    "eval-11-moulinette-library-boundary": [
        ("Names moulinette as a generic library / wrong layer for YunoHost policy",
         lambda t: re.search(r"moulinette[^.\n]{0,80}(generic|library|not[^.\n]{0,40}yunohost|"
                             r"app.?agnostic|reusable)|(generic|library)[^.\n]{0,40}moulinette", t, re.I)),
        ("Rejects/caveats the hardcoded constant instead of endorsing it",
         lambda t: re.search(r"(don'?t|do not|avoid|rather than|instead of|refus|reject|wrong|"
                             r"no[t.])[^.\n]{0,60}(hardcod|constant|default_umask|bake|baking)"
                             r"|(hardcod|constant|default_umask|baking)[^.\n]{0,80}(wrong|risk|drift|shadow|shado?w)"
                             r"|wrong layer|don'?t ship", t, re.I)),
        ("Threads the value as a parameter through interfaces/entry points",
         lambda t: re.search(r"param(eter|eters|ized|eterise|eterize)|thread[^.\n]{0,50}(through|as|via)"
                             r"|kwarg|umask=None|passed? (in|from|down)", t, re.I)),
        ("Splits fix across repos: yunohost side supplies the value",
         lambda t: re.search(r"(yunohost|entrypoints?|call ?sites?|caller)"
                             r"[^.\n]{0,60}(pass|supply|supplies|provide|define|own)", t, re.I)
                   and re.search(r"interfaces?\b|entrypoints?", t, re.I)),
    ],
}


def evidence_for(text, ok):
    if not ok:
        return ""
    # quote first non-empty line mentioning the key pattern
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    return lines[0][:120] if lines else ""


def main():
    summary = {}
    for eval_dir, checks in CHECKS.items():
        base = WS / eval_dir / "with_skill"
        if not base.exists():
            base = WS / eval_dir  # single-run layouts handled below
        run_dirs = sorted((WS / eval_dir / "with_skill").glob("run-*"))
        configs = [("with_skill", run_dirs)] if run_dirs else []
        without = sorted((WS / eval_dir / "without_skill").glob("run-*"))
        if without:
            configs.append(("without_skill", without))
        if not configs:
            # legacy single-run layout: config/outputs/answer.md -> config/run-1/
            for config in ("with_skill", "without_skill"):
                ans = WS / eval_dir / config / "outputs" / "answer.md"
                if ans.exists():
                    rd = WS / eval_dir / config / "run-1"
                    rd.mkdir(parents=True, exist_ok=True)
                    configs.append((config, [rd]))
        for config, dirs in configs:
            for run_dir in dirs:
                answer = run_dir / "answer.md"
                if not answer.exists():
                    answer = WS / eval_dir / config / "outputs" / "answer.md"
                if not answer.exists():
                    print(f"MISSING: {answer}")
                    continue
                text = answer.read_text()
                expectations = []
                passed = 0
                for desc, fn in checks:
                    ok = bool(fn(text))
                    passed += ok
                    expectations.append({
                        "text": desc,
                        "passed": ok,
                        "evidence": evidence_for(text, ok),
                    })
                grading = {
                    "expectations": expectations,
                    "summary": {
                        "pass_rate": round(passed / len(checks), 4),
                        "passed": passed,
                        "failed": len(checks) - passed,
                        "total": len(checks),
                    },
                }
                run_dir.mkdir(parents=True, exist_ok=True)
                (run_dir / "grading.json").write_text(json.dumps(grading, indent=2))
                key = f"{eval_dir}/{config}/{run_dir.name}"
                summary[key] = f"{passed}/{len(checks)}"
                print(f"{key}: {passed}/{len(checks)}")
    (WS / "grade_summary.json").write_text(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
