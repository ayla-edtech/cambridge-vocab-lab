"""Count English word forms across reading, listening, or unclassified files."""
from __future__ import annotations

import argparse
import csv
import re
import sys
import tempfile
from contextlib import ExitStack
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
from source_metadata import load_source_metadata, part_frequency, source_word_context, source_report
from level_annotations import load_level_annotations, annotate_frequency, filter_levels, level_coverage
from pos_annotations import load_pos_annotations, annotate_pos, context_pos_review, pos_category_summary, load_context_confirmations, apply_context_confirmations
from learning_targets import load_targets, practice_list
from frequency_filters import filter_rows, DEFAULTS, load_filter_config, save_filter_config, validate_filter_config
from bilingual_review import load_bilingual_entries, bilingual_rows, self_test
from visualization import write_report
from paste_input import materialize_text, read_pasted_text, read_pasted_block, parse_named_text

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
    hyphen_mode: str = "split",
) -> tuple[str, list[dict[str, str | int]]]:
    """Find only the observed forms in a known word family."""
    query = query.strip().replace("’", "'").lower()
    if not WORD.fullmatch(query):
        forms = find_compounds(query) if hyphen_mode == "merge" else []
        if len(forms) != 1 or forms[0].original != query:
            raise ValueError("Search for a single English word.")
        query = forms[0].normalized
    norm = lexicon.normalize if lexicon else normalize
    candidates_for = lexicon.known_forms if lexicon else known_forms
    base = norm(query)
    candidates = candidates_for(base)
    # Use ungrouped counts: each result represents exactly one observed spelling.
    all_rows = analyze(paths, reading=reading, listening=listening, reader=reader,hyphen_mode=hyphen_mode)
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


def coverage_report(paths=None, *, reading=None, listening=None, lexicon=None, reader=None, hyphen_mode="split"):
    """列出尚未收录或需要人工判断的实际词形及出现次数。"""
    status = lexicon.coverage_status if lexicon else coverage_status
    rows = analyze(paths, reading=reading, listening=listening, reader=reader,hyphen_mode=hyphen_mode)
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
    # 无论分析成功或报错，粘贴文本的临时副本都立即清理。
    with ExitStack() as resources:
        run_cli(resources)


def run_cli(resources) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", nargs="*", type=Path, help="Unclassified UTF-8 text files (legacy mode)")
    parser.add_argument("--paste",action="store_true",help="直接粘贴一份未分类文本，结束时关闭标准输入")
    parser.add_argument("--paste-reading",action="store_true",help="直接粘贴阅读文本")
    parser.add_argument("--paste-listening",action="store_true",help="直接粘贴听力文本")
    parser.add_argument("--paste-named",action="append",default=[],help="多份材料命名，例如 reading:练习一")
    parser.add_argument("--reading", nargs="+", action="extend", type=Path, default=[], help="Reading text files")
    parser.add_argument("--listening", nargs="+", action="extend", type=Path, default=[], help="Listening transcript files")
    parser.add_argument("--custom-families", type=Path, help="教师自定义词族表")
    parser.add_argument("--allow-custom-overrides", action="store_true", help="确认使用教师词族覆盖内置冲突词形")
    parser.add_argument("--hyphen-mode", choices=["split", "merge"], default="split", help="选择拆分或整体统计连字符词")
    parser.add_argument("--clean-exam-text", action="store_true", help="排除独立题号、页码、题头和页脚")
    parser.add_argument("--exclude-instructions", action="store_true", help="排除常见独立考试说明")
    parser.add_argument("--exclude-lines", help="所有输入文本均排除所选行，如 2,5-7")
    parser.add_argument("--filter-audit", type=Path, help="另存排除内容审计表")
    parser.add_argument("--min-frequency",type=int)
    parser.add_argument("--min-reading",type=int)
    parser.add_argument("--min-listening",type=int)
    parser.add_argument("--min-sources",type=int)
    parser.add_argument("--top",type=int)
    parser.add_argument("--filter-config",type=Path,help="加载此前保存的筛选配置")
    parser.add_argument("--save-filter",type=Path,help="保存本次筛选配置")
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
    mode.add_argument("--visual-report",action="store_true",help="生成离线 HTML 综合词汇分析图表")
    parser.add_argument("--visual-level-list",type=Path,help="可选教师级别词表，用于覆盖图")
    parser.add_argument("--chart-top",type=int,default=15)
    mode.add_argument("--bilingual-review",action="store_true",help="导出英中复习表")
    mode.add_argument("--bilingual-test",choices=["en-zh","zh-en"],help="生成中英遮挡自测表")
    parser.add_argument("--bilingual-list",type=Path,help="教师自有双语词汇表")
    parser.add_argument("--select-sense",action="append",default=[],help="明确选择义项，格式 word=义项标识")
    parser.add_argument("--answer-output",type=Path,help="可选独立自测答案表")
    mode.add_argument("--target-practice", action="store_true", help="按教师目标导出复习练习")
    parser.add_argument("--target-list", type=Path, help="教师掌握目标表")
    parser.add_argument("--learning-stage", choices=["foundation","reinforcement","exam_prep"], default="")
    parser.add_argument("--target-kind", choices=["recognition","listening","spelling","production"])
    mode.add_argument("--pos-report", action="store_true", help="导出词性候选和词频")
    mode.add_argument("--pos-context", metavar="WORD", help="按原句确认指定词的词性")
    mode.add_argument("--pos-summary", action="store_true", help="导出词性分类统计")
    parser.add_argument("--pos-list", type=Path, help="教师词性表")
    parser.add_argument("--pos-confirmations", type=Path, help="已填写的原句词性确认表")
    mode.add_argument("--level-report", action="store_true", help="导出词频及教师级别标注")
    mode.add_argument("--level-coverage", action="store_true", help="导出各级别语料覆盖")
    parser.add_argument("--level-list", type=Path, help="教师级别词汇表")
    parser.add_argument("--level-filter", action="append", help="筛选 A2/B1/B2/UNMARKED，可重复")
    mode.add_argument("--part-frequency", action="store_true", help="分试卷和题型词频表")
    mode.add_argument("--source-search", metavar="WORD", help="搜索原词的考试来源")
    mode.add_argument("--source-report", action="store_true", help="导出来源元数据和文件词数")
    parser.add_argument("--source-metadata", type=Path, help="教师提供的试卷来源表")
    parser.add_argument("--source-level")
    parser.add_argument("--source-paper")
    parser.add_argument("--source-test")
    parser.add_argument("--source-part")
    mode.add_argument("--relative-frequency", action="store_true", help="导出阅读听力相对词频对比")
    mode.add_argument("--document-totals", action="store_true", help="导出各文档总词数")
    mode.add_argument("--grammar-review", action="store_true", help="单独导出 a/an 与 of 原文复习摘录")
    mode.add_argument("--coverage", action="store_true", help="Report unlisted or ambiguous spellings")
    mode.add_argument("--export-custom-families", action="store_true", help="导出标准化自定义词族表")
    parser.add_argument("-o", "--output", type=Path, help="CSV output (default: frequency.csv or word_search.csv)")
    args = parser.parse_args()
    paste_directory=None
    if args.paste or args.paste_reading or args.paste_listening or args.paste_named:
        if args.paste_named and (args.paste or args.paste_reading or args.paste_listening):
            parser.error("具名粘贴不能和其他粘贴模式混用。")
        if args.paste and (args.paste_reading or args.paste_listening):
            parser.error("未分类粘贴与阅读听力粘贴模式不可混用。")
        if args.sources or args.reading or args.listening or args.source_metadata:
            parser.error("直接粘贴模式不能与文件输入或来源表同时使用。")
        try:
            paste_directory=resources.enter_context(tempfile.TemporaryDirectory(prefix="vocab_lab_"))
            if args.paste_named:
                for spec in args.paste_named:
                    skill,name=parse_named_text(spec)
                    print(f"请粘贴 {name}（{skill}），结束另起一行输入 ::END::",file=sys.stderr)
                    path=materialize_text(paste_directory,name,read_pasted_block(sys.stdin))
                    {"reading":args.reading,"listening":args.listening,"unclassified":args.sources}[skill].append(path)
            if args.paste:
                args.sources=[materialize_text(paste_directory,"pasted.txt",read_pasted_text(sys.stdin))]
            if args.paste_reading:
                print("请粘贴阅读文本，结束另起一行输入 ::END::",file=sys.stderr)
                args.reading=[materialize_text(paste_directory,"pasted_reading.txt",read_pasted_block(sys.stdin))]
            if args.paste_listening:
                print("请粘贴听力文本，结束另起一行输入 ::END::",file=sys.stderr)
                args.listening=[materialize_text(paste_directory,"pasted_listening.txt",read_pasted_block(sys.stdin))]
        except (OSError,ValueError) as error:
            parser.error(str(error))
    filter_keys=("min_frequency","min_reading","min_listening","min_sources","top")
    threshold_active=bool(args.filter_config or args.save_filter or any(getattr(args,k) is not None for k in filter_keys))
    try:
        configuration=load_filter_config(args.filter_config) if args.filter_config else DEFAULTS.copy()
        configuration.update({k:getattr(args,k) for k in filter_keys if getattr(args,k) is not None})
        if args.hide_words is not None:
            configuration["hidden_words"]=args.hide_words
        configuration=validate_filter_config(configuration)
        if args.hide_words is None and configuration["hidden_words"]:
            args.hide_words=configuration["hidden_words"]
    except (OSError,ValueError) as error:
        parser.error(str(error))
    output = args.output or Path("vocabulary_report.html" if args.visual_report else "bilingual_review.csv" if args.bilingual_review else "bilingual_test.csv" if args.bilingual_test else "target_practice.csv" if args.target_practice else "pos_report.csv" if args.pos_report else "pos_context.csv" if args.pos_context is not None else "pos_summary.csv" if args.pos_summary else "level_report.csv" if args.level_report else "level_coverage.csv" if args.level_coverage else "part_frequency.csv" if args.part_frequency else "source_search.csv" if args.source_search is not None else "source_report.csv" if args.source_report else "relative_frequency.csv" if args.relative_frequency else "document_totals.csv" if args.document_totals else "grammar_review.csv" if args.grammar_review else "compounds.csv" if args.compounds else "compound_context.csv" if args.compound_context else "contractions.csv" if args.contractions else "contraction_context.csv" if args.contraction_context else "context.csv" if args.context is not None else "custom_families.csv" if args.export_custom_families else "word_search.csv" if args.search is not None else "coverage.csv" if args.coverage else "frequency.csv")
    all_paths = args.sources + args.reading + args.listening
    if args.visual_level_list and (not args.visual_report or output.resolve()==args.visual_level_list.resolve() or
        (args.filter_audit and args.filter_audit.resolve()==args.visual_level_list.resolve())):
        parser.error("覆盖图词表只支持可视化报告，且不能覆盖该词表。")
    if args.chart_top<1:
        parser.error("图表词数必须大于零。")
    bilingual_mode=bool(args.bilingual_review or args.bilingual_test)
    if bilingual_mode != bool(args.bilingual_list) or (args.answer_output and not args.bilingual_test):
        parser.error("双语复习需要 --bilingual-list；答案表只适用于双语自测。")
    if args.bilingual_list and (output.resolve()==args.bilingual_list.resolve() or
                                 (args.filter_audit and args.filter_audit.resolve()==args.bilingual_list.resolve())):
        parser.error("输出不能覆盖双语词表。")
    if args.answer_output and args.answer_output.resolve() in {output.resolve(),args.bilingual_list.resolve(),
        *(path.resolve() for path in all_paths+([args.custom_families] if args.custom_families else [])),
        *([args.filter_audit.resolve()] if args.filter_audit else [])}:
        parser.error("自测答案不能覆盖输入或其他输出。")
    if args.target_practice != bool(args.target_list):
        parser.error("掌握目标练习需要 --target-list。")
    if args.target_list and (output.resolve()==args.target_list.resolve() or
                       (args.filter_audit and args.filter_audit.resolve()==args.target_list.resolve())):
        parser.error("输出不能覆盖掌握目标表。")
    pos_mode = args.pos_report or args.pos_context is not None or args.pos_summary
    if pos_mode != bool(args.pos_list) or (args.pos_confirmations and args.pos_context is None):
        parser.error("词性报告需要 --pos-list，确认表只适用于 --pos-context。")
    pos_inputs=[p.resolve() for p in [args.pos_list,args.pos_confirmations] if p]
    if output.resolve() in pos_inputs or (args.filter_audit and args.filter_audit.resolve() in pos_inputs):
        parser.error("输出不能覆盖词性表或确认表。")
    level_mode = args.level_report or args.level_coverage
    if level_mode != bool(args.level_list) or (args.level_filter and not args.level_report):
        parser.error("级别报告需要 --level-list；--level-filter 只用于 --level-report。")
    if args.level_list and (output.resolve()==args.level_list.resolve() or
                            (args.filter_audit and args.filter_audit.resolve()==args.level_list.resolve())):
        parser.error("输出不能覆盖级别词表。")
    metadata_mode = args.part_frequency or args.source_search is not None or args.source_report
    if metadata_mode and not args.source_metadata:
        parser.error("来源分析需要 --source-metadata。")
    if args.source_metadata and (not metadata_mode or all_paths):
        parser.error("来源分析直接使用来源表，不另行指定文本。")
    if not all_paths and not args.export_custom_families and not metadata_mode:
        parser.error("Provide at least one text file.")
    if args.export_custom_families and not args.custom_families:
        parser.error("导出前请使用 --custom-families 指定词族表。")
    if output.resolve() in {path.resolve() for path in all_paths + ([args.custom_families] if args.custom_families else [])}:
        parser.error("The output must not overwrite an input.")
    if args.filter_audit and (args.filter_audit.resolve() == output.resolve() or
        args.filter_audit.resolve() in {path.resolve() for path in all_paths + ([args.custom_families] if args.custom_families else [])}):
        parser.error("排除日志不能覆盖输入或其他输出。")
    hidden_output = args.raw_output or output.with_name(output.stem + "_raw.csv")
    if args.hide_words is not None or args.raw_output or args.priority_output or threshold_active:
        if args.search is not None or args.context is not None or args.coverage or args.export_custom_families or args.contractions or args.contraction_context or args.compounds or args.compound_context or args.grammar_review or args.relative_frequency or args.document_totals or metadata_mode or level_mode or pos_mode or args.target_practice or bilingual_mode or args.visual_report:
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
    if args.filter_config and args.filter_config.resolve() in {output.resolve(),hidden_output.resolve(),priority_output.resolve(),grammar_output.resolve(),
                      *([args.filter_audit.resolve()] if args.filter_audit else []),
                      *([args.save_filter.resolve()] if args.save_filter else [])}:
        parser.error("输出文件不能覆盖筛选配置输入。")
    if args.save_filter:
        reserved={output.resolve(),hidden_output.resolve(),priority_output.resolve(),grammar_output.resolve(),
                  *(path.resolve() for path in all_paths + ([args.custom_families] if args.custom_families else [])),
                  *([args.filter_audit.resolve()] if args.filter_audit else [])}
        if args.save_filter.resolve() in reserved:
            parser.error("配置输出不能覆盖输入或其他输出。")
    try:
        records=load_source_metadata(args.source_metadata) if metadata_mode else None
        if metadata_mode:
            protected_paths=set(records) | {args.source_metadata.resolve()}
            if args.custom_families:
                protected_paths.add(args.custom_families.resolve())
            if output.resolve() in protected_paths or (args.filter_audit and args.filter_audit.resolve() in protected_paths):
                raise ValueError("输出文件不能覆盖来源表或语料文件。")
            if args.grammar_output:
                raise ValueError("来源分析请单独导出语法复习摘录。")
        reader = None
        if args.clean_exam_text or args.exclude_instructions or args.exclude_lines or args.filter_audit:
            corpus = FilteredCorpus(remove_layout=args.clean_exam_text,
                                    include_instructions=not args.exclude_instructions,
                                    exclude_ranges=parse_line_ranges(args.exclude_lines or ""))
            groups = {"metadata":set(records)} if metadata_mode else input_groups(args.sources, reading=args.reading, listening=args.listening)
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
        if args.visual_report:
            rows=analyze(args.sources,reading=args.reading,listening=args.listening,reader=reader,
                         lemmatize=args.lemmatize,lexicon=lexicon,hyphen_mode=args.hyphen_mode)
            annotations=load_level_annotations(args.visual_level_list) if args.visual_level_list else None
            write_report(rows,output,annotations=annotations,top=args.chart_top)
            print(f"已保存离线词汇可视化报告：{output}")
            return
        if bilingual_mode:
            entries=load_bilingual_entries(args.bilingual_list)
            selections={}
            for setting in args.select_sense:
                word,separator,sense=setting.partition("=")
                if not separator or not word.strip() or not sense.strip() or word.lower().strip() in selections:
                    raise ValueError("义项选择必须为不重复的 word=义项标识。")
                selections[word.lower().strip()]={"sense":sense.strip()}
            vocabulary=analyze(args.sources,reading=args.reading,listening=args.listening,reader=reader,
                               lemmatize=args.lemmatize,lexicon=lexicon,hyphen_mode=args.hyphen_mode)
            rows=bilingual_rows(vocabulary,entries,selections)
            if args.bilingual_test:
                questions,answers=self_test(rows,args.bilingual_test)
                write_csv(questions,output,fieldnames=["number","prompt","pos","answer"])
                if args.answer_output:
                    write_csv(answers,args.answer_output,fieldnames=["number","answer","sense"])
            else:
                write_csv(rows,output,fieldnames=FREQUENCY_FIELDS+["chinese","pos","sense","definition_source","definition_status"])
            print(f"已保存双语复习：{output}")
            return
        if args.target_practice:
            records=load_targets(args.target_list)
            raw=analyze(args.sources,reading=args.reading,listening=args.listening,reader=reader,hyphen_mode=args.hyphen_mode)
            grouped=analyze(args.sources,reading=args.reading,listening=args.listening,reader=reader,
                            hyphen_mode=args.hyphen_mode,lemmatize=True,lexicon=lexicon)
            rows=practice_list(raw,grouped,records,stage=args.learning_stage,target=args.target_kind)
            write_csv(rows,output,fieldnames=["word","form","pos","sense","stage","target","target_label",
                                              "frequency","source","prompt","note"])
            print(f"已保存掌握目标练习：{output}")
            return
        if pos_mode:
            records=load_pos_annotations(args.pos_list)
            if args.pos_context is not None:
                rows=context_pos_review(args.pos_context,records,args.sources,reading=args.reading,
                                        listening=args.listening,reader=reader,lexicon=lexicon)
                if args.pos_confirmations:
                    rows=apply_context_confirmations(rows,load_context_confirmations(args.pos_confirmations))
                fields=["lemma","word_form","match_status","skill","source","sentence_index","line","sentence",
                        "start","end","sentence_start","highlighted_sentence","pos_candidates","confirmed_pos","confirmed_sense"]
            else:
                vocabulary=analyze(args.sources,reading=args.reading,listening=args.listening,reader=reader,
                                   lemmatize=args.lemmatize,lexicon=lexicon,hyphen_mode=args.hyphen_mode)
                if args.pos_summary:
                    rows=pos_category_summary(vocabulary,records)
                    fields=["category","label","unique_words","token_count"]
                else:
                    rows=annotate_pos(vocabulary,records)
                    fields=FREQUENCY_FIELDS+["pos_candidates","pos_details","pos_status"]
            write_csv(rows,output,fieldnames=fields)
            print(f"已保存词性报告：{output}")
            return
        if level_mode:
            records=load_level_annotations(args.level_list)
            vocabulary=analyze(args.sources,reading=args.reading,listening=args.listening,reader=reader,
                               lemmatize=args.lemmatize,lexicon=lexicon,hyphen_mode=args.hyphen_mode)
            if args.level_coverage:
                rows=level_coverage(vocabulary,records)
                fields=["level","unique_words","token_count","corpus_unique_words","corpus_tokens",
                        "unique_coverage_percent","token_coverage_percent","note"]
            else:
                rows=annotate_frequency(vocabulary,records)
                if args.level_filter:
                    rows=filter_levels(rows,args.level_filter)
                fields=FREQUENCY_FIELDS+["levels","level_annotations","level_status"]
            write_csv(rows,output,fieldnames=fields)
            print(f"已保存级别标注报告：{output}")
            return
        if metadata_mode:
            if args.part_frequency:
                rows=part_frequency(records,reader=reader,lemmatize=args.lemmatize,lexicon=lexicon,hyphen_mode=args.hyphen_mode)
                fields=["level","paper","test","part","skill","word","frequency","source_count"]
            elif args.source_search is not None:
                rows=source_word_context(args.source_search,records,reader=reader,lexicon=lexicon,
                                         level=args.source_level,paper=args.source_paper,test=args.source_test,part=args.source_part)
                fields=["level","paper","test","part","lemma","word_form","match_status","skill","source",
                        "sentence_index","line","sentence","start","end","sentence_start","highlighted_sentence"]
            else:
                rows=source_report(records,reader=reader,hyphen_mode=args.hyphen_mode)
                fields=["source","level","paper","test","part","skill","token_count"]
            write_csv(rows,output,fieldnames=fields)
            print(f"已保存试卷来源报告：{output}")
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
                fields = ["word_form", "frequency", "reading_frequency", "listening_frequency", "unclassified_frequency", "candidates", "status"]
            write_csv(rows, output, fieldnames=fields)
            print(f"已保存缩略形式表：{output}")
            return
        if args.context is not None:
            rows = search_context(args.context, args.sources, reading=args.reading, listening=args.listening,
                                  reader=reader, lexicon=lexicon, skills=args.context_skill,
                                  include_ambiguous=not args.context_confirmed_only,hyphen_mode=args.hyphen_mode)
            write_csv(rows, output, fieldnames=["lemma", "word_form", "match_status", "skill", "source",
                                                "sentence_index", "line", "sentence", "start", "end",
                                                "sentence_start", "highlighted_sentence"])
            print(f"已找到 {len(rows)} 处原文语境，已保存：{output}")
            return
        if args.search is not None:
            base, rows = search_forms(args.search, args.sources, reading=args.reading, listening=args.listening, lexicon=lexicon, reader=reader,hyphen_mode=args.hyphen_mode)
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
            rows = coverage_report(args.sources, reading=args.reading, listening=args.listening, lexicon=lexicon, reader=reader,hyphen_mode=args.hyphen_mode)
            write_csv(rows, output, fieldnames=COVERAGE_FIELDS)
            print(f"需复核的词形：{len(rows)}。已保存：{output}")
            return
        rows = analyze(args.sources, reading=args.reading, listening=args.listening, lemmatize=args.lemmatize, lexicon=lexicon, hyphen_mode=args.hyphen_mode, reader=reader)
        if args.hide_words is not None or args.priority_output:
            write_csv(protected_frequency(analyze(args.sources, reading=args.reading, listening=args.listening, reader=reader, hyphen_mode=args.hyphen_mode)), priority_output,
                      fieldnames=FREQUENCY_FIELDS + ["teaching_level","teaching_focus"])
            print(f"已保留重点基础词表：{priority_output}")
        if args.hide_words is not None or args.raw_output or threshold_active:
            hidden = parse_hidden_words(args.hide_words or "")
            write_csv(rows, hidden_output)
            rows = filter_frequency(rows, hidden)
            rows = filter_rows(rows, **{k:configuration[k] for k in filter_keys})
            if args.save_filter:
                save_filter_config(configuration,args.save_filter)
            print(f"已保留完整统计：{hidden_output}")
        write_csv(rows, output)
    except (OSError, UnicodeError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    label = "Unique grouped words" if args.lemmatize else "Unique word forms"
    print(f"{label}: {len(rows)}. Saved: {output}")


if __name__ == "__main__":
    main()
