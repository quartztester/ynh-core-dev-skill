# ynh-core-dev-skill

[![License: AGPL v3](https://img.shields.io/badge/License-AGPL%20v3-blue.svg)](LICENSE)

Agent skill for contributing to [YunoHost](https://yunohost.org) **core**:
dev environment, architecture, the actionsmap, house Python and Bash style,
i18n rules, config-panel form types, and the contribution workflow.

Built from the official core dev docs — every subpage of
doc.yunohost.org/en/dev/core/ — plus a live style audit of the
`YunoHost/yunohost` dev branch at commit `1b8ab68` (2026-11-27):
tox/flake8/mypy/shellcheck/shfmt configs, CI workflows, code idioms, commit
log. Where docs and repo disagree, the repo wins and the skill says so: e.g.
the docs' actionsmap path and the webadmin page are stale.

YunoHost rejects generated code that does not follow its usual coding
style; this skill encodes that style so agent-written core code survives
review.

Scope is core repos (`yunohost`, moulinette, ssowat, portal, admin). For
app packaging (`*_ynh`), use
[ynh-app-packaging-skill](https://github.com/quartztester/ynh-app-packaging-skill)
instead.

## Contents

- `SKILL.md` — the loop, style gates, i18n rules, workflow, repo map
- `references/architecture.md` — components, which repo owns what
- `references/devenv.md` — Incus, images, `ynh-dev`
- `references/api-cli.md` — actionsmap, adding CLI commands / API routes
- `references/forms.md` — config panel and form option types (TOML schema)
- `references/style-python.md` — core Python house style
- `references/style-bash.md` — core Bash house style
- `evals/` — prompts + grader used to validate the skill (see `evals/README.md`)

## Install

Plain [Agent Skills](https://agentskills.io) skill: one `SKILL.md` +
references, no runtime dependency. Clone as `ynh-core-dev-skill` (directory
name must match the `name` field) into your agent's skills directory:

```bash
git clone https://github.com/quartztester/ynh-core-dev-skill ~/.claude/skills/ynh-core-dev-skill
```

Claude Code, OpenCode, Codex CLI, Cursor and Goose discover it from the
frontmatter automatically.

## License

AGPL-3.0. Documentation content derived from
[YunoHost/doc](https://github.com/YunoHost/doc) (dev/core pages) and from
reading the AGPL-licensed YunoHost/yunohost source.
