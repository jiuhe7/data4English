import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/sentence.dart';
import '../models/word.dart';
import '../services/srs_engine.dart';
import '../services/word_lookup_service.dart';
import '../state/app_state.dart';
import '../widgets/interactive_sentence.dart';
import '../widgets/word_card_tile.dart';

/// Spaced-repetition flashcard study screen with immediate one-tap judgment.
/// Judgment buttons (不认识 / 模糊 / 认识 / 太简单) are always visible right away;
/// tapping 不认识 or 模糊 on an unrevealed card reveals meaning, derivatives,
/// and sentences for review before advancing.
class FlashcardScreen extends StatefulWidget {
  const FlashcardScreen({
    super.key,
    required this.title,
    required this.initialWords,
  });

  final String title;
  final List<WordItem> initialWords;

  @override
  State<FlashcardScreen> createState() => _FlashcardScreenState();
}

class _FlashcardScreenState extends State<FlashcardScreen> {
  late List<WordItem> _queue;
  late final AppState _appState;
  int _index = 0;
  bool _revealed = false;
  bool _pendingNext = false;
  bool _showHintSentence = false;
  WordItem? _lastQuickWord;
  int _reviewedCount = 0;
  int _againCount = 0;
  final Set<int> _requeuedIds = {};

  @override
  void initState() {
    super.initState();
    _appState = context.read<AppState>();
    _queue = List<WordItem>.from(widget.initialWords);
    WidgetsBinding.instance
        .addPostFrameCallback((_) => _speakAndPrefetchCurrent());
  }

  @override
  void dispose() {
    _appState.tts.stop();
    super.dispose();
  }

  void _speakAndPrefetchCurrent() {
    if (!mounted || _index >= _queue.length) return;
    if (_appState.settings.autoSpeakCard) {
      _appState.tts.speak(_queue[_index].word);
    }
    if (_index + 1 < _queue.length) {
      _appState.tts.prefetch(_queue[_index + 1].word);
    }
    if (_index + 2 < _queue.length) {
      _appState.tts.prefetch(_queue[_index + 2].word);
    }
  }

  String _maskSentence(SentenceItem sentence, WordItem word) {
    final targets = <String>{word.word.toLowerCase()};
    final buf = StringBuffer();
    for (final tok in _appState.lookupService.tokenizeSentence(sentence.en)) {
      if (tok.isWord &&
          WordLookupService.stemCandidates(tok.text).any(targets.contains)) {
        buf.write('______');
      } else {
        buf.write(tok.text);
      }
    }
    return buf.toString();
  }

  void _enqueueAgain(WordItem word) {
    if (_requeuedIds.contains(word.id)) return;
    _requeuedIds.add(word.id);
    if (_index + 1 < _queue.length) {
      final insertAt = (_index + 4).clamp(_index + 1, _queue.length);
      _queue.insert(insertAt, word);
    } else {
      _queue.add(word);
    }
  }

  Future<void> _rate(ReviewRating rating) async {
    final current = _queue[_index];
    await _appState.submitReview(current.id, rating);

    if (rating == ReviewRating.again) {
      _againCount++;
      _enqueueAgain(current);
    } else {
      _reviewedCount++;
    }

    if (!mounted) return;
    if ((rating == ReviewRating.again || rating == ReviewRating.hard) &&
        !_revealed) {
      setState(() {
        _revealed = true;
        _pendingNext = true;
        _lastQuickWord = null;
      });
      return;
    }

    final quickBannerWord =
        ((rating == ReviewRating.good || rating == ReviewRating.easy) &&
                !_revealed)
            ? current
            : null;
    setState(() {
      _lastQuickWord = quickBannerWord;
      _index++;
      _revealed = false;
      _pendingNext = false;
      _showHintSentence = false;
    });
    _speakAndPrefetchCurrent();
  }

  void _advanceNext() {
    setState(() {
      _lastQuickWord = null;
      _index++;
      _revealed = false;
      _pendingNext = false;
      _showHintSentence = false;
    });
    _speakAndPrefetchCurrent();
  }

  Future<void> _undoLastQuickWord() async {
    final prev = _lastQuickWord;
    if (prev == null) return;
    await _appState.submitReview(prev.id, ReviewRating.again);
    _againCount++;
    _enqueueAgain(prev);
    if (!mounted) return;
    setState(() => _lastQuickWord = null);
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    final state = context.watch<AppState>();

    if (_queue.isEmpty) {
      return Scaffold(
        appBar: AppBar(title: Text(widget.title)),
        body: const Center(
          child: Text('暂无需要学习的单词'),
        ),
      );
    }

    if (_index >= _queue.length) {
      return Scaffold(
        appBar: AppBar(title: Text(widget.title)),
        body: Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(Icons.check_circle_rounded,
                    size: 72, color: Colors.green.shade600),
                const SizedBox(height: 16),
                Text(
                  '本轮闪卡复习完成！',
                  style: theme.textTheme.headlineSmall
                      ?.copyWith(fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 8),
                Text(
                  '完成 $_reviewedCount 词${_againCount > 0 ? " · 重学 $_againCount 次" : ""}',
                  style: theme.textTheme.bodyLarge
                      ?.copyWith(color: cs.onSurfaceVariant),
                ),
                const SizedBox(height: 24),
                FilledButton.icon(
                  onPressed: () => Navigator.of(context).pop(),
                  icon: const Icon(Icons.done_rounded),
                  label: const Text('返回'),
                ),
              ],
            ),
          ),
        ),
      );
    }

    final word = _queue[_index];
    final progress = state.progressOf(word.id);
    final examples = state.lookupService
        .sentencesForWord(word, state.sentences, maxCount: 2);

    return Scaffold(
      appBar: AppBar(
        title: Text(widget.title),
        actions: [
          Center(
            child: Padding(
              padding: const EdgeInsets.only(right: 4),
              child: Text(
                '${_index + 1} / ${_queue.length}',
                style: theme.textTheme.labelLarge,
              ),
            ),
          ),
          IconButton(
            tooltip: progress.isFavorite ? '移出生词本' : '加入生词本',
            onPressed: () => state.toggleFavorite(word.id),
            icon: Icon(
              progress.isFavorite
                  ? Icons.star_rounded
                  : Icons.star_border_rounded,
              color: progress.isFavorite ? Colors.amber.shade700 : null,
            ),
          ),
        ],
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(3),
          child: LinearProgressIndicator(
            value: (_index + 1) / _queue.length,
          ),
        ),
      ),
      body: SafeArea(
        child: Column(
          children: [
            if (_lastQuickWord != null && !_pendingNext)
              _QuickWordBanner(
                word: _lastQuickWord!,
                onTap: () => showWordDetailSheet(context, _lastQuickWord!),
                onWrong: _undoLastQuickWord,
              ),
            Expanded(
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Card(
                      elevation: 1,
                      child: InkWell(
                        borderRadius: BorderRadius.circular(12),
                        onTap: () {
                          if (!_revealed) {
                            setState(() => _revealed = true);
                          }
                        },
                        child: Padding(
                          padding: const EdgeInsets.all(20),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                children: [
                                  Chip(
                                    visualDensity: VisualDensity.compact,
                                    label: Text(word.unitLabel),
                                  ),
                                  if (word.pos.isNotEmpty) ...[
                                    const SizedBox(width: 8),
                                    Chip(
                                      visualDensity: VisualDensity.compact,
                                      backgroundColor: cs.primaryContainer,
                                      label: Text(
                                        word.pos,
                                        style: TextStyle(
                                          color: cs.onPrimaryContainer,
                                          fontWeight: FontWeight.w600,
                                        ),
                                      ),
                                    ),
                                  ],
                                  const Spacer(),
                                  IconButton.filledTonal(
                                    tooltip: '朗读单词',
                                    onPressed: () => state.tts.speak(word.word),
                                    icon: const Icon(Icons.volume_up_rounded),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 18),
                              Center(
                                child: Text(
                                  word.word,
                                  textAlign: TextAlign.center,
                                  style: theme.textTheme.displaySmall?.copyWith(
                                    fontWeight: FontWeight.w800,
                                    letterSpacing: -0.5,
                                  ),
                                ),
                              ),
                              const SizedBox(height: 18),
                              if (!_revealed) ...[
                                if (_showHintSentence && examples.isNotEmpty)
                                  Container(
                                    width: double.infinity,
                                    padding: const EdgeInsets.all(12),
                                    margin: const EdgeInsets.only(bottom: 12),
                                    decoration: BoxDecoration(
                                      color: cs.surfaceContainerHighest
                                          .withValues(alpha: 0.55),
                                      borderRadius: BorderRadius.circular(10),
                                    ),
                                    child: Text(
                                      _maskSentence(examples.first, word),
                                      style: theme.textTheme.bodyMedium
                                          ?.copyWith(height: 1.5),
                                    ),
                                  ),
                                Center(
                                  child: Wrap(
                                    spacing: 8,
                                    children: [
                                      if (!_showHintSentence &&
                                          examples.isNotEmpty)
                                        TextButton.icon(
                                          onPressed: () => setState(
                                              () => _showHintSentence = true),
                                          icon: const Icon(
                                              Icons.lightbulb_outline,
                                              size: 18),
                                          label: const Text('提示例句'),
                                        ),
                                      TextButton.icon(
                                        onPressed: () =>
                                            setState(() => _revealed = true),
                                        icon: const Icon(
                                            Icons.visibility_outlined,
                                            size: 18),
                                        label: const Text('查看释义/派生词'),
                                      ),
                                    ],
                                  ),
                                ),
                              ] else ...[
                                const Divider(),
                                const SizedBox(height: 10),
                                Text(
                                  word.meaning,
                                  style: theme.textTheme.titleLarge?.copyWith(
                                    fontWeight: FontWeight.w600,
                                  ),
                                ),
                                if (word.derivatives.isNotEmpty) ...[
                                  const SizedBox(height: 18),
                                  Text(
                                    '派生词（点击可发音，不纳入测验）',
                                    style:
                                        theme.textTheme.labelLarge?.copyWith(
                                      color: cs.onSurfaceVariant,
                                      fontWeight: FontWeight.w600,
                                    ),
                                  ),
                                  const SizedBox(height: 8),
                                  Wrap(
                                    spacing: 8,
                                    runSpacing: 8,
                                    children: [
                                      for (final d in word.derivatives)
                                        ActionChip(
                                          avatar: const Icon(
                                            Icons.volume_up_outlined,
                                            size: 16,
                                          ),
                                          label: Text(
                                            '${d.word} ${d.pos.isNotEmpty ? "(${d.pos}) " : ""}${d.meaning}',
                                          ),
                                          onPressed: () =>
                                              state.tts.speak(d.word),
                                        ),
                                    ],
                                  ),
                                ],
                              ],
                            ],
                          ),
                        ),
                      ),
                    ),
                    if (_revealed && examples.isNotEmpty) ...[
                      const SizedBox(height: 16),
                      Text(
                        '例句语境（点击句中任意单词可发音并查词）',
                        style: theme.textTheme.titleSmall?.copyWith(
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(height: 8),
                      for (final s in examples)
                        Card(
                          margin: const EdgeInsets.only(bottom: 10),
                          child: Padding(
                            padding: const EdgeInsets.all(14),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Expanded(
                                      child: InteractiveSentenceText(
                                        text: s.en,
                                        unitList: s.list,
                                        unitDay: s.day,
                                      ),
                                    ),
                                    IconButton(
                                      visualDensity: VisualDensity.compact,
                                      tooltip: '朗读整句',
                                      onPressed: () => state.tts.speak(s.en),
                                      icon:
                                          const Icon(Icons.volume_up_outlined),
                                    ),
                                  ],
                                ),
                                if (s.zh.isNotEmpty) ...[
                                  const SizedBox(height: 6),
                                  Text(
                                    s.zh,
                                    style: theme.textTheme.bodyMedium?.copyWith(
                                      color: cs.onSurfaceVariant,
                                    ),
                                  ),
                                ],
                              ],
                            ),
                          ),
                        ),
                    ],
                  ],
                ),
              ),
            ),
            Container(
              padding: const EdgeInsets.fromLTRB(12, 8, 12, 12),
              decoration: BoxDecoration(
                color: cs.surface,
                border: Border(
                  top: BorderSide(color: cs.outlineVariant, width: 0.6),
                ),
              ),
              child: _pendingNext
                  ? SizedBox(
                      width: double.infinity,
                      child: FilledButton.icon(
                        style: FilledButton.styleFrom(
                          padding: const EdgeInsets.symmetric(vertical: 14),
                        ),
                        onPressed: _advanceNext,
                        icon: const Icon(Icons.arrow_forward_rounded),
                        label: const Text(
                          '继续下一个',
                          style: TextStyle(
                              fontSize: 16, fontWeight: FontWeight.w700),
                        ),
                      ),
                    )
                  : Row(
                      children: [
                        _RatingButton(
                          label: '不认识',
                          sub: SrsEngine.previewLabel(
                              progress, ReviewRating.again),
                          color: Colors.red.shade600,
                          onTap: () => _rate(ReviewRating.again),
                        ),
                        const SizedBox(width: 8),
                        _RatingButton(
                          label: '模糊',
                          sub: SrsEngine.previewLabel(
                              progress, ReviewRating.hard),
                          color: Colors.orange.shade700,
                          onTap: () => _rate(ReviewRating.hard),
                        ),
                        const SizedBox(width: 8),
                        _RatingButton(
                          label: '认识',
                          sub: SrsEngine.previewLabel(
                              progress, ReviewRating.good),
                          color: cs.primary,
                          onTap: () => _rate(ReviewRating.good),
                        ),
                        const SizedBox(width: 8),
                        _RatingButton(
                          label: '太简单',
                          sub: SrsEngine.previewLabel(
                              progress, ReviewRating.easy),
                          color: Colors.green.shade700,
                          onTap: () => _rate(ReviewRating.easy),
                        ),
                      ],
                    ),
            ),
          ],
        ),
      ),
    );
  }
}

class _QuickWordBanner extends StatelessWidget {
  const _QuickWordBanner({
    required this.word,
    required this.onTap,
    required this.onWrong,
  });

  final WordItem word;
  final VoidCallback onTap;
  final VoidCallback onWrong;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    return Material(
      color: cs.surfaceContainerHighest.withValues(alpha: 0.55),
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(14, 6, 8, 6),
          child: Row(
            children: [
              Icon(Icons.history_rounded, size: 16, color: cs.onSurfaceVariant),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  '上一词：${word.word} ${word.pos.isNotEmpty ? "(${word.pos}) " : ""}${word.meaning}',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: cs.onSurfaceVariant,
                  ),
                ),
              ),
              TextButton(
                style: TextButton.styleFrom(
                  visualDensity: VisualDensity.compact,
                  padding: const EdgeInsets.symmetric(horizontal: 8),
                ),
                onPressed: onWrong,
                child: Text(
                  '记错了',
                  style: TextStyle(color: Colors.red.shade600, fontSize: 12),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _RatingButton extends StatelessWidget {
  const _RatingButton({
    required this.label,
    required this.sub,
    required this.color,
    required this.onTap,
  });

  final String label;
  final String sub;
  final Color color;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: FilledButton.tonal(
        style: FilledButton.styleFrom(
          backgroundColor: color.withValues(alpha: 0.14),
          foregroundColor: color,
          padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 4),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
          ),
        ),
        onPressed: onTap,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              label,
              style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13),
            ),
            const SizedBox(height: 2),
            Text(
              sub,
              style: const TextStyle(fontSize: 11),
            ),
          ],
        ),
      ),
    );
  }
}
