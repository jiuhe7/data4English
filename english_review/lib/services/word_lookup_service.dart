import '../models/sentence.dart';
import '../models/word.dart';

/// Highlight classification for a word token inside a unit's example sentence.
enum TokenHighlight {
  none,
  unitMain,
  unitDerivative,
}

/// One token span inside a tokenized sentence (either an English word or punctuation/space).
class TextToken {
  const TextToken({
    required this.text,
    required this.isWord,
    required this.start,
    required this.end,
  });

  final String text;
  final bool isWord;
  final int start;
  final int end;
}

/// Lookup result shown when tapping any word in an example sentence.
class WordLookupResult {
  const WordLookupResult({
    required this.surface,
    required this.lemma,
    required this.pos,
    required this.meaning,
    this.mainWord,
    this.matchedDerivative,
    this.isUnitMatch = false,
  });

  final String surface;
  final String lemma;
  final String pos;
  final String meaning;
  final WordItem? mainWord;
  final Derivative? matchedDerivative;
  final bool isUnitMatch;
}

/// Matches an occurrence of a unit's main word inside a sentence for cloze tests.
class ClozeMatch {
  const ClozeMatch({
    required this.word,
    required this.surface,
    required this.start,
    required this.end,
  });

  final WordItem word;
  final String surface;
  final int start;
  final int end;
}

class _DerivativeEntry {
  const _DerivativeEntry(this.mainWord, this.derivative);
  final WordItem mainWord;
  final Derivative derivative;
}

/// Pure Dart lookup, stemming, tokenization, and sentence-alignment service.
class WordLookupService {
  WordLookupService({
    required List<WordItem> words,
    required Map<String, String> dict,
  }) : _dict = dict {
    for (final w in words) {
      final key = w.word.toLowerCase();
      _mainByWord.putIfAbsent(key, () => []).add(w);
      _unitMain.putIfAbsent(w.unitKey, () => {})[key] = w;

      for (final d in w.derivatives) {
        final dKey = d.word.toLowerCase();
        final entry = _DerivativeEntry(w, d);
        _derivByWord.putIfAbsent(dKey, () => []).add(entry);
        _unitDeriv.putIfAbsent(w.unitKey, () => {}).putIfAbsent(dKey, () => entry);
      }
    }
  }

  static final RegExp tokenPattern = RegExp(r"[A-Za-z]+(?:[-'][A-Za-z]+)*");

  final Map<String, String> _dict;
  final Map<String, List<WordItem>> _mainByWord = {};
  final Map<String, List<_DerivativeEntry>> _derivByWord = {};
  final Map<String, Map<String, WordItem>> _unitMain = {};
  final Map<String, Map<String, _DerivativeEntry>> _unitDeriv = {};

  static const Map<String, String> _irregularStems = {
    'arose': 'arise',
    'arisen': 'arise',
    'began': 'begin',
    'begun': 'begin',
    'blew': 'blow',
    'blown': 'blow',
    'broke': 'break',
    'broken': 'break',
    'brought': 'bring',
    'built': 'build',
    'caught': 'catch',
    'chose': 'choose',
    'chosen': 'choose',
    'came': 'come',
    'dealt': 'deal',
    'drew': 'draw',
    'drawn': 'draw',
    'driven': 'drive',
    'drove': 'drive',
    'fell': 'fall',
    'fallen': 'fall',
    'felt': 'feel',
    'fled': 'flee',
    'flew': 'fly',
    'flown': 'fly',
    'forbade': 'forbid',
    'forbidden': 'forbid',
    'forgot': 'forget',
    'forgotten': 'forget',
    'forgave': 'forgive',
    'forgiven': 'forgive',
    'froze': 'freeze',
    'frozen': 'freeze',
    'gave': 'give',
    'given': 'give',
    'grew': 'grow',
    'grown': 'grow',
    'held': 'hold',
    'hid': 'hide',
    'hidden': 'hide',
    'kept': 'keep',
    'knew': 'know',
    'known': 'know',
    'laid': 'lay',
    'led': 'lead',
    'left': 'leave',
    'lent': 'lend',
    'lit': 'light',
    'lost': 'lose',
    'meant': 'mean',
    'met': 'meet',
    'paid': 'pay',
    'ran': 'run',
    'rang': 'ring',
    'rung': 'ring',
    'rose': 'rise',
    'risen': 'rise',
    'said': 'say',
    'sang': 'sing',
    'sung': 'sing',
    'sank': 'sink',
    'sunk': 'sink',
    'sat': 'sit',
    'saw': 'see',
    'seen': 'see',
    'sent': 'send',
    'shook': 'shake',
    'shaken': 'shake',
    'shone': 'shine',
    'shot': 'shoot',
    'shown': 'show',
    'shrank': 'shrink',
    'shrunk': 'shrink',
    'slept': 'sleep',
    'slid': 'slide',
    'sold': 'sell',
    'sought': 'seek',
    'spent': 'spend',
    'spoke': 'speak',
    'spoken': 'speak',
    'sprang': 'spring',
    'sprung': 'spring',
    'stood': 'stand',
    'stole': 'steal',
    'stolen': 'steal',
    'struck': 'strike',
    'stuck': 'stick',
    'stung': 'sting',
    'swore': 'swear',
    'sworn': 'swear',
    'swept': 'sweep',
    'swam': 'swim',
    'swum': 'swim',
    'taken': 'take',
    'taught': 'teach',
    'thought': 'think',
    'threw': 'throw',
    'thrown': 'throw',
    'told': 'tell',
    'took': 'take',
    'tore': 'tear',
    'torn': 'tear',
    'understood': 'understand',
    'woke': 'wake',
    'woken': 'wake',
    'won': 'win',
    'wore': 'wear',
    'worn': 'wear',
    'woven': 'weave',
    'written': 'write',
    'wrote': 'write',
    'children': 'child',
    'feet': 'foot',
    'teeth': 'tooth',
    'mice': 'mouse',
    'geese': 'goose',
    'crises': 'crisis',
    'analyses': 'analysis',
    'phenomena': 'phenomenon',
    'criteria': 'criterion',
    'data': 'datum',
  };

  static const List<(String, String)> _suffixRules = [
    ('ies', 'y'),
    ('ied', 'y'),
    ('ves', 'f'),
    ('ves', 'fe'),
    ('ing', ''),
    ('ing', 'e'),
    ('ed', ''),
    ('ed', 'e'),
    ('es', ''),
    ('s', ''),
    ('er', ''),
    ('er', 'e'),
    ('est', ''),
    ('est', 'e'),
    ('ly', ''),
  ];

  /// Generates normalized dictionary candidate stems for [token].
  static List<String> stemCandidates(String token) {
    var t = token.trim().toLowerCase();
    if (t.isEmpty) return const [];
    if (t.endsWith("'s")) {
      t = t.substring(0, t.length - 2);
    } else if (t.endsWith("'")) {
      t = t.substring(0, t.length - 1);
    }
    if (t.isEmpty) return const [];

    final out = <String>[t];
    final irregular = _irregularStems[t];
    if (irregular != null) {
      out.add(irregular);
    }

    for (final (suf, rep) in _suffixRules) {
      if (t.endsWith(suf) && t.length > suf.length + 2) {
        final base = t.substring(0, t.length - suf.length) + rep;
        out.add(base);
        // Handle doubled final consonant (e.g. expelled -> expel, trimmed -> trim)
        if (rep.isEmpty &&
            base.length >= 2 &&
            base[base.length - 1] == base[base.length - 2]) {
          out.add(base.substring(0, base.length - 1));
        }
      }
    }
    return out;
  }

  /// Splits [en] into ordered word and non-word text tokens.
  List<TextToken> tokenizeSentence(String en) {
    final tokens = <TextToken>[];
    var cursor = 0;
    for (final m in tokenPattern.allMatches(en)) {
      if (m.start > cursor) {
        tokens.add(TextToken(
          text: en.substring(cursor, m.start),
          isWord: false,
          start: cursor,
          end: m.start,
        ));
      }
      tokens.add(TextToken(
        text: m.group(0)!,
        isWord: true,
        start: m.start,
        end: m.end,
      ));
      cursor = m.end;
    }
    if (cursor < en.length) {
      tokens.add(TextToken(
        text: en.substring(cursor),
        isWord: false,
        start: cursor,
        end: en.length,
      ));
    }
    return tokens;
  }

  /// Classifies whether [token] belongs to the main words or derivatives of ([list], [day]).
  TokenHighlight classifyInUnit(String token, int list, int day) {
    final unitKey = '$list-$day';
    final cands = stemCandidates(token);
    final mains = _unitMain[unitKey];
    if (mains != null) {
      for (final c in cands) {
        if (mains.containsKey(c)) return TokenHighlight.unitMain;
      }
    }
    final derivs = _unitDeriv[unitKey];
    if (derivs != null) {
      for (final c in cands) {
        if (derivs.containsKey(c)) return TokenHighlight.unitDerivative;
      }
    }
    return TokenHighlight.none;
  }

  /// Looks up any tapped [surface] word, preferring [preferList]/[preferDay] if supplied.
  WordLookupResult lookup(String surface, {int? preferList, int? preferDay}) {
    final cands = stemCandidates(surface);
    final unitKey =
        (preferList != null && preferDay != null) ? '$preferList-$preferDay' : null;

    // 1. Preferred unit main word
    if (unitKey != null) {
      final mains = _unitMain[unitKey];
      if (mains != null) {
        for (final c in cands) {
          final hit = mains[c];
          if (hit != null) {
            return WordLookupResult(
              surface: surface,
              lemma: hit.word,
              pos: hit.pos,
              meaning: hit.meaning,
              mainWord: hit,
              isUnitMatch: true,
            );
          }
        }
      }
      // 2. Preferred unit derivative
      final derivs = _unitDeriv[unitKey];
      if (derivs != null) {
        for (final c in cands) {
          final hit = derivs[c];
          if (hit != null) {
            return WordLookupResult(
              surface: surface,
              lemma: hit.derivative.word,
              pos: hit.derivative.pos,
              meaning: hit.derivative.meaning,
              mainWord: hit.mainWord,
              matchedDerivative: hit.derivative,
              isUnitMatch: true,
            );
          }
        }
      }
    }

    // 3. Global main words (exact first, then stemmed)
    for (final c in cands) {
      final hits = _mainByWord[c];
      if (hits != null && hits.isNotEmpty) {
        final hit = hits.first;
        return WordLookupResult(
          surface: surface,
          lemma: hit.word,
          pos: hit.pos,
          meaning: hit.meaning,
          mainWord: hit,
        );
      }
    }

    // 4. Global derivatives
    for (final c in cands) {
      final hits = _derivByWord[c];
      if (hits != null && hits.isNotEmpty) {
        final hit = hits.first;
        return WordLookupResult(
          surface: surface,
          lemma: hit.derivative.word,
          pos: hit.derivative.pos,
          meaning: hit.derivative.meaning,
          mainWord: hit.mainWord,
          matchedDerivative: hit.derivative,
        );
      }
    }

    // 5. Offline fallback dictionary
    for (final c in cands) {
      final zh = _dict[c];
      if (zh != null && zh.isNotEmpty) {
        return WordLookupResult(
          surface: surface,
          lemma: c,
          pos: '',
          meaning: zh,
        );
      }
    }

    // 6. Hyphenated compounds split into parts
    if (surface.contains('-')) {
      final parts = surface.split('-').where((p) => p.isNotEmpty).toList();
      if (parts.length >= 2) {
        final meanings = <String>[];
        for (final part in parts) {
          final sub = lookup(part, preferList: preferList, preferDay: preferDay);
          if (sub.meaning != '暂无释义') {
            meanings.add('${sub.lemma}: ${sub.meaning}');
          }
        }
        if (meanings.isNotEmpty) {
          return WordLookupResult(
            surface: surface,
            lemma: surface.toLowerCase(),
            pos: '',
            meaning: meanings.join(' · '),
          );
        }
      }
    }

    return WordLookupResult(
      surface: surface,
      lemma: cands.isNotEmpty ? cands.first : surface.toLowerCase(),
      pos: '',
      meaning: '暂无释义',
    );
  }

  /// Finds sentences relevant to [word] (same unit first, matching main word or derivative).
  List<SentenceItem> sentencesForWord(
    WordItem word,
    List<SentenceItem> allSentences, {
    int maxCount = 3,
  }) {
    final targets = <String>{
      word.word.toLowerCase(),
      for (final d in word.derivatives) d.word.toLowerCase(),
    };

    bool matchesSentence(SentenceItem s) {
      for (final m in tokenPattern.allMatches(s.en)) {
        final cands = stemCandidates(m.group(0)!);
        if (cands.any(targets.contains)) return true;
      }
      return false;
    }

    final sameUnit = allSentences
        .where((s) => s.list == word.list && s.day == word.day && matchesSentence(s))
        .take(maxCount)
        .toList();
    if (sameUnit.isNotEmpty) return sameUnit;

    return allSentences.where(matchesSentence).take(maxCount).toList();
  }

  /// Finds the first occurrence of a unit's main word (never derivatives) for cloze blanking.
  ClozeMatch? findClozeTarget(SentenceItem sentence, List<WordItem> unitWords) {
    final unitMainMap = <String, WordItem>{
      for (final w in unitWords) w.word.toLowerCase(): w,
    };
    for (final m in tokenPattern.allMatches(sentence.en)) {
      final surface = m.group(0)!;
      for (final cand in stemCandidates(surface)) {
        final matched = unitMainMap[cand];
        if (matched != null) {
          return ClozeMatch(
            word: matched,
            surface: surface,
            start: m.start,
            end: m.end,
          );
        }
      }
    }
    return null;
  }
}
