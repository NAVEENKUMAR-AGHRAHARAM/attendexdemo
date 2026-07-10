import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import 'dart:async';
import '../di/injection.dart';
import '../../features/auth/bloc/auth_bloc.dart';
import '../../features/auth/screens/login_screen.dart';
import '../../features/auth/screens/splash_screen.dart';
import '../../features/dashboard/screens/employee_dashboard_screen.dart';
import '../../features/dashboard/screens/manager_dashboard_screen.dart';
import '../../features/dashboard/screens/hr_dashboard_screen.dart';
import '../../features/attendance/screens/check_in_screen.dart';
import '../../features/attendance/screens/attendance_history_screen.dart';
import '../../features/attendance/screens/qr_check_in_screen.dart';
import '../../features/leave/screens/leave_management_screen.dart';
import '../../features/leave/screens/apply_leave_screen.dart';
import '../../features/performance/screens/performance_screen.dart';
import '../../features/performance/screens/goal_details_screen.dart';
import '../../features/recognition/screens/recognition_screen.dart';
import '../../features/recognition/screens/give_recognition_screen.dart';
import '../../features/copilot/screens/copilot_screen.dart';
import '../../features/copilot/bloc/copilot_bloc.dart';
import '../../features/profile/screens/profile_screen.dart';
import '../../features/notifications/screens/notifications_screen.dart';
import '../../core/widgets/main_scaffold.dart';

class GoRouterRefreshStream extends ChangeNotifier {
  late final StreamSubscription<dynamic> _subscription;

  GoRouterRefreshStream(Stream<dynamic> stream) {
    notifyListeners();
    _subscription = stream.asBroadcastStream().listen(
          (dynamic _) => notifyListeners(),
        );
  }

  @override
  void dispose() {
    _subscription.cancel();
    super.dispose();
  }
}

final GoRouter appRouter = GoRouter(
  initialLocation: '/splash',
  refreshListenable: GoRouterRefreshStream(getIt<AuthBloc>().stream),
  redirect: (context, state) {
    final authState = context.read<AuthBloc>().state;
    final isAuthenticated = authState is AuthAuthenticated;
    final isSplash = state.matchedLocation == '/splash';
    final isLogin = state.matchedLocation == '/login';

    if (isSplash) return null; // Always allow splash
    if (!isAuthenticated && !isLogin) return '/login';
    if (isAuthenticated && isLogin) return '/dashboard';
    return null;
  },
  routes: [
    GoRoute(
      path: '/splash',
      builder: (context, state) => const SplashScreen(),
    ),
    GoRoute(
      path: '/login',
      builder: (context, state) => const LoginScreen(),
    ),
    ShellRoute(
      builder: (context, state, child) => MainScaffold(child: child),
      routes: [
        GoRoute(
          path: '/dashboard',
          builder: (context, state) {
            final authState = context.read<AuthBloc>().state;
            if (authState is AuthAuthenticated) {
              switch (authState.user.role) {
                case 'MANAGER':
                  return const ManagerDashboardScreen();
                case 'HR':
                case 'ADMIN':
                  return const HRDashboardScreen();
                default:
                  return const EmployeeDashboardScreen();
              }
            }
            return const EmployeeDashboardScreen();
          },
        ),

        // ── Attendance ──────────────────────────────────────────────────────
        GoRoute(
          path: '/attendance/check-in',
          builder: (context, state) => const CheckInScreen(),
        ),
        GoRoute(
          path: '/attendance/qr',
          builder: (context, state) => const QRCheckInScreen(),
        ),
        GoRoute(
          path: '/attendance/history',
          builder: (context, state) => const AttendanceHistoryScreen(),
        ),

        // ── Leave ───────────────────────────────────────────────────────────
        GoRoute(
          path: '/leave',
          builder: (context, state) => const LeaveManagementScreen(),
        ),
        GoRoute(
          path: '/leave/apply',
          builder: (context, state) => const ApplyLeaveScreen(),
        ),

        // ── Performance ─────────────────────────────────────────────────────
        GoRoute(
          path: '/performance',
          builder: (context, state) => const PerformanceScreen(),
        ),
        GoRoute(
          path: '/performance/goals/:goalId',
          builder: (context, state) => GoalDetailsScreen(
            goalId: state.pathParameters['goalId']!,
          ),
        ),

        // ── Recognition ─────────────────────────────────────────────────────
        GoRoute(
          path: '/recognition',
          builder: (context, state) => const RecognitionScreen(),
        ),
        GoRoute(
          path: '/recognition/give',
          builder: (context, state) => const GiveRecognitionScreen(),
        ),

        // ── AI Copilot ──────────────────────────────────────────────────────
        GoRoute(
          path: '/copilot',
          builder: (context, state) => BlocProvider.value(
            value: getIt<CopilotBloc>(),
            child: const CopilotScreen(),
          ),
        ),

        // ── Profile ─────────────────────────────────────────────────────────
        GoRoute(
          path: '/profile',
          builder: (context, state) => const ProfileScreen(),
        ),

        // ── Notifications ───────────────────────────────────────────────────
        GoRoute(
          path: '/notifications',
          builder: (context, state) => const NotificationsScreen(),
        ),
      ],
    ),
  ],
);
