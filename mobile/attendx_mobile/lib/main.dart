import 'package:flutter/material.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:flutter_dotenv/flutter_dotenv.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:workmanager/workmanager.dart';

import 'core/router/app_router.dart';
import 'core/di/injection.dart';
import 'core/theme/app_theme.dart';
import 'features/auth/bloc/auth_bloc.dart';
import 'features/attendance/bloc/attendance_bloc.dart';
import 'features/copilot/bloc/copilot_bloc.dart';
import 'features/notifications/service/notification_service.dart';

@pragma('vm:entry-point')
void callbackDispatcher() {
  Workmanager().executeTask((task, inputData) async {
    // Process offline actions sync here
    print("Native called background task: $task");
    return Future.value(true);
  });
}

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  if (!kIsWeb) {
    try {
      Workmanager().initialize(callbackDispatcher, isInDebugMode: true);
    } catch (e) {
      print("Workmanager initialization failed: $e");
    }
  }

  // Load environment variables
  await dotenv.load(fileName: '.env');

  // Firebase for FCM
  try {
    await Firebase.initializeApp();
    // FCM setup
    await NotificationService().initialize();
  } catch (e) {
    print("Firebase initialization skipped or failed: $e");
  }

  // Dependency injection
  await configureDependencies();

  runApp(const AttendXApp());
}

class AttendXApp extends StatelessWidget {
  const AttendXApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiBlocProvider(
      providers: [
        BlocProvider(create: (_) => getIt<AuthBloc>()),
        BlocProvider(create: (_) => getIt<AttendanceBloc>()),
        BlocProvider(create: (_) => getIt<CopilotBloc>()),
      ],
      child: MaterialApp.router(
        title: 'AttendX',
        debugShowCheckedModeBanner: false,
        theme: AppTheme.light(),
        darkTheme: AppTheme.dark(),
        themeMode: ThemeMode.system,
        routerConfig: appRouter,
      ),
    );
  }
}
