"""Automated schema and content quality validator for exam JSONs and grammar bank."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    from png_utils import read_png
except ImportError:  # pragma: no cover - package import fallback
    from .png_utils import read_png

WATERMARK_BLACKLIST: tuple[str, ...] = (
    "南山",
    "小菊花",
    "绝密",
    "微信扫码",
    "ANSWER SHEET",
)

FORMAT_ERAS: frozenset[str] = frozenset({
    "legacy_2001_2004",
    "modern_2005_2024",
})

ANSWER_SOURCES: frozenset[str] = frozenset({
    "pdf",
    "external_verified",
    "missing_in_pdf",
})

STATUSES: frozenset[str] = frozenset({
    "draft",
    "reviewed",
    "published",
})

SECTION_TYPES: frozenset[str] = frozenset({
    "cloze",
    "reading_a",
    "reading_b_new_type",
    "translation",
    "writing_a",
    "writing_b",
    "other",
})

SECTIONS_REQUIRING_PARAGRAPHS: frozenset[str] = frozenset({
    "cloze",
    "reading_a",
    "reading_b_new_type",
    "translation",
})

SYNTAX_ROLES: frozenset[str] = frozenset({
    "subject",
    "predicate",
    "object",
    "predicative",
    "attribute",
    "adverbial",
    "clause",
    "non_finite",
    "insertion",
    "connector",
    "inversion",
    "plain",
})

ERROR_TYPES: frozenset[str] = frozenset({
    "distorted",
    "not_mentioned",
    "too_narrow",
    "too_broad",
    "reversed_logic",
    "too_absolute",
    "off_topic",
    "wrong_collocation",
    "wrong_meaning",
    "wrong_connector",
    "misplaced_cohesion",
})

VOCAB_CATEGORIES: frozenset[str] = frozenset({
    "rare_meaning",
    "collocation",
    "confusable",
    "exam_core",
    "writing_phrase",
})

GRAMMAR_CATEGORIES: frozenset[str] = frozenset({
    "倒装",
    "从句",
    "非谓语",
    "虚拟与情态",
    "特殊句型",
    "比较与否定",
    "省略与替代",
    "衔接与逻辑",
})

GRAMMAR_ID_RE = re.compile(r"^[a-z0-9]+(?:[_-][a-z0-9]+)*$")
ANSWER_SUMMARY_KEY_RE = re.compile(r"^[0-9]+$")
WORD_RE = re.compile(r"[A-Za-z0-9]+(?:[-'’][A-Za-z0-9]+)*")
CLOZE_OPTION_KEYS: frozenset[str] = frozenset({"A", "B", "C", "D"})
WORD_COUNT_TOLERANCE = 5
DIFF_CONTEXT_RADIUS = 12


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _first_diff_offset(expected: str, actual: str) -> int:
    limit = min(len(expected), len(actual))
    for i in range(limit):
        if expected[i] != actual[i]:
            return i
    return limit


def _format_diff_snippet(expected: str, actual: str, offset: int) -> str:
    start = max(0, offset - DIFF_CONTEXT_RADIUS)
    end = offset + DIFF_CONTEXT_RADIUS
    exp_window = expected[start:end]
    act_window = actual[start:end]
    return f"offset={offset} expected={exp_window!r} actual={act_window!r}"


def _scan_watermarks(value: Any, path: str, errors: list[str], is_root: bool = False) -> None:
    if isinstance(value, str):
        for term in WATERMARK_BLACKLIST:
            if term in value:
                errors.append(
                    f"{path}: watermark term {term!r} found in string value {value!r}"
                )
        return

    if isinstance(value, dict):
        for key, item in value.items():
            if is_root and key == "source_pdf":
                continue
            child_path = f"{path}.{key}" if path else str(key)
            _scan_watermarks(item, child_path, errors, is_root=False)
        return

    if isinstance(value, list):
        for idx, item in enumerate(value):
            _scan_watermarks(item, f"{path}[{idx}]", errors, is_root=False)


def _count_words(text: str) -> int:
    return len(WORD_RE.findall(text))


def validate_grammar_bank(bank: dict[str, Any]) -> ValidationResult:
    """Validate a grammar bank JSON dictionary against grammar_bank schema rules."""
    result = ValidationResult()
    errors = result.errors

    if not isinstance(bank, dict):
        errors.append("grammar_bank: root must be a JSON object")
        return result

    version = bank.get("version")
    if version != "1.0":
        errors.append(f"grammar_bank.version: expected '1.0', got {version!r}")

    cards = bank.get("cards")
    if not isinstance(cards, list) or len(cards) == 0:
        errors.append("grammar_bank.cards: must be a non-empty list")
        return result

    seen_ids: set[str] = set()
    for idx, card in enumerate(cards):
        cpath = f"grammar_bank.cards[{idx}]"
        if not isinstance(card, dict):
            errors.append(f"{cpath}: must be an object")
            continue

        cid = card.get("id")
        if not _is_non_empty_str(cid):
            errors.append(f"{cpath}.id: must be a non-empty string")
        elif not GRAMMAR_ID_RE.match(cid):
            errors.append(
                f"{cpath}.id: {cid!r} does not match pattern {GRAMMAR_ID_RE.pattern}"
            )
        elif cid in seen_ids:
            errors.append(f"{cpath}.id: duplicate grammar card id {cid!r}")
        else:
            seen_ids.add(cid)

        for field_name in ("title", "formula", "mnemonic", "summary_tip"):
            if not _is_non_empty_str(card.get(field_name)):
                errors.append(f"{cpath}.{field_name}: must be a non-empty string")

        category = card.get("category")
        if category not in GRAMMAR_CATEGORIES:
            errors.append(
                f"{cpath}.category: invalid category {category!r}; "
                f"expected one of {sorted(GRAMMAR_CATEGORIES)}"
            )

        for list_field in ("core_rules", "pitfalls"):
            items = card.get(list_field)
            if not isinstance(items, list) or len(items) == 0:
                errors.append(f"{cpath}.{list_field}: must be a non-empty list")
            else:
                for i, entry in enumerate(items):
                    if not _is_non_empty_str(entry):
                        errors.append(
                            f"{cpath}.{list_field}[{i}]: must be a non-empty string"
                        )

        table = card.get("comparison_table")
        if table is not None:
            tpath = f"{cpath}.comparison_table"
            if not isinstance(table, dict):
                errors.append(f"{tpath}: must be an object or null")
            else:
                headers = table.get("headers")
                rows = table.get("rows")
                if not isinstance(headers, list) or len(headers) == 0:
                    errors.append(f"{tpath}.headers: must be a non-empty list")
                    col_count = None
                else:
                    col_count = len(headers)
                    for i, h in enumerate(headers):
                        if not isinstance(h, str):
                            errors.append(f"{tpath}.headers[{i}]: must be a string")

                if not isinstance(rows, list):
                    errors.append(f"{tpath}.rows: must be a list")
                else:
                    for r_idx, row in enumerate(rows):
                        if not isinstance(row, list):
                            errors.append(f"{tpath}.rows[{r_idx}]: must be a list")
                            continue
                        if col_count is not None and len(row) != col_count:
                            errors.append(
                                f"{tpath}.rows[{r_idx}]: column count {len(row)} "
                                f"does not match headers count {col_count}"
                            )
                        for c_idx, cell in enumerate(row):
                            if not isinstance(cell, str):
                                errors.append(
                                    f"{tpath}.rows[{r_idx}][{c_idx}]: must be a string"
                                )

        exercises = card.get("mini_exercises")
        if not isinstance(exercises, list) or len(exercises) == 0:
            errors.append(f"{cpath}.mini_exercises: must be a non-empty list")
        else:
            for e_idx, ex in enumerate(exercises):
                epath = f"{cpath}.mini_exercises[{e_idx}]"
                if not isinstance(ex, dict):
                    errors.append(f"{epath}: must be an object")
                    continue
                for ex_field in ("prompt", "answer", "explanation"):
                    if not _is_non_empty_str(ex.get(ex_field)):
                        errors.append(f"{epath}.{ex_field}: must be a non-empty string")

        added_in_batch = card.get("added_in_batch")
        if added_in_batch is not None and not isinstance(added_in_batch, str):
            errors.append(f"{cpath}.added_in_batch: must be a string or null")

    return result


def _validate_sentence(
    sentence: Any,
    spath: str,
    section_type: str | None,
    answer_source: Any,
    allow_missing_answers: bool,
    grammar_ids: set[str],
    vocab_ids: set[str],
    sentence_ids: set[str],
    errors: list[str],
    warnings: list[str],
) -> None:
    if not isinstance(sentence, dict):
        errors.append(f"{spath}: must be an object")
        return

    sid = sentence.get("id")
    if not _is_non_empty_str(sid):
        errors.append(f"{spath}.id: must be a non-empty string")
    elif sid in sentence_ids:
        errors.append(f"{spath}.id: duplicate sentence id {sid!r}")
    else:
        sentence_ids.add(sid)

    en = sentence.get("en")
    if not _is_non_empty_str(en):
        errors.append(f"{spath}.en: must be a non-empty string")

    zh = sentence.get("zh")
    if not _is_non_empty_str(zh):
        errors.append(f"{spath}.zh: must be a non-empty string")

    difficulty = sentence.get("difficulty")
    if not _is_int(difficulty) or not (1 <= difficulty <= 5):
        errors.append(f"{spath}.difficulty: must be an integer in 1..5, got {difficulty!r}")

    is_complex = sentence.get("is_complex")
    if not isinstance(is_complex, bool):
        errors.append(f"{spath}.is_complex: must be a boolean")

    en_with_blanks = sentence.get("en_with_blanks")
    en_filled = sentence.get("en_filled")
    if section_type == "cloze":
        if not _is_non_empty_str(en_with_blanks):
            errors.append(f"{spath}.en_with_blanks: must be a non-empty string for cloze")
        if en_filled is None:
            if answer_source == "missing_in_pdf" and allow_missing_answers:
                warnings.append(
                    f"{spath}.en_filled: null allowed in draft mode (missing_in_pdf)"
                )
            else:
                errors.append(
                    f"{spath}.en_filled: null disallowed unless answer_source=='missing_in_pdf' "
                    "with allow_missing_answers=True"
                )
        elif not _is_non_empty_str(en_filled):
            errors.append(f"{spath}.en_filled: must be a non-empty string or null")
        expected_text = en_filled if en_filled is not None else en_with_blanks
    else:
        expected_text = en

    segments = sentence.get("syntax_segments")
    if not isinstance(segments, list):
        errors.append(f"{spath}.syntax_segments: must be a list")
        segments_ok_for_concat = False
    else:
        segments_ok_for_concat = True
        for seg_idx, seg in enumerate(segments):
            seg_path = f"{spath}.syntax_segments[{seg_idx}]"
            if not isinstance(seg, dict):
                errors.append(f"{seg_path}: must be an object")
                segments_ok_for_concat = False
                continue
            seg_text = seg.get("text")
            if not isinstance(seg_text, str) or len(seg_text) == 0:
                errors.append(f"{seg_path}.text: must be a non-empty string")
                segments_ok_for_concat = False
            seg_role = seg.get("role")
            if seg_role not in SYNTAX_ROLES:
                errors.append(
                    f"{seg_path}.role: invalid role {seg_role!r}; "
                    f"expected one of {sorted(SYNTAX_ROLES)}"
                )
            if "note" in seg and seg["note"] is not None and not isinstance(seg["note"], str):
                errors.append(f"{seg_path}.note: must be a string or null")

        if segments and segments_ok_for_concat and isinstance(expected_text, str):
            actual_text = "".join(seg["text"] for seg in segments)
            if actual_text != expected_text:
                offset = _first_diff_offset(expected_text, actual_text)
                snippet = _format_diff_snippet(expected_text, actual_text, offset)
                errors.append(
                    f"{spath}.syntax_segments: concatenated text mismatch ({snippet})"
                )

    grammar_tags = sentence.get("grammar_tags")
    if not isinstance(grammar_tags, list):
        errors.append(f"{spath}.grammar_tags: must be a list")
    else:
        for t_idx, tag in enumerate(grammar_tags):
            if not _is_non_empty_str(tag):
                errors.append(f"{spath}.grammar_tags[{t_idx}]: must be a non-empty string")
            elif tag not in grammar_ids:
                errors.append(
                    f"{spath}.grammar_tags[{t_idx}]: unknown grammar tag {tag!r}"
                )

    grammar_notes = sentence.get("grammar_notes")
    if not isinstance(grammar_notes, list):
        errors.append(f"{spath}.grammar_notes: must be a list")
    else:
        for n_idx, note in enumerate(grammar_notes):
            if not _is_non_empty_str(note):
                errors.append(f"{spath}.grammar_notes[{n_idx}]: must be a non-empty string")

    if is_complex is True:
        if not _is_non_empty_str(sentence.get("literal_zh")):
            errors.append(f"{spath}.literal_zh: required non-empty string when is_complex=True")
        if not _is_non_empty_str(sentence.get("syntax_outline")):
            errors.append(
                f"{spath}.syntax_outline: required non-empty string when is_complex=True"
            )
        if not isinstance(segments, list) or len(segments) == 0:
            errors.append(
                f"{spath}.syntax_segments: required non-empty list when is_complex=True"
            )
        if not isinstance(grammar_tags, list) or len(grammar_tags) == 0:
            errors.append(
                f"{spath}.grammar_tags: required non-empty list when is_complex=True"
            )
        if not isinstance(grammar_notes, list) or len(grammar_notes) == 0:
            errors.append(
                f"{spath}.grammar_notes: required non-empty list when is_complex=True"
            )

    vocab_refs = sentence.get("vocab_refs")
    if not isinstance(vocab_refs, list):
        errors.append(f"{spath}.vocab_refs: must be a list")
    else:
        for v_idx, ref in enumerate(vocab_refs):
            rpath = f"{spath}.vocab_refs[{v_idx}]"
            if not isinstance(ref, dict):
                errors.append(f"{rpath}: must be an object")
                continue
            vid = ref.get("vocab_id")
            if not _is_non_empty_str(vid):
                errors.append(f"{rpath}.vocab_id: must be a non-empty string")
            elif vid not in vocab_ids:
                errors.append(f"{rpath}.vocab_id: unknown vocab_id {vid!r}")
            if not _is_non_empty_str(ref.get("surface")):
                errors.append(f"{rpath}.surface: must be a non-empty string")


def _record_question_no(
    qno: Any,
    qpath: str,
    seen_question_nos: dict[int, str],
    errors: list[str],
) -> int | None:
    if not _is_int(qno) or qno < 1:
        errors.append(f"{qpath}.question_no: must be a positive integer, got {qno!r}")
        return None
    if qno in seen_question_nos:
        errors.append(
            f"{qpath}.question_no: duplicate question number {qno} "
            f"(already seen at {seen_question_nos[qno]})"
        )
        return None
    seen_question_nos[qno] = qpath
    return qno


def _validate_question(
    question: Any,
    qpath: str,
    section_type: str | None,
    answer_source: Any,
    answer_summary: dict[str, Any] | None,
    allow_missing_answers: bool,
    sentence_ids: set[str],
    seen_question_nos: dict[int, str],
    errors: list[str],
    warnings: list[str],
) -> None:
    if not isinstance(question, dict):
        errors.append(f"{qpath}: must be an object")
        return

    qno = _record_question_no(question.get("question_no"), qpath, seen_question_nos, errors)
    correct_answer = question.get("correct_answer")
    is_draft_missing = (
        answer_source == "missing_in_pdf"
        and allow_missing_answers
        and correct_answer is None
    )

    if correct_answer is None:
        if is_draft_missing:
            warnings.append(
                f"{qpath}.correct_answer: null allowed in draft mode (missing_in_pdf)"
            )
        else:
            errors.append(
                f"{qpath}.correct_answer: null disallowed unless "
                "answer_source=='missing_in_pdf' with allow_missing_answers=True"
            )
    elif not _is_non_empty_str(correct_answer):
        errors.append(f"{qpath}.correct_answer: must be a non-empty string or null")
    elif qno is not None and isinstance(answer_summary, dict):
        summary_val = answer_summary.get(str(qno))
        if summary_val != correct_answer:
            errors.append(
                f"{qpath}.correct_answer: {correct_answer!r} does not match "
                f"answer_summary[{str(qno)!r}]={summary_val!r}"
            )

    options = question.get("options")
    if not isinstance(options, list):
        errors.append(f"{qpath}.options: must be a list")
    else:
        seen_keys: set[str] = set()
        correct_keys: list[str] = []
        for o_idx, opt in enumerate(options):
            opath = f"{qpath}.options[{o_idx}]"
            if not isinstance(opt, dict):
                errors.append(f"{opath}: must be an object")
                continue

            key = opt.get("key")
            if not _is_non_empty_str(key):
                errors.append(f"{opath}.key: must be a non-empty string")
            elif key in seen_keys:
                errors.append(f"{opath}.key: duplicate option key {key!r}")
            else:
                seen_keys.add(key)

            if not _is_non_empty_str(opt.get("text")):
                errors.append(f"{opath}.text: must be a non-empty string")

            if section_type == "cloze" and not _is_non_empty_str(opt.get("analysis")):
                errors.append(
                    f"{opath}.analysis: cloze option must have non-empty analysis"
                )

            is_correct = opt.get("is_correct")
            error_type = opt.get("error_type")
            if not isinstance(is_correct, bool):
                errors.append(f"{opath}.is_correct: must be a boolean")
                continue

            if is_correct and _is_non_empty_str(key):
                correct_keys.append(key)

            if is_draft_missing:
                if is_correct:
                    errors.append(
                        f"{opath}.is_correct: must be false when correct_answer is null"
                    )
                if error_type is not None and error_type not in ERROR_TYPES:
                    errors.append(
                        f"{opath}.error_type: invalid error_type {error_type!r}"
                    )
            elif is_correct:
                if error_type is not None:
                    errors.append(
                        f"{opath}.error_type: correct option must have error_type=null, "
                        f"got {error_type!r}"
                    )
            else:
                if error_type not in ERROR_TYPES:
                    errors.append(
                        f"{opath}.error_type: distractor must have valid error_type enum, "
                        f"got {error_type!r}"
                    )

        if section_type == "cloze":
            if len(options) != 4 or seen_keys != CLOZE_OPTION_KEYS:
                errors.append(
                    f"{qpath}.options: cloze must have exactly 4 options A-D, "
                    f"got {sorted(seen_keys)}"
                )

        if _is_non_empty_str(correct_answer):
            if correct_keys != [correct_answer]:
                errors.append(
                    f"{qpath}.options: expected option {correct_answer!r} alone to have "
                    f"is_correct=True, got {correct_keys}"
                )

    evidence = question.get("evidence_sentence_ids")
    if not isinstance(evidence, list):
        errors.append(f"{qpath}.evidence_sentence_ids: must be a list")
    else:
        for e_idx, sid in enumerate(evidence):
            if not _is_non_empty_str(sid):
                errors.append(
                    f"{qpath}.evidence_sentence_ids[{e_idx}]: must be a non-empty string"
                )
            elif sid not in sentence_ids:
                errors.append(
                    f"{qpath}.evidence_sentence_ids[{e_idx}]: unknown sentence_id {sid!r}"
                )


def _validate_translation_item(
    item: Any,
    tpath: str,
    answer_source: Any,
    allow_missing_answers: bool,
    sentence_ids: set[str],
    seen_question_nos: dict[int, str],
    errors: list[str],
    warnings: list[str],
) -> None:
    if not isinstance(item, dict):
        errors.append(f"{tpath}: must be an object")
        return

    _record_question_no(item.get("question_no"), tpath, seen_question_nos, errors)

    sid = item.get("sentence_id")
    if not _is_non_empty_str(sid):
        errors.append(f"{tpath}.sentence_id: must be a non-empty string")
    elif sid not in sentence_ids:
        errors.append(f"{tpath}.sentence_id: unknown sentence_id {sid!r}")

    if not _is_non_empty_str(item.get("underlined_en")):
        errors.append(f"{tpath}.underlined_en: must be a non-empty string")

    official_zh = item.get("official_zh")
    if official_zh is None:
        if answer_source == "missing_in_pdf" and allow_missing_answers:
            warnings.append(
                f"{tpath}.official_zh: null allowed in draft mode (missing_in_pdf)"
            )
        else:
            errors.append(
                f"{tpath}.official_zh: null disallowed unless "
                "answer_source=='missing_in_pdf' with allow_missing_answers=True"
            )
    elif not _is_non_empty_str(official_zh):
        errors.append(f"{tpath}.official_zh: must be a non-empty string or null")

    score_chunks = item.get("score_chunks")
    if not isinstance(score_chunks, list) or len(score_chunks) == 0:
        errors.append(f"{tpath}.score_chunks: must be a non-empty list")
    else:
        for c_idx, chunk in enumerate(score_chunks):
            if not isinstance(chunk, dict) or not _is_non_empty_str(chunk.get("en_chunk")):
                errors.append(
                    f"{tpath}.score_chunks[{c_idx}].en_chunk: must be a non-empty string"
                )

    if not _is_non_empty_str(item.get("polished_zh")):
        errors.append(f"{tpath}.polished_zh: must be a non-empty string")


def _validate_writing_task(
    task: Any,
    wpath: str,
    base_dir: Path,
    vocab_ids: set[str],
    seen_question_nos: dict[int, str],
    errors: list[str],
) -> None:
    if not isinstance(task, dict):
        errors.append(f"{wpath}: must be an object")
        return

    _record_question_no(task.get("question_no"), wpath, seen_question_nos, errors)

    word_limit = task.get("word_limit")
    min_words: int | None = None
    max_words: int | None = None
    if not isinstance(word_limit, dict):
        errors.append(f"{wpath}.word_limit: must be an object")
    else:
        wl_min = word_limit.get("min")
        wl_max = word_limit.get("max")
        wl_target = word_limit.get("target_text")
        if not _is_int(wl_min) or wl_min < 1:
            errors.append(f"{wpath}.word_limit.min: must be a positive integer")
        else:
            min_words = wl_min
        if not _is_int(wl_max) or wl_max < 1:
            errors.append(f"{wpath}.word_limit.max: must be a positive integer")
        else:
            max_words = wl_max
        if min_words is not None and max_words is not None and max_words < min_words:
            errors.append(
                f"{wpath}.word_limit: max ({max_words}) must be >= min ({min_words})"
            )
        if not _is_non_empty_str(wl_target):
            errors.append(f"{wpath}.word_limit.target_text: must be a non-empty string")

    essay = task.get("model_essay")
    if not isinstance(essay, dict):
        errors.append(f"{wpath}.model_essay: must be an object")
    else:
        origin = essay.get("content_origin")
        if origin != "authored_model_essay":
            errors.append(
                f"{wpath}.model_essay.content_origin: must be 'authored_model_essay', "
                f"got {origin!r}"
            )

        paragraphs = essay.get("paragraphs")
        actual_words = 0
        if not isinstance(paragraphs, list) or len(paragraphs) == 0:
            errors.append(f"{wpath}.model_essay.paragraphs: must be a non-empty list")
        else:
            for p_idx, para in enumerate(paragraphs):
                ppath = f"{wpath}.model_essay.paragraphs[{p_idx}]"
                if not isinstance(para, dict):
                    errors.append(f"{ppath}: must be an object")
                    continue
                para_en = para.get("en")
                if not _is_non_empty_str(para_en):
                    errors.append(f"{ppath}.en: must be a non-empty string")
                else:
                    actual_words += _count_words(para_en)

        declared = essay.get("word_count")
        if not _is_int(declared) or declared < 0:
            errors.append(
                f"{wpath}.model_essay.word_count: must be a non-negative integer"
            )
        elif isinstance(paragraphs, list) and len(paragraphs) > 0:
            if abs(actual_words - declared) > WORD_COUNT_TOLERANCE:
                errors.append(
                    f"{wpath}.model_essay.word_count: declared {declared} differs from "
                    f"actual {actual_words} by more than ±{WORD_COUNT_TOLERANCE}"
                )

        if (
            isinstance(paragraphs, list)
            and len(paragraphs) > 0
            and min_words is not None
            and max_words is not None
        ):
            if not (min_words <= actual_words <= max_words):
                errors.append(
                    f"{wpath}.model_essay: actual word count {actual_words} out of "
                    f"allowed range [{min_words}, {max_words}]"
                )

    vocab_refs = task.get("vocab_refs")
    if not isinstance(vocab_refs, list):
        errors.append(f"{wpath}.vocab_refs: must be a list")
    else:
        for v_idx, vid in enumerate(vocab_refs):
            if not _is_non_empty_str(vid):
                errors.append(f"{wpath}.vocab_refs[{v_idx}]: must be a non-empty string")
            elif vid not in vocab_ids:
                errors.append(f"{wpath}.vocab_refs[{v_idx}]: unknown vocab_id {vid!r}")

    images = task.get("images")
    if not isinstance(images, list):
        errors.append(f"{wpath}.images: must be a list")
    else:
        for i_idx, img in enumerate(images):
            ipath = f"{wpath}.images[{i_idx}]"
            if not isinstance(img, dict):
                errors.append(f"{ipath}: must be an object")
                continue
            rel_path = img.get("path")
            if not _is_non_empty_str(rel_path):
                errors.append(f"{ipath}.path: must be a non-empty string")
                continue
            resolved = base_dir / rel_path
            if not resolved.is_file():
                errors.append(
                    f"{ipath}.path: image file not found at {rel_path!r} ({resolved})"
                )
                continue
            try:
                read_png(resolved)
            except Exception as exc:
                errors.append(
                    f"{ipath}.path: invalid PNG file {rel_path!r}: {exc}"
                )


def _is_empty_other_section(section: dict[str, Any]) -> bool:
    if section.get("type") != "other":
        return False
    return (
        not section.get("paragraphs")
        and not section.get("questions")
        and not section.get("translation_items")
        and section.get("writing_task") is None
    )


def validate_exam(
    exam: dict[str, Any],
    grammar_bank: dict[str, Any],
    base_dir: Path,
    allow_missing_answers: bool = False,
) -> ValidationResult:
    """Validate an exam JSON dictionary against schema, cross-refs, watermarks, and assets."""
    result = ValidationResult()
    errors = result.errors
    warnings = result.warnings
    resolved_base_dir = Path(base_dir)

    if not isinstance(exam, dict):
        errors.append("exam: root must be a JSON object")
        return result

    # 1. Top-level fields & enums
    year = exam.get("year")
    if not _is_int(year) or not (2001 <= year <= 2024):
        errors.append(f"year: must be an integer in 2001..2024, got {year!r}")

    if not _is_non_empty_str(exam.get("title")):
        errors.append("title: must be a non-empty string")

    format_era = exam.get("format_era")
    if format_era not in FORMAT_ERAS:
        errors.append(
            f"format_era: invalid value {format_era!r}; expected one of {sorted(FORMAT_ERAS)}"
        )

    if not _is_non_empty_str(exam.get("source_pdf")):
        errors.append("source_pdf: must be a non-empty string")

    page_count = exam.get("page_count")
    if not _is_int(page_count) or page_count <= 0:
        errors.append(f"page_count: must be a positive integer, got {page_count!r}")

    answer_source = exam.get("answer_source")
    answer_reference_note = exam.get("answer_reference_note")
    if answer_source not in ANSWER_SOURCES:
        errors.append(
            f"answer_source: invalid value {answer_source!r}; "
            f"expected one of {sorted(ANSWER_SOURCES)}"
        )
    elif answer_source == "missing_in_pdf":
        if allow_missing_answers:
            warnings.append(
                "answer_source: 'missing_in_pdf' allowed in draft mode "
                "(--allow-missing-answers)"
            )
        else:
            errors.append(
                "answer_source: 'missing_in_pdf' disallowed in strict mode"
            )
    elif answer_source == "external_verified" and not _is_non_empty_str(
        answer_reference_note
    ):
        errors.append(
            "answer_reference_note: required non-empty string when "
            "answer_source=='external_verified'"
        )

    if answer_reference_note is not None and not isinstance(answer_reference_note, str):
        errors.append("answer_reference_note: must be a string or null")

    answer_summary = exam.get("answer_summary")
    if not isinstance(answer_summary, dict):
        errors.append("answer_summary: must be an object")
        answer_summary_map: dict[str, Any] | None = None
    else:
        answer_summary_map = answer_summary
        for k, v in answer_summary.items():
            if not isinstance(k, str) or not ANSWER_SUMMARY_KEY_RE.match(k):
                errors.append(
                    f"answer_summary[{k!r}]: key must match {ANSWER_SUMMARY_KEY_RE.pattern}"
                )
            if v is not None and not isinstance(v, str):
                errors.append(f"answer_summary[{k!r}]: value must be a string or null")

    status = exam.get("status")
    if status not in STATUSES:
        errors.append(f"status: invalid value {status!r}; expected one of {sorted(STATUSES)}")

    # 2. Watermark scan across all strings except top-level source_pdf
    _scan_watermarks(exam, "", errors, is_root=True)

    # 3. Collect valid grammar IDs
    grammar_ids: set[str] = set()
    if isinstance(grammar_bank, dict) and isinstance(grammar_bank.get("cards"), list):
        for card in grammar_bank["cards"]:
            if isinstance(card, dict) and _is_non_empty_str(card.get("id")):
                grammar_ids.add(card["id"])

    # 4. Validate vocab uniqueness and collect vocab_ids (defer sentence_ids check)
    vocab_ids: set[str] = set()
    vocab_sentence_checks: list[tuple[str, Any]] = []
    vocab_list = exam.get("vocab")
    if not isinstance(vocab_list, list):
        errors.append("vocab: must be a list")
    else:
        for v_idx, entry in enumerate(vocab_list):
            vpath = f"vocab[{v_idx}]"
            if not isinstance(entry, dict):
                errors.append(f"{vpath}: must be an object")
                continue
            vid = entry.get("id")
            if not _is_non_empty_str(vid):
                errors.append(f"{vpath}.id: must be a non-empty string")
            elif vid in vocab_ids:
                errors.append(f"{vpath}.id: duplicate vocab id {vid!r}")
            else:
                vocab_ids.add(vid)

            if not _is_non_empty_str(entry.get("headword")):
                errors.append(f"{vpath}.headword: must be a non-empty string")
            if not _is_non_empty_str(entry.get("context_meaning")):
                errors.append(f"{vpath}.context_meaning: must be a non-empty string")

            category = entry.get("category")
            if category not in VOCAB_CATEGORIES:
                errors.append(
                    f"{vpath}.category: invalid category {category!r}; "
                    f"expected one of {sorted(VOCAB_CATEGORIES)}"
                )

            entry_sids = entry.get("sentence_ids")
            if not isinstance(entry_sids, list):
                errors.append(f"{vpath}.sentence_ids: must be a list")
            else:
                vocab_sentence_checks.append((f"{vpath}.sentence_ids", entry_sids))

    # 5. Pass 1: sections metadata + paragraphs/sentences (builds full sentence_ids)
    sections = exam.get("sections")
    if not isinstance(sections, list) or len(sections) == 0:
        errors.append("sections: must be a non-empty list")
        return result

    seen_section_ids: set[str] = set()
    sentence_ids: set[str] = set()
    has_non_empty_section = False

    for sec_idx, section in enumerate(sections):
        sec_path = f"sections[{sec_idx}]"
        if not isinstance(section, dict):
            errors.append(f"{sec_path}: must be an object")
            continue

        sec_id = section.get("id")
        if not _is_non_empty_str(sec_id):
            errors.append(f"{sec_path}.id: must be a non-empty string")
        elif sec_id in seen_section_ids:
            errors.append(f"{sec_path}.id: duplicate section id {sec_id!r}")
        else:
            seen_section_ids.add(sec_id)

        if not _is_non_empty_str(section.get("section_label")):
            errors.append(f"{sec_path}.section_label: must be a non-empty string")

        sec_type = section.get("type")
        if sec_type not in SECTION_TYPES:
            errors.append(
                f"{sec_path}.type: invalid section type {sec_type!r}; "
                f"expected one of {sorted(SECTION_TYPES)}"
            )
            sec_type = None

        if not _is_empty_other_section(section):
            has_non_empty_section = True

        paragraphs = section.get("paragraphs")
        if sec_type in SECTIONS_REQUIRING_PARAGRAPHS and not isinstance(paragraphs, list):
            errors.append(
                f"{sec_path}.paragraphs: required list for section type {sec_type!r}"
            )
            continue

        if paragraphs is not None:
            if not isinstance(paragraphs, list):
                errors.append(f"{sec_path}.paragraphs: must be a list")
                continue
            for p_idx, para in enumerate(paragraphs):
                ppath = f"{sec_path}.paragraphs[{p_idx}]"
                if not isinstance(para, dict):
                    errors.append(f"{ppath}: must be an object")
                    continue
                pno = para.get("paragraph_no")
                if not _is_int(pno) or pno < 1:
                    errors.append(f"{ppath}.paragraph_no: must be a positive integer")
                sentences = para.get("sentences")
                if not isinstance(sentences, list):
                    errors.append(f"{ppath}.sentences: must be a list")
                    continue
                for s_idx, sent in enumerate(sentences):
                    _validate_sentence(
                        sent,
                        f"{ppath}.sentences[{s_idx}]",
                        sec_type,
                        answer_source,
                        allow_missing_answers,
                        grammar_ids,
                        vocab_ids,
                        sentence_ids,
                        errors,
                        warnings,
                    )

    # 6. Pass 2: questions, translation_items, writing_task
    seen_question_nos: dict[int, str] = {}
    for sec_idx, section in enumerate(sections):
        if not isinstance(section, dict):
            continue
        sec_path = f"sections[{sec_idx}]"
        sec_type = section.get("type") if section.get("type") in SECTION_TYPES else None

        questions = section.get("questions")
        if questions is not None:
            if not isinstance(questions, list):
                errors.append(f"{sec_path}.questions: must be a list")
            else:
                for q_idx, question in enumerate(questions):
                    _validate_question(
                        question,
                        f"{sec_path}.questions[{q_idx}]",
                        sec_type,
                        answer_source,
                        answer_summary_map,
                        allow_missing_answers,
                        sentence_ids,
                        seen_question_nos,
                        errors,
                        warnings,
                    )

        translation_items = section.get("translation_items")
        if translation_items is not None:
            if not isinstance(translation_items, list):
                errors.append(f"{sec_path}.translation_items: must be a list")
            else:
                for t_idx, item in enumerate(translation_items):
                    _validate_translation_item(
                        item,
                        f"{sec_path}.translation_items[{t_idx}]",
                        answer_source,
                        allow_missing_answers,
                        sentence_ids,
                        seen_question_nos,
                        errors,
                        warnings,
                    )

        writing_task = section.get("writing_task")
        if writing_task is not None:
            _validate_writing_task(
                writing_task,
                f"{sec_path}.writing_task",
                resolved_base_dir,
                vocab_ids,
                seen_question_nos,
                errors,
            )

    # 7. Pass 3: contiguous question_no check
    if seen_question_nos:
        sorted_qnos = sorted(seen_question_nos)
        expected_qnos = set(range(sorted_qnos[0], sorted_qnos[-1] + 1))
        missing_qnos = sorted(expected_qnos - set(sorted_qnos))
        if missing_qnos:
            errors.append(
                f"question_no: sequence is not contiguous between "
                f"{sorted_qnos[0]} and {sorted_qnos[-1]}; missing {missing_qnos}"
            )
    elif has_non_empty_section:
        errors.append("question_no: exam contains no questions")

    # 8. Pass 4: vocab[].sentence_ids cross-reference check
    for v_sids_path, entry_sids in vocab_sentence_checks:
        for s_idx, sid in enumerate(entry_sids):
            if not _is_non_empty_str(sid):
                errors.append(f"{v_sids_path}[{s_idx}]: must be a non-empty string")
            elif sid not in sentence_ids:
                errors.append(f"{v_sids_path}[{s_idx}]: unknown sentence_id {sid!r}")

    return result


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _print_messages(label: str, result: ValidationResult) -> None:
    for err in result.errors:
        print(f"[ERROR] {label}: {err}")
    for warn in result.warnings:
        print(f"[WARN] {label}: {warn}")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate exam JSON files and the shared grammar bank."
    )
    target_group = parser.add_mutually_exclusive_group()
    target_group.add_argument(
        "--exam",
        type=Path,
        help="Path to a single exam JSON file to validate.",
    )
    target_group.add_argument(
        "--all",
        action="store_true",
        help="Validate all exam JSON files under <base-dir>/data/.",
    )
    parser.add_argument(
        "--bank",
        type=Path,
        default=Path("exams/grammar_bank.json"),
        help="Path to grammar_bank.json (default: exams/grammar_bank.json).",
    )
    parser.add_argument(
        "--base-dir",
        type=Path,
        default=None,
        help=(
            "Base directory for resolving relative asset paths "
            "(default: exam_path.parent.parent when --exam is used, else exams)."
        ),
    )
    parser.add_argument(
        "--allow-missing-answers",
        action="store_true",
        help="Allow missing_in_pdf answers with warnings (draft mode).",
    )
    parser.add_argument(
        "--bank-only",
        action="store_true",
        help="Validate only the grammar bank JSON.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    bank_path: Path = args.bank
    try:
        bank_data = _load_json(bank_path)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"[ERROR] {bank_path}: failed to load grammar bank: {exc}")
        return 1

    bank_result = validate_grammar_bank(bank_data)
    _print_messages(str(bank_path), bank_result)

    total_errors = len(bank_result.errors)
    total_warnings = len(bank_result.warnings)

    if args.bank_only:
        if total_errors:
            return 1
        print(f"OK: {bank_path} ({len(bank_data.get('cards', []))} cards, {total_warnings} warnings)")
        return 0

    if args.exam is not None:
        exam_path: Path = args.exam
        base_dir = (
            args.base_dir
            if args.base_dir is not None
            else exam_path.resolve().parent.parent
        )
        exam_paths = [exam_path]
    else:
        base_dir = args.base_dir if args.base_dir is not None else Path("exams")
        data_dir = base_dir / "data"
        exam_paths = sorted(data_dir.glob("*.json")) if data_dir.is_dir() else []

    checked = 0
    for path in exam_paths:
        checked += 1
        try:
            exam_data = _load_json(path)
        except (OSError, json.JSONDecodeError) as exc:
            print(f"[ERROR] {path}: failed to load exam JSON: {exc}")
            total_errors += 1
            continue
        res = validate_exam(
            exam_data,
            bank_data,
            base_dir,
            allow_missing_answers=args.allow_missing_answers,
        )
        _print_messages(str(path), res)
        total_errors += len(res.errors)
        total_warnings += len(res.warnings)

    if total_errors:
        return 1

    print(
        f"OK: validated {checked} exam(s) and {bank_path} "
        f"({total_warnings} warnings)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
