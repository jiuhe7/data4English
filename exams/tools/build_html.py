"""Offline single-file HTML compiler for Kaoyan English I exams and index."""

from __future__ import annotations

import argparse
import base64
import json
import re
import sys
from pathlib import Path
from typing import Any

try:
    from html_template import render_exam_html, render_index_html
    from png_utils import read_png
    from validate import GRAMMAR_CATEGORIES, validate_exam
except ImportError:  # pragma: no cover - package import fallback
    from .html_template import render_exam_html, render_index_html
    from .png_utils import read_png
    from .validate import GRAMMAR_CATEGORIES, validate_exam

YEAR_FILE_RE = re.compile(r"^(200[1-9]|201[0-9]|202[0-4])\.json$")
ALL_YEARS: tuple[int, ...] = tuple(range(2024, 2000, -1))


def safe_json_for_script(obj: object) -> str:
    """Serialize obj to JSON safely embeddable inside an HTML <script> element."""
    return (
        json.dumps(obj, ensure_ascii=False)
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _collect_referenced_grammar_ids(exam: dict[str, Any]) -> set[str]:
    refs: set[str] = set()
    for section in exam.get("sections") or ():
        for para in section.get("paragraphs") or ():
            for sent in para.get("sentences") or ():
                for tag in sent.get("grammar_tags") or ():
                    if isinstance(tag, str) and tag:
                        refs.add(tag)
    return refs


def _encode_writing_images(exam: dict[str, Any], base_dir: Path) -> dict[str, str]:
    image_map: dict[str, str] = {}
    for section in exam.get("sections") or ():
        task = section.get("writing_task")
        if not isinstance(task, dict):
            continue
        for img in task.get("images") or ():
            rel_path = img.get("path")
            if not isinstance(rel_path, str) or not rel_path.strip():
                raise ValueError("writing_task.images[].path must be a non-empty string")
            if rel_path in image_map:
                continue
            resolved = base_dir / rel_path
            if not resolved.is_file():
                raise FileNotFoundError(f"Writing prompt image not found: {resolved}")
            # Validates PNG signature, chunks, CRC, and scanlines; raises ValueError if corrupt.
            read_png(resolved)
            b64 = base64.b64encode(resolved.read_bytes()).decode("ascii")
            image_map[rel_path] = f"data:image/png;base64,{b64}"
    return image_map


def build_exam_html(
    exam_path: Path,
    bank_path: Path,
    out_path: Path,
    allow_missing_answers: bool = False,
    base_dir: Path | None = None,
) -> Path:
    """Validate one exam JSON and compile it into a standalone offline HTML file."""
    resolved_exam_path = Path(exam_path)
    resolved_bank_path = Path(bank_path)
    resolved_out_path = Path(out_path)
    resolved_base_dir = Path(base_dir) if base_dir is not None else resolved_exam_path.parent.parent

    exam = _load_json(resolved_exam_path)
    bank = _load_json(resolved_bank_path)

    validation = validate_exam(
        exam,
        bank,
        resolved_base_dir,
        allow_missing_answers=allow_missing_answers,
    )
    if not validation.ok:
        summary = "; ".join(validation.errors[:10])
        if len(validation.errors) > 10:
            summary += f" ... (+{len(validation.errors) - 10} more)"
        raise ValueError(f"Exam validation failed for {resolved_exam_path}: {summary}")

    image_map = _encode_writing_images(exam, resolved_base_dir)

    referenced_ids = _collect_referenced_grammar_ids(exam)
    grammar_cards = [
        card for card in (bank.get("cards") or ()) if card.get("id") in referenced_ids
    ]

    is_draft_missing = exam.get("answer_source") == "missing_in_pdf"

    payload = {
        "exam": exam,
        "grammarCards": grammar_cards,
        "imageMap": image_map,
        "isDraftMissingAnswers": is_draft_missing,
    }
    payload_json = safe_json_for_script(payload)

    html_content = render_exam_html(
        year=int(exam["year"]),
        title=str(exam.get("title", f"{exam['year']}年考研英语一")),
        format_era=str(exam.get("format_era", "")),
        status=str(exam.get("status", "draft")),
        answer_source=str(exam.get("answer_source", "")),
        answer_reference_note=exam.get("answer_reference_note"),
        is_draft_missing_answers=is_draft_missing,
        payload_json=payload_json,
    )

    resolved_out_path.parent.mkdir(parents=True, exist_ok=True)
    resolved_out_path.write_text(html_content, encoding="utf-8")
    return resolved_out_path


def _summarize_exam(exam: dict[str, Any]) -> dict[str, Any]:
    question_count = 0
    complex_count = 0
    for section in exam.get("sections") or ():
        question_count += len(section.get("questions") or ())
        question_count += len(section.get("translation_items") or ())
        if section.get("writing_task") is not None:
            question_count += 1
        for para in section.get("paragraphs") or ():
            for sent in para.get("sentences") or ():
                if sent.get("is_complex"):
                    complex_count += 1

    year = int(exam["year"])
    return {
        "year": year,
        "completed": True,
        "href": f"./{year}_英语一交互精读.html",
        "title": str(exam.get("title", "")),
        "format_era": str(exam.get("format_era", "")),
        "status": str(exam.get("status", "draft")),
        "answer_source": str(exam.get("answer_source", "")),
        "isDraftMissingAnswers": exam.get("answer_source") == "missing_in_pdf",
        "questionCount": question_count,
        "complexSentenceCount": complex_count,
        "vocabCount": len(exam.get("vocab") or ()),
    }


def _aggregate_grammar_examples(exams: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    examples: dict[str, list[dict[str, Any]]] = {}
    for exam in sorted(exams, key=lambda e: int(e["year"]), reverse=True):
        year = int(exam["year"])
        for section in exam.get("sections") or ():
            section_label = str(section.get("section_label", ""))
            for para in section.get("paragraphs") or ():
                for sent in para.get("sentences") or ():
                    sid = sent.get("id")
                    if not sid:
                        continue
                    for tag in sent.get("grammar_tags") or ():
                        examples.setdefault(tag, []).append({
                            "year": year,
                            "section_label": section_label,
                            "sentence_id": sid,
                            "href": f"./{year}_英语一交互精读.html#{sid}",
                            "en": sent.get("en", ""),
                            "zh": sent.get("zh", ""),
                            "difficulty": sent.get("difficulty", 1),
                        })
    return examples


def _fallback_vocab_index(exams: list[dict[str, Any]]) -> dict[str, Any]:
    groups: dict[str, dict[str, Any]] = {}
    years_seen: set[int] = set()
    for exam in sorted(exams, key=lambda e: int(e["year"]), reverse=True):
        year = int(exam["year"])
        years_seen.add(year)
        sent_map: dict[str, tuple[str, str]] = {}
        for section in exam.get("sections") or ():
            for para in section.get("paragraphs") or ():
                for sent in para.get("sentences") or ():
                    if sent.get("id"):
                        sent_map[sent["id"]] = (sent.get("en", ""), sent.get("zh", ""))
        for entry in exam.get("vocab") or ():
            hw = str(entry.get("headword", "")).strip()
            if not hw:
                continue
            key = hw.lower()
            sids = list(entry.get("sentence_ids") or ())
            sample_en, sample_zh = ("", "")
            for sid in sids:
                if sid in sent_map:
                    sample_en, sample_zh = sent_map[sid]
                    break
            item = {
                "year": year,
                "id": entry.get("id", ""),
                "headword": hw,
                "pos": entry.get("pos", ""),
                "category": entry.get("category", "exam_core"),
                "context_meaning": entry.get("context_meaning", ""),
                "base_meaning": entry.get("base_meaning"),
                "note": entry.get("note", ""),
                "sentence_ids": sids,
                "sample_en": sample_en,
                "sample_zh": sample_zh,
            }
            if key not in groups:
                groups[key] = {
                    "key": key,
                    "headword": hw,
                    "category": item["category"],
                    "in_core_vocab": bool(entry.get("in_core_vocab", False)),
                    "matched_core_word": entry.get("matched_core_word"),
                    "core_unit": entry.get("core_unit"),
                    "years": {year},
                    "items": [item],
                }
            else:
                grp = groups[key]
                grp["years"].add(year)
                grp["items"].append(item)
                if item["category"] == "rare_meaning":
                    grp["category"] = "rare_meaning"
                if not grp["in_core_vocab"] and entry.get("in_core_vocab"):
                    grp["in_core_vocab"] = True
                    grp["matched_core_word"] = entry.get("matched_core_word")
                    grp["core_unit"] = entry.get("core_unit")

    entries = []
    for grp in groups.values():
        sorted_years = sorted(grp["years"], reverse=True)
        entries.append({
            "key": grp["key"],
            "headword": grp["headword"],
            "category": grp["category"],
            "in_core_vocab": grp["in_core_vocab"],
            "matched_core_word": grp["matched_core_word"],
            "core_unit": grp["core_unit"],
            "years": sorted_years,
            "occurrence_count": len(grp["items"]),
            "items": grp["items"],
        })
    entries.sort(key=lambda e: (-len(e["years"]), -e["occurrence_count"], e["key"]))
    return {
        "generated_at": "",
        "source_word_count": 0,
        "exam_years": sorted(years_seen),
        "entries": entries,
    }


def build_index_html(
    data_dir: Path,
    bank_path: Path,
    vocab_index_path: Path | None,
    out_path: Path,
) -> Path:
    """Compile the standalone offline index.html for 2001–2024 exams, grammar bank, and vocab."""
    resolved_data_dir = Path(data_dir)
    resolved_bank_path = Path(bank_path)
    resolved_out_path = Path(out_path)

    bank = _load_json(resolved_bank_path)
    grammar_cards = list(bank.get("cards") or ())

    exams_by_year: dict[int, dict[str, Any]] = {}
    if resolved_data_dir.is_dir():
        for path in sorted(resolved_data_dir.iterdir()):
            if path.is_file() and YEAR_FILE_RE.match(path.name):
                exam = _load_json(path)
                exams_by_year[int(exam["year"])] = exam

    year_entries: list[dict[str, Any]] = []
    for year in ALL_YEARS:
        if year in exams_by_year:
            year_entries.append(_summarize_exam(exams_by_year[year]))
        else:
            year_entries.append({"year": year, "completed": False})

    completed_exams = list(exams_by_year.values())
    grammar_examples = _aggregate_grammar_examples(completed_exams)

    if vocab_index_path is not None and Path(vocab_index_path).is_file():
        vocab_index = _load_json(Path(vocab_index_path))
    else:
        vocab_index = _fallback_vocab_index(completed_exams)

    # Sort category pills stably using schema category list + any extra categories present.
    present_cats = {c.get("category") for c in grammar_cards if c.get("category")}
    ordered_cats = [cat for cat in sorted(GRAMMAR_CATEGORIES) if cat in present_cats]
    for cat in sorted(present_cats):
        if cat not in ordered_cats:
            ordered_cats.append(cat)

    payload = {
        "years": year_entries,
        "grammarCards": grammar_cards,
        "grammarExamples": grammar_examples,
        "vocabIndex": vocab_index,
    }
    payload_json = safe_json_for_script(payload)

    html_content = render_index_html(
        year_entries=year_entries,
        grammar_categories=ordered_cats,
        grammar_card_count=len(grammar_cards),
        vocab_entry_count=len(vocab_index.get("entries") or ()),
        completed_count=len(completed_exams),
        payload_json=payload_json,
    )

    resolved_out_path.parent.mkdir(parents=True, exist_ok=True)
    resolved_out_path.write_text(html_content, encoding="utf-8")
    return resolved_out_path


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compile Kaoyan English I JSON data into standalone offline HTML files."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--exam", type=Path, help="Path to a single exam YYYY.json file.")
    mode.add_argument(
        "--all",
        action="store_true",
        help="Build all YYYY.json exams in --data-dir and generate index.html.",
    )
    parser.add_argument("--data-dir", type=Path, default=Path("exams/data"))
    parser.add_argument("--bank", type=Path, default=Path("exams/grammar_bank.json"))
    parser.add_argument("--vocab-index", type=Path, default=Path("exams/vocab_index.json"))
    parser.add_argument("--out-dir", type=Path, default=Path("exams/output/html"))
    parser.add_argument("--allow-missing-answers", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.exam is not None:
        exam = _load_json(args.exam)
        year = int(exam["year"])
        out_path = out_dir / f"{year}_英语一交互精读.html"
        written = build_exam_html(
            args.exam,
            args.bank,
            out_path,
            allow_missing_answers=args.allow_missing_answers,
        )
        print(f"Built {written}")
        return 0

    if args.all:
        exam_paths = (
            sorted(
                p
                for p in args.data_dir.iterdir()
                if p.is_file() and YEAR_FILE_RE.match(p.name)
            )
            if args.data_dir.is_dir()
            else []
        )
        for ep in exam_paths:
            exam = _load_json(ep)
            year = int(exam["year"])
            out_path = out_dir / f"{year}_英语一交互精读.html"
            written = build_exam_html(
                ep,
                args.bank,
                out_path,
                allow_missing_answers=args.allow_missing_answers,
            )
            print(f"Built {written}")

        idx_path = build_index_html(
            args.data_dir,
            args.bank,
            args.vocab_index,
            out_dir / "index.html",
        )
        print(f"Built {idx_path}")
        return 0

    idx_path = build_index_html(
        args.data_dir,
        args.bank,
        args.vocab_index,
        out_dir / "index.html",
    )
    print(f"Built {idx_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
