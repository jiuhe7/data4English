import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/word.dart';
import '../state/app_state.dart';
import '../widgets/word_card_tile.dart';
import 'flashcard_screen.dart';
import 'quiz_screen.dart';

/// Displays user's favorite wordbook (生词本) and mistake book (错题本).
class WordbookScreen extends StatelessWidget {
  const WordbookScreen({
    super.key,
    this.initialTab = 0,
  });

  final int initialTab;

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final favs = state.favoriteWords;
    final mistakes = state.mistakeWords;

    return DefaultTabController(
      length: 2,
      initialIndex: initialTab,
      child: Scaffold(
        appBar: AppBar(
          title: const Text('生词本与错题本'),
          bottom: TabBar(
            tabs: [
              Tab(text: '生词本 (${favs.length})'),
              Tab(text: '错题本 (${mistakes.length})'),
            ],
          ),
        ),
        body: TabBarView(
          children: [
            _WordbookTab(
              title: '生词本',
              words: favs,
              emptyText: '还没有收藏生词，点击单词右上角星标即可加入。',
              showWrongCount: false,
            ),
            _WordbookTab(
              title: '错题本',
              words: mistakes,
              emptyText: '还没有错题记录，在闪卡或测验中答错的词会自动收录于此。',
              showWrongCount: true,
            ),
          ],
        ),
      ),
    );
  }
}

class _WordbookTab extends StatelessWidget {
  const _WordbookTab({
    required this.title,
    required this.words,
    required this.emptyText,
    required this.showWrongCount,
  });

  final String title;
  final List<WordItem> words;
  final String emptyText;
  final bool showWrongCount;

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    if (words.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Text(
            emptyText,
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                  color: Theme.of(context).colorScheme.onSurfaceVariant,
                ),
          ),
        ),
      );
    }

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 10, 12, 4),
          child: Row(
            children: [
              Expanded(
                child: FilledButton.tonalIcon(
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => FlashcardScreen(
                          title: '$title闪卡复习',
                          initialWords: words,
                        ),
                      ),
                    );
                  },
                  icon: const Icon(Icons.style_outlined),
                  label: const Text('闪卡复习'),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: FilledButton.icon(
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => QuizScreen(
                          title: '$title测验',
                          fixedWords: words,
                        ),
                      ),
                    );
                  },
                  icon: const Icon(Icons.quiz_outlined),
                  label: const Text('测验'),
                ),
              ),
            ],
          ),
        ),
        Expanded(
          child: ListView.builder(
            padding: const EdgeInsets.only(bottom: 20),
            itemCount: words.length,
            itemBuilder: (_, i) {
              final w = words[i];
              if (!showWrongCount) {
                return WordCardTile(word: w, showUnitBadge: true);
              }
              final wrong = state.progressOf(w.id).wrongCount;
              return Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  WordCardTile(word: w, showUnitBadge: true),
                  Padding(
                    padding: const EdgeInsets.only(left: 18, bottom: 2),
                    child: Text(
                      '累计答错 $wrong 次',
                      style: Theme.of(context).textTheme.labelSmall?.copyWith(
                            color: Colors.red.shade600,
                          ),
                    ),
                  ),
                ],
              );
            },
          ),
        ),
      ],
    );
  }
}
