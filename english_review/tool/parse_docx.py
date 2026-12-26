"""把 ../vocabulary 和 ../sentence 下的 docx 解析成 App 使用的 JSON。

用法（在 english_review 目录下）：
    python tool/parse_docx.py

输出：
    tool/build/words.json        单词（含派生词）
    tool/build/sentences_raw.json 例句（尚未翻译）
翻译后的例句由 tool/merge_translations.py 合并到 assets/data/。
"""
import html
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # .../English
OUT = Path(__file__).resolve().parent / "build"

DAY_RE = re.compile(r"^[\s#*]*Day\s*(\d+)[\s*]*(.*)$", re.IGNORECASE)
POS_RE = re.compile(r"^\s*(.+?)\s*\(([a-z./\s]+)\)\s*(.*)$")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def docx_lines(path: Path) -> list[str]:
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    xml = re.sub(r"<w:br[^>]*/>", "\n", xml)
    xml = re.sub(r"<w:tab/>", "\t", xml)
    xml = xml.replace("</w:p>", "\n")
    text = html.unescape(re.sub(r"<[^>]+>", "", xml))
    return [l.strip() for l in text.split("\n")]


def strip_md(s: str) -> str:
    return s.replace("**", "").strip()


def parse_entry(part: str):
    part = strip_md(part)
    if part in ("", "-", "—", "\u2013", "无", "N/A"):
        return None
    m = POS_RE.match(part)
    if not m:
        return {"word": part, "pos": "", "meaning": ""}
    return {"word": m.group(1).strip(), "pos": m.group(2).replace(" ", ""), "meaning": m.group(3).strip()}


def list_no(path: Path) -> int:
    return int(re.search(r"(\d+)", path.stem).group(1))


def parse_vocabulary():
    words, seen = [], set()
    for f in sorted((ROOT / "vocabulary").glob("*.docx"), key=list_no):
        ln, day = list_no(f), None
        for line in docx_lines(f):
            line = strip_md(line)
            if not line:
                continue
            m = DAY_RE.match(line)
            if m:
                day = int(m.group(1))
                line = m.group(2).strip()
                if not line:
                    continue
            if day is None or "(" not in line:
                continue  # 说明性文字
            parts = [p for p in line.split("|")]
            main = parse_entry(parts[0])
            if not main or not main["meaning"]:
                print(f"[skip] {f.name} Day{day}: {line}", file=sys.stderr)
                continue
            key = (ln, day, main["word"].lower())
            if key in seen:
                continue
            seen.add(key)
            derivs = [d for d in (parse_entry(p) for p in parts[1:]) if d]
            words.append({
                "id": len(words) + 1,
                "list": ln,
                "day": day,
                **main,
                "derivatives": derivs,
            })
    return words


def parse_sentences():
    sentences = []
    for f in sorted((ROOT / "sentence").glob("*.docx"), key=list_no):
        ln, day = list_no(f), None
        for line in docx_lines(f):
            line = strip_md(line)
            m = DAY_RE.match(line)
            if m:
                digits, line = m.group(1), m.group(2).strip()
                # "Day51. The ..." 实为 "Day5" + "1. The ..."（原文缺少换行）
                while int(digits) > 31:
                    line, digits = digits[-1] + line, digits[:-1]
                day = int(digits)
            if day is None or len(line) < 15:
                continue
            if len(CJK_RE.findall(line)) > 8 or len(re.findall(r"[A-Za-z]", line)) < 15:
                continue  # 说明性文字
            line = re.sub(r"^\d+\s*[.、)]\s*", "", line)
            # 句中的中文注释，如 "honor(表彰 scientists"
            notes = re.findall(r"[（(]?[\u4e00-\u9fff][\u4e00-\u9fff，、；]*[)）]?", line)
            clean = re.sub(r"[（(]?[\u4e00-\u9fff][\u4e00-\u9fff，、；]*[)）]?", "", line)
            clean = re.sub(r"\s+", " ", clean).strip()
            sentences.append({
                "id": len(sentences) + 1,
                "list": ln,
                "day": day,
                "en": clean,
                "notes": [n.strip("()（）") for n in notes],
            })
    return sentences


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    words = parse_vocabulary()
    sentences = parse_sentences()
    (OUT / "words.json").write_text(json.dumps(words, ensure_ascii=False, indent=1), "utf-8")
    (OUT / "sentences_raw.json").write_text(json.dumps(sentences, ensure_ascii=False, indent=1), "utf-8")
    units = sorted({(w["list"], w["day"]) for w in words})
    print(f"words={len(words)} sentences={len(sentences)} units={len(units)}")
    su = sorted({(s["list"], s["day"]) for s in sentences})
    print("units without sentences:", [u for u in units if u not in su])
    print("sentence units without words:", [u for u in su if u not in units])


if __name__ == "__main__":
    main()
