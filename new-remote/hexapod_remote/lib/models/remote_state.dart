import 'package:flutter/foundation.dart';

/// Represents a 2D stick input with normalized X/Y values (-1.0 to 1.0)
class StickInput {
  double x;
  double y;

  StickInput({this.x = 0.0, this.y = 0.0});

  @override
  String toString() => 'StickInput(x: ${x.toStringAsFixed(2)}, y: ${y.toStringAsFixed(2)})';
}

/// Manages all remote controller states and values
class RemoteControlState extends ChangeNotifier {
  // ========== D-PAD BUTTONS ==========
  bool _dpadUp = false;
  bool _dpadDown = false;
  bool _dpadLeft = false;
  bool _dpadRight = false;

  // ========== ACTION BUTTONS (Right side) ==========
  bool _buttonY = false; // Yellow
  bool _buttonX = false; // Blue
  bool _buttonA = false; // Green
  bool _buttonB = false; // Red

  // ========== SHOULDER BUTTONS ==========
  bool _buttonLB = false; // Left Bumper
  bool _buttonRB = false; // Right Bumper
  double _triggerLT = 0.0; // Left Trigger (0.0 to 1.0)
  double _triggerRT = 0.0; // Right Trigger (0.0 to 1.0)

  // ========== CENTER BUTTONS ==========
  bool _buttonSelect = false;
  bool _buttonStart = false;
  bool _buttonLogo = false;

  // ========== ANALOG STICKS ==========
  StickInput _leftStick = StickInput();
  StickInput _rightStick = StickInput();

  // ========== STICK BUTTON PRESSES ==========
  bool _leftStickClick = false; // L3
  bool _rightStickClick = false; // R3

  // ========== CONNECTION STATUS ==========
  bool _isConnected = false;
  String _connectionStatus = 'Disconnected';

  // ========== TIMESTAMP TRACKING ==========
  DateTime _lastUpdate = DateTime.now();

  // ========== D-PAD GETTERS & SETTERS ==========
  bool get dpadUp => _dpadUp;
  set dpadUp(bool value) {
    if (_dpadUp != value) {
      _dpadUp = value;
      _updateTimestamp();
      notifyListeners();
    }
  }

  bool get dpadDown => _dpadDown;
  set dpadDown(bool value) {
    if (_dpadDown != value) {
      _dpadDown = value;
      _updateTimestamp();
      notifyListeners();
    }
  }

  bool get dpadLeft => _dpadLeft;
  set dpadLeft(bool value) {
    if (_dpadLeft != value) {
      _dpadLeft = value;
      _updateTimestamp();
      notifyListeners();
    }
  }

  bool get dpadRight => _dpadRight;
  set dpadRight(bool value) {
    if (_dpadRight != value) {
      _dpadRight = value;
      _updateTimestamp();
      notifyListeners();
    }
  }

  // ========== ACTION BUTTONS GETTERS & SETTERS ==========
  bool get buttonY => _buttonY;
  set buttonY(bool value) {
    if (_buttonY != value) {
      _buttonY = value;
      _updateTimestamp();
      notifyListeners();
    }
  }

  bool get buttonX => _buttonX;
  set buttonX(bool value) {
    if (_buttonX != value) {
      _buttonX = value;
      _updateTimestamp();
      notifyListeners();
    }
  }

  bool get buttonA => _buttonA;
  set buttonA(bool value) {
    if (_buttonA != value) {
      _buttonA = value;
      _updateTimestamp();
      notifyListeners();
    }
  }

  bool get buttonB => _buttonB;
  set buttonB(bool value) {
    if (_buttonB != value) {
      _buttonB = value;
      _updateTimestamp();
      notifyListeners();
    }
  }

  // ========== SHOULDER BUTTONS GETTERS & SETTERS ==========
  bool get buttonLB => _buttonLB;
  set buttonLB(bool value) {
    if (_buttonLB != value) {
      _buttonLB = value;
      _updateTimestamp();
      notifyListeners();
    }
  }

  bool get buttonRB => _buttonRB;
  set buttonRB(bool value) {
    if (_buttonRB != value) {
      _buttonRB = value;
      _updateTimestamp();
      notifyListeners();
    }
  }

  double get triggerLT => _triggerLT;
  set triggerLT(double value) {
    final clamped = value.clamp(0.0, 1.0);
    if (_triggerLT != clamped) {
      _triggerLT = clamped;
      _updateTimestamp();
      notifyListeners();
    }
  }

  double get triggerRT => _triggerRT;
  set triggerRT(double value) {
    final clamped = value.clamp(0.0, 1.0);
    if (_triggerRT != clamped) {
      _triggerRT = clamped;
      _updateTimestamp();
      notifyListeners();
    }
  }

  // ========== CENTER BUTTONS GETTERS & SETTERS ==========
  bool get buttonSelect => _buttonSelect;
  set buttonSelect(bool value) {
    if (_buttonSelect != value) {
      _buttonSelect = value;
      _updateTimestamp();
      notifyListeners();
    }
  }

  bool get buttonStart => _buttonStart;
  set buttonStart(bool value) {
    if (_buttonStart != value) {
      _buttonStart = value;
      _updateTimestamp();
      notifyListeners();
    }
  }

  bool get buttonLogo => _buttonLogo;
  set buttonLogo(bool value) {
    if (_buttonLogo != value) {
      _buttonLogo = value;
      _updateTimestamp();
      notifyListeners();
    }
  }

  // ========== ANALOG STICKS GETTERS & SETTERS ==========
  StickInput get leftStick => _leftStick;
  void setLeftStick(double x, double y) {
    x = x.clamp(-1.0, 1.0);
    y = y.clamp(-1.0, 1.0);
    if (_leftStick.x != x || _leftStick.y != y) {
      _leftStick = StickInput(x: x, y: y);
      _updateTimestamp();
      notifyListeners();
    }
  }

  StickInput get rightStick => _rightStick;
  void setRightStick(double x, double y) {
    x = x.clamp(-1.0, 1.0);
    y = y.clamp(-1.0, 1.0);
    if (_rightStick.x != x || _rightStick.y != y) {
      _rightStick = StickInput(x: x, y: y);
      _updateTimestamp();
      notifyListeners();
    }
  }

  // ========== STICK CLICKS GETTERS & SETTERS ==========
  bool get leftStickClick => _leftStickClick;
  set leftStickClick(bool value) {
    if (_leftStickClick != value) {
      _leftStickClick = value;
      _updateTimestamp();
      notifyListeners();
    }
  }

  bool get rightStickClick => _rightStickClick;
  set rightStickClick(bool value) {
    if (_rightStickClick != value) {
      _rightStickClick = value;
      _updateTimestamp();
      notifyListeners();
    }
  }

  // ========== CONNECTION GETTERS & SETTERS ==========
  bool get isConnected => _isConnected;
  set isConnected(bool value) {
    if (_isConnected != value) {
      _isConnected = value;
      _connectionStatus = value ? 'Connected' : 'Disconnected';
      _updateTimestamp();
      notifyListeners();
    }
  }

  String get connectionStatus => _connectionStatus;
  set connectionStatus(String value) {
    if (_connectionStatus != value) {
      _connectionStatus = value;
      _updateTimestamp();
      notifyListeners();
    }
  }

  DateTime get lastUpdate => _lastUpdate;

  // ========== UTILITY METHODS ==========
  void _updateTimestamp() {
    _lastUpdate = DateTime.now();
  }

  /// Reset all button states to default (unpressed)
  void resetAll() {
    _dpadUp = false;
    _dpadDown = false;
    _dpadLeft = false;
    _dpadRight = false;
    _buttonY = false;
    _buttonX = false;
    _buttonA = false;
    _buttonB = false;
    _buttonLB = false;
    _buttonRB = false;
    _triggerLT = 0.0;
    _triggerRT = 0.0;
    _buttonSelect = false;
    _buttonStart = false;
    _buttonLogo = false;
    _leftStick = StickInput();
    _rightStick = StickInput();
    _leftStickClick = false;
    _rightStickClick = false;
    _updateTimestamp();
    notifyListeners();
  }

  /// Get a summary of current state for debugging
  Map<String, dynamic> getStateSummary() {
    return {
      'dpad': {
        'up': _dpadUp,
        'down': _dpadDown,
        'left': _dpadLeft,
        'right': _dpadRight,
      },
      'actionButtons': {
        'Y': _buttonY,
        'X': _buttonX,
        'A': _buttonA,
        'B': _buttonB,
      },
      'shoulders': {
        'LB': _buttonLB,
        'RB': _buttonRB,
        'LT': _triggerLT.toStringAsFixed(2),
        'RT': _triggerRT.toStringAsFixed(2),
      },
      'center': {
        'Select': _buttonSelect,
        'Start': _buttonStart,
        'Logo': _buttonLogo,
      },
      'sticks': {
        'left': {
          'x': _leftStick.x.toStringAsFixed(2),
          'y': _leftStick.y.toStringAsFixed(2),
          'click': _leftStickClick,
        },
        'right': {
          'x': _rightStick.x.toStringAsFixed(2),
          'y': _rightStick.y.toStringAsFixed(2),
          'click': _rightStickClick,
        },
      },
      'connection': {
        'connected': _isConnected,
        'status': _connectionStatus,
      },
      'lastUpdate': _lastUpdate.toIso8601String(),
    };
  }
}
