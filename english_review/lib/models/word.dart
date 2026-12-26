/// Data models for curriculum vocabulary words, derivatives, SRS progress, and study units.
class Derivative {
  const Derivative({
    required this.word,
    required this.pos,
    required this.meaning,
  });

  final String word;
  final String pos;
  final String meaning;

  factory Derivative.fromJson(Map<String, dynamic> json) {
    return Derivative(
      word: (json['word'] as String? ?? '').trim(),
      pos: (json['pos'] as String? ?? '').trim(),
      meaning: (json['meaning'] as String? ?? '').trim(),
    );
  }
}

/// Main curriculum word entry (only main words are ever tested or quizzed).
class WordItem {
  const WordItem({
    required this.id,
    required this.list,
    required this.day,
    required this.word,
    required this.pos,
    required this.meaning,
    required this.derivatives,
  });

  final int id;
  final int list;
  final int day;
  final String word;
  final String pos;
  final String meaning;
  final List<Derivative> derivatives;

  String get unitKey => '$list-$day';
  String get unitLabel => 'List $list · Day $day';

  factory WordItem.fromJson(Map<String, dynamic> json) {
    final rawDerivs = json['derivatives'] as List<dynamic>? ?? const [];
    return WordItem(
      id: json['id'] as int,
      list: json['list'] as int,
      day: json['day'] as int,
      word: (json['word'] as String).trim(),
      pos: (json['pos'] as String? ?? '').trim(),
      meaning: (json['meaning'] as String? ?? '').trim(),
      derivatives: rawDerivs
          .map((e) => Derivative.fromJson(e as Map<String, dynamic>))
          .where((d) => d.word.isNotEmpty)
          .toList(),
    );
  }
}

/// Per-word spaced repetition and mastery tracking record.
class WordProgress {
  const WordProgress({
    required this.wordId,
    this.repetitions = 0,
    this.intervalDays = 0,
    this.easeFactor = 2.5,
    this.nextReviewAt = 0,
    this.lastReviewAt = 0,
    this.correctCount = 0,
    this.wrongCount = 0,
    this.isFavorite = false,
  });

  final int wordId;
  final int repetitions;
  final int intervalDays;
  final double easeFactor;
  final int nextReviewAt; // epoch ms
  final int lastReviewAt; // epoch ms, 0 if never learned
  final int correctCount;
  final int wrongCount;
  final bool isFavorite;

  bool get isLearned => lastReviewAt > 0;
  bool get isMastered => isLearned && intervalDays >= 7;

  bool isDue(DateTime now) =>
      isLearned && nextReviewAt <= now.millisecondsSinceEpoch;

  WordProgress copyWith({
    int? repetitions,
    int? intervalDays,
    double? easeFactor,
    int? nextReviewAt,
    int? lastReviewAt,
    int? correctCount,
    int? wrongCount,
    bool? isFavorite,
  }) {
    return WordProgress(
      wordId: wordId,
      repetitions: repetitions ?? this.repetitions,
      intervalDays: intervalDays ?? this.intervalDays,
      easeFactor: easeFactor ?? this.easeFactor,
      nextReviewAt: nextReviewAt ?? this.nextReviewAt,
      lastReviewAt: lastReviewAt ?? this.lastReviewAt,
      correctCount: correctCount ?? this.correctCount,
      wrongCount: wrongCount ?? this.wrongCount,
      isFavorite: isFavorite ?? this.isFavorite,
    );
  }

  Map<String, dynamic> toMap() => {
        'word_id': wordId,
        'repetitions': repetitions,
        'interval_days': intervalDays,
        'ease_factor': easeFactor,
        'next_review_at': nextReviewAt,
        'last_review_at': lastReviewAt,
        'correct_count': correctCount,
        'wrong_count': wrongCount,
        'is_favorite': isFavorite ? 1 : 0,
      };

  factory WordProgress.fromMap(Map<String, dynamic> map) {
    return WordProgress(
      wordId: map['word_id'] as int,
      repetitions: map['repetitions'] as int? ?? 0,
      intervalDays: map['interval_days'] as int? ?? 0,
      easeFactor: (map['ease_factor'] as num?)?.toDouble() ?? 2.5,
      nextReviewAt: map['next_review_at'] as int? ?? 0,
      lastReviewAt: map['last_review_at'] as int? ?? 0,
      correctCount: map['correct_count'] as int? ?? 0,
      wrongCount: map['wrong_count'] as int? ?? 0,
      isFavorite: (map['is_favorite'] as int? ?? 0) == 1,
    );
  }
}

/// One List-Day study unit containing aligned vocabulary and example sentences.
class StudyUnit {
  const StudyUnit({
    required this.list,
    required this.day,
    required this.wordIds,
    required this.sentenceIds,
  });

  final int list;
  final int day;
  final List<int> wordIds;
  final List<int> sentenceIds;

  String get key => '$list-$day';
  String get label => 'List $list · Day $day';
}
