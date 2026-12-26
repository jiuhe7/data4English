import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/word.dart';
import '../services/word_lookup_service.dart';
import '../state/app_state.dart';

/// Shows a bottom sheet displaying the tapped word's meaning, audio button,
/// and (if part of the curriculum) its main word, derivatives, and favorite toggle.
Future<void> showWordPopupSheet(
  BuildContext context,
  WordLookupResult result,
) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    showDragHandle: true,
    builder: (ctx) => WordPopupSheetContent(result: result),
  );
}

class WordPopupSheetContent extends StatelessWidget {
  const WordPopupSheetContent({
    super.key,
    required this.result,
  });

  final WordLookupResult result;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    final state = context.watch<AppState>();
    final mainWord = result.mainWord;
    final progress = mainWord != null ? state.progressOf(mainWord.id) : null;
    final showLemma =
        result.lemma.toLowerCase() != result.surface.toLowerCase();

    return DraggableScrollableSheet(
      expand: false,
      initialChildSize: mainWord != null && mainWord.derivatives.isNotEmpty
          ? 0.48
          : 0.34,
      minChildSize: 0.25,
      maxChildSize: 0.8,
      builder: (context, scrollController) {
        return SingleChildScrollView(
          controller: scrollController,
          padding: const EdgeInsets.fromLTRB(20, 4, 20, 28),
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
                          result.surface,
                          style: theme.textTheme.headlineSmall?.copyWith(
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        if (showLemma)
                          Container(
                            padding: const EdgeInsets.symmetric(
                              horizontal: 8,
                              vertical: 3,
                            ),
                            decoration: BoxDecoration(
                              color: cs.secondaryContainer,
                              borderRadius: BorderRadius.circular(8),
                            ),
                            child: Text(
                              '原形: ${result.lemma}',
                              style: theme.textTheme.labelMedium?.copyWith(
                                color: cs.onSecondaryContainer,
                              ),
                            ),
                          ),
                      ],
                    ),
                  ),
                  IconButton.filledTonal(
                    tooltip: '朗读单词',
                    onPressed: () => state.tts.speak(result.surface),
                    icon: const Icon(Icons.volume_up_rounded),
                  ),
                  if (mainWord != null && progress != null) ...[
                    const SizedBox(width: 4),
                    IconButton(
                      tooltip: progress.isFavorite ? '移出生词本' : '加入生词本',
                      onPressed: () => state.toggleFavorite(mainWord.id),
                      icon: Icon(
                        progress.isFavorite
                            ? Icons.star_rounded
                            : Icons.star_border_rounded,
                        color: progress.isFavorite ? Colors.amber.shade700 : null,
                      ),
                    ),
                  ],
                ],
              ),
              const SizedBox(height: 10),
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  if (result.pos.isNotEmpty) ...[
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 8,
                        vertical: 3,
                      ),
                      decoration: BoxDecoration(
                        color: cs.primaryContainer,
                        borderRadius: BorderRadius.circular(6),
                      ),
                      child: Text(
                        result.pos,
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
                      result.meaning,
                      style: theme.textTheme.titleMedium?.copyWith(
                        height: 1.35,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              if (mainWord == null)
                Chip(
                  visualDensity: VisualDensity.compact,
                  avatar: const Icon(Icons.menu_book_outlined, size: 16),
                  label: const Text('句中词典释义'),
                )
              else ...[
                Wrap(
                  spacing: 8,
                  runSpacing: 6,
                  children: [
                    Chip(
                      visualDensity: VisualDensity.compact,
                      avatar: const Icon(Icons.bookmark_outline, size: 16),
                      label: Text(mainWord.unitLabel),
                    ),
                    if (result.matchedDerivative != null)
                      Chip(
                        visualDensity: VisualDensity.compact,
                        backgroundColor: cs.tertiaryContainer,
                        label: Text(
                          '派生词',
                          style: TextStyle(color: cs.onTertiaryContainer),
                        ),
                      ),
                    _MasteryChip(progress: progress!),
                  ],
                ),
                if (result.matchedDerivative != null) ...[
                  const SizedBox(height: 12),
                  _ParentMainWordCard(
                    mainWord: mainWord,
                    onSpeak: () => state.tts.speak(mainWord.word),
                  ),
                ],
                if (mainWord.derivatives.isNotEmpty) ...[
                  const SizedBox(height: 14),
                  Text(
                    '派生词（点击可发音）',
                    style: theme.textTheme.labelLarge?.copyWith(
                      color: cs.onSurfaceVariant,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: [
                      for (final d in mainWord.derivatives)
                        _DerivativePill(
                          derivative: d,
                          isHighlighted:
                              result.matchedDerivative?.word.toLowerCase() ==
                                  d.word.toLowerCase(),
                          onTap: () => state.tts.speak(d.word),
                        ),
                    ],
                  ),
                ],
              ],
            ],
          ),
        );
      },
    );
  }
}

class _ParentMainWordCard extends StatelessWidget {
  const _ParentMainWordCard({
    required this.mainWord,
    required this.onSpeak,
  });

  final WordItem mainWord;
  final VoidCallback onSpeak;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    return Material(
      color: cs.surfaceContainerHighest.withValues(alpha: 0.6),
      borderRadius: BorderRadius.circular(12),
      child: InkWell(
        borderRadius: BorderRadius.circular(12),
        onTap: onSpeak,
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
          child: Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '所属主词',
                      style: theme.textTheme.labelSmall?.copyWith(
                        color: cs.onSurfaceVariant,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      '${mainWord.word} (${mainWord.pos}) ${mainWord.meaning}',
                      style: theme.textTheme.bodyMedium?.copyWith(
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ),
              ),
              const Icon(Icons.volume_up_outlined, size: 20),
            ],
          ),
        ),
      ),
    );
  }
}

class _DerivativePill extends StatelessWidget {
  const _DerivativePill({
    required this.derivative,
    required this.isHighlighted,
    required this.onTap,
  });

  final Derivative derivative;
  final bool isHighlighted;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return Material(
      color: isHighlighted
          ? cs.primaryContainer
          : cs.surfaceContainerHighest.withValues(alpha: 0.7),
      borderRadius: BorderRadius.circular(10),
      child: InkWell(
        borderRadius: BorderRadius.circular(10),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.volume_up_outlined, size: 15),
              const SizedBox(width: 5),
              Flexible(
                child: Text(
                  '${derivative.word} ${derivative.pos.isNotEmpty ? "(${derivative.pos}) " : ""}${derivative.meaning}',
                  style: Theme.of(context).textTheme.bodySmall?.copyWith(
                        fontWeight:
                            isHighlighted ? FontWeight.w600 : FontWeight.w500,
                      ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _MasteryChip extends StatelessWidget {
  const _MasteryChip({required this.progress});

  final WordProgress progress;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final String label;
    final Color bg;
    final Color fg;
    if (progress.isMastered) {
      label = '已掌握';
      bg = Colors.green.withValues(alpha: 0.15);
      fg = Colors.green.shade800;
    } else if (progress.isLearned) {
      label = '学习中 · ${progress.intervalDays}天';
      bg = cs.primaryContainer;
      fg = cs.onPrimaryContainer;
    } else {
      label = '未学习';
      bg = cs.surfaceContainerHighest;
      fg = cs.onSurfaceVariant;
    }
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Text(
        label,
        style: Theme.of(context).textTheme.labelSmall?.copyWith(
              color: fg,
              fontWeight: FontWeight.w600,
            ),
      ),
    );
  }
}
