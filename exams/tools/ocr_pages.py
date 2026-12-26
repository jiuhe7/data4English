"""Offline OCR extractor using RapidOCR inside exams/.venv.

Usage (run with exams/.venv/Scripts/python.exe):
    exams/.venv/Scripts/python.exe exams/tools/ocr_pages.py --years 2022 2021
    exams/.venv/Scripts/python.exe exams/tools/ocr_pages.py --all
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from rapidocr import RapidOCR

RAW_PAGES_DIR = Path("exams/raw_pages")
RAW_OCR_DIR = Path("exams/raw_ocr")


def _normalize_results(out: object) -> list[tuple[object, str, float]]:
    boxes = getattr(out, "boxes", None)
    txts = getattr(out, "txts", None)
    scores = getattr(out, "scores", None)
    if boxes is None or txts is None or scores is None:
        return []
    return list(zip(boxes, txts, scores))


def _sort_lines(results: list | None) -> list[dict]:
    if not results:
        return []
    items = []
    for box, text, score in results:
        ys = [pt[1] for pt in box]
        xs = [pt[0] for pt in box]
        top_y = float(min(ys))
        bot_y = float(max(ys))
        mid_y = (top_y + bot_y) / 2.0
        left_x = float(min(xs))
        right_x = float(max(xs))
        height = max(1.0, bot_y - top_y)
        items.append(
            {
                "text": text.strip(),
                "score": round(float(score), 4),
                "box": [round(left_x, 1), round(top_y, 1), round(right_x, 1), round(bot_y, 1)],
                "_mid_y": mid_y,
                "_height": height,
                "_left_x": left_x,
            }
        )
    items.sort(key=lambda it: (it["_mid_y"], it["_left_x"]))

    # Group items that share roughly the same horizontal baseline into rows.
    rows: list[list[dict]] = []
    for it in items:
        if not rows:
            rows.append([it])
            continue
        prev_row = rows[-1]
        ref_y = sum(x["_mid_y"] for x in prev_row) / len(prev_row)
        ref_h = sum(x["_height"] for x in prev_row) / len(prev_row)
        tol = max(10.0, 0.55 * min(ref_h, it["_height"]))
        if abs(it["_mid_y"] - ref_y) <= tol:
            prev_row.append(it)
        else:
            rows.append([it])

    ordered: list[dict] = []
    for row in rows:
        row.sort(key=lambda x: x["_left_x"])
        for x in row:
            ordered.append(
                {
                    "text": x["text"],
                    "score": x["score"],
                    "box": x["box"],
                }
            )
    return ordered


def _rows_to_text(items: list[dict]) -> str:
    if not items:
        return ""
    lines: list[str] = []
    cur: list[str] = [items[0]["text"]]
    prev_mid = (items[0]["box"][1] + items[0]["box"][3]) / 2.0
    prev_h = max(1.0, items[0]["box"][3] - items[0]["box"][1])
    for it in items[1:]:
        mid = (it["box"][1] + it["box"][3]) / 2.0
        h = max(1.0, it["box"][3] - it["box"][1])
        tol = max(10.0, 0.55 * min(prev_h, h))
        if abs(mid - prev_mid) <= tol:
            cur.append(it["text"])
        else:
            lines.append("  ".join(cur))
            cur = [it["text"]]
            prev_mid = mid
            prev_h = h
    if cur:
        lines.append("  ".join(cur))
    return "\n".join(lines) + "\n"


def ocr_year(ocr: RapidOCR, year: int, pages_filter: set[int] | None = None, force: bool = False) -> tuple[int, float]:
    t0 = time.time()
    src_dir = RAW_PAGES_DIR / str(year)
    manifest_path = src_dir / "manifest.json"
    if not manifest_path.is_file():
        print(f"[SKIP] {year}: manifest.json not found at {manifest_path}", file=sys.stderr)
        return 0, 0.0

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    out_dir = RAW_OCR_DIR / str(year)
    out_dir.mkdir(parents=True, exist_ok=True)

    processed = 0
    for pg in manifest["pages"]:
        pno = int(pg["page_no"])
        if pages_filter is not None and pno not in pages_filter:
            continue
        if pg.get("is_blank"):
            continue
        txt_path = out_dir / f"page-{pno:02d}.txt"
        json_path = out_dir / f"page-{pno:02d}.json"
        if not force and txt_path.is_file() and json_path.is_file():
            continue

        img_path = src_dir / pg["file"]
        out = ocr(str(img_path))
        ordered = _sort_lines(_normalize_results(out))
        txt_path.write_text(_rows_to_text(ordered), encoding="utf-8")
        json_path.write_text(
            json.dumps(
                {
                    "year": year,
                    "page_no": pno,
                    "width": pg["width"],
                    "height": pg["height"],
                    "lines": ordered,
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        processed += 1

    return processed, time.time() - t0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline RapidOCR extraction for rendered exam pages.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--years", type=int, nargs="+", help="Specific exam years to OCR.")
    group.add_argument("--all", action="store_true", help="OCR all years under exams/raw_pages/ (excluding already-published 2004/2023/2024 unless --force).")
    parser.add_argument("--pages", type=int, nargs="+", default=None, help="Specific page numbers (only meaningful with single year).")
    parser.add_argument("--force", action="store_true", help="Re-run OCR even if txt/json already exist.")
    args = parser.parse_args(argv)

    if args.all:
        years = sorted(
            int(p.name) for p in RAW_PAGES_DIR.iterdir()
            if p.is_dir() and p.name.isdigit()
        )
        if not args.force:
            # Skip already-completed exam years.
            done = {2004, 2023, 2024}
            years = [y for y in years if y not in done]
    else:
        years = args.years

    pages_filter = set(args.pages) if args.pages else None
    print(f"Initializing RapidOCR for years: {years} ...")
    ocr = RapidOCR()
    for y in years:
        count, elapsed = ocr_year(ocr, y, pages_filter=pages_filter, force=args.force)
        print(f"OCR {y}: {count} page(s) in {elapsed:.1f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
