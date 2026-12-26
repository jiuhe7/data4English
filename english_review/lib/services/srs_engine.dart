import 'dart:math';

import '../models/word.dart';

/// Four-level flashcard self-assessment ratings.
enum ReviewRating {
  again,
  hard,
  good,
  easy,
}

/// Pure SM-2 inspired spaced-repetition scheduling engine.
class SrsEngine {
  static const double minEase = 1.3;
  static const double maxEase = 3.0;

  /// Applies [rating] to [current] at [now] and returns the updated progress.
  static WordProgress apply(
    WordProgress current,
    ReviewRating rating,
    DateTime now,
  ) {
    final rep = current.repetitions;
    final interval = current.intervalDays;
    final ef = current.easeFactor;
    final nowMs = now.millisecondsSinceEpoch;
    final startOfToday = DateTime(now.year, now.month, now.day);

    switch (rating) {
      case ReviewRating.again:
        return current.copyWith(
          repetitions: 0,
          intervalDays: 0,
          easeFactor: max(minEase, ef - 0.2),
          nextReviewAt: now.add(const Duration(minutes: 10)).millisecondsSinceEpoch,
          lastReviewAt: nowMs,
          wrongCount: current.wrongCount + 1,
        );

      case ReviewRating.hard:
        final nextInterval = rep == 0 ? 1 : max(1, (interval * 1.2).round());
        return current.copyWith(
          repetitions: max(1, rep),
          intervalDays: nextInterval,
          easeFactor: max(minEase, ef - 0.15),
          nextReviewAt:
              startOfToday.add(Duration(days: nextInterval)).millisecondsSinceEpoch,
          lastReviewAt: nowMs,
          correctCount: current.correctCount + 1,
        );

      case ReviewRating.good:
        final int nextInterval;
        if (rep == 0) {
          nextInterval = 1;
        } else if (rep == 1) {
          nextInterval = 3;
        } else {
          nextInterval = max(1, (interval * ef).round());
        }
        return current.copyWith(
          repetitions: rep + 1,
          intervalDays: nextInterval,
          easeFactor: ef,
          nextReviewAt:
              startOfToday.add(Duration(days: nextInterval)).millisecondsSinceEpoch,
          lastReviewAt: nowMs,
          correctCount: current.correctCount + 1,
        );

      case ReviewRating.easy:
        final nextInterval =
            rep == 0 ? 4 : max(2, (interval * ef * 1.3).round());
        return current.copyWith(
          repetitions: rep + 1,
          intervalDays: nextInterval,
          easeFactor: min(maxEase, ef + 0.1),
          nextReviewAt:
              startOfToday.add(Duration(days: nextInterval)).millisecondsSinceEpoch,
          lastReviewAt: nowMs,
          correctCount: current.correctCount + 1,
        );
    }
  }

  /// Human-readable Chinese label previewing the next review interval.
  static String previewLabel(WordProgress current, ReviewRating rating) {
    final rep = current.repetitions;
    final interval = current.intervalDays;
    final ef = current.easeFactor;

    switch (rating) {
      case ReviewRating.again:
        return '稍后重来';
      case ReviewRating.hard:
        final d = rep == 0 ? 1 : max(1, (interval * 1.2).round());
        return '$d天后';
      case ReviewRating.good:
        final d = rep == 0 ? 1 : (rep == 1 ? 3 : max(1, (interval * ef).round()));
        return '$d天后';
      case ReviewRating.easy:
        final d = rep == 0 ? 4 : max(2, (interval * ef * 1.3).round());
        return '$d天后';
    }
  }
}
