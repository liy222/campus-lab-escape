"""Exporter-only checks. Only a synthetic temporary repository is used."""
from io import BytesIO
import subprocess
import zipfile

import pytest

from scripts import package_review as exporter


@pytest.fixture()
def sample(tmp_path, monkeypatch):
    root = tmp_path / "fixture"
    root.mkdir()
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "unused-config"))
    monkeypatch.setenv("GIT_CONFIG_COUNT", "0")
    monkeypatch.setattr(exporter, "ROOT", root)
    monkeypatch.setattr(exporter, "PATHS", ("tests/v5", "docs"))
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root).strip()
    git("init", "-q", "--template=")
    git("config", "core.autocrlf", "true")
    files = {
        "tests/v5/run_current_evidence.py": b"print(1)\n",
        "docs/原始记录.txt": b"original\r\n",
        "docs/lines.txt": b"same\n",
    }
    (root / ".gitattributes").write_bytes("docs/* -text\n".encode())
    for name, data in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(data)
    git("add", "--", ".gitattributes", "docs", "tests")
    return git, git("write-tree").decode(), files


def test_export_preserves_git_bytes_and_configuration(sample, tmp_path):
    git, tree, files = sample
    dest = tmp_path / "review.zip"
    info = exporter.package(tree, dest)
    assert info["git_blobs_verified"] == len(files)
    with zipfile.ZipFile(dest) as z:
        for name, raw in files.items():
            assert z.read(name) == raw
    assert git("config", "--get", "core.autocrlf") == b"true"
    previous = dest.read_bytes()
    with pytest.raises(FileExistsError):
        exporter.package(tree, dest)
    assert dest.read_bytes() == previous


def test_rejects_valid_zip_with_translated_blob_before_writing(sample, tmp_path, monkeypatch):
    _, tree, files = sample
    data = BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        for name, raw in files.items():
            z.writestr(name, b"same\r\n" if name == "docs/lines.txt" else raw)
    original = subprocess.check_output
    def substitute_archive(command, **kwargs):
        return data.getvalue() if "archive" in command else original(command, **kwargs)
    monkeypatch.setattr(subprocess, "check_output", substitute_archive)
    dest = tmp_path / "different.zip"
    with pytest.raises(ValueError, match="differs from Git blob: docs/lines.txt"):
        exporter.package(tree, dest)
    assert not dest.exists()
