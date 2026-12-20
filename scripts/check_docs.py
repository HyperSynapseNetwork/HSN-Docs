#!/usr/bin/env python3
"""Static content/link checks for the HSN-Docs portal.

Complements `docs_sync.py verify` (generated-file integrity) and the VitePress
build (route/dead-link compile check).  Catches the failure modes the old
HSN-Docs had no gate for:

  * placeholder home page / junk pages
  * one-line stub pages (empty sections)
  * stale claims in current docs (old PMP binaries, old systemd service,
    legacy JSON-fallback migration wording, AGPL claims for Apache-2.0 PMP)
  * hand-maintained copies of product docs that bypass the sync pipeline
  * missing IA landing pages, unconfigured locale trees, hard-coded CJK labels
    in non-Chinese sidebars
  * broken internal links, absolute links to the production domain

Usage:
  python3 scripts/check_docs.py [--root .] [--policy docs-policy.json]
  python3 scripts/check_docs.py --external-links   # warn-only external probe
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

FENCE_RE = re.compile(r"(?m)^(```|~~~)[^\n]*\n.*?^\1[ \t]*$", re.S)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HTML_ATTR_RE = re.compile(r"\b(?:src|href)=\"([^\"]+)\"")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
CJK_RE = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
HOME_PLACEHOLDER_IDS = {"know-nothing": "不知道写什么了", "tagline": "HSN存文档的地方", "fast": "HSN导的超快"}


def strip_frontmatter(text: str) -> str:
    return re.sub(r"\A---\n.*?\n---\n?", "", text, count=1, flags=re.S)


def read_frontmatter_text(text: str) -> str:
    m = re.match(r"\A---\n(.*?)\n---", text, flags=re.S)
    return m.group(1) if m else ""


def strip_code(text: str) -> str:
    """Remove fenced code blocks and inline code spans for prose/link scans."""
    text = FENCE_RE.sub("", text)
    return INLINE_CODE_RE.sub("", text)


def content_lines(text: str) -> list[str]:
    """Non-empty prose lines, excluding headings, frontmatter and sync banner."""
    text = strip_frontmatter(text)
    text = re.sub(r"(?ms)^::: info 自动同步页面\n.*?^:::\s*$", "", text)
    text = re.sub(r"(?ms)^<script[^>]*>.*?</script>\s*$", "", text)
    text = re.sub(r"(?ms)^<style[^>]*>.*?</style>\s*$", "", text)
    lines = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            continue
        if line in {":::", "---"} or line.startswith(":::"):
            continue
        if line.startswith("<!--") and line.endswith("-->"):
            continue
        if re.fullmatch(r"<[^>]+>", line):
            continue
        lines.append(line)
    return lines


def iter_md(root: Path, ignore_dirs: set[str]):
    for path in sorted(root.rglob("*.md")):
        rel = path.relative_to(root)
        if any(part in ignore_dirs for part in rel.parts):
            continue
        yield rel.as_posix(), path


def oneline(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()[:180]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".")
    parser.add_argument("--policy", default="docs-policy.json")
    parser.add_argument("--external-links", action="store_true",
                        help="also probe external http(s) links (warn-only)")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    policy_path = Path(args.policy)
    if not policy_path.is_absolute():
        policy_path = (Path.cwd() / policy_path) if (Path.cwd() / policy_path).is_file() else root / policy_path
    policy = json.loads(policy_path.read_text(encoding="utf-8"))

    ignore_dirs = set(policy.get("ignore_dirs", []))
    legacy_prefixes = tuple(policy.get("legacy_prefixes", []))
    errors: list[tuple[str, str, str]] = []  # (rule, location, message)
    warnings: list[tuple[str, str, str]] = []

    pages: dict[str, tuple[str, str]] = {}
    for rel, path in iter_md(root, ignore_dirs):
        pages[rel] = (path.read_text(encoding="utf-8", errors="replace"), path.as_posix())

    def is_legacy(rel: str) -> bool:
        return rel.startswith(legacy_prefixes)

    def add(rule: str, rel: str, message: str, line: int | None = None) -> None:
        loc = f"{rel}:{line}" if line else rel
        errors.append((rule, loc, message))

    allow = {(e["path"], e["rule"]): e for e in policy.get("allowlist", [])}
    allow_hits: set[tuple[str, str]] = set()

    # R01 / R03 — placeholders on home and forbidden junk phrases everywhere
    home = policy.get("home", "index.md")
    if home in pages:
        text = strip_code(pages[home][0])
        for phrase in policy.get("home_placeholder_phrases", []):
            if phrase in text:
                add("R01-home-placeholder", home, f"placeholder text on home page: {phrase!r}")
    for rel, (text, _) in pages.items():
        if is_legacy(rel):
            continue
        prose = strip_code(text)
        for phrase in policy.get("forbidden_phrases", []):
            rx = re.compile(r"\bTODO\b") if phrase == "TODO" else None
            for lineno, line in enumerate(prose.splitlines(), 1):
                hit = rx.search(line) if rx else (phrase in line)
                if hit:
                    add("R03-forbidden-phrase", rel, f"forbidden phrase {phrase!r}: {oneline(line)}", lineno)

    # R02 — stub pages (thin content), legacy archive exempt
    min_lines = int(policy.get("stub_min_content_lines", 2))
    allow_stub = set(policy.get("allow_stub", []))
    for rel, (text, _) in pages.items():
        if is_legacy(rel) or rel in allow_stub:
            continue
        lines = content_lines(text)
        if len(lines) < min_lines:
            add("R02-stub-page", rel, f"only {len(lines)} content line(s) (< {min_lines}); write real content or move to legacy/")

    # R04 / R05 / R06 / R07 / R13 — stale claims and portal hygiene
    site_domains = policy.get("absolute_site_domains", [])
    raw_hosts = policy.get("raw_hotlink_hosts", [])
    pmp_license = policy.get("pmp_license", {})
    for rel, (text, _) in pages.items():
        if is_legacy(rel):
            continue
        # Stale claims and license markers are often inside fenced code blocks
        # (commands, binary names), so scan the full text minus frontmatter.
        prose_no_code = strip_code(text)
        raw_lines = strip_frontmatter(text).splitlines()
        lines = raw_lines
        for pattern in policy.get("stale_patterns", []):
            rx = re.compile(pattern["regex"])
            for lineno, line in enumerate(lines, 1):
                if rx.search(line):
                    key = (rel, pattern["id"])
                    if key in allow:
                        allow_hits.add(key)
                        warnings.append(("allowlisted", f"{rel}:{lineno}", f"{pattern['id']}: {oneline(line)}"))
                    else:
                        add(f"R04-{pattern['id']}", rel, f"{pattern['description']}: {oneline(line)}", lineno)

        fm = read_frontmatter_text(text)
        is_pmp = "phira-mp-plus" in rel or (
            pmp_license.get("repo", "") and
            re.search(r'source_repo:\s*"?' + re.escape(pmp_license.get("repo", "")) + r'"?', fm) is not None
        )
        if is_pmp and pmp_license:
            for lineno, line in enumerate(lines, 1):
                for marker in pmp_license.get("forbidden_markers", []):
                    if marker in line:
                        add("R05-pmp-license", rel, f"PMP is {pmp_license['expected']}, not {marker!r}: {oneline(line)}", lineno)
                wrong = pmp_license.get("wrong_license_link")
                if wrong and wrong in line:
                    add("R05-pmp-license", rel, f"license link points at {wrong}; must target {pmp_license['repo']}/LICENSE", lineno)

        # stale migration wording targets current docs, not the legacy archive
        for lineno, line in enumerate(prose_no_code.splitlines(), 1):
            for domain in site_domains:
                if domain in line:
                    add("R07-absolute-site-link", rel, f"absolute link to {domain}; use a relative internal link", lineno)
            for host in raw_hosts:
                if host in line:
                    is_img = re.search(r"!\[[^\]]*\]\([^)]*" + re.escape(host), line) or \
                        re.search(r"<img[^>]+src=\"[^\"]*" + re.escape(host), line)
                    if is_img:
                        add("R13-raw-hotlink", rel, f"image hotlinks {host}; mirror the asset under public/synced/", lineno)

    # R08 — locale configuration and unmanaged legacy copies
    configured = set(policy.get("locale_dirs", {}).keys())
    known_locale_dirs = {"en", "ja", "zh-tw", "zh-TW", "ko", "fr", "de", "ru"}
    for child in sorted(root.iterdir()):
        if child.is_dir() and child.name in known_locale_dirs and child.name not in configured:
            add("R08-locale-unconfigured", child.name + "/",
                f"locale tree {child.name}/ is not configured in docs-policy.json; archive/remove it or add it to locale_dirs and translation coverage")
    for prefix in policy.get("unmanaged_legacy_copies", []):
        for rel in pages:
            if rel.startswith(prefix):
                add("R10-unmanaged-copy", rel,
                    f"hand-maintained copy of product docs under {prefix}; must be generated by scripts/docs_sync.py")

    # R10 — managed globs must be lock-backed
    lock_path = root / "docs-sync.lock.json"
    lock_files: set[str] = set()
    if lock_path.is_file():
        lock_files = set(json.loads(lock_path.read_text(encoding="utf-8")).get("files", {}))
        exceptions = set(policy.get("managed_exceptions", []))
        managed_globs = policy.get("managed_globs", [])
        for rel in pages:
            if rel in exceptions or is_legacy(rel):
                continue
            if any(fnmatch.fnmatch(rel, glob) for glob in managed_globs):
                if rel not in lock_files:
                    add("R10-unmanaged-copy", rel, "matches a managed glob but is not in docs-sync.lock.json (hand edit or stale file)")
    else:
        managed_globs = policy.get("managed_globs", [])
        for rel in pages:
            if any(fnmatch.fnmatch(rel, glob) for glob in managed_globs):
                add("R10-unmanaged-copy", rel, "generated doc exists but docs-sync.lock.json is missing")
                break

    # R11 — required IA landing pages
    for needed in policy.get("required_pages", []):
        if needed not in pages:
            add("R11-required-page", needed, "required landing page is missing")

    # R12 — internal link resolution (relative + root-absolute routes)
    route_to_file: dict[str, str] = {}
    for rel in pages:
        route = "/" + rel[:-3]
        route_to_file[route] = rel
        if route.endswith("/index"):
            route_to_file[route[: -len("index")]] = rel
        route_to_file[route + ".html"] = rel
    public_dir = root / "public"

    def resolve_internal(rel: str, target: str) -> tuple[bool, str]:
        raw = target.strip().strip("<>")
        if not raw or raw.startswith(("#", "mailto:", "tel:")) or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", raw):
            return True, ""
        if "{{" in raw or "${" in raw or "*" in raw or raw.startswith("<"):
            return True, ""
        path = raw.split("#", 1)[0].split("?", 1)[0]
        if not path:
            return True, ""
        if path.startswith("/"):
            clean = path[:-3] if path.endswith(".md") else (path.rstrip("/") if path != "/" else "/")
            if clean in route_to_file or path in route_to_file:
                return True, ""
            if path == "/" and "index.md" in pages:
                return True, ""
            candidate = public_dir / path.lstrip("/")
            if candidate.is_file():
                return True, ""
            # VitePress may emit .html
            if path.endswith(".html"):
                return (path[:-5] in route_to_file, path)
            if (public_dir / path.lstrip("/") / "index.html").is_file():
                return True, ""
            return False, f"root-absolute link does not resolve to a page/asset: {path}"
        # relative link
        joined = (Path(rel).parent / path).as_posix()
        candidates = [joined]
        if not path.endswith((".md", ".html", ".json", ".svg", ".png", ".jpg", ".txt", ".yml", ".yaml")):
            candidates += [joined + ".md", joined + "/index.md"]
        for cand in candidates:
            norm = Path(cand).as_posix()
            if norm.startswith("./"):
                norm = norm[2:]
            if norm in pages or (root / norm).is_file():
                return True, ""
        return False, f"relative link does not resolve: {raw}"

    link_regex = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
    external_links: set[str] = set()
    for rel, (text, _) in pages.items():
        prose = strip_code(text)
        for lineno, line in enumerate(prose.splitlines(), 1):
            targets = [m.group(1) for m in link_regex.finditer(line)]
            targets += [m.group(1) for m in HTML_ATTR_RE.finditer(line)]
            for target in targets:
                if target.startswith(("http://", "https://")):
                    external_links.add(target)
                    continue
                ok, message = resolve_internal(rel, target)
                if not ok:
                    add("R12-broken-internal-link", rel, message, lineno)

    # R09 — non-Chinese sidebars must not leak hard-coded CJK group labels
    sidebar_file = root / policy.get("sidebar_file", ".vitepress/cache/sidebar.json")
    if sidebar_file.is_file():
        try:
            sidebar = json.loads(sidebar_file.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            add("R09-sidebar-i18n", str(sidebar_file), f"cannot parse sidebar cache: {exc}")
        else:
            prefixes = policy.get("sidebar_non_zh_prefixes", [])
            for key, groups in sidebar.items():
                if not any(key.startswith(p) for p in prefixes):
                    continue
                for group in groups:
                    label = group.get("text", "")
                    if CJK_RE.search(label):
                        add("R09-sidebar-i18n", f"sidebar[{key}]", f"non-Chinese sidebar group label is CJK/hard-coded: {label!r}")

    # Summary
    counts = Counter(rule for rule, _, _ in errors)
    for rule, loc, message in errors:
        print(f"[{rule}] {loc}: {message}", file=sys.stderr)
    if warnings:
        print(f"--- {len(warnings)} warning(s) / allowlisted ---", file=sys.stderr)
        for kind, loc, message in warnings[:20]:
            print(f"  WARN {loc}: {message}", file=sys.stderr)
    print(f"checked {len(pages)} markdown page(s)")
    if errors:
        print(f"docs check FAILED: {len(errors)} error(s) in {len(counts)} rule(s): " +
              ", ".join(f"{rule}={n}" for rule, n in sorted(counts.items())), file=sys.stderr)
        if allow_hits:
            print(f"allowlisted (still tracked): {len(allow_hits)}", file=sys.stderr)
        return 1
    print(f"docs check passed: 0 errors, {len(warnings)} warning(s)")

    if args.external_links:
        probe_external(external_links)
    return 0


def probe_external(links: set[str]) -> None:
    """Warn-only external link probe (HEAD, fallback GET, short timeout, threaded)."""
    from concurrent.futures import ThreadPoolExecutor, as_completed

    host_counts: dict[str, int] = {}
    for url in links:
        host = urllib.parse.urlparse(url).netloc
        host_counts[host] = host_counts.get(host, 0) + 1
    print(f"external links: {len(links)} URL(s) across {len(host_counts)} host(s) "
          f"(warn-only, not a gate; top hosts: {', '.join(f'{h}×{n}' for h, n in sorted(host_counts.items(), key=lambda kv: -kv[1])[:5])})",
          flush=True)

    def probe(url: str) -> tuple[str, str] | None:
        try:
            safe_url = urllib.parse.quote(url, safe=":/?&=%#[]@!$&'()*+,;~")
            req = urllib.request.Request(safe_url, method="HEAD", headers={"User-Agent": "hsn-docs-linkcheck/1.0"})
            with urllib.request.urlopen(req, timeout=6) as resp:
                if resp.status >= 400:
                    return (url, f"HTTP {resp.status}")
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 405, 429):
                return None  # head-hostile / rate-limited, treat as unknown
            return (url, f"HTTP {exc.code}")
        except Exception as exc:  # noqa: BLE001
            return (url, type(exc).__name__)
        return None

    failures: list[tuple[str, str]] = []
    with ThreadPoolExecutor(max_workers=12) as pool:
        futures = [pool.submit(probe, url) for url in sorted(links)]
        for fut in as_completed(futures):
            result = fut.result()
            if result:
                failures.append(result)
    if failures:
        print(f"external probe: {len(failures)} inconclusive/failed (warn-only):")
        for url, reason in sorted(failures)[:25]:
            print(f"  WARN {url} ({reason})")
    else:
        print("external probe: no obvious failures")


if __name__ == "__main__":
    sys.exit(main())
