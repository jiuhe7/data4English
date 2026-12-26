"""Build bundled offline JSON assets in assets/data/ from ../vocabulary and ../sentence.

Usage (from english_review/):
    python tool/build_data.py
"""
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

import parse_docx

ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent
BUILD = ROOT / "build"
ASSETS = PROJECT_ROOT / "assets" / "data"

TOKEN_RE = re.compile(r"[A-Za-z]+(?:[-'][A-Za-z]+)*")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")

COMMON_DICT = {
    "a": "一（个）",
    "an": "一（个）",
    "the": "这；那",
    "and": "和；并且",
    "or": "或者；还是",
    "but": "但是",
    "nor": "也不",
    "of": "……的",
    "to": "向；去；对",
    "in": "在……里",
    "on": "在……上",
    "at": "在（某处/时刻）",
    "by": "通过；被；在……旁",
    "for": "为了；对于；因为",
    "with": "和；用；带有",
    "from": "从；来自",
    "as": "作为；如同；当……时",
    "is": "是",
    "are": "是",
    "was": "是（过去式）",
    "were": "是（过去式）",
    "be": "是；成为",
    "been": "是（过去分词）",
    "being": "是；存在",
    "am": "是",
    "it": "它",
    "its": "它的",
    "this": "这；这个",
    "that": "那；那个",
    "these": "这些",
    "those": "那些",
    "he": "他",
    "she": "她",
    "they": "他们；它们",
    "them": "他们；它们（宾格）",
    "his": "他的",
    "her": "她的；她",
    "hers": "她的（所有物）",
    "their": "他们的",
    "theirs": "他们的（所有物）",
    "we": "我们",
    "our": "我们的",
    "ours": "我们的（所有物）",
    "you": "你；你们",
    "your": "你的；你们的",
    "yours": "你的（所有物）",
    "i": "我",
    "my": "我的",
    "me": "我（宾格）",
    "him": "他（宾格）",
    "us": "我们（宾格）",
    "which": "哪一个；……的那个",
    "who": "谁；……的人",
    "whom": "谁（宾格）",
    "whose": "谁的",
    "what": "什么",
    "has": "有；已经",
    "have": "有；已经",
    "had": "有（过去式）",
    "do": "做；助动词",
    "does": "做（三单）",
    "did": "做（过去式）",
    "not": "不；没有",
    "no": "没有；不",
    "will": "将；会；意志",
    "would": "将会；愿意",
    "can": "能够；可以",
    "could": "能够（过去式/委婉）",
    "may": "可能；可以",
    "might": "或许；可能",
    "should": "应当；应该",
    "must": "必须；一定",
    "shall": "将要；应该",
    "if": "如果；是否",
    "than": "比",
    "then": "然后；那么",
    "so": "所以；如此",
    "into": "进入；到……里",
    "onto": "到……上",
    "about": "关于；大约",
    "while": "当……时；然而",
    "when": "当……时；何时",
    "where": "在哪里；……的地方",
    "there": "那里；存在",
    "here": "这里",
    "all": "全部；所有",
    "some": "一些",
    "any": "任何",
    "each": "每个",
    "every": "每一个",
    "more": "更多；更",
    "most": "最多；最",
    "very": "非常",
    "also": "也",
    "only": "仅仅；只",
    "such": "这样的",
    "both": "两者都",
    "even": "甚至；平稳的",
    "just": "刚刚；仅仅；公正的",
    "up": "向上；起来",
    "out": "向外；出",
    "over": "在……上方；超过",
    "under": "在……下方",
    "between": "在……之间",
    "among": "在……之中",
    "through": "通过；穿过",
    "during": "在……期间",
    "before": "在……之前",
    "after": "在……之后",
    "since": "自从；既然",
    "until": "直到……为止",
    "till": "直到",
    "although": "虽然；尽管",
    "though": "虽然；不过",
    "despite": "尽管",
    "because": "因为",
    "however": "然而",
    "therefore": "因此",
    "yet": "然而；还",
    "still": "仍然；静止的",
    "already": "已经",
    "often": "经常",
    "never": "从不",
    "always": "总是",
    "many": "许多（可数）",
    "much": "许多（不可数）",
    "few": "很少；几个",
    "little": "少许；小的",
    "other": "其他的",
    "another": "另一个",
    "one": "一；一个",
    "two": "二；两个",
    "three": "三；三个",
    "new": "新的",
    "old": "旧的；年老的",
    "first": "第一；首先",
    "last": "最后的；持续",
    "own": "自己的；拥有",
    "same": "相同的",
    "make": "制造；使得",
    "made": "制造（过去式）",
    "take": "拿；采取",
    "took": "拿（过去式）",
    "taken": "拿（过去分词）",
    "give": "给予",
    "gave": "给予（过去式）",
    "given": "给予（过去分词）；既定的",
    "get": "获得；变得",
    "got": "获得（过去式）",
    "use": "使用",
    "used": "使用过的；习惯的",
    "find": "发现；找到",
    "found": "发现（过去式）；建立",
    "way": "方法；道路",
    "time": "时间；次数",
    "work": "工作；作品",
    "year": "年",
    "years": "年（复数）",
    "day": "天；日子",
    "days": "天（复数）",
    "life": "生命；生活",
    "man": "男人；人类",
    "men": "男人（复数）",
    "people": "人们；民族",
    "world": "世界",
    "long": "长的；渴望",
    "well": "好地；井",
    "now": "现在",
    "only": "仅仅；唯一的",
    "against": "反对；靠着",
    "within": "在……之内",
    "without": "没有",
    "across": "穿过；横跨",
    "around": "围绕；大约",
    "behind": "在……后面",
    "beyond": "超越",
    "toward": "朝向",
    "towards": "朝向",
    "upon": "在……之上",
    "whose": "谁的",
    "himself": "他自己",
    "herself": "她自己",
    "itself": "它自己",
    "themselves": "他们自己",
    "ourselves": "我们自己",
    "yourself": "你自己",
    "cannot": "不能",
    "can't": "不能",
    "won't": "不会",
    "don't": "不",
    "didn't": "没有",
    "doesn't": "不",
    "isn't": "不是",
    "wasn't": "不是",
    "aren't": "不是",
    "weren't": "不是",
    "haven't": "还没有",
    "hasn't": "还没有",
    "hadn't": "还没有",
    "wouldn't": "不会",
    "couldn't": "不能",
    "shouldn't": "不应该",
    "s": "（所有格/缩写）",
    "t": "（否定缩写 't / 字母）",
    "d": "（would/had 缩写 'd）",
    "re": "（are 缩写 're）",
    "ve": "（have 缩写 've）",
    "ll": "（will 缩写 'll）",
    "m": "（am 缩写 'm）",
}

IRREGULAR_STEMS = {
    "arose": "arise",
    "arisen": "arise",
    "began": "begin",
    "begun": "begin",
    "blew": "blow",
    "blown": "blow",
    "broke": "break",
    "broken": "break",
    "brought": "bring",
    "built": "build",
    "caught": "catch",
    "chose": "choose",
    "chosen": "choose",
    "came": "come",
    "dealt": "deal",
    "drew": "draw",
    "drawn": "draw",
    "driven": "drive",
    "drove": "drive",
    "fell": "fall",
    "fallen": "fall",
    "felt": "feel",
    "fled": "flee",
    "flew": "fly",
    "flown": "fly",
    "forbade": "forbid",
    "forbidden": "forbid",
    "forgot": "forget",
    "forgotten": "forget",
    "forgave": "forgive",
    "forgiven": "forgive",
    "froze": "freeze",
    "frozen": "freeze",
    "gave": "give",
    "given": "give",
    "grew": "grow",
    "grown": "grow",
    "held": "hold",
    "hid": "hide",
    "hidden": "hide",
    "kept": "keep",
    "knew": "know",
    "known": "know",
    "laid": "lay",
    "led": "lead",
    "left": "leave",
    "lent": "lend",
    "lit": "light",
    "lost": "lose",
    "meant": "mean",
    "met": "meet",
    "paid": "pay",
    "ran": "run",
    "rang": "ring",
    "rung": "ring",
    "rose": "rise",
    "risen": "rise",
    "said": "say",
    "sang": "sing",
    "sung": "sing",
    "sank": "sink",
    "sunk": "sink",
    "sat": "sit",
    "saw": "see",
    "seen": "see",
    "sent": "send",
    "shook": "shake",
    "shaken": "shake",
    "shone": "shine",
    "shot": "shoot",
    "shown": "show",
    "shrank": "shrink",
    "shrunk": "shrink",
    "slept": "sleep",
    "slid": "slide",
    "sold": "sell",
    "sought": "seek",
    "spent": "spend",
    "spoke": "speak",
    "spoken": "speak",
    "sprang": "spring",
    "sprung": "spring",
    "stood": "stand",
    "stole": "steal",
    "stolen": "steal",
    "struck": "strike",
    "stuck": "stick",
    "stung": "sting",
    "swore": "swear",
    "sworn": "swear",
    "swept": "sweep",
    "swam": "swim",
    "swum": "swim",
    "taken": "take",
    "taught": "teach",
    "thought": "think",
    "threw": "throw",
    "thrown": "throw",
    "told": "tell",
    "took": "take",
    "tore": "tear",
    "torn": "tear",
    "understood": "understand",
    "woke": "wake",
    "woken": "wake",
    "won": "win",
    "wore": "wear",
    "worn": "wear",
    "woven": "weave",
    "written": "write",
    "wrote": "write",
    "children": "child",
    "feet": "foot",
    "teeth": "tooth",
    "mice": "mouse",
    "geese": "goose",
    "crises": "crisis",
    "analyses": "analysis",
    "phenomena": "phenomenon",
    "criteria": "criterion",
    "data": "datum",
}


def stem_candidates(token: str) -> list[str]:
    t = token.lower()
    if t.endswith("'s"):
        t = t[:-2]
    elif t.endswith("'"):
        t = t[:-1]
    c = [t]
    if t in IRREGULAR_STEMS:
        c.append(IRREGULAR_STEMS[t])
    for suf, rep in [
        ("ies", "y"),
        ("ied", "y"),
        ("ves", "f"),
        ("ves", "fe"),
        ("ing", ""),
        ("ing", "e"),
        ("ed", ""),
        ("ed", "e"),
        ("es", ""),
        ("s", ""),
        ("er", ""),
        ("er", "e"),
        ("est", ""),
        ("est", "e"),
        ("ly", ""),
    ]:
        if t.endswith(suf) and len(t) > len(suf) + 2:
            b = t[: -len(suf)] + rep
            c.append(b)
            if len(b) >= 2 and b[-1] == b[-2] and rep == "":
                c.append(b[:-1])
    return c


def google_translate_raw(text: str, timeout: int = 15) -> str:
    url = (
        "https://translate.googleapis.com/translate_a/single"
        "?client=gtx&sl=en&tl=zh-CN&dt=t&q=" + urllib.parse.quote(text)
    )
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            )
        },
    )
    last_err = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return "".join(part[0] for part in data[0] if part and part[0])
        except Exception as exc:
            last_err = exc
            time.sleep(0.8 * (2**attempt))
    raise RuntimeError(f"Translation failed after retries: {last_err}")


def translate_batch_lines(items: list[str], delay: float = 0.15) -> list[str]:
    if not items:
        return []
    if len(items) == 1:
        res = google_translate_raw(items[0]).replace("\n", " ").strip()
        time.sleep(delay)
        return [res]

    joined = "\n".join(items)
    translated = google_translate_raw(joined)
    time.sleep(delay)
    lines = [ln.strip() for ln in translated.splitlines()]
    if len(lines) != len(items):
        non_empty = [ln for ln in lines if ln]
        if len(non_empty) == len(items):
            lines = non_empty
        else:
            mid = len(items) // 2
            return translate_batch_lines(items[:mid], delay=delay) + translate_batch_lines(
                items[mid:], delay=delay
            )

    # Re-translate any item that echoed back without Chinese characters
    for idx, (src, zh) in enumerate(zip(items, lines)):
        if not CJK_RE.search(zh) and len(src) > 1:
            fixed = google_translate_raw(src).replace("\n", " ").strip()
            time.sleep(delay)
            if CJK_RE.search(fixed):
                lines[idx] = fixed
    return lines


def load_cache(path: Path) -> dict[str, str]:
    if path.exists():
        return json.loads(path.read_text("utf-8"))
    return {}


def save_cache(path: Path, data: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")


def main() -> None:
    BUILD.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)

    words = parse_docx.parse_vocabulary()
    sentences = parse_docx.parse_sentences()
    print(f"Parsed words={len(words)}, sentences={len(sentences)}")

    # 1. Reuse chunk_00.json if present (sentence IDs 1..45 and glosses)
    sent_cache_path = BUILD / "sent_zh_cache.json"
    sent_cache: dict[str, str] = load_cache(sent_cache_path)

    dict_cache_path = BUILD / "dict_cache.json"
    dict_cache: dict[str, str] = load_cache(dict_cache_path)

    chunk00_path = BUILD / "trans" / "chunk_00.json"
    chunk00_gloss: dict[str, str] = {}
    if chunk00_path.exists():
        c0 = json.loads(chunk00_path.read_text("utf-8"))
        for item in c0:
            sid = str(item["id"])
            if sid not in sent_cache and item.get("zh"):
                sent_cache[sid] = item["zh"].strip()
            for g in item.get("gloss", []):
                w_low = g["w"].lower()
                l_low = g["l"].lower()
                m = g["m"].strip()
                if m:
                    chunk00_gloss.setdefault(w_low, m)
                    chunk00_gloss.setdefault(l_low, m)
        save_cache(sent_cache_path, sent_cache)

    # 2. Translate remaining sentences (or any missing Chinese) in batches of 15
    pending_sents = [
        s
        for s in sentences
        if str(s["id"]) not in sent_cache
        or not CJK_RE.search(sent_cache[str(s["id"])])
    ]
    print(f"Sentences cached={len(sentences) - len(pending_sents)}, pending={len(pending_sents)}")
    BATCH_S = 15
    for i in range(0, len(pending_sents), BATCH_S):
        batch = pending_sents[i : i + BATCH_S]
        zh_list = translate_batch_lines([s["en"] for s in batch], delay=0.15)
        for s, zh in zip(batch, zh_list):
            sent_cache[str(s["id"])] = zh
        save_cache(sent_cache_path, sent_cache)
        if (i // BATCH_S) % 10 == 0 or i + BATCH_S >= len(pending_sents):
            print(f"  Translated sentences: {min(i + BATCH_S, len(pending_sents))}/{len(pending_sents)}")

    for s in sentences:
        s["zh"] = sent_cache[str(s["id"])].strip()

    # 3. Fill empty derivative meanings in words
    empty_derivs = [
        d for w in words for d in w["derivatives"] if not d.get("meaning", "").strip()
    ]
    print(f"Derivatives missing meaning: {len(empty_derivs)}")
    if empty_derivs:
        deriv_cache_path = BUILD / "deriv_zh_cache.json"
        deriv_cache = load_cache(deriv_cache_path)
        unique_words = sorted({d["word"].lower() for d in empty_derivs if d["word"].lower() not in deriv_cache})
        for i in range(0, len(unique_words), 30):
            batch = unique_words[i : i + 30]
            zh_list = translate_batch_lines(batch, delay=0.15)
            for w_str, zh in zip(batch, zh_list):
                deriv_cache[w_str] = zh
            save_cache(deriv_cache_path, deriv_cache)
        for d in empty_derivs:
            d["meaning"] = deriv_cache[d["word"].lower()].strip()

    # 4. Build curriculum vocab set (with derivatives)
    vocab_set = set()
    for w in words:
        vocab_set.add(w["word"].lower())
        for d in w["derivatives"]:
            vocab_set.add(d["word"].lower())

    # Collect all distinct lowercase tokens from all sentences
    all_tokens = set()
    for s in sentences:
        for tok in TOKEN_RE.findall(s["en"]):
            all_tokens.add(tok.lower())

    missing_tokens = sorted(
        t for t in all_tokens if not any(c in vocab_set for c in stem_candidates(t))
    )
    print(f"Unique sentence tokens={len(all_tokens)}, outside vocab={len(missing_tokens)}")

    # Seed dict_cache with COMMON_DICT and chunk00 glosses
    for k, v in chunk00_gloss.items():
        if not any(c in vocab_set for c in stem_candidates(k)):
            dict_cache.setdefault(k, v)
    for k, v in COMMON_DICT.items():
        dict_cache[k] = v  # Ensure crisp definitions for function words

    # Translate any missing tokens not yet in dict_cache (and not stem-resolved to COMMON_DICT/chunk00)
    to_translate = []
    for t in missing_tokens:
        if t in COMMON_DICT:
            continue
        if t in dict_cache and CJK_RE.search(dict_cache[t]):
            continue
        if any(
            (c in COMMON_DICT) or (c in dict_cache and CJK_RE.search(dict_cache[c]))
            for c in stem_candidates(t)
        ):
            continue
        to_translate.append(t)

    print(f"Tokens needing translation={len(to_translate)}")
    BATCH_W = 35
    for i in range(0, len(to_translate), BATCH_W):
        batch = to_translate[i : i + BATCH_W]
        zh_list = translate_batch_lines(batch, delay=0.15)
        for tok, zh in zip(batch, zh_list):
            dict_cache[tok] = zh.strip()
        save_cache(dict_cache_path, dict_cache)
        if (i // BATCH_W) % 15 == 0 or i + BATCH_W >= len(to_translate):
            print(f"  Translated tokens: {min(i + BATCH_W, len(to_translate))}/{len(to_translate)}")

    # Build minimal clean offline dictionary for all missing tokens + COMMON_DICT
    final_dict: dict[str, str] = {}
    for k, v in COMMON_DICT.items():
        if v.strip():
            final_dict[k] = v.strip()
    for k, v in chunk00_gloss.items():
        if v.strip() and not any(c in vocab_set for c in stem_candidates(k)):
            final_dict.setdefault(k, v.strip())
    for t in missing_tokens:
        if t in dict_cache and dict_cache[t].strip():
            final_dict.setdefault(t, dict_cache[t].strip())
        else:
            for c in stem_candidates(t):
                if c in dict_cache and dict_cache[c].strip():
                    final_dict.setdefault(c, dict_cache[c].strip())
                    break

    # 5. Write final compact assets
    words_path = ASSETS / "words.json"
    sents_path = ASSETS / "sentences.json"
    dict_path = ASSETS / "dict.json"

    words_path.write_text(json.dumps(words, ensure_ascii=False, separators=(",", ":")), "utf-8")
    sents_path.write_text(json.dumps(sentences, ensure_ascii=False, separators=(",", ":")), "utf-8")
    dict_path.write_text(json.dumps(final_dict, ensure_ascii=False, separators=(",", ":")), "utf-8")

    # 6. Assertions & stats
    assert len(words) == 2648, f"Expected 2648 words, got {len(words)}"
    assert len(sentences) == 1037, f"Expected 1037 sentences, got {len(sentences)}"
    word_units = {(w["list"], w["day"]) for w in words}
    sent_units = {(s["list"], s["day"]) for s in sentences}
    assert len(word_units) == 89 and word_units == sent_units, "Unit mismatch!"

    bad_derivs = [
        (w["word"], d)
        for w in words
        for d in w["derivatives"]
        if not d.get("meaning", "").strip() or d["word"] in ("", "-", "—", "\u2013", "无", "N/A")
    ]
    assert not bad_derivs, f"Found bad derivatives: {bad_derivs[:5]}"

    bad_sents = [s["id"] for s in sentences if not s.get("zh") or not CJK_RE.search(s["zh"])]
    assert not bad_sents, f"Sentences missing Chinese translation: {bad_sents[:10]}"

    covered = 0
    for t in all_tokens:
        cands = stem_candidates(t)
        if any(c in vocab_set or c in final_dict for c in cands):
            covered += 1
    coverage = covered / len(all_tokens) * 100
    print(f"Coverage: {covered}/{len(all_tokens)} ({coverage:.2f}%)")
    assert coverage >= 99.5, f"Coverage too low: {coverage:.2f}%"

    for p in (words_path, sents_path, dict_path):
        print(f"Wrote {p.relative_to(PROJECT_ROOT)}: {p.stat().st_size / 1024:.1f} KB")
    print("ALL CHECKS PASSED!")


if __name__ == "__main__":
    main()
