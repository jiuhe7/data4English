import 'dart:math';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/word.dart';
import '../state/app_state.dart';

enum QuizMode {
  enToZh,
  zhToEn,
  spelling,
}

enum QuizScope {
  learned,
  favorites,
  mistakes,
  random20,
}

/// Vocabulary quiz screen. Strictly quizzes MAIN words only (never derivatives),
/// while still displaying associated derivatives after answering for passive reinforcement.
class QuizScreen extends StatefulWidget {
  const QuizScreen({
    super.key,
    this.title = '单词测验',
    this.fixedWords,
    this.initialMode = QuizMode.enToZh,
  });

  final String title;
  final List<WordItem>? fixedWords;
  final QuizMode initialMode;

  @override
  State<QuizScreen> createState() => _QuizScreenState();
}

class _QuizQuestion {
  _QuizQuestion({
    required this.target,
    required this.options,
  });

  final WordItem target;
  final List<WordItem> options;
}

class _QuizScreenState extends State<QuizScreen> {
  final Random _rng = Random();
  final TextEditingController _spellController = TextEditingController();

  late QuizMode _mode;
  QuizScope _scope = QuizScope.random20;
  bool _started = false;
  List<_QuizQuestion> _questions = [];
  int _index = 0;
  bool _answered = false;
  bool _isCorrect = false;
  int? _selectedOptionId;
  bool _showSpellingHint = false;
  final List<WordItem> _wrongWords = [];
  int _correctTotal = 0;

  @override
  void initState() {
    super.initState();
    _mode = widget.initialMode;
    if (widget.fixedWords != null) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _startWithWords(widget.fixedWords!);
      });
    }
  }

  @override
  void dispose() {
    _spellController.dispose();
    super.dispose();
  }

  List<WordItem> _resolveScopeWords(AppState state) {
    switch (_scope) {
      case QuizScope.learned:
        final learned = state.words
            .where((w) => state.progressOf(w.id).isLearned)
            .toList()
          ..shuffle(_rng);
        return learned.take(20).toList();
      case QuizScope.favorites:
        final favs = List<WordItem>.from(state.favoriteWords)..shuffle(_rng);
        return favs.take(20).toList();
      case QuizScope.mistakes:
        final mis = List<WordItem>.from(state.mistakeWords)..shuffle(_rng);
        return mis.take(20).toList();
      case QuizScope.random20:
        final all = List<WordItem>.from(state.words)..shuffle(_rng);
        return all.take(20).toList();
    }
  }

  void _startWithWords(List<WordItem> source) {
    final state = context.read<AppState>();
    final pool = List<WordItem>.from(source)..shuffle(_rng);
    final selected = pool.take(20).toList();
    final allMainWords = state.words;

    final questions = <_QuizQuestion>[];
    for (final target in selected) {
      final samePos = allMainWords
          .where((w) =>
              w.id != target.id &&
              w.word.toLowerCase() != target.word.toLowerCase() &&
              w.pos == target.pos)
          .toList();
      final otherPool = allMainWords
          .where((w) =>
              w.id != target.id &&
              w.word.toLowerCase() != target.word.toLowerCase())
          .toList();
      final distractors = <WordItem>[];
      final seenMeanings = <String>{target.meaning};
      for (final candidatePool in [samePos..shuffle(_rng), otherPool..shuffle(_rng)]) {
        for (final cand in candidatePool) {
          if (distractors.length >= 3) break;
          if (!seenMeanings.contains(cand.meaning) &&
              !distractors.any((d) => d.id == cand.id)) {
            distractors.add(cand);
            seenMeanings.add(cand.meaning);
          }
        }
      }
      final options = [target, ...distractors]..shuffle(_rng);
      questions.add(_QuizQuestion(target: target, options: options));
    }

    setState(() {
      _questions = questions;
      _index = 0;
      _answered = false;
      _isCorrect = false;
      _selectedOptionId = null;
      _showSpellingHint = false;
      _spellController.clear();
      _wrongWords.clear();
      _correctTotal = 0;
      _started = true;
    });

    if (questions.isNotEmpty && _mode == QuizMode.enToZh) {
      state.tts.speak(questions.first.target.word);
    }
  }

  Future<void> _submitChoice(WordItem option) async {
    if (_answered) return;
    final state = context.read<AppState>();
    final target = _questions[_index].target;
    final ok = option.id == target.id;
    await state.recordQuizResult(target.id, ok);
    state.tts.speak(target.word);
    setState(() {
      _answered = true;
      _isCorrect = ok;
      _selectedOptionId = option.id;
      if (ok) {
        _correctTotal++;
      } else {
        _wrongWords.add(target);
      }
    });
  }

  Future<void> _submitSpelling() async {
    if (_answered) return;
    final input = _spellController.text.trim().toLowerCase();
    if (input.isEmpty) return;
    final state = context.read<AppState>();
    final target = _questions[_index].target;
    final ok = input == target.word.toLowerCase();
    await state.recordQuizResult(target.id, ok);
    state.tts.speak(target.word);
    setState(() {
      _answered = true;
      _isCorrect = ok;
      if (ok) {
        _correctTotal++;
      } else {
        _wrongWords.add(target);
      }
    });
  }

  void _nextQuestion() {
    final state = context.read<AppState>();
    setState(() {
      _index++;
      _answered = false;
      _isCorrect = false;
      _selectedOptionId = null;
      _showSpellingHint = false;
      _spellController.clear();
    });
    if (_index < _questions.length && _mode == QuizMode.enToZh) {
      state.tts.speak(_questions[_index].target.word);
    }
  }

  String _spellingMask(String word) {
    if (word.isEmpty) return '';
    return List.generate(word.length, (i) {
      if (i == 0 && _showSpellingHint) return word[0];
      if (word[i] == '-' || word[i] == ' ') return word[i];
      return '_';
    }).join(' ');
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    final state = context.watch<AppState>();

    if (!_started) {
      return Scaffold(
        appBar: AppBar(title: Text(widget.title)),
        body: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Text(
              '测验题型（仅考查主词）',
              style: theme.textTheme.titleMedium
                  ?.copyWith(fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 10),
            SegmentedButton<QuizMode>(
              segments: const [
                ButtonSegment(value: QuizMode.enToZh, label: Text('英选中')),
                ButtonSegment(value: QuizMode.zhToEn, label: Text('中选英')),
                ButtonSegment(value: QuizMode.spelling, label: Text('拼写')),
              ],
              selected: {_mode},
              onSelectionChanged: (s) => setState(() => _mode = s.first),
            ),
            if (widget.fixedWords == null) ...[
              const SizedBox(height: 22),
              Text(
                '抽题范围',
                style: theme.textTheme.titleMedium
                    ?.copyWith(fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  ChoiceChip(
                    label: const Text('随机 20 词'),
                    selected: _scope == QuizScope.random20,
                    onSelected: (_) =>
                        setState(() => _scope = QuizScope.random20),
                  ),
                  ChoiceChip(
                    label: Text('已学单词 (${state.learnedCount})'),
                    selected: _scope == QuizScope.learned,
                    onSelected: (_) =>
                        setState(() => _scope = QuizScope.learned),
                  ),
                  ChoiceChip(
                    label: Text('生词本 (${state.favoriteWords.length})'),
                    selected: _scope == QuizScope.favorites,
                    onSelected: (_) =>
                        setState(() => _scope = QuizScope.favorites),
                  ),
                  ChoiceChip(
                    label: Text('错题本 (${state.mistakeWords.length})'),
                    selected: _scope == QuizScope.mistakes,
                    onSelected: (_) =>
                        setState(() => _scope = QuizScope.mistakes),
                  ),
                ],
              ),
            ],
            const SizedBox(height: 28),
            FilledButton.icon(
              onPressed: () {
                final words = widget.fixedWords ?? _resolveScopeWords(state);
                if (words.isEmpty) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(content: Text('当前范围内暂无可测验的单词')),
                  );
                  return;
                }
                _startWithWords(words);
              },
              icon: const Icon(Icons.play_arrow_rounded),
              label: const Text('开始测验'),
            ),
          ],
        ),
      );
    }

    if (_questions.isEmpty) {
      return Scaffold(
        appBar: AppBar(title: Text(widget.title)),
        body: const Center(child: Text('暂无可测验的单词')),
      );
    }

    if (_index >= _questions.length) {
      final total = _questions.length;
      final pct = total == 0 ? 0 : (_correctTotal * 100 / total).round();
      return Scaffold(
        appBar: AppBar(title: Text(widget.title)),
        body: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            Card(
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Column(
                  children: [
                    Text(
                      '$pct%',
                      style: theme.textTheme.displayMedium?.copyWith(
                        fontWeight: FontWeight.w800,
                        color: cs.primary,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text('答对 $_correctTotal / $total 题'),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                if (_wrongWords.isNotEmpty)
                  Expanded(
                    child: FilledButton.icon(
                      onPressed: () =>
                          _startWithWords(List<WordItem>.from(_wrongWords)),
                      icon: const Icon(Icons.refresh_rounded),
                      label: Text('重测错题 (${_wrongWords.length})'),
                    ),
                  ),
                if (_wrongWords.isNotEmpty) const SizedBox(width: 10),
                Expanded(
                  child: OutlinedButton(
                    onPressed: () => Navigator.of(context).pop(),
                    child: const Text('完成返回'),
                  ),
                ),
              ],
            ),
            if (_wrongWords.isNotEmpty) ...[
              const SizedBox(height: 20),
              Text(
                '错题回顾',
                style: theme.textTheme.titleMedium
                    ?.copyWith(fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 8),
              for (final w in _wrongWords)
                Card(
                  child: ListTile(
                    title: Text('${w.word}  ${w.pos}',
                        style: const TextStyle(fontWeight: FontWeight.w700)),
                    subtitle: Text(w.meaning),
                    trailing: IconButton(
                      icon: const Icon(Icons.volume_up_outlined),
                      onPressed: () => state.tts.speak(w.word),
                    ),
                  ),
                ),
            ],
          ],
        ),
      );
    }

    final q = _questions[_index];
    final target = q.target;

    return Scaffold(
      appBar: AppBar(
        title: Text(widget.title),
        actions: [
          if (widget.fixedWords != null)
            PopupMenuButton<QuizMode>(
              tooltip: '切换题型',
              initialValue: _mode,
              onSelected: (m) {
                setState(() => _mode = m);
                _startWithWords(widget.fixedWords!);
              },
              itemBuilder: (_) => const [
                PopupMenuItem(value: QuizMode.enToZh, child: Text('英选中')),
                PopupMenuItem(value: QuizMode.zhToEn, child: Text('中选英')),
                PopupMenuItem(value: QuizMode.spelling, child: Text('拼写测验')),
              ],
            ),
          Center(
            child: Padding(
              padding: const EdgeInsets.only(right: 16),
              child: Text('${_index + 1} / ${_questions.length}'),
            ),
          ),
        ],
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(3),
          child: LinearProgressIndicator(
            value: (_index + 1) / _questions.length,
          ),
        ),
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Card(
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Chip(
                          visualDensity: VisualDensity.compact,
                          label: Text(target.unitLabel),
                        ),
                        if (target.pos.isNotEmpty) ...[
                          const SizedBox(width: 8),
                          Chip(
                            visualDensity: VisualDensity.compact,
                            backgroundColor: cs.primaryContainer,
                            label: Text(target.pos),
                          ),
                        ],
                        const Spacer(),
                        if (_mode == QuizMode.enToZh || _answered)
                          IconButton.filledTonal(
                            onPressed: () => state.tts.speak(target.word),
                            icon: const Icon(Icons.volume_up_rounded),
                          ),
                      ],
                    ),
                    const SizedBox(height: 14),
                    Center(
                      child: Text(
                        _mode == QuizMode.enToZh ? target.word : target.meaning,
                        textAlign: TextAlign.center,
                        style: _mode == QuizMode.enToZh
                            ? theme.textTheme.headlineMedium
                                ?.copyWith(fontWeight: FontWeight.w800)
                            : theme.textTheme.titleLarge
                                ?.copyWith(fontWeight: FontWeight.w700),
                      ),
                    ),
                    const SizedBox(height: 8),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),
            if (_mode != QuizMode.spelling) ...[
              for (final opt in q.options)
                Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: _buildOptionTile(context, opt, target),
                ),
            ] else ...[
              Center(
                child: Text(
                  _spellingMask(target.word),
                  style: theme.textTheme.titleLarge?.copyWith(
                    letterSpacing: 1.5,
                    color: cs.onSurfaceVariant,
                  ),
                ),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _spellController,
                enabled: !_answered,
                autofocus: true,
                autocorrect: false,
                textInputAction: TextInputAction.done,
                onSubmitted: (_) => _submitSpelling(),
                decoration: InputDecoration(
                  labelText: '输入英文拼写',
                  border: const OutlineInputBorder(),
                  suffixIcon: !_answered && !_showSpellingHint
                      ? TextButton(
                          onPressed: () =>
                              setState(() => _showSpellingHint = true),
                          child: const Text('首字母'),
                        )
                      : null,
                ),
              ),
              const SizedBox(height: 12),
              if (!_answered)
                FilledButton(
                  onPressed: _submitSpelling,
                  child: const Text('提交拼写'),
                ),
            ],
            if (_answered) ...[
              const SizedBox(height: 10),
              Container(
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: (_isCorrect ? Colors.green : Colors.red)
                      .withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Icon(
                          _isCorrect
                              ? Icons.check_circle_rounded
                              : Icons.cancel_rounded,
                          color: _isCorrect
                              ? Colors.green.shade700
                              : Colors.red.shade700,
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            _isCorrect
                                ? '回答正确！${target.word} — ${target.meaning}'
                                : '正确答案：${target.word} (${target.pos}) ${target.meaning}',
                            style: const TextStyle(fontWeight: FontWeight.w700),
                          ),
                        ),
                      ],
                    ),
                    if (target.derivatives.isNotEmpty) ...[
                      const SizedBox(height: 10),
                      Text(
                        '关联派生词（点击发音）',
                        style: theme.textTheme.labelMedium?.copyWith(
                          color: cs.onSurfaceVariant,
                        ),
                      ),
                      const SizedBox(height: 6),
                      Wrap(
                        spacing: 6,
                        runSpacing: 6,
                        children: [
                          for (final d in target.derivatives)
                            ActionChip(
                              visualDensity: VisualDensity.compact,
                              avatar: const Icon(Icons.volume_up_outlined,
                                  size: 14),
                              label: Text('${d.word} (${d.pos}) ${d.meaning}'),
                              onPressed: () => state.tts.speak(d.word),
                            ),
                        ],
                      ),
                    ],
                  ],
                ),
              ),
              const SizedBox(height: 14),
              FilledButton.icon(
                onPressed: _nextQuestion,
                icon: const Icon(Icons.arrow_forward_rounded),
                label: Text(
                  _index + 1 < _questions.length ? '下一题' : '查看成绩',
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }

  Widget _buildOptionTile(
    BuildContext context,
    WordItem opt,
    WordItem target,
  ) {
    final cs = Theme.of(context).colorScheme;
    final label = _mode == QuizMode.enToZh ? opt.meaning : opt.word;
    Color? bg;
    Color? border;
    if (_answered) {
      if (opt.id == target.id) {
        bg = Colors.green.withValues(alpha: 0.14);
        border = Colors.green.shade600;
      } else if (opt.id == _selectedOptionId) {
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
        onTap: _answered ? null : () => _submitChoice(opt),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
          child: Text(
            label,
            style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                  fontWeight: FontWeight.w500,
                ),
          ),
        ),
      ),
    );
  }
}
