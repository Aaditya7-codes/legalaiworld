#!/usr/bin/env python3
"""Generate sitemap.xml from every index.html in the repo.

`lastmod` is per-page and honest. It used to be today's date stamped on
every URL, which meant a one-page edit announced that all 35 pages had
changed. Google discounts a lastmod that behaves like that, and the
signal is worth keeping accurate precisely for the case it's designed
for -- a refreshed article that needs recrawling.

Note that file mtime is deliberately not used: build_index_pages.py
rewrites the homepage and every category archive on each run, so their
mtimes churn even when the bytes are identical. Git knows the difference.
"""
from __future__ import annotations

import re
import subprocess
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://legalaiworld.com"
EXCLUDE_DIRS = {"assets", "scripts"}


def is_site_page(path) -> bool:
    """Skip anything under a dot-directory.

    .git, .github and especially .claude/worktrees hold complete copies
    of the site; without this the sitemap silently doubles and every
    page looks like a canonical mismatch.
    """
    parts = path.relative_to(ROOT).parts
    return not any(part.startswith(".") for part in parts) and parts[0] not in EXCLUDE_DIRS
# Redirect stubs retired in favor of a stronger sibling article covering
# the same topic -- kept on disk (meta-refresh + canonical) but not
# listed in the sitemap since they're not meant to be indexed separately.
EXCLUDE_ROUTES: set[str] = {
    "/category/uncategorized/",
    "/7-best-ai-tools-for-contract-review-lawyers-in-2025/",
    "/7-best-legal-ai-chatbots-for-lawyers-in-september-2025-reviewed/",
}


def route_for(page: Path) -> str:
    rel = page.relative_to(ROOT)
    if rel.parent == Path("."):
        return "/"
    return f"/{rel.parent.as_posix()}/"


def git(*args: str) -> str:
    """Run a git command, returning '' if git or the repo isn't available."""
    try:
        result = subprocess.run(("git", "-C", str(ROOT), *args),
                                capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout if result.returncode == 0 else ""


def dirty_paths() -> set[str]:
    """Repo-relative paths with uncommitted changes, staged or not.

    These are the pages actually changing in this run -- the standard
    workflow regenerates the sitemap before committing, so this is the
    normal way a genuine edit gets today's date.
    """
    out = git("-c", "core.quotepath=false", "status", "--porcelain",
              "--untracked-files=all")
    paths = set()
    for line in out.splitlines():
        if len(line) < 4:
            continue
        path = line[3:]
        if " -> " in path:                       # rename: take the destination
            path = path.split(" -> ", 1)[1]
        paths.add(path.strip('"'))
    return paths


def commit_dates() -> dict[str, str]:
    """Map each path to the date of the last commit that touched it.

    One walk of the log rather than a subprocess per file. Comes back
    empty or partial on a shallow clone (Actions checks out depth 1 by
    default), which is why the caller has further fallbacks.
    """
    out = git("-c", "core.quotepath=false", "log", "--format=%x00%cs",
              "--name-only", "--no-renames")
    dates: dict[str, str] = {}
    current = ""
    for line in out.splitlines():
        if line.startswith("\x00"):
            current = line[1:]
        elif line and current:
            dates.setdefault(line.strip('"'), current)   # log is newest-first
    return dates


def previous_lastmods() -> dict[str, str]:
    """What the existing sitemap already claimed, so untouched pages keep it."""
    path = ROOT / "sitemap.xml"
    if not path.is_file():
        return {}
    xml = path.read_text(encoding="utf-8")
    return dict(re.findall(
        r"<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>", xml))


def main() -> None:
    pages = {
        route_for(p): p.relative_to(ROOT).as_posix()
        for p in ROOT.rglob("index.html")
        if is_site_page(p)
    }
    routes = sorted(r for r in pages if r not in EXCLUDE_ROUTES)

    today = date.today().isoformat()
    dirty = dirty_paths()
    committed = commit_dates()
    previous = previous_lastmods()

    def last_modified(route: str) -> str:
        path = pages[route]
        if path in dirty:                        # changing right now
            return today
        if path in committed:                    # last commit that touched it
            return committed[path]
        if f"{SITE}{route}" in previous:         # shallow clone: trust the old value
            return previous[f"{SITE}{route}"]
        return today                             # genuinely new page

    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    changed = 0
    for route in routes:
        stamp = last_modified(route)
        changed += stamp == today
        lines.append("  <url>")
        lines.append(f"    <loc>{SITE}{route}</loc>")
        lines.append(f"    <lastmod>{stamp}</lastmod>")
        lines.append("  </url>")
    lines.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote sitemap.xml with {len(routes)} URLs ({changed} dated today)")


if __name__ == "__main__":
    main()
