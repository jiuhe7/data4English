import 'package:audioplayers/audioplayers.dart';

bool get isAndroidPlatform => false;

Future<List<Source>> resolveOnlineAudioSources(
  List<Uri> urls,
  String cacheKey,
) async {
  return [for (final u in urls) UrlSource(u.toString())];
}

Future<void> prefetchOnlineAudio(List<Uri> urls, String cacheKey) async {}
