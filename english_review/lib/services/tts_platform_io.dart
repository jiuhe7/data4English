import 'dart:io';
import 'dart:typed_data';

import 'package:audioplayers/audioplayers.dart';
import 'package:path_provider/path_provider.dart';

bool get isAndroidPlatform => Platform.isAndroid;

HttpClient? _httpClient;
Directory? _cacheDir;
final Map<String, Future<File?>> _inFlight = {};

HttpClient _getHttp() {
  return _httpClient ??= HttpClient()
    ..connectionTimeout = const Duration(seconds: 4);
}

Future<Directory?> _getCacheDir() async {
  if (_cacheDir != null) return _cacheDir;
  try {
    final tmp = await getTemporaryDirectory();
    final dir = Directory('${tmp.path}${Platform.pathSeparator}audio_cache');
    if (!await dir.exists()) {
      await dir.create(recursive: true);
    }
    _cacheDir = dir;
    return dir;
  } catch (_) {
    return null;
  }
}

Future<File?> _fetchCachedMp3(List<Uri> urls, String cacheKey) async {
  final dir = await _getCacheDir();
  if (dir == null) return null;

  final target = File('${dir.path}${Platform.pathSeparator}$cacheKey.mp3');
  try {
    if (await target.exists() && await target.length() > 512) {
      return target;
    }
  } catch (_) {}

  final existing = _inFlight[cacheKey];
  if (existing != null) return existing;

  final future = _downloadAudio(urls, target);
  _inFlight[cacheKey] = future;
  try {
    return await future;
  } finally {
    _inFlight.remove(cacheKey);
  }
}

Future<File?> _downloadAudio(List<Uri> urls, File target) async {
  final client = _getHttp();
  for (final uri in urls) {
    try {
      final req = await client.getUrl(uri).timeout(const Duration(seconds: 4));
      req.headers.set(HttpHeaders.userAgentHeader, 'Mozilla/5.0');
      final resp = await req.close().timeout(const Duration(seconds: 5));
      if (resp.statusCode != 200) {
        await resp.drain<void>();
        continue;
      }
      final ct = (resp.headers.contentType?.mimeType ?? '').toLowerCase();
      if (ct.isNotEmpty &&
          !ct.contains('audio') &&
          !ct.contains('mpeg') &&
          !ct.contains('octet-stream')) {
        await resp.drain<void>();
        continue;
      }
      final builder = BytesBuilder(copy: false);
      await for (final chunk in resp.timeout(const Duration(seconds: 6))) {
        builder.add(chunk);
      }
      final bytes = builder.takeBytes();
      if (bytes.length <= 512) continue;

      final tmp = File('${target.path}.tmp');
      await tmp.writeAsBytes(bytes, flush: true);
      if (await target.exists()) {
        await target.delete();
      }
      await tmp.rename(target.path);
      return target;
    } catch (_) {
      // Try next candidate URL
    }
  }
  return null;
}

Future<List<Source>> resolveOnlineAudioSources(
  List<Uri> urls,
  String cacheKey,
) async {
  final file = await _fetchCachedMp3(urls, cacheKey);
  if (file == null) return const [];
  return [DeviceFileSource(file.path)];
}

Future<void> prefetchOnlineAudio(List<Uri> urls, String cacheKey) async {
  try {
    await _fetchCachedMp3(urls, cacheKey);
  } catch (_) {}
}
