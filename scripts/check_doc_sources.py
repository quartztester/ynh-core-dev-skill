#!/usr/bin/env python3
"""Doc-drift sentinel: has YunoHost/doc changed under a skill source page
since the skill reference was distilled from it?

Manifest: scripts/doc_sources.json (last-reviewed commit per page).
Unauthenticated api.github.com (~60 req/h: 1 req/page clean, 2 when drifted).
Exit 0 = no drift; exit 1 = pages drifted, re-review the mapped skill files
(read the listed commits + raw page), then re-baseline via --update.

Usage: python3 scripts/check_doc_sources.py [--update]
"""

import json
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MANIFEST = Path(__file__).parent / "doc_sources.json"
API = "https://api.github.com/repos/YunoHost/doc/commits"


def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "ynh-skill-sentinel"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())


def main():
    update = "--update" in sys.argv
    man = json.loads(MANIFEST.read_text())
    pages = man["pages"]

    def latest(path):
        try:
            return get(f"{API}?path={path}&per_page=1")[0]
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError):
            # network/rate-limit failure is NOT staleness (see loop step 0)
            return None

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = dict(zip(pages.keys(), pool.map(latest, pages.keys())))

    drifted, unknown = [], []
    for path, commit in results.items():
        entry = pages[path]
        if commit is None:
            unknown.append(path)
            print(f"UNKNOWN {path} (network/rate limit — not staleness; treat "
                  f"reference claims as unverified, retry later)")
            continue
        if commit["sha"].startswith(entry["last_reviewed_sha"][:12]) or \
           entry["last_reviewed_sha"].startswith(commit["sha"][:12]):
            print(f"OK      {path}")
        else:
            drifted.append(path)
            print(f"DRIFT   {path}")
            print(f"        skill files to re-review: {', '.join(entry['skill_files'])}")
            since = get(f"{API}?path={path}&since={entry['last_reviewed_date']}&per_page=10")
            for c in reversed(since):
                print(f"        {c['sha'][:8]} {c['commit']['committer']['date']} "
                      f"{c['commit']['message'].splitlines()[0][:80]}")
            if len(since) == 10:
                print("        (more commits than shown)")

    if update:
        for path, commit in results.items():
            if commit is None:
                print(f"NOT RE-BASELINED {path} (no live data — never baseline on UNKNOWN)")
                continue
            pages[path]["last_reviewed_sha"] = commit["sha"][:12]
            pages[path]["last_reviewed_date"] = commit["commit"]["committer"]["date"]
        MANIFEST.write_text(json.dumps(man, indent=1) + "\n")
        print("manifest re-baselined to current HEADs"
              + (" -- ASSUMES drifted pages were re-reviewed first" if drifted else ""))

    checked = len(pages) - len(unknown)
    print(f"{checked - len(drifted)}/{checked} reachable doc pages unchanged since review"
          + (f" ({len(unknown)} UNKNOWN)" if unknown else ""))
    return 1 if drifted else 0


if __name__ == "__main__":
    sys.exit(main())
