import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_theme.dart';

class LeaveManagementScreen extends StatelessWidget {
  const LeaveManagementScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    
    return Scaffold(
      appBar: AppBar(
        title: const Text('Leave Management'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _buildLeaveBalances(theme),
            const SizedBox(height: 24),
            _buildRecentRequests(theme),
          ],
        ),
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => context.push('/leave/apply'),
        icon: const Icon(Icons.add),
        label: const Text('Apply Leave'),
        backgroundColor: theme.colorScheme.primary,
        foregroundColor: Colors.white,
      ),
    );
  }

  Widget _buildLeaveBalances(ThemeData theme) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Your Balances', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 16)),
        const SizedBox(height: 16),
        SizedBox(
          height: 140,
          child: ListView(
            scrollDirection: Axis.horizontal,
            children: [
              _buildBalanceCard(theme, 'Annual Leave', 12, 20, Colors.blue),
              const SizedBox(width: 16),
              _buildBalanceCard(theme, 'Sick Leave', 5, 10, Colors.orange),
              const SizedBox(width: 16),
              _buildBalanceCard(theme, 'Casual Leave', 2, 5, Colors.purple),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildBalanceCard(ThemeData theme, String title, int remaining, int total, Color color) {
    return Container(
      width: 140,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: color.withOpacity(0.1),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: color.withOpacity(0.3)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.beach_access, color: color),
          const Spacer(),
          Text('$remaining', style: TextStyle(fontSize: 28, fontWeight: FontWeight.bold, color: color)),
          Text('of $total days', style: TextStyle(color: color.withOpacity(0.8), fontSize: 12)),
          const SizedBox(height: 8),
          Text(title, style: TextStyle(fontWeight: FontWeight.w600, color: color.withOpacity(0.9))),
        ],
      ),
    );
  }

  Widget _buildRecentRequests(ThemeData theme) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Recent Requests', style: TextStyle(fontWeight: FontWeight.w600, fontSize: 16)),
        const SizedBox(height: 16),
        Card(
          child: ListView.separated(
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            itemCount: 3,
            separatorBuilder: (_, __) => const Divider(height: 1),
            itemBuilder: (context, index) {
              final status = index == 0 ? 'PENDING' : (index == 1 ? 'APPROVED' : 'REJECTED');
              final color = status == 'PENDING' ? Colors.orange : (status == 'APPROVED' ? Colors.green : Colors.red);
              
              return ListTile(
                leading: CircleAvatar(
                  backgroundColor: theme.colorScheme.surfaceContainerHighest,
                  child: const Icon(Icons.calendar_month, color: Colors.grey),
                ),
                title: const Text('Annual Leave'),
                subtitle: const Text('Oct 12, 2024 - Oct 15, 2024'),
                trailing: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(
                    color: color.withOpacity(0.1),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Text(status, style: TextStyle(color: color, fontSize: 10, fontWeight: FontWeight.bold)),
                ),
              );
            },
          ),
        ),
      ],
    );
  }
}
