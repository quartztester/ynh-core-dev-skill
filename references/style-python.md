# Core Python style (YunoHost/yunohost)

Ground truth: `pyproject.toml` (tox envs + mypy), `.github/workflows/auto-lint.yml`
and `auto-format.yml`, real code in `src/`. Audited on the dev branch.

## Tooling gates (CI runs on every PR)

- `tox -e py313-lint` — flake8 `--ignore E402,E501,E203,W503,E741`,
  excludes `src/vendor,tests`
- `tox -e py313-invalidcode` — flake8 `--select F,E722,W605` (no bare
  except, valid escapes)
- `tox -e py313-mypy` — mypy with `follow_imports = "skip"`; excludes
  `acme_tiny`, `migrations`, `tests`; `ignore_missing_imports` for
  moulinette and untyped third-party
- `tox -e py313-black-check` — black `--check --diff` over
  `bin src doc maintenance tests`
- `python3 maintenance/missing_i18n_keys.py check` — every referenced i18n
  key must exist
- Auto-format on merge to dev: ruff format (black-compatible) +
  `ruff check --select I --fix` (import sort)

So: double quotes, 88 cols, black formatting — let black/ruff do it, never
hand-wrap. Run locally before pushing:

```
tox -e py313-lint && tox -e py313-invalidcode && tox -e py313-mypy
black bin src doc maintenance tests
```

## Naming

- Public actions = `snake_case` matching the CLI subcommand: `app_list`,
  `app_install`, `user_create`, `domain_add`. They are exposed via
  Moulinette; renaming one breaks the CLI/API.
- Internal helpers = `_`-prefixed: `_installed_apps`, `_get_app_settings`,
  `_ask_confirmation`. Importing `_`-names across modules is normal here.
- Error classes: `YunohostError`, `YunohostValidationError` (MoulinetteError
  subclasses), raised with an i18n key as message.
- Constants UPPERCASE at module top.

## Typing

- Modern syntax: `str | None`, `dict[str, Any]`, `Literal[...]`.
- Return shapes of `*_list`/`*_info` actions = `TypedDict(total=False)` with
  `Required[...]` fields (see `AppInfo` in `src/app.py`).
- Logger idiom (needed for mypy + SSE kwargs):

  ```python
  if TYPE_CHECKING:
      from .utils.logging import YunohostLogger
      logger = cast(YunohostLogger, getLogger("yunohost.app"))
  else:
      logger = getLogger("yunohost.app")
  ```

- `TYPE_CHECKING` guard to break import cycles; `# noqa` with a comment on
  deliberately re-exported unused imports.

## Structure

- AGPL header comment block on every new .py file
  (`# Copyright (c) <year> YunoHost Contributors` + full AGPL text). Copy
  verbatim from an existing file.
- Module logger per file: `getLogger("yunohost.<module>")`.
- Function-local imports inside action bodies are DELIBERATE lazy loading
  (speeds CLI startup) — keep the pattern in actions, don't "clean it up".
- Docstrings: short imperative one-liner ("List installed apps"), blank line
  after signature.
- f-strings for log/error interpolation.

## i18n

- ALL user-facing strings are keys in `locales/en.json`: snake_case keys,
  `{placeholder}` interpolation, values are full sentences ending in a
  period.
- Only edit `en.json`; it is the mandatory source and CI fails on missing
  keys. Do not hand-add translations to other locales — Weblate
  (translate.yunohost.org) syncs them (git history: fr.json churn is Weblate
  bots plus mechanical fixes like sorting/comma repair, not hand-written
  translations). Removing keys alongside code changes is fine.
- `m18n` / `m18n.n()` / `m18n.g()` from moulinette for translation and
  pluralization.
- CI checks missing keys — a PR referencing an undefined key fails.

## Migrations (`src/migrations/mNNNN_snake_name.py`)

- Zero-padded 4-digit sequence prefix, e.g.
  `m0040_migrate_ldap_maildrop_field.py`.
- Subclass `Migration` (from `..tools`); implement `is_applicable`, `run()`,
  optional `description`/`disclaimer` properties; class docstring says what
  it fixes in plain prose.
- Shared machinery (e.g. `postgresql.py`, `python.py` helpers) lives beside
  migrations, imported by them.

## Diagnosers (`src/diagnosers/NN-area.py`)

Two-digit prefix by area: `00-basesystem`, `10-ip`, `12-dnsrecords`,
`14-ports`, `21-web`, `24-mail`, `30-services`, `50-systemresources`,
`70-regenconf`, `80-apps`.

## Tests (`tests/`)

- pytest, `conftest.py` fixtures; heavy markers declared in pyproject
  (`with_backup_recommended_app_installed`, `other_domains`, ...).
- Bash helper tests: `tests/test_helpers.v2.1.d/ynhtest_<topic>.sh`,
  functions `ynhtest_*`, plain `test`/`[[ ]]` asserts, no framework.
