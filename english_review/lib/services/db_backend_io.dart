import 'package:path/path.dart' as p;
import 'package:sqflite/sqflite.dart';

import '../models/stats.dart';
import '../models/word.dart';
import 'backup_codec.dart';

/// SQLite persistence service for word SRS progress and daily study logs (Android/IO).
class DbService {
  Database? _db;

  Future<Database> _database() async {
    if (_db != null) return _db!;
    final dbDir = await getDatabasesPath();
    final dbPath = p.join(dbDir, 'english_review.db');
    _db = await openDatabase(
      dbPath,
      version: 1,
      onCreate: (db, version) async {
        await db.execute('''
          CREATE TABLE word_progress (
            word_id INTEGER PRIMARY KEY,
            repetitions INTEGER NOT NULL DEFAULT 0,
            interval_days INTEGER NOT NULL DEFAULT 0,
            ease_factor REAL NOT NULL DEFAULT 2.5,
            next_review_at INTEGER NOT NULL DEFAULT 0,
            last_review_at INTEGER NOT NULL DEFAULT 0,
            correct_count INTEGER NOT NULL DEFAULT 0,
            wrong_count INTEGER NOT NULL DEFAULT 0,
            is_favorite INTEGER NOT NULL DEFAULT 0
          )
        ''');
        await db.execute('''
          CREATE TABLE daily_log (
            date_key TEXT PRIMARY KEY,
            new_count INTEGER NOT NULL DEFAULT 0,
            review_count INTEGER NOT NULL DEFAULT 0,
            correct_count INTEGER NOT NULL DEFAULT 0,
            wrong_count INTEGER NOT NULL DEFAULT 0
          )
        ''');
      },
    );
    return _db!;
  }

  Future<Map<int, WordProgress>> loadAllProgress() async {
    final db = await _database();
    final rows = await db.query('word_progress');
    return {
      for (final row in rows)
        row['word_id'] as int: WordProgress.fromMap(row),
    };
  }

  Future<void> upsertProgress(WordProgress progress) async {
    final db = await _database();
    await db.insert(
      'word_progress',
      progress.toMap(),
      conflictAlgorithm: ConflictAlgorithm.replace,
    );
  }

  Future<Map<String, DailyLog>> loadDailyLogs() async {
    final db = await _database();
    final rows = await db.query('daily_log', orderBy: 'date_key ASC');
    return {
      for (final row in rows) row['date_key'] as String: DailyLog.fromMap(row),
    };
  }

  Future<DailyLog> recordDailyStudy({
    required String dateKey,
    required bool isNew,
    required bool isReview,
    required bool isCorrect,
  }) async {
    final db = await _database();
    final rows = await db.query(
      'daily_log',
      where: 'date_key = ?',
      whereArgs: [dateKey],
      limit: 1,
    );
    final existing =
        rows.isEmpty ? DailyLog(dateKey: dateKey) : DailyLog.fromMap(rows.first);
    final updated = DailyLog(
      dateKey: dateKey,
      newCount: existing.newCount + (isNew ? 1 : 0),
      reviewCount: existing.reviewCount + (isReview ? 1 : 0),
      correctCount: existing.correctCount + (isCorrect ? 1 : 0),
      wrongCount: existing.wrongCount + (isCorrect ? 0 : 1),
    );
    await db.insert(
      'daily_log',
      updated.toMap(),
      conflictAlgorithm: ConflictAlgorithm.replace,
    );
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
    final db = await _database();
    await db.transaction((txn) async {
      await txn.delete('word_progress');
      await txn.delete('daily_log');
      for (final wp in result.progress) {
        await txn.insert(
          'word_progress',
          wp.toMap(),
          conflictAlgorithm: ConflictAlgorithm.replace,
        );
      }
      for (final dl in result.logs) {
        await txn.insert(
          'daily_log',
          dl.toMap(),
          conflictAlgorithm: ConflictAlgorithm.replace,
        );
      }
    });
    return result;
  }

  Future<void> resetAll() async {
    final db = await _database();
    await db.delete('word_progress');
    await db.delete('daily_log');
  }
}
