"""Collect a secret-scanned evidence bundle for local or live benchmark runs."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path


SECRET_RE = re.compile(r"sk-[A-Za-z0-9_-]{20,}|Bearer\s+[^\s]+|AIza[A-Za-z0-9_-]{20,}")
RESULT_DIRS = (
    "results/smoke/live", "results/live", "results/heldout-live/live",
    "results/colab", "results/offline", "results/heldout/offline",
)
FILES = ("protocol.json", "raw.jsonl", "summary.json", "summary.csv",
         "per_prompt.csv", "report.md", "transcripts.jsonl")


def collect(root: str | Path, outdir: str | Path | None = None, include_doctor: bool = True) -> Path:
    root = Path(root)
    evidence = Path(outdir) if outdir is not None else root / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    staged = evidence / ".staging"
    if staged.exists():
        raise RuntimeError("evidence staging directory already exists")
    staged.mkdir()
    try:
        env = os.environ
        secret_value = env.get("S3W_LLM_API_KEY", "")
        secret = bool(secret_value and len(secret_value) >= 12)
        env_lines = [
            f"OS: {platform.platform()}",
            f"Python: {platform.python_version()}",
            f"Node: {shutil.which('node') or 'not found'}",
            f"UTC: {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        ]
        try:
            commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                                    capture_output=True, text=True, timeout=5, check=True).stdout.strip()
        except Exception:
            commit = "n/a"
        env_lines.append(f"Commit: {commit}")
        (staged / "environment.txt").write_text("\n".join(env_lines) + "\n", encoding="utf-8")

        if include_doctor:
            doctor = subprocess.run(["node", "scripts/doctor.js"], cwd=root,
                                    capture_output=True, text=True, timeout=30)
            (staged / "doctor.txt").write_text(doctor.stdout + doctor.stderr, encoding="utf-8")

        for rel in RESULT_DIRS:
            src = root / rel
            if not src.is_dir():
                continue
            dst = staged / ("plumbing" if "mock" in rel.lower() else rel)
            dst.mkdir(parents=True, exist_ok=True)
            for name in FILES:
                src_file = src / name
                if src_file.is_file():
                    dst.joinpath(name).write_bytes(src_file.read_bytes())

        for path in staged.rglob("*"):
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            if SECRET_RE.search(text) or (secret and secret_value in text):
                raise RuntimeError(f"secret heuristic matched: {path.relative_to(staged)}")

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        archive = evidence / f"s3w-evidence-{timestamp}.zip"
        (staged / "README.txt").write_text(
            "S3W evidence bundle\n\n"
            "Mock-provider runs are classified as plumbing-only in zip paths.\n"
            "This bundle contains real files found under results/ and environment metadata.\n",
            encoding="utf-8",
        )
        checksum_lines = []
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
            for path in sorted(staged.rglob("*")):
                if path.is_file():
                    arc = path.relative_to(staged).as_posix()
                    zf.write(path, arc)
                    digest = hashlib.sha256(path.read_bytes()).hexdigest()
                    checksum_lines.append(f"{digest}  {arc}")
            zf.writestr("SHA256SUMS", "\n".join(checksum_lines) + "\n")
        for path in sorted(staged.rglob("*"), reverse=True):
            if path.is_file():
                path.unlink()
            elif path.is_dir():
                path.rmdir()
        staged.rmdir()
        return archive
    except Exception:
        if staged.exists():
            for path in sorted(staged.rglob("*"), reverse=True):
                if path.is_file():
                    path.unlink()
                elif path.is_dir():
                    path.rmdir()
            staged.rmdir()
        raise
