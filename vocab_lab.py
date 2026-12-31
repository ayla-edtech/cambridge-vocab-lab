"""Count English word forms across reading, listening, or unclassified files."""
from __future__ import annotations

import argparse
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

from lemma import coverage_status, known_forms, normalize
from custom_lexicon import CustomLexicon, export_families, load_families
from context_search import search_context
from contractions import contraction_frequency, contraction_occurrences
from hyphenated import find_compounds, compound_frequency, compound_occurrences
from text_filter import FilteredCorpus, parse_line_ranges
from teaching_review import filter_frequency, parse_hidden_words, protected_frequency, grammar_review, GRAMMAR_FIELDS
from relative_frequency import corpus_comparison, document_totals

WORD = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)*")


def tokenize(text: str, *, hyphen_mode: str = "split") -> list[str]:
    """返回规范化词形；教师可选择是否将连字符复合词视为整体。"""
    if hyphen_mode not in {"split", "merge"}:
        raise ValueError("连字符统计方式应为 split 或 merge。")
    def basic(fragment):
        return [m.group().replace("’", "'").lower() for m in WORD.finditer(fragment)]
    if hyphen_mode == "split":
        return basic(text)
    words, previous = [], 0
    for compound in find_compounds(text):
        words.extend(basic(text[previous:compound.start]))
        words.append(compound.normalized)
        previous = compound.end
    words.extend(basic(text[previous:]))
    return words


def input_groups(paths=None, *, reading=None, listening=None):
    """验证输入分类，并按真实路径去重。"""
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
    return groups


def analyze(
    paths: list[Path] | None = None,
    *,
    reading: list[Path] | None = None,
    listening: list[Path] | None = None,
    lemmatize: bool = False,
    lexicon: CustomLexicon | None = None,
    hyphen_mode: str = "split",
    reader=None,
) -> list[dict[str, str | int]]:
    """Count words by skill, optionally grouping known inflected word forms."""
    groups = input_groups(paths, reading=reading, listening=listening)

    totals: Counter[str] = Counter()
    by_skill: dict[str, Counter[str]] = {
        "reading": Counter(),
        "listening": Counter(),
    }
    source_paths: dict[str, set[Path]] = defaultdict(set)
    word_forms: dict[str, Counter[str]] = defaultdict(Counter)
    for skill, group in groups.items():
        for path in sorted(group):
            words = tokenize(reader(path) if reader else path.read_text(encoding="utf-8-sig"), hyphen_mode=hyphen_mode)
            for original in words:
                word = (lexicon.normalize(original) if lexicon else normalize(original)) if lemmatize else original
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


def search_forms(
    query: str,
    paths: list[Path] | None = None,
    *,
    reading: list[Path] | None = None,
    listening: list[Path] | None = None,
    lexicon: CustomLexicon | None = None,
    reader=None,
) -> tuple[str, list[dict[str, str | int]]]:
    """Find only the observed forms in a known word family."""
    query = query.strip().replace("’", "'").lower()
    if not WORD.fullmatch(query):
        raise ValueError("Search for a single English word.")
    norm = lexicon.normalize if lexicon else normalize
    candidates_for = lexicon.known_forms if lexicon else known_forms
    base = norm(query)
    candidates = candidates_for(base)
    # Use ungrouped counts: each result represents exactly one observed spelling.
    all_rows = analyze(paths, reading=reading, listening=listening, reader=reader)
    matches = [
        {
            "lemma": base,
            "word_form": row["word"],
            "match_status": "base" if row["word"] == base else ("known" if norm(str(row["word"])) == base else "ambiguous"),
            "frequency": row["frequency"],
            "reading_frequency": row["reading_frequency"],
            "listening_frequency": row["listening_frequency"],
            "source_count": row["source_count"],
            "sources": row["sources"],
        }
        for row in all_rows
        if row["word"] in candidates
    ]
    return base, matches


def coverage_report(paths=None, *, reading=None, listening=None, lexicon=None, reader=None):
    """列出尚未收录或需要人工判断的实际词形及出现次数。"""
    status = lexicon.coverage_status if lexicon else coverage_status
    rows = analyze(paths, reading=reading, listening=listening, reader=reader)
    return [
        {**row, "coverage_status": status(str(row["word"]))}
        for row in rows if status(str(row["word"])) in {"ambiguous", "unlisted"}
    ]


FREQUENCY_FIELDS = ["word", "frequency", "reading_frequency", "listening_frequency",
                    "source_count", "sources", "word_forms"]
COVERAGE_FIELDS = FREQUENCY_FIELDS + ["coverage_status"]


SEARCH_FIELDS = [
    "lemma", "word_form", "match_status", "frequency", "reading_frequency",
    "listening_frequency", "source_count", "sources",
]


def write_csv(
    rows: list[dict[str, str | int]],
    path: Path,
    *,
    fieldnames: list[str] | None = None,
) -> None:
    """Write an Excel-friendly UTF-8 CSV."""
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames or FREQUENCY_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", nargs="*", type=Path, help="Unclassified UTF-8 text files (legacy mode)")
    parser.add_argument("--reading", nargs="+", action="extend", type=Path, default=[], help="Reading text files")
    parser.add_argument("--listening", nargs="+", action="extend", type=Path, default=[], help="Listening transcript files")
    parser.add_argument("--custom-families", type=Path, help="教师自定义词族表")
    parser.add_argument("--allow-custom-overrides", action="store_true", help="确认使用教师词族覆盖内置冲突词形")
    parser.add_argument("--hyphen-mode", choices=["split", "merge"], default="split", help="选择拆分或整体统计连字符词")
    parser.add_argument("--clean-exam-text", action="store_true", help="排除独立题号、页码、题头和页脚")
    parser.add_argument("--exclude-instructions", action="store_true", help="排除常见独立考试说明")
    parser.add_argument("--exclude-lines", help="所有输入文本均排除所选行，如 2,5-7")
    parser.add_argument("--filter-audit", type=Path, help="另存排除内容审计表")
    parser.add_argument("--hide-words", help="仅从普通词频表隐藏指定词，例如 a,an,the,of")
    parser.add_argument("--raw-output", type=Path, help="隐藏词之前的完整统计表")
    parser.add_argument("--priority-output", type=Path, help="另存重点基础词教学表")
    parser.add_argument("--grammar-output", type=Path, help="另存冠词和 of 原文复习摘录")
    parser.add_argument("--lemmatize", action="store_true", help="Merge known inflected word forms into base forms")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--search", metavar="WORD", help="Find observed spellings of one known word family")
    mode.add_argument("--context", metavar="WORD", help="查找词族在原文中的实际句子")
    mode.add_argument("--compounds", action="store_true", help="导出连字符复合词频次")
    mode.add_argument("--compound-context", action="store_true", help="导出连字符复合词语境")
    mode.add_argument("--contractions", action="store_true", help="导出常见缩略形式统计")
    mode.add_argument("--contraction-context", action="store_true", help="导出缩略形式出现的原文")
    parser.add_argument("--context-skill", choices=["reading", "listening", "unclassified"], action="append")
    parser.add_argument("--context-confirmed-only", action="store_true", help="排除需复核词形")
    mode.add_argument("--relative-frequency", action="store_true", help="导出阅读听力相对词频对比")
    mode.add_argument("--document-totals", action="store_true", help="导出各文档总词数")
    mode.add_argument("--grammar-review", action="store_true", help="单独导出 a/an 与 of 原文复习摘录")
    mode.add_argument("--coverage", action="store_true", help="Report unlisted or ambiguous spellings")
    mode.add_argument("--export-custom-families", action="store_true", help="导出标准化自定义词族表")
    parser.add_argument("-o", "--output", type=Path, help="CSV output (default: frequency.csv or word_search.csv)")
    args = parser.parse_args()
    output = args.output or Path("relative_frequency.csv" if args.relative_frequency else "document_totals.csv" if args.document_totals else "grammar_review.csv" if args.grammar_review else "compounds.csv" if args.compounds else "compound_context.csv" if args.compound_context else "contractions.csv" if args.contractions else "contraction_context.csv" if args.contraction_context else "context.csv" if args.context is not None else "custom_families.csv" if args.export_custom_families else "word_search.csv" if args.search is not None else "coverage.csv" if args.coverage else "frequency.csv")
    all_paths = args.sources + args.reading + args.listening
    if not all_paths and not args.export_custom_families:
        parser.error("Provide at least one text file.")
    if args.export_custom_families and not args.custom_families:
        parser.error("导出前请使用 --custom-families 指定词族表。")
    if output.resolve() in {path.resolve() for path in all_paths + ([args.custom_families] if args.custom_families else [])}:
        parser.error("The output must not overwrite an input.")
    if args.filter_audit and (args.filter_audit.resolve() == output.resolve() or
        args.filter_audit.resolve() in {path.resolve() for path in all_paths + ([args.custom_families] if args.custom_families else [])}):
        parser.error("排除日志不能覆盖输入或其他输出。")
    hidden_output = args.raw_output or output.with_name(output.stem + "_raw.csv")
    if args.hide_words is not None or args.raw_output or args.priority_output:
        if args.search is not None or args.context is not None or args.coverage or args.export_custom_families or args.contractions or args.contraction_context or args.compounds or args.compound_context or args.grammar_review or args.relative_frequency or args.document_totals:
            parser.error("隐藏词仅适用于普通词频表，不影响专项复习。")
        if hidden_output.resolve() in {output.resolve(), *(path.resolve() for path in all_paths + ([args.custom_families] if args.custom_families else []))} or (
                args.filter_audit and hidden_output.resolve() == args.filter_audit.resolve()):
            parser.error("完整原始统计表不能覆盖输入或其他输出。")
    priority_output = args.priority_output or output.with_name(output.stem + "_priority.csv")
    if args.hide_words is not None or args.priority_output:
        reserved = {output.resolve(), hidden_output.resolve(), *(path.resolve() for path in all_paths +
                    ([args.custom_families] if args.custom_families else []))}
        if args.filter_audit:
            reserved.add(args.filter_audit.resolve())
        if priority_output.resolve() in reserved:
            parser.error("重点基础词表不能覆盖输入或其他输出。")
    grammar_output = args.grammar_output or output.with_name(output.stem + "_grammar.csv")
    if args.hide_words is not None or args.grammar_output:
        reserved = {output.resolve(), hidden_output.resolve(), priority_output.resolve(),
                    *(path.resolve() for path in all_paths + ([args.custom_families] if args.custom_families else []))}
        if args.filter_audit:
            reserved.add(args.filter_audit.resolve())
        if grammar_output.resolve() in reserved or args.grammar_review:
            parser.error("语法复习摘录不能覆盖输入或其他输出。")
    try:
        reader = None
        if args.clean_exam_text or args.exclude_instructions or args.exclude_lines or args.filter_audit:
            corpus = FilteredCorpus(remove_layout=args.clean_exam_text,
                                    include_instructions=not args.exclude_instructions,
                                    exclude_ranges=parse_line_ranges(args.exclude_lines or ""))
            groups = input_groups(args.sources, reading=args.reading, listening=args.listening)
            for members in groups.values():
                for path in sorted(members):
                    corpus.read(path)
            reader = corpus.read
            if args.filter_audit:
                write_csv(corpus.audit, args.filter_audit, fieldnames=["source","line","reason","original"])
        lexicon = CustomLexicon(load_families(args.custom_families), allow_overrides=args.allow_custom_overrides) if args.custom_families else None
        if lexicon and lexicon.conflicts:
            print("已确认覆盖：" + "；".join(lexicon.conflicts))
        if args.export_custom_families:
            export_families(list(lexicon.families), output)
            print(f"已导出词族表：{output}")
            return
        if args.document_totals:
            rows = document_totals(args.sources, reading=args.reading, listening=args.listening, reader=reader,
                                   hyphen_mode=args.hyphen_mode)
            write_csv(rows, output, fieldnames=["source","skill","token_count"])
            return
        if args.relative_frequency:
            rows = corpus_comparison(args.sources, reading=args.reading, listening=args.listening,
                                     reader=reader, hyphen_mode=args.hyphen_mode,
                                     lemmatize=args.lemmatize, lexicon=lexicon)
            write_csv(rows, output, fieldnames=FREQUENCY_FIELDS + ["corpus_tokens","per_1000","corpus_status",
                     "reading_tokens","listening_tokens","reading_status","listening_status",
                     "reading_per_1000","listening_per_1000","reading_minus_listening"])
            print(f"已保存相对词频对比：{output}")
            return
        if args.grammar_review:
            rows = grammar_review(args.sources, reading=args.reading, listening=args.listening, reader=reader)
            write_csv(rows, output, fieldnames=GRAMMAR_FIELDS)
            print(f"已保存重点语法复习摘录：{output}")
            return
        if args.hide_words is not None or args.grammar_output:
            reviews = grammar_review(args.sources, reading=args.reading, listening=args.listening, reader=reader)
            write_csv(reviews, grammar_output, fieldnames=GRAMMAR_FIELDS)
            print(f"已保留独立语法复习摘录：{grammar_output}")
        if args.compounds or args.compound_context:
            if args.compound_context:
                rows = compound_occurrences(args.sources, reading=args.reading, listening=args.listening, reader=reader)
                fields = ["word", "original", "parts", "skill", "source", "line", "sentence", "start", "end"]
            else:
                rows = compound_frequency(args.sources, reading=args.reading, listening=args.listening, reader=reader)
                fields = ["word", "frequency", "reading_frequency", "listening_frequency", "parts"]
            write_csv(rows, output, fieldnames=fields)
            print(f"已保存连字符复合词表：{output}")
            return
        if args.contractions or args.contraction_context:
            if args.contraction_context:
                rows = contraction_occurrences(args.sources, reading=args.reading, listening=args.listening, reader=reader)
                fields = ["word_form", "original", "candidates", "status", "skill", "source", "line",
                          "sentence_index", "sentence", "start", "end"]
            else:
                rows = contraction_frequency(args.sources, reading=args.reading, listening=args.listening, reader=reader)
                fields = ["word_form", "frequency", "reading_frequency", "listening_frequency", "candidates", "status"]
            write_csv(rows, output, fieldnames=fields)
            print(f"已保存缩略形式表：{output}")
            return
        if args.context is not None:
            rows = search_context(args.context, args.sources, reading=args.reading, listening=args.listening,
                                  reader=reader, lexicon=lexicon, skills=args.context_skill,
                                  include_ambiguous=not args.context_confirmed_only)
            write_csv(rows, output, fieldnames=["lemma", "word_form", "match_status", "skill", "source",
                                                "sentence_index", "line", "sentence", "start", "end",
                                                "sentence_start", "highlighted_sentence"])
            print(f"已找到 {len(rows)} 处原文语境，已保存：{output}")
            return
        if args.search is not None:
            base, rows = search_forms(args.search, args.sources, reading=args.reading, listening=args.listening, lexicon=lexicon, reader=reader)
            write_csv(rows, output, fieldnames=SEARCH_FIELDS)
            total = sum(int(row["frequency"]) for row in rows)
            print(f"{base}: {len(rows)} observed form(s), {total} total occurrence(s).")
            if rows:
                print("Word form\tStatus\tTotal\tReading\tListening\tSources")
                for row in rows:
                    print(f"{row['word_form']}\t{row['match_status']}\t{row['frequency']}\t{row['reading_frequency']}\t{row['listening_frequency']}\t{row['sources']}")
            else:
                print("No matching forms found in the selected texts.")
            print(f"Saved: {output}")
            return
        if args.coverage:
            rows = coverage_report(args.sources, reading=args.reading, listening=args.listening, lexicon=lexicon, reader=reader)
            write_csv(rows, output, fieldnames=COVERAGE_FIELDS)
            print(f"需复核的词形：{len(rows)}。已保存：{output}")
            return
        rows = analyze(args.sources, reading=args.reading, listening=args.listening, lemmatize=args.lemmatize, lexicon=lexicon, hyphen_mode=args.hyphen_mode, reader=reader)
        if args.hide_words is not None or args.priority_output:
            write_csv(protected_frequency(rows), priority_output,
                      fieldnames=FREQUENCY_FIELDS + ["teaching_level","teaching_focus"])
            print(f"已保留重点基础词表：{priority_output}")
        if args.hide_words is not None or args.raw_output:
            hidden = parse_hidden_words(args.hide_words or "")
            write_csv(rows, hidden_output)
            rows = filter_frequency(rows, hidden)
            print(f"已保留完整统计：{hidden_output}")
        write_csv(rows, output)
    except (OSError, UnicodeError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    label = "Unique grouped words" if args.lemmatize else "Unique word forms"
    print(f"{label}: {len(rows)}. Saved: {output}")


if __name__ == "__main__":
    main()
