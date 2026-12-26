"""把 sentences_raw.json 切成小块，供并行翻译使用。每块附带对应单元的单词表。"""
import json
from pathlib import Path

BUILD = Path(__file__).resolve().parent / "build"
CHUNK = 45

words = json.loads((BUILD / "words.json").read_text("utf-8"))
sents = json.loads((BUILD / "sentences_raw.json").read_text("utf-8"))
unit_words = {}
for w in words:
    unit_words.setdefault(f"{w['list']}-{w['day']}", []).append(
        w["word"] + " | " + " | ".join(d["word"] for d in w["derivatives"]))

out = BUILD / "chunks"
out.mkdir(exist_ok=True)
(BUILD / "trans").mkdir(exist_ok=True)
n = 0
for i in range(0, len(sents), CHUNK):
    part = sents[i:i + CHUNK]
    units = sorted({f"{s['list']}-{s['day']}" for s in part})
    data = {
        "unit_vocabulary": {u: unit_words.get(u, []) for u in units},
        "sentences": [{"id": s["id"], "unit": f"{s['list']}-{s['day']}", "en": s["en"]} for s in part],
    }
    (out / f"chunk_{n:02d}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
    n += 1
print("chunks:", n)
