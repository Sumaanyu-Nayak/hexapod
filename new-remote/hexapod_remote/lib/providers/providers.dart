import 'package:provider/provider.dart';
import 'package:hexapod_remote/models/remote_state.dart';

/// List of all providers to be passed to MultiProvider in main.dart
List<ChangeNotifierProvider> getProviders() {
  return [
    ChangeNotifierProvider(create: (_) => RemoteControlState()),
  ];
}
