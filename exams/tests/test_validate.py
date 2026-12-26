"""Unit tests for exams/tools/validate.py."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
FIXTURES_DIR = TESTS_DIR / "fixtures"
TOOLS_DIR = TESTS_DIR.parent / "tools"
VALIDATE_SCRIPT = TOOLS_DIR / "validate.py"

if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from png_utils import write_png  # noqa: E402
from validate import (  # noqa: E402
    WATERMARK_BLACKLIST,
    ValidationResult,
    validate_exam,
    validate_grammar_bank,
)


def _load_fixture(name: str) -> dict:
    return json.loads((FIXTURES_DIR / name).read_text(encoding="utf-8"))


def _make_base_dir_with_png(tmp: str) -> Path:
    base_dir = Path(tmp)
    img_path = base_dir / "assets" / "mini" / "writing_b.png"
    write_png(img_path, 1, 1, [b"\x10\x20\x30\xff"])
    return base_dir


class TestValidateGrammarBank(unittest.TestCase):
    def test_mini_grammar_bank_passes(self) -> None:
        bank = _load_fixture("mini_grammar_bank.json")
        res = validate_grammar_bank(bank)
        self.assertIsInstance(res, ValidationResult)
        self.assertTrue(res.ok, res.errors)
        self.assertEqual(res.warnings, [])

    def test_grammar_bank_catches_invalid_fields(self) -> None:
        bank = _load_fixture("mini_grammar_bank.json")
        bank["version"] = "2.0"
        bank["cards"][0]["category"] = "未知类别"
        bank["cards"][0]["comparison_table"]["rows"][0].append("extra_col")
        bank["cards"][1]["id"] = bank["cards"][0]["id"]
        bank["cards"][1]["mini_exercises"][0]["explanation"] = "   "

        res = validate_grammar_bank(bank)
        self.assertFalse(res.ok)
        joined = "\n".join(res.errors)
        self.assertIn("version", joined)
        self.assertIn("category", joined)
        self.assertIn("column", joined.lower())
        self.assertIn("duplicate", joined.lower())
        self.assertIn("explanation", joined)


class TestValidateExam(unittest.TestCase):
    def test_valid_modern_and_legacy_fixtures_pass(self) -> None:
        bank = _load_fixture("mini_grammar_bank.json")
        modern = _load_fixture("mini_exam_modern.json")
        legacy = _load_fixture("mini_exam_legacy.json")

        with tempfile.TemporaryDirectory() as tmp:
            base_dir = _make_base_dir_with_png(tmp)
            modern_res = validate_exam(modern, bank, base_dir)
            legacy_res = validate_exam(legacy, bank, base_dir)

        self.assertTrue(modern_res.ok, modern_res.errors)
        self.assertEqual(modern_res.warnings, [])
        self.assertTrue(legacy_res.ok, legacy_res.errors)
        self.assertEqual(legacy_res.warnings, [])

    def test_syntax_segments_mismatch_reports_char_offset(self) -> None:
        bank = _load_fixture("mini_grammar_bank.json")
        exam = _load_fixture("mini_exam_modern.json")

        # Insert double space in a reading sentence
        sent_double = exam["sections"][1]["paragraphs"][0]["sentences"][0]
        sent_double["en"] = sent_double["en"].replace("often draw", "often  draw", 1)

        # Replace curly apostrophe with ASCII apostrophe in another sentence
        sent_quote = exam["sections"][1]["paragraphs"][1]["sentences"][0]
        sent_quote["en"] = "Equally revealing isn’t simple."
        sent_quote["syntax_segments"] = [
            {"text": "Equally revealing isn't simple.", "role": "plain"}
        ]

        with tempfile.TemporaryDirectory() as tmp:
            base_dir = _make_base_dir_with_png(tmp)
            res = validate_exam(exam, bank, base_dir)

        self.assertFalse(res.ok)
        mismatch_errors = [e for e in res.errors if "offset=" in e]
        self.assertGreaterEqual(len(mismatch_errors), 2, res.errors)
        self.assertTrue(any("often  draw" in e or "often draw" in e for e in mismatch_errors), mismatch_errors)
        self.assertTrue(any("isn’t" in e or "isn't" in e for e in mismatch_errors), mismatch_errors)

    def test_dangling_refs_and_answer_mismatch_caught(self) -> None:
        bank = _load_fixture("mini_grammar_bank.json")
        exam = _load_fixture("mini_exam_modern.json")

        # Bad grammar_tag
        exam["sections"][1]["paragraphs"][1]["sentences"][0]["grammar_tags"].append(
            "nonexistent_grammar_card"
        )
        # Bad vocab_ref on sentence
        exam["sections"][1]["paragraphs"][0]["sentences"][0]["vocab_refs"].append(
            {"vocab_id": "2024-V999", "surface": "ghost"}
        )
        # Bad evidence_sentence_ids on question
        exam["sections"][1]["questions"][0]["evidence_sentence_ids"].append(
            "2024-MISSING-S99"
        )
        # Mismatched answer_summary
        exam["answer_summary"]["3"] = "D"
        # Bad vocab_refs on writing task
        exam["sections"][4]["writing_task"]["vocab_refs"].append("2024-V888")
        # Bad sentence_id in vocab entry
        exam["vocab"][0]["sentence_ids"].append("2024-NO-SUCH-SENT")

        with tempfile.TemporaryDirectory() as tmp:
            base_dir = _make_base_dir_with_png(tmp)
            res = validate_exam(exam, bank, base_dir)

        self.assertFalse(res.ok)
        joined = "\n".join(res.errors)
        self.assertIn("nonexistent_grammar_card", joined)
        self.assertIn("2024-V999", joined)
        self.assertIn("2024-MISSING-S99", joined)
        self.assertIn("answer_summary", joined)
        self.assertIn("2024-V888", joined)
        self.assertIn("2024-NO-SUCH-SENT", joined)

    def test_watermark_blacklist_caught(self) -> None:
        bank = _load_fixture("mini_grammar_bank.json")
        exam = _load_fixture("mini_exam_modern.json")

        # Ensure source_pdf contains watermark terms and is ignored
        exam["source_pdf"] = "真题/南山 小菊花 绝密 微信扫码 ANSWER SHEET.pdf"
        with tempfile.TemporaryDirectory() as tmp:
            base_dir = _make_base_dir_with_png(tmp)
            clean_res = validate_exam(exam, bank, base_dir)
        self.assertTrue(clean_res.ok, clean_res.errors)

        # Inject watermark terms into zh and note fields
        exam["sections"][0]["paragraphs"][0]["sentences"][0]["zh"] += " 南山"
        exam["sections"][0]["paragraphs"][0]["sentences"][0]["syntax_segments"][0]["note"] = "微信扫码获取"
        exam["vocab"][0]["note"] += " 绝密"

        with tempfile.TemporaryDirectory() as tmp:
            base_dir = _make_base_dir_with_png(tmp)
            res = validate_exam(exam, bank, base_dir)

        self.assertFalse(res.ok)
        joined = "\n".join(res.errors)
        for term in ("南山", "微信扫码", "绝密"):
            self.assertIn(term, joined)
        # Ensure source_pdf itself was never reported
        self.assertNotIn("source_pdf", joined)
        self.assertIn("南山", WATERMARK_BLACKLIST)

    def test_missing_answers_strict_vs_draft_mode(self) -> None:
        bank = _load_fixture("mini_grammar_bank.json")
        exam = _load_fixture("mini_exam_modern.json")

        exam["answer_source"] = "missing_in_pdf"
        exam["answer_summary"]["1"] = None

        # Make cloze sentence 1 unanswered and align syntax_segments with en_with_blanks
        cl_s1 = exam["sections"][0]["paragraphs"][0]["sentences"][0]
        cl_s1["en_filled"] = None
        cl_s1["syntax_segments"] = [
            {"text": cl_s1["en_with_blanks"], "role": "plain"}
        ]

        # Make cloze question 1 unanswered with all options is_correct=False and error_type=None
        q1 = exam["sections"][0]["questions"][0]
        q1["correct_answer"] = None
        for opt in q1["options"]:
            opt["is_correct"] = False
            opt["error_type"] = None

        # Make translation item official_zh=None
        tr_item = exam["sections"][3]["translation_items"][0]
        tr_item["official_zh"] = None

        with tempfile.TemporaryDirectory() as tmp:
            base_dir = _make_base_dir_with_png(tmp)
            strict_res = validate_exam(exam, bank, base_dir, allow_missing_answers=False)
            draft_res = validate_exam(exam, bank, base_dir, allow_missing_answers=True)

        self.assertFalse(strict_res.ok)
        strict_joined = "\n".join(strict_res.errors)
        self.assertIn("missing_in_pdf", strict_joined)

        self.assertTrue(draft_res.ok, draft_res.errors)
        self.assertGreaterEqual(len(draft_res.warnings), 4, draft_res.warnings)

        # In draft mode, syntax_segments mismatch against en_with_blanks MUST still fail
        bad_draft = copy.deepcopy(exam)
        bad_draft["sections"][0]["paragraphs"][0]["sentences"][0]["syntax_segments"] = [
            {"text": "Wrong blank sentence text.", "role": "plain"}
        ]
        with tempfile.TemporaryDirectory() as tmp:
            base_dir = _make_base_dir_with_png(tmp)
            bad_res = validate_exam(bad_draft, bank, base_dir, allow_missing_answers=True)
        self.assertFalse(bad_res.ok)
        self.assertTrue(any("offset=" in e for e in bad_res.errors), bad_res.errors)

    def test_essay_word_count_and_missing_image_caught(self) -> None:
        bank = _load_fixture("mini_grammar_bank.json")
        exam = _load_fixture("mini_exam_modern.json")

        # 40-word Part A essay (below min 80) and wrong content_origin
        wa = exam["sections"][4]["writing_task"]
        forty_words = " ".join(f"word{i}" for i in range(1, 41))
        wa["model_essay"]["content_origin"] = "copied_from_pdf"
        wa["model_essay"]["word_count"] = 40
        wa["model_essay"]["paragraphs"] = [
            {
                "en": forty_words,
                "zh": "测试正文。",
                "role": "body",
                "highlights": [],
                "frame_pattern": None,
            }
        ]

        # Missing image path on writing_b
        wb = exam["sections"][5]["writing_task"]
        wb["images"].append(
            {
                "path": "assets/mini/does_not_exist.png",
                "caption": "missing",
                "alt_text": "missing",
            }
        )
        # Corrupt non-PNG bytes at existing path
        wb["images"][0]["path"] = "assets/mini/corrupt.png"

        with tempfile.TemporaryDirectory() as tmp:
            base_dir = _make_base_dir_with_png(tmp)
            (base_dir / "assets" / "mini" / "corrupt.png").write_bytes(b"not a valid png file!")
            res = validate_exam(exam, bank, base_dir)

        self.assertFalse(res.ok)
        joined = "\n".join(res.errors)
        self.assertIn("authored_model_essay", joined)
        self.assertIn("40", joined)
        self.assertIn("does_not_exist.png", joined)
        self.assertIn("corrupt.png", joined)

    def test_complex_sentence_requires_full_analysis(self) -> None:
        bank = _load_fixture("mini_grammar_bank.json")
        exam = _load_fixture("mini_exam_modern.json")

        s = exam["sections"][1]["paragraphs"][1]["sentences"][0]
        self.assertTrue(s["is_complex"])
        s["literal_zh"] = ""
        s["syntax_outline"] = None
        s["grammar_notes"] = []
        s["grammar_tags"] = []

        with tempfile.TemporaryDirectory() as tmp:
            base_dir = _make_base_dir_with_png(tmp)
            res = validate_exam(exam, bank, base_dir)

        self.assertFalse(res.ok)
        joined = "\n".join(res.errors)
        self.assertIn("literal_zh", joined)
        self.assertIn("syntax_outline", joined)
        self.assertIn("grammar_notes", joined)
        self.assertIn("grammar_tags", joined)

    def test_cloze_requires_all_four_options_analyzed(self) -> None:
        bank = _load_fixture("mini_grammar_bank.json")
        exam = _load_fixture("mini_exam_modern.json")

        q1 = exam["sections"][0]["questions"][0]
        q1["options"][0]["analysis"] = "  "
        q1["options"][2]["error_type"] = None

        with tempfile.TemporaryDirectory() as tmp:
            base_dir = _make_base_dir_with_png(tmp)
            res = validate_exam(exam, bank, base_dir)

        self.assertFalse(res.ok)
        joined = "\n".join(res.errors)
        self.assertIn("analysis", joined)
        self.assertIn("error_type", joined)

    def test_question_no_gap_and_external_verified_note(self) -> None:
        bank = _load_fixture("mini_grammar_bank.json")
        exam = _load_fixture("mini_exam_modern.json")

        exam["answer_source"] = "external_verified"
        exam["answer_reference_note"] = None
        # Create a gap in question_no: 7 -> 9
        exam["sections"][5]["writing_task"]["question_no"] = 9

        with tempfile.TemporaryDirectory() as tmp:
            base_dir = _make_base_dir_with_png(tmp)
            res = validate_exam(exam, bank, base_dir)

        self.assertFalse(res.ok)
        joined = "\n".join(res.errors)
        self.assertIn("answer_reference_note", joined)
        self.assertIn("8", joined)

    def test_cli_exit_codes_and_modes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base_dir = _make_base_dir_with_png(tmp)
            exam_path = base_dir / "data" / "2024.json"
            exam_path.parent.mkdir(parents=True, exist_ok=True)
            exam = _load_fixture("mini_exam_modern.json")
            exam_path.write_text(json.dumps(exam, ensure_ascii=False), encoding="utf-8")

            ok_proc = subprocess.run(
                [
                    sys.executable,
                    str(VALIDATE_SCRIPT),
                    "--exam",
                    str(exam_path),
                    "--bank",
                    str(FIXTURES_DIR / "mini_grammar_bank.json"),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(ok_proc.returncode, 0, ok_proc.stdout + ok_proc.stderr)
            self.assertIn("OK:", ok_proc.stdout)

            bank_proc = subprocess.run(
                [
                    sys.executable,
                    str(VALIDATE_SCRIPT),
                    "--bank-only",
                    "--bank",
                    str(FIXTURES_DIR / "mini_grammar_bank.json"),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(bank_proc.returncode, 0, bank_proc.stdout + bank_proc.stderr)
            self.assertIn("OK:", bank_proc.stdout)

            # Fail strict mode, pass draft mode with --allow-missing-answers
            exam["answer_source"] = "missing_in_pdf"
            exam["answer_summary"]["1"] = None
            q1 = exam["sections"][0]["questions"][0]
            q1["correct_answer"] = None
            for opt in q1["options"]:
                opt["is_correct"] = False
                opt["error_type"] = None
            exam_path.write_text(json.dumps(exam, ensure_ascii=False), encoding="utf-8")

            strict_proc = subprocess.run(
                [
                    sys.executable,
                    str(VALIDATE_SCRIPT),
                    "--exam",
                    str(exam_path),
                    "--bank",
                    str(FIXTURES_DIR / "mini_grammar_bank.json"),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(strict_proc.returncode, 1)
            self.assertIn("[ERROR]", strict_proc.stdout)

            draft_proc = subprocess.run(
                [
                    sys.executable,
                    str(VALIDATE_SCRIPT),
                    "--exam",
                    str(exam_path),
                    "--bank",
                    str(FIXTURES_DIR / "mini_grammar_bank.json"),
                    "--allow-missing-answers",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(draft_proc.returncode, 0, draft_proc.stdout + draft_proc.stderr)
            self.assertIn("[WARN]", draft_proc.stdout)
            self.assertIn("OK:", draft_proc.stdout)


if __name__ == "__main__":
    unittest.main()
