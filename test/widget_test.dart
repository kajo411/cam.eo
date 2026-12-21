import 'package:flutter_test/flutter_test.dart';
import 'package:cameo/main.dart';

void main() {
  testWidgets('cam.eo opens with photo and video controls', (tester) async {
    await tester.pumpWidget(const CameoApp());
    expect(find.text('cam.eo'), findsOneWidget);
    expect(find.text('PHOTO'), findsOneWidget);
    expect(find.text('VIDEO'), findsOneWidget);
  });
}
