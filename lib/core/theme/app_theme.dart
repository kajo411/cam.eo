import 'package:flutter/material.dart';

import '../constants/app_constants.dart';

abstract final class AppTheme {
  static ThemeData get dark => ThemeData(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: AppConstants.background,
        colorScheme: const ColorScheme.dark(
          primary: AppConstants.accent,
          secondary: AppConstants.accent,
          surface: AppConstants.panel,
        ),
        useMaterial3: true,
        fontFamily: 'Roboto',
        textTheme: const TextTheme(
          bodyMedium: TextStyle(fontWeight: FontWeight.w300, letterSpacing: 0.15),
          labelLarge: TextStyle(fontWeight: FontWeight.w400, letterSpacing: 1.1),
        ),
        appBarTheme: const AppBarTheme(
          backgroundColor: Colors.transparent,
          foregroundColor: Colors.white,
          elevation: 0,
          centerTitle: false,
        ),
        snackBarTheme: const SnackBarThemeData(
          behavior: SnackBarBehavior.floating,
          backgroundColor: Color(0xFF242424),
        ),
        sliderTheme: const SliderThemeData(
          activeTrackColor: AppConstants.accent,
          thumbColor: AppConstants.accent,
          inactiveTrackColor: Color(0xFF555555),
        ),
      );
}
