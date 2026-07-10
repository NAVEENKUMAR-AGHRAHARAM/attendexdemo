import 'package:flutter/material.dart';

class VoiceButton extends StatelessWidget {
  final bool isListening;
  final AnimationController controller;
  final VoidCallback onStart;
  final VoidCallback onStop;

  const VoiceButton({
    super.key,
    required this.isListening,
    required this.controller,
    required this.onStart,
    required this.onStop,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return ScaleTransition(
      scale: Tween<double>(begin: 1.0, end: 1.15).animate(
        CurvedAnimation(parent: controller, curve: Curves.easeInOut),
      ),
      child: IconButton(
        icon: Icon(isListening ? Icons.mic : Icons.mic_none),
        color: isListening ? Colors.white : theme.colorScheme.primary,
        onPressed: isListening ? onStop : onStart,
        style: IconButton.styleFrom(
          backgroundColor: isListening 
              ? theme.colorScheme.error 
              : theme.colorScheme.primary.withOpacity(0.1),
          shape: const CircleBorder(),
        ),
      ),
    );
  }
}
