import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/sentence.dart';
import '../models/word.dart';
import '../state/app_state.dart';
import '../widgets/interactive_sentence.dart';
import '../widgets/word_card_tile.dart';
import 'cloze_screen.dart';
import 'flashcard_screen.dart';
import 'quiz_screen.dart';

/// Shows one List · Day unit with 2 tabs: Words (main + derivatives) and Sentences
/// (clickable words, Chinese translations, sequential TTS), plus unit practice shortcuts.
class UnitDetailScreen extends StatefulWidget {
  const UnitDetailScreen({
    super.key,
    required this.unit,
  });

  final StudyUnit unit;

  @override
  State<UnitDetailScreen> createState() => _UnitDetailScreenState();
}

class _UnitDetailScreenState extends State<UnitDetailScreen> {
  bool _showZh = true;
  bool _highlightWords = true;
  int? _playingIndex;
  late final AppState _appState;

  @override
  void initState() {
    super.initState();
    _appState = context.read<AppState>();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) {
        _appState.setLastUnit(widget.unit.list, widget.unit.day);
      }
    });
  }

  @override
  void dispose() {
    _appState.tts.stop();
    super.dispose();
  }

  Future<void> _toggleSequentialPlay(
    AppState state,
    List<SentenceItem> sentences,
  ) async {
    if (_playingIndex != null) {
      await state.tts.stop();
      if (mounted) setState(() => _playingIndex = null);
      return;
    }
    if (sentences.isEmpty) return;
    await state.tts.speakSequence(
      sentences.map((s) => s.en).toList(),
      onIndex: (idx) {
        if (mounted) setState(() => _playingIndex = idx);
      },
      onDone: () {
        if (mounted) setState(() => _playingIndex = null);
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    final state = context.watch<AppState>();
    final words = state.wordsInUnit(widget.unit.list, widget.unit.day);
    final sentences = state.sentencesInUnit(widget.unit.list, widget.unit.day);

    return DefaultTabController(
      length: 2,
      child: Scaffold(
        appBar: AppBar(
          title: Text(widget.unit.label),
          bottom: TabBar(
            tabs: [
              Tab(text: '单词 (${words.length})'),
              Tab(text: '例句 (${sentences.length})'),
            ],
          ),
        ),
        body: Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(12, 10, 12, 6),
              child: Row(
                children: [
                  Expanded(
                    child: FilledButton.icon(
                      onPressed: words.isEmpty
                          ? null
                          : () {
                              Navigator.of(context).push(
                                MaterialPageRoute<void>(
                                  builder: (_) => FlashcardScreen(
                                    title: '${widget.unit.label} 闪卡',
                                    initialWords: words,
                                  ),
                                ),
                              );
                            },
                      icon: const Icon(Icons.style_outlined, size: 18),
                      label: const Text('闪卡'),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: FilledButton.tonalIcon(
                      onPressed: words.isEmpty
                          ? null
                          : () {
                              Navigator.of(context).push(
                                MaterialPageRoute<void>(
                                  builder: (_) => QuizScreen(
                                    title: '${widget.unit.label} 测验',
                                    fixedWords: words,
                                  ),
                                ),
                              );
                            },
                      icon: const Icon(Icons.quiz_outlined, size: 18),
                      label: const Text('测验'),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: FilledButton.tonalIcon(
                      onPressed: sentences.isEmpty
                          ? null
                          : () {
                              Navigator.of(context).push(
                                MaterialPageRoute<void>(
                                  builder: (_) => ClozeScreen(
                                    title: '${widget.unit.label} 挖空',
                                    unitList: widget.unit.list,
                                    unitDay: widget.unit.day,
                                  ),
                                ),
                              );
                            },
                      icon: const Icon(Icons.edit_note_rounded, size: 18),
                      label: const Text('挖空'),
                    ),
                  ),
                ],
              ),
            ),
            Expanded(
              child: TabBarView(
                children: [
                  ListView.builder(
                    padding: const EdgeInsets.only(bottom: 24),
                    itemCount: words.length,
                    itemBuilder: (_, i) => WordCardTile(word: words[i]),
                  ),
                  Column(
                    children: [
                      Padding(
                        padding: const EdgeInsets.symmetric(
                            horizontal: 12, vertical: 4),
                        child: Row(
                          children: [
                            FilterChip(
                              label: const Text('显示中文'),
                              selected: _showZh,
                              onSelected: (v) => setState(() => _showZh = v),
                            ),
                            const SizedBox(width: 8),
                            FilterChip(
                              label: const Text('高亮本单元词'),
                              selected: _highlightWords,
                              onSelected: (v) =>
                                  setState(() => _highlightWords = v),
                            ),
                            const Spacer(),
                            IconButton.filledTonal(
                              tooltip:
                                  _playingIndex != null ? '停止连读' : '顺序朗读全部',
                              onPressed: () =>
                                  _toggleSequentialPlay(state, sentences),
                              icon: Icon(
                                _playingIndex != null
                                    ? Icons.stop_rounded
                                    : Icons.playlist_play_rounded,
                              ),
                            ),
                          ],
                        ),
                      ),
                      Expanded(
                        child: ListView.builder(
                          padding: const EdgeInsets.fromLTRB(12, 4, 12, 24),
                          itemCount: sentences.length,
                          itemBuilder: (_, i) {
                            final s = sentences[i];
                            final active = _playingIndex == i;
                            return Card(
                              margin: const EdgeInsets.only(bottom: 10),
                              color: active
                                  ? cs.primaryContainer.withValues(alpha: 0.35)
                                  : null,
                              child: Padding(
                                padding: const EdgeInsets.all(14),
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Row(
                                      crossAxisAlignment:
                                          CrossAxisAlignment.start,
                                      children: [
                                        CircleAvatar(
                                          radius: 12,
                                          backgroundColor: cs.primaryContainer,
                                          child: Text(
                                            '${i + 1}',
                                            style: theme.textTheme.labelSmall
                                                ?.copyWith(
                                              color: cs.onPrimaryContainer,
                                              fontWeight: FontWeight.w700,
                                            ),
                                          ),
                                        ),
                                        const SizedBox(width: 10),
                                        Expanded(
                                          child: InteractiveSentenceText(
                                            text: s.en,
                                            unitList: s.list,
                                            unitDay: s.day,
                                            highlightUnitWords: _highlightWords,
                                          ),
                                        ),
                                        IconButton(
                                          visualDensity: VisualDensity.compact,
                                          tooltip: '朗读整句',
                                          onPressed: () =>
                                              state.tts.speak(s.en),
                                          icon: const Icon(
                                              Icons.volume_up_outlined),
                                        ),
                                      ],
                                    ),
                                    if (_showZh && s.zh.isNotEmpty) ...[
                                      const SizedBox(height: 8),
                                      Padding(
                                        padding:
                                            const EdgeInsets.only(left: 34),
                                        child: Text(
                                          s.zh,
                                          style: theme.textTheme.bodyMedium
                                              ?.copyWith(
                                            color: cs.onSurfaceVariant,
                                            height: 1.45,
                                          ),
                                        ),
                                      ),
                                    ],
                                  ],
                                ),
                              ),
                            );
                          },
                        ),
                      ),
                    ],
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
