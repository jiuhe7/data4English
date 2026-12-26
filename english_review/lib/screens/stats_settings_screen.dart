import 'dart:convert';
import 'dart:math';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../services/backup_codec.dart';
import '../state/app_state.dart';
import '../widgets/word_card_tile.dart';

/// Combined Statistics and Settings tab.
class StatsSettingsScreen extends StatelessWidget {
  const StatsSettingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    final state = context.watch<AppState>();
    final accPct = (state.overallAccuracy * 100).round();
    final hardest = state.hardestWords(10);

    return Scaffold(
      appBar: AppBar(title: const Text('统计与设置')),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 32),
        children: [
          Text(
            '学习概览',
            style: theme.textTheme.titleMedium
                ?.copyWith(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 10),
          GridView.count(
            crossAxisCount: 2,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            mainAxisSpacing: 8,
            crossAxisSpacing: 8,
            childAspectRatio: 2.1,
            children: [
              _StatTile(
                label: '已学主词',
                value: '${state.learnedCount} / ${state.words.length}',
                icon: Icons.school_outlined,
                color: cs.primary,
              ),
              _StatTile(
                label: '已掌握 (≥7天)',
                value: '${state.masteredCount}',
                icon: Icons.verified_outlined,
                color: Colors.green.shade700,
              ),
              _StatTile(
                label: '连续打卡',
                value: '${state.streakDays} 天',
                icon: Icons.local_fire_department_rounded,
                color: Colors.orange.shade700,
              ),
              _StatTile(
                label: '总正确率',
                value: '$accPct%',
                icon: Icons.analytics_outlined,
                color: cs.secondary,
              ),
            ],
          ),
          const SizedBox(height: 18),
          Text(
            '近 14 天学习记录',
            style: theme.textTheme.titleMedium
                ?.copyWith(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 8),
          _FourteenDayChart(state: state),
          const SizedBox(height: 18),
          Text(
            '各 List 掌握进度',
            style: theme.textTheme.titleMedium
                ?.copyWith(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 8),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                children: [
                  for (var listNo = 1; listNo <= 6; listNo++)
                    Padding(
                      padding: EdgeInsets.only(bottom: listNo == 6 ? 0 : 12),
                      child: _ListProgressRow(listNo: listNo),
                    ),
                ],
              ),
            ),
          ),
          if (hardest.isNotEmpty) ...[
            const SizedBox(height: 18),
            Text(
              '最易错单词 Top ${hardest.length}',
              style: theme.textTheme.titleMedium
                  ?.copyWith(fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 8),
            Card(
              child: Column(
                children: [
                  for (final w in hardest)
                    ListTile(
                      dense: true,
                      onTap: () => showWordDetailSheet(context, w),
                      title: Text('${w.word} (${w.pos})'),
                      subtitle: Text(w.meaning),
                      trailing: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Text(
                            '错 ${state.progressOf(w.id).wrongCount} 次',
                            style: TextStyle(color: Colors.red.shade600),
                          ),
                          IconButton(
                            icon: const Icon(Icons.volume_up_outlined, size: 20),
                            onPressed: () => state.tts.speak(w.word),
                          ),
                        ],
                      ),
                    ),
                ],
              ),
            ),
          ],
          const SizedBox(height: 24),
          Text(
            '学习与发音设置',
            style: theme.textTheme.titleMedium
                ?.copyWith(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 8),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('每日新词目标',
                      style: TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 8),
                  SizedBox(
                    width: double.infinity,
                    child: SegmentedButton<int>(
                      segments: const [
                        ButtonSegment(value: 10, label: Text('10')),
                        ButtonSegment(value: 20, label: Text('20')),
                        ButtonSegment(value: 30, label: Text('30')),
                        ButtonSegment(value: 50, label: Text('50')),
                      ],
                      selected: {state.settings.dailyNewLimit},
                      onSelectionChanged: (v) =>
                          state.updateSettings(dailyNewLimit: v.first),
                    ),
                  ),
                  const SizedBox(height: 12),
                  SwitchListTile(
                    contentPadding: EdgeInsets.zero,
                    title: const Text('闪卡自动朗读'),
                    subtitle: const Text('翻到下一张主词卡片时自动发音'),
                    value: state.settings.autoSpeakCard,
                    onChanged: (v) =>
                        state.updateSettings(autoSpeakCard: v),
                  ),
                  SwitchListTile(
                    contentPadding: EdgeInsets.zero,
                    title: const Text('在线真人/自然发音（推荐）'),
                    subtitle: const Text('优先使用词典真人及自然语音并自动离线缓存；关闭或断网时使用系统语音'),
                    value: state.settings.useOnlineVoice,
                    onChanged: (v) =>
                        state.updateSettings(useOnlineVoice: v),
                  ),
                  const Divider(),
                  Row(
                    children: [
                      const Text('朗读语速',
                          style: TextStyle(fontWeight: FontWeight.w600)),
                      const SizedBox(width: 8),
                      Text('${state.settings.ttsSpeed.toStringAsFixed(1)}x'),
                      const Spacer(),
                      TextButton.icon(
                        onPressed: () => state.tts.speak(
                            'The psychologist attempted to interpret the dream.'),
                        icon: const Icon(Icons.volume_up_outlined, size: 18),
                        label: const Text('试听'),
                      ),
                    ],
                  ),
                  Slider(
                    value: state.settings.ttsSpeed,
                    min: 0.6,
                    max: 1.4,
                    divisions: 8,
                    label: '${state.settings.ttsSpeed.toStringAsFixed(1)}x',
                    onChanged: (v) => state.updateSettings(ttsSpeed: v),
                  ),
                  const SizedBox(height: 6),
                  const Text('发音口音',
                      style: TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 8),
                  SizedBox(
                    width: double.infinity,
                    child: SegmentedButton<String>(
                      segments: const [
                        ButtonSegment(value: 'en-US', label: Text('美式 en-US')),
                        ButtonSegment(value: 'en-GB', label: Text('英式 en-GB')),
                      ],
                      selected: {state.settings.ttsLocale},
                      onSelectionChanged: (v) =>
                          state.updateSettings(ttsLocale: v.first),
                    ),
                  ),
                  const SizedBox(height: 14),
                  const Text('主题外观',
                      style: TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 8),
                  SizedBox(
                    width: double.infinity,
                    child: SegmentedButton<ThemeMode>(
                      segments: const [
                        ButtonSegment(
                            value: ThemeMode.system, label: Text('跟随系统')),
                        ButtonSegment(
                            value: ThemeMode.light, label: Text('浅色')),
                        ButtonSegment(
                            value: ThemeMode.dark, label: Text('深色')),
                      ],
                      selected: {state.settings.themeMode},
                      onSelectionChanged: (v) =>
                          state.updateSettings(themeMode: v.first),
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),
          Card(
            child: Column(
              children: [
                ListTile(
                  leading: const Icon(Icons.save_alt_outlined),
                  title: const Text('导出备份文件 (.json)'),
                  subtitle: const Text('保存到手机文件，容量无限制（推荐）'),
                  onTap: () => _exportToFile(context, state),
                ),
                const Divider(height: 1),
                ListTile(
                  leading: const Icon(Icons.content_copy_outlined),
                  title: const Text('复制精简备份到剪贴板'),
                  subtitle: const Text('压缩格式，适合微信/备忘录快速保存'),
                  onTap: () async {
                    final json = await state.exportBackupJson();
                    await Clipboard.setData(ClipboardData(text: json));
                    if (context.mounted) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        SnackBar(
                          content: Text('精简备份已复制（${json.length} 字符）'),
                        ),
                      );
                    }
                  },
                ),
                const Divider(height: 1),
                ListTile(
                  leading: const Icon(Icons.file_open_outlined),
                  title: const Text('从备份文件恢复 (.json)'),
                  subtitle: const Text('支持本版及第一版导出的 JSON 文件'),
                  onTap: () => _importFromFile(context, state),
                ),
                const Divider(height: 1),
                ListTile(
                  leading: const Icon(Icons.content_paste_go_outlined),
                  title: const Text('粘贴备份文本恢复'),
                  subtitle: const Text('支持直接读取剪贴板，自动兼容旧版及截断文本'),
                  onTap: () => _showImportDialog(context, state),
                ),
                const Divider(height: 1),
                ListTile(
                  leading: Icon(Icons.delete_forever_outlined,
                      color: Colors.red.shade600),
                  title: Text('重置学习记录',
                      style: TextStyle(color: Colors.red.shade600)),
                  onTap: () => _confirmReset(context, state),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Future<void> _exportToFile(BuildContext context, AppState state) async {
    try {
      final json = await state.exportBackupJson();
      final bytes = Uint8List.fromList(utf8.encode(json));
      final uri = await FilePicker.saveFile(
        dialogTitle: '保存英语复习备份',
        fileName: 'english_review_backup_${state.todayKey}.json',
        bytes: bytes,
        mimeType: 'application/json',
      );
      if (!context.mounted) return;
      if (kIsWeb || uri != null) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('备份文件已保存（共 ${state.progressMap.length} 条记录）'),
          ),
        );
      }
    } catch (e) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('导出备份失败: $e')),
        );
      }
    }
  }

  Future<void> _importFromFile(BuildContext context, AppState state) async {
    try {
      final picked = await FilePicker.pickFile(
        dialogTitle: '选择备份文件',
        type: FileType.any,
      );
      if (picked == null) return;
      final bytes = await picked.readAsBytes();
      final raw = utf8.decode(bytes);
      final res = await state.importBackupJson(raw);
      if (!context.mounted) return;
      _showImportResultSnackBar(context, res);
    } catch (e) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('读取或恢复备份失败: $e')),
        );
      }
    }
  }

  void _showImportResultSnackBar(
    BuildContext context,
    BackupDecodeResult res,
  ) {
    final msg = res.wasTruncated
        ? '检测到备份文本被截断，已自动恢复其中完整的 ${res.progress.length} 条单词记录'
        : '学习进度恢复成功（共 ${res.progress.length} 条单词记录）';
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
  }

  Future<void> _showImportDialog(BuildContext context, AppState state) async {
    final ctrl = TextEditingController();
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('粘贴备份文本恢复'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            OutlinedButton.icon(
              onPressed: () async {
                final data = await Clipboard.getData(Clipboard.kTextPlain);
                final text = data?.text;
                if (text != null && text.trim().isNotEmpty) {
                  ctrl.text = text.trim();
                } else if (ctx.mounted) {
                  ScaffoldMessenger.of(ctx).showSnackBar(
                    const SnackBar(content: Text('剪贴板里没有文本')),
                  );
                }
              },
              icon: const Icon(Icons.content_paste_rounded, size: 18),
              label: const Text('直接读取剪贴板（避免输入法截断）'),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: ctrl,
              maxLines: 6,
              maxLength: null,
              decoration: const InputDecoration(
                hintText: '或手动粘贴导出的 JSON 数据...',
                border: OutlineInputBorder(),
              ),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: const Text('取消'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(ctx).pop(true),
            child: const Text('恢复'),
          ),
        ],
      ),
    );
    if (ok == true && ctrl.text.trim().isNotEmpty) {
      try {
        final res = await state.importBackupJson(ctrl.text.trim());
        if (context.mounted) {
          _showImportResultSnackBar(context, res);
        }
      } catch (e) {
        if (context.mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('备份格式有误: $e')),
          );
        }
      }
    }
    ctrl.dispose();
  }

  Future<void> _confirmReset(BuildContext context, AppState state) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('确认重置学习记录？'),
        content: const Text('将清空全部单词记忆进度、生词本、错题本和打卡记录，且不可撤销。'),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: const Text('取消'),
          ),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: Colors.red.shade600),
            onPressed: () => Navigator.of(ctx).pop(true),
            child: const Text('确认清空'),
          ),
        ],
      ),
    );
    if (ok == true) {
      await state.resetProgress();
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('已重置全部学习记录')),
        );
      }
    }
  }
}

class _StatTile extends StatelessWidget {
  const _StatTile({
    required this.label,
    required this.value,
    required this.icon,
    required this.color,
  });

  final String label;
  final String value;
  final IconData icon;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
        child: Row(
          children: [
            Icon(icon, color: color, size: 26),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    value,
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                          fontWeight: FontWeight.w800,
                        ),
                  ),
                  Text(
                    label,
                    style: Theme.of(context).textTheme.labelSmall?.copyWith(
                          color: Theme.of(context).colorScheme.onSurfaceVariant,
                        ),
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

class _FourteenDayChart extends StatelessWidget {
  const _FourteenDayChart({required this.state});

  final AppState state;

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final today = DateTime.now();
    final days = List.generate(14, (i) {
      final dt = today.subtract(Duration(days: 13 - i));
      final key = AppState.formatDateKey(dt);
      final log = state.dailyLogs[key];
      return (day: dt.day, count: log?.totalCount ?? 0);
    });
    final maxCount = max(1, days.map((e) => e.count).reduce(max));

    return Card(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(12, 16, 12, 12),
        child: SizedBox(
          height: 118,
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              for (final d in days)
                Expanded(
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.end,
                    children: [
                      if (d.count > 0)
                        Text(
                          '${d.count}',
                          style: const TextStyle(fontSize: 9),
                        ),
                      const SizedBox(height: 3),
                      Container(
                        height: max(4.0, (d.count / maxCount) * 72),
                        width: 12,
                        decoration: BoxDecoration(
                          color: d.count > 0
                              ? cs.primary
                              : cs.surfaceContainerHighest,
                          borderRadius: BorderRadius.circular(4),
                        ),
                      ),
                      const SizedBox(height: 5),
                      Text(
                        '${d.day}',
                        style: Theme.of(context).textTheme.labelSmall?.copyWith(
                              fontSize: 10,
                              color: cs.onSurfaceVariant,
                            ),
                      ),
                    ],
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}

class _ListProgressRow extends StatelessWidget {
  const _ListProgressRow({required this.listNo});

  final int listNo;

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final prog = state.listProgress(listNo);
    final ratio = prog.total == 0 ? 0.0 : prog.learned / prog.total;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Text('List $listNo',
                style: const TextStyle(fontWeight: FontWeight.w600)),
            const Spacer(),
            Text(
              '已学 ${prog.learned}/${prog.total} · 掌握 ${prog.mastered}',
              style: Theme.of(context).textTheme.labelSmall,
            ),
          ],
        ),
        const SizedBox(height: 5),
        ClipRRect(
          borderRadius: BorderRadius.circular(4),
          child: LinearProgressIndicator(value: ratio, minHeight: 6),
        ),
      ],
    );
  }
}
