import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/sentence.dart';
import '../state/app_state.dart';
import '../widgets/interactive_sentence.dart';
import 'cloze_screen.dart';

/// Dedicated Sentence Reading workspace: filter by List & Day or search across
/// all 1,037 sentences; tap any word for instant TTS + meaning; sequential audio play.
class SentencesScreen extends StatefulWidget {
  const SentencesScreen({super.key});

  @override
  State<SentencesScreen> createState() => _SentencesScreenState();
}

class _SentencesScreenState extends State<SentencesScreen> {
  final TextEditingController _searchCtrl = TextEditingController();
  int _selectedList = 1;
  int _selectedDay = 1;
  String _query = '';
  bool _showZh = true;
  bool _highlightWords = true;
  int? _playingIndex;
  late final AppState _appState;

  @override
  void initState() {
    super.initState();
    _appState = context.read<AppState>();
  }

  @override
  void dispose() {
    _appState.tts.stop();
    _searchCtrl.dispose();
    super.dispose();
  }

  Future<void> _toggleSequential(
      AppState state, List<SentenceItem> items) async {
    if (_playingIndex != null) {
      await state.tts.stop();
      if (mounted) setState(() => _playingIndex = null);
      return;
    }
    if (items.isEmpty) return;
    await state.tts.speakSequence(
      items.map((s) => s.en).toList(),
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

    final daysInList = state.units
        .where((u) => u.list == _selectedList)
        .map((u) => u.day)
        .toList();
    if (daysInList.isNotEmpty && !daysInList.contains(_selectedDay)) {
      _selectedDay = daysInList.first;
    }

    final trimmed = _query.trim().toLowerCase();
    final List<SentenceItem> visibleSentences;
    if (trimmed.isNotEmpty) {
      visibleSentences = state.sentences
          .where((s) =>
              s.en.toLowerCase().contains(trimmed) ||
              s.zh.toLowerCase().contains(trimmed))
          .toList();
    } else {
      visibleSentences = state.sentencesInUnit(_selectedList, _selectedDay);
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text('例句阅读'),
        actions: [
          if (trimmed.isEmpty)
            TextButton.icon(
              onPressed: () {
                Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => ClozeScreen(
                      title: 'List $_selectedList · Day $_selectedDay 挖空',
                      unitList: _selectedList,
                      unitDay: _selectedDay,
                    ),
                  ),
                );
              },
              icon: const Icon(Icons.edit_note_rounded, size: 18),
              label: const Text('本单元挖空'),
            ),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 6, 12, 4),
            child: TextField(
              controller: _searchCtrl,
              onChanged: (v) => setState(() {
                _query = v;
                _playingIndex = null;
              }),
              decoration: InputDecoration(
                hintText: '搜索英文或中文例句...',
                prefixIcon: const Icon(Icons.search_rounded),
                suffixIcon: _query.isNotEmpty
                    ? IconButton(
                        onPressed: () {
                          _searchCtrl.clear();
                          setState(() => _query = '');
                        },
                        icon: const Icon(Icons.clear_rounded),
                      )
                    : null,
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(14),
                ),
                isDense: true,
              ),
            ),
          ),
          if (trimmed.isEmpty) ...[
            SizedBox(
              height: 44,
              child: ListView.separated(
                padding:
                    const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                scrollDirection: Axis.horizontal,
                itemCount: 6,
                separatorBuilder: (_, _) => const SizedBox(width: 8),
                itemBuilder: (_, idx) {
                  final listNo = idx + 1;
                  return ChoiceChip(
                    label: Text('List $listNo'),
                    selected: _selectedList == listNo,
                    onSelected: (_) {
                      state.tts.stop();
                      setState(() {
                        _selectedList = listNo;
                        _playingIndex = null;
                      });
                    },
                  );
                },
              ),
            ),
            SizedBox(
              height: 42,
              child: ListView.separated(
                padding:
                    const EdgeInsets.symmetric(horizontal: 12, vertical: 2),
                scrollDirection: Axis.horizontal,
                itemCount: daysInList.length,
                separatorBuilder: (_, _) => const SizedBox(width: 6),
                itemBuilder: (_, idx) {
                  final d = daysInList[idx];
                  return ChoiceChip(
                    visualDensity: VisualDensity.compact,
                    label: Text('Day $d'),
                    selected: _selectedDay == d,
                    onSelected: (_) {
                      state.tts.stop();
                      setState(() {
                        _selectedDay = d;
                        _playingIndex = null;
                      });
                    },
                  );
                },
              ),
            ),
          ],
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
            child: Row(
              children: [
                FilterChip(
                  visualDensity: VisualDensity.compact,
                  label: const Text('中文翻译'),
                  selected: _showZh,
                  onSelected: (v) => setState(() => _showZh = v),
                ),
                const SizedBox(width: 8),
                FilterChip(
                  visualDensity: VisualDensity.compact,
                  label: const Text('高亮单元词'),
                  selected: _highlightWords,
                  onSelected: (v) => setState(() => _highlightWords = v),
                ),
                const Spacer(),
                Text(
                  '${visibleSentences.length} 句',
                  style: theme.textTheme.labelMedium?.copyWith(
                    color: cs.onSurfaceVariant,
                  ),
                ),
                const SizedBox(width: 4),
                IconButton.filledTonal(
                  tooltip: _playingIndex != null ? '停止朗读' : '顺序朗读',
                  onPressed: () => _toggleSequential(state, visibleSentences),
                  icon: Icon(
                    _playingIndex != null
                        ? Icons.stop_rounded
                        : Icons.playlist_play_rounded,
                  ),
                ),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 2),
            child: Align(
              alignment: Alignment.centerLeft,
              child: Text(
                '提示：点击句中任意英文单词，即可发音并查看释义',
                style: theme.textTheme.labelSmall?.copyWith(
                  color: cs.onSurfaceVariant,
                ),
              ),
            ),
          ),
          Expanded(
            child: visibleSentences.isEmpty
                ? const Center(child: Text('暂无匹配的例句'))
                : ListView.builder(
                    padding: const EdgeInsets.fromLTRB(12, 4, 12, 24),
                    itemCount: visibleSentences.length,
                    itemBuilder: (_, i) {
                      final s = visibleSentences[i];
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
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  CircleAvatar(
                                    radius: 12,
                                    backgroundColor: cs.primaryContainer,
                                    child: Text(
                                      '${i + 1}',
                                      style:
                                          theme.textTheme.labelSmall?.copyWith(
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
                                    onPressed: () => state.tts.speak(s.en),
                                    icon:
                                        const Icon(Icons.volume_up_outlined),
                                  ),
                                ],
                              ),
                              if (trimmed.isNotEmpty)
                                Padding(
                                  padding:
                                      const EdgeInsets.only(left: 34, top: 4),
                                  child: Text(
                                    s.unitLabel,
                                    style:
                                        theme.textTheme.labelSmall?.copyWith(
                                      color: cs.primary,
                                    ),
                                  ),
                                ),
                              if (_showZh && s.zh.isNotEmpty) ...[
                                const SizedBox(height: 8),
                                Padding(
                                  padding: const EdgeInsets.only(left: 34),
                                  child: Text(
                                    s.zh,
                                    style: theme.textTheme.bodyMedium?.copyWith(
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
    );
  }
}
