"""Generate the evidence reference page from committed result protocols."""
import json
from pathlib import Path


def build(root: Path) -> str:
    rows = []
    plumbing = []
    for protocol in sorted((root / "results").rglob("protocol.json")):
        try:
            data = json.loads(protocol.read_text(encoding="utf-8"))
        except Exception:
            continue
        summary = protocol.parent / "summary.json"
        agg = {}
        if summary.is_file():
            try:
                agg = json.loads(summary.read_text(encoding="utf-8")).get("aggregate", {})
            except Exception:
                pass
        provider = str(data.get("provider", "unknown"))
        suite = data.get("suite", {})
        row = "| " + " | ".join((
            provider,
            str(data.get("parser", "n/a")),
            str(suite.get("name", "n/a")),
            str(suite.get("n_prompts", "n/a")),
            str(data.get("repeats", "n/a")),
            str(data.get("generated_at", "n/a")),
            str(data.get("retry_policy", "n/a")),
        )) + " |"
        (plumbing if "mock" in provider.lower() else rows).append(row)

    lines = ["# Evaluation evidence", "",
             "Generated from committed `protocol.json` and `summary.json` files under `results/`."]
    if not rows:
        lines += ["", "**No live-provider results have been recorded.**"]
    else:
        lines += ["", "| Provider | Model/parser | Suite | Prompts | Repeats | Date | Retry policy |",
                  "|---|---|---|---:|---:|---|---|", *rows]
    if plumbing:
        lines += ["", "## Plumbing only", "",
                  "| Provider | Model/parser | Suite | Prompts | Repeats | Date | Retry policy |",
                  "|---|---|---|---:|---:|---|---|", *plumbing]
    return "\n".join(lines) + "\n"


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    target = root / "docs" / "reference" / "evidence.md"
    target.write_text(build(root), encoding="utf-8")
    print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
