import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

import '../models/stats.dart';
import '../models/word.dart';
import 'backup_codec.dart';

/// SharedPreferences-backed persistence service for Web previews.
class DbService {
  static const _progressKey = 'web_word_progress_v1';
  static const _logsKey = 'web_daily_log_v1';

  Future<Map<int, WordProgress>> loadAllProgress() async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString(_progressKey);
    if (raw == null || raw.isEmpty) return {};
    final list = (jsonDecode(raw) as List<dynamic>).cast<Map<String, dynamic>>();
    return {
      for (final row in list) row['word_id'] as int: WordProgress.fromMap(row),
    };
  }

  Future<void> _saveProgressMap(Map<int, WordProgress> map) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(
      _progressKey,
      jsonEncode([for (final p in map.values) p.toMap()]),
    );
  }

  Future<void> upsertProgress(WordProgress progress) async {
    final map = await loadAllProgress();
    map[progress.wordId] = progress;
    await _saveProgressMap(map);
  }

  Future<Map<String, DailyLog>> loadDailyLogs() async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString(_logsKey);
    if (raw == null || raw.isEmpty) return {};
    final list = (jsonDecode(raw) as List<dynamic>).cast<Map<String, dynamic>>();
    return {
      for (final row in list) row['date_key'] as String: DailyLog.fromMap(row),
    };
  }

  Future<void> _saveLogsMap(Map<String, DailyLog> map) async {
    final prefs = await SharedPreferences.getInstance();
    final sortedKeys = map.keys.toList()..sort();
    await prefs.setString(
      _logsKey,
      jsonEncode([for (final k in sortedKeys) map[k]!.toMap()]),
    );
  }

  Future<DailyLog> recordDailyStudy({
    required String dateKey,
    required bool isNew,
    required bool isReview,
    required bool isCorrect,
  }) async {
    final logs = await loadDailyLogs();
    final existing = logs[dateKey] ?? DailyLog(dateKey: dateKey);
    final updated = DailyLog(
      dateKey: dateKey,
      newCount: existing.newCount + (isNew ? 1 : 0),
      reviewCount: existing.reviewCount + (isReview ? 1 : 0),
      correctCount: existing.correctCount + (isCorrect ? 1 : 0),
      wrongCount: existing.wrongCount + (isCorrect ? 0 : 1),
    );
    logs[dateKey] = updated;
    await _saveLogsMap(logs);
    return updated;
  }

  Future<String> exportJson() async {
    final progress = await loadAllProgress();
    final logs = await loadDailyLogs();
    return BackupCodec.encodeCompact(
      progress.values.toList(),
      logs.values.toList(),
    );
  }

  Future<BackupDecodeResult> importJson(String jsonStr) async {
    final result = BackupCodec.decode(jsonStr);
    final progressMap = <int, WordProgress>{
      for (final wp in result.progress) wp.wordId: wp,
    };
    final logMap = <String, DailyLog>{
      for (final dl in result.logs) dl.dateKey: dl,
    };
    await _saveProgressMap(progressMap);
    await _saveLogsMap(logMap);
    return result;
  }

  Future<void> resetAll() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_progressKey);
    await prefs.remove(_logsKey);
  }
}
