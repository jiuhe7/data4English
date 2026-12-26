import 'package:english_review/models/sentence.dart';
import 'package:english_review/models/word.dart';
import 'package:english_review/screens/cloze_screen.dart';
import 'package:english_review/screens/flashcard_screen.dart';
import 'package:english_review/screens/main_shell.dart';
import 'package:english_review/screens/quiz_screen.dart';
import 'package:english_review/services/tts_service.dart';
import 'package:english_review/services/word_lookup_service.dart';
import 'package:english_review/state/app_state.dart';
import 'package:english_review/widgets/interactive_sentence.dart';
import 'package:english_review/widgets/word_popup_sheet.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';

class _SpyTtsService extends TtsService {
  _SpyTtsService() : super(enablePlatform: false);
  final List<String> spoken = [];

  @override
  Future<void> speak(String text) async {
    spoken.add(text);
  }
}

void main() {
  testWidgets('Tapping a word in InteractiveSentenceText speaks TTS and resolves meaning',
      (WidgetTester tester) async {
    final spyTts = _SpyTtsService();
    final state = AppState.inMemory(
      tts: spyTts,
      words: const [
        WordItem(
          id: 1,
          list: 1,
          day: 1,
          word: 'expel',
          pos: 'v.',
          meaning: '驱逐；开除',
          derivatives: [
            Derivative(word: 'expulsion', pos: 'n.', meaning: '驱逐'),
          ],
        ),
      ],
      sentences: const [
        SentenceItem(
          id: 1,
          list: 1,
          day: 1,
          en: 'He was expelled quickly.',
          zh: '他很快被开除了。',
          notes: [],
        ),
      ],
      dict: const {'he': '他', 'was': '是', 'quickly': '很快地'},
    );

    WordLookupResult? tappedResult;

    await tester.pumpWidget(
      ChangeNotifierProvider<AppState>.value(
        value: state,
        child: MaterialApp(
          home: Scaffold(
            body: Center(
              child: InteractiveSentenceText(
                text: 'He was expelled quickly.',
                unitList: 1,
                unitDay: 1,
                onWordTap: (_, res) => tappedResult = res,
              ),
            ),
          ),
        ),
      ),
    );

    final rangeFinder = find.textRange.ofSubstring('expelled');
    expect(rangeFinder, findsOneWidget);
    await tester.tapOnText(rangeFinder);
    await tester.pump();

    expect(spyTts.spoken, contains('expelled'));
    expect(tappedResult, isNotNull);
    expect(tappedResult!.mainWord?.word, 'expel');
    expect(tappedResult!.meaning, '驱逐；开除');
  });

  testWidgets('WordPopupSheetContent renders derivatives and triggers TTS on tap',
      (WidgetTester tester) async {
    final spyTts = _SpyTtsService();
    const word = WordItem(
      id: 1,
      list: 1,
      day: 1,
      word: 'interpret',
      pos: 'v.',
      meaning: '解释；口译',
      derivatives: [
        Derivative(word: 'interpretation', pos: 'n.', meaning: '解释'),
      ],
    );
    final state = AppState.inMemory(
      tts: spyTts,
      words: const [word],
      sentences: const [],
    );

    const lookupResult = WordLookupResult(
      surface: 'interpret',
      lemma: 'interpret',
      pos: 'v.',
      meaning: '解释；口译',
      mainWord: word,
      isUnitMatch: true,
    );

    await tester.pumpWidget(
      ChangeNotifierProvider<AppState>.value(
        value: state,
        child: const MaterialApp(
          home: Scaffold(
            body: WordPopupSheetContent(result: lookupResult),
          ),
        ),
      ),
    );

    expect(find.text('interpret'), findsOneWidget);
    expect(find.text('解释；口译'), findsOneWidget);
    expect(find.textContaining('interpretation'), findsOneWidget);

    await tester.tap(find.textContaining('interpretation'));
    await tester.pump();
    expect(spyTts.spoken, contains('interpretation'));
  });

  testWidgets('MainShell, FlashcardScreen, QuizScreen, ClozeScreen smoke tests',
      (WidgetTester tester) async {
    final spyTts = _SpyTtsService();
    const words = [
      WordItem(
        id: 1,
        list: 1,
        day: 1,
        word: 'interpret',
        pos: 'v.',
        meaning: '解释；口译',
        derivatives: [
          Derivative(word: 'interpretation', pos: 'n.', meaning: '解释'),
        ],
      ),
      WordItem(
        id: 2,
        list: 1,
        day: 1,
        word: 'suppress',
        pos: 'v.',
        meaning: '压制；抑制',
        derivatives: [],
      ),
      WordItem(
        id: 3,
        list: 1,
        day: 1,
        word: 'hostile',
        pos: 'adj.',
        meaning: '敌对的',
        derivatives: [],
      ),
      WordItem(
        id: 4,
        list: 1,
        day: 1,
        word: 'federal',
        pos: 'adj.',
        meaning: '联邦的',
        derivatives: [],
      ),
    ];
    const sentences = [
      SentenceItem(
        id: 1,
        list: 1,
        day: 1,
        en: 'The federal law aimed to suppress hostile protests.',
        zh: '这项联邦法律旨在压制敌对的抗议活动。',
        notes: [],
      ),
    ];

    final state = AppState.inMemory(
      tts: spyTts,
      words: words,
      sentences: sentences,
    );

    // 1. MainShell tabs
    await tester.pumpWidget(
      ChangeNotifierProvider<AppState>.value(
        value: state,
        child: const MaterialApp(home: MainShell()),
      ),
    );
    expect(find.text('今日学习任务'), findsOneWidget);
    await tester.tap(find.text('词库'));
    await tester.pumpAndSettle();
    expect(find.text('List 1 · Day 1'), findsOneWidget);

    // 2. FlashcardScreen shows all 4 judgment buttons immediately without tapping first
    await tester.pumpWidget(
      ChangeNotifierProvider<AppState>.value(
        value: state,
        child: MaterialApp(
          home: FlashcardScreen(
            title: '测试闪卡',
            initialWords: [words[0], words[1]],
          ),
        ),
      ),
    );
    await tester.pump();
    expect(find.text('interpret'), findsOneWidget);
    expect(find.text('不认识'), findsOneWidget);
    expect(find.text('模糊'), findsOneWidget);
    expect(find.text('认识'), findsOneWidget);
    expect(find.text('太简单'), findsOneWidget);

    // One tap on '认识' immediately advances to word 2 and shows quick confirmation strip
    await tester.tap(find.text('认识'));
    await tester.pump();
    expect(find.text('suppress'), findsOneWidget);
    expect(find.textContaining('上一词：interpret'), findsOneWidget);

    // One tap on '不认识' immediately reveals meaning and switches bottom bar to '继续下一个'
    await tester.tap(find.text('不认识'));
    await tester.pump();
    expect(find.text('压制；抑制'), findsOneWidget);
    expect(find.text('继续下一个'), findsOneWidget);

    await tester.tap(find.text('继续下一个'));
    await tester.pump();
    // 'suppress' was re-queued after '不认识', so it appears once more; verify reveal button works too
    expect(find.text('suppress'), findsOneWidget);
    await tester.tap(find.text('查看释义/派生词'));
    await tester.pump();
    expect(find.text('压制；抑制'), findsOneWidget);

    // Also verify derivatives appear when revealing word 0
    await tester.pumpWidget(
      ChangeNotifierProvider<AppState>.value(
        value: state,
        child: MaterialApp(
          home: FlashcardScreen(
            key: const ValueKey('flashcard2'),
            title: '测试闪卡2',
            initialWords: [words[0]],
          ),
        ),
      ),
    );
    await tester.pump();
    await tester.tap(find.text('查看释义/派生词'));
    await tester.pump();
    expect(find.text('解释；口译'), findsOneWidget);
    expect(find.textContaining('interpretation'), findsOneWidget);

    // 3. QuizScreen only includes main words as options (not derivatives)
    await tester.pumpWidget(
      ChangeNotifierProvider<AppState>.value(
        value: state,
        child: MaterialApp(
          home: QuizScreen(
            title: '测试测验',
            fixedWords: [words[0]],
            initialMode: QuizMode.zhToEn,
          ),
        ),
      ),
    );
    await tester.pump();
    expect(find.text('解释；口译'), findsOneWidget);
    expect(find.text('interpretation'), findsNothing);

    // 4. ClozeScreen blanks a main word and shows 4 main-word options
    await tester.pumpWidget(
      ChangeNotifierProvider<AppState>.value(
        value: state,
        child: const MaterialApp(
          home: ClozeScreen(title: '测试挖空', unitList: 1, unitDay: 1),
        ),
      ),
    );
    await tester.pump();
    expect(find.textContaining('______'), findsOneWidget);
    expect(find.text('interpretation'), findsNothing);
  });
}
