import 'dart:math';

import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../models/sentence.dart';
import '../models/stats.dart';
import '../models/word.dart';
import '../services/backup_codec.dart';
import '../services/data_loader.dart';
import '../services/db_service.dart';
import '../services/srs_engine.dart';
import '../services/tts_service.dart';
import '../services/word_lookup_service.dart';

/// Central application state coordinating curriculum data, SRS progress, TTS, and settings.
class AppState extends ChangeNotifier {
  AppState({
    DbService? db,
    TtsService? tts,
  })  : _db = db ?? DbService(),
        tts = tts ?? TtsService();

  /// Creates a pre-populated in-memory state for widget and unit tests.
  factory AppState.inMemory({
    required List<WordItem> words,
    required List<SentenceItem> sentences,
    Map<String, String> dict = const {},
    TtsService? tts,
    Map<int, WordProgress>? initialProgress,
    AppSettings initialSettings = const AppSettings(),
  }) {
    final unitWordIds = <(int, int), List<int>>{};
    final unitSentIds = <(int, int), List<int>>{};
    for (final w in words) {
      unitWordIds.putIfAbsent((w.list, w.day), () => []).add(w.id);
    }
    for (final s in sentences) {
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

    final state = AppState(
      db: null,
      tts: tts ?? TtsService(enablePlatform: false),
    );
    state._persistEnabled = false;
    state.words = words;
    state.sentences = sentences;
    state.units = units;
    state._wordById = {for (final w in words) w.id: w};
    state._sentenceById = {for (final s in sentences) s.id: s};
    state.lookupService = WordLookupService(words: words, dict: dict);
    state.progressMap = Map<int, WordProgress>.from(initialProgress ?? {});
    state.settings = initialSettings;
    state.isReady = true;
    return state;
  }

  final DbService _db;
  final TtsService tts;
  SharedPreferences? _prefs;
  bool _persistEnabled = true;

  bool isReady = false;
  String? initError;

  List<WordItem> words = const [];
  List<SentenceItem> sentences = const [];
  List<StudyUnit> units = const [];
  Map<int, WordItem> _wordById = const {};
  Map<int, SentenceItem> _sentenceById = const {};
  late WordLookupService lookupService;

  Map<int, WordProgress> progressMap = {};
  Map<String, DailyLog> dailyLogs = {};
  AppSettings settings = const AppSettings();

  /// Loads static JSON assets, SQLite user progress, and SharedPreferences settings.
  Future<void> init() async {
    try {
      final data = await DataLoader.loadFromAssets();
      words = data.words;
      sentences = data.sentences;
      units = data.units;
      _wordById = {for (final w in words) w.id: w};
      _sentenceById = {for (final s in sentences) s.id: s};
      lookupService = WordLookupService(words: words, dict: data.dict);

      _prefs = await SharedPreferences.getInstance();
      settings = _loadSettings(_prefs!);

      progressMap = await _db.loadAllProgress();
      dailyLogs = await _db.loadDailyLogs();

      await tts.updateConfig(
        rate: settings.platformTtsRate,
        locale: settings.ttsLocale,
        uiSpeed: settings.playbackRate,
        useOnlineVoice: settings.useOnlineVoice,
      );
      isReady = true;
      initError = null;
    } catch (e) {
      initError = e.toString();
    }
    notifyListeners();
  }

  AppSettings _loadSettings(SharedPreferences prefs) {
    final themeIdx = prefs.getInt('theme_mode') ?? 0;
    final themeMode = ThemeMode.values[themeIdx.clamp(0, 2)];
    return AppSettings(
      dailyNewLimit: prefs.getInt('daily_new_limit') ?? 20,
      ttsSpeed: prefs.getDouble('tts_speed') ?? 1.0,
      ttsLocale: prefs.getString('tts_locale') ?? 'en-US',
      autoSpeakCard: prefs.getBool('auto_speak_card') ?? true,
      useOnlineVoice: prefs.getBool('use_online_voice') ?? true,
      themeMode: themeMode,
      lastList: prefs.getInt('last_list') ?? 1,
      lastDay: prefs.getInt('last_day') ?? 1,
    );
  }

  static String formatDateKey(DateTime dt) {
    final y = dt.year.toString().padLeft(4, '0');
    final m = dt.month.toString().padLeft(2, '0');
    final d = dt.day.toString().padLeft(2, '0');
    return '$y-$m-$d';
  }

  String get todayKey => formatDateKey(DateTime.now());

  DailyLog get todayLog => dailyLogs[todayKey] ?? DailyLog(dateKey: todayKey);

  WordProgress progressOf(int wordId) =>
      progressMap[wordId] ?? WordProgress(wordId: wordId);

  WordItem? wordById(int id) => _wordById[id];

  List<WordItem> wordsInUnit(int list, int day) {
    final unit = units.where((u) => u.list == list && u.day == day).firstOrNull;
    if (unit == null) return const [];
    return [for (final id in unit.wordIds) ?_wordById[id]];
  }

  List<SentenceItem> sentencesInUnit(int list, int day) {
    final unit = units.where((u) => u.list == list && u.day == day).firstOrNull;
    if (unit == null) return const [];
    return [for (final id in unit.sentenceIds) ?_sentenceById[id]];
  }

  StudyUnit? unitFor(int list, int day) =>
      units.where((u) => u.list == list && u.day == day).firstOrNull;

  /// All learned words whose next review time has arrived, oldest due first.
  List<WordItem> get dueWords {
    final now = DateTime.now();
    final dueEntries = progressMap.values.where((p) => p.isDue(now)).toList()
      ..sort((a, b) => a.nextReviewAt.compareTo(b.nextReviewAt));
    return [for (final p in dueEntries) ?_wordById[p.wordId]];
  }

  /// Unlearned main words for today, up to remaining daily quota, starting from last studied unit.
  List<WordItem> get todayNewWords {
    final remaining = max(0, settings.dailyNewLimit - todayLog.newCount);
    if (remaining == 0 || words.isEmpty) return const [];

    final startIndex = words.indexWhere(
      (w) => w.list == settings.lastList && w.day == settings.lastDay,
    );
    final offset = startIndex < 0 ? 0 : startIndex;
    final ordered = <WordItem>[
      ...words.sublist(offset),
      ...words.sublist(0, offset),
    ];

    final out = <WordItem>[];
    for (final w in ordered) {
      if (!progressOf(w.id).isLearned) {
        out.add(w);
        if (out.length >= remaining) break;
      }
    }
    return out;
  }

  List<WordItem> get todayQueue => [...dueWords, ...todayNewWords];

  List<WordItem> get favoriteWords {
    final ids = progressMap.values
        .where((p) => p.isFavorite)
        .map((p) => p.wordId)
        .toList();
    return [for (final id in ids) ?_wordById[id]];
  }

  List<WordItem> get mistakeWords {
    final list = progressMap.values.where((p) => p.wrongCount > 0).toList()
      ..sort((a, b) => b.wrongCount.compareTo(a.wrongCount));
    return [for (final p in list) ?_wordById[p.wordId]];
  }

  List<WordItem> hardestWords(int limit) => mistakeWords.take(limit).toList();

  int get learnedCount =>
      progressMap.values.where((p) => p.isLearned).length;

  int get masteredCount =>
      progressMap.values.where((p) => p.isMastered).length;

  int get streakDays {
    var streak = 0;
    final today = DateTime.now();
    for (var i = 0; i < 3650; i++) {
      final d = today.subtract(Duration(days: i));
      final log = dailyLogs[formatDateKey(d)];
      if (log != null && log.totalCount > 0) {
        streak++;
      } else if (i == 0) {
        // Streak still alive if user hasn't studied yet today but studied yesterday.
        continue;
      } else {
        break;
      }
    }
    return streak;
  }

  double get overallAccuracy {
    var correct = 0;
    var wrong = 0;
    for (final p in progressMap.values) {
      correct += p.correctCount;
      wrong += p.wrongCount;
    }
    final total = correct + wrong;
    return total == 0 ? 0 : correct / total;
  }

  /// Returns (learnedCount, masteredCount, totalCount) for [listNo].
  ({int learned, int mastered, int total}) listProgress(int listNo) {
    var learned = 0;
    var mastered = 0;
    var total = 0;
    for (final w in words) {
      if (w.list != listNo) continue;
      total++;
      final p = progressOf(w.id);
      if (p.isLearned) learned++;
      if (p.isMastered) mastered++;
    }
    return (learned: learned, mastered: mastered, total: total);
  }

  /// Returns (learnedCount, masteredCount, totalCount) for a specific unit.
  ({int learned, int mastered, int total}) unitProgress(StudyUnit unit) {
    var learned = 0;
    var mastered = 0;
    for (final id in unit.wordIds) {
      final p = progressOf(id);
      if (p.isLearned) learned++;
      if (p.isMastered) mastered++;
    }
    return (learned: learned, mastered: mastered, total: unit.wordIds.length);
  }

  Future<void> submitReview(int wordId, ReviewRating rating) async {
    final now = DateTime.now();
    final prev = progressOf(wordId);
    final wasLearned = prev.isLearned;
    final updated = SrsEngine.apply(prev, rating, now);
    progressMap[wordId] = updated;

    final isCorrect = rating != ReviewRating.again;
    await _recordLog(
      isNew: !wasLearned,
      isReview: wasLearned,
      isCorrect: isCorrect,
    );
    if (_persistEnabled) {
      await _db.upsertProgress(updated);
    }
    notifyListeners();
  }

  Future<void> recordQuizResult(int wordId, bool isCorrect) async {
    final now = DateTime.now();
    final prev = progressOf(wordId);
    final wasLearned = prev.isLearned;
    final WordProgress updated;
    if (!wasLearned && isCorrect) {
      updated = SrsEngine.apply(prev, ReviewRating.good, now);
    } else if (isCorrect) {
      updated = prev.copyWith(
        correctCount: prev.correctCount + 1,
        lastReviewAt: now.millisecondsSinceEpoch,
      );
    } else {
      updated = prev.copyWith(
        wrongCount: prev.wrongCount + 1,
        lastReviewAt: now.millisecondsSinceEpoch,
        nextReviewAt: now.millisecondsSinceEpoch,
      );
    }
    progressMap[wordId] = updated;

    await _recordLog(
      isNew: !wasLearned && isCorrect,
      isReview: wasLearned || !isCorrect,
      isCorrect: isCorrect,
    );
    if (_persistEnabled) {
      await _db.upsertProgress(updated);
    }
    notifyListeners();
  }

  Future<void> _recordLog({
    required bool isNew,
    required bool isReview,
    required bool isCorrect,
  }) async {
    final key = todayKey;
    if (_persistEnabled) {
      dailyLogs[key] = await _db.recordDailyStudy(
        dateKey: key,
        isNew: isNew,
        isReview: isReview,
        isCorrect: isCorrect,
      );
    } else {
      final prev = dailyLogs[key] ?? DailyLog(dateKey: key);
      dailyLogs[key] = DailyLog(
        dateKey: key,
        newCount: prev.newCount + (isNew ? 1 : 0),
        reviewCount: prev.reviewCount + (isReview ? 1 : 0),
        correctCount: prev.correctCount + (isCorrect ? 1 : 0),
        wrongCount: prev.wrongCount + (isCorrect ? 0 : 1),
      );
    }
  }

  Future<void> toggleFavorite(int wordId) async {
    final prev = progressOf(wordId);
    final updated = prev.copyWith(isFavorite: !prev.isFavorite);
    progressMap[wordId] = updated;
    if (_persistEnabled) {
      await _db.upsertProgress(updated);
    }
    notifyListeners();
  }

  Future<void> setLastUnit(int list, int day) async {
    if (settings.lastList == list && settings.lastDay == day) return;
    settings = settings.copyWith(lastList: list, lastDay: day);
    if (_persistEnabled) {
      await _prefs?.setInt('last_list', list);
      await _prefs?.setInt('last_day', day);
    }
    notifyListeners();
  }

  Future<void> updateSettings({
    int? dailyNewLimit,
    double? ttsSpeed,
    String? ttsLocale,
    bool? autoSpeakCard,
    bool? useOnlineVoice,
    ThemeMode? themeMode,
  }) async {
    settings = settings.copyWith(
      dailyNewLimit: dailyNewLimit,
      ttsSpeed: ttsSpeed,
      ttsLocale: ttsLocale,
      autoSpeakCard: autoSpeakCard,
      useOnlineVoice: useOnlineVoice,
      themeMode: themeMode,
    );
    if (_persistEnabled && _prefs != null) {
      await _prefs!.setInt('daily_new_limit', settings.dailyNewLimit);
      await _prefs!.setDouble('tts_speed', settings.ttsSpeed);
      await _prefs!.setString('tts_locale', settings.ttsLocale);
      await _prefs!.setBool('auto_speak_card', settings.autoSpeakCard);
      await _prefs!.setBool('use_online_voice', settings.useOnlineVoice);
      await _prefs!.setInt('theme_mode', settings.themeMode.index);
    }
    await tts.updateConfig(
      rate: settings.platformTtsRate,
      locale: settings.ttsLocale,
      uiSpeed: settings.playbackRate,
      useOnlineVoice: settings.useOnlineVoice,
    );
    notifyListeners();
  }

  Future<String> exportBackupJson() => _db.exportJson();

  Future<BackupDecodeResult> importBackupJson(String raw) async {
    final result = await _db.importJson(raw);
    progressMap = await _db.loadAllProgress();
    dailyLogs = await _db.loadDailyLogs();
    notifyListeners();
    return result;
  }

  Future<void> resetProgress() async {
    await _db.resetAll();
    progressMap = {};
    dailyLogs = {};
    notifyListeners();
  }
}
