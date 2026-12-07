"""Thin wrapper for S3W evidence bundle collection."""
from pathlib import Path
import sys

from scientific_core.evidence import collect


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    try:
        archive = collect(root)
    except RuntimeError as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 1
    print(archive)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
