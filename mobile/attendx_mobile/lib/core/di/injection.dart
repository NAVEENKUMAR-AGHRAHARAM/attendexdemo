import '../../features/auth/bloc/auth_bloc.dart';
import '../../features/attendance/bloc/attendance_bloc.dart';
import '../../features/copilot/bloc/copilot_bloc.dart';

class GetIt {
  final Map<Type, dynamic> _instances = {};
  
  T call<T extends Object>() => get<T>();
  
  T get<T extends Object>() {
    if (!_instances.containsKey(T)) {
      throw Exception('Instance of type $T not registered');
    }
    return _instances[T] as T;
  }
  
  void registerLazySingleton<T extends Object>(T Function() factory) {
    _instances[T] = factory();
  }
  
  void registerSingleton<T extends Object>(T instance) {
    _instances[T] = instance;
  }
}

final getIt = GetIt();

Future<void> configureDependencies() async {
  getIt.registerSingleton<AuthBloc>(AuthBloc());
  getIt.registerSingleton<AttendanceBloc>(AttendanceBloc());
  getIt.registerSingleton<CopilotBloc>(CopilotBloc());
}
