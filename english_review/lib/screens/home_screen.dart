import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../state/app_state.dart';
import 'cloze_screen.dart';
import 'flashcard_screen.dart';
import 'quiz_screen.dart';
import 'unit_detail_screen.dart';
import 'wordbook_screen.dart';

/// Home tab showing today's review/new task progress, quick study modes,
/// and shortcut to continue the last studied unit.
class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    final state = context.watch<AppState>();

    final due = state.dueWords;
    final newWords = state.todayNewWords;
    final queue = [...due, ...newWords];
    final todayLog = state.todayLog;
    final lastUnit =
        state.unitFor(state.settings.lastList, state.settings.lastDay);
    final newProgress = state.settings.dailyNewLimit == 0
        ? 1.0
        : (todayLog.newCount / state.settings.dailyNewLimit).clamp(0.0, 1.0);

    return Scaffold(
      appBar: AppBar(
        title: const Text('英语复习'),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 12),
            child: Chip(
              visualDensity: VisualDensity.compact,
              avatar: Icon(Icons.local_fire_department_rounded,
                  size: 18, color: Colors.orange.shade700),
              label: Text('连续 ${state.streakDays} 天'),
            ),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
        children: [
          Card(
            color: cs.primaryContainer.withValues(alpha: 0.5),
            child: Padding(
              padding: const EdgeInsets.all(18),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Text(
                        '今日学习任务',
                        style: theme.textTheme.titleLarge?.copyWith(
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                      const Spacer(),
                      Text(
                        '今日已完成 ${todayLog.totalCount} 词',
                        style: theme.textTheme.labelMedium?.copyWith(
                          color: cs.onSurfaceVariant,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 14),
                  Row(
                    children: [
                      Expanded(
                        child: _TaskNumber(
                          value: '${due.length}',
                          label: '待复习',
                          color: due.isNotEmpty
                              ? Colors.orange.shade800
                              : cs.primary,
                        ),
                      ),
                      Expanded(
                        child: _TaskNumber(
                          value: '${newWords.length}',
                          label: '待学新词',
                          color: cs.primary,
                        ),
                      ),
                      Expanded(
                        child: _TaskNumber(
                          value: '${todayLog.newCount}/${state.settings.dailyNewLimit}',
                          label: '今日新词进度',
                          color: Colors.green.shade700,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  ClipRRect(
                    borderRadius: BorderRadius.circular(6),
                    child: LinearProgressIndicator(
                      value: newProgress,
                      minHeight: 7,
                    ),
                  ),
                  const SizedBox(height: 16),
                  SizedBox(
                    width: double.infinity,
                    child: FilledButton.icon(
                      style: FilledButton.styleFrom(
                        padding: const EdgeInsets.symmetric(vertical: 14),
                      ),
                      onPressed: () {
                        final studyList = queue.isNotEmpty
                            ? queue
                            : (lastUnit != null
                                ? state.wordsInUnit(lastUnit.list, lastUnit.day)
                                : state.words.take(20).toList());
                        Navigator.of(context).push(
                          MaterialPageRoute<void>(
                            builder: (_) => FlashcardScreen(
                              title: queue.isNotEmpty ? '今日闪卡复习' : '巩固复习',
                              initialWords: studyList,
                            ),
                          ),
                        );
                      },
                      icon: const Icon(Icons.play_arrow_rounded),
                      label: Text(
                        queue.isNotEmpty
                            ? '开始今日学习 (${queue.length} 词)'
                            : '今日目标达成 · 再巩固一轮',
                        style: const TextStyle(
                            fontSize: 16, fontWeight: FontWeight.w700),
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),
          Text(
            '专项练习',
            style: theme.textTheme.titleMedium
                ?.copyWith(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 10),
          Row(
            children: [
              Expanded(
                child: _QuickActionCard(
                  icon: Icons.quiz_outlined,
                  title: '单词测验',
                  subtitle: '主词中英/拼写',
                  color: cs.primary,
                  onTap: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => const QuizScreen(),
                      ),
                    );
                  },
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: _QuickActionCard(
                  icon: Icons.edit_note_rounded,
                  title: '例句挖空',
                  subtitle: '语境选词填空',
                  color: cs.secondary,
                  onTap: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => const ClozeScreen(title: '随机例句挖空'),
                      ),
                    );
                  },
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: _QuickActionCard(
                  icon: Icons.bookmarks_outlined,
                  title: '生词/错题',
                  subtitle:
                      '${state.favoriteWords.length} / ${state.mistakeWords.length}',
                  color: Colors.amber.shade800,
                  onTap: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => const WordbookScreen(),
                      ),
                    );
                  },
                ),
              ),
            ],
          ),
          if (lastUnit != null) ...[
            const SizedBox(height: 16),
            Text(
              '继续学习',
              style: theme.textTheme.titleMedium
                  ?.copyWith(fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 8),
            Builder(
              builder: (_) {
                final up = state.unitProgress(lastUnit);
                final ratio =
                    up.total == 0 ? 0.0 : up.learned / up.total;
                return Card(
                  child: ListTile(
                    leading: CircleAvatar(
                      backgroundColor: cs.secondaryContainer,
                      child: Icon(Icons.menu_book_rounded,
                          color: cs.onSecondaryContainer),
                    ),
                    title: Text(
                      lastUnit.label,
                      style: const TextStyle(fontWeight: FontWeight.w700),
                    ),
                    subtitle: Text(
                      '${lastUnit.wordIds.length} 词 · ${lastUnit.sentenceIds.length} 句 · 已学 ${up.learned}/${up.total}',
                    ),
                    trailing: SizedBox(
                      width: 36,
                      height: 36,
                      child: CircularProgressIndicator(
                        value: ratio,
                        strokeWidth: 4,
                        backgroundColor: cs.surfaceContainerHighest,
                      ),
                    ),
                    onTap: () {
                      Navigator.of(context).push(
                        MaterialPageRoute<void>(
                          builder: (_) => UnitDetailScreen(unit: lastUnit),
                        ),
                      );
                    },
                  ),
                );
              },
            ),
          ],
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.symmetric(vertical: 14, horizontal: 12),
              child: Row(
                children: [
                  Expanded(
                    child: _TaskNumber(
                      value: '${state.learnedCount}',
                      label: '已学词数',
                      color: cs.primary,
                    ),
                  ),
                  Expanded(
                    child: _TaskNumber(
                      value: '${state.masteredCount}',
                      label: '已掌握',
                      color: Colors.green.shade700,
                    ),
                  ),
                  Expanded(
                    child: _TaskNumber(
                      value: '${state.words.length}',
                      label: '总主词数',
                      color: cs.onSurfaceVariant,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _TaskNumber extends StatelessWidget {
  const _TaskNumber({
    required this.value,
    required this.label,
    required this.color,
  });

  final String value;
  final String label;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Text(
          value,
          style: Theme.of(context).textTheme.titleLarge?.copyWith(
                fontWeight: FontWeight.w800,
                color: color,
              ),
        ),
        const SizedBox(height: 2),
        Text(
          label,
          style: Theme.of(context).textTheme.labelSmall?.copyWith(
                color: Theme.of(context).colorScheme.onSurfaceVariant,
              ),
        ),
      ],
    );
  }
}

class _QuickActionCard extends StatelessWidget {
  const _QuickActionCard({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.color,
    required this.onTap,
  });

  final IconData icon;
  final String title;
  final String subtitle;
  final Color color;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(12),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 14),
          child: Column(
            children: [
              Icon(icon, color: color, size: 28),
              const SizedBox(height: 8),
              Text(
                title,
                style: Theme.of(context).textTheme.labelLarge?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
              ),
              const SizedBox(height: 2),
              Text(
                subtitle,
                textAlign: TextAlign.center,
                style: Theme.of(context).textTheme.labelSmall?.copyWith(
                      color: Theme.of(context).colorScheme.onSurfaceVariant,
                    ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
