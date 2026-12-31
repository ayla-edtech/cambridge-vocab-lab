"""Count English word forms and report the files in which they appear."""
from __future__ import annotations

import argparse
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

WORD = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)*")


def tokenize(text: str) -> list[str]:
    """Return lowercase word forms; retain apostrophes within words."""
    return [match.group(0).replace("’", "'").lower() for match in WORD.finditer(text)]


def analyze(paths: list[Path]) -> list[dict[str, str | int]]:
    totals: Counter[str] = Counter()
    sources: dict[str, set[str]] = defaultdict(set)
    for path in paths:
        words = tokenize(path.read_text(encoding="utf-8-sig"))
        totals.update(words)
        for word in set(words):
            sources[word].add(path.name)
    return [
        {"word": word, "frequency": count, "source_count": len(sources[word]),
         "sources": ";".join(sorted(sources[word]))}
        for word, count in sorted(totals.items(), key=lambda item: (-item[1], item[0]))
    ]


def write_csv(rows: list[dict[str, str | int]], path: Path) -> None:
    """Write an Excel-friendly UTF-8 CSV."""
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["word", "frequency", "source_count", "sources"])
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", nargs="+", type=Path, help="UTF-8 text files")
    parser.add_argument("-o", "--output", type=Path, default=Path("frequency.csv"))
    args = parser.parse_args()
    paths = list(dict.fromkeys(path.resolve() for path in args.sources))
    if args.output.resolve() in paths:
        parser.error("The output must not overwrite an input.")
    try:
        rows = analyze(paths)
        write_csv(rows, args.output)
    except (OSError, UnicodeError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Unique word forms: {len(rows)}. Saved: {args.output}")


if __name__ == "__main__":
    main()
