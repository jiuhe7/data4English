import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../state/app_state.dart';
import '../widgets/word_card_tile.dart';
import 'unit_detail_screen.dart';
import 'wordbook_screen.dart';

/// Vocabulary browser tab: search across main words/derivatives/Chinese meanings,
/// access favorite/mistake books, and browse units by List 1..6.
class VocabScreen extends StatefulWidget {
  const VocabScreen({super.key});

  @override
  State<VocabScreen> createState() => _VocabScreenState();
}

class _VocabScreenState extends State<VocabScreen> {
  final TextEditingController _searchCtrl = TextEditingController();
  String _query = '';
  int _selectedList = 1;

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    final state = context.watch<AppState>();
    final trimmed = _query.trim().toLowerCase();

    final searchHits = trimmed.isEmpty
        ? const []
        : state.words.where((w) {
            if (w.word.toLowerCase().contains(trimmed) ||
                w.meaning.toLowerCase().contains(trimmed)) {
              return true;
            }
            return w.derivatives.any((d) =>
                d.word.toLowerCase().contains(trimmed) ||
                d.meaning.toLowerCase().contains(trimmed));
          }).toList();

    final listUnits =
        state.units.where((u) => u.list == _selectedList).toList();

    return Scaffold(
      appBar: AppBar(title: const Text('词库')),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 6, 12, 6),
            child: TextField(
              controller: _searchCtrl,
              onChanged: (v) => setState(() => _query = v),
              decoration: InputDecoration(
                hintText: '搜索主词、派生词或中文释义...',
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
          if (trimmed.isNotEmpty)
            Expanded(
              child: searchHits.isEmpty
                  ? const Center(child: Text('没有找到匹配的单词'))
                  : ListView.builder(
                      padding: const EdgeInsets.only(bottom: 24),
                      itemCount: searchHits.length,
                      itemBuilder: (_, i) => WordCardTile(
                        word: searchHits[i],
                        showUnitBadge: true,
                      ),
                    ),
            )
          else ...[
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 2),
              child: Row(
                children: [
                  Expanded(
                    child: ActionChip(
                      avatar: Icon(Icons.star_rounded,
                          size: 18, color: Colors.amber.shade700),
                      label: Text('生词本 (${state.favoriteWords.length})'),
                      onPressed: () => Navigator.of(context).push(
                        MaterialPageRoute<void>(
                          builder: (_) => const WordbookScreen(initialTab: 0),
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: ActionChip(
                      avatar: Icon(Icons.error_outline_rounded,
                          size: 18, color: Colors.red.shade600),
                      label: Text('错题本 (${state.mistakeWords.length})'),
                      onPressed: () => Navigator.of(context).push(
                        MaterialPageRoute<void>(
                          builder: (_) => const WordbookScreen(initialTab: 1),
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
            SizedBox(
              height: 46,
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
                    onSelected: (_) => setState(() => _selectedList = listNo),
                  );
                },
              ),
            ),
            Expanded(
              child: ListView.builder(
                padding: const EdgeInsets.fromLTRB(12, 4, 12, 24),
                itemCount: listUnits.length,
                itemBuilder: (_, i) {
                  final u = listUnits[i];
                  final prog = state.unitProgress(u);
                  final ratio =
                      prog.total == 0 ? 0.0 : prog.learned / prog.total;
                  return Card(
                    margin: const EdgeInsets.only(bottom: 8),
                    child: ListTile(
                      onTap: () => Navigator.of(context).push(
                        MaterialPageRoute<void>(
                          builder: (_) => UnitDetailScreen(unit: u),
                        ),
                      ),
                      leading: CircleAvatar(
                        backgroundColor: cs.primaryContainer,
                        child: Text(
                          'D${u.day}',
                          style: theme.textTheme.labelMedium?.copyWith(
                            color: cs.onPrimaryContainer,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                      title: Text(
                        u.label,
                        style: const TextStyle(fontWeight: FontWeight.w700),
                      ),
                      subtitle: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const SizedBox(height: 2),
                          Text(
                            '${u.wordIds.length} 词 · ${u.sentenceIds.length} 句 · 已学 ${prog.learned}/${prog.total} (掌握 ${prog.mastered})',
                            style: theme.textTheme.bodySmall,
                          ),
                          const SizedBox(height: 6),
                          ClipRRect(
                            borderRadius: BorderRadius.circular(4),
                            child: LinearProgressIndicator(
                              value: ratio,
                              minHeight: 5,
                            ),
                          ),
                        ],
                      ),
                      trailing: const Icon(Icons.chevron_right_rounded),
                    ),
                  );
                },
              ),
            ),
          ],
        ],
      ),
    );
  }
}
