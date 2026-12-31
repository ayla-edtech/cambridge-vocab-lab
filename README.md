# Cambridge Vocabulary Lab

A small, dependency-free prototype for teachers who want to count and compare English vocabulary across teaching materials, including practice for A2 Key and B1 Preliminary.

## Start

Python 3.10 or later. No packages or account required.

```sh
python vocab_lab.py --reading examples/reading.txt --listening examples/listening.txt -o frequency.csv
python -m unittest -v
```

The CSV contains:

- `word`: normalized word form
- `frequency`: total occurrences in selected files
- `reading_frequency`: occurrences in material passed to `--reading`
- `listening_frequency`: occurrences in material passed to `--listening`
- `source_count`: number of files containing the form
- `sources`: filenames containing the form

Example output (selected columns):

| word | frequency | reading_frequency | listening_frequency |
| --- | ---: | ---: | ---: |
| museum | 2 | 2 | 0 |
| school | 2 | 0 | 2 |
| saturday | 2 | 1 | 1 |

Each option accepts one or more files, e.g. `--reading file1.txt file2.txt --listening transcript.txt`. The same file is counted once per group; assigning it to both groups is an error. Provide either reading, listening, or both.

The original unclassified mode remains available: `python vocab_lab.py examples/reading.txt examples/listening.txt -o frequency.csv`. In this mode, `frequency` counts all files but both skill columns are zero because their types were not specified. Do not mix the unclassified and classified modes.

Open it in Excel or another spreadsheet editor and sort/filter as needed.

## Scope

This first version counts surface word forms, not lemmas. For example, *walk*, *walked* and *walking* are distinct. Frequency is not an official CEFR level, exam requirement, or teaching-priority label. The examples are original teaching samples, not Cambridge exam content. Only provide text that you have permission to process; do not publish copyrighted exam material or identifiable student records.

## Next steps

- Optional lemmatization and stop-word filters
- Extend the reading/listening classification to speaking and writing
- User-provided CEFR and receptive/productive vocabulary annotations
- Exportable review lists and a teacher-friendly interface
