import 'package:flutter_bloc/flutter_bloc.dart';

abstract class AttendanceState {}

class AttendanceInitial extends AttendanceState {}

class AttendanceLoading extends AttendanceState {}

class CheckInSuccess extends AttendanceState {
  final String status;
  final String checkInTime;

  CheckInSuccess({required this.status, required this.checkInTime});
}

class AttendanceError extends AttendanceState {
  final String message;
  AttendanceError(this.message);
}

abstract class AttendanceEvent {}

class CheckInEvent extends AttendanceEvent {
  final String verificationType;
  final String? selfieImagePath;
  final double? latitude;
  final double? longitude;

  CheckInEvent({
    required this.verificationType,
    this.selfieImagePath,
    this.latitude,
    this.longitude,
  });
}

class AttendanceBloc extends Bloc<AttendanceEvent, AttendanceState> {
  AttendanceBloc() : super(AttendanceInitial()) {
    on<CheckInEvent>((event, emit) async {
      emit(AttendanceLoading());
      await Future.delayed(const Duration(seconds: 1));
      
      final now = DateTime.now();
      // Let's mark late if check-in is after 9:00 AM
      final status = now.hour >= 9 ? 'LATE' : 'PRESENT';
      final checkInTime = '${now.hour.toString().padLeft(2, '0')}:${now.minute.toString().padLeft(2, '0')}:${now.second.toString().padLeft(2, '0')}';
      
      emit(CheckInSuccess(status: status, checkInTime: checkInTime));
    });
  }
}
