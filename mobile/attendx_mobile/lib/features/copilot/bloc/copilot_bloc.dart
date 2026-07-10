import 'package:flutter_bloc/flutter_bloc.dart';

class CopilotMessage {
  final String text;
  final bool isUser;
  final DateTime timestamp;

  CopilotMessage({
    required this.text,
    required this.isUser,
    required this.timestamp,
  });
}

abstract class CopilotState {}

class CopilotInitial extends CopilotState {}

class CopilotLoading extends CopilotState {}

class CopilotResponseReceived extends CopilotState {
  final String responseText;
  final bool speak;
  final List<CopilotMessage> messages;

  CopilotResponseReceived({
    required this.responseText,
    required this.speak,
    required this.messages,
  });
}

class CopilotHasMessages extends CopilotState {
  final List<CopilotMessage> messages;
  CopilotHasMessages(this.messages);
}

class CopilotError extends CopilotState {
  final String message;
  CopilotError(this.message);
}

abstract class CopilotEvent {}

class SendCopilotMessage extends CopilotEvent {
  final String? queryText;
  final String? transcribedText;

  SendCopilotMessage({this.queryText, this.transcribedText});
}

class ClearCopilotHistory extends CopilotEvent {}

class CopilotBloc extends Bloc<CopilotEvent, CopilotState> {
  final List<CopilotMessage> _messages = [];

  CopilotBloc() : super(CopilotInitial()) {
    on<SendCopilotMessage>((event, emit) async {
      final userText = event.queryText ?? event.transcribedText ?? '';
      if (userText.isEmpty) return;

      _messages.add(CopilotMessage(
        text: userText,
        isUser: true,
        timestamp: DateTime.now(),
      ));

      emit(CopilotLoading());
      await Future.delayed(const Duration(seconds: 1));

      // Generate a mock response
      String response = "I received your query: '$userText'. As a mock AI Copilot, I can tell you that you checked in at 9:02 AM today, you have 12 leave days left, and you received 2 recent recognitions.";
      if (userText.toLowerCase().contains('time') || userText.toLowerCase().contains('check')) {
        response = "You checked in at 9:02 AM today. You were marked 2 minutes late.";
      } else if (userText.toLowerCase().contains('leave')) {
        response = "You have 12 days of annual leave remaining for this year.";
      } else if (userText.toLowerCase().contains('goal')) {
        response = "Your active goals are:\n1. Achieve 95% test coverage on microservices.\n2. Complete Flutter app integration.";
      } else if (userText.toLowerCase().contains('recogniz') || userText.toLowerCase().contains('award')) {
        response = "You received recognized by Alice for 'Excellent team player' yesterday.";
      }

      _messages.add(CopilotMessage(
        text: response,
        isUser: false,
        timestamp: DateTime.now(),
      ));

      emit(CopilotResponseReceived(
        responseText: response,
        speak: event.transcribedText != null,
        messages: List.from(_messages),
      ));
      emit(CopilotHasMessages(List.from(_messages)));
    });

    on<ClearCopilotHistory>((event, emit) {
      _messages.clear();
      emit(CopilotInitial());
    });
  }
}
