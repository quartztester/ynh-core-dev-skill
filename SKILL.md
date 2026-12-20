---
name: ynh-core-dev-skill
description: Use for any YunoHost core repo or PR (dev, style, impact).
license: AGPL-3.0
metadata:
  author: quartztester
  version: "1.2"
---

# YunoHost core development

Despite the "core" in its name, load this skill for ANY github.com/YunoHost org
repo, web apps included — contribution conventions apply org-wide.

Upstream YunoHost has decided to reject generated code that does not follow
the usual coding style. This skill exists so generated core code survives
that rule. It bundles the official core dev docs (architecture, dev
environment, API/CLI, config-panel forms) plus a style audit of the live
`YunoHost/yunohost` dev branch — tox/flake8/mypy/shellcheck/shfmt configs,
CI workflows, and real code idioms.

Sources: doc.yunohost.org/en/dev/core/ (all subpages — source files live in
`YunoHost/doc` at `docs/dev/80.core/*.mdx`) and the YunoHost/yunohost dev
branch. Where docs and repo disagree, the repo wins and this skill says so.

MAINTENANCE: the canonical copy of this skill is github.com/quartztester/
ynh-core-dev-skill; the local skills/devops/ynh-core-dev-skill is a git
clone of it. After editing the local SKILL.md, commit and push to that repo
(quartztester noreply identity) — quartz reviews skill changes on GitHub and
local-only edits are lost drift. `references/architecture.md` is a dated
cache: before trusting a coupling claim in it, run
`python3 scripts/check_architecture_facts.py` (read-only, unauthenticated)
and re-trace anything it flags, updating doc and script together. For the
doc-derived references, `python3 scripts/check_doc_sources.py` reports
whether `YunoHost/doc` pages changed since each reference was reviewed (and
lists the commits); re-review the mapped files, then `--update` to
re-baseline.

## Scope

Core repos: `YunoHost/yunohost` (main target) and its satellites —
moulinette, ssowat, yunohost-portal, yunohost-admin.
Moulinette is a GENERIC library, not a YunoHost policy holder: fixes there
thread values (umask, paths, defaults) as parameters from the yunohost call
sites; hardcoding YunoHost policy constants inside moulinette is the wrong
layer (merged umask fix = `umask=None` params through interfaces, not a
library constant).
Vue frontends (admin/portal): bulk DOM→state sync loops (e.g. recovering
password-manager autofill values at submit) must special-case checkbox/radio
inputs — DOM `checked`, not `value`; admin's merged submit-sync loop (#673)
sprouted exactly that checkbox regression (#679). Never silence a failing
fetch with `.catch(() => {})` — the merged pattern for optional-panel
failures (admin config panel) is a scoped inline error block with its own
i18n keys; suppress makes bugs undiagnosable for users and reviewers.
App packaging (`*_ynh`) is out of scope; different helper set and rules.
Other YunoHost-org repos (e.g. appstore) are neither: core machinery
(`locales/en.json`, actionsmap, helpers, `YunohostError`) does not exist
there — apply only the transferable rules (match the repo's own recent PR
title and branch naming, comment discipline), and grade commit/formatting
style against that repo's own `git log` and CI workflows, which win per the
meta-rule.

## The loop

0. Freshness gate — before the first time this session leans on a fact from
   `references/`, run from the skill directory:
   `python3 scripts/check_architecture_facts.py; python3 scripts/check_doc_sources.py`
   (~5 s total, read-only, no auth needed). All green: the references are
   current, proceed. Any FAIL/DRIFT line: that claim is stale — re-verify it
   against the live repo (`gh api` or shallow clone) before writing code or
   advice, and update the reference plus the probe script/manifest in the
   same sitting so the next session starts green. A network/API failure is
   NOT staleness: proceed, but label anything taken from the references as
   unverified instead of asserting it.
1. Spin a dev environment in Incus with `ynh-dev` → references/devenv.md
2. Identify which component owns the change → references/architecture.md
3. Write the change in house style → references/style-python.md,
   references/style-bash.md
4. Every user-facing string is an i18n key in `locales/en.json` — nothing else
5. Run the exact lint CI runs (table below), fix, repeat
6. Validate the change on a live YunoHost instance in Incus BEFORE opening the PR.
   Lint passing is not evidence the change works. Any change to YunoHost system
   behavior — Python, bash helpers, nginx/conf_regen templates, ssowat, portal,
   admin UI — must be exercised end to end on a running instance and observed to
   behave as intended (CLI/API call, rendered page, generated config file).
   Docs changes count: run the exact commands the docs claim, in the instance,
   and verify the documented outcome. Visual/web changes count equally — docs
   site, landing page, app catalog (apps.yunohost.org), admin UI, portal: run
   the site locally and LOOK at it in a real browser (headless screenshot) to
   confirm the rendered result; a passing build or a curl'd 200 is not
   visual validation. Reproduce the bug on the unpatched build first,
   then show the patched build fixing it — a fix never tested against a
   reproduced bug is a guess. `ynh-dev use-git <repo>` live-mounts the source in
   the container; static frontends (portal) can be tested by replacing their
   deb-served static dir. arm64 host: no YunoHost Incus image exists — see
   references/devenv.md for the install_script path.
   Then answer every question in references/validation-checklist.md with
   current-session evidence; cells you skipped go in the PR body.
7. Branch, commit, PR per the contribution workflow (below)

## The meta-rule (read before writing any code)

Each core repo carries its own formatter and lint config, and CI jobs that
rewrite non-conforming code and auto-commit it after merge to dev
(`.github/workflows/auto-format.yml`) and gate every PR (`auto-lint.yml`:
the tox envs below + i18n check + shellcheck on every pull_request). Therefore:

1. Read the target repo's `pyproject.toml` (tox envs, mypy), `.shellcheckrc`
   and `.github/workflows/auto-format.yml` before writing code. The config
   on disk wins over any table in this skill.
2. If the repo's formatter would rewrite your diff, the diff is wrong — run
   the formatter, never hand-guess formatting.
3. Ground truth is the repo, not the docs. Docs drift: the official docs
   still place the actionsmap at `data/actionsmap/yunohost.yml` and claim
   functions live in `src/yunohost/` — the real paths are
   `share/actionsmap.yml` and `src/` (mapped to package `yunohost` via
   pyproject).

## Style quick table

| File type | Formatter (auto-runs on dev) | Lint gate (CI, every PR) |
|---|---|---|
| Python `src/`, `bin/`, `maintenance/`, `doc/`, `tests/` | black + ruff `check --select I --fix` (import sort) | `tox -e py313-lint` flake8 `--ignore E402,E501,E203,W503,E741` (excludes `src/vendor,tests`); `tox -e py313-invalidcode` flake8 `--select F,E722,W605`; `tox -e py313-mypy` mypy `follow_imports=skip` |
| Bash `helpers/helpers.v2.1.d/`, `helpers/helpers.v1.d/`, `hooks/`, `bin/`, `debian/` | shfmt `-i=4 -kp -sr -bn -ci -w` | shellcheck with the repo `.shellcheckrc` — permissive on purpose, do not "fix" disabled checks |
| i18n | — | `python3 maintenance/missing_i18n_keys.py check` — every referenced key must exist in `locales/en.json` |

Double quotes, 88 cols, black-style Python. Let the formatter place line
breaks; never hand-wrap to match.

## YunoHost-specific rules (from the official docs, verified in code)

- Raise `YunohostError` / `YunohostValidationError` for user-facing
  failures; the message is an i18n key, not prose.
- User-facing strings: `m18n.n("some_message_id")` with the string defined
  in `locales/en.json`, `{placeholder}` interpolation. Never hand-add
  translations to other locale files — Weblate owns them (removing keys
  alongside code changes is fine).
- Private/internal functions start with `_`. Public action functions are
  `snake_case` and match the CLI action name (`domain_add`, `app_install`,
  `user_create`) — renaming one breaks both CLI and API.
- Add Python typing to new code (modern syntax: `str | None`,
  `dict[str, Any]`, `TypedDict` for `*_list`/`*_info` return shapes).
- After editing the actionsmap or Python code in a dev container:
  `systemctl restart yunohost-api` (then re-auth in the web interface).
- Changes touching on-disk state or running services must declare and be
  tested against the **pre-existing install** path (apt upgrade on a box
  that already has the old state), not only a fresh install — reviewers
  ask this on most such PRs. Migrations especially: test running the new
  migration on an instance that already went through the previous ones and
  on a fresh install, in the order they execute.
- Core must work on **bookworm and trixie simultaneously**, plus whatever
  YunoHost versions a change gets cherry-picked to. Debian-version-dependent
  behavior is a recurring review finding (sshd permission enforcement,
  postfix warnings differ). State which combinations you exercised.
- Check service state with `systemctl is-active` on the **effective** unit —
  services.yml maps some services to instantiated units via
  `actual_systemd_service` (e.g. postgresql → `postgresql@<ver>-main`);
  `pgrep` and the wrapper name can both lie. And never assume regen-conf
  has run recently: pending state can persist arbitrarily long, so a fix
  living in a conf_regen hook is not time-bounded.
- Tightening **user-owned unix permissions**: never silently auto-repair.
  The maintainer pattern (trixie ssh migration, unix-permissions migrations)
  is gate + abort + a user-facing i18n key explaining exactly what to chmod
  and the risk of doing so — because some boxes deliberately want the loose
  mode. App-owned state (app dirs, app units) is yours to fix directly.

## Where things live in YunoHost/yunohost

| Path | Content |
|---|---|
| `src/` | package `yunohost` — one module per category: `app.py`, `domain.py`, `user.py`, `service.py`, `dns.py`, `backup.py`, `regenconf.py`, ... |
| `src/utils/` | shared internals (`configpanel.py`, `form.py`, `logging.py`, `error.py`, `ldap.py`, `resources.py`, ...) |
| `src/migrations/` | `mNNNN_snake_name.py`, zero-padded 4 digits, plus shared helpers (`postgresql.py`, `python.py`) |
| `src/diagnosers/` | `NN-area.py` — `00-basesystem`, `10-ip`, `12-dnsrecords`, `24-mail`, `30-services`, `80-apps`, ... |
| `share/actionsmap.yml` | CLI + API schema: category → action → arguments |
| `locales/en.json` | i18n keys; the only locale file edited by hand |
| `helpers/helpers.v2.1.d/` | bash helpers, one file per topic (apt, mysql, nginx, systemd, string, setting, getopts, ...) |
| `hooks/` | backup/restore/conf_regen orchestration scripts |
| `conf/` | regenconf templates (nginx, postfix, dovecot, dnsmasq, fail2ban, ...) |
| `tests/` | pytest suites + `tests/test_helpers.v2.1.d/ynhtest_*.sh` |
| `maintenance/` | repo tooling (`missing_i18n_keys.py`, `version.py`, ...) |
| `bin/`, `debian/` | CLI entrypoints, packaging |

## Tracing a file on a user's server to its origin

For support-style questions ('what is this cron/log/file, how do I fix it'):

1. Find the writer: `gh api search/code?q="<exact path>"+org:YunoHost`, then
   `gh repo clone --depth 1` and grep the tree — code-search snippets miss the
   writing line; the full clone is the only trustworthy grep.
2. conf_regen deletion marker: `touch "$pending_dir/<path>"` (an EMPTY file) in
   a `hooks/conf_regen/` script means 'delete this managed file when pending
   regen applies'. A legacy file still present on a user's server means
   regen-conf never ran for that hook — the fix that matches core's intent is
   a plain `rm` (or `yunohost tools regen-conf`), and citing the hook line is
   the evidence that removal is official, not just folklore.
3. Check whether the file's DIRECTORY is still live before recommending
   cleanup — legacy often coexists with a live neighbor. Example:
   `/etc/cron.daily/node_update` and `/opt/node_n/node_update.sh` are dead
   legacy helpers-v1 autoupdaters, but `/opt/node_n/` itself is live
   (`src/utils/resources.py` nodejs resource installs per-app node there) —
   remove only the cron script and its `node_update.sh`/`.log` siblings.

## Contribution workflow (official)

- Don't develop on a machine holding important data — use Incus containers
  (references/devenv.md).
- Fork the repo, branch as:
  - feature: `enh-ISSUENUMBER-name-of-feature`
  - bugfix: `fix-ISSUENUMBER-description-of-fix`
  - issue number optional (bug tracker: YunoHost/issues).
- PR titles: run `gh pr list -R <repo> --state merged --limit 20` (or the
  repo's merged-PR page) and COPY the dominant current style — do not quote
  this skill's 2026 snapshot as authority; it is itself a stale cache.
  Historically both plain titles and `[fix]`/`[enh]` prefixes have merged.
  Never put bracket tags in the commit message itself (see below).
  Draft PR is fine when seeking feedback. After review the PR merges into
  `dev` — the repo's default branch (the docs' "merged in unstable" is
  stale: no `unstable` git branch exists; `unstable`/`testing`/`stable` are
  the apt package channels fed by `dev`).
- Commit style: `subsystem: Short plain description` — `locales:`,
  `debian:`, `pyproject:`, `maintenance:`, `tools:`, sentence case, short
  plain sentences. Old `[fix]`/`[misc]` bracket tags exist in history; the
  plain `subsystem:` prefix is the current dominant style. Always check
  `git log --oneline -20` of the target repo first. Never hand-write
  Weblate-style translation commits.
- Comments: HARD RULE — ship diffs with ZERO added comments, in every language
  (`#`, `//`, `/* */`, `--`). No rationale comment, no "why" comment, no TODO,
  no explanatory docstring. Rationale goes in the commit message and PR body
  only. The only exception is a token the maintainer explicitly asked for in
  review (project-convention boilerplate counts: AGPL headers, helper
  `# usage:` docstrings per style-python.md/style-bash.md are allowed).
  This rule is not judgment-callable: previous soft wording ("only when
  absolutely necessary") was rationalized away repeatedly and produced
  multi-line comment blocks in fix PRs. Before every commit run
  `git diff --cached | grep -E '^\+.*(#[^!]|^\+\s*//|^\+\s*/\*|^\+\s*--)'` and
  strip anything it flags. PR bodies stay brief: one short problem line
  plus a few bullets, no feature tours or marketing prose. Review only touched
  lines; pre-existing lint errors on dev branches are not yours to fix in an
  unrelated diff.
- PR content = the minimal diff resolving the reported issue, and NOTHING else.
  No audit extras, no hardening of pre-existing flaws, no adjacent refactors, no
  test scaffolding, no "while I'm here" changes — those belong in a separate
  issue/PR or one short PR comment. Test per line: does the reported behavior
  require it? No → out. "Minimal" means minimal BLAST RADIUS, not minimal
  elegance: backtests of merged fixes show maintainers patch the existing
  mechanism in place — even with a self-declared dirty hack plus FIXME — over
  tidier redesigns of shared machinery or wire formats (tighten the regex,
  guard the call site; never re-cut the format an app ecosystem parses).
  Design-level alternatives belong in an issue comment on the PR.
  Exception: when the module already has a pytest
  harness (e.g. tests/test_settings.py for the config-panel engine), adding
  the regression case THERE is part of the fix, not scaffolding.
- Before opening or updating a PR: fetch the referenced issue and confirm its
  title matches what you think you're fixing (a wrong "Closes #N" is worse than
  none), and re-fetch the target branch — it may have moved and rewritten the
  code you patch. Squash so reviewers never watch you fix your own previous
  commit.
- `git checkout --ours <file>` during a rebase conflict discards the replayed
  commit's CLEAN hunks for that file too, not just the conflicted one (hit on
  PR yunohost#13: a whole helper function vanished silently). After resolving
  with --ours, diff the final tree against the pre-rebase tested state before
  pushing.

## Config panels and form options

Core and app config panels share one TOML schema (panels → sections →
options, ~20 option types, `bind`/`visible`/`pattern` semantics).
Full type reference: references/forms.md.

## References

| File | Read when |
|---|---|
| references/architecture.md | Figuring out which component/repo owns a change; cross-repo impact map (packaging + runtime contracts); main-domain concept |
| references/devenv.md | Setting up Incus, images, ynh-dev; installing custom/unreleased versions |
| references/api-cli.md | Adding or changing a CLI command / API route; actionsmap structure |
| references/forms.md | Writing config panel TOML; option types and properties |
| references/style-python.md | Writing or reviewing any core Python |
| references/style-bash.md | Writing or reviewing core bash (helpers, hooks, bin, debian) |
| scripts/check_architecture_facts.py | Before citing architecture.md coupling claims, or to refresh them against the live dev branches |
| scripts/check_doc_sources.py | Whether YunoHost/doc changed under a doc-derived reference since it was reviewed |
| references/validation-checklist.md | Before claiming any change works or opening any PR: the eight questions every change must answer with this-session evidence |
