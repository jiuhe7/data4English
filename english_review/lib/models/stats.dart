import 'package:flutter/material.dart';

/// Daily study activity summary stored in SQLite.
class DailyLog {
  const DailyLog({
    required this.dateKey,
    this.newCount = 0,
    this.reviewCount = 0,
    this.correctCount = 0,
    this.wrongCount = 0,
  });

  /// Format: YYYY-MM-DD
  final String dateKey;
  final int newCount;
  final int reviewCount;
  final int correctCount;
  final int wrongCount;

  int get totalCount => newCount + reviewCount;

  Map<String, dynamic> toMap() => {
        'date_key': dateKey,
        'new_count': newCount,
        'review_count': reviewCount,
        'correct_count': correctCount,
        'wrong_count': wrongCount,
      };

  factory DailyLog.fromMap(Map<String, dynamic> map) {
    return DailyLog(
      dateKey: map['date_key'] as String,
      newCount: map['new_count'] as int? ?? 0,
      reviewCount: map['review_count'] as int? ?? 0,
      correctCount: map['correct_count'] as int? ?? 0,
      wrongCount: map['wrong_count'] as int? ?? 0,
    );
  }
}

/// User preferences persisted in SharedPreferences.
class AppSettings {
  const AppSettings({
    this.dailyNewLimit = 20,
    this.ttsSpeed = 1.0,
    this.ttsLocale = 'en-US',
    this.autoSpeakCard = true,
    this.useOnlineVoice = true,
    this.themeMode = ThemeMode.system,
    this.lastList = 1,
    this.lastDay = 1,
  });

  final int dailyNewLimit;

  /// Display speed multiplier: 0.6x .. 1.4x (mapped to Android flutter_tts rate).
  final double ttsSpeed;
  final String ttsLocale;
  final bool autoSpeakCard;
  final bool useOnlineVoice;
  final ThemeMode themeMode;
  final int lastList;
  final int lastDay;

  /// Android flutter_tts normal speech rate is ~0.48 rather than 1.0.
  double get platformTtsRate => (ttsSpeed * 0.48).clamp(0.25, 0.75);

  /// Playback rate for online MP3 pronunciation.
  double get playbackRate => ttsSpeed.clamp(0.6, 1.4);

  AppSettings copyWith({
    int? dailyNewLimit,
    double? ttsSpeed,
    String? ttsLocale,
    bool? autoSpeakCard,
    bool? useOnlineVoice,
    ThemeMode? themeMode,
    int? lastList,
    int? lastDay,
  }) {
    return AppSettings(
      dailyNewLimit: dailyNewLimit ?? this.dailyNewLimit,
      ttsSpeed: ttsSpeed ?? this.ttsSpeed,
      ttsLocale: ttsLocale ?? this.ttsLocale,
      autoSpeakCard: autoSpeakCard ?? this.autoSpeakCard,
      useOnlineVoice: useOnlineVoice ?? this.useOnlineVoice,
      themeMode: themeMode ?? this.themeMode,
      lastList: lastList ?? this.lastList,
      lastDay: lastDay ?? this.lastDay,
    );
  }
}
