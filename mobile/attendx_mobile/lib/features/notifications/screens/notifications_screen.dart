import 'package:flutter/material.dart';

class NotificationsScreen extends StatelessWidget {
  const NotificationsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final notifications = [
      ('Check In Successful', 'You successfully checked in at 9:02 AM today.', '10 min ago', Icons.fingerprint),
      ('Leave Request Approved', 'Your leave request for next Friday has been approved.', '2 hours ago', Icons.beach_access),
      ('Recognition Received', 'Alice recognized you with a star badge!', '1 day ago', Icons.star),
    ];

    return Scaffold(
      appBar: AppBar(title: const Text('Notifications')),
      body: ListView.builder(
        itemCount: notifications.length,
        itemBuilder: (context, index) {
          final n = notifications[index];
          return ListTile(
            leading: CircleAvatar(
              backgroundColor: Theme.of(context).colorScheme.primary.withOpacity(0.1),
              child: Icon(n.$4, color: Theme.of(context).colorScheme.primary),
            ),
            title: Text(n.$1),
            subtitle: Text(n.$2),
            trailing: Text(n.$3, style: const TextStyle(fontSize: 12, color: Colors.grey)),
          );
        },
      ),
    );
  }
}
