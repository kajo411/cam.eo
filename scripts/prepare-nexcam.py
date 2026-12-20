#!/usr/bin/env python3
"""Prepare Google's Jetpack Camera App source for the NexCam test build."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()
gradle = root / "app/build.gradle.kts"
settings = root / "settings.gradle.kts"
strings = root / "app/src/main/res/values/strings.xml"
props = root / "gradle.properties"

for path in (gradle, settings, strings, props):
    if not path.is_file():
        raise SystemExit(f"Required upstream file missing: {path}")

text = gradle.read_text()
old_id = 'applicationId = "com.google.jetpackcamera"'
if text.count(old_id) != 1:
    raise SystemExit("Could not safely locate upstream applicationId")
text = text.replace(old_id, 'applicationId = "com.nexcam.camera"', 1)
gradle.write_text(text)

settings_text = settings.read_text()
settings_text, count = re.subn(r'rootProject\\.name\\s*=\\s*"[^"]+"', 'rootProject.name = "NexCam"', settings_text, count=1)
if count != 1:
    raise SystemExit("Could not safely rename Gradle root project")
settings.write_text(settings_text)

strings_text = strings.read_text()
strings_text, full_count = re.subn(r'(<string name="app_name_full"[^>]*>)[^<]*(</string>)', r'\\1NexCam\\2', strings_text, count=1)
strings_text, short_count = re.subn(r'(<string name="app_name_short"[^>]*>)[^<]*(</string>)', r'\\1NexCam\\2', strings_text, count=1)
if full_count != 1 or short_count != 1:
    raise SystemExit("Could not safely set NexCam launcher labels")
strings.write_text(strings_text)

props_text = props.read_text()
props_text, count = re.subn(r'org\\.gradle\\.jvmargs=.*', 'org.gradle.jvmargs=-Xmx4g -Dfile.encoding=UTF-8', props_text, count=1)
if count != 1:
    raise SystemExit("Could not safely set CI Gradle heap")
props.write_text(props_text)


def replace_once(path: Path, old: str, new: str, description: str) -> None:
    source = path.read_text()
    occurrences = source.count(old)
    if occurrences != 1:
        raise SystemExit(
            f"Could not safely apply {description}: expected one match in {path}, found {occurrences}"
        )
    path.write_text(source.replace(old, new, 1))


# Route the camera thumbnail to Android's default image/video viewer (normally
# Gallery on Xiaomi/POCO). Captures already use the public DCIM/Camera MediaStore
# collection; this only changes where a tap on the thumbnail is sent.
main_activity = root / "app/src/main/java/com/google/jetpackcamera/MainActivity.kt"
replace_once(
    main_activity,
    """                                    onCaptureEvent = captureEventCallback,
                                    isDarkTheme = isDarkTheme,""",
    """                                    onCaptureEvent = captureEventCallback,
                                    onOpenMediaInGallery = ::openMediaInGallery,
                                    isDarkTheme = isDarkTheme,""",
    "MainActivity gallery callback wiring",
)
replace_once(
    main_activity,
    """    private val debugSettings: DebugSettings
        get() = cameraLaunchConfigProvider.config.value.debugSettings""",
    """    private fun openMediaInGallery(uri: Uri) {
        val viewIntent = Intent(Intent.ACTION_VIEW).apply {
            setDataAndType(uri, contentResolver.getType(uri) ?: "*/*")
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        try {
            startActivity(viewIntent)
        } catch (exception: android.content.ActivityNotFoundException) {
            Log.w(TAG, "No compatible Gallery app found for $uri", exception)
            startActivity(Intent.createChooser(viewIntent, null))
        }
    }

    private val debugSettings: DebugSettings
        get() = cameraLaunchConfigProvider.config.value.debugSettings""",
    "MainActivity Gallery intent handler",
)

jca_app = root / "app/src/main/java/com/google/jetpackcamera/ui/JcaApp.kt"
replace_once(
    jca_app,
    """    onCaptureEvent: (CaptureEvent) -> Unit,
    modifier: Modifier = Modifier,""",
    """    onCaptureEvent: (CaptureEvent) -> Unit,
    onOpenMediaInGallery: (Uri) -> Unit,
    modifier: Modifier = Modifier,""",
    "JcaApp gallery callback parameter",
)
replace_once(
    jca_app,
    """        onCaptureEvent = onCaptureEvent,
        isDarkTheme = isDarkTheme,""",
    """        onCaptureEvent = onCaptureEvent,
        onOpenMediaInGallery = onOpenMediaInGallery,
        isDarkTheme = isDarkTheme,""",
    "JcaApp gallery callback forwarding",
)
replace_once(
    jca_app,
    """    onCaptureEvent: (CaptureEvent) -> Unit,
    isDarkTheme: Boolean = true,""",
    """    onCaptureEvent: (CaptureEvent) -> Unit,
    onOpenMediaInGallery: (Uri) -> Unit,
    isDarkTheme: Boolean = true,""",
    "NavHost gallery callback parameter",
)
replace_once(
    jca_app,
    """            onCaptureEvent = onCaptureEvent,
            onCloseCamera = onCloseCamera,""",
    """            onCaptureEvent = onCaptureEvent,
            onOpenMediaInGallery = onOpenMediaInGallery,
            onCloseCamera = onCloseCamera,""",
    "NavHost gallery callback forwarding",
)

preview_navigation = root / "feature/preview/src/main/java/com/google/jetpackcamera/feature/preview/navigation/PreviewNavigation.kt"
replace_once(
    preview_navigation,
    """    onNavigateToPostCapture: () -> Unit,
    onCaptureEvent: (CaptureEvent) -> Unit,""",
    """    onNavigateToPostCapture: () -> Unit,
    onCaptureEvent: (CaptureEvent) -> Unit,
    onOpenMediaInGallery: (Uri) -> Unit,""",
    "preview navigation gallery callback parameter",
)
replace_once(
    preview_navigation,
    """            onCaptureEvent = onCaptureEvent,
            onCloseCamera = onCloseCamera,""",
    """            onCaptureEvent = onCaptureEvent,
            onOpenMediaInGallery = onOpenMediaInGallery,
            onCloseCamera = onCloseCamera,""",
    "preview navigation gallery callback forwarding",
)

preview_screen = root / "feature/preview/src/main/java/com/google/jetpackcamera/feature/preview/PreviewScreen.kt"
replace_once(
    preview_screen,
    """import android.util.Log""",
    """import android.net.Uri
import android.util.Log""",
    "PreviewScreen Uri import",
)
replace_once(
    preview_screen,
    """import com.google.jetpackcamera.ui.uistate.capture.AudioUiState""",
    """import com.google.jetpackcamera.ui.uistate.capture.AudioUiState
import com.google.jetpackcamera.ui.uistate.capture.ImageWellUiState""",
    "PreviewScreen ImageWellUiState import",
)
replace_once(
    preview_screen,
    """    onNavigateToPostCapture: () -> Unit,
    onCaptureEvent: (CaptureEvent) -> Unit,""",
    """    onNavigateToPostCapture: () -> Unit,
    onCaptureEvent: (CaptureEvent) -> Unit,
    onOpenMediaInGallery: (Uri) -> Unit,""",
    "PreviewScreen gallery callback parameter",
)
replace_once(
    preview_screen,
    """                    onClick = onNavigateToPostCapture,
                    modifier = imageWellModifier""",
    """                    onClick = {
                        val currentImageWellState = imageWellState.value
                        if (currentImageWellState is ImageWellUiState.Content) {
                            onOpenMediaInGallery(currentImageWellState.mediaDescriptor.uri)
                        } else {
                            onNavigateToPostCapture()
                        }
                    },
                    modifier = imageWellModifier""",
    "thumbnail opens system Gallery",
)

print("Prepared NexCam: app identity applied and camera thumbnail opens Android's default Gallery viewer.")
