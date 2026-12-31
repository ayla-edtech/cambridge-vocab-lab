"""教师自定义词族表的字段约定。"""
from __future__ import annotations

import re
from dataclasses import dataclass

FIELDS = ("lemma", "forms")
WORD = re.compile(r"[a-z]+(?:'[a-z]+)*")


@dataclass(frozen=True)
class Family:
    lemma: str
    forms: tuple[str, ...]

    @classmethod
    def from_row(cls, row: dict[str, str]) -> Family:
        lemma = row["lemma"].strip().lower().replace("’", "'")
        forms = tuple(dict.fromkeys(row["forms"].lower().replace("’", "'").split()))
        if not WORD.fullmatch(lemma) or not forms or any(not WORD.fullmatch(f) for f in forms):
            raise ValueError("原词和变形词形必须是英文单词，变形不能为空。")
        if lemma in forms:
            raise ValueError("变形词形不应重复填写原词。")
        return cls(lemma, forms)


def load_families(path) -> list[Family]:
    """读取带表头的 UTF-8 词族表，并指出错误行号。"""
    import csv
    from pathlib import Path

    with Path(path).open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("词族表必须包含 lemma,forms 两列表头。")
        result = []
        seen = set()
        for row in reader:
            line = reader.line_num
            try:
                if None in row or any(row.get(field) is None for field in FIELDS):
                    raise ValueError("列数不正确。")
                family = Family.from_row(row)
                if family.lemma in seen:
                    raise ValueError(f"原词重复：{family.lemma}")
                seen.add(family.lemma)
                result.append(family)
            except ValueError as error:
                raise ValueError(f"第 {line} 行：{error}") from error
        return result


class CustomLexicon:
    """仅影响本次分析的教师词库，不改写内置词库。"""

    def __init__(self, families: list[Family], *, allow_overrides: bool = False):
        from lemma import AMBIGUOUS, FAMILY_MAP, REGULAR_FAMILIES, IRREGULAR_FAMILIES
        self.families = tuple(families)
        owners: dict[str, str] = {}
        bases = {family.lemma for family in families}
        self.conflicts: list[str] = []
        for family in families:
            for form in family.forms:
                if form in bases or (form in owners and owners[form] != family.lemma):
                    raise ValueError(f"自定义词族之间有冲突：{form}")
                owners[form] = family.lemma
                builtin = FAMILY_MAP.get(form)
                if (builtin and builtin != family.lemma) or form in AMBIGUOUS or (
                    form != family.lemma and (form in REGULAR_FAMILIES or form in IRREGULAR_FAMILIES)
                ):
                    self.conflicts.append(f"{form} → {family.lemma}（内置：{builtin or '原词或歧义词形'}）")
        for base in sorted(bases):
            if base in AMBIGUOUS:
                self.conflicts.append(f"{base}（内置歧义词形）")
            if base in FAMILY_MAP and FAMILY_MAP[base] != base:
                self.conflicts.append(f"{base}（内置原词：{FAMILY_MAP[base]}）")
        if self.conflicts and not allow_overrides:
            raise ValueError("请先复核自定义词族冲突：" + "；".join(self.conflicts))
        self.mapping = {form: family.lemma for family in families for form in family.forms}
        self.bases = {family.lemma for family in families}

    def normalize(self, word: str) -> str:
        from lemma import normalize
        if word in self.bases:
            return word
        return self.mapping.get(word, normalize(word))

    def known_forms(self, base: str) -> set[str]:
        from lemma import known_forms
        candidates = known_forms(base)
        candidates.update(form for form, target in self.mapping.items() if target == base)
        return {form for form in candidates
                if (form not in self.bases or form == base)
                and (form not in self.mapping or self.mapping[form] == base or form == base)}

    def coverage_status(self, word: str) -> str:
        from lemma import coverage_status
        if word in self.bases:
            return "base"
        if word in self.mapping:
            return "known"
        return coverage_status(word)


def export_families(families: list[Family], path) -> None:
    """将所选词族写成可以再次导入的表格。"""
    import csv
    from pathlib import Path
    validated = [Family.from_row({"lemma": family.lemma, "forms": " ".join(family.forms)})
                 for family in families]
    if len({family.lemma for family in validated}) != len(validated):
        raise ValueError("导出词族时发现重复原词。")
    with Path(path).open("w", encoding="utf-8-sig", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=FIELDS)
        writer.writeheader()
        for family in sorted(validated, key=lambda item: item.lemma):
            writer.writerow({"lemma": family.lemma, "forms": " ".join(family.forms)})
