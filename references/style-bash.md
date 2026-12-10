# Core Bash style (YunoHost/yunohost)

Scope: `helpers/helpers.v2.1.d/*`, `hooks/*`, `bin/`, `debian/*`. NOT app
`*_ynh` scripts. Ground truth: `.shellcheckrc` and the shfmt args in
`.github/workflows/auto-format.yml`, real code in `helpers/`.

## Tooling gates

- CI lint: shellcheck with the repo `.shellcheckrc` — permissive on
  purpose: SC2155 (declare+assign together), SC2164 (unchecked `cd`),
  SC2001/SC2002/SC2012/SC2013/SC2034/SC2154/SC2038/SC2076 disabled. Do NOT
  "fix" these in review; do not mass-refactor untouched lines.
- Auto-format on merge to dev:
  `shfmt -i=4 -kp -sr -bn -ci -w hooks/ helpers/helpers helpers/helpers.v1.d/ helpers/helpers.v2.1.d/`
  - `-i=4` four-space indent
  - `-kp` keep column alignment paddings
  - `-sr` redirect operators followed by a space
  - `-bn` `&&`/`|` may start a line
  - `-ci` case arms indented

  Run shfmt on touched files before pushing; never hand-align by eye.

## File conventions

- Shebang `#!/usr/bin/env bash`.
- AGPL header block on core helper files (same text as Python files).
- Helper file per topic in `helpers/helpers.v2.1.d/`: `apt`, `backup`,
  `composer`, `config`, `fail2ban`, `getopts`, `go`, `logging`, `logrotate`,
  `mongodb`, `multimedia`, `mysql`, `nginx`, `nodejs`, `permission`, `php`,
  `postgresql`, `redis`, `ruby`, `setting`, `sources`, `string`, `systemd`,
  `systemuser`, `templating`, `vendor`, plus `0-utils`. A new helper goes in
  the matching topic file, never a new file if one fits.

## Helper definition idiom

```bash
# Print a message to stderr and terminate the current script
#
# usage: ynh_die "Some message"
ynh_die() {
    ...
}
```

- Docstring comment above: one-line description, then `# usage:` line;
  args as `# | arg: name - description`.
- `fn() {` same-line brace, 4-space indent.
- Guard expansions: `"${1:-}"`; `[[ ]]` over `[ ]` in core code.
- Wrap commands: `"$@"` quoted.
- Error paths: `ynh_die "message"`; warnings via `ynh_print_warn`, info via
  `ynh_print_info` (stderr / `$YNH_STDINFO` routing).
- xtrace is managed centrally (`set +o xtrace` inside `ynh_die`) —
  individual helpers don't fiddle with `set -x`/`set -e`.

## Hooks (`hooks/*`)

Executable hook scripts (backup/restore/conf_regen/post_user_create ...),
same shfmt style; content is orchestration calling core helpers and the
`yunohost` CLI, kept flat and comment-light; comments explain only
non-obvious ordering.

Helpers version pinning: the loader `helpers/helpers` defaults to
`YNH_HELPERS_VERSION=1` (v1 helpers). A hook that needs v2.1 helpers must
export `YNH_HELPERS_VERSION=2.1` before sourcing
`/usr/share/yunohost/helpers`; regenconf context forces version 2.

## Ladder for core bash

Reuse before writing: grep `helpers/helpers.v2.1.d/` first — it already
covers apt, strings, files, settings, getopts, templating, systemd, network,
mysql/postgresql/redis/mongo, nodejs/ruby/go/composer, permissions, users.
`ynh_handle_getopts_args "$@"` is THE option-parsing idiom:

```bash
declare -Ar args_array=( [d]=domain= [p]=path= )
local domain
local path
ynh_handle_getopts_args "$@"
```

Local declarations come before the call; long/short options map through
`args_array`.

## Parsing escape hatch

Complex text parsing (quoting, systemd output, anything regex-brained) goes
through inline `python3 -c` — established idiom in core helpers (0-utils,
setting, logging, backup all do it). Prefer patching the existing
variable-loading flow in place; a maintainer merged the multi-line
`Environment=` fix as a ~15-line python snippet inside the current export
loop, not a new parsing pipeline.
