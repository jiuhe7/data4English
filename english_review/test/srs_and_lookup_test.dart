import 'dart:convert';

import 'package:english_review/models/stats.dart';
import 'package:english_review/models/word.dart';
import 'package:english_review/services/backup_codec.dart';
import 'package:english_review/services/data_loader.dart';
import 'package:english_review/services/srs_engine.dart';
import 'package:english_review/services/word_lookup_service.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('SrsEngine', () {
    final now = DateTime(2026, 11, 19, 10, 0);

    test('again resets repetitions, intervalDays, increments wrongCount and floors ease', () {
      var progress = const WordProgress(
        wordId: 1,
        repetitions: 3,
        intervalDays: 10,
        easeFactor: 1.4,
      );
      progress = SrsEngine.apply(progress, ReviewRating.again, now);
      expect(progress.repetitions, 0);
      expect(progress.intervalDays, 0);
      expect(progress.wrongCount, 1);
      expect(progress.easeFactor, closeTo(1.3, 1e-6));
      expect(progress.isLearned, isTrue);
      expect(progress.isMastered, isFalse);

      // Ease stays floored at 1.3
      progress = SrsEngine.apply(progress, ReviewRating.again, now);
      expect(progress.easeFactor, 1.3);
    });

    test('good progresses intervals 1 -> 3 -> round(interval*ef) and reaches mastered', () {
      var p = const WordProgress(wordId: 2);
      p = SrsEngine.apply(p, ReviewRating.good, now);
      expect(p.repetitions, 1);
      expect(p.intervalDays, 1);
      expect(p.isMastered, isFalse);

      p = SrsEngine.apply(p, ReviewRating.good, now);
      expect(p.repetitions, 2);
      expect(p.intervalDays, 3);
      expect(p.isMastered, isFalse);

      p = SrsEngine.apply(p, ReviewRating.good, now);
      expect(p.repetitions, 3);
      expect(p.intervalDays, 8);
      expect(p.isMastered, isTrue);
    });

    test('easy starts at 4 days and caps ease at 3.0', () {
      var p = const WordProgress(wordId: 3, easeFactor: 2.95);
      p = SrsEngine.apply(p, ReviewRating.easy, now);
      expect(p.intervalDays, 4);
      expect(p.easeFactor, 3.0);
    });

    test('previewLabel matches rating calculations', () {
      const p = WordProgress(wordId: 4);
      expect(SrsEngine.previewLabel(p, ReviewRating.again), '稍后重来');
      expect(SrsEngine.previewLabel(p, ReviewRating.hard), '1天后');
      expect(SrsEngine.previewLabel(p, ReviewRating.good), '1天后');
      expect(SrsEngine.previewLabel(p, ReviewRating.easy), '4天后');
    });
  });

  group('WordLookupService', () {
    final sampleWords = [
      const WordItem(
        id: 1,
        list: 1,
        day: 1,
        word: 'expel',
        pos: 'v.',
        meaning: '驱逐；开除',
        derivatives: [
          Derivative(word: 'expulsion', pos: 'n.', meaning: '驱逐'),
        ],
      ),
      const WordItem(
        id: 2,
        list: 1,
        day: 1,
        word: 'trim',
        pos: 'v./n.',
        meaning: '修剪；整理',
        derivatives: [
          Derivative(word: 'trimmer', pos: 'n.', meaning: '修剪器'),
        ],
      ),
      const WordItem(
        id: 3,
        list: 3,
        day: 2,
        word: 'arise',
        pos: 'v.',
        meaning: '出现；产生',
        derivatives: [],
      ),
    ];

    final lookup = WordLookupService(
      words: sampleWords,
      dict: const {
        'patient': '病人',
        'self-esteem': '自尊心',
        'the': '这；那',
      },
    );

    test('tokenizes punctuation, hyphens, and possessives cleanly', () {
      final tokens = lookup.tokenizeSentence(
          "The patient's self-esteem suffered after being expelled.");
      final words = tokens.where((t) => t.isWord).map((t) => t.text).toList();
      expect(words, [
        'The',
        "patient's",
        'self-esteem',
        'suffered',
        'after',
        'being',
        'expelled',
      ]);
    });

    test('classifies unit main words vs derivatives accurately', () {
      expect(
        lookup.classifyInUnit('expelled', 1, 1),
        TokenHighlight.unitMain,
      );
      expect(
        lookup.classifyInUnit('expulsion', 1, 1),
        TokenHighlight.unitDerivative,
      );
      expect(
        lookup.classifyInUnit('expelled', 2, 1),
        TokenHighlight.none,
      );
    });

    test('resolves doubled-consonant and irregular stems and dict fallback', () {
      final r1 = lookup.lookup('expelled', preferList: 1, preferDay: 1);
      expect(r1.mainWord?.word, 'expel');
      expect(r1.isUnitMatch, isTrue);

      final r2 = lookup.lookup('trimmed', preferList: 1, preferDay: 1);
      expect(r2.mainWord?.word, 'trim');

      final r3 = lookup.lookup('arose', preferList: 3, preferDay: 2);
      expect(r3.mainWord?.word, 'arise');

      final r4 = lookup.lookup("patient's");
      expect(r4.meaning, '病人');
      expect(r4.mainWord, isNull);

      final r5 = lookup.lookup('self-esteem');
      expect(r5.meaning, '自尊心');
    });
  });

  group('Bundled JSON assets integrity', () {
    test('assets load cleanly with full translations and valid derivatives', () async {
      TestWidgetsFlutterBinding.ensureInitialized();
      final data = await DataLoader.loadFromAssets();

      expect(data.words.length, 2648);
      expect(data.sentences.length, 1037);
      expect(data.units.length, 89);

      for (final w in data.words) {
        expect(w.word, isNotEmpty);
        expect(w.meaning, isNotEmpty);
        for (final d in w.derivatives) {
          expect(d.word, isNot(anyOf('', '-', '—', '\u2013')));
          expect(d.meaning, isNotEmpty,
              reason: 'Empty derivative meaning on ${w.word} -> ${d.word}');
        }
      }

      for (final s in data.sentences) {
        expect(s.en, isNotEmpty);
        expect(s.zh, isNotEmpty, reason: 'Empty zh on sentence ${s.id}');
      }
    });
  });

  group('BackupCodec', () {
    test('compact v2 encodes tightly and round-trips all fields accurately', () {
      final progress = List.generate(
        25,
        (i) => WordProgress(
          wordId: i + 1,
          repetitions: i % 4,
          intervalDays: (i % 7) + 1,
          easeFactor: 2.35,
          nextReviewAt: 1795104000000,
          lastReviewAt: 1795100078000,
          correctCount: 2,
          wrongCount: i % 2,
          isFavorite: i.isEven,
        ),
      );
      const logs = [
        DailyLog(
          dateKey: '2026-11-19',
          newCount: 20,
          reviewCount: 5,
          correctCount: 22,
          wrongCount: 3,
        ),
      ];

      final encoded = BackupCodec.encodeCompact(progress, logs);
      expect(encoded.length, lessThan(1200));

      final decoded = BackupCodec.decode(encoded);
      expect(decoded.wasTruncated, isFalse);
      expect(decoded.progress.length, 25);
      expect(decoded.logs.length, 1);
      expect(decoded.progress.first.wordId, 1);
      expect(decoded.progress.first.easeFactor, closeTo(2.35, 1e-6));
      expect(decoded.progress.first.isFavorite, isTrue);
      expect(decoded.progress[1].isFavorite, isFalse);
      expect(decoded.logs.first.dateKey, '2026-11-19');
      expect(decoded.logs.first.newCount, 20);
    });

    test('decodes full v1 JSON cleanly', () {
      final v1 = jsonEncode({
        'version': 1,
        'exported_at': '2026-11-19T22:55:28.814234',
        'word_progress': [
          {
            'word_id': 10,
            'repetitions': 2,
            'interval_days': 3,
            'ease_factor': 2.5,
            'next_review_at': 1795104000000,
            'last_review_at': 1795100080000,
            'correct_count': 2,
            'wrong_count': 1,
            'is_favorite': 1,
          },
        ],
        'daily_log': [
          {
            'date_key': '2026-11-19',
            'new_count': 1,
            'review_count': 0,
            'correct_count': 1,
            'wrong_count': 0,
          },
        ],
      });

      final decoded = BackupCodec.decode(v1);
      expect(decoded.wasTruncated, isFalse);
      expect(decoded.progress.length, 1);
      expect(decoded.progress.first.wordId, 10);
      expect(decoded.progress.first.isFavorite, isTrue);
      expect(decoded.logs.length, 1);
    });

    test('salvages truncated 4500-char v1 backup and recovers all 24 intact words', () {
      const truncatedV1 =
          r'{"version":1,"exported_at":"2026-11-19T22:55:28.814234","word_progress":[{"word_id":1,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795104000000,"last_review_at":1795100078812,"correct_count":2,"wrong_count":0,"is_favorite":0},{"word_id":2,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795104000000,"last_review_at":1795100094451,"correct_count":2,"wrong_count":0,"is_favorite":0},{"word_id":3,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795104000000,"last_review_at":1795098962527,"correct_count":1,"wrong_count":0,"is_favorite":0},{"word_id":4,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795104000000,"last_review_at":1795100100998,"correct_count":2,"wrong_count":0,"is_favorite":0},{"word_id":5,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795104000000,"last_review_at":1795100074304,"correct_count":2,"wrong_count":0,"is_favorite":0},{"word_id":6,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795104000000,"last_review_at":1795100090151,"correct_count":2,"wrong_count":0,"is_favorite":0},{"word_id":7,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795104000000,"last_review_at":1795100087767,"correct_count":2,"wrong_count":0,"is_favorite":0},{"word_id":8,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795104000000,"last_review_at":1795100084803,"correct_count":2,"wrong_count":0,"is_favorite":0},{"word_id":9,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795104000000,"last_review_at":1795099128633,"correct_count":1,"wrong_count":0,"is_favorite":0},{"word_id":10,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795100080511,"last_review_at":1795100080511,"correct_count":1,"wrong_count":1,"is_favorite":0},{"word_id":11,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795104000000,"last_review_at":1795100092229,"correct_count":2,"wrong_count":0,"is_favorite":0},{"word_id":12,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795104000000,"last_review_at":1795099162111,"correct_count":1,"wrong_count":0,"is_favorite":0},{"word_id":13,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795100096270,"last_review_at":1795100096270,"correct_count":1,"wrong_count":1,"is_favorite":0},{"word_id":14,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795104000000,"last_review_at":1795099178992,"correct_count":1,"wrong_count":0,"is_favorite":0},{"word_id":15,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795104000000,"last_review_at":1795099203538,"correct_count":1,"wrong_count":0,"is_favorite":0},{"word_id":16,"repetitions":1,"interval_days":4,"ease_factor":2.6,"next_review_at":1795363200000,"last_review_at":1795099206896,"correct_count":1,"wrong_count":0,"is_favorite":0},{"word_id":17,"repetitions":1,"interval_days":1,"ease_factor":2.35,"next_review_at":1795104000000,"last_review_at":1795100104134,"correct_count":2,"wrong_count":0,"is_favorite":0},{"word_id":18,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795104000000,"last_review_at":1795099215977,"correct_count":1,"wrong_count":0,"is_favorite":0},{"word_id":19,"repetitions":1,"interval_days":4,"ease_factor":2.6,"next_review_at":1795363200000,"last_review_at":1795099219127,"correct_count":1,"wrong_count":0,"is_favorite":0},{"word_id":20,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795104000000,"last_review_at":1795099262372,"correct_count":1,"wrong_count":0,"is_favorite":0},{"word_id":21,"repetitions":1,"interval_days":4,"ease_factor":2.6,"next_review_at":1795363200000,"last_review_at":1795099266853,"correct_count":1,"wrong_count":0,"is_favorite":0},{"word_id":22,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795104000000,"last_review_at":1795099275468,"correct_count":1,"wrong_count":0,"is_favorite":0},{"word_id":23,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795104000000,"last_review_at":1795099307679,"correct_count":1,"wrong_count":0,"is_favorite":0},{"word_id":24,"repetitions":1,"interval_days":1,"ease_factor":2.3,"next_review_at":1795104000000,"last_review_at":1795099351294,"correct_count":1,"wrong_count":1,"is_favorite":0},{"word_id":25,"repetitions":1,"interval_days":1,"ease_factor":2.5,"next_review_at":1795104000000,"last_review_at":1795099315249,"correct_co';

      final decoded = BackupCodec.decode(truncatedV1);
      expect(decoded.wasTruncated, isTrue);
      expect(decoded.progress.length, 24);
      expect(decoded.progress.first.wordId, 1);
      expect(decoded.progress.last.wordId, 24);
      expect(decoded.logs, isNotEmpty);
    });
  });
}
