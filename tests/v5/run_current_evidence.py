"""Run fixed V5 offline checks once, using temporary SQLite and redacted observations."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import time
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evaluation.common import json_bytes, sha256, strict_json
from evaluation.current import ARTIFACTS, VERSION, assess, command, source_map

DEFAULT = ROOT / "output" / "offline-review"
TEST_LINE = re.compile(r"^(tests/[^\r\n]+?::.+?)\s+(PASSED|FAILED|SKIPPED|ERROR|XFAIL|XPASS)\s*(?:\[.*\])?$")


def utc():
    return datetime.now(timezone.utc).isoformat()


def project_log(output, cmd, code):
    """Only publish node names and actual statuses, never payloads or tracebacks."""
    lines = [" ".join(cmd)]
    for line in output.splitlines():
        match = TEST_LINE.fullmatch(line.strip())
        if match:
            name, result = match.groups()
            # Keep named finite checks locatable. Unrelated parameter payloads are private.
            if not name.startswith(("tests/v5/test_evaluation.py::test_independent_k1_k6_four_states_no_false_pass[",
                                    "tests/v5/test_integration.py::test_bad_definition_or_archive_does_not_overwrite[")):
                name = re.sub(r"\[.*", "[parameter]", name)
            lines.append(name + " " + result)
        elif re.match(r"^=+ [0-9]+ .* in [0-9.]+s", line):
            lines.append(line.strip(" ="))
        elif re.fullmatch(r"[0-9.]+s (call|setup|teardown) tests/[\w/]+\.py::[\w:]+(?:\[.*\])?", line):
            lines.append("duration " + re.sub(r"\[.*", "[parameter]", line))
    lines.append(f"exit={code}")
    return ("\n".join(lines) + "\n").encode()


def publish_artifacts(scratch, dest):
    for name in ARTIFACTS[1:]:
        path = scratch / name
        if name == "sharing-results.json":
            source = scratch / "observations.jsonl"
            if source.is_file():
                items = [strict_json(line) for line in source.read_bytes().splitlines() if line]
                (dest / name).write_bytes(json_bytes(items))
            continue
        if name == "calibration-cases.json":
            items = sorted(scratch.glob("k-case-*.json"))
            if items:
                (dest / name).write_bytes(json_bytes([strict_json(p.read_bytes()) for p in items]))
            continue
        if path.is_file():
            raw = strict_json(path.read_bytes())
            for key in ("session_id", "save_id", "hash_method"):
                raw.pop(key, None)
            # Preserve equality and distinctness without disclosing runtime identifiers.
            for key in ("owner_id", "intruder_id"):
                if isinstance(raw.get(key), str) and raw[key]:
                    raw[key] = sha256(raw[key].encode())
            for row in raw.get("restores", ()):
                if isinstance(row.get("moment_id"), str) and row["moment_id"]:
                    row["moment_id"] = sha256(row["moment_id"].encode())
            (dest / name).write_bytes(json_bytes(raw))


def execute(dest: Path, full: bool):
    before = source_map()
    cmd = command(full)
    dest.mkdir(parents=True, exist_ok=False)
    start, started = time.perf_counter(), utc()
    with tempfile.TemporaryDirectory(prefix="campus-review-") as directory:
        scratch = Path(directory)
        # Even the classic mock path may initialize a budget DB during provider
        # construction. No .env, player DB, local evidence, or credentials travel.
        project = scratch / "src"
        for name in before:
            target = project / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / name).read_bytes())
        if source_map(project) != before:
            raise ValueError("SOURCE_CHANGED_DURING_COPY")
        env = {k: v for k, v in os.environ.items() if not (
            k.endswith("_QA_OUTPUT") or k.startswith(("PYTEST_", "AI_", "DEEPSEEK_", "MODEL_", "OPENAI_", "CAMPUS_"))
            or k in {"PYTHONPATH", "EVALUATION_MODEL_API_KEY", "PEER_CHALLENGE_FIXTURES_DIR"})}
        env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", AI_PROVIDER="mock",
                   SQLITE_PATH=str(scratch / "game-v5.sqlite"), GAMEPLAY_VERSION="v5",
                   V5_QA_OUTPUT=str(scratch), SHARING_QA_OUTPUT=str(scratch), PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
        try:
            result = subprocess.run([sys.executable, *cmd[1:]], env=env, cwd=project,
                                    timeout=900 if full else 300,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        except subprocess.TimeoutExpired as timeout:
            result = subprocess.CompletedProcess(cmd, 124, timeout.stdout or b"")
        output = result.stdout.decode("utf-8", errors="replace")
        (dest / "pytest.txt").write_bytes(project_log(output, cmd, result.returncode))
        publish_artifacts(scratch, dest)
        verified = source_map(project) == before
    after = source_map()
    run = {"contract": VERSION, "mode": "full" if full else "focused",
           "operator": "automated-local", "started": started, "ended": utc(),
           "python": platform.python_version(), "platform": platform.system(),
           "provider": "mock", "elapsed_seconds": round(time.perf_counter() - start, 3),
           "command": cmd, "exit_code": result.returncode,
           "workspace": "temporary-source-copy", "source_copy_verified": verified,
           "source_normalization": "Text CRLF to LF, binary artwork unchanged", "sources": before,
           "after_sha256": sha256(json_bytes(after)),
           "artifacts": {name: sha256((dest / name).read_bytes()) for name in ARTIFACTS
                         if (dest / name).is_file()}}
    raw = json_bytes(run)
    (dest / "run.json").write_bytes(raw)
    print(f"{dest}\nregistry sha256 {sha256(raw)}")
    if result.returncode:
        print("Tests failed. Re-run the failed node(s) in a private console for a traceback.")
    print("\n".join((dest / "pytest.txt").read_text(encoding="utf-8").splitlines()[-2:]))
    if not verified or before != after or len(run["artifacts"]) != len(ARTIFACTS):
        print("Source changed or required observations are missing.")
        return result.returncode or 2
    # Bind immediately to the bytes retained by the executing process. Archived
    # runs need an expected digest obtained separately from the evaluated files.
    assessment = assess(dest, sha256(raw))
    (dest / "assessment.json").write_bytes(json_bytes(assessment))
    print("Offline checks:", assessment["status"])
    return result.returncode or {"PASS": 0, "FAIL": 1, "INSUFFICIENT_EVIDENCE": 2}[assessment["status"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", help="execute exactly one isolated run")
    parser.add_argument("--full", action="store_true", help="include all API and V5 pytest modules")
    parser.add_argument("--output", type=Path, help="new directory, never overwrite an earlier run")
    args = parser.parse_args()
    if not args.execute:
        print("Preview only. Add --execute to run.\n" + " ".join(command(args.full)))
        return 0
    try:
        return execute((args.output or DEFAULT / uuid4().hex).resolve(), args.full)
    except FileExistsError:
        print("Output already exists. Choose a new output directory.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
