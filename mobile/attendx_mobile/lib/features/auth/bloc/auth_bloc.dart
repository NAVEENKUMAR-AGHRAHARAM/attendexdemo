import 'package:flutter_bloc/flutter_bloc.dart';

class User {
  final String firstName;
  final String lastName;
  final String email;
  final String role;
  final List<String> roles;

  User({
    required this.firstName,
    required this.lastName,
    required this.email,
    required this.role,
    required this.roles,
  });
}

abstract class AuthState {}

class AuthInitial extends AuthState {}

class AuthLoading extends AuthState {}

class AuthAuthenticated extends AuthState {
  final User user;
  AuthAuthenticated(this.user);
}

class AuthUnauthenticated extends AuthState {}

class AuthError extends AuthState {
  final String message;
  AuthError(this.message);
}

abstract class AuthEvent {}

class LoginRequested extends AuthEvent {
  final String email;
  final String password;

  LoginRequested({required this.email, required this.password});
}

class LogoutRequested extends AuthEvent {}

class AuthBloc extends Bloc<AuthEvent, AuthState> {
  AuthBloc() : super(AuthInitial()) {
    on<LoginRequested>((event, emit) async {
      emit(AuthLoading());
      await Future.delayed(const Duration(milliseconds: 500));
      
      // Stub admin/user login
      final role = event.email.contains('admin') ? 'ADMIN' : (event.email.contains('manager') ? 'MANAGER' : 'EMPLOYEE');
      final user = User(
        firstName: event.email.split('@')[0],
        lastName: 'Demo',
        email: event.email,
        role: role,
        roles: [role],
      );
      emit(AuthAuthenticated(user));
    });

    on<LogoutRequested>((event, emit) {
      emit(AuthUnauthenticated());
    });
  }
}
