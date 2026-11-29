# Working on the API and CLI

Source: official docs (ynh_core page) + live repo audit. Docs paths corrected
where stale.

## Dev checkout with ynh-dev

In the container:

```
./ynh-dev use-git yunohost
```

If working on Moulinette too:

```
./ynh-dev use-git moulinette
```

## The actionsmap

The actionsmap file is `share/actionsmap.yml` (docs still say
`data/actionsmap/yunohost.yml` — stale). It defines the command line *and*
the API structure: categories, actions, arguments.

For `yunohost domain add some.domain.tld`:
category `domain`, action `add`, argument `some.domain.tld`.

Moulinette maps actionsmap entries to Python functions in `src/` (the
package `yunohost`): `yunohost domain add some.domain.tld` calls
`domain_add(...)` in `src/domain.py`. Real current signature:

```python
def domain_add(
    operation_logger: "OperationLogger",
    domain: str,
    dyndns_recovery_password=None,
    ignore_dyndns=False,
    install_letsencrypt_cert=False,
    skip_tos=False,
):
```

Actions declaring an operation logger get `operation_logger` injected as
first parameter.

Each time you edit the actionsmap or the Python code, restart the API:

```
systemctl restart yunohost-api
```

You will need to re-enter admin credentials in the web interface.

The actionsmap header documents the layout (script | category | action |
parameters) and points to argparse docs for argument settings. Action
arguments can require connections (ldap, dns, ...) via action parameters.
There is also `share/actionsmap-portal.yml` for the portal API surface.

Help strings inside actionsmap.yml (`category_help`, `action_help`,
argument `help:`) are plain English in the YAML — that is the file's
convention; do not turn them into `locales/en.json` keys. Exception:
argument `extra:` blocks carry real i18n keys (`ask: ask_fullname`,
`pattern: [regex, "pattern_username"]`) which CI validates via
`maintenance/missing_i18n_keys.py`. i18n keys from Python code go through
`YunohostError` / `m18n.n`.

## Coding style (per official docs)

Follow standard PEP8, add Python typing, run the usual linting tools for
Python and Bash. GitHub Actions runs the linters on every PR and reports
errors — the exact commands are in this skill's style references
(style-python.md, style-bash.md).

YunoHost-specific rules:

- Handle exceptions by raising `YunohostError()`.
- Internationalize messages with `m18n.n("some-message-id")` and put the
  string in `locales/en.json`. Pass arguments and interpolate with
  `{some-argument:s}`. Do not edit other locale files — Weblate does that.
- Name private functions with a leading `_`.

## The web admin and API surface

The web interfaces use the API defined by the actionsmap. `GET` requests ask
the server for information, `POST` requests change something or run an
action. E.g. `https://domain.tld/yunohost/api/users` maps to `GET /users`
which calls `user_list()` and returns its JSON.

The current yunohost-admin is a Vue + Vite app (the docs page describing
gulp/js-controllers/views is self-marked outdated — do not follow it).
For admin/portal frontend style, read the target repo's own prettier/eslint
config and follow it.
