/// Data model for bundled example sentences with Chinese translations.
class SentenceItem {
  const SentenceItem({
    required this.id,
    required this.list,
    required this.day,
    required this.en,
    required this.zh,
    required this.notes,
  });

  final int id;
  final int list;
  final int day;
  final String en;
  final String zh;
  final List<String> notes;

  String get unitKey => '$list-$day';
  String get unitLabel => 'List $list · Day $day';

  factory SentenceItem.fromJson(Map<String, dynamic> json) {
    final rawNotes = json['notes'] as List<dynamic>? ?? const [];
    return SentenceItem(
      id: json['id'] as int,
      list: json['list'] as int,
      day: json['day'] as int,
      en: (json['en'] as String).trim(),
      zh: (json['zh'] as String? ?? '').trim(),
      notes: rawNotes.map((e) => e.toString()).toList(),
    );
  }
}
