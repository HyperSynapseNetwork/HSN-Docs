#!/usr/bin/env python3
"""Sync pinned reference docs from HSN product repositories into HSN-Docs.

The product repositories stay the single source of truth.  HSN-Docs only keeps
generated copies (plus hand-written landing pages) so the portal can be built
and mirrored without cloning every product repository at build time.

Commands
--------
  sync            resolve refs, write generated pages + assets + lock file
  verify          regenerate from the pinned commits and compare with disk
  check-upstream  resolve the *current* upstream refs and report drift
  status          print the lock summary

Refs
----
  latest-release  newest stable SemVer git tag (vX.Y.Z)
  tag:<tag>       explicit tag
  branch:<name>   branch head
  commit:<sha>    explicit commit

Only the Python standard library and `git` are required (git is used for
`ls-remote`; file bytes are fetched from raw.githubusercontent.com and cached
under .docs-cache/).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import posixpath
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

RAW_BASE = "https://raw.githubusercontent.com"
GITHUB_BASE = "https://github.com"
LOCK_NAME = "docs-sync.lock.json"
MANIFEST_NAME = "docs-sync.json"
DEFAULT_CACHE = ".docs-cache"


# ---------------------------------------------------------------------------
# git helpers
# ---------------------------------------------------------------------------

def _run(cmd: list[str], timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def _git_retry(args: list[str], attempts: int = 3) -> str:
    last = ""
    for attempt in range(attempts):
        try:
            proc = _run(["git", *args])
            if proc.returncode == 0:
                return proc.stdout
            last = proc.stderr.strip() or proc.stdout.strip()
        except Exception as exc:  # noqa: BLE001 - network/tool error
            last = str(exc)
        if attempt + 1 < attempts:
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"git {' '.join(args)} failed: {last}")


def _semver(tag: str) -> tuple[int, int, int] | None:
    m = re.match(r"^v?(\d+)\.(\d+)\.(\d+)$", tag)
    if not m:
        return None
    return tuple(int(x) for x in m.groups())  # type: ignore[return-value]


def resolve_ref(repo: str, ref: str) -> tuple[str, str]:
    """Return (resolved_ref, commit) for a manifest source."""
    url = f"https://github.com/{repo}.git"

    if ref == "latest-release":
        out = _git_retry(["ls-remote", "--tags", url])
        tags: dict[str, str] = {}
        peeled: dict[str, str] = {}
        for line in out.splitlines():
            sha, _, name = line.partition("\t")
            if not name.startswith("refs/tags/"):
                continue
            tag = name[len("refs/tags/"):]
            if tag.endswith("^{}"):
                peeled[tag[:-3]] = sha
            else:
                tags[tag] = sha
        stable = [(v, t) for t, v in ((t, _semver(t)) for t in tags) if v is not None]
        if not stable:
            raise RuntimeError(f"{repo}: no stable SemVer tags found")
        _, tag = max(stable)
        return tag, peeled.get(tag, tags[tag])

    if ref.startswith("tag:"):
        tag = ref[4:]
        out = _git_retry(["ls-remote", url, f"refs/tags/{tag}", f"refs/tags/{tag}^{{}}"])
        found: dict[str, str] = {}
        for line in out.splitlines():
            sha, _, name = line.partition("\t")
            found[name] = sha
        commit = found.get(f"refs/tags/{tag}^{{}}") or found.get(f"refs/tags/{tag}")
        if not commit:
            raise RuntimeError(f"{repo}: tag {tag} not found")
        return tag, commit

    if ref.startswith("branch:"):
        branch = ref[7:]
        out = _git_retry(["ls-remote", url, f"refs/heads/{branch}"])
        for line in out.splitlines():
            sha, _, name = line.partition("\t")
            if name == f"refs/heads/{branch}":
                return branch, sha
        raise RuntimeError(f"{repo}: branch {branch} not found")

    if ref.startswith("commit:"):
        commit = ref[7:]
        if not re.fullmatch(r"[0-9a-f]{40}", commit):
            raise RuntimeError(f"{repo}: commit ref must be a full sha: {commit}")
        return commit, commit

    raise RuntimeError(f"{repo}: unsupported ref {ref!r}")


# ---------------------------------------------------------------------------
# fetching (cached)
# ---------------------------------------------------------------------------

def fetch_raw(repo: str, commit: str, path: str, cache_dir: Path, offline: bool = False) -> bytes:
    cache = cache_dir / repo.replace("/", "__") / commit / path
    if cache.is_file():
        return cache.read_bytes()
    if offline:
        raise RuntimeError(f"offline and not cached: {repo}@{commit[:12]}:{path}")
    url = f"{RAW_BASE}/{repo}/{commit}/{urllib.parse.quote(path)}"
    last = ""
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "hsn-docs-sync/1.0"})
            with urllib.request.urlopen(req, timeout=40) as resp:
                data = resp.read()
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_bytes(data)
            return data
        except Exception as exc:  # noqa: BLE001 - network error
            last = str(exc)
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"failed to fetch {url}: {last}")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# manifest helpers
# ---------------------------------------------------------------------------

def load_manifest(root: Path) -> dict:
    path = root / MANIFEST_NAME
    with path.open(encoding="utf-8") as fh:
        manifest = json.load(fh)
    if manifest.get("manifest_version") != 1:
        raise RuntimeError(f"{path}: unsupported manifest_version")
    return manifest


def build_maps(manifest: dict):
    """Return (doc_map, asset_map, source_by_id); keys are (source_id, src_path)."""
    doc_map: dict[tuple[str, str], dict] = {}
    asset_map: dict[tuple[str, str], dict] = {}
    source_by_id: dict[str, dict] = {}
    for source in manifest["sources"]:
        sid = source["id"]
        source_by_id[sid] = source
        for spec in source.get("files", []):
            src = spec["src"]
            key = (sid, src)
            dest = spec["dest"]
            if spec.get("mode") == "asset" or dest.startswith("public/"):
                if dest in asset_map.values() or key in asset_map:
                    raise RuntimeError(f"duplicate asset mapping: {key} -> {dest}")
                asset_map[key] = spec
            else:
                if key in doc_map:
                    raise RuntimeError(f"duplicate doc mapping: {key}")
                doc_map[key] = spec
    return doc_map, asset_map, source_by_id


def route_for_dest(dest: str) -> str:
    """Map a markdown destination path to a VitePress route."""
    if dest.endswith("index.md"):
        return "/" + dest[: -len("index.md")]
    return "/" + dest[: -len(".md")]


def asset_url(dest: str) -> str:
    return "/" + dest[len("public/"):]


# ---------------------------------------------------------------------------
# link rewriting
# ---------------------------------------------------------------------------

FENCE_RE = re.compile(r"(?m)^(```|~~~)[^\n]*\n.*?^\1[ \t]*$", re.S)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
MD_LINK_RE = re.compile(r"(!?\[[^\]]*\]\()([^)\s]+)((?:\s+\"[^\"]*\")?\))")
# Nested badge links: [![alt](image)](target). The inner image is handled by
# MD_LINK_RE; the outer target is matched here.
BADGE_LINK_RE = re.compile(r"(\)\]\()([^)\s]+)((?:\s+\"[^\"]*\")?\))")
HTML_ATTR_RE = re.compile(r"(\b(?:src|href)=\")([^\"]+)(\")")
SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def _rewrite_target(target: str, sid: str, src_path: str, commit: str, repo: str,
                    doc_map: dict, asset_map: dict, is_image: bool) -> str:
    raw = target.strip()
    if raw.startswith("<") and raw.endswith(">"):
        raw = raw[1:-1]
    if not raw or raw.startswith(("#", "/", "//")) or SCHEME_RE.match(raw):
        return target
    path, sep, anchor = raw.partition("#")
    query = ""
    if "?" in path:
        path, _, query = path.partition("?")
        query = "?" + query
    if not path:
        return target

    norm = posixpath.normpath(posixpath.join(posixpath.dirname(src_path), path))
    if norm.startswith("../"):
        norm = norm[3:]

    if (sid, norm) in doc_map:
        new = route_for_dest(doc_map[(sid, norm)]["dest"])
    elif (sid, norm) in asset_map:
        new = asset_url(asset_map[(sid, norm)]["dest"])
    elif (sid, norm.rstrip("/")) in doc_map:
        new = route_for_dest(doc_map[(sid, norm.rstrip("/"))]["dest"])
    elif (sid, norm.rstrip("/")) in asset_map:
        new = asset_url(asset_map[(sid, norm.rstrip("/"))]["dest"])
    else:
        # File that is not mirrored: point at the pinned upstream blob/raw URL.
        if is_image:
            new = f"{RAW_BASE}/{repo}/{commit}/{norm}"
        elif path.endswith("/"):
            new = f"{GITHUB_BASE}/{repo}/tree/{commit}/{norm}"
        else:
            new = f"{GITHUB_BASE}/{repo}/blob/{commit}/{norm}"
    return new + query + (sep + anchor if sep else "")


def rewrite_links(text: str, sid: str, src_path: str, commit: str, repo: str,
                  doc_map: dict, asset_map: dict) -> str:
    # Protect fenced code blocks and inline code spans from link rewriting.
    placeholders: list[str] = []

    def stash(match: re.Match) -> str:
        placeholders.append(match.group(0))
        return f"\x00{len(placeholders) - 1}\x00"

    text = FENCE_RE.sub(stash, text)
    text = INLINE_CODE_RE.sub(stash, text)

    def md_repl(match: re.Match) -> str:
        is_image = match.group(1).startswith("!")
        target = _rewrite_target(match.group(2), sid, src_path, commit, repo,
                                 doc_map, asset_map, is_image)
        return match.group(1) + target + match.group(3)

    def html_repl(match: re.Match) -> str:
        attr = match.group(1)
        target = match.group(2)
        is_image = attr.startswith("src=")
        new = _rewrite_target(target, sid, src_path, commit, repo,
                              doc_map, asset_map, is_image)
        return attr + new + match.group(3)

    text = MD_LINK_RE.sub(md_repl, text)
    text = BADGE_LINK_RE.sub(md_repl, text)
    text = HTML_ATTR_RE.sub(html_repl, text)

    for index, original in enumerate(placeholders):
        text = text.replace(f"\x00{index}\x00", original)
    return text


# ---------------------------------------------------------------------------
# rendering
# ---------------------------------------------------------------------------

FRONTMATTER_RE = re.compile(r"\A---\n.*?\n---\n?", re.S)
H1_RE = re.compile(r"(?m)^#\s+(.+?)\s*$")


def strip_frontmatter(text: str) -> str:
    return FRONTMATTER_RE.sub("", text, count=1).lstrip("\n")


def extract_title(text: str) -> str | None:
    m = H1_RE.search(text)
    return m.group(1).strip() if m else None


def render_doc(spec: dict, source: dict, raw: bytes, commit: str, resolved_ref: str,
               doc_map: dict, asset_map: dict) -> str:
    sid = source["id"]
    repo = source["repo"]
    src_path = spec["src"]
    license_name = spec.get("license") or source.get("license") or "未声明"
    text = raw.decode("utf-8").replace("\r\n", "\n")
    text = strip_frontmatter(text)
    title = extract_title(text) or spec.get("title") or Path(src_path).stem
    body = rewrite_links(text, sid, src_path, commit, repo, doc_map, asset_map)

    fm = [
        "---",
        f"title: {json.dumps(title, ensure_ascii=False)}",
        f"source_repo: {json.dumps(repo)}",
        f"source_ref: {json.dumps(resolved_ref)}",
        f"source_commit: {json.dumps(commit)}",
        f"source_path: {json.dumps(src_path)}",
        f"source_license: {json.dumps(license_name)}",
        "sync_generated: true",
        f"order: {int(spec.get('order', 999))}",
        "---",
    ]
    src_blob = f"{GITHUB_BASE}/{repo}/blob/{commit}/{src_path}"
    banner = (
        "::: info 自动同步页面\n"
        f"来源：[`{repo}`]({GITHUB_BASE}/{repo}) @ `{resolved_ref}` · "
        f"文件 [`{src_path}`]({src_blob}) · 提交 `{commit[:12]}` · 许可：{license_name}。"
        "本页由 `scripts/docs_sync.py` 生成，请勿直接编辑；修改请先改上游文档再重新同步。\n"
        ":::"
    )
    return "\n".join(fm) + "\n\n" + banner + "\n\n" + body.strip() + "\n"


# ---------------------------------------------------------------------------
# commands
# ---------------------------------------------------------------------------

def load_lock(root: Path) -> dict:
    path = root / LOCK_NAME
    if not path.is_file():
        raise RuntimeError(f"missing {LOCK_NAME}; run `python3 scripts/docs_sync.py sync` first")
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def write_lock(root: Path, lock: dict) -> None:
    path = root / LOCK_NAME
    path.write_text(json.dumps(lock, ensure_ascii=False, indent=2, sort_keys=False) + "\n",
                    encoding="utf-8")


def cmd_sync(root: Path, cache_dir: Path, offline: bool) -> int:
    manifest = load_manifest(root)
    doc_map, asset_map, _ = build_maps(manifest)
    old_lock = None
    try:
        old_lock = load_lock(root)
    except RuntimeError:
        pass

    sources_lock: dict[str, dict] = {}
    files_lock: dict[str, dict] = {}
    written: list[str] = []

    for source in manifest["sources"]:
        sid = source["id"]
        repo = source["repo"]
        resolved_ref, commit = resolve_ref(repo, source["ref"])
        sources_lock[sid] = {
            "repo": repo,
            "requested_ref": source["ref"],
            "resolved_ref": resolved_ref,
            "commit": commit,
            "channel": source.get("channel", "stable"),
            "license": source.get("license", "UNKNOWN"),
        }
        for spec in source.get("files", []):
            src = spec["src"]
            dest = spec["dest"]
            raw = fetch_raw(repo, commit, src, cache_dir, offline=offline)
            target = root / dest
            target.parent.mkdir(parents=True, exist_ok=True)
            if spec.get("mode") == "asset" or dest.startswith("public/"):
                data = raw
                target.write_bytes(data)
            else:
                data = render_doc(spec, source, raw, commit, resolved_ref,
                                  doc_map, asset_map).encode("utf-8")
                target.write_bytes(data)
            files_lock[dest] = {
                "source": sid,
                "src": src,
                "mode": "asset" if (spec.get("mode") == "asset" or dest.startswith("public/")) else "doc",
                "sha256": sha256(data),
                "source_sha256": sha256(raw),
                "bytes": len(data),
            }
            written.append(dest)

    # Remove generated files that were in the previous lock but are no longer
    # part of the manifest (never touches hand-written pages).
    removed: list[str] = []
    if old_lock:
        stale = set(old_lock.get("files", {})) - set(files_lock)
        for rel in sorted(stale):
            path = root / rel
            if path.is_file():
                path.unlink()
                removed.append(rel)

    lock = {
        "lock_version": 1,
        "generated_by": "scripts/docs_sync.py",
        "manifest": MANIFEST_NAME,
        "sources": sources_lock,
        "files": files_lock,
    }
    write_lock(root, lock)
    print(f"synced {len(written)} generated file(s) from {len(sources_lock)} source(s)")
    for sid, info in sources_lock.items():
        print(f"  {sid:10s} {info['repo']} @ {info['resolved_ref']} ({info['commit'][:12]})")
    if removed:
        print("removed stale generated files: " + ", ".join(removed))
    return 0


def _expected_content(root: Path, manifest: dict, lock: dict, source: dict,
                      spec: dict, commit: str, resolved_ref: str,
                      doc_map: dict, asset_map: dict, cache_dir: Path,
                      offline: bool) -> bytes:
    raw = fetch_raw(source["repo"], commit, spec["src"], cache_dir, offline=offline)
    if spec.get("mode") == "asset" or spec["dest"].startswith("public/"):
        return raw
    return render_doc(spec, source, raw, commit, resolved_ref,
                      doc_map, asset_map).encode("utf-8")


def _iter_manifest_files(manifest: dict):
    for source in manifest["sources"]:
        for spec in source.get("files", []):
            yield source, spec


def cmd_verify(root: Path, cache_dir: Path, offline: bool) -> int:
    manifest = load_manifest(root)
    lock = load_lock(root)
    doc_map, asset_map, source_by_id = build_maps(manifest)
    errors: list[str] = []

    manifest_dests = {spec["dest"] for _, spec in _iter_manifest_files(manifest)}
    lock_dests = set(lock.get("files", {}))
    for extra in sorted(lock_dests - manifest_dests):
        errors.append(f"lock lists a file that is no longer in the manifest: {extra}")
    for missing in sorted(manifest_dests - lock_dests):
        errors.append(f"manifest file missing from lock: {missing}")

    for source, spec in _iter_manifest_files(manifest):
        sid = source["id"]
        dest = spec["dest"]
        entry = lock.get("files", {}).get(dest)
        if not entry:
            continue
        lsrc = lock.get("sources", {}).get(sid)
        if not lsrc:
            errors.append(f"{dest}: source {sid} missing from lock")
            continue
        if lsrc.get("repo") != source["repo"]:
            errors.append(f"{dest}: source repo changed (lock {lsrc.get('repo')} vs manifest {source['repo']})")
            continue
        if lsrc.get("requested_ref") != source["ref"]:
            errors.append(f"{dest}: manifest ref {source['ref']!r} differs from lock {lsrc.get('requested_ref')!r}; run sync")
            continue
        try:
            expected = _expected_content(root, manifest, lock, source, spec,
                                         lsrc["commit"], lsrc["resolved_ref"],
                                         doc_map, asset_map, cache_dir, offline)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{dest}: cannot regenerate: {exc}")
            continue
        if sha256(expected) != entry.get("sha256"):
            errors.append(f"{dest}: generated content differs from lock (run sync)")
        path = root / dest
        if not path.is_file():
            errors.append(f"{dest}: file missing on disk")
            continue
        if sha256(path.read_bytes()) != entry.get("sha256"):
            errors.append(f"{dest}: file was edited by hand or is stale (hash mismatch)")

    if errors:
        print(f"sync verify FAILED ({len(errors)} issue(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print(f"sync verify passed: {len(manifest_dests)} generated file(s) match pinned sources")
    for sid, info in lock.get("sources", {}).items():
        print(f"  {sid:10s} {info['repo']} @ {info['resolved_ref']} ({info['commit'][:12]})")
    return 0


def cmd_check_upstream(root: Path, cache_dir: Path, offline: bool) -> int:
    manifest = load_manifest(root)
    lock = load_lock(root)
    doc_map, asset_map, _ = build_maps(manifest)
    drift: list[str] = []
    current_sources: dict[str, dict] = {}

    for source in manifest["sources"]:
        sid = source["id"]
        repo = source["repo"]
        resolved_ref, commit = resolve_ref(repo, source["ref"])
        current_sources[sid] = {"resolved_ref": resolved_ref, "commit": commit}
        old = lock.get("sources", {}).get(sid, {})
        if old.get("commit") != commit:
            drift.append(
                f"source {sid}: {old.get('resolved_ref')} ({str(old.get('commit'))[:12]}) -> "
                f"{resolved_ref} ({commit[:12]})"
            )
        for spec in source.get("files", []):
            dest = spec["dest"]
            entry = lock.get("files", {}).get(dest)
            try:
                expected = _expected_content(root, manifest, lock, source, spec,
                                             commit, resolved_ref, doc_map,
                                             asset_map, cache_dir, offline)
            except Exception as exc:  # noqa: BLE001
                drift.append(f"{dest}: cannot fetch/regenerate upstream content: {exc}")
                continue
            if not entry or sha256(expected) != entry.get("sha256"):
                drift.append(f"{dest}: content differs at upstream {resolved_ref} ({commit[:12]})")
            elif not (root / dest).is_file():
                drift.append(f"{dest}: missing on disk")

    if drift:
        print(f"upstream drift detected ({len(drift)} item(s)):", file=sys.stderr)
        for item in drift:
            print(f"  - {item}", file=sys.stderr)
        print("run `python3 scripts/docs_sync.py sync` and open a docs-sync PR", file=sys.stderr)
        return 1
    print("no upstream drift: generated docs match the current refs")
    for sid, info in current_sources.items():
        print(f"  {sid:10s} {info['resolved_ref']} ({info['commit'][:12]})")
    return 0


def cmd_status(root: Path) -> int:
    lock = load_lock(root)
    print(f"lock: {len(lock.get('files', {}))} generated file(s)")
    for sid, info in lock.get("sources", {}).items():
        print(f"  {sid:10s} {info['repo']} @ {info['resolved_ref']} ({info['commit'][:12]}) "
              f"[{info.get('channel')}, {info.get('license')}]")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["sync", "verify", "check-upstream", "status"])
    parser.add_argument("--root", default=".", help="HSN-Docs checkout root (default: cwd)")
    parser.add_argument("--cache-dir", default=None, help=f"raw download cache (default: <root>/{DEFAULT_CACHE})")
    parser.add_argument("--offline", action="store_true", help="use cached raw files only")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    cache_dir = Path(args.cache_dir).resolve() if args.cache_dir else root / DEFAULT_CACHE

    if args.command == "sync":
        return cmd_sync(root, cache_dir, args.offline)
    if args.command == "verify":
        return cmd_verify(root, cache_dir, args.offline)
    if args.command == "check-upstream":
        return cmd_check_upstream(root, cache_dir, args.offline)
    return cmd_status(root)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(2)
