import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../services/word_lookup_service.dart';
import '../state/app_state.dart';
import 'word_popup_sheet.dart';

/// Interactive English sentence widget where EVERY word token can be tapped
/// to immediately play its TTS pronunciation and pop up its Chinese meaning.
class InteractiveSentenceText extends StatefulWidget {
  const InteractiveSentenceText({
    super.key,
    required this.text,
    this.unitList,
    this.unitDay,
    this.highlightUnitWords = true,
    this.baseStyle,
    this.onWordTap,
  });

  final String text;
  final int? unitList;
  final int? unitDay;
  final bool highlightUnitWords;
  final TextStyle? baseStyle;
  final void Function(String surface, WordLookupResult result)? onWordTap;

  @override
  State<InteractiveSentenceText> createState() =>
      _InteractiveSentenceTextState();
}

class _InteractiveSentenceTextState extends State<InteractiveSentenceText> {
  final List<TapGestureRecognizer> _recognizers = [];
  int? _tappedTokenIndex;

  @override
  void dispose() {
    _disposeRecognizers();
    super.dispose();
  }

  @override
  void didUpdateWidget(covariant InteractiveSentenceText oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.text != widget.text) {
      _tappedTokenIndex = null;
    }
  }

  void _disposeRecognizers() {
    for (final r in _recognizers) {
      r.dispose();
    }
    _recognizers.clear();
  }

  void _handleWordTap(
    BuildContext context,
    AppState state,
    int tokenIndex,
    String surface,
  ) {
    setState(() => _tappedTokenIndex = tokenIndex);
    state.tts.speak(surface);
    final result = state.lookupService.lookup(
      surface,
      preferList: widget.unitList,
      preferDay: widget.unitDay,
    );
    if (widget.onWordTap != null) {
      widget.onWordTap!(surface, result);
    } else {
      showWordPopupSheet(context, result);
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = context.read<AppState>();
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    final defaultStyle = widget.baseStyle ??
        theme.textTheme.bodyLarge?.copyWith(height: 1.55, fontSize: 16.5);

    _disposeRecognizers();
    final tokens = state.lookupService.tokenizeSentence(widget.text);
    final spans = <InlineSpan>[];

    for (var i = 0; i < tokens.length; i++) {
      final tok = tokens[i];
      if (!tok.isWord) {
        spans.add(TextSpan(text: tok.text, style: defaultStyle));
        continue;
      }

      final recognizer = TapGestureRecognizer()
        ..onTap = () => _handleWordTap(context, state, i, tok.text);
      _recognizers.add(recognizer);

      var highlight = TokenHighlight.none;
      if (widget.highlightUnitWords &&
          widget.unitList != null &&
          widget.unitDay != null) {
        highlight = state.lookupService.classifyInUnit(
          tok.text,
          widget.unitList!,
          widget.unitDay!,
        );
      }

      TextStyle? style = defaultStyle;
      final isTapped = _tappedTokenIndex == i;
      if (isTapped) {
        style = defaultStyle?.copyWith(
          backgroundColor: cs.tertiaryContainer,
          color: cs.onTertiaryContainer,
          fontWeight: FontWeight.w700,
        );
      } else if (highlight == TokenHighlight.unitMain) {
        style = defaultStyle?.copyWith(
          color: cs.primary,
          fontWeight: FontWeight.w700,
          backgroundColor: cs.primaryContainer.withValues(alpha: 0.45),
        );
      } else if (highlight == TokenHighlight.unitDerivative) {
        style = defaultStyle?.copyWith(
          color: cs.secondary,
          fontWeight: FontWeight.w600,
          decoration: TextDecoration.underline,
          decorationColor: cs.secondary.withValues(alpha: 0.55),
          decorationStyle: TextDecorationStyle.dotted,
        );
      }

      spans.add(
        TextSpan(
          text: tok.text,
          style: style,
          recognizer: recognizer,
        ),
      );
    }

    return Text.rich(TextSpan(children: spans));
  }
}
