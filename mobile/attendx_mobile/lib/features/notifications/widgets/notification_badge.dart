import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

class NotificationBadge extends StatelessWidget {
  const NotificationBadge({super.key});

  @override
  Widget build(BuildContext context) {
    return IconButton(
      icon: const Badge(
        label: Text('2'),
        child: Icon(Icons.notifications_outlined),
      ),
      onPressed: () => context.go('/notifications'),
    );
  }
}
