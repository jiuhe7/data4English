import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'screens/main_shell.dart';
import 'state/app_state.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(
    ChangeNotifierProvider(
      create: (_) => AppState()..init(),
      child: const EnglishReviewApp(),
    ),
  );
}

class EnglishReviewApp extends StatelessWidget {
  const EnglishReviewApp({super.key});

  static const Color _seed = Color(0xFF2F5BEA);

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();

    return MaterialApp(
      title: '英语复习',
      debugShowCheckedModeBanner: false,
      themeMode: state.settings.themeMode,
      theme: ThemeData(
        useMaterial3: true,
        colorScheme: ColorScheme.fromSeed(
          seedColor: _seed,
          brightness: Brightness.light,
        ),
        cardTheme: const CardThemeData(
          elevation: 0.6,
          margin: EdgeInsets.zero,
        ),
      ),
      darkTheme: ThemeData(
        useMaterial3: true,
        colorScheme: ColorScheme.fromSeed(
          seedColor: _seed,
          brightness: Brightness.dark,
        ),
        cardTheme: const CardThemeData(
          elevation: 0.6,
          margin: EdgeInsets.zero,
        ),
      ),
      home: _buildHome(state),
    );
  }

  Widget _buildHome(AppState state) {
    if (state.initError != null) {
      return Scaffold(
        body: Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(Icons.error_outline, size: 48, color: Colors.red),
                const SizedBox(height: 12),
                Text('初始化失败：${state.initError}'),
                const SizedBox(height: 16),
                FilledButton(
                  onPressed: state.init,
                  child: const Text('重试'),
                ),
              ],
            ),
          ),
        ),
      );
    }
    if (!state.isReady) {
      return const Scaffold(
        body: Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              CircularProgressIndicator(),
              SizedBox(height: 14),
              Text('正在加载离线词库与例句...'),
            ],
          ),
        ),
      );
    }
    return const MainShell();
  }
}
