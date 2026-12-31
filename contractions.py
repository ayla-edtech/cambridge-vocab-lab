"""常见英语缩略形式的教学参考，不自动修改原文。"""
from __future__ import annotations

NEGATIVE = {
    "aren't": ("are not",),
    "isn't": ("is not",),
    "wasn't": ("was not",),
    "weren't": ("were not",),
    "haven't": ("have not",),
    "hasn't": ("has not",),
    "hadn't": ("had not",),
    "don't": ("do not",),
    "doesn't": ("does not",),
    "didn't": ("did not",),
    "can't": ("cannot",),
    "couldn't": ("could not",),
    "won't": ("will not",),
    "wouldn't": ("would not",),
    "shouldn't": ("should not",),
    "mustn't": ("must not",),
    "needn't": ("need not",),
    "shan't": ("shall not",),
    "mightn't": ("might not",),
    "oughtn't": ("ought not",),
    "daren't": ("dare not",),
}


# 明确的主语与助动词组合，以及常见提议形式。
SUBJECT_AUXILIARY = {
    "i'm": ("i am",),
    "you're": ("you are",),
    "we're": ("we are",),
    "they're": ("they are",),
    "who're": ("who are",),
    "what're": ("what are",),
    "i've": ("i have",),
    "you've": ("you have",),
    "we've": ("we have",),
    "they've": ("they have",),
    "i'll": ("i will",),
    "you'll": ("you will",),
    "he'll": ("he will",),
    "she'll": ("she will",),
    "it'll": ("it will",),
    "we'll": ("we will",),
    "they'll": ("they will",),
    "that'll": ("that will",),
    "there'll": ("there will",),
    "who'll": ("who will",),
    "where'll": ("where will",),
    "who've": ("who have",),
    "let's": ("let us",),
}


# 同一个拼写可能有不同语法含义，必须保留候选而非推断。
AMBIGUOUS_CONTRACTIONS = {
    "ain't": ("am not", "is not", "are not", "has not", "have not"),
    **{f"{subject}'s": (f"{subject} is", f"{subject} has")
       for subject in ("he", "she", "it", "that", "there", "who", "what", "where", "when", "how")},
    **{f"{subject}'d": (f"{subject} would", f"{subject} had")
       for subject in ("i", "you", "he", "she", "it", "we", "they", "who")},
}


def expansion_candidates(word: str) -> tuple[str, ...]:
    word = word.lower().replace("’", "'")
    return NEGATIVE.get(word, SUBJECT_AUXILIARY.get(word, AMBIGUOUS_CONTRACTIONS.get(word, ())))


def contraction_status(word: str) -> str:
    candidates = expansion_candidates(word)
    return "ambiguous" if len(candidates) > 1 else "known" if candidates else "unlisted"


def contraction_occurrences(paths=None, *, reading=None, listening=None, reader=None):
    """定位已收录缩略形式，保留原文拼写、语境及候选。"""
    from vocab_lab import WORD, input_groups
    from context_search import split_sentences, read_original

    rows = []
    for skill, members in input_groups(paths, reading=reading, listening=listening).items():
        for path in sorted(members):
            for sentence in split_sentences(reader(path) if reader else read_original(path)):
                for match in WORD.finditer(sentence.text):
                    original = match.group()
                    candidates = expansion_candidates(original)
                    if candidates:
                        rows.append({
                            "word_form": original.lower().replace("’", "'"),
                            "original": original,
                            "candidates": " | ".join(candidates),
                            "status": contraction_status(original),
                            "skill": skill,
                            "source": path.name,
                            "line": sentence.line,
                            "sentence_index": sentence.index,
                            "sentence": sentence.text,
                            "start": sentence.start + match.start(),
                            "end": sentence.start + match.end(),
                        })
    return rows


def contraction_frequency(paths=None, *, reading=None, listening=None, reader=None):
    """按规范化拼写统计实际出现频次，不把候选当成多个词。"""
    from collections import Counter
    occurrences = contraction_occurrences(paths, reading=reading, listening=listening, reader=reader)
    totals = Counter(row["word_form"] for row in occurrences)
    skills = Counter((row["word_form"], row["skill"]) for row in occurrences)
    return [{"word_form": word, "frequency": count,
             "reading_frequency": skills[word, "reading"],
             "listening_frequency": skills[word, "listening"],
             "unclassified_frequency": skills[word, "unclassified"],
             "candidates": " | ".join(expansion_candidates(word)),
             "status": contraction_status(word)}
            for word, count in sorted(totals.items(), key=lambda pair: (-pair[1], pair[0]))]
