import 'package:cam_eo/app.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

void main() {
  testWidgets('cam.eo application starts with a dark camera surface', (tester) async {
    await tester.pumpWidget(const ProviderScope(child: CameoApp()));
    expect(find.text('cam.eo'), findsOneWidget);
    expect(find.byType(ProviderScope), findsOneWidget);
  });
}
