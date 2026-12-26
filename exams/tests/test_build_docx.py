"""Unit tests for exams/tools/build_docx.mjs."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
FIXTURES_DIR = TESTS_DIR / "fixtures"
TOOLS_DIR = TESTS_DIR.parent / "tools"
BUILD_DOCX_SCRIPT = TOOLS_DIR / "build_docx.mjs"

if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from build_vocab_index import build_index  # noqa: E402
from png_utils import write_png  # noqa: E402

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _load_fixture(name: str) -> dict:
    return json.loads((FIXTURES_DIR / name).read_text(encoding="utf-8"))


def _make_base_dir_with_png(root: Path, width: int = 1, height: int = 1) -> Path:
    img_path = root / "assets" / "mini" / "writing_b.png"
    pixels = [b"\x20\x60\xa0\xff" * width for _ in range(height)]
    write_png(img_path, width, height, pixels)
    return root


def _extract_docx_text(docx_path: Path) -> str:
    with zipfile.ZipFile(docx_path, "r") as zf:
        xml_bytes = zf.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    parts: list[str] = []
    for elem in root.iter(f"{{{W_NS}}}t"):
        if elem.text:
            parts.append(elem.text)
    return "".join(parts)


def _assert_valid_ooxml(testcase: unittest.TestCase, docx_path: Path) -> list[str]:
    testcase.assertTrue(docx_path.is_file(), f"Expected docx file at {docx_path}")
    with zipfile.ZipFile(docx_path, "r") as zf:
        names = zf.namelist()
        testcase.assertIn("[Content_Types].xml", names)
        testcase.assertIn("word/document.xml", names)
        ET.fromstring(zf.read("[Content_Types].xml"))
        ET.fromstring(zf.read("word/document.xml"))
        return names


def _run_node(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["node", str(BUILD_DOCX_SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


class TestBuildDocx(unittest.TestCase):
    def test_single_year_modern_docx_valid_ooxml_and_embeds_image(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_base_dir_with_png(root, width=800, height=400)
            exam_path = root / "data" / "2024.json"
            exam_path.parent.mkdir(parents=True, exist_ok=True)
            exam_path.write_text(
                (FIXTURES_DIR / "mini_exam_modern.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            bank_path = FIXTURES_DIR / "mini_grammar_bank.json"
            out_path = root / "out" / "2024_英语一全卷精析.docx"

            proc = _run_node([
                "--mode", "exam",
                "--exam", str(exam_path),
                "--bank", str(bank_path),
                "--out", str(out_path),
            ])
            self.assertEqual(proc.returncode, 0, msg=f"stderr: {proc.stderr}\nstdout: {proc.stdout}")

            names = _assert_valid_ooxml(self, out_path)
            media_files = [n for n in names if n.startswith("word/media/")]
            self.assertGreaterEqual(len(media_files), 1, f"Expected embedded image in word/media/, got {names}")

            with zipfile.ZipFile(out_path, "r") as zf:
                doc_xml = zf.read("word/document.xml").decode("utf-8")
                root_el = ET.fromstring(doc_xml)
                # Verify A4 page dimensions in twips (11906 x 16838)
                pg_sz = root_el.find(f".//{{{W_NS}}}pgSz")
                self.assertIsNotNone(pg_sz)
                self.assertEqual(pg_sz.get(f"{{{W_NS}}}w"), "11906")
                self.assertEqual(pg_sz.get(f"{{{W_NS}}}h"), "16838")

                # Verify proportional scaling of 800x400 image (width <= 540 pt/px, ratio ~2:1)
                wp_ns = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
                extent = root_el.find(f".//{{{wp_ns}}}extent")
                self.assertIsNotNone(extent)
                cx = int(extent.get("cx"))
                cy = int(extent.get("cy"))
                self.assertGreater(cx, 0)
                self.assertGreater(cy, 0)
                self.assertAlmostEqual(cx / cy, 2.0, delta=0.05)

                # Verify header and footer XML exist with PAGE / NUMPAGES fields
                header_files = [n for n in names if n.startswith("word/header") and n.endswith(".xml")]
                footer_files = [n for n in names if n.startswith("word/footer") and n.endswith(".xml")]
                self.assertGreaterEqual(len(header_files), 1)
                self.assertGreaterEqual(len(footer_files), 1)
                footer_xml = zf.read(footer_files[0]).decode("utf-8")
                self.assertIn("PAGE", footer_xml)
                self.assertIn("NUMPAGES", footer_xml)

            text = _extract_docx_text(out_path)
            self.assertIn("考情速览", text)
            self.assertIn("答案速查", text)
            self.assertIn("表语前置全部倒装", text)
            self.assertIn("否定副词部分倒装", text)  # comparison table row
            self.assertIn("熟词僻义", text)
            self.assertIn("固定搭配", text)
            self.assertIn("写作亮点", text)
            self.assertIn("原创参考范文", text)
            self.assertIn("The bar chart illustrates a notable shift", text)
            self.assertIn("Equally revealing is the disciplined habit", text)

    def test_single_year_legacy_docx_valid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exam_path = root / "data" / "2004.json"
            exam_path.parent.mkdir(parents=True, exist_ok=True)
            exam_path.write_text(
                (FIXTURES_DIR / "mini_exam_legacy.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            bank_path = FIXTURES_DIR / "mini_grammar_bank.json"
            out_path = root / "out" / "2004_英语一全卷精析.docx"

            proc = _run_node([
                "--mode", "exam",
                "--exam", str(exam_path),
                "--bank", str(bank_path),
                "--out", str(out_path),
            ])
            self.assertEqual(proc.returncode, 0, msg=f"stderr: {proc.stderr}\nstdout: {proc.stdout}")

            _assert_valid_ooxml(self, out_path)
            text = _extract_docx_text(out_path)
            self.assertIn("考情速览", text)
            self.assertIn("答案速查", text)
            self.assertNotIn("新题型", text)
            self.assertNotIn("小作文", text)
            self.assertNotIn("应用文写作", text)
            self.assertIn("Less well known is the advantage", text)

    def test_cross_year_grammar_and_vocab_books_generated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "data"
            data_dir.mkdir(parents=True, exist_ok=True)
            modern_copy = data_dir / "2024.json"
            legacy_copy = data_dir / "2004.json"
            modern_copy.write_text(
                (FIXTURES_DIR / "mini_exam_modern.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            legacy_copy.write_text(
                (FIXTURES_DIR / "mini_exam_legacy.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )

            vocab_index_path = root / "vocab_index.json"
            build_index(
                exam_paths=[legacy_copy, modern_copy],
                words_path=FIXTURES_DIR / "mini_words.json",
                out_path=vocab_index_path,
                write_back=False,
            )

            grammar_out = root / "out" / "历年语法专题汇总.docx"
            vocab_out = root / "out" / "历年高频重难点词汇汇总.docx"
            bank_path = FIXTURES_DIR / "mini_grammar_bank.json"

            g_proc = _run_node([
                "--mode", "grammar-book",
                "--data-dir", str(data_dir),
                "--bank", str(bank_path),
                "--out", str(grammar_out),
            ])
            self.assertEqual(g_proc.returncode, 0, msg=f"grammar stderr: {g_proc.stderr}")
            _assert_valid_ooxml(self, grammar_out)
            g_text = _extract_docx_text(grammar_out)
            self.assertIn("表语前置全部倒装", g_text)
            self.assertIn("Less well known is the advantage", g_text)
            self.assertIn("Equally revealing is the disciplined habit", g_text)
            self.assertIn("2004", g_text)
            self.assertIn("2024", g_text)

            v_proc = _run_node([
                "--mode", "vocab-book",
                "--vocab-index", str(vocab_index_path),
                "--out", str(vocab_out),
            ])
            self.assertEqual(v_proc.returncode, 0, msg=f"vocab stderr: {v_proc.stderr}")
            _assert_valid_ooxml(self, vocab_out)
            v_text = _extract_docx_text(vocab_out)
            self.assertIn("高频跨年", v_text)
            self.assertIn("熟词僻义", v_text)
            self.assertIn("易混", v_text)
            self.assertIn("interpret", v_text)
            self.assertIn("address", v_text)
            self.assertIn("sensible", v_text)

    def test_missing_image_exits_nonzero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exam = _load_fixture("mini_exam_modern.json")
            for section in exam["sections"]:
                if section.get("type") == "writing_b":
                    section["writing_task"]["images"][0]["path"] = "assets/mini/does_not_exist.png"
            exam_path = root / "data" / "2024.json"
            exam_path.parent.mkdir(parents=True, exist_ok=True)
            exam_path.write_text(json.dumps(exam, ensure_ascii=False), encoding="utf-8")
            out_path = root / "out" / "2024.docx"

            proc = _run_node([
                "--mode", "exam",
                "--exam", str(exam_path),
                "--bank", str(FIXTURES_DIR / "mini_grammar_bank.json"),
                "--out", str(out_path),
            ])
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("does_not_exist.png", proc.stderr)
            self.assertFalse(out_path.exists())

    def test_corrupt_png_header_exits_nonzero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad_img = root / "assets" / "mini" / "writing_b.png"
            bad_img.parent.mkdir(parents=True, exist_ok=True)
            bad_img.write_bytes(b"NOT_A_PNG_FILE_CONTENT_1234567890")
            exam_path = root / "data" / "2024.json"
            exam_path.parent.mkdir(parents=True, exist_ok=True)
            exam_path.write_text(
                (FIXTURES_DIR / "mini_exam_modern.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            out_path = root / "out" / "2024.docx"

            proc = _run_node([
                "--mode", "exam",
                "--exam", str(exam_path),
                "--bank", str(FIXTURES_DIR / "mini_grammar_bank.json"),
                "--out", str(out_path),
            ])
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("PNG", proc.stderr)

    def test_mode_all_generates_expected_filenames(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_base_dir_with_png(root, width=600, height=300)
            data_dir = root / "data"
            data_dir.mkdir(parents=True, exist_ok=True)
            modern_copy = data_dir / "2024.json"
            legacy_copy = data_dir / "2004.json"
            modern_copy.write_text(
                (FIXTURES_DIR / "mini_exam_modern.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            legacy_copy.write_text(
                (FIXTURES_DIR / "mini_exam_legacy.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            vocab_index_path = root / "vocab_index.json"
            build_index(
                exam_paths=[legacy_copy, modern_copy],
                words_path=FIXTURES_DIR / "mini_words.json",
                out_path=vocab_index_path,
                write_back=False,
            )
            out_dir = root / "out_all"
            proc = _run_node([
                "--mode", "all",
                "--data-dir", str(data_dir),
                "--bank", str(FIXTURES_DIR / "mini_grammar_bank.json"),
                "--vocab-index", str(vocab_index_path),
                "--out-dir", str(out_dir),
            ])
            self.assertEqual(proc.returncode, 0, msg=f"stderr: {proc.stderr}\nstdout: {proc.stdout}")

            for name in (
                "2024_英语一全卷精析.docx",
                "2004_英语一全卷精析.docx",
                "历年语法专题汇总.docx",
                "历年高频重难点词汇汇总.docx",
            ):
                _assert_valid_ooxml(self, out_dir / name)

    def test_missing_in_pdf_marks_pending_verification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exam = copy.deepcopy(_load_fixture("mini_exam_legacy.json"))
            exam["answer_source"] = "missing_in_pdf"
            exam["answer_reference_note"] = "原 PDF 未附答案"
            exam["status"] = "draft"
            exam["answer_summary"] = {k: None for k in exam["answer_summary"]}
            exam_path = root / "data" / "2004.json"
            exam_path.parent.mkdir(parents=True, exist_ok=True)
            exam_path.write_text(json.dumps(exam, ensure_ascii=False), encoding="utf-8")
            out_path = root / "out" / "2004.docx"

            proc = _run_node([
                "--mode", "exam",
                "--exam", str(exam_path),
                "--bank", str(FIXTURES_DIR / "mini_grammar_bank.json"),
                "--out", str(out_path),
                "--allow-missing-answers",
            ])
            self.assertEqual(proc.returncode, 0, msg=f"stderr: {proc.stderr}")
            _assert_valid_ooxml(self, out_path)
            text = _extract_docx_text(out_path)
            self.assertIn("待核对", text)
            self.assertIn("原 PDF 未附答案", text)

    def test_missing_in_pdf_without_flag_exits_nonzero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exam = copy.deepcopy(_load_fixture("mini_exam_legacy.json"))
            exam["answer_source"] = "missing_in_pdf"
            exam["answer_reference_note"] = "原 PDF 未附答案"
            exam["status"] = "draft"
            exam["answer_summary"] = {k: None for k in exam["answer_summary"]}
            exam_path = root / "data" / "2004.json"
            exam_path.parent.mkdir(parents=True, exist_ok=True)
            exam_path.write_text(json.dumps(exam, ensure_ascii=False), encoding="utf-8")
            out_path = root / "out" / "2004.docx"

            proc = _run_node([
                "--mode", "exam",
                "--exam", str(exam_path),
                "--bank", str(FIXTURES_DIR / "mini_grammar_bank.json"),
                "--out", str(out_path),
            ])
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("--allow-missing-answers", proc.stderr)
            self.assertFalse(out_path.exists())

    def test_path_traversal_image_and_bad_year_exit_nonzero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outside_png = root / "outside.png"
            write_png(outside_png, 2, 2, [b"\x20\x60\xa0\xff" * 2 for _ in range(2)])
            base_dir = root / "project"
            data_dir = base_dir / "data"
            data_dir.mkdir(parents=True, exist_ok=True)

            # (a1) Relative path traversal ../outside.png
            exam = copy.deepcopy(_load_fixture("mini_exam_modern.json"))
            for section in exam["sections"]:
                if section.get("type") == "writing_b":
                    section["writing_task"]["images"][0]["path"] = "../outside.png"
            trav_exam_path = data_dir / "2024.json"
            trav_exam_path.write_text(json.dumps(exam, ensure_ascii=False), encoding="utf-8")
            trav_out = root / "out" / "2024_trav.docx"

            proc_rel = _run_node([
                "--mode", "exam",
                "--exam", str(trav_exam_path),
                "--bank", str(FIXTURES_DIR / "mini_grammar_bank.json"),
                "--out", str(trav_out),
            ])
            self.assertNotEqual(proc_rel.returncode, 0)
            self.assertIn("escapes base directory", proc_rel.stderr)
            self.assertFalse(trav_out.exists())

            # (a2) Absolute image path rejected
            abs_exam = copy.deepcopy(_load_fixture("mini_exam_modern.json"))
            for section in abs_exam["sections"]:
                if section.get("type") == "writing_b":
                    section["writing_task"]["images"][0]["path"] = str(outside_png)
            abs_exam_path = data_dir / "2024_abs.json"
            abs_exam_path.write_text(json.dumps(abs_exam, ensure_ascii=False), encoding="utf-8")
            proc_abs = _run_node([
                "--mode", "exam",
                "--exam", str(abs_exam_path),
                "--bank", str(FIXTURES_DIR / "mini_grammar_bank.json"),
                "--out", str(root / "out" / "2024_abs.docx"),
            ])
            self.assertNotEqual(proc_abs.returncode, 0)
            self.assertIn("relative path", proc_abs.stderr)

            # (b) Bad exam.year in --mode all rejected
            bad_data_dir = root / "bad_data"
            bad_data_dir.mkdir(parents=True, exist_ok=True)
            bad_exam = copy.deepcopy(_load_fixture("mini_exam_legacy.json"))
            bad_exam["year"] = "../evil"
            bad_exam_path = bad_data_dir / "evil.json"
            bad_exam_path.write_text(json.dumps(bad_exam, ensure_ascii=False), encoding="utf-8")
            vi_path = root / "vocab_index.json"
            vi_path.write_text(
                json.dumps({
                    "generated_at": "2026-12-24T00:00:00Z",
                    "source_word_count": 0,
                    "exam_years": [],
                    "entries": [],
                }),
                encoding="utf-8",
            )
            proc_year = _run_node([
                "--mode", "all",
                "--data-dir", str(bad_data_dir),
                "--bank", str(FIXTURES_DIR / "mini_grammar_bank.json"),
                "--vocab-index", str(vi_path),
                "--out-dir", str(root / "out_bad_year"),
            ])
            self.assertNotEqual(proc_year.returncode, 0)
            self.assertIn("invalid exam.year", proc_year.stderr)

            # (c) Non-array exam.sections rejected
            bad_type_exam = copy.deepcopy(_load_fixture("mini_exam_legacy.json"))
            bad_type_exam["sections"] = "not-an-array"
            bad_type_path = data_dir / "bad_sections.json"
            bad_type_path.write_text(json.dumps(bad_type_exam, ensure_ascii=False), encoding="utf-8")
            proc_type = _run_node([
                "--mode", "exam",
                "--exam", str(bad_type_path),
                "--bank", str(FIXTURES_DIR / "mini_grammar_bank.json"),
                "--out", str(root / "out" / "bad_sections.docx"),
            ])
            self.assertNotEqual(proc_type.returncode, 0)
            self.assertIn("must be an array", proc_type.stderr)

    def test_syntax_roles_have_distinct_bw_ooxml_signatures(self) -> None:
        all_roles = [
            "subject",
            "predicate",
            "object",
            "predicative",
            "attribute",
            "adverbial",
            "clause",
            "non_finite",
            "inversion",
            "insertion",
            "connector",
            "plain",
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_base_dir_with_png(root, width=2, height=2)
            exam = copy.deepcopy(_load_fixture("mini_exam_modern.json"))
            # Add a sentence containing all 12 roles with unique text markers
            exam["sections"][0]["paragraphs"][0]["sentences"].append({
                "id": "2024-BW-TEST",
                "en": " ".join(f"tok_{r}" for r in all_roles),
                "en_with_blanks": None,
                "en_filled": None,
                "zh": "黑白打印全成分区分测试句。",
                "literal_zh": None,
                "is_complex": False,
                "difficulty": 1,
                "syntax_segments": [{"text": f"tok_{r}", "role": r} for r in all_roles],
                "syntax_outline": None,
                "grammar_tags": [],
                "grammar_notes": [],
                "vocab_refs": [],
            })
            exam_path = root / "data" / "2024.json"
            exam_path.parent.mkdir(parents=True, exist_ok=True)
            exam_path.write_text(json.dumps(exam, ensure_ascii=False), encoding="utf-8")
            out_path = root / "out" / "2024_bw.docx"

            proc = _run_node([
                "--mode", "exam",
                "--exam", str(exam_path),
                "--bank", str(FIXTURES_DIR / "mini_grammar_bank.json"),
                "--out", str(out_path),
            ])
            self.assertEqual(proc.returncode, 0, msg=f"stderr: {proc.stderr}")

            with zipfile.ZipFile(out_path, "r") as zf:
                root_el = ET.fromstring(zf.read("word/document.xml"))

            signatures: dict[str, tuple[bool, bool, str]] = {}
            for run in root_el.iter(f"{{{W_NS}}}r"):
                t_el = run.find(f"{{{W_NS}}}t")
                if t_el is None or not t_el.text or not t_el.text.startswith("tok_") or " " in t_el.text:
                    continue
                role = t_el.text.removeprefix("tok_")
                rpr = run.find(f"{{{W_NS}}}rPr")
                b_el = rpr.find(f"{{{W_NS}}}b") if rpr is not None else None
                i_el = rpr.find(f"{{{W_NS}}}i") if rpr is not None else None
                is_bold = b_el is not None and b_el.get(f"{{{W_NS}}}val") not in ("0", "false")
                is_italic = i_el is not None and i_el.get(f"{{{W_NS}}}val") not in ("0", "false")
                u_el = rpr.find(f"{{{W_NS}}}u") if rpr is not None else None
                u_val = u_el.get(f"{{{W_NS}}}val", "none") if u_el is not None else "none"
                signatures[role] = (is_bold, is_italic, u_val)

            self.assertEqual(set(signatures.keys()), set(all_roles))
            # Every single role must have a unique (bold, italic, underline) signature in B&W print
            seen: dict[tuple[bool, bool, str], str] = {}
            for role, sig in signatures.items():
                self.assertNotIn(
                    sig,
                    seen,
                    f"Non-color B&W collision between {role} and {seen.get(sig)}: {sig}",
                )
                seen[sig] = role


if __name__ == "__main__":
    unittest.main()
