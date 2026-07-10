import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

class QRCheckInScreen extends StatelessWidget {
  const QRCheckInScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Scan QR Code')),
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const Icon(Icons.qr_code_scanner, size: 200, color: Colors.grey),
            const SizedBox(height: 32),
            const Text(
              'Align QR code within the frame to scan',
              style: TextStyle(fontSize: 16),
            ),
            const SizedBox(height: 32),
            ElevatedButton(
              onPressed: () {
                // Simulate scan success
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('QR scanned successfully!')),
                );
                context.go('/dashboard');
              },
              child: const Text('Simulate Scan Success'),
            ),
          ],
        ),
      ),
    );
  }
}
