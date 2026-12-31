# Cambridge Vocabulary Lab

A small, dependency-free prototype for teachers who want to count and compare English vocabulary across teaching materials, including practice for A2 Key and B1 Preliminary.

## Start

Python 3.10 or later. No packages or account required.

```sh
python vocab_lab.py examples/reading.txt examples/listening.txt -o frequency.csv
python -m unittest -v
```

The CSV contains:

- `word`: normalized word form
- `frequency`: total occurrences in selected files
- `source_count`: number of files containing the form
- `sources`: filenames containing the form

Open it in Excel or another spreadsheet editor and sort/filter as needed.

## Scope

This first version counts surface word forms, not lemmas. For example, *walk*, *walked* and *walking* are distinct. Frequency is not an official CEFR level, exam requirement, or teaching-priority label. The examples are original teaching samples, not Cambridge exam content. Only provide text that you have permission to process; do not publish copyrighted exam material or identifiable student records.

## Next steps

- Optional lemmatization and stop-word filters
- Separate counts for reading, listening, speaking and writing
- User-provided CEFR and receptive/productive vocabulary annotations
- Exportable review lists and a teacher-friendly interface
