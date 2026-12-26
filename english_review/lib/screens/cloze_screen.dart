import 'dart:math';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/sentence.dart';
import '../models/word.dart';
import '../services/word_lookup_service.dart';
import '../state/app_state.dart';
import '../widgets/interactive_sentence.dart';

/// Sentence cloze test: blanks out ONE unit MAIN word (never a derivative)
/// inside each sentence and lets the user pick from 4 main-word candidates.
class ClozeScreen extends StatefulWidget {
  const ClozeScreen({
    super.key,
    required this.title,
    this.unitList,
    this.unitDay,
  });

  final String title;
  final int? unitList;
  final int? unitDay;

  @override
  State<ClozeScreen> createState() => _ClozeScreenState();
}

class _ClozeItem {
  _ClozeItem({
    required this.sentence,
    required this.match,
    required this.options,
  });

  final SentenceItem sentence;
  final ClozeMatch match;
  final List<WordItem> options;
}

class _ClozeScreenState extends State<ClozeScreen> {
  final Random _rng = Random();
  List<_ClozeItem> _items = [];
  int _index = 0;
  bool _answered = false;
  int? _selectedWordId;
  bool _showZhHint = false;
  int _correctTotal = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) _buildQuestions();
    });
  }

  void _buildQuestions() {
    final state = context.read<AppState>();
    final List<SentenceItem> candidateSentences;
    if (widget.unitList != null && widget.unitDay != null) {
      candidateSentences =
          state.sentencesInUnit(widget.unitList!, widget.unitDay!);
    } else {
      final shuffled = List<SentenceItem>.from(state.sentences)..shuffle(_rng);
      candidateSentences = shuffled.take(30).toList();
    }

    final built = <_ClozeItem>[];
    for (final s in candidateSentences) {
      final unitWords = state.wordsInUnit(s.list, s.day);
      final match = state.lookupService.findClozeTarget(s, unitWords);
      if (match == null) continue;

      final distractors = unitWords
          .where((w) => w.id != match.word.id)
          .toList()
        ..shuffle(_rng);
      if (distractors.length < 3) {
        final extra = state.words
            .where((w) =>
                w.id != match.word.id &&
                !distractors.any((d) => d.id == w.id))
            .take(10)
            .toList()
          ..shuffle(_rng);
        distractors.addAll(extra);
      }

      final options = [match.word, ...distractors.take(3)]..shuffle(_rng);
      built.add(_ClozeItem(sentence: s, match: match, options: options));
      if (widget.unitList == null && built.length >= 10) break;
    }

    setState(() {
      _items = built;
      _index = 0;
      _answered = false;
      _selectedWordId = null;
      _correctTotal = 0;
    });
  }

  Future<void> _pickOption(WordItem opt) async {
    if (_answered) return;
    final state = context.read<AppState>();
    final item = _items[_index];
    final ok = opt.id == item.match.word.id;
    await state.recordQuizResult(item.match.word.id, ok);
    state.tts.speak(item.sentence.en);
    setState(() {
      _answered = true;
      _selectedWordId = opt.id;
      if (ok) _correctTotal++;
    });
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    final state = context.watch<AppState>();

    if (_items.isEmpty) {
      return Scaffold(
        appBar: AppBar(title: Text(widget.title)),
        body: const Center(child: Text('本单元暂无可生成挖空题的例句')),
      );
    }

    if (_index >= _items.length) {
      return Scaffold(
        appBar: AppBar(title: Text(widget.title)),
        body: Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(Icons.emoji_events_rounded,
                    size: 68, color: cs.primary),
                const SizedBox(height: 14),
                Text(
                  '例句挖空完成！',
                  style: theme.textTheme.headlineSmall
                      ?.copyWith(fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 8),
                Text('正确率：$_correctTotal / ${_items.length}'),
                const SizedBox(height: 24),
                Wrap(
                  spacing: 12,
                  children: [
                    OutlinedButton(
                      onPressed: _buildQuestions,
                      child: const Text('再来一轮'),
                    ),
                    FilledButton(
                      onPressed: () => Navigator.of(context).pop(),
                      child: const Text('返回'),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      );
    }

    final item = _items[_index];
    final en = item.sentence.en;
    final before = en.substring(0, item.match.start);
    final after = en.substring(item.match.end);
    final inflectedCue =
        item.match.surface.toLowerCase() != item.match.word.word.toLowerCase();

    return Scaffold(
      appBar: AppBar(
        title: Text(widget.title),
        actions: [
          Center(
            child: Padding(
              padding: const EdgeInsets.only(right: 16),
              child: Text('${_index + 1} / ${_items.length}'),
            ),
          ),
        ],
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(3),
          child: LinearProgressIndicator(
            value: (_index + 1) / _items.length,
          ),
        ),
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Card(
              child: Padding(
                padding: const EdgeInsets.all(18),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Chip(
                          visualDensity: VisualDensity.compact,
                          label: Text(item.sentence.unitLabel),
                        ),
                        const Spacer(),
                        if (!_answered)
                          TextButton.icon(
                            onPressed: () =>
                                setState(() => _showZhHint = !_showZhHint),
                            icon: Icon(
                              _showZhHint
                                  ? Icons.visibility_off_outlined
                                  : Icons.translate_rounded,
                              size: 18,
                            ),
                            label: Text(_showZhHint ? '隐藏译文' : '中文提示'),
                          )
                        else
                          IconButton(
                            tooltip: '朗读整句',
                            onPressed: () => state.tts.speak(en),
                            icon: const Icon(Icons.volume_up_rounded),
                          ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    if (!_answered)
                      Text.rich(
                        TextSpan(
                          style: theme.textTheme.bodyLarge
                              ?.copyWith(height: 1.6, fontSize: 17),
                          children: [
                            TextSpan(text: before),
                            TextSpan(
                              text: ' ______ ',
                              style: TextStyle(
                                color: cs.primary,
                                fontWeight: FontWeight.w800,
                                backgroundColor: cs.primaryContainer
                                    .withValues(alpha: 0.45),
                              ),
                            ),
                            TextSpan(text: after),
                          ],
                        ),
                      )
                    else
                      InteractiveSentenceText(
                        text: en,
                        unitList: item.sentence.list,
                        unitDay: item.sentence.day,
                      ),
                    if (_showZhHint || _answered) ...[
                      const SizedBox(height: 10),
                      Text(
                        item.sentence.zh,
                        style: theme.textTheme.bodyMedium?.copyWith(
                          color: cs.onSurfaceVariant,
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),
            for (final opt in item.options)
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: _buildChoice(context, opt, item),
              ),
            if (_answered) ...[
              const SizedBox(height: 6),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: cs.surfaceContainerHighest.withValues(alpha: 0.5),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Text(
                  '${inflectedCue ? "句中形式：${item.match.surface}（原形：${item.match.word.word}）" : item.match.word.word} · ${item.match.word.pos} ${item.match.word.meaning}\n点击上方句子中的任意单词即可听读音并查看释义。',
                  style: theme.textTheme.bodySmall,
                ),
              ),
              const SizedBox(height: 14),
              FilledButton.icon(
                onPressed: () {
                  setState(() {
                    _index++;
                    _answered = false;
                    _selectedWordId = null;
                  });
                },
                icon: const Icon(Icons.arrow_forward_rounded),
                label: Text(
                  _index + 1 < _items.length ? '下一句' : '查看成绩',
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }

  Widget _buildChoice(BuildContext context, WordItem opt, _ClozeItem item) {
    final cs = Theme.of(context).colorScheme;
    final target = item.match.word;
    Color? bg;
    Color? border;
    if (_answered) {
      if (opt.id == target.id) {
        bg = Colors.green.withValues(alpha: 0.14);
        border = Colors.green.shade600;
      } else if (opt.id == _selectedWordId) {
        bg = Colors.red.withValues(alpha: 0.14);
        border = Colors.red.shade600;
      }
    }
    return Material(
      color: bg ?? cs.surfaceContainerLow,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(
          color: border ?? cs.outlineVariant,
          width: border != null ? 1.5 : 0.8,
        ),
      ),
      child: InkWell(
        borderRadius: BorderRadius.circular(12),
        onTap: _answered ? null : () => _pickOption(opt),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
          child: Row(
            children: [
              Expanded(
                child: Text(
                  opt.word,
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(
                        fontWeight: FontWeight.w600,
                      ),
                ),
              ),
              if (_answered)
                Flexible(
                  child: Text(
                    opt.meaning,
                    overflow: TextOverflow.ellipsis,
                    style: Theme.of(context).textTheme.bodySmall?.copyWith(
                          color: cs.onSurfaceVariant,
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
