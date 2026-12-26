"""Build the cross-year vocabulary index and optionally backfill core matches."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from vocab_matcher import CoreVocabIndex, normalize_headword
except ImportError:  # pragma: no cover - package import fallback
    from .vocab_matcher import CoreVocabIndex, normalize_headword


def _build_sentence_map(exam: dict[str, Any]) -> dict[str, tuple[str, str]]:
    sentence_map: dict[str, tuple[str, str]] = {}
    for section in exam.get("sections") or ():
        for paragraph in section.get("paragraphs") or ():
            for sentence in paragraph.get("sentences") or ():
                sid = sentence.get("id")
                if sid:
                    sentence_map[sid] = (
                        sentence.get("en", ""),
                        sentence.get("zh", ""),
                    )
    return sentence_map


def _pick_sample_sentence(
    sentence_ids: list[str],
    sentence_map: dict[str, tuple[str, str]],
) -> tuple[str, str]:
    for sid in sentence_ids:
        if sid in sentence_map:
            return sentence_map[sid]
    return ("", "")


def build_index(
    exam_paths: list[Path],
    words_path: Path,
    out_path: Path | None = None,
    write_back: bool = False,
) -> dict[str, Any]:
    """Aggregate vocabulary entries across exam JSONs against core words."""
    index = CoreVocabIndex.from_json_path(Path(words_path))
    exam_years: set[int] = set()
    groups: dict[str, dict[str, Any]] = {}

    for raw_exam_path in exam_paths:
        exam_path = Path(raw_exam_path)
        exam = json.loads(exam_path.read_text(encoding="utf-8"))
        year = int(exam["year"])
        exam_years.add(year)
        sentence_map = _build_sentence_map(exam)

        for entry in exam.get("vocab") or ():
            headword = entry["headword"]
            category = entry.get("category", "")
            key = normalize_headword(headword)
            if not key:
                raise ValueError(
                    f"Empty normalized headword for vocab entry {entry.get('id')!r} in {exam_path}"
                )

            match = index.match(headword, category)
            in_core = match is not None
            matched_word = match.matched_core_word if match is not None else None
            core_unit = match.core_unit if match is not None else None

            entry["in_core_vocab"] = in_core
            entry["matched_core_word"] = matched_word
            entry["core_unit"] = core_unit

            sentence_ids = list(entry.get("sentence_ids") or ())
            sample_en, sample_zh = _pick_sample_sentence(sentence_ids, sentence_map)

            item = {
                "year": year,
                "id": entry["id"],
                "headword": headword,
                "pos": entry.get("pos", ""),
                "category": category,
                "context_meaning": entry.get("context_meaning", ""),
                "base_meaning": entry.get("base_meaning"),
                "note": entry.get("note", ""),
                "sentence_ids": sentence_ids,
                "sample_en": sample_en,
                "sample_zh": sample_zh,
            }

            if key not in groups:
                groups[key] = {
                    "key": key,
                    "headword": headword,
                    "category": category,
                    "in_core_vocab": in_core,
                    "matched_core_word": matched_word,
                    "core_unit": core_unit,
                    "years": {year},
                    "items": [item],
                }
            else:
                group = groups[key]
                group["years"].add(year)
                group["items"].append(item)
                if category == "rare_meaning":
                    group["category"] = "rare_meaning"
                if not group["in_core_vocab"] and in_core:
                    group["in_core_vocab"] = True
                    group["matched_core_word"] = matched_word
                    group["core_unit"] = core_unit

        if write_back:
            exam_path.write_text(
                json.dumps(exam, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )

    entries: list[dict[str, Any]] = []
    for group in groups.values():
        sorted_years = sorted(group["years"])
        sorted_items = sorted(group["items"], key=lambda it: (it["year"], it["id"]))
        entries.append(
            {
                "key": group["key"],
                "headword": group["headword"],
                "category": group["category"],
                "in_core_vocab": group["in_core_vocab"],
                "matched_core_word": group["matched_core_word"],
                "core_unit": group["core_unit"],
                "years": sorted_years,
                "occurrence_count": len(sorted_items),
                "items": sorted_items,
            }
        )

    entries.sort(key=lambda e: (-len(e["years"]), -e["occurrence_count"], e["key"]))

    result: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "source_word_count": len(index),
        "exam_years": sorted(exam_years),
        "entries": entries,
    }

    if out_path is not None:
        destination = Path(out_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    return result


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build cross-year exam vocabulary index against core words."
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path("exams/data"),
        help="Directory containing exam JSON files (default: exams/data).",
    )
    parser.add_argument(
        "--words-json",
        type=Path,
        default=Path("english_review/assets/data/words.json"),
        help="Path to core words JSON (default: english_review/assets/data/words.json).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("exams/vocab_index.json"),
        help="Output path for vocab index JSON (default: exams/vocab_index.json).",
    )
    parser.add_argument(
        "--write-back",
        action="store_true",
        help="Write matched core vocab fields back into each exam JSON.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    exam_paths = sorted(args.data_dir.glob("*.json")) if args.data_dir.exists() else []
    result = build_index(
        exam_paths=exam_paths,
        words_path=args.words_json,
        out_path=args.out,
        write_back=args.write_back,
    )
    matched_count = sum(1 for entry in result["entries"] if entry["in_core_vocab"])
    print(
        f"Indexed {len(result['entries'])} entries ({matched_count} in core vocab) "
        f"across {len(result['exam_years'])} exam year(s) -> {args.out}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
