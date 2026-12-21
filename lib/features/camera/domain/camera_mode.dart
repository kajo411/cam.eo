enum CameraMode {
  night('NIGHT'),
  portrait('PORTRAIT'),
  photo('PHOTO'),
  video('VIDEO'),
  pro('PRO'),
  document('DOCUMENT');

  const CameraMode(this.label);
  final String label;
}
