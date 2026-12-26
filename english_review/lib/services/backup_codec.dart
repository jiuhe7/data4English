import 'dart:convert';

import '../models/stats.dart';
import '../models/word.dart';

/// Result of decoding an exported backup string (supports v1, compact v2, and truncated salvage).
class BackupDecodeResult {
  const BackupDecodeResult({
    required this.progress,
    required this.logs,
    required this.wasTruncated,
  });

  final List<WordProgress> progress;
  final List<DailyLog> logs;
  final bool wasTruncated;
}

/// Encodes and decodes backup JSON across v1 (verbose maps), v2 (compact tuples),
/// and truncated clipboard strings.
class BackupCodec {
  const BackupCodec._();

  /// Encodes progress and logs in compact v2 JSON (~5.4x smaller than v1).
  static String encodeCompact(
    List<WordProgress> progress,
    List<DailyLog> logs,
  ) {
    final pList = [
      for (final w in progress)
        [
          w.wordId,
          w.repetitions,
          w.intervalDays,
          (w.easeFactor * 100).round(),
          w.nextReviewAt ~/ 1000,
          w.lastReviewAt ~/ 1000,
          w.correctCount,
          w.wrongCount,
          w.isFavorite ? 1 : 0,
        ],
    ];
    final dList = [
      for (final d in logs)
        [
          d.dateKey,
          d.newCount,
          d.reviewCount,
          d.correctCount,
          d.wrongCount,
        ],
    ];
    return jsonEncode({
      'v': 2,
      'exported_at': DateTime.now().toIso8601String(),
      'p': pList,
      'd': dList,
    });
  }

  /// Decodes v1, v2, or salvaged truncated backup strings.
  static BackupDecodeResult decode(String raw) {
    final trimmed = raw.trim();
    final firstBrace = trimmed.indexOf('{');
    if (firstBrace < 0) {
      throw const FormatException('未找到有效的 JSON 备份内容');
    }
    final cleaned = trimmed.substring(firstBrace);

    Map<String, dynamic>? parsed = _tryDecodeMap(cleaned);
    if (parsed == null) {
      final lastBrace = cleaned.lastIndexOf('}');
      if (lastBrace > 0) {
        parsed = _tryDecodeMap(cleaned.substring(0, lastBrace + 1));
      }
    }

    if (parsed != null) {
      return _decodeCompleteMap(parsed);
    }

    return _salvageTruncated(cleaned);
  }

  static Map<String, dynamic>? _tryDecodeMap(String text) {
    try {
      final decoded = jsonDecode(text);
      if (decoded is Map<String, dynamic>) {
        return decoded;
      }
    } catch (_) {}
    return null;
  }

  static BackupDecodeResult _decodeCompleteMap(Map<String, dynamic> map) {
    if (map['v'] == 2 || map.containsKey('p')) {
      final rawP = map['p'] as List<dynamic>? ?? const [];
      final rawD = map['d'] as List<dynamic>? ?? const [];
      final progress = <WordProgress>[
        for (final row in rawP)
          if (row is List && row.length >= 9) _progressFromTuple(row),
      ];
      final logs = <DailyLog>[
        for (final row in rawD)
          if (row is List && row.length >= 5) _logFromTuple(row),
      ];
      return BackupDecodeResult(
        progress: progress,
        logs: logs,
        wasTruncated: false,
      );
    }

    final rawP = map['word_progress'] as List<dynamic>? ?? const [];
    final rawD = map['daily_log'] as List<dynamic>? ?? const [];
    final progress = <WordProgress>[
      for (final row in rawP)
        if (row is Map<String, dynamic>) WordProgress.fromMap(row),
    ];
    final logs = <DailyLog>[
      for (final row in rawD)
        if (row is Map<String, dynamic>) DailyLog.fromMap(row),
    ];
    return BackupDecodeResult(
      progress: progress,
      logs: logs,
      wasTruncated: false,
    );
  }

  static BackupDecodeResult _salvageTruncated(String cleaned) {
    final progressById = <int, WordProgress>{};
    final logsByKey = <String, DailyLog>{};

    if (cleaned.contains('"word_progress"') || cleaned.contains('"word_id"')) {
      final wordRe = RegExp(r'\{[^{}]*"word_id"\s*:\s*\d+[^{}]*\}');
      for (final m in wordRe.allMatches(cleaned)) {
        final obj = _tryDecodeMap(m.group(0)!);
        if (obj != null && obj['word_id'] is int) {
          final wp = WordProgress.fromMap(obj);
          progressById[wp.wordId] = wp;
        }
      }
      final logRe = RegExp(r'\{[^{}]*"date_key"\s*:\s*"[^"]+"[^{}]*\}');
      for (final m in logRe.allMatches(cleaned)) {
        final obj = _tryDecodeMap(m.group(0)!);
        if (obj != null && obj['date_key'] is String) {
          final dl = DailyLog.fromMap(obj);
          logsByKey[dl.dateKey] = dl;
        }
      }
    } else if (cleaned.contains('"v":2') || cleaned.contains('"p":[')) {
      final dStart = cleaned.indexOf('"d":[');
      final pSlice = dStart > 0 ? cleaned.substring(0, dStart) : cleaned;
      final tupleRe = RegExp(r'\[\s*\d+(?:\s*,\s*\d+){8}\s*\]');
      for (final m in tupleRe.allMatches(pSlice)) {
        try {
          final arr = jsonDecode(m.group(0)!) as List<dynamic>;
          final wp = _progressFromTuple(arr);
          progressById[wp.wordId] = wp;
        } catch (_) {}
      }
      if (dStart > 0) {
        final dSlice = cleaned.substring(dStart);
        final dRe =
            RegExp(r'\[\s*"\d{4}-\d{2}-\d{2}"(?:\s*,\s*\d+){4}\s*\]');
        for (final m in dRe.allMatches(dSlice)) {
          try {
            final arr = jsonDecode(m.group(0)!) as List<dynamic>;
            final dl = _logFromTuple(arr);
            logsByKey[dl.dateKey] = dl;
          } catch (_) {}
        }
      }
    }

    final progress = progressById.values.toList();
    var logs = logsByKey.values.toList();
    if (logs.isEmpty && progress.isNotEmpty) {
      logs = _synthesizeLogs(progress);
    }

    if (progress.isEmpty && logs.isEmpty) {
      throw const FormatException('无法识别的备份格式，请确认内容完整');
    }

    return BackupDecodeResult(
      progress: progress,
      logs: logs,
      wasTruncated: true,
    );
  }

  static WordProgress _progressFromTuple(List<dynamic> row) {
    return WordProgress(
      wordId: (row[0] as num).toInt(),
      repetitions: (row[1] as num).toInt(),
      intervalDays: (row[2] as num).toInt(),
      easeFactor: (row[3] as num).toDouble() / 100.0,
      nextReviewAt: (row[4] as num).toInt() * 1000,
      lastReviewAt: (row[5] as num).toInt() * 1000,
      correctCount: (row[6] as num).toInt(),
      wrongCount: (row[7] as num).toInt(),
      isFavorite: (row[8] as num).toInt() == 1,
    );
  }

  static DailyLog _logFromTuple(List<dynamic> row) {
    return DailyLog(
      dateKey: row[0].toString(),
      newCount: (row[1] as num).toInt(),
      reviewCount: (row[2] as num).toInt(),
      correctCount: (row[3] as num).toInt(),
      wrongCount: (row[4] as num).toInt(),
    );
  }

  static List<DailyLog> _synthesizeLogs(List<WordProgress> progress) {
    final grouped = <String, List<WordProgress>>{};
    for (final w in progress) {
      if (w.lastReviewAt <= 0) continue;
      final dt = DateTime.fromMillisecondsSinceEpoch(w.lastReviewAt);
      final key =
          '${dt.year.toString().padLeft(4, '0')}-${dt.month.toString().padLeft(2, '0')}-${dt.day.toString().padLeft(2, '0')}';
      grouped.putIfAbsent(key, () => []).add(w);
    }
    final keys = grouped.keys.toList()..sort();
    return [
      for (final k in keys)
        DailyLog(
          dateKey: k,
          newCount: grouped[k]!.length,
          reviewCount: 0,
          correctCount: grouped[k]!.fold(0, (s, w) => s + w.correctCount),
          wrongCount: grouped[k]!.fold(0, (s, w) => s + w.wrongCount),
        ),
    ];
  }
}
