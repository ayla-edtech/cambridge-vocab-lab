# Cambridge Vocabulary Lab

A small, dependency-free prototype for teachers who want to count and compare English vocabulary across teaching materials, including practice for A2 Key and B1 Preliminary.

## Start

Python 3.10 or later. No packages or account required.

```sh
python vocab_lab.py --reading examples/reading.txt --listening examples/listening.txt -o frequency.csv
python -m unittest -v
```

The CSV contains:

- `word`: normalized word form or known base form in grouping mode
- `frequency`: total occurrences in selected files
- `reading_frequency`: occurrences in material passed to `--reading`
- `listening_frequency`: occurrences in material passed to `--listening`
- `source_count`: number of files containing the form
- `sources`: filenames containing the form
- `word_forms`: each original spelling and its count (e.g. `walk:1;walked:2`)

Example output (selected columns):

| word | frequency | reading_frequency | listening_frequency |
| --- | ---: | ---: | ---: |
| museum | 2 | 2 | 0 |
| school | 2 | 0 | 2 |
| saturday | 2 | 1 | 1 |

Each option accepts one or more files, e.g. `--reading file1.txt file2.txt --listening transcript.txt`. The same file is counted once per group; assigning it to both groups is an error. Provide either reading, listening, or both.

The original unclassified mode remains available: `python vocab_lab.py examples/reading.txt examples/listening.txt -o frequency.csv`. In this mode, `frequency` counts all files but both skill columns are zero because their types were not specified. Do not mix the unclassified and classified modes.

Open it in Excel or another spreadsheet editor and sort/filter as needed.

## Optional word-form grouping

By default the analyzer counts surface forms separately. Add `--lemmatize` to group common known inflections:

```sh
python vocab_lab.py --reading examples/reading.txt --listening examples/listening.txt --lemmatize -o frequency.csv
```

For illustration, input `walk walks walked walking went gone` produces two grouped rows:

| word | frequency | word_forms |
| --- | ---: | --- |
| walk | 4 | walk:1;walked:1;walking:1;walks:1 |
| go | 2 | gone:1;went:1 |

Reading/listening counts are retained after grouping, and `word_forms` makes every merge auditable. The bundled lexicon in `lemma.py` covers common regular/irregular verbs and plural nouns, including spelling changes. Extend its families to support additional classroom vocabulary. Unknown words and a list of ambiguous forms (e.g. *saw*, *left*, *news*) are left unchanged. This deliberately conservative, dependency-free mode is not full contextual lemmatization; it has limited coverage and may still group different parts of speech. Review results where the distinction matters.

## Scope

Frequency is not an official CEFR level, exam requirement, or teaching-priority label. The examples are original teaching samples, not Cambridge exam content. Only provide text that you have permission to process; do not publish copyrighted exam material or identifiable student records.

## Next steps

- Expand word-form grouping and add optional stop-word filters
- Extend the reading/listening classification to speaking and writing
- User-provided CEFR and receptive/productive vocabulary annotations
- Exportable review lists and a teacher-friendly interface
