# Core architecture

Source: official docs (architecture, main-domain pages), verified against the
dev branch. Four main components around the Python `yunohost` server.

## Moulinette (YunoHost/moulinette)

Small homemade framework. Its major role: build both a web API and a
command-line API from the same Python code, driven by a YAML schema — the
actionsmap (`share/actionsmap.yml` in YunoHost/yunohost). Also handles
authentication, internationalization (m18n) and small utility functions
(e.g. JSON read/write). Own docs: moulinette.readthedocs.io.

## YunoHost core (YunoHost/yunohost)

The core itself. Contains:

- `src/` — Python code managing users, domains, apps, services, backups, ...
- `helpers/` — bash helpers, mainly used by application packagers
  (current generation: `helpers/helpers.v2.1.d/`)
- `hooks/` and `conf/` — hooks and templates used to configure the
  ecosystem (NGINX, Postfix, Dovecot, ...) via regenconf
- `locales/` — internationalized strings (`en.json` is the source)
- `tests/` — pytest suites + bash helper tests
- `share/actionsmap.yml` — the CLI/API schema

## SSOWat (YunoHost/ssowat)

Single sign-on backend. Lua scripts interfaced directly with NGINX, handling
the technical parts of authentication and route access. Configured through
`/etc/ssowat/conf.json`, which YunoHost generates.

## YunoHost-portal (YunoHost/yunohost-portal)

Web user portal: log in, browse installed apps.

## YunoHost-admin (YunoHost/yunohost-admin)

Optional dependency. Web interface for the API built by YunoHost and
Moulinette (the `yunohost-api` service). The official docs page for working
on the admin is self-marked outdated (gulp/handlebars era); today it is a
Vue + Vite app with prettier/eslint — treat the repo's own config as truth.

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
