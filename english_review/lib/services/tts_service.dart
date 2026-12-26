import 'dart:async';
import 'dart:convert';

import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_tts/flutter_tts.dart';

import 'tts_platform_web.dart'
    if (dart.library.io) 'tts_platform_io.dart' as tts_platform;

/// Pronunciation service preferring online human/neural English audio (with
/// local disk cache on Android, direct streaming on Web), falling back to an
/// English-configured system TTS offline.
class TtsService {
  TtsService({bool enablePlatform = true}) : _enablePlatform = enablePlatform;

  final bool _enablePlatform;
  FlutterTts? _tts;
  AudioPlayer? _player;

  bool _ttsInitialized = false;
  String? _ttsVoiceLocale;
  double _rate = 0.48;
  double _uiSpeed = 1.0;
  String _locale = 'en-US';
  bool _useOnlineVoice = true;

  int _seqToken = 0;
  Completer<void>? _seqCancelCompleter;

  AudioPlayer _getPlayer() {
    return _player ??= AudioPlayer();
  }

  Future<void> _ensureSystemTts() async {
    if (!_enablePlatform) return;
    if (!_ttsInitialized) {
      _ttsInitialized = true;
      try {
        final tts = FlutterTts();
        _tts = tts;
        await tts.awaitSpeakCompletion(true);
        await _trySelectGoogleEngine(tts);
        await tts.setPitch(1.0);
      } catch (_) {
        _tts = null;
      }
    }
    final tts = _tts;
    if (tts == null) return;
    try {
      await tts.setLanguage(_locale);
      await tts.setSpeechRate(_rate);
      if (_ttsVoiceLocale != _locale) {
        _ttsVoiceLocale = _locale;
        await _selectEnglishVoice(tts, _locale);
      }
    } catch (_) {}
  }

  Future<void> _trySelectGoogleEngine(FlutterTts tts) async {
    if (!tts_platform.isAndroidPlatform) return;
    try {
      final engines = await tts.getEngines;
      if (engines is List &&
          engines.any((e) => e.toString() == 'com.google.android.tts')) {
        await tts.setEngine('com.google.android.tts');
      }
    } catch (_) {}
  }

  Future<void> _selectEnglishVoice(FlutterTts tts, String targetLocale) async {
    try {
      final rawVoices = await tts.getVoices;
      if (rawVoices is! List) return;
      final wantTag = targetLocale.toLowerCase().replaceAll('_', '-');

      Map<String, String>? exactMatch;
      Map<String, String>? enMatch;

      for (final item in rawVoices) {
        if (item is! Map) continue;
        final name = item['name']?.toString() ?? '';
        final loc = item['locale']?.toString() ?? '';
        if (name.isEmpty || loc.isEmpty) continue;
        final normLoc = loc.toLowerCase().replaceAll('_', '-');
        if (normLoc == wantTag) {
          exactMatch ??= {'name': name, 'locale': loc};
          if (!name.toLowerCase().contains('local')) {
            exactMatch = {'name': name, 'locale': loc};
            break;
          }
        } else if (normLoc.startsWith('en')) {
          enMatch ??= {'name': name, 'locale': loc};
        }
      }

      final chosen = exactMatch ?? enMatch;
      if (chosen != null) {
        await tts.setVoice(chosen);
      }
    } catch (_) {}
  }

  /// Updates TTS speech rate, UI speed, locale, and online-voice toggle.
  Future<void> updateConfig({
    required double rate,
    required String locale,
    double? uiSpeed,
    bool? useOnlineVoice,
  }) async {
    _rate = rate;
    _locale = locale;
    if (uiSpeed != null) _uiSpeed = uiSpeed.clamp(0.6, 1.4);
    if (useOnlineVoice != null) _useOnlineVoice = useOnlineVoice;
    if (!_enablePlatform) return;
    if (_ttsInitialized) {
      await _ensureSystemTts();
    }
  }

  String _stableHash(String input) {
    var h1 = 0x811c9dc5;
    var h2 = 0x811c9dc5;
    final bytes = utf8.encode(input);
    for (var i = 0; i < bytes.length; i++) {
      h1 ^= bytes[i];
      h1 = (h1 * 0x01000193) & 0xffffffff;
      h2 ^= bytes[i] ^ (i & 0xff);
      h2 = (h2 * 0x01000193) & 0xffffffff;
    }
    return '${h1.toRadixString(16).padLeft(8, '0')}'
        '${h2.toRadixString(16).padLeft(8, '0')}';
  }

  String _cacheKey(String text) => '${_locale}_${_stableHash(text.toLowerCase())}';

  List<Uri> _candidateAudioUrls(String text) {
    final encoded = Uri.encodeQueryComponent(text);
    final isSingleWord = !text.contains(RegExp(r'\s'));
    final isUk = _locale == 'en-GB';

    final urls = <Uri>[];
    // Youdao rejects possessive/apostrophe queries with HTTP 500; skip directly to Baidu for those.
    if (isSingleWord && !text.contains("'")) {
      urls.add(Uri.parse(
          'https://dict.youdao.com/dictvoice?audio=$encoded&type=${isUk ? 1 : 2}'));
    }
    urls.add(Uri.parse(
        'https://fanyi.baidu.com/gettts?lan=${isUk ? 'uk' : 'en'}&text=$encoded&spd=3&source=web'));
    return urls;
  }

  void _cancelActiveSequence() {
    _seqToken++;
    final completer = _seqCancelCompleter;
    if (completer != null && !completer.isCompleted) {
      completer.complete();
    }
    _seqCancelCompleter = null;
  }

  Future<void> _stopOutputs() async {
    try {
      await _player?.stop();
    } catch (_) {}
    try {
      await _tts?.stop();
    } catch (_) {}
  }

  Future<void> _speakSystemTts(String text) async {
    await _ensureSystemTts();
    try {
      await _tts?.speak(text);
    } catch (_) {}
  }

  /// Silently preloads audio for [text] into the local disk cache (no-op on Web).
  Future<void> prefetch(String text) async {
    final trimmed = text.trim();
    if (!_enablePlatform || !_useOnlineVoice || trimmed.isEmpty) return;
    await tts_platform.prefetchOnlineAudio(
      _candidateAudioUrls(trimmed),
      _cacheKey(trimmed),
    );
  }

  /// Speaks [text] immediately, interrupting any active utterance or sequence.
  Future<void> speak(String text) async {
    final trimmed = text.trim();
    if (trimmed.isEmpty) return;
    _cancelActiveSequence();
    final myToken = _seqToken;
    if (!_enablePlatform) return;

    await _stopOutputs();

    if (_useOnlineVoice) {
      final sources = await tts_platform.resolveOnlineAudioSources(
        _candidateAudioUrls(trimmed),
        _cacheKey(trimmed),
      );
      if (_seqToken != myToken) return;
      for (final src in sources) {
        if (_seqToken != myToken) return;
        try {
          final player = _getPlayer();
          await player.setPlaybackRate(_uiSpeed);
          await player.play(src);
          return;
        } catch (_) {}
      }
    }

    if (_seqToken != myToken) return;
    await _speakSystemTts(trimmed);
  }

  /// Stops current playback and cancels any active sequential playback.
  Future<void> stop() async {
    _cancelActiveSequence();
    if (!_enablePlatform) return;
    await _stopOutputs();
  }

  /// Speaks each string in [texts] sequentially until finished or stopped.
  Future<void> speakSequence(
    List<String> texts, {
    void Function(int index)? onIndex,
    VoidCallback? onDone,
  }) async {
    _cancelActiveSequence();
    final myToken = _seqToken;
    final cancelCompleter = Completer<void>();
    _seqCancelCompleter = cancelCompleter;

    if (!_enablePlatform || texts.isEmpty) {
      onDone?.call();
      return;
    }

    await _stopOutputs();

    for (var i = 0; i < texts.length; i++) {
      if (_seqToken != myToken) break;
      final item = texts[i].trim();
      if (item.isEmpty) continue;
      onIndex?.call(i);

      if (_useOnlineVoice && i + 1 < texts.length) {
        unawaited(prefetch(texts[i + 1]));
      }

      var playedOnline = false;
      if (_useOnlineVoice) {
        final sources = await tts_platform.resolveOnlineAudioSources(
          _candidateAudioUrls(item),
          _cacheKey(item),
        );
        if (_seqToken != myToken) break;
        for (final src in sources) {
          if (_seqToken != myToken) break;
          try {
            final player = _getPlayer();
            await player.setPlaybackRate(_uiSpeed);
            final doneFuture = player.onPlayerComplete.first;
            await player.play(src);
            await Future.any([doneFuture, cancelCompleter.future]);
            playedOnline = true;
            break;
          } catch (_) {}
        }
      }

      if (!playedOnline) {
        if (_seqToken != myToken) break;
        await _speakSystemTts(item);
      }

      if (_seqToken != myToken) break;
      await Future.any([
        Future<void>.delayed(const Duration(milliseconds: 300)),
        cancelCompleter.future,
      ]);
    }

    if (_seqToken == myToken) {
      onDone?.call();
    }
  }
}
