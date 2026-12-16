"""Export a small review ZIP from a fixed Git revision, excluding runtime data and past runs."""
from __future__ import annotations

import argparse
import hashlib
import json
from io import BytesIO
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PATHS = (
    "REPRODUCE.md", "docs/review/playtest.html", "docs/review/peer-record.md",
    "backend", "contracts", "scripts", "tests/__init__.py", "tests/api", "tests/v5",
    "experiments/__init__.py", "experiments/v5",
    "frontend/index.html", "frontend/package.json", "frontend/package-lock.json", "frontend/public",
    "frontend/src", "frontend/tests", "frontend/tsconfig.json", "frontend/vite.config.ts",
    ":(glob)evaluation/*.py", "evaluation/schemas", "evaluation/v5", "evaluation/trusted/root-config.json",
    "启动新版.cmd", "美术图集.html",
    ":(exclude)tests/v5/fixtures/review-fixtures.md",
    ":(exclude)evaluation/v5/README.md", ":(exclude)experiments/v5/README.md",
)
# Git archive uses Git pathspecs. Only allow the files needed by the offline flow.
EXTENSIONS = {".py", ".in", ".txt", ".html", ".json", ".mjs", ".cjs", ".ts", ".tsx", ".css",
              ".webp", ".jpg", ".md", ".cmd", ".svg"}


def _verify_blobs(bundle: zipfile.ZipFile, revision: str, files: list[str]) -> None:
    """Check the actual archived bytes, including CRLF originals pinned for review."""
    tree = subprocess.check_output(["git", "ls-tree", "-rz", revision], cwd=ROOT)
    objects = {}
    for row in tree.split(b"\0"):
        if row:
            meta, path = row.split(b"\t", 1)
            objects[path] = meta.split()[-1].decode("ascii")
    algorithm = "sha256" if len(revision) == 64 else "sha1"
    if len(set(files)) != len(files):
        raise ValueError("Repeated filename in archive")
    for name in files:
        content = bundle.read(name)
        digest = hashlib.new(algorithm, f"blob {len(content)}\0".encode("ascii"), usedforsecurity=False)
        digest.update(content)
        if digest.hexdigest() != objects.get(name.encode("utf-8")):
            raise ValueError(f"Archive differs from Git blob: {name}")


def package(revision: str, dest: Path) -> dict:
    obj = subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", revision + "^{}"], cwd=ROOT, text=True
    ).strip()
    kind = subprocess.check_output(["git", "cat-file", "-t", obj], cwd=ROOT, text=True).strip()
    if kind not in {"commit", "tree"}:
        raise ValueError("Expected commit or staged tree")
    # Windows can translate LF to CRLF even in a ZIP. Keep workstation settings
    # intact and verify every member before opening the output file.
    data = subprocess.check_output(
        ["git", "-c", "core.autocrlf=false", "-c", "core.eol=lf",
         "archive", "--format=zip", obj, "--", *PATHS], cwd=ROOT
    )
    with zipfile.ZipFile(BytesIO(data)) as bundle:
        files = [p for p in bundle.namelist() if not p.endswith("/")]
        for name in files:
            p = Path(name)
            if (p.suffix.lower() not in EXTENSIONS or p.is_absolute() or ".." in p.parts
                    or set(p.parts) & {"node_modules", ".git", "data", ".env", "evidence", "runs", "__pycache__"}
                    or (bundle.getinfo(name).external_attr >> 16) & 0o170000 == 0o120000):
                raise ValueError(f"Unexpected package member: {name}")
        if "tests/v5/run_current_evidence.py" not in files:
            raise ValueError("Unreadable or incomplete archive")
        if kind == "commit" and bundle.comment.decode() != obj:
            raise ValueError("Missing Git revision")
        _verify_blobs(bundle, obj, files)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as stream:
        stream.write(data)
    return {"git_object": obj, "type": kind, "files": len(files), "git_blobs_verified": len(files), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", default="HEAD")
    parser.add_argument("--output", type=Path, required=True, help="new .zip path")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".zip":
        parser.error("choose a new .zip file")
    print(json.dumps(package(args.revision, args.output), indent=2))


if __name__ == "__main__":
    main()
