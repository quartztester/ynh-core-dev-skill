# Core architecture: repos, contracts, impact map

Facts traced from the `dev` branches of the five core repos (December 2026).
The contracts below move — the shape of the coupling ("who reads whose file",
"who owns the schema") is stable; specific paths/ports are re-verifiable in
seconds with `gh api` or a shallow clone, and the repos win over this page.

## The one-screen picture

```
 browser ── nginx (conf owned by core: conf/nginx/*)
              │
              ├─ access_by_lua  ssowat/src/access.lua ......... gate: is this
              │                  (YunoHost/ssowat)              request allowed?
              │                    reads /etc/ssowat/conf.json ──┐ generated
              │                    verifies yunohost.portal JWT ──┤ by core
              │                    + session files               │
              ├─ /yunohost/sso/    → static Nuxt SPA  (YunoHost/yunohost-portal)
              ├─ /yunohost/admin/  → static Vue  SPA  (YunoHost/yunohost-admin)
              ├─ /yunohost/api/        → proxy 127.0.0.1:6787  yunohost-api
              └─ /yunohost/portalapi/  → proxy 127.0.0.1:6788  yunohost-portal-api
                                                    │             (both from the
                                                    │             core repo's bin/)
                                        moulinette (YunoHost/moulinette)
                                        builds HTTP routes + argparse CLI from
                                        core's actionsmap YAMLs
                                                    │
                                        core Python logic (YunoHost/yunohost)
                                                    │
                                        OpenLDAP :389 (users, permissions,
                                        app metadata) — also read by postfix,
                                        dovecot, sssd via core's conf templates
```

The surprise most people miss: **the portal's backend is not in the portal
repo.** `yunohost-portal` is only the static SPA; the API it calls
(`/yunohost/portalapi`, port 6788) is `bin/yunohost-portal-api` +
`share/actionsmap-portal.yml` + `src/` in the **core** repo, and the nginx
routes for all of this live in core's `conf/nginx/`. ssowat is only a gate —
it does not serve the portal or handle login.

## Packaging edges (why cross-repo PRs pair up)

From core's `debian/control`:

- `yunohost` **Depends**: `moulinette (>= 13)`, `ssowat (>= 13)`, nginx-extras, slapd, sssd, postfix, dovecot, ...
- `yunohost` **Recommends**: `yunohost-admin (>= 13)`, `yunohost-portal (>= 13)`

Five debs shipped in lockstep from the same apt channels
(unstable/testing/stable fed by each repo's `dev` branch), with core pinning
minimum versions of the others. A contract change (new portal API route
consumed by the SPA, new conf.json key consumed by ssowat) must land in both
repos with matching version bumps, or the pair breaks on channel upgrade.

Static-asset install targets that core's nginx templates alias:

| Repo | `debian/install` target | Aliased by core template |
|---|---|---|
| yunohost-portal | `usr/share/yunohost/portal` | `conf/nginx/yunohost_sso.conf.inc` |
| yunohost-admin | `usr/share/yunohost/admin` | `conf/nginx/yunohost_admin.conf.inc.j2` |
| ssowat | `usr/share/ssowat` (Lua) | `server.conf.j2`, `ssowat.conf` (`access_by_lua_file`) |

Rename a deb install path ⇒ core's regenerated nginx config breaks.

## The runtime contracts (the impact-map material)

Each edge: producer ⇒ consumer, and what silently breaks when you change it.

### 1. Actionsmaps ⇒ generated HTTP/CLI surface

Moulinette turns `share/actionsmap.yml` (admin/CLI) and
`share/actionsmap-portal.yml` (portal) into both the `yunohost` CLI and the
HTTP routes. Frontends hardcode the resulting URLs (`/yunohost/api/...`,
`/yunohost/portalapi/me`) — there is **no codegen and no schema check**
between actionsmap and frontends.
⇒ Renaming/removing an action, its `api:` route, or reshaping args/return
JSON silently breaks yunohost-admin, the portal SPA, and any CLI script.
Admin mirrors some actionsmap validation patterns in its own form helpers —
check both sides when changing a `pattern`.

### 2. Session cookie format

`/etc/yunohost/.ssowat_cookie_secret` (created by core's `01-yunohost`
conf_regen hook) signs the `yunohost.portal` JWT. Core
(`src/authenticators/ldap_ynhuser.py`, used by both APIs) **writes** the
cookie + session files in `/var/cache/yunohost-portal/sessions`; ssowat's
`access.lua` **verifies** both (JWT + session-file mtime, 3-day expiry) and
injects `Authorization: Basic` / `YNH_USER*` headers per permission, with
AES-256-CBC password recovery when `auth_header == "basic-with-password"`.
⇒ Changing the JWT payload claims, session file format, secret path, or
header names must ship in core **and** ssowat together. Rotating the secret
logs everyone out. `ldap_ynhuser` also authenticates logins against LDAP
(`ou=users`) and is moulinette's `api:` authenticator for both APIs.

### 3. `/etc/ssowat/conf.json` (+ `.persistent`)

Generated by core `app_ssowatconf()` (`src/app.py`) from the LDAP permission
model + settings; keys: `domain_portal_urls`, `permissions` (per perm:
`uris` — prefix or `re:` PCRE, `public`, `users`, `auth_header`, `show_tile`,
`logo`...), `redirected_urls`, `cookie_name`, `session_folder`.
`conf.json.persistent` (from the same hook, `{}` by default) is
deep-merged on top so admins/hooks can override without core knowing.
ssowat **hot-reloads both on every request** (mtime+size check) — no service
restart needed when testing conf changes. Longest URI match wins; no match =
denied.
⇒ Changing the permission model in core (`src/permission.py`, `src/app.py`,
setting keys) changes ssowat behavior with zero ssowat-repo change, and vice
versa: a new conf key ssowat expects must be emitted by core.

### 4. nginx as the switchboard (core-owned)

`conf/nginx/server.conf.j2` puts `access_by_lua_file /usr/share/ssowat/access.lua`
in front of every app site; `yunohost_admin.conf.j2` (default server) does
the same for `/yunohost`; `yunohost_api.conf.inc.j2` proxies `/yunohost/api`
and `/yunohost/portalapi` to the two localhost ports; the two `.inc` templates
alias the SPA dirs. Settings feed the Jinja context (e.g. `webadmin_allowlist`
/ `webadmin_allowlist_enabled`, with `post_change_hook` triggering nginx
regen-conf), so `yunohost settings` changes can rewrite nginx.
⇒ Touching auth routing, ports, CSP headers, or URL prefixes ⇒ edit core
`conf/nginx/` and verify regenconf (`yunohost tools regen-conf nginx
--diff`), not just the frontend repo.

### 5. LDAP = the shared state layer

Core is the only writer (users, mail aliases, `ou=permissions`, app metadata).
Postfix, Dovecot, sssd/NSS-PAM, and the `ynh-*` LDAP attributes consumed by
app packages are all readers via core's `conf/` templates. The portal's
`/me` data comes from LDAP through core.
⇒ Schema/attribute renames ripple to mail hooks, `src/user.py`,
`src/permission.py`, portal payload shapes, and every `*_ynh` app that reads
user attributes — the widest blast radius in the stack.

### 6. SSE progress stream

Core runs a log broker (`src/utils/sse.py`); moulinette's API interface
exposes `/yunohost/api/sse`; yunohost-admin's `useSSE.ts` consumes typed
events (start/end/msg/history/toast/heartbeat) to render progress of long
operations started from CLI or API.
⇒ Changing event shapes breaks admin's progress toasts/log panels while the
CLI keeps working — easy to miss because both look fine in CLI testing.

### 7. i18n — three separate Weblate-managed bundles

Core `locales/en.json` (CLI/API strings; moulinette `m18n.n`) feeds CLI and
API error messages. yunohost-admin bundles its own locales
(`src/i18n/locales/*.json`) and yunohost-portal its own (nuxt i18n). They do
**not** share files.
⇒ A user-facing feature spanning portal SPA + core API needs locale keys in
**two repos** (both via Weblate; never hand-edit non-English files). Each
frontend repo has its own `maintenance/missing_i18n_keys.py`-style tooling.

### 8. CORS allowlists

Both API entrypoints read allowlist files at startup
(`/etc/yunohost/.admin-api-allowed-cors-origins`,
`/etc/yunohost/.portal-api-allowed-cors-origins`). A new frontend origin
needing direct API access is a core-side deploy/config change, not a
frontend change.

### 9. App catalog (external)

Core's `src/app_catalog.py` fetches `https://apps.yunohost.org/.../apps.json`
— served by the appstore/catalog repos (adjacent org repos, out of this
skill's style scope). Portal tiles and `yunohost app catalog` reflect it.

## Impact checklist

| Your change touches | Also check |
|---|---|
| permission/auth model, session cookie, secret paths | core `src/app.py`+`src/authenticators/`, ssowat `src/`, portal login flow — all three in one release |
| `share/actionsmap*.yml` actions or arg shapes | yunohost-admin routes/forms + API callers, portal `composables/`, CLI back-compat |
| `/yunohost/portalapi` route set | core `share/actionsmap-portal.yml` **and** portal `composables/api.ts` (portal repo alone is never enough) |
| nginx templates / ports / CSP | regenconf hook `15-nginx`, settings keys feeding templates, deb install paths they alias |
| LDAP schema or attribute names | user.py, permission.py, mail conf templates, portal `/me` payload, `*_ynh` apps |
| SSE event shapes | admin `useSSE.ts` typing + toast/log panels |
| new user-facing string | correct repo's locale bundle (core vs admin vs portal) — separate Weblate projects |
| portal look-and-feel only | portal repo suffices; served statically, no core change needed |

Adjacent org repos worth knowing exist: `YunoHost/issues` (bug tracker for
all of the above), `ynh-dev` (dev container tooling; `use-git` supports each
core repo), appstore/catalog repos, doc repos. Different conventions apply
there — see SKILL.md scope note.

## Main domain concept

The instance's main domain is used to:

- expose the web portal (portal is only reachable on the main domain today)
- define the machine hostname (avoids sudo hostname warnings)
- TLS-encrypt SMTP and dovecot (users set the main domain in mail clients to
  avoid TLS warnings)
- mail forwarding via Sender Rewriting Scheme
- define default email addresses (root@, abuse@)
- define `myhostname` in postfix (EHLO / reverse DNS; should be a FQDN)
- generate the self-signed Local Authority (one CA uploadable to browsers)
- default DNS fields (xmpp etc. are only set on the main domain)

Apps may also rely on it (`main_domain` / `current_host` appear across
YunoHost-Apps code).

## Direction of travel (why old docs are wrong)

The portal used to be a small SPA served by ssowat itself; it was replaced by
an independent Nuxt repo plus the dedicated `yunohost-portal-api` in core,
and admin moved gulp/handlebars → Vue 3 + Vite. So: prefer the code over any
yunohost.org/dev page, and when a change feels oddly split across repos
("why is my portal bug in the core repo?"), it is usually one of the
contracts above. Verify any statement here against `dev` before repeating it.
