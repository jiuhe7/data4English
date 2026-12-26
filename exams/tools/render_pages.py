"""CLI tool to render exam PDF pages via pdftoppm and crop PNG regions."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from png_utils import crop_png, dark_pixel_ratio, read_png  # noqa: E402

PAGE_FILE_RE = re.compile(r"^page-(\d+)\.png$")
DEFAULT_BLANK_RATIO_THRESHOLD = 0.002


def _default_pdf_path(year: int) -> Path:
    return Path(f"真题/真题及答案速查（2001-2024）/{year}年真题及答案速查【公众号：南山 小菊花】.pdf")


def _default_out_dir(year: int) -> Path:
    return Path(f"exams/raw_pages/{year}")


def _parse_box(raw: str) -> tuple[int, int, int, int]:
    parts = [part.strip() for part in raw.split(",")]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError("Box must have exactly 4 comma-separated integers: L,T,R,B")
    try:
        left, top, right, bottom = (int(part) for part in parts)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Box coordinates must be integers: L,T,R,B") from exc
    return (left, top, right, bottom)


def _positive_int(raw: str) -> int:
    try:
        value = int(raw)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Expected positive integer, got {raw!r}") from exc
    if value <= 0:
        raise argparse.ArgumentTypeError(f"Expected positive integer, got {value}")
    return value


def _non_negative_int(raw: str) -> int:
    try:
        value = int(raw)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Expected non-negative integer, got {raw!r}") from exc
    if value < 0:
        raise argparse.ArgumentTypeError(f"Expected non-negative integer, got {value}")
    return value


def _cmd_render(args: argparse.Namespace) -> int:
    pdf_path = Path(args.pdf) if args.pdf is not None else _default_pdf_path(args.year)
    out_dir = Path(args.out_dir) if args.out_dir is not None else _default_out_dir(args.year)

    if not pdf_path.is_file():
        print(f"Error: PDF not found: {pdf_path}", file=sys.stderr)
        return 1

    out_dir.mkdir(parents=True, exist_ok=True)
    # Remove stale page-*.png files before rendering so manifests never mix runs.
    for entry in list(out_dir.iterdir()):
        if entry.is_file() and PAGE_FILE_RE.match(entry.name):
            entry.unlink()

    prefix = out_dir / "page"
    if args.scale_to > 0:
        cmd = ["pdftoppm", "-png", "-scale-to", str(args.scale_to), str(pdf_path), str(prefix)]
    else:
        cmd = ["pdftoppm", "-png", "-r", str(args.dpi), str(pdf_path), str(prefix)]
    subprocess.run(cmd, check=True)

    page_entries: list[tuple[int, Path]] = []
    for entry in out_dir.iterdir():
        if not entry.is_file():
            continue
        match = PAGE_FILE_RE.match(entry.name)
        if match:
            page_entries.append((int(match.group(1)), entry))
    page_entries.sort(key=lambda item: item[0])

    if not page_entries:
        print(f"Error: pdftoppm produced no page-*.png files in {out_dir}", file=sys.stderr)
        return 1

    pages: list[dict[str, object]] = []
    for page_no, page_path in page_entries:
        img = read_png(page_path)
        ratio = dark_pixel_ratio(img)
        pages.append(
            {
                "page_no": page_no,
                "file": page_path.name,
                "width": img.width,
                "height": img.height,
                "dark_ratio": ratio,
                "is_blank": ratio < DEFAULT_BLANK_RATIO_THRESHOLD,
            }
        )

    manifest = {
        "year": args.year,
        "source_pdf": pdf_path.as_posix(),
        "dpi": args.dpi,
        "page_count": len(pages),
        "pages": pages,
    }
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return 0


def _cmd_crop(args: argparse.Namespace) -> int:
    crop_png(Path(args.src), Path(args.dst), args.box)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Render exam PDF pages with pdftoppm and crop PNG regions."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    render_parser = subparsers.add_parser(
        "render",
        help="Render a PDF into page-*.png images and write manifest.json.",
    )
    render_parser.add_argument("--year", type=int, required=True, help="Exam year.")
    render_parser.add_argument(
        "--dpi",
        type=_positive_int,
        default=200,
        help="Rendering resolution in DPI when --scale-to is 0 (default: 200).",
    )
    render_parser.add_argument(
        "--scale-to",
        type=_non_negative_int,
        default=2200,
        help="Cap max page dimension via pdftoppm -scale-to (default: 2200; 0 disables cap).",
    )
    render_parser.add_argument(
        "--pdf",
        type=Path,
        default=None,
        help="Input PDF path (defaults to the standard 真题 path for --year).",
    )
    render_parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Output directory (default: exams/raw_pages/{year}).",
    )
    render_parser.set_defaults(func=_cmd_render)

    crop_parser = subparsers.add_parser(
        "crop",
        help="Crop a PNG image to box L,T,R,B.",
    )
    crop_parser.add_argument("--src", type=Path, required=True, help="Source PNG path.")
    crop_parser.add_argument("--dst", type=Path, required=True, help="Destination PNG path.")
    crop_parser.add_argument(
        "--box",
        type=_parse_box,
        required=True,
        metavar="L,T,R,B",
        help="Crop box coordinates as comma-separated ints.",
    )
    crop_parser.set_defaults(func=_cmd_crop)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
