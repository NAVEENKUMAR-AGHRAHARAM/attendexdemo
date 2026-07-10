import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:camera/camera.dart';
import 'package:geolocator/geolocator.dart';
import 'package:go_router/go_router.dart';

import '../bloc/attendance_bloc.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/widgets/loading_overlay.dart';
import 'qr_check_in_screen.dart';

/// Check-in screen offering 4 verification modes:
/// QR Code | Selfie+Face | GPS | Geofence
class CheckInScreen extends StatefulWidget {
  const CheckInScreen({super.key});

  @override
  State<CheckInScreen> createState() => _CheckInScreenState();
}

class _CheckInScreenState extends State<CheckInScreen>
    with TickerProviderStateMixin {
  late AnimationController _pulseController;
  late Animation<double> _pulseAnimation;
  String _selectedMode = 'SELFIE';
  CameraController? _cameraController;
  List<CameraDescription> _cameras = [];
  bool _cameraInitialized = false;
  bool _isCapturing = false;

  @override
  void initState() {
    super.initState();
    _pulseController = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 2),
    )..repeat(reverse: true);
    _pulseAnimation = Tween(begin: 0.95, end: 1.05).animate(
      CurvedAnimation(parent: _pulseController, curve: Curves.easeInOut),
    );
    _initCamera();
  }

  Future<void> _initCamera() async {
    try {
      _cameras = await availableCameras();
      if (_cameras.isNotEmpty) {
        // Use front camera for selfie
        final frontCamera = _cameras.firstWhere(
          (c) => c.lensDirection == CameraLensDirection.front,
          orElse: () => _cameras.first,
        );
        _cameraController = CameraController(
          frontCamera,
          ResolutionPreset.medium,
          enableAudio: false,
        );
        await _cameraController!.initialize();
        if (mounted) setState(() => _cameraInitialized = true);
      }
    } catch (e) {
      debugPrint('Camera init error: $e');
    }
  }

  @override
  void dispose() {
    _pulseController.dispose();
    _cameraController?.dispose();
    super.dispose();
  }

  Future<void> _handleCheckIn() async {
    final bloc = context.read<AttendanceBloc>();

    if (_selectedMode == 'SELFIE' || _selectedMode == 'GEOFENCE') {
      // Capture selfie
      if (_cameraController != null && _cameraInitialized && !_isCapturing) {
        setState(() => _isCapturing = true);
        try {
          final image = await _cameraController!.takePicture();
          // Get location for geofence mode
          Position? position;
          if (_selectedMode == 'GEOFENCE') {
            final permission = await Geolocator.checkPermission();
            if (permission == LocationPermission.denied) {
              await Geolocator.requestPermission();
            }
            position = await Geolocator.getCurrentPosition(
              desiredAccuracy: LocationAccuracy.high,
            );
          }
          bloc.add(CheckInEvent(
            verificationType: _selectedMode,
            selfieImagePath: image.path,
            latitude: position?.latitude,
            longitude: position?.longitude,
          ));
        } finally {
          setState(() => _isCapturing = false);
        }
      }
    } else if (_selectedMode == 'QR') {
      context.go('/attendance/qr');
    } else if (_selectedMode == 'GPS') {
      final permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) {
        await Geolocator.requestPermission();
      }
      final position = await Geolocator.getCurrentPosition(
        desiredAccuracy: LocationAccuracy.high,
      );
      bloc.add(CheckInEvent(
        verificationType: 'GPS',
        latitude: position.latitude,
        longitude: position.longitude,
      ));
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = theme.extension<AttendXColors>()!;

    return BlocListener<AttendanceBloc, AttendanceState>(
      listener: (context, state) {
        if (state is CheckInSuccess) {
          _showSuccessDialog(context, state);
        } else if (state is AttendanceError) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text(state.message),
              backgroundColor: colors.absent,
            ),
          );
        }
      },
      child: BlocBuilder<AttendanceBloc, AttendanceState>(
        builder: (context, state) {
          return LoadingOverlay(
            isLoading: state is AttendanceLoading,
            child: Scaffold(
              appBar: AppBar(
                title: const Text('Check In'),
                actions: [
                  IconButton(
                    icon: const Icon(Icons.history),
                    onPressed: () => context.go('/attendance/history'),
                  ),
                ],
              ),
              body: SafeArea(
                child: SingleChildScrollView(
                  padding: const EdgeInsets.all(20),
                  child: Column(
                    children: [
                      _buildCameraPreview(theme),
                      const SizedBox(height: 24),
                      _buildModeSelector(theme),
                      const SizedBox(height: 32),
                      _buildCheckInButton(theme, state),
                      const SizedBox(height: 16),
                      _buildTodayStatus(theme),
                    ],
                  ),
                ),
              ),
            ),
          );
        },
      ),
    );
  }

  Widget _buildCameraPreview(ThemeData theme) {
    if (!_cameraInitialized || _cameraController == null) {
      return Container(
        height: 280,
        decoration: BoxDecoration(
          color: theme.colorScheme.surfaceContainerHighest,
          borderRadius: BorderRadius.circular(20),
        ),
        child: const Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(Icons.camera_alt_outlined, size: 48, color: Colors.grey),
              SizedBox(height: 8),
              Text('Camera initializing...', style: TextStyle(color: Colors.grey)),
            ],
          ),
        ),
      );
    }

    return ClipRRect(
      borderRadius: BorderRadius.circular(20),
      child: SizedBox(
        height: 280,
        width: double.infinity,
        child: Stack(
          children: [
            SizedBox.expand(child: CameraPreview(_cameraController!)),
            // Face overlay
            Center(
              child: AnimatedBuilder(
                animation: _pulseAnimation,
                builder: (_, __) => Transform.scale(
                  scale: _pulseAnimation.value,
                  child: Container(
                    width: 180,
                    height: 200,
                    decoration: BoxDecoration(
                      border: Border.all(
                        color: theme.colorScheme.primary,
                        width: 3,
                      ),
                      borderRadius: BorderRadius.circular(100),
                    ),
                  ),
                ),
              ),
            ),
            Positioned(
              bottom: 12,
              left: 0,
              right: 0,
              child: Center(
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                  decoration: BoxDecoration(
                    color: Colors.black54,
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: const Text(
                    'Position your face in the oval',
                    style: TextStyle(color: Colors.white, fontSize: 12),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildModeSelector(ThemeData theme) {
    final modes = [
      ('SELFIE', Icons.face_retouching_natural, 'Selfie + AI'),
      ('QR', Icons.qr_code_scanner, 'QR Code'),
      ('GPS', Icons.gps_fixed, 'GPS'),
      ('GEOFENCE', Icons.location_on, 'Geofence'),
    ];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('Verification Mode',
          style: theme.textTheme.titleSmall?.copyWith(color: Colors.grey),
        ),
        const SizedBox(height: 12),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: modes.map((m) {
            final isSelected = _selectedMode == m.$1;
            return GestureDetector(
              onTap: () => setState(() => _selectedMode = m.$1),
              child: AnimatedContainer(
                duration: const Duration(milliseconds: 200),
                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                decoration: BoxDecoration(
                  color: isSelected
                      ? theme.colorScheme.primary.withOpacity(0.15)
                      : theme.colorScheme.surfaceContainerHighest,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(
                    color: isSelected
                        ? theme.colorScheme.primary
                        : theme.colorScheme.outline.withOpacity(0.3),
                    width: isSelected ? 2 : 1,
                  ),
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(m.$2,
                      size: 18,
                      color: isSelected
                          ? theme.colorScheme.primary
                          : Colors.grey,
                    ),
                    const SizedBox(width: 8),
                    Text(m.$3,
                      style: TextStyle(
                        color: isSelected
                            ? theme.colorScheme.primary
                            : theme.textTheme.bodyMedium?.color,
                        fontWeight: isSelected ? FontWeight.w600 : FontWeight.normal,
                      ),
                    ),
                  ],
                ),
              ),
            );
          }).toList(),
        ),
      ],
    );
  }

  Widget _buildCheckInButton(ThemeData theme, AttendanceState state) {
    return SizedBox(
      width: double.infinity,
      height: 56,
      child: ElevatedButton.icon(
        onPressed: state is AttendanceLoading ? null : _handleCheckIn,
        icon: const Icon(Icons.login),
        label: const Text('Check In Now'),
        style: ElevatedButton.styleFrom(
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        ),
      ),
    );
  }

  Widget _buildTodayStatus(ThemeData theme) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: theme.colorScheme.surfaceContainerHighest,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Row(
        children: [
          const Icon(Icons.info_outline, size: 16, color: Colors.grey),
          const SizedBox(width: 8),
          Text(
            'Your shift starts at 9:00 AM',
            style: theme.textTheme.bodySmall?.copyWith(color: Colors.grey),
          ),
        ],
      ),
    );
  }

  void _showSuccessDialog(BuildContext context, CheckInSuccess state) {
    final colors = Theme.of(context).extension<AttendXColors>()!;
    showDialog(
      context: context,
      builder: (_) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
        title: Row(children: [
          Icon(Icons.check_circle, color: colors.present, size: 28),
          const SizedBox(width: 8),
          const Text('Checked In!'),
        ]),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Status: ${state.status}'),
            Text('Time: ${state.checkInTime}'),
            if (state.status == 'LATE')
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Text(
                  '⚠️ You are marked LATE',
                  style: TextStyle(color: colors.late),
                ),
              ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () {
              Navigator.of(context).pop();
              context.go('/dashboard');
            },
            child: const Text('Done'),
          ),
        ],
      ),
    );
  }
}
