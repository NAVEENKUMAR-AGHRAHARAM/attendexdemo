import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

class GiveRecognitionScreen extends StatefulWidget {
  const GiveRecognitionScreen({super.key});

  @override
  State<GiveRecognitionScreen> createState() => _GiveRecognitionScreenState();
}

class _GiveRecognitionScreenState extends State<GiveRecognitionScreen> {
  final _formKey = GlobalKey<FormState>();
  String? _selectedEmployee;
  String _selectedCategory = 'Teamwork';
  int _points = 50;
  final _reasonController = TextEditingController();

  final _employees = ['Jane Doe', 'John Smith', 'Alice Johnson'];
  final _categories = ['Teamwork', 'Innovation', 'Leadership', 'Extra Mile'];

  void _submit() {
    if (_formKey.currentState!.validate() && _selectedEmployee != null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Recognition sent!'), backgroundColor: Colors.green),
      );
      context.pop();
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    
    return Scaffold(
      appBar: AppBar(title: const Text('Give Recognition')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Form(
          key: _formKey,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Who do you want to recognize?', style: TextStyle(fontWeight: FontWeight.w600)),
              const SizedBox(height: 8),
              DropdownButtonFormField<String>(
                value: _selectedEmployee,
                hint: const Text('Select an employee'),
                items: _employees.map((e) => DropdownMenuItem(value: e, child: Text(e))).toList(),
                onChanged: (v) => setState(() => _selectedEmployee = v),
                decoration: const InputDecoration(border: OutlineInputBorder()),
                validator: (v) => v == null ? 'Please select an employee' : null,
              ),
              const SizedBox(height: 24),
              
              const Text('Category', style: TextStyle(fontWeight: FontWeight.w600)),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: _categories.map((c) {
                  final isSelected = _selectedCategory == c;
                  return ChoiceChip(
                    label: Text(c),
                    selected: isSelected,
                    onSelected: (s) => setState(() => _selectedCategory = c),
                    selectedColor: theme.colorScheme.primary.withOpacity(0.2),
                  );
                }).toList(),
              ),
              const SizedBox(height: 24),
              
              const Text('Points to Award', style: TextStyle(fontWeight: FontWeight.w600)),
              const SizedBox(height: 8),
              Row(
                children: [
                  Expanded(
                    child: Slider(
                      value: _points.toDouble(),
                      min: 10,
                      max: 100,
                      divisions: 9,
                      label: '$_points',
                      onChanged: (v) => setState(() => _points = v.toInt()),
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: theme.colorScheme.surfaceContainerHighest,
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: Text('$_points pts', style: const TextStyle(fontWeight: FontWeight.bold)),
                  ),
                ],
              ),
              const SizedBox(height: 24),
              
              const Text('Message', style: TextStyle(fontWeight: FontWeight.w600)),
              const SizedBox(height: 8),
              TextFormField(
                controller: _reasonController,
                maxLines: 4,
                decoration: const InputDecoration(
                  hintText: 'What did they do well?',
                  border: OutlineInputBorder(),
                ),
                validator: (v) => v!.isEmpty ? 'Message is required' : null,
              ),
              const SizedBox(height: 32),
              
              SizedBox(
                width: double.infinity,
                height: 56,
                child: ElevatedButton(
                  onPressed: _submit,
                  child: const Text('Send Recognition'),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
