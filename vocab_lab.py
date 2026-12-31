"""Count English word forms across reading, listening, or unclassified files."""
from __future__ import annotations

import argparse
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

from lemma import normalize

WORD = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)*")


def tokenize(text: str) -> list[str]:
    """Return lowercase word forms; retain apostrophes within words."""
    return [match.group(0).replace("’", "'").lower() for match in WORD.finditer(text)]


def analyze(
    paths: list[Path] | None = None,
    *,
    reading: list[Path] | None = None,
    listening: list[Path] | None = None,
    lemmatize: bool = False,
) -> list[dict[str, str | int]]:
    """Count words by skill, optionally grouping known inflected word forms."""
    def unique(items: list[Path] | None) -> set[Path]:
        return {path.resolve() for path in items or []}

    groups = {
        "unclassified": unique(paths),
        "reading": unique(reading),
        "listening": unique(listening),
    }
    if groups["unclassified"] and (groups["reading"] or groups["listening"]):
        raise ValueError("Use either unclassified input files or reading/listening options, not both.")
    if groups["reading"] & groups["listening"]:
        raise ValueError("A file cannot be both reading and listening input.")

    totals: Counter[str] = Counter()
    by_skill: dict[str, Counter[str]] = {
        "reading": Counter(),
        "listening": Counter(),
    }
    source_paths: dict[str, set[Path]] = defaultdict(set)
    word_forms: dict[str, Counter[str]] = defaultdict(Counter)
    for skill, group in groups.items():
        for path in sorted(group):
            words = tokenize(path.read_text(encoding="utf-8-sig"))
            for original in words:
                word = normalize(original) if lemmatize else original
                totals[word] += 1
                word_forms[word][original] += 1
                if skill in by_skill:
                    by_skill[skill][word] += 1
                source_paths[word].add(path)
    return [
        {
            "word": word,
            "frequency": count,
            "reading_frequency": by_skill["reading"][word],
            "listening_frequency": by_skill["listening"][word],
            "source_count": len(source_paths[word]),
            "sources": ";".join(sorted(path.name for path in source_paths[word])),
            "word_forms": ";".join(f"{form}:{n}" for form, n in sorted(word_forms[word].items())),
        }
        for word, count in sorted(totals.items(), key=lambda item: (-item[1], item[0]))
    ]


def write_csv(rows: list[dict[str, str | int]], path: Path) -> None:
    """Write an Excel-friendly UTF-8 CSV."""
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["word", "frequency", "reading_frequency", "listening_frequency", "source_count", "sources", "word_forms"])
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", nargs="*", type=Path, help="Unclassified UTF-8 text files (legacy mode)")
    parser.add_argument("--reading", nargs="+", action="extend", type=Path, default=[], help="Reading text files")
    parser.add_argument("--listening", nargs="+", action="extend", type=Path, default=[], help="Listening transcript files")
    parser.add_argument("--lemmatize", action="store_true", help="Merge known inflected word forms into base forms")
    parser.add_argument("-o", "--output", type=Path, default=Path("frequency.csv"))
    args = parser.parse_args()
    all_paths = args.sources + args.reading + args.listening
    if not all_paths:
        parser.error("Provide at least one text file.")
    if args.output.resolve() in {path.resolve() for path in all_paths}:
        parser.error("The output must not overwrite an input.")
    try:
        rows = analyze(args.sources, reading=args.reading, listening=args.listening, lemmatize=args.lemmatize)
        write_csv(rows, args.output)
    except (OSError, UnicodeError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    label = "Unique grouped words" if args.lemmatize else "Unique word forms"
    print(f"{label}: {len(rows)}. Saved: {args.output}")


if __name__ == "__main__":
    main()
