"""Unit tests for exams/tools/build_html.py and html_template.py."""

from __future__ import annotations

import copy
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
FIXTURES_DIR = TESTS_DIR / "fixtures"
TOOLS_DIR = TESTS_DIR.parent / "tools"
BUILD_SCRIPT = TOOLS_DIR / "build_html.py"

if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from build_html import (  # noqa: E402
    build_exam_html,
    build_index_html,
    safe_json_for_script,
)
from png_utils import write_png  # noqa: E402


def _load_fixture(name: str) -> dict:
    return json.loads((FIXTURES_DIR / name).read_text(encoding="utf-8"))


def _make_base_dir_with_png(root: Path) -> Path:
    img_path = root / "assets" / "mini" / "writing_b.png"
    write_png(img_path, 1, 1, [b"\x20\x60\xa0\xff"])
    return root


def _make_missing_answer_exam(base_exam: dict) -> dict:
    exam = copy.deepcopy(base_exam)
    exam["answer_source"] = "missing_in_pdf"
    exam["answer_reference_note"] = "PDF 缺失官方答案，仅作草稿核对。"
    exam["status"] = "draft"
    exam["answer_summary"] = {k: None for k in exam["answer_summary"]}

    for section in exam["sections"]:
        if section.get("type") == "cloze":
            for para in section.get("paragraphs") or ():
                for sent in para.get("sentences") or ():
                    sent["en_filled"] = None
                    sent["syntax_segments"] = []
                    sent["is_complex"] = False
        for q in section.get("questions") or ():
            q["correct_answer"] = None
            for opt in q.get("options") or ():
                opt["is_correct"] = False
                opt["error_type"] = None
        for item in section.get("translation_items") or ():
            item["official_zh"] = None
    return exam


class TestSafeJsonForScript(unittest.TestCase):
    def test_safe_json_for_script_escapes_script_breakout(self) -> None:
        payload = {
            "breakout": "</script><script>alert(1)</script>",
            "img": "<img onerror=1 src=x>",
            "separators": "line1\u2028line2\u2029line3",
            "amp": "A & B",
            "comment": "<!-- comment -->",
            "cjk": "熟词僻义：address 处理；解决",
        }
        encoded = safe_json_for_script(payload)

        self.assertNotIn("</script>", encoded.lower())
        self.assertNotIn("<img", encoded.lower())
        self.assertNotIn("\u2028", encoded)
        self.assertNotIn("\u2029", encoded)
        self.assertNotIn("A & B", encoded)
        self.assertIn("\\u003c/script\\u003e", encoded)
        self.assertIn("\\u003cimg onerror=1 src=x\\u003e", encoded)
        self.assertIn("\\u0026", encoded)
        self.assertIn("\\u2028", encoded)
        self.assertIn("\\u2029", encoded)
        self.assertEqual(json.loads(encoded), payload)


class TestBuildExamHtml(unittest.TestCase):
    def test_build_exam_html_is_single_file_offline_with_base64_image(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_base_dir_with_png(root)
            exam_path = root / "data" / "2024.json"
            exam_path.parent.mkdir(parents=True, exist_ok=True)
            exam_path.write_text(
                (FIXTURES_DIR / "mini_exam_modern.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            bank_path = FIXTURES_DIR / "mini_grammar_bank.json"
            out_path = root / "out" / "2024_英语一交互精读.html"

            result_path = build_exam_html(exam_path, bank_path, out_path)
            self.assertEqual(result_path, out_path)
            html = out_path.read_text(encoding="utf-8")

        # Zero external requests anywhere in HTML
        self.assertIsNone(re.search(r'(?:src|href)\s*=\s*["\']https?://', html, re.I))
        self.assertIsNone(re.search(r"@import\s+url\(", html, re.I))
        self.assertNotIn("http://", html.lower())
        self.assertNotIn("https://", html.lower())

        # Inlined Base64 PNG and required interactive labels/features
        self.assertIn("data:image/png;base64,", html)
        self.assertIn("localStorage", html)
        self.assertIn("刷题模式", html)
        self.assertIn("全成分着色", html)
        self.assertIn("语法专题", html)
        self.assertIn("熟词僻义", html)

        # Every question number 1..7 appears
        for qno in range(1, 8):
            self.assertRegex(html, rf'"question_no"\s*:\s*{qno}\b')

        # Embedded grammar cards only include referenced cards
        bank = _load_fixture("mini_grammar_bank.json")
        self.assertIn("full_inversion_predicative", html)
        self.assertIn("nested_attributive_clause", html)
        self.assertEqual(len(bank["cards"]), 2)

    def test_build_exam_html_embeds_only_referenced_grammar_cards(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_base_dir_with_png(root)
            exam_path = root / "data" / "2024.json"
            exam_path.parent.mkdir(parents=True, exist_ok=True)
            exam_path.write_text(
                (FIXTURES_DIR / "mini_exam_modern.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            bank = _load_fixture("mini_grammar_bank.json")
            extra_card = copy.deepcopy(bank["cards"][0])
            extra_card["id"] = "unused_extra_card_xyz"
            extra_card["title"] = "未引用语法卡片标记"
            bank["cards"].append(extra_card)
            bank_path = root / "bank.json"
            bank_path.write_text(json.dumps(bank, ensure_ascii=False), encoding="utf-8")

            out_path = root / "out" / "2024_英语一交互精读.html"
            build_exam_html(exam_path, bank_path, out_path)
            html = out_path.read_text(encoding="utf-8")

        self.assertIn("full_inversion_predicative", html)
        self.assertNotIn("unused_extra_card_xyz", html)
        self.assertNotIn("未引用语法卡片标记", html)

    def test_build_exam_html_missing_answers_shows_draft_banner(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_base_dir_with_png(root)
            exam = _make_missing_answer_exam(_load_fixture("mini_exam_modern.json"))
            exam_path = root / "data" / "2024.json"
            exam_path.parent.mkdir(parents=True, exist_ok=True)
            exam_path.write_text(json.dumps(exam, ensure_ascii=False), encoding="utf-8")
            bank_path = FIXTURES_DIR / "mini_grammar_bank.json"
            out_path = root / "out" / "2024_英语一交互精读.html"

            with self.assertRaises(ValueError):
                build_exam_html(exam_path, bank_path, out_path, allow_missing_answers=False)

            build_exam_html(exam_path, bank_path, out_path, allow_missing_answers=True)
            html = out_path.read_text(encoding="utf-8")

        self.assertIn("待核对答案", html)
        self.assertRegex(html, r'"isDraftMissingAnswers"\s*:\s*true')

    def test_build_exam_html_missing_image_fails_loudly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exam_path = root / "data" / "2024.json"
            exam_path.parent.mkdir(parents=True, exist_ok=True)
            exam_path.write_text(
                (FIXTURES_DIR / "mini_exam_modern.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            bank_path = FIXTURES_DIR / "mini_grammar_bank.json"
            out_path = root / "out" / "2024_英语一交互精读.html"

            with self.assertRaises((FileNotFoundError, ValueError)):
                build_exam_html(exam_path, bank_path, out_path)

    def test_build_exam_html_invalid_png_fails_loudly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad_png = root / "assets" / "mini" / "writing_b.png"
            bad_png.parent.mkdir(parents=True, exist_ok=True)
            bad_png.write_bytes(b"not a valid png file")
            exam_path = root / "data" / "2024.json"
            exam_path.parent.mkdir(parents=True, exist_ok=True)
            exam_path.write_text(
                (FIXTURES_DIR / "mini_exam_modern.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            bank_path = FIXTURES_DIR / "mini_grammar_bank.json"
            out_path = root / "out" / "2024_英语一交互精读.html"

            with self.assertRaises(ValueError):
                build_exam_html(exam_path, bank_path, out_path)

    def test_build_exam_html_xss_payload_does_not_break_script_tags(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_base_dir_with_png(root)
            exam = _load_fixture("mini_exam_modern.json")
            exam["sections"][1]["paragraphs"][1]["sentences"][0]["grammar_notes"].append(
                "</script><img src=x onerror=alert(1)> A & B \u2028\u2029"
            )
            exam_path = root / "data" / "2024.json"
            exam_path.parent.mkdir(parents=True, exist_ok=True)
            exam_path.write_text(json.dumps(exam, ensure_ascii=False), encoding="utf-8")
            bank_path = FIXTURES_DIR / "mini_grammar_bank.json"
            out_path = root / "out" / "2024_英语一交互精读.html"

            build_exam_html(exam_path, bank_path, out_path)
            html = out_path.read_text(encoding="utf-8")

        self.assertNotIn("</script><img", html.lower())
        self.assertEqual(
            len(re.findall(r"<script\b", html, re.I)),
            len(re.findall(r"</script>", html, re.I)),
        )

    def test_quiz_expand_all_and_manual_toggle_state_survive_rerender(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_base_dir_with_png(root)
            exam_path = root / "data" / "2024.json"
            exam_path.parent.mkdir(parents=True, exist_ok=True)
            exam_path.write_text(
                (FIXTURES_DIR / "mini_exam_modern.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            bank_path = FIXTURES_DIR / "mini_grammar_bank.json"
            out_path = root / "out" / "2024_英语一交互精读.html"
            build_exam_html(exam_path, bank_path, out_path)
            html = out_path.read_text(encoding="utf-8")

            json_blocks = re.findall(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', html, re.S)
            js_blocks = re.findall(r"<script>(.*?)</script>", html, re.S)
            self.assertEqual(len(json_blocks), 1)
            self.assertEqual(len(js_blocks), 1)

            # Assert source-level state wiring and run real behavioral test in Node.
            self.assertIn(
                'state.expandAllAnalysis || isAnswered || (state.mode === "study" && IS_DRAFT_MISSING)',
                js_blocks[0],
            )
            self.assertIn("expandedSents[sid] = show;", js_blocks[0])
            self.assertIn("expandedTrans[qno] = show;", js_blocks[0])

            data_file = root / "exam.json"
            js_file = root / "exam.js"
            data_file.write_text(json_blocks[0], encoding="utf-8")
            js_file.write_text(js_blocks[0], encoding="utf-8")

            node_driver = r"""
const fs = require("fs");
const vm = require("vm");
const assert = require("assert");

const payload = fs.readFileSync(process.argv[1], "utf8");
const code = fs.readFileSync(process.argv[2], "utf8");

function makeClassList(initial = []) {
  const set = new Set(initial);
  return {
    add: (c) => set.add(c),
    remove: (c) => set.delete(c),
    contains: (c) => set.has(c),
    toggle: (c, force) => {
      if (force === undefined) {
        if (set.has(c)) { set.delete(c); return false; }
        set.add(c); return true;
      }
      if (force) set.add(c); else set.delete(c);
      return Boolean(force);
    },
  };
}

class FakeElement {
  constructor(id = "") {
    this.id = id;
    this.innerHTML = "";
    this.textContent = "";
    this.classList = makeClassList();
    this.attrs = {};
    this.style = {};
    this.offsetWidth = 0;
  }
  getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  hasAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k); }
  closest(sel) {
    if (sel === "[data-mode]" && this.hasAttribute("data-mode")) return this;
    if (sel === "[data-action]" && this.hasAttribute("data-action")) return this;
    if (sel === "[data-toggle-sent]" && this.hasAttribute("data-toggle-sent")) return this;
    if (sel === "[data-toggle-trans]" && this.hasAttribute("data-toggle-trans")) return this;
    if (sel === "[data-opt][data-qno]" && this.hasAttribute("data-opt") && this.hasAttribute("data-qno")) return this;
    if (sel === "[data-syntax-view]" && this.hasAttribute("data-syntax-view")) return this;
    return null;
  }
  addEventListener() {}
  scrollIntoView() {}
}

const sectionsEl = new FakeElement("sections-container");
const elements = {
  "exam-data": Object.assign(new FakeElement("exam-data"), { textContent: payload }),
  "sections-container": sectionsEl,
  "toc-list": new FakeElement("toc-list"),
  "syntax-legend": new FakeElement("syntax-legend"),
  "vocab-grid": new FakeElement("vocab-grid"),
  "read-progress-fill": new FakeElement("read-progress-fill"),
  "read-progress-text": new FakeElement("read-progress-text"),
  "quiz-stats-text": new FakeElement("quiz-stats-text"),
  "sidebar-grammar-list": new FakeElement("sidebar-grammar-list"),
  "theme-toggle": new FakeElement("theme-toggle"),
};

const listeners = {};
const dynamicEls = {};
const document = {
  documentElement: new FakeElement("html"),
  getElementById: (id) => elements[id] || dynamicEls[id] || null,
  querySelectorAll: () => [],
  addEventListener: (type, fn) => { (listeners[type] = listeners[type] || []).push(fn); },
};

const storage = new Map();
const sandbox = {
  document,
  Element: FakeElement,
  HTMLInputElement: class FakeInput extends FakeElement {},
  window: {
    localStorage: {
      getItem: (k) => (storage.has(k) ? storage.get(k) : null),
      setItem: (k, v) => storage.set(k, String(v)),
    },
    location: { hash: "" },
    innerWidth: 1280,
    innerHeight: 800,
  },
  setTimeout: () => 0,
  clearTimeout: () => {},
  console,
};

vm.runInNewContext(code, sandbox, { filename: "exam.js" });

function click(attrs) {
  const el = new FakeElement();
  el.attrs = attrs;
  for (const fn of listeners.click || []) {
    fn({ target: el, stopPropagation() {} });
  }
}

function getBlockClass(html, marker) {
  const idx = html.indexOf(marker);
  assert.notStrictEqual(idx, -1, "Missing marker: " + marker);
  return html.slice(Math.max(0, idx - 80), idx + marker.length + 40);
}

// 1. Switch to quiz mode: unanswered question analysis starts hidden.
click({ "data-mode": "quiz" });
assert.ok(getBlockClass(sectionsEl.innerHTML, 'id="sent-zh-2024-R1-P2-S1"').includes("hidden"));
assert.ok(getBlockClass(sectionsEl.innerHTML, 'id="trans-detail-5"').includes("hidden"));
const q3BeforeIdx = sectionsEl.innerHTML.indexOf('id="question-3"');
const q3BeforeChunk = sectionsEl.innerHTML.slice(q3BeforeIdx, q3BeforeIdx + 2200);
assert.ok(q3BeforeChunk.includes('question-analysis hidden'), "Q3 analysis should be hidden initially in quiz mode");

// 2. Toggle expand-all in quiz mode: unanswered Q3 analysis must become visible!
click({ "data-action": "toggle-expand-all" });
const q3AfterIdx = sectionsEl.innerHTML.indexOf('id="question-3"');
const q3AfterChunk = sectionsEl.innerHTML.slice(q3AfterIdx, q3AfterIdx + 2200);
assert.ok(!q3AfterChunk.includes('question-analysis hidden'), "Q3 analysis should be shown when expandAllAnalysis is true in quiz mode");
assert.ok(q3AfterChunk.includes('class="question-analysis"'), "Q3 analysis class should drop hidden in quiz mode");

// 3. Manually expand a sentence and translation item in quiz mode.
dynamicEls["sent-zh-2024-R1-P2-S1"] = new FakeElement("sent-zh-2024-R1-P2-S1");
dynamicEls["sent-zh-2024-R1-P2-S1"].classList.add("hidden");
dynamicEls["sent-detail-2024-R1-P2-S1"] = new FakeElement("sent-detail-2024-R1-P2-S1");
dynamicEls["sent-detail-2024-R1-P2-S1"].classList.add("hidden");
dynamicEls["trans-detail-5"] = new FakeElement("trans-detail-5");
dynamicEls["trans-detail-5"].classList.add("hidden");

click({ "data-toggle-sent": "2024-R1-P2-S1" });
click({ "data-toggle-trans": "5" });

// 4. Trigger renderSections() by answering Q1 and switching syntax view.
click({ "data-qno": "1", "data-opt": "B" });
click({ "data-syntax-view": "backbone" });

assert.ok(!getBlockClass(sectionsEl.innerHTML, 'id="sent-zh-2024-R1-P2-S1"').includes("hidden"), "Manual sentence open state must survive re-render");
assert.ok(!getBlockClass(sectionsEl.innerHTML, 'id="sent-detail-2024-R1-P2-S1"').includes("hidden"), "Manual complex detail open state must survive re-render");
assert.ok(!getBlockClass(sectionsEl.innerHTML, 'id="trans-detail-5"').includes("hidden"), "Manual translation open state must survive re-render");

// 5. Explicit mode switch resets manual overrides back to study defaults (all open).
click({ "data-mode": "study" });
assert.ok(!getBlockClass(sectionsEl.innerHTML, 'id="sent-zh-2024-R1-P2-S1"').includes("hidden"));
assert.ok(!getBlockClass(sectionsEl.innerHTML, 'id="trans-detail-5"').includes("hidden"));

// Manually collapse in study mode and confirm collapse also survives re-render.
dynamicEls["sent-zh-2024-R1-P2-S1"].classList.remove("hidden");
dynamicEls["sent-detail-2024-R1-P2-S1"].classList.remove("hidden");
dynamicEls["trans-detail-5"].classList.remove("hidden");
click({ "data-toggle-sent": "2024-R1-P2-S1" });
click({ "data-toggle-trans": "5" });
click({ "data-syntax-view": "full" });
assert.ok(getBlockClass(sectionsEl.innerHTML, 'id="sent-zh-2024-R1-P2-S1"').includes("hidden"), "Manual sentence collapse must survive re-render");
assert.ok(getBlockClass(sectionsEl.innerHTML, 'id="trans-detail-5"').includes("hidden"), "Manual translation collapse must survive re-render");
console.log("BEHAVIORAL_OK");
"""
            proc = subprocess.run(
                ["node", "-e", node_driver, str(data_file), str(js_file)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            self.assertIn("BEHAVIORAL_OK", proc.stdout)


class TestBuildIndexHtml(unittest.TestCase):
    def test_build_index_html_renders_all_24_years_without_dead_links(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "data"
            data_dir.mkdir(parents=True, exist_ok=True)
            (data_dir / "2024.json").write_text(
                (FIXTURES_DIR / "mini_exam_modern.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            (data_dir / "2004.json").write_text(
                (FIXTURES_DIR / "mini_exam_legacy.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            vocab_index = {
                "generated_at": "2026-12-24T00:00:00+00:00",
                "source_word_count": 5500,
                "exam_years": [2004, 2024],
                "entries": [
                    {
                        "key": "address",
                        "headword": "address",
                        "category": "rare_meaning",
                        "in_core_vocab": True,
                        "matched_core_word": "address",
                        "core_unit": "Unit 1",
                        "years": [2024],
                        "occurrence_count": 1,
                        "items": [
                            {
                                "year": 2024,
                                "id": "2024-V005",
                                "headword": "address",
                                "pos": "v.",
                                "category": "rare_meaning",
                                "context_meaning": "处理；应对；解决",
                                "base_meaning": "地址；演说",
                                "note": "熟词僻义高频动词。",
                                "sentence_ids": ["2024-RB-P1-S1"],
                                "sample_en": "Clear headings address structural confusion.",
                                "sample_zh": "清晰的标题能够消除结构混乱。",
                            }
                        ],
                    }
                ],
            }
            vocab_path = root / "vocab_index.json"
            vocab_path.write_text(json.dumps(vocab_index, ensure_ascii=False), encoding="utf-8")
            bank_path = FIXTURES_DIR / "mini_grammar_bank.json"
            out_path = root / "out" / "index.html"

            result_path = build_index_html(data_dir, bank_path, vocab_path, out_path)
            self.assertEqual(result_path, out_path)
            html = out_path.read_text(encoding="utf-8")

        # Zero external requests
        self.assertNotIn("http://", html.lower())
        self.assertNotIn("https://", html.lower())

        # All 24 years appear
        for year in range(2001, 2025):
            self.assertIn(str(year), html)

        # Completed years have clickable links
        self.assertIn('href="./2024_英语一交互精读.html"', html)
        self.assertIn('href="./2004_英语一交互精读.html"', html)

        # Pending years show 待整理 and have NO dead href links
        self.assertIn("待整理", html)
        self.assertNotIn('href="./2023_', html)
        self.assertNotIn('href="./2001_', html)
        for pending in (y for y in range(2001, 2025) if y not in (2004, 2024)):
            self.assertNotIn(f'href="./{pending}_', html)

        # Cross-year grammar example sentence link and vocab index payload present
        self.assertIn("./2024_英语一交互精读.html#2024-R1-P2-S1", html)
        self.assertIn("语法专题", html)
        self.assertIn("熟词僻义", html)
        self.assertIn("address", html)

    def test_cli_all_and_single_exam(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_base_dir_with_png(root)
            data_dir = root / "data"
            data_dir.mkdir(parents=True, exist_ok=True)
            (data_dir / "2024.json").write_text(
                (FIXTURES_DIR / "mini_exam_modern.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            bank_path = FIXTURES_DIR / "mini_grammar_bank.json"
            out_dir = root / "output"

            proc = subprocess.run(
                [
                    sys.executable,
                    str(BUILD_SCRIPT),
                    "--all",
                    "--data-dir",
                    str(data_dir),
                    "--bank",
                    str(bank_path),
                    "--vocab-index",
                    str(root / "nonexistent_vocab.json"),
                    "--out-dir",
                    str(out_dir),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            self.assertTrue((out_dir / "2024_英语一交互精读.html").is_file())
            self.assertTrue((out_dir / "index.html").is_file())

            single_out = root / "single_out"
            proc_single = subprocess.run(
                [
                    sys.executable,
                    str(BUILD_SCRIPT),
                    "--exam",
                    str(data_dir / "2024.json"),
                    "--bank",
                    str(bank_path),
                    "--out-dir",
                    str(single_out),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc_single.returncode, 0, proc_single.stderr + proc_single.stdout)
            self.assertTrue((single_out / "2024_英语一交互精读.html").is_file())


if __name__ == "__main__":
    unittest.main()
