#!/usr/bin/env python3
"""Probe references/architecture.md claims against live YunoHost dev branches.

Read-only, unauthenticated (public raw.githubusercontent.com). Run before
trusting the architecture reference, and periodically to catch drift.
Exit 0 = all claims hold; exit 1 = something moved, re-trace before citing.

Usage: python3 scripts/check_architecture_facts.py [-q]
"""

import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = "https://raw.githubusercontent.com/YunoHost/{repo}/dev/{path}"

# (claim label, repo, path, marker substring or None for existence-only)
CLAIMS = [
    ("portalapi entrypoint on 6788 lives in core", "yunohost", "bin/yunohost-portal-api", "DEFAULT_PORT = 6788"),
    ("portal actionsmap is a core file", "yunohost", "share/actionsmap-portal.yml", "portal:"),
    ("core writes ssowat conf.json", "yunohost", "src/app.py", 'write_to_json("/etc/ssowat/conf.json"'),
    ("cookie secret shared core<->ssowat", "yunohost", "src/app.py", "/etc/yunohost/.ssowat_cookie_secret"),
    ("session folder shared core<->ssowat", "yunohost", "src/app.py", "session_folder"),
    ("helpers shell into core permission funcs", "yunohost", "helpers/helpers.v2.1.d/permission", "from yunohost.permission import permission_create"),
    ("SSE broker in core", "yunohost", "src/utils/sse.py", None),
    ("LDAP authenticator in core", "yunohost", "src/authenticators/ldap_ynhuser.py", "ldap_ynhuser"),
    ("ssowat gate reads generated conf", "ssowat", "src/config.lua", "/etc/ssowat/conf.json"),
    ("ssowat verifies session cookie per request", "ssowat", "src/access.lua", "check_authentication"),
    ("portal SPA served by core nginx template", "yunohost", "conf/nginx/yunohost_sso.conf.inc", "/usr/share/yunohost/portal/"),
    ("admin SPA served by core nginx template", "yunohost", "conf/nginx/yunohost_admin.conf.inc.j2", "/usr/share/yunohost/admin/"),
    ("nginx proxies api+portalapi", "yunohost", "conf/nginx/yunohost_api.conf.inc.j2", "6788"),
    ("every app site passes ssowat", "yunohost", "conf/nginx/server.conf.j2", "access.lua"),
    ("core pins ssowat version", "yunohost", "debian/control", "ssowat"),
    ("core pins moulinette version", "yunohost", "debian/control", "moulinette"),
    ("portal deb installs to aliased dir", "yunohost-portal", "debian/install", "usr/share/yunohost/portal"),
    ("admin deb installs to aliased dir", "yunohost-admin", "debian/install", "usr/share/yunohost/admin"),
    ("portal SPA calls portalapi", "yunohost-portal", "composables/api.ts", "/yunohost/portalapi"),
    ("admin consumes SSE events", "yunohost-admin", "src/composables/useSSE.ts", "sse"),
]


def fetch(repo, path):
    url = BASE.format(repo=repo, path=path)
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            return r.read().decode("utf-8", "replace")
    except Exception as e:
        return None if hasattr(e, "code") and e.code == 404 else _rethrow(e)


def _rethrow(e):
    raise e


def check(claim):
    label, repo, path, marker = claim
    try:
        body = fetch(repo, path)
    except Exception as e:
        return label, False, f"fetch error: {e}"
    if body is None:
        return label, False, f"{repo}/dev/{path} not found"
    if marker is not None and marker not in body:
        return label, False, f"marker missing in {repo}/dev/{path}: {marker!r}"
    return label, True, "ok"


def main():
    quiet = "-q" in sys.argv
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(check, CLAIMS))
    failed = 0
    for label, ok, detail in results:
        if not quiet or not ok:
            print(f"{'PASS' if ok else 'FAIL'}  {label}" + ("" if ok else f" -- {detail}"))
        failed += 0 if ok else 1
    print(f"{len(results) - failed}/{len(results)} architecture claims hold against dev")
    if failed:
        print("Re-trace the failing claims in the repos before citing them; "
              "update references/architecture.md and this script together.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
