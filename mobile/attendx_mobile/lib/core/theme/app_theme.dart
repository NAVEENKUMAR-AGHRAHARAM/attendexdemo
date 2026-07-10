import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

class AppTheme {
  static const Color _primaryDark = Color(0xFF6C63FF);
  static const Color _primaryLight = Color(0xFF7C73FF);
  static const Color _secondary = Color(0xFF00D4AA);
  static const Color _error = Color(0xFFFF4757);
  static const Color _warning = Color(0xFFFFA502);
  static const Color _success = Color(0xFF2ED573);

  // Dark theme surface colors
  static const Color _darkBg = Color(0xFF0F0F1A);
  static const Color _darkSurface = Color(0xFF1A1A2E);
  static const Color _darkCard = Color(0xFF16213E);
  static const Color _darkBorder = Color(0xFF2A2A4A);

  // Light theme surface colors
  static const Color _lightBg = Color(0xFFF8F9FF);
  static const Color _lightSurface = Color(0xFFFFFFFF);
  static const Color _lightCard = Color(0xFFF0F0FF);

  static ThemeData dark() {
    final base = ThemeData.dark(useMaterial3: true);
    return base.copyWith(
      colorScheme: ColorScheme.dark(
        primary: _primaryDark,
        secondary: _secondary,
        error: _error,
        surface: _darkSurface,
        surfaceContainerHighest: _darkCard,
        outline: _darkBorder,
      ),
      scaffoldBackgroundColor: _darkBg,
      textTheme: GoogleFonts.interTextTheme(base.textTheme).apply(
        bodyColor: Colors.white,
        displayColor: Colors.white,
      ),
      appBarTheme: AppBarTheme(
        backgroundColor: _darkSurface,
        foregroundColor: Colors.white,
        elevation: 0,
        centerTitle: false,
        titleTextStyle: GoogleFonts.inter(
          fontSize: 20,
          fontWeight: FontWeight.w600,
          color: Colors.white,
        ),
      ),
      cardTheme: CardThemeData(
        color: _darkCard,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: const BorderSide(color: _darkBorder, width: 1),
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: _primaryDark,
          foregroundColor: Colors.white,
          padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          textStyle: GoogleFonts.inter(fontSize: 16, fontWeight: FontWeight.w600).copyWith(inherit: true),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: _darkCard,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: _darkBorder),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: _primaryDark, width: 2),
        ),
        labelStyle: const TextStyle(color: Color(0xFF8B8BA8)),
        hintStyle: const TextStyle(color: Color(0xFF6B6B8A)),
      ),
      bottomNavigationBarTheme: const BottomNavigationBarThemeData(
        backgroundColor: _darkSurface,
        selectedItemColor: _primaryDark,
        unselectedItemColor: Color(0xFF6B6B8A),
        type: BottomNavigationBarType.fixed,
        elevation: 8,
      ),
      chipTheme: ChipThemeData(
        backgroundColor: _darkCard,
        selectedColor: _primaryDark.withOpacity(0.3),
        side: const BorderSide(color: _darkBorder),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
      ),
      extensions: const [
        AttendXColors(
          present: _success,
          absent: _error,
          late: _warning,
          onLeave: Color(0xFF3498DB),
          halfDay: _warning,
          holiday: Color(0xFF9B59B6),
        ),
      ],
    );
  }

  static ThemeData light() {
    final base = ThemeData.light(useMaterial3: true);
    return base.copyWith(
      colorScheme: ColorScheme.light(
        primary: _primaryLight,
        secondary: _secondary,
        error: _error,
        surface: _lightSurface,
        surfaceContainerHighest: _lightCard,
      ),
      scaffoldBackgroundColor: _lightBg,
      textTheme: GoogleFonts.interTextTheme(base.textTheme),
      appBarTheme: AppBarTheme(
        backgroundColor: _lightSurface,
        foregroundColor: const Color(0xFF1A1A2E),
        elevation: 0,
        centerTitle: false,
        titleTextStyle: GoogleFonts.inter(
          fontSize: 20,
          fontWeight: FontWeight.w600,
          color: const Color(0xFF1A1A2E),
        ),
      ),
      cardTheme: CardThemeData(
        color: _lightSurface,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: BorderSide(color: Colors.grey.shade200),
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: _primaryLight,
          foregroundColor: Colors.white,
          padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          textStyle: GoogleFonts.inter(fontSize: 16, fontWeight: FontWeight.w600).copyWith(inherit: true),
        ),
      ),
      extensions: const [
        AttendXColors(
          present: _success,
          absent: _error,
          late: _warning,
          onLeave: Color(0xFF3498DB),
          halfDay: _warning,
          holiday: Color(0xFF9B59B6),
        ),
      ],
    );
  }
}

/// Custom theme extension for attendance status colors
@immutable
class AttendXColors extends ThemeExtension<AttendXColors> {
  const AttendXColors({
    required this.present,
    required this.absent,
    required this.late,
    required this.onLeave,
    required this.halfDay,
    required this.holiday,
  });

  final Color present;
  final Color absent;
  final Color late;
  final Color onLeave;
  final Color halfDay;
  final Color holiday;

  Color statusColor(String status) {
    switch (status.toUpperCase()) {
      case 'PRESENT': return present;
      case 'ABSENT': return absent;
      case 'LATE': return late;
      case 'ON_LEAVE': return onLeave;
      case 'HALF_DAY': return halfDay;
      case 'HOLIDAY': return holiday;
      default: return Colors.grey;
    }
  }

  @override
  AttendXColors copyWith({
    Color? present, Color? absent, Color? late,
    Color? onLeave, Color? halfDay, Color? holiday,
  }) {
    return AttendXColors(
      present: present ?? this.present,
      absent: absent ?? this.absent,
      late: late ?? this.late,
      onLeave: onLeave ?? this.onLeave,
      halfDay: halfDay ?? this.halfDay,
      holiday: holiday ?? this.holiday,
    );
  }

  @override
  AttendXColors lerp(ThemeExtension<AttendXColors>? other, double t) {
    if (other is! AttendXColors) return this;
    return AttendXColors(
      present: Color.lerp(present, other.present, t)!,
      absent: Color.lerp(absent, other.absent, t)!,
      late: Color.lerp(late, other.late, t)!,
      onLeave: Color.lerp(onLeave, other.onLeave, t)!,
      halfDay: Color.lerp(halfDay, other.halfDay, t)!,
      holiday: Color.lerp(holiday, other.holiday, t)!,
    );
  }
}
