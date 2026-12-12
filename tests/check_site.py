#!/usr/bin/env python3
"""Dependency-free integrity checks for the static GitHub Pages tree.

Run from the repository root: python tests/check_site.py
"""
from __future__ import annotations

import html
import json
import os
import posixpath
import re
import sys
from urllib.parse import unquote, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ERRORS: list[str] = []
WARNINGS: list[str] = []

ATTR_RE = re.compile(
    r'(?is)\b(href|src|poster|action|data-src|data-bg|data-lazy-src|data-original)\s*=\s*(["\'])(.*?)\2')
SRCSET_RE = re.compile(r'(?is)\bsrcset\s*=\s*(["\'])(.*?)\1')
CSS_URL_RE = re.compile(r'url\(\s*([\'"]?)([^)\'"]+)\1\s*\)')
WP_ENDPOINT_RE = re.compile(
    r'(?i)(?:wp-json|xmlrpc\.php|wp-login\.php|wp-comments-post\.php|admin-ajax\.php|wp-cron\.php)')
SECRET_RE = re.compile(
    r'(?i)(DB_PASSWORD|AUTH_KEY|SECURE_AUTH_KEY|LOGGED_IN_KEY|NONCE_SALT|'
    r'BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,})')

PAGE_EXT = (".html", ".htm")
checked_links = 0


def read(path: str) -> str:
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def exists_target(rel_file: str, path: str) -> bool:
    path = unquote(path.split("?")[0].split("#")[0])
    if not path:
        return True
    if path.startswith("/"):
        # root-relative links break under /<repo>/ on project Pages
        ERRORS.append(f"{rel_file}: root-relative URL {path!r} (breaks on project Pages base path)")
        return False
    target = posixpath.normpath(posixpath.join(posixpath.dirname(rel_file), path))
    candidates = [target]
    if not os.path.splitext(target)[1] or path.endswith("/"):
        candidates = [target.rstrip("/") + ".html", target.rstrip("/") + "/index.html", target]
    return any(os.path.isfile(os.path.join(ROOT, c)) for c in candidates if c)


def check_html(rel_file: str) -> None:
    global checked_links
    text = read(os.path.join(ROOT, rel_file))
    # canonical links are intentionally absolute (production domain)
    scan = re.sub(r'(?is)<link\b[^>]*\brel=["\'](?:canonical|hreflang)["\'][^>]*>', "", text)
    for m in ATTR_RE.finditer(scan):
        val = html.unescape(m.group(3)).strip()
        if not val or val.startswith(("data:", "mailto:", "tel:", "javascript:", "#")):
            continue
        sp = urlsplit(val)
        if sp.scheme in ("http", "https"):
            if sp.netloc in ("internal-stroy.ru", "www.internal-stroy.ru"):
                # only canonical/OG/JSON-LD may stay absolute; attributes may not
                ERRORS.append(f"{rel_file}: absolute production URL in {m.group(1)}: {val}")
            if WP_ENDPOINT_RE.search(val):
                ERRORS.append(f"{rel_file}: WordPress endpoint reference: {val}")
            continue
        if sp.scheme or sp.netloc:
            continue
        checked_links += 1
        if not exists_target(rel_file, sp.path):
            ERRORS.append(f"{rel_file}: missing target for {m.group(1)}={val}")
    for m in SRCSET_RE.finditer(text):
        for candidate in m.group(2).split(","):
            candidate = candidate.strip()
            if not candidate:
                continue
            u = candidate.split()[0]
            if u.startswith(("data:", "http:", "https:", "//")):
                if u.startswith(("http:", "https:")) and "internal-stroy.ru" in u:
                    ERRORS.append(f"{rel_file}: absolute production URL in srcset: {u}")
                continue
            checked_links += 1
            if not exists_target(rel_file, u):
                ERRORS.append(f"{rel_file}: missing srcset target {u}")
    if WP_ENDPOINT_RE.search(text):
        ERRORS.append(f"{rel_file}: contains a WordPress endpoint string")
    if SECRET_RE.search(text):
        ERRORS.append(f"{rel_file}: possible secret material")
    if "217.18.61.36" in text:
        ERRORS.append(f"{rel_file}: stale development host reference")
    if re.search(r"(?i)Dynamic page generated|WP-Super-Cache|ymCmsRip", text):
        ERRORS.append(f"{rel_file}: WordPress cache runtime metadata")
    # indexable pages must keep their canonical
    robots = re.search(r'(?is)<meta[^>]+name=["\']robots["\'][^>]+content=["\']([^"\']*)', text)
    noindex = bool(robots and "noindex" in robots.group(1).lower())
    if not noindex and rel_file != "404.html":
        canon = re.search(r'(?is)<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)', text)
        if not canon:
            ERRORS.append(f"{rel_file}: indexable page without canonical")
        elif not canon.group(1).startswith("https://internal-stroy.ru/"):
            ERRORS.append(f"{rel_file}: canonical is not the production domain: {canon.group(1)}")


def check_css(rel_file: str) -> None:
    text = read(os.path.join(ROOT, rel_file))
    for m in CSS_URL_RE.finditer(text):
        raw = m.group(2)
        if raw.startswith(("data:", "#")) or urlsplit(raw).scheme or raw.startswith("//"):
            continue
        target = posixpath.normpath(posixpath.join(posixpath.dirname(rel_file),
                                                   raw.split("?")[0].split("#")[0]))
        if not os.path.isfile(os.path.join(ROOT, target)):
            ERRORS.append(f"{rel_file}: missing CSS asset {raw}")


def main() -> int:
    if not os.path.isfile(os.path.join(ROOT, ".nojekyll")):
        ERRORS.append("missing .nojekyll")
    if not os.path.isfile(os.path.join(ROOT, "index.html")):
        ERRORS.append("missing index.html")

    for dirpath, dirs, files in os.walk(ROOT):
        # docs/ is documentation, not site content: it may legitimately name
        # WordPress endpoints, the old host or the rollback IP.
        dirs[:] = [d for d in dirs if d not in (".git", ".github", "tests", "docs")]
        for f in files:
            rel = os.path.relpath(os.path.join(dirpath, f), ROOT).replace(os.sep, "/")
            if f.endswith(PAGE_EXT):
                check_html(rel)
            elif f.endswith(".css"):
                check_css(rel)

    # sitemaps point at production URLs; every path must exist locally
    for fn in ("post-sitemap.xml", "page-sitemap.xml", "category-sitemap.xml",
               "post_tag-sitemap.xml", "author-sitemap.xml"):
        p = os.path.join(ROOT, fn)
        if not os.path.isfile(p):
            ERRORS.append(f"missing sitemap {fn}")
            continue
        for loc in re.findall(r"<loc>(.*?)</loc>", read(p)):
            path = unquote(urlsplit(html.unescape(loc)).path).lstrip("/")
            if not path:
                continue
            candidates = [path, path + ".html", path.rstrip("/") + "/index.html"]
            if not any(os.path.isfile(os.path.join(ROOT, c)) for c in candidates):
                ERRORS.append(f"{fn}: sitemap URL has no local file: {loc}")

    robots = read(os.path.join(ROOT, "robots.txt")) if os.path.isfile(os.path.join(ROOT, "robots.txt")) else ""
    if "https://internal-stroy.ru/sitemap_index.xml" not in robots:
        ERRORS.append("robots.txt does not point at the production sitemap")

    try:
        with open(os.path.join(ROOT, "search-index.json"), encoding="utf-8") as f:
            idx = json.load(f)
        if not isinstance(idx, list) or not idx:
            ERRORS.append("search-index.json is empty or invalid")
    except Exception as e:  # noqa: BLE001
        ERRORS.append(f"search-index.json: {e}")

    feed = read(os.path.join(ROOT, "feed", "index.xml")) if os.path.isfile(os.path.join(ROOT, "feed", "index.xml")) else ""
    if "<rss" not in feed or "<channel>" not in feed:
        ERRORS.append("feed/index.xml is not a valid RSS channel")

    print(f"HTML/CSS link targets checked: {checked_links}")
    if WARNINGS:
        print(f"Warnings: {len(WARNINGS)}")
        for w in WARNINGS[:20]:
            print("  WARN", w)
    if ERRORS:
        print(f"FAILED with {len(ERRORS)} error(s):", file=sys.stderr)
        for e in ERRORS[:60]:
            print("  ERROR", e, file=sys.stderr)
        return 1
    print("All static site checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
