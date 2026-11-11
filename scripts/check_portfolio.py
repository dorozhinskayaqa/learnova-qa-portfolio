"""Check concrete trace links, inventory, pinned actions and accidental private references."""
import json
import re
from pathlib import Path

from test_inventory import ROOT, collect, inventory


def main():
    ids = collect()
    committed = json.loads((ROOT / "docs/test-inventory.json").read_text())
    if inventory(ids) != committed:
        raise SystemExit("Inventory changed: run python scripts/test_inventory.py and review documentation.")
    for row in json.loads((ROOT / "docs/traceability.json").read_text()):
        for selector in row["tests"]:
            if not any(node == selector or node.startswith(selector + "[") or node.startswith(selector + "::") for node in ids):
                raise SystemExit(f"Broken trace link {row['id']}: {selector}")
    private_reference = re.compile(r"https?://[^\s)]*(?:atlassian\.net|figma\.com/design|docs\.google\.com/spreadsheets)", re.I)
    for folder in ("app", "tests", "load", "docs"):
        for path in (ROOT / folder).rglob("*"):
            if path.suffix in {".py", ".md", ".json", ".html", ".js", ".css"} and private_reference.search(path.read_text()):
                raise SystemExit(f"Review private source reference in {path.relative_to(ROOT)}")
    for path in (ROOT / ".github/workflows").glob("*.yml"):
        for line in path.read_text().splitlines():
            if "uses: actions/" in line and not re.search(r"@[a-f0-9]{40}(?:\s|$)", line):
                raise SystemExit(f"Action is not pinned to a verified commit: {line.strip()}")
    print(f"Checked {len(ids)} collected cases, trace links and source-reference boundaries.")


if __name__ == "__main__":
    main()
