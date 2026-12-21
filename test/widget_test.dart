import 'package:cam_eo/app.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('cam.eo application starts with a dark camera surface', (tester) async {
    await tester.pumpWidget(const ProviderScope(child: CameoApp()));
    expect(find.text('cam.eo'), findsWidgets);
    expect(find.text('PHOTO'), findsOneWidget);
    expect(find.text('VIDEO'), findsOneWidget);
  });
}
