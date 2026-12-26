import 'dart:convert';

import 'package:flutter/services.dart';

import '../models/sentence.dart';
import '../models/word.dart';

/// Loaded static curriculum bundle parsed from bundled JSON assets.
class CurriculumData {
  const CurriculumData({
    required this.words,
    required this.sentences,
    required this.dict,
    required this.units,
  });

  final List<WordItem> words;
  final List<SentenceItem> sentences;
  final Map<String, String> dict;
  final List<StudyUnit> units;
}

/// Loads pre-built vocabulary, sentence, and fallback dictionary JSON assets.
class DataLoader {
  const DataLoader._();

  static Future<CurriculumData> loadFromAssets([AssetBundle? bundle]) async {
    final b = bundle ?? rootBundle;
    final wordsRaw = await b.loadString('assets/data/words.json');
    final sentsRaw = await b.loadString('assets/data/sentences.json');
    final dictRaw = await b.loadString('assets/data/dict.json');

    final wordsList = (jsonDecode(wordsRaw) as List<dynamic>)
        .map((e) => WordItem.fromJson(e as Map<String, dynamic>))
        .toList();

    final sentsList = (jsonDecode(sentsRaw) as List<dynamic>)
        .map((e) => SentenceItem.fromJson(e as Map<String, dynamic>))
        .toList();

    final dictMap = (jsonDecode(dictRaw) as Map<String, dynamic>).map(
      (k, v) => MapEntry(k.toLowerCase(), v.toString()),
    );

    final unitWordIds = <(int, int), List<int>>{};
    final unitSentIds = <(int, int), List<int>>{};
    for (final w in wordsList) {
      unitWordIds.putIfAbsent((w.list, w.day), () => []).add(w.id);
    }
    for (final s in sentsList) {
      unitSentIds.putIfAbsent((s.list, s.day), () => []).add(s.id);
    }

    final keys = {...unitWordIds.keys, ...unitSentIds.keys}.toList()
      ..sort((a, b) {
        final cmp = a.$1.compareTo(b.$1);
        return cmp != 0 ? cmp : a.$2.compareTo(b.$2);
      });

    final units = keys
        .map(
          (k) => StudyUnit(
            list: k.$1,
            day: k.$2,
            wordIds: unitWordIds[k] ?? const [],
            sentenceIds: unitSentIds[k] ?? const [],
          ),
        )
        .toList();

    return CurriculumData(
      words: wordsList,
      sentences: sentsList,
      dict: dictMap,
      units: units,
    );
  }
}
