import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/word.dart';
import '../state/app_state.dart';
import 'interactive_sentence.dart';

/// Displays a main vocabulary word along with its tappable derivatives (for TTS),
/// status badge, speaker button, and favorite toggle.
class WordCardTile extends StatelessWidget {
  const WordCardTile({
    super.key,
    required this.word,
    this.showUnitBadge = false,
  });

  final WordItem word;
  final bool showUnitBadge;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    final state = context.watch<AppState>();
    final progress = state.progressOf(word.id);

    return Card(
      margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
      child: InkWell(
        borderRadius: BorderRadius.circular(12),
        onTap: () => showWordDetailSheet(context, word),
        child: Padding(
          padding: const EdgeInsets.fromLTRB(14, 12, 10, 12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.center,
                children: [
                  Expanded(
                    child: Wrap(
                      crossAxisAlignment: WrapCrossAlignment.center,
                      spacing: 8,
                      runSpacing: 4,
                      children: [
                        Text(
                          word.word,
                          style: theme.textTheme.titleMedium?.copyWith(
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        if (word.pos.isNotEmpty)
                          Container(
                            padding: const EdgeInsets.symmetric(
                              horizontal: 6,
                              vertical: 2,
                            ),
                            decoration: BoxDecoration(
                              color: cs.primaryContainer,
                              borderRadius: BorderRadius.circular(6),
                            ),
                            child: Text(
                              word.pos,
                              style: theme.textTheme.labelSmall?.copyWith(
                                color: cs.onPrimaryContainer,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ),
                        _StatusDot(progress: progress),
                        if (showUnitBadge)
                          Text(
                            word.unitLabel,
                            style: theme.textTheme.labelSmall?.copyWith(
                              color: cs.onSurfaceVariant,
                            ),
                          ),
                      ],
                    ),
                  ),
                  IconButton(
                    visualDensity: VisualDensity.compact,
                    tooltip: '朗读主词',
                    onPressed: () => state.tts.speak(word.word),
                    icon: const Icon(Icons.volume_up_outlined),
                  ),
                  IconButton(
                    visualDensity: VisualDensity.compact,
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
              ),
              const SizedBox(height: 4),
              Text(
                word.meaning,
                style: theme.textTheme.bodyMedium?.copyWith(
                  color: cs.onSurface,
                ),
              ),
              if (word.derivatives.isNotEmpty) ...[
                const SizedBox(height: 8),
                Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: [
                    for (final d in word.derivatives)
                      Material(
                        color: cs.surfaceContainerHighest.withValues(alpha: 0.7),
                        borderRadius: BorderRadius.circular(8),
                        child: InkWell(
                          borderRadius: BorderRadius.circular(8),
                          onTap: () => state.tts.speak(d.word),
                          child: Padding(
                            padding: const EdgeInsets.symmetric(
                              horizontal: 8,
                              vertical: 4,
                            ),
                            child: Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                Icon(
                                  Icons.volume_up_outlined,
                                  size: 13,
                                  color: cs.onSurfaceVariant,
                                ),
                                const SizedBox(width: 4),
                                Text(
                                  '${d.word} ${d.pos.isNotEmpty ? "(${d.pos}) " : ""}${d.meaning}',
                                  style: theme.textTheme.labelSmall?.copyWith(
                                    color: cs.onSurfaceVariant,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                      ),
                  ],
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class _StatusDot extends StatelessWidget {
  const _StatusDot({required this.progress});

  final WordProgress progress;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final String label;
    final Color color;
    if (progress.isMastered) {
      label = '已掌握';
      color = Colors.green.shade700;
    } else if (progress.isLearned) {
      label = '学习中';
      color = cs.primary;
    } else {
      label = '未学';
      color = cs.outline;
    }
    return Text(
      label,
      style: Theme.of(context).textTheme.labelSmall?.copyWith(
            color: color,
            fontWeight: FontWeight.w600,
          ),
    );
  }
}

/// Full detail bottom sheet for a main word, showing derivatives and matching unit sentences.
Future<void> showWordDetailSheet(BuildContext context, WordItem word) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    showDragHandle: true,
    builder: (ctx) => _WordDetailSheet(word: word),
  );
}

class _WordDetailSheet extends StatelessWidget {
  const _WordDetailSheet({required this.word});

  final WordItem word;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    final state = context.watch<AppState>();
    final progress = state.progressOf(word.id);
    final examples =
        state.lookupService.sentencesForWord(word, state.sentences);

    return DraggableScrollableSheet(
      expand: false,
      initialChildSize: 0.65,
      minChildSize: 0.35,
      maxChildSize: 0.9,
      builder: (context, scrollController) {
        return ListView(
          controller: scrollController,
          padding: const EdgeInsets.fromLTRB(20, 4, 20, 28),
          children: [
            Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        word.unitLabel,
                        style: theme.textTheme.labelMedium?.copyWith(
                          color: cs.primary,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        word.word,
                        style: theme.textTheme.headlineSmall?.copyWith(
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ],
                  ),
                ),
                IconButton.filledTonal(
                  tooltip: '朗读单词',
                  onPressed: () => state.tts.speak(word.word),
                  icon: const Icon(Icons.volume_up_rounded),
                ),
                const SizedBox(width: 4),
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
            ),
            const SizedBox(height: 10),
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (word.pos.isNotEmpty) ...[
                  Container(
                    padding:
                        const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(
                      color: cs.primaryContainer,
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(
                      word.pos,
                      style: theme.textTheme.labelMedium?.copyWith(
                        color: cs.onPrimaryContainer,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                ],
                Expanded(
                  child: Text(
                    word.meaning,
                    style: theme.textTheme.titleMedium,
                  ),
                ),
              ],
            ),
            if (word.derivatives.isNotEmpty) ...[
              const SizedBox(height: 18),
              Text(
                '派生词学习（点击即可发音）',
                style: theme.textTheme.titleSmall?.copyWith(
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(height: 8),
              for (final d in word.derivatives)
                Card(
                  margin: const EdgeInsets.only(bottom: 6),
                  color: cs.surfaceContainerLow,
                  child: ListTile(
                    dense: true,
                    onTap: () => state.tts.speak(d.word),
                    leading: const Icon(Icons.volume_up_outlined, size: 20),
                    title: Text(
                      '${d.word}  ${d.pos}',
                      style: const TextStyle(fontWeight: FontWeight.w600),
                    ),
                    subtitle: Text(d.meaning),
                  ),
                ),
            ],
            if (examples.isNotEmpty) ...[
              const SizedBox(height: 18),
              Text(
                '对应例句（点击句中任意单词可查词发音）',
                style: theme.textTheme.titleSmall?.copyWith(
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(height: 8),
              for (final s in examples)
                Card(
                  margin: const EdgeInsets.only(bottom: 10),
                  child: Padding(
                    padding: const EdgeInsets.all(12),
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
                              icon: const Icon(Icons.volume_up_outlined),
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
        );
      },
    );
  }
}
