import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from vocab_lab import analyze, coverage_report, search_forms, tokenize, write_csv
from lemma import normalize


class VocabularyTests(unittest.TestCase):
    def test_normalizes_case_and_curly_apostrophes(self):
        self.assertEqual(tokenize("We’re ready. WE'RE ready!"), ["we're", "ready", "we're", "ready"])

    def test_totals_and_source_counts(self):
        with tempfile.TemporaryDirectory() as root:
            a = Path(root) / "reading.txt"
            b = Path(root) / "listening.txt"
            a.write_text("A lake, a path.", encoding="utf-8")
            b.write_text("A path by the lake.", encoding="utf-8")
            rows = analyze([a, b])
            self.assertEqual(rows[0], {"word": "a", "frequency": 3, "reading_frequency": 0, "listening_frequency": 0, "source_count": 2, "sources": "listening.txt;reading.txt", "word_forms": "a:3"})
            self.assertEqual([r["word"] for r in rows[:3]], ["a", "lake", "path"])

    def test_csv_header_and_unicode(self):
        with tempfile.TemporaryDirectory() as root:
            output = Path(root) / "result.csv"
            rows = [{"word": "school", "frequency": 3, "reading_frequency": 1, "listening_frequency": 2, "source_count": 1, "sources": "示例.txt", "word_forms": "school:3"}]
            write_csv(rows, output)
            with output.open(encoding="utf-8-sig", newline="") as file:
                row = next(csv.DictReader(file))
                self.assertEqual(row["sources"], "示例.txt")
                self.assertEqual((row["reading_frequency"], row["listening_frequency"]), ("1", "2"))

    def test_classified_counts_and_multiple_files(self):
        with tempfile.TemporaryDirectory() as root:
            r1 = Path(root) / "reading1.txt"
            r2 = Path(root) / "reading2.txt"
            l1 = Path(root) / "listening.txt"
            r1.write_text("A museum and a park.", encoding="utf-8")
            r2.write_text("A museum.", encoding="utf-8")
            l1.write_text("A school and a park.", encoding="utf-8")
            rows = {row["word"]: row for row in analyze(reading=[r1, r2], listening=[l1])}
            self.assertEqual((rows["museum"]["reading_frequency"], rows["museum"]["listening_frequency"]), (2, 0))
            self.assertEqual((rows["school"]["reading_frequency"], rows["school"]["listening_frequency"]), (0, 1))
            self.assertEqual((rows["park"]["reading_frequency"], rows["park"]["listening_frequency"]), (1, 1))
            self.assertEqual(rows["a"]["source_count"], 3)
            for row in rows.values():
                self.assertEqual(row["frequency"], row["reading_frequency"] + row["listening_frequency"])

    def test_duplicate_input_and_conflicting_classification(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "text.txt"
            path.write_text("school", encoding="utf-8")
            self.assertEqual(analyze(reading=[path, path])[0]["frequency"], 1)
            with self.assertRaisesRegex(ValueError, "both reading and listening"):
                analyze(reading=[path], listening=[path])
            with self.assertRaisesRegex(ValueError, "not both"):
                analyze([path], reading=[path])

    def test_distinct_files_with_same_name(self):
        with tempfile.TemporaryDirectory() as root:
            a = Path(root) / "a" / "text.txt"
            b = Path(root) / "b" / "text.txt"
            a.parent.mkdir()
            b.parent.mkdir()
            for path in (a, b):
                path.write_text("school", encoding="utf-8")
            row = analyze(reading=[a], listening=[b])[0]
            self.assertEqual(row["source_count"], 2)

    def test_cli_classified_mode_and_legacy_mode(self):
        with tempfile.TemporaryDirectory() as root:
            output = Path(root) / "out.csv"
            program = Path(__file__).with_name("vocab_lab.py")
            examples = program.parent / "examples"
            reading = examples / "reading.txt"
            listening = examples / "listening.txt"
            subprocess.run([sys.executable, str(program), "--reading", str(reading), "--listening", str(listening),
                            "-o", str(output)], check=True, capture_output=True)
            with output.open(encoding="utf-8-sig", newline="") as file:
                rows = {row["word"]: row for row in csv.DictReader(file)}
            self.assertEqual((rows["museum"]["reading_frequency"], rows["museum"]["listening_frequency"]), ("2", "0"))
            self.assertEqual((rows["school"]["reading_frequency"], rows["school"]["listening_frequency"]), ("0", "2"))
            self.assertEqual((rows["saturday"]["reading_frequency"], rows["saturday"]["listening_frequency"]), ("1", "1"))
            subprocess.run([sys.executable, str(program), str(reading), str(listening), "-o", str(output)],
                           check=True, capture_output=True)
            with output.open(encoding="utf-8-sig", newline="") as file:
                rows = {row["word"]: row for row in csv.DictReader(file)}
            self.assertEqual((rows["museum"]["frequency"], rows["museum"]["reading_frequency"]), ("2", "0"))

    def test_known_regular_and_irregular_families(self):
        expected = {
            "walks": "walk", "walked": "walk", "walking": "walk",
            "studied": "study", "studies": "study", "stopped": "stop",
            "travelling": "travel", "went": "go", "gone": "go",
            "children": "child", "classes": "class", "took": "take",
        }
        self.assertEqual({word: normalize(word) for word in expected}, expected)

    def test_ket_classroom_regular_verbs(self):
        for form, base in {"borrowed": "borrow", "brushes": "brush", "dropped": "drop",
                           "tidied": "tidy", "worrying": "worry", "skated": "skate",
                           "collected": "collect", "crosses": "cross",
                           "rained": "rain", "snowing": "snow", "watered": "water"}.items():
            self.assertEqual(normalize(form), base)
        self.assertEqual(normalize("painting"), "painting")

    def test_pet_classroom_regular_verbs(self):
        for form, base in {"applied": "apply", "admitting": "admit", "preferred": "prefer",
                           "organized": "organise", "organising": "organise",
                           "apologized": "apologise", "recommended": "recommend",
                           "encouraging": "encourage", "canceled": "cancel",
                           "cancelled": "cancel", "labeling": "label", "labelled": "label", "practiced": "practise", "practising": "practise"}.items():
            self.assertEqual(normalize(form), base)
        self.assertEqual(normalize("training"), "training")

    def test_extended_irregular_verbs(self):
        for form, base in {"broke": "break", "broken": "break", "blew": "blow",
                           "blown": "blow", "fed": "feed", "held": "hold", "stole": "steal",
                           "stolen": "steal", "spelt": "spell", "woke": "wake",
                           "woken": "wake", "lain": "lie", "laid": "lay",
                           "sets": "set", "spreading": "spread", "tore": "tear", "sought": "seek"}.items():
            self.assertEqual(normalize(form), base)
        self.assertEqual(normalize("lay"), "lay")
        self.assertEqual(normalize("shot"), "shot")

    def test_nouns_and_adjective_degrees(self):
        for form, base in {"babies": "baby", "knives": "knife", "tomatoes": "tomato",
                           "geese": "goose", "bigger": "big", "busiest": "busy",
                           "happier": "happy", "thinnest": "thin", "worst": "bad",
                           "scarfs": "scarf", "scarves": "scarf", "roofs": "roof",
                           "suitcases": "suitcase", "safest": "safe", "wider": "wide"}.items():
            self.assertEqual(normalize(form), base)
        for form in ("leaves", "lives", "better", "people", "further"):
            self.assertEqual(normalize(form), form)

    def test_coverage_report_cli(self):
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / "text.txt"
            output = Path(root) / "coverage.csv"
            p.write_text("walk walked saw quokka quokka", encoding="utf-8")
            rows = {r["word"]: r for r in coverage_report([p])}
            self.assertEqual(set(rows), {"saw", "quokka"})
            self.assertEqual(rows["saw"]["coverage_status"], "ambiguous")
            self.assertEqual(rows["quokka"]["frequency"], 2)
            subprocess.run([sys.executable, str(Path(__file__).with_name("vocab_lab.py")),
                            str(p), "--coverage", "-o", str(output)], check=True, capture_output=True)
            with output.open(encoding="utf-8-sig", newline="") as file:
                actual = {r["word"]: r for r in csv.DictReader(file)}
            self.assertEqual(actual["quokka"]["coverage_status"], "unlisted")
            self.assertEqual(actual["quokka"]["frequency"], "2")

    def test_ambiguous_and_unknown_forms_stay_intact(self):
        for word in ("saw", "left", "news", "physics", "lives", "flourishing", "series", "reading",
                     "tears", "setting", "waters", "practice", "practices"):
            self.assertEqual(normalize(word), word)

    def test_grouping_preserves_counts_by_skill_and_original_form(self):
        with tempfile.TemporaryDirectory() as root:
            r = Path(root) / "reading.txt"
            l = Path(root) / "listening.txt"
            r.write_text("Walk walks walked. The museum has children.", encoding="utf-8")
            l.write_text("Walking walked walks. A child went.", encoding="utf-8")
            rows = {row["word"]: row for row in analyze(reading=[r], listening=[l], lemmatize=True)}
            self.assertEqual(rows["walk"]["frequency"], 6)
            self.assertEqual((rows["walk"]["reading_frequency"], rows["walk"]["listening_frequency"]), (3, 3))
            self.assertEqual(rows["walk"]["word_forms"], "walk:1;walked:2;walking:1;walks:2")
            self.assertEqual(rows["walk"]["sources"], "listening.txt;reading.txt")
            self.assertEqual(rows["child"]["frequency"], 2)
            self.assertEqual(rows["go"]["word_forms"], "went:1")
            self.assertNotIn("walked", rows)
            self.assertEqual(sum(row["frequency"] for row in rows.values()), len(tokenize(r.read_text())) + len(tokenize(l.read_text())))
            self.assertIn("walked", {row["word"] for row in analyze(reading=[r], listening=[l])})

    def test_cli_lemmatize_flag(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "input.txt"
            output = Path(root) / "out.csv"
            path.write_text("walk walks walked walking went gone", encoding="utf-8")
            program = Path(__file__).with_name("vocab_lab.py")
            subprocess.run([sys.executable, str(program), "--reading", str(path), "--lemmatize", "-o", str(output)],
                           check=True, capture_output=True)
            with output.open(encoding="utf-8-sig", newline="") as file:
                rows = {row["word"]: row for row in csv.DictReader(file)}
            self.assertEqual(rows["walk"]["frequency"], "4")
            self.assertEqual(rows["go"]["word_forms"], "gone:1;went:1")

    def test_search_shows_only_observed_family_forms_with_skill_counts(self):
        with tempfile.TemporaryDirectory() as root:
            r = Path(root) / "reading.txt"
            l = Path(root) / "listening.txt"
            r.write_text("Walk walked walked. A sidewalk.", encoding="utf-8")
            l.write_text("Walking walked. A walker.", encoding="utf-8")
            base, rows = search_forms("WALK", reading=[r], listening=[l])
            by_form = {row["word_form"]: row for row in rows}
            self.assertEqual(base, "walk")
            self.assertEqual(set(by_form), {"walk", "walked", "walking"})
            self.assertEqual(by_form["walked"], {
                "lemma": "walk", "word_form": "walked", "match_status": "known", "frequency": 3,
                "reading_frequency": 2, "listening_frequency": 1,
                "source_count": 2, "sources": "listening.txt;reading.txt",
            })
            self.assertEqual(search_forms("walked", reading=[r], listening=[l]), (base, rows))

    def test_search_handles_irregular_absent_base(self):
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / "text.txt"
            p.write_text("Went gone gone. A goal.", encoding="utf-8")
            base, rows = search_forms("go", [p])
            self.assertEqual(base, "go")
            self.assertEqual([row["word_form"] for row in rows], ["gone", "went"])
            self.assertEqual(sum(row["frequency"] for row in rows), 3)

    def test_search_flags_ambiguous_candidates_and_preserves_unknown_words(self):
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / "text.txt"
            p.write_text("saw sees news artist artists", encoding="utf-8")
            self.assertEqual([r["word_form"] for r in search_forms("artist", [p])[1]], ["artist"])
            see_rows = {row["word_form"]: row["match_status"] for row in search_forms("see", [p])[1]}
            self.assertEqual(see_rows, {"saw": "ambiguous", "sees": "known"})
            self.assertEqual([r["word_form"] for r in search_forms("saw", [p])[1]], ["saw"])
            self.assertEqual(search_forms("museum", [p]), ("museum", []))
            with self.assertRaisesRegex(ValueError, "single English word"):
                search_forms("go home", [p])

    def test_search_cli_outputs_csv_and_handles_no_matches(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            p = root / "reading.txt"
            p.write_text("Walk walked walks.", encoding="utf-8")
            program = Path(__file__).with_name("vocab_lab.py")
            done = subprocess.run([sys.executable, str(program), "--reading", str(p), "--search", "walk"],
                                  check=True, capture_output=True, text=True, cwd=root)
            self.assertIn("walk: 3 observed form(s), 3 total occurrence(s).", done.stdout)
            with (root / "word_search.csv").open(encoding="utf-8-sig", newline="") as file:
                rows = list(csv.DictReader(file))
            self.assertEqual({row["word_form"] for row in rows}, {"walk", "walked", "walks"})
            done = subprocess.run([sys.executable, str(program), "--reading", str(p), "--search", "school"],
                                  check=True, capture_output=True, text=True, cwd=root)
            self.assertIn("No matching forms", done.stdout)
            with (root / "word_search.csv").open(encoding="utf-8-sig", newline="") as file:
                reader = csv.DictReader(file)
                self.assertIn("word_form", reader.fieldnames)
                self.assertEqual(list(reader), [])

    def test_empty_text(self):
        self.assertEqual(tokenize("123!?"), [])


if __name__ == "__main__":
    unittest.main()
