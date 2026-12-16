"""Read-only maintenance check for current guides and the 11 archived originals.

Runs against a Git commit or a staged tree. No product code or historical
instructions are executed. Content warnings are for maintainers, not grading.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = "docs/history/document-roles-20261216"
GUIDES = {
    "AGENTS.md", "README.md", "PLAN.md", "STATUS.md", "DECISIONS.md",
    "REPRODUCE.md", "release/README.md", "release/V5.md",
    "docs/DOCUMENT-MAP.md", "docs/TEACHER-REVIEW.md", "docs/ARCHITECTURE-CURRENT.md",
    "docs/V5-TAKEOVER-CHECK.md", "docs/v5-sharing-recovery.md", "experiments/v5/README.md",
    "docs/review/course-check.md", "docs/review/peer-record.md", "docs/v5-review-identifiers.md",
    "docs/v5-difficulty-calibration-protocol.md", "docs/v5-comprehensive-review.md",
    "docs/v5-sharing-ranking-adr.md", "docs/v5-sharing-leaderboard-plan.md", "docs/peer-sharing-check.md",
}
OLD_LOG = re.compile(
    r"(?i)\b(?:source stop|QA GO|actual new spawns|handoff, 20\d\d|Main accepts|"
    r"paid[ =]0|exit[ =]0|[0-9a-f]{7,40} pushed)\b|"
    r"^(?:#{1,6}\s*|\s*[-*]\s*)?20\d\d-\d{2}-\d{2}.{0,60}(?:交付|完成|归档|核验|推送)"
)
ABSOLUTE = re.compile(r"(?i)(?:[a-z]:[\\/](?:users[\\/]|深度能力)|/(?:home|Users)/[^/]+/)")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def review_text(name, text):
    for line, content in enumerate(text.splitlines(), 1):
        if ABSOLUTE.search(content):
            yield f"{name}:{line} local developer path"
        if name == "PLAN.md" and re.match(r"^\|.*\|\s*实际(?:状态|结果)\s*\|", content):
            yield f"{name}:{line} execution table belongs in the status page"
        if name in {"AGENTS.md", "PLAN.md", "DECISIONS.md"} and OLD_LOG.search(content):
            yield f"{name}:{line} possible execution log"
        if name == "AGENTS.md" and re.match(r"^#{1,6}.*20\d\d-\d\d-\d\d", content):
            yield f"{name}:{line} dated task in standing instructions"


def inspect(revision):
    tree = git("rev-parse", "--verify", "--end-of-options", revision + "^{tree}").decode().strip()
    files = {
        path.decode(): meta.split()[2].decode()
        for row in git("ls-tree", "-rz", tree).split(b"\0") if row
        for meta, path in [row.split(b"\t", 1)]
    }

    def read(path):
        return git("cat-file", "blob", files[path])

    manifest = json.loads(read(f"{ARCHIVE}/manifest.json"))
    base = manifest["source_commit"]
    # A shallow clone still has each archived blob and its expected digest.
    local = subprocess.run(["git", "cat-file", "-e", base + "^{commit}"], cwd=ROOT,
                           stderr=subprocess.DEVNULL).returncode == 0
    issues, notes = [], []
    originals = set()
    for entry in manifest["files"]:
        source = entry["source"]
        saved = ARCHIVE + "/" + entry["archive"]
        if source in originals or not saved.endswith(".original.txt") or saved not in files:
            issues.append(f"Missing or duplicate archive entry for {source}")
            continue
        originals.add(source)
        raw = read(saved)
        if (len(raw) != entry["bytes"] or hashlib.sha256(raw).hexdigest() != entry["sha256"]
                or files[saved] != entry["git_blob"]):
            issues.append(f"Archived bytes differ for {source}")
        if local and git("rev-parse", "--verify", base + ":" + source).decode().strip() != files[saved]:
            issues.append(f"Git original differs for {source}")
    if len(originals) != 11:
        issues.append("The dated archive should include all 11 original documents")
    for name in sorted(GUIDES):
        if name not in files:
            issues.append(f"Missing guide: {name}")
        else:
            notes.extend(review_text(name, read(name).decode("utf-8-sig")))
    for name in files:
        if name.endswith("/AGENTS.md") and not name.startswith(("evidence/qa/", "release/archives/")):
            notes.append(f"Check nested instruction scope: {name}")
    return {
        "tree": tree, "tracked_markdown": sum(p.endswith(".md") for p in files),
        "guides_checked": len(GUIDES), "archived_documents": len(originals),
        "source_commit": base, "original_commit_available": local,
        "errors": issues, "review_notes": notes,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", default="HEAD")
    result = inspect(parser.parse_args().revision)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    raise SystemExit(1 if result["errors"] else 0)
