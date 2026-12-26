"""Read-only matcher against the core vocabulary list (pure Python stdlib)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

EDGE_PUNCTUATION = "\"'.,;:!?()[]{}“”‘’—-"
PHRASE_CATEGORIES = frozenset({"collocation", "writing_phrase"})
STOPWORDS = frozenset(
    {
        "us",
        "his",
        "in",
        "as",
        "is",
        "was",
        "has",
        "its",
        "this",
        "her",
        "him",
        "our",
        "you",
        "your",
        "the",
        "and",
        "for",
        "but",
        "not",
        "are",
        "all",
        "one",
        "two",
        "can",
        "may",
        "did",
        "had",
    }
)

IRREGULAR_MAP: dict[str, str] = {
    "mice": "mouse",
    "men": "man",
    "women": "woman",
    "children": "child",
    "feet": "foot",
    "teeth": "tooth",
    "written": "write",
    "wrote": "write",
    "chose": "choose",
    "chosen": "choose",
    "took": "take",
    "taken": "take",
    "gave": "give",
    "given": "give",
    "went": "go",
    "gone": "go",
    "saw": "see",
    "seen": "see",
    "began": "begin",
    "begun": "begin",
    "spoke": "speak",
    "spoken": "speak",
    "broke": "break",
    "broken": "break",
    "found": "find",
    "made": "make",
    "said": "say",
    "held": "hold",
    "kept": "keep",
    "left": "leave",
    "lost": "lose",
    "paid": "pay",
    "sent": "send",
    "spent": "spend",
    "built": "build",
    "bought": "buy",
    "brought": "bring",
    "caught": "catch",
    "taught": "teach",
    "thought": "think",
    "fought": "fight",
    "sought": "seek",
    "rose": "rise",
    "risen": "rise",
    "drove": "drive",
    "driven": "drive",
    "grew": "grow",
    "grown": "grow",
    "knew": "know",
    "known": "know",
    "shown": "show",
    "threw": "throw",
    "thrown": "throw",
    "drawn": "draw",
    "drew": "draw",
    "worn": "wear",
    "wore": "wear",
    "torn": "tear",
    "tore": "tear",
    "borne": "bear",
    "born": "bear",
    "led": "lead",
    "fed": "feed",
    "fled": "flee",
    "bled": "bleed",
    "bred": "breed",
    "met": "meet",
    "read": "read",
    "set": "set",
    "cut": "cut",
    "put": "put",
    "shut": "shut",
    "hurt": "hurt",
    "hit": "hit",
    "split": "split",
    "spread": "spread",
    "struck": "strike",
    "hung": "hang",
    "swung": "swing",
    "bound": "bind",
    "wound": "wind",
    "dealt": "deal",
    "meant": "mean",
    "felt": "feel",
    "slept": "sleep",
    "swept": "sweep",
    "wept": "weep",
    "crept": "creep",
    "knelt": "kneel",
    "leaned": "lean",
    "learnt": "learn",
    "learned": "learn",
    "burnt": "burn",
    "burned": "burn",
    "dreamt": "dream",
    "dreamed": "dream",
    "became": "become",
    "came": "come",
    "ran": "run",
    "sat": "sit",
    "stood": "stand",
    "understood": "understand",
    "withstood": "withstand",
    "undertook": "undertake",
    "undertaken": "undertake",
    "overcame": "overcome",
    "forbade": "forbid",
    "forbidden": "forbid",
    "forgave": "forgive",
    "forgiven": "forgive",
    "forgot": "forget",
    "forgotten": "forget",
    "froze": "freeze",
    "frozen": "freeze",
    "hid": "hide",
    "hidden": "hide",
    "rode": "ride",
    "ridden": "ride",
    "shook": "shake",
    "shaken": "shake",
    "stole": "steal",
    "stolen": "steal",
    "swore": "swear",
    "sworn": "swear",
    "woke": "wake",
    "woken": "wake",
    "sank": "sink",
    "sunk": "sink",
    "drank": "drink",
    "drunk": "drink",
    "sang": "sing",
    "sung": "sing",
    "rang": "ring",
    "rung": "ring",
    "sprang": "spring",
    "sprung": "spring",
    "shrank": "shrink",
    "shrunk": "shrink",
    "laid": "lay",
    "lain": "lie",
    "lay": "lie",
}

_ES_STRIP_TWO_SUFFIXES = ("ches", "shes", "sses", "xes", "zes", "oes")


def normalize_headword(headword: str) -> str:
    """Lowercase, strip surrounding whitespace/punctuation, and collapse spaces."""
    text = headword.lower()
    prev: str | None = None
    while text != prev:
        prev = text
        text = text.strip().strip(EDGE_PUNCTUATION)
    return " ".join(text.split())


def _generate_stems(word: str) -> list[str]:
    """Generate conservative inflectional stem candidates with length >= 3."""
    raw: list[str] = []

    if word.endswith("ies"):
        raw.append(word[:-3] + "y")
    if word.endswith("ied"):
        raw.append(word[:-3] + "y")
    if word.endswith("ing"):
        stem = word[:-3]
        raw.append(stem)
        raw.append(stem + "e")
        # Try undoubling only AFTER keeping ss/ll/zz intact via `stem`.
        if len(stem) >= 4 and stem[-1] == stem[-2] and stem[-1] not in "aeiou":
            raw.append(stem[:-1])
    if word.endswith("ed"):
        stem = word[:-2]
        raw.append(stem)
        raw.append(stem + "e")
        # Try undoubling only AFTER keeping ss/ll/zz intact via `stem`.
        if len(stem) >= 4 and stem[-1] == stem[-2] and stem[-1] not in "aeiou":
            raw.append(stem[:-1])
    if word.endswith("es"):
        if word.endswith(_ES_STRIP_TWO_SUFFIXES):
            raw.append(word[:-2])
        raw.append(word[:-1])
    elif word.endswith("s") and not word.endswith("ss"):
        raw.append(word[:-1])

    seen: set[str] = set()
    candidates: list[str] = []
    for cand in raw:
        if len(cand) >= 3 and cand != word and cand not in seen:
            seen.add(cand)
            candidates.append(cand)
    return candidates


@dataclass(frozen=True)
class CoreMatch:
    """Result of matching an exam headword against the core vocabulary index."""

    matched_core_word: str
    core_unit: str
    is_derivative: bool


class CoreVocabIndex:
    """In-memory lookup index built from core vocabulary entries."""

    def __init__(
        self,
        primary: dict[str, CoreMatch],
        derivatives: dict[str, CoreMatch],
    ) -> None:
        self._primary = primary
        self._derivatives = derivatives

    @classmethod
    def from_entries(cls, entries: list[dict]) -> CoreVocabIndex:
        primary: dict[str, CoreMatch] = {}
        derivatives: dict[str, CoreMatch] = {}

        # Pass 1: index all primary words so derivatives never shadow primary entries.
        for entry in entries:
            raw_word = entry.get("word", "")
            key = normalize_headword(raw_word)
            if not key or key in primary:
                continue
            unit = f"List {entry['list']} · Day {entry['day']}"
            primary[key] = CoreMatch(
                matched_core_word=raw_word,
                core_unit=unit,
                is_derivative=False,
            )

        # Pass 2: index derivatives that do not collide with primary words.
        for entry in entries:
            raw_word = entry.get("word", "")
            unit = f"List {entry['list']} · Day {entry['day']}"
            for deriv in entry.get("derivatives") or ():
                deriv_word = deriv.get("word", "")
                d_key = normalize_headword(deriv_word)
                if not d_key or d_key in primary or d_key in derivatives:
                    continue
                derivatives[d_key] = CoreMatch(
                    matched_core_word=raw_word,
                    core_unit=unit,
                    is_derivative=True,
                )

        return cls(primary=primary, derivatives=derivatives)

    @classmethod
    def from_json_path(cls, path: Path) -> CoreVocabIndex:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_entries(data)

    def __len__(self) -> int:
        return len(self._primary)

    def _lookup_exact(self, key: str) -> CoreMatch | None:
        if key in self._primary:
            return self._primary[key]
        return self._derivatives.get(key)

    def _lookup_candidates(self, candidates: list[str]) -> CoreMatch | None:
        for cand in candidates:
            if cand in self._primary:
                return self._primary[cand]
        for cand in candidates:
            if cand in self._derivatives:
                return self._derivatives[cand]
        return None

    def match(self, headword: str, category: str = "") -> CoreMatch | None:
        key = normalize_headword(headword)
        if not key:
            return None

        # Multi-word phrases and collocations/writing phrases allow exact full match only.
        if " " in key or category in PHRASE_CATEGORIES:
            return self._lookup_exact(key)

        # 1. Exact single-word match (primary preferred over derivative).
        exact = self._lookup_exact(key)
        if exact is not None:
            return exact

        # 2. Short words and stopwords must never stem or use irregular fallback.
        if len(key) <= 3 or key in STOPWORDS:
            return None

        # 3. Irregular verbs and plurals.
        irregular_base = IRREGULAR_MAP.get(key)
        if irregular_base is not None:
            irregular_match = self._lookup_exact(irregular_base)
            if irregular_match is not None:
                return irregular_match

        # 4. Conservative inflectional suffix stripping.
        return self._lookup_candidates(_generate_stems(key))
