"""Unit tests for core vocabulary matching and cross-year vocab index builder."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = REPO_ROOT / "exams" / "tools"
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from build_vocab_index import build_index  # noqa: E402
from vocab_matcher import CoreMatch, CoreVocabIndex, normalize_headword  # noqa: E402


class TestVocabMatcher(unittest.TestCase):
    def setUp(self) -> None:
        self.words_path = FIXTURES_DIR / "mini_words.json"
        self.index = CoreVocabIndex.from_json_path(self.words_path)

    def test_exact_and_derivative_match(self) -> None:
        self.assertEqual(len(self.index), 8)

        primary = self.index.match("interpret")
        self.assertEqual(
            primary,
            CoreMatch(
                matched_core_word="interpret",
                core_unit="List 1 · Day 1",
                is_derivative=False,
            ),
        )

        deriv = self.index.match("interpretation")
        self.assertEqual(
            deriv,
            CoreMatch(
                matched_core_word="interpret",
                core_unit="List 1 · Day 1",
                is_derivative=True,
            ),
        )

        # Case, surrounding whitespace, and punctuation normalization.
        noisy = self.index.match('  “Interpret,”  ')
        self.assertEqual(noisy, primary)
        self.assertIsNone(self.index.match("  ...---  "))

    def test_primary_preferred_over_derivative_on_collision(self) -> None:
        entries = [
            {
                "id": 1,
                "list": 1,
                "day": 1,
                "word": "brevity",
                "pos": "n.",
                "meaning": "简洁",
                "derivatives": [{"word": "brief", "pos": "adj.", "meaning": "简短的"}],
            },
            {
                "id": 2,
                "list": 2,
                "day": 3,
                "word": "brief",
                "pos": "adj.",
                "meaning": "简短的",
                "derivatives": [],
            },
        ]
        idx = CoreVocabIndex.from_entries(entries)
        self.assertEqual(
            idx.match("brief"),
            CoreMatch(
                matched_core_word="brief",
                core_unit="List 2 · Day 3",
                is_derivative=False,
            ),
        )

    def test_inflection_and_irregular_match(self) -> None:
        cases = [
            ("interpreting", "interpret", "List 1 · Day 1"),
            ("interprets", "interpret", "List 1 · Day 1"),
            ("suppressed", "suppress", "List 1 · Day 1"),
            ("suppressing", "suppress", "List 1 · Day 1"),
            ("suppresses", "suppress", "List 1 · Day 1"),
            ("allocated", "allocate", "List 2 · Day 25"),
            ("allocating", "allocate", "List 2 · Day 25"),
            ("allocates", "allocate", "List 2 · Day 25"),
            ("mice", "mouse", "List 4 · Day 1"),
            ("written", "write", "List 4 · Day 2"),
            ("wrote", "write", "List 4 · Day 2"),
            ("chose", "choose", "List 4 · Day 3"),
            ("chosen", "choose", "List 4 · Day 3"),
        ]
        for surface, expected_word, expected_unit in cases:
            with self.subTest(surface=surface):
                match = self.index.match(surface)
                self.assertIsNotNone(match, f"Expected match for {surface!r}")
                assert match is not None
                self.assertEqual(match.matched_core_word, expected_word)
                self.assertEqual(match.core_unit, expected_unit)
                self.assertFalse(match.is_derivative)

    def test_double_consonant_and_y_rules_stay_accurate(self) -> None:
        entries = [
            {"id": 1, "list": 1, "day": 1, "word": "expel", "derivatives": []},
            {"id": 2, "list": 1, "day": 2, "word": "dismiss", "derivatives": []},
            {"id": 3, "list": 1, "day": 3, "word": "run", "derivatives": []},
            {"id": 4, "list": 1, "day": 4, "word": "study", "derivatives": []},
            {"id": 5, "list": 1, "day": 5, "word": "dismis", "derivatives": []},
            {"id": 6, "list": 1, "day": 6, "word": "suppres", "derivatives": []},
        ]
        idx = CoreVocabIndex.from_entries(entries)
        # Keep ss intact before attempting undoubling.
        self.assertEqual(idx.match("dismissed").matched_core_word, "dismiss")  # type: ignore[union-attr]
        # Allow undoubling when exact stem misses (expell -> expel, runn -> run).
        self.assertEqual(idx.match("expelled").matched_core_word, "expel")  # type: ignore[union-attr]
        self.assertEqual(idx.match("running").matched_core_word, "run")  # type: ignore[union-attr]
        # ies / ied -> y.
        self.assertEqual(idx.match("studies").matched_core_word, "study")  # type: ignore[union-attr]
        self.assertEqual(idx.match("studied").matched_core_word, "study")  # type: ignore[union-attr]
        # Standalone truncated misspelling is not erroneously preferred over exact ss form,
        # and trailing single s on ss words must not strip.
        self.assertEqual(idx.match("dismiss").matched_core_word, "dismiss")  # type: ignore[union-attr]

    def test_short_words_not_over_stemmed(self) -> None:
        for word in ("us", "his", "in", "as", "is"):
            with self.subTest(word=word):
                self.assertIsNone(self.index.match(word))

        # Even if short stem traps ("u", "hi", "a", "i") were present in the index,
        # short words and stopwords must never be stemmed or irregular-mapped.
        trap_entries = [
            {"id": 1, "list": 1, "day": 1, "word": "u", "derivatives": []},
            {"id": 2, "list": 1, "day": 2, "word": "hi", "derivatives": []},
            {"id": 3, "list": 1, "day": 3, "word": "a", "derivatives": []},
            {"id": 4, "list": 1, "day": 4, "word": "i", "derivatives": []},
            {"id": 5, "list": 1, "day": 5, "word": "man", "derivatives": []},
            {"id": 6, "list": 1, "day": 6, "word": "wa", "derivatives": []},
            {"id": 7, "list": 1, "day": 7, "word": "thi", "derivatives": []},
        ]
        trap_index = CoreVocabIndex.from_entries(trap_entries)
        for word in ("us", "his", "in", "as", "is", "was", "this", "men"):
            with self.subTest(trap_word=word):
                self.assertIsNone(trap_index.match(word))

    def test_collocation_no_partial_word_false_positive(self) -> None:
        self.assertIsNone(self.index.match("with no success", category="collocation"))
        self.assertIsNone(self.index.match("with no success"))
        self.assertIsNone(self.index.match("in all earnest", category="collocation"))
        self.assertIsNone(self.index.match("strike a balance between", category="writing_phrase"))

        phrase_entries = [
            {
                "id": 1,
                "list": 5,
                "day": 10,
                "word": "with no success",
                "derivatives": [],
            },
            {
                "id": 2,
                "list": 5,
                "day": 11,
                "word": "success",
                "derivatives": [],
            },
        ]
        phrase_index = CoreVocabIndex.from_entries(phrase_entries)
        self.assertEqual(
            phrase_index.match("  With   No Success! ", category="collocation"),
            CoreMatch(
                matched_core_word="with no success",
                core_unit="List 5 · Day 10",
                is_derivative=False,
            ),
        )
        # Single-word collocation/writing_phrase also forbids stemming.
        self.assertIsNone(phrase_index.match("successes", category="collocation"))
        self.assertIsNone(phrase_index.match("successes", category="writing_phrase"))


class TestBuildVocabIndex(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmpdir.name)
        self.data_dir = self.tmp / "data"
        self.data_dir.mkdir(parents=True)
        self.modern_path = self.data_dir / "2024.json"
        self.legacy_path = self.data_dir / "2004.json"
        shutil.copyfile(FIXTURES_DIR / "mini_exam_modern.json", self.modern_path)
        shutil.copyfile(FIXTURES_DIR / "mini_exam_legacy.json", self.legacy_path)
        self.words_path = FIXTURES_DIR / "mini_words.json"

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def test_build_vocab_index_aggregates_years_and_counts(self) -> None:
        out_path = self.tmp / "out" / "vocab_index.json"
        result = build_index(
            [self.modern_path, self.legacy_path],
            self.words_path,
            out_path=out_path,
            write_back=True,
        )

        self.assertTrue(out_path.exists())
        disk_result = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(result, disk_result)

        self.assertEqual(result["source_word_count"], 8)
        self.assertEqual(result["exam_years"], [2004, 2024])
        self.assertTrue(result["generated_at"].endswith("Z"))

        entries = result["entries"]
        keys = [e["key"] for e in entries]
        # Verify sorting: (-len(years), -occurrence_count, key)
        expected_order = sorted(
            entries,
            key=lambda e: (-len(e["years"]), -e["occurrence_count"], e["key"]),
        )
        self.assertEqual(keys, [e["key"] for e in expected_order])
        # Both cross-year entries appear first.
        self.assertEqual(keys[:2], ["interpret", "with no success"])

        by_key = {e["key"]: e for e in entries}

        interpret = by_key["interpret"]
        self.assertEqual(interpret["years"], [2004, 2024])
        self.assertEqual(interpret["occurrence_count"], 2)
        self.assertTrue(interpret["in_core_vocab"])
        self.assertEqual(interpret["matched_core_word"], "interpret")
        self.assertEqual(interpret["core_unit"], "List 1 · Day 1")
        self.assertEqual(len(interpret["items"]), 2)
        items_by_year = {item["year"]: item for item in interpret["items"]}
        self.assertIn("Early scholars had to interpret", items_by_year[2004]["sample_en"])
        self.assertIn("早期学者", items_by_year[2004]["sample_zh"])
        self.assertIn("Equally revealing is the disciplined habit", items_by_year[2024]["sample_en"])
        self.assertIn("同样发人深省", items_by_year[2024]["sample_zh"])

        with_no_success = by_key["with no success"]
        self.assertEqual(with_no_success["years"], [2004, 2024])
        self.assertEqual(with_no_success["occurrence_count"], 2)
        self.assertFalse(with_no_success["in_core_vocab"])
        self.assertIsNone(with_no_success["matched_core_word"])
        self.assertIsNone(with_no_success["core_unit"])

        # Empty sentence_ids handled gracefully (2024-V007).
        strike = by_key[normalize_headword("strike a balance between")]
        self.assertEqual(strike["items"][0]["sentence_ids"], [])
        self.assertEqual(strike["items"][0]["sample_en"], "")
        self.assertEqual(strike["items"][0]["sample_zh"], "")

        # Verify write_back updated exam JSON files.
        modern_updated = json.loads(self.modern_path.read_text(encoding="utf-8"))
        modern_vocab = {v["id"]: v for v in modern_updated["vocab"]}
        self.assertTrue(modern_vocab["2024-V001"]["in_core_vocab"])
        self.assertEqual(modern_vocab["2024-V001"]["matched_core_word"], "suppress")
        self.assertEqual(modern_vocab["2024-V001"]["core_unit"], "List 1 · Day 1")
        self.assertFalse(modern_vocab["2024-V002"]["in_core_vocab"])
        self.assertIsNone(modern_vocab["2024-V002"]["matched_core_word"])
        self.assertIsNone(modern_vocab["2024-V002"]["core_unit"])

        legacy_updated = json.loads(self.legacy_path.read_text(encoding="utf-8"))
        legacy_vocab = {v["id"]: v for v in legacy_updated["vocab"]}
        self.assertTrue(legacy_vocab["2004-V002"]["in_core_vocab"])
        self.assertEqual(legacy_vocab["2004-V002"]["matched_core_word"], "allocate")
        self.assertEqual(legacy_vocab["2004-V002"]["core_unit"], "List 2 · Day 25")

    def test_category_prefers_rare_meaning_and_cli_runs(self) -> None:
        # Modify 2004 "interpret" to rare_meaning to test rare_meaning precedence.
        legacy = json.loads(self.legacy_path.read_text(encoding="utf-8"))
        legacy["vocab"][0]["category"] = "rare_meaning"
        self.legacy_path.write_text(json.dumps(legacy, ensure_ascii=False, indent=2), encoding="utf-8")

        out_path = self.tmp / "cli_vocab_index.json"
        script = TOOLS_DIR / "build_vocab_index.py"
        res = subprocess.run(
            [
                sys.executable,
                str(script),
                "--data-dir",
                str(self.data_dir),
                "--words-json",
                str(self.words_path),
                "--out",
                str(out_path),
                "--write-back",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        data = json.loads(out_path.read_text(encoding="utf-8"))
        by_key = {e["key"]: e for e in data["entries"]}
        self.assertEqual(by_key["interpret"]["category"], "rare_meaning")


if __name__ == "__main__":
    unittest.main()
