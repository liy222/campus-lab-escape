"""Inventory every blob of a Git tree without executing any file in it.

Audit current code and document references independently of historical evidence.
An invalid archived negative fixture is reported, never silently 'repaired'.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter, defaultdict
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
ARCHIVED = ("evidence/", "release/archives/", "experiments/runs/", "docs/history/", "output/")
CURRENT_DOCS = {
    "README.md", "PLAN.md", "STATUS.md", "REPRODUCE.md", "docs/TEACHER-REVIEW.md", "docs/ARCHITECTURE-CURRENT.md",
    "docs/v5-comprehensive-review.md", "docs/v5-difficulty-calibration-protocol.md", "docs/review/course-check.md",
    "evaluation/v5/README.md", "release/V5.md", "docs/v5-review-acceptance.md",
    "docs/v5-sharing-recovery.md", "docs/V5-TAKEOVER-CHECK.md", "docs/review/peer-record.md",
    "evidence/project/README.md", "evidence/project/stages/v5-comprehensive-review-20261216/README.md",
}
SECRETS = re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|(?<![\w-])(?:gh[pousr]_[a-zA-Z0-9]{36,}|sk-[a-zA-Z0-9]{32,})(?![\w-])")
LINK = re.compile(r"!?\[[^\]\n]*\]\((<?[^()\n]+>?)\)")
PUBLIC_ASSET = re.compile(r"""(?<![\w-])(/art-(?:themes|handpainted)/[a-zA-Z0-9_./-]+\.(?:png|jpg|webp|svg))""")
PINNED = "evaluation/v5/registration.json"


class Gallery(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        for key in ("href", "src"):
            if attrs.get(key):
                self.targets.append(attrs[key])


def headings(text):
    """Cover repository ATX headings and explicit ids, including duplicate slugs."""
    anchors = set(re.findall(r'<a\s+(?:id|name)="([^"]+)"', text))
    for title in re.findall(r"^#{1,6}\s+(.+?)\s*$", text, flags=re.MULTILINE):
        slug = re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
        label = slug
        index = 0
        while label in anchors:
            index += 1
            label = f"{slug}-{index}"
        anchors.add(label)
    return anchors


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)


def inventory(revision: str) -> dict:
    tree = git("rev-parse", "--verify", "--end-of-options", revision + "^{tree}").decode().strip()
    entries = {}
    for row in git("ls-tree", "-rz", tree).split(b"\0"):
        if row:
            meta, raw_path = row.split(b"\t", 1)
            mode, kind, digest = meta.decode().split()
            if kind != "blob" or mode == "120000":
                raise ValueError("Unexpected non-regular tree member")
            entries[raw_path.decode()] = digest
    paths = set(entries)
    folders = {str(parent) for name in paths for parent in PurePosixPath(name).parents}
    scope = Counter()
    sizes = Counter()
    duplicates = Counter(entries.values())
    units = {}
    checks = Counter()
    issue = defaultdict(list)
    digests = {}
    pins = {}
    fragments = []
    anchors = {}
    line_counts = {}
    source = hashlib.sha256()
    with subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as pipe:
        for name, oid in entries.items():
            pipe.stdin.write(oid.encode() + b"\n")
            pipe.stdin.flush()
            header = pipe.stdout.readline().split()
            if len(header) != 3 or header[:2] != [oid.encode(), b"blob"]:
                raise ValueError(f"Unreadable blob: {name}")
            size = int(header[2])
            data = pipe.stdout.read(size)
            if len(data) != size or pipe.stdout.read(1) != b"\n":
                raise ValueError("Incomplete git stream")
            digest = hashlib.sha256(data).hexdigest()
            digests[name] = digest
            source.update(f"{name}\0{digest}\n".encode())
            units[oid] = size
            group = name.split("/")[0] if "/" in name else "(root)"
            scope[group] += 1
            sizes[group] += size
            archived = name.startswith(ARCHIVED)
            if name == PINNED:
                pins = json.loads(data)["sources"]
            path = PurePosixPath(name)
            if path.suffix in {".db", ".sqlite", ".sqlite3", ".key", ".pem"} or path.name == ".env":
                issue["sensitive_filenames"].append(name)
            if b"\0" in data[:1024]:
                checks["binary_blobs"] += 1
                continue
            checks["text_blobs"] += 1
            if SECRETS.search(data):
                issue["credential_like_text_review"].append(name)
            ext = path.suffix.lower()
            if ext == ".txt":
                line_counts[name] = len(data.splitlines())
                continue
            if ext not in (".md", ".json", ".jsonl", ".py", ".ts", ".tsx", ".css", ".html"):
                continue
            try:
                text = data.decode("utf-8-sig")
                if ext == ".py":
                    checks["python"] += 1
                    ast.parse(text, filename=name)
                elif ext == ".json":
                    checks["json"] += 1
                    json.loads(text)
                elif ext == ".jsonl":
                    checks["jsonl"] += 1
                    for line in text.splitlines():
                        if line.strip():
                            json.loads(line)
            except (ValueError, SyntaxError, UnicodeError):
                issue["archived_parse" if archived else "source_parse"].append(name)
                continue
            line_counts[name] = len(text.splitlines())
            if ext == ".md" or name in ("美术图集.html", "frontend/public/art-themes/campus-theme-library.html",
                                         "docs/review/playtest.html"):
                if ext == ".md":
                    anchors[name] = headings(text)
                    targets = LINK.findall(text)
                else:
                    gallery = Gallery()
                    gallery.feed(text)
                    anchors[name] = gallery.ids
                    targets = gallery.targets
                for target in targets:
                    link, _, fragment = unquote(target.strip("<>")).partition("#")
                    if re.match(r"^\w+:", link):
                        continue
                    dst = posixpath.normpath(posixpath.join(str(path.parent), link)) if link else name
                    key = "current" if name in CURRENT_DOCS or ext == ".html" else "archived" if archived else "other"
                    checks[f"{key}_doc_links"] += 1
                    if dst not in paths and dst not in folders:
                        issue[f"{key}_missing"].append([name, dst])
                    elif fragment and key == "current":
                        fragments.append((name, dst, fragment))
            if name.startswith("frontend/src/"):
                for asset in PUBLIC_ASSET.findall(text):
                    checks["asset_references"] += 1
                    if "frontend/public" + asset not in paths:
                        issue["missing_assets"].append([name, asset])
        pipe.stdin.close()
        if pipe.wait():
            raise RuntimeError("git cat-file failed")
    for origin, dst, fragment in fragments:
        checks["current_fragments"] += 1
        match = re.fullmatch(r"L(\d+)(?:-L(\d+))?", fragment)
        if match:
            valid = 1 <= int(match[1]) <= int(match[2] or match[1]) <= line_counts.get(dst, 0)
        else:
            valid = fragment in anchors.get(dst, set())
        if not valid:
            issue["current_fragment_missing"].append([origin, dst + "#" + fragment])
    drift = sum(digests.get(key) != value for key, value in pins.items())
    return {
        "tree": tree, "blob_manifest_sha256": source.hexdigest(),
        "files": len(entries), "bytes": sum(sizes.values()),
        "identical_copy_bytes": sum((n - 1) * units[oid] for oid, n in duplicates.items()),
        "groups": {k: {"files": scope[k], "bytes": sizes[k]} for k in sorted(scope)},
        "checked": dict(checks),
        "historical_v5_registration": {"sources": len(pins), "changed_or_missing": drift,
                                        "scope": "2026-11-02 only"},
        "observations": {k: {"count": len(v), "examples": v[:12]} for k, v in issue.items()},
        "scope": "All tracked regular files. Static checks do not prove execution or exhaustive security.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", default="HEAD")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = inventory(args.revision)
    text = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
    else:
        print(text, end="")
    return int(bool({"current_missing", "current_fragment_missing", "other_missing", "source_parse",
                     "missing_assets", "sensitive_filenames", "credential_like_text_review"}
                    & report["observations"].keys()))


if __name__ == "__main__":
    raise SystemExit(main())
