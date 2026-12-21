#!/usr/bin/env python3
"""Prepare Google's Jetpack Camera App source for the NexCam test build."""
from pathlib import Path
import re
import sys

def replace_once(path: Path, old: str, new: str, description: str) -> None:
    source = path.read_text()
    occurrences = source.count(old)
    if occurrences != 1:
        raise SystemExit(
            f"Could not safely apply {description}: expected one match in {path}, found {occurrences}"
        )
    path.write_text(source.replace(old, new, 1))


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
settings_text, count = re.subn(r'rootProject\.name\s*=\s*"[^"]+"', 'rootProject.name = "NexCam"', settings_text, count=1)
if count != 1:
    raise SystemExit("Could not safely rename Gradle root project")
settings.write_text(settings_text)

strings_text = strings.read_text()
strings_text, full_count = re.subn(r'(<string name="app_name_full"[^>]*>)[^<]*(</string>)', r'\1NexCam\2', strings_text, count=1)
strings_text, short_count = re.subn(r'(<string name="app_name_short"[^>]*>)[^<]*(</string>)', r'\1NexCam\2', strings_text, count=1)
if full_count != 1 or short_count != 1:
    raise SystemExit("Could not safely set NexCam launcher labels")
strings.write_text(strings_text)

props_text = props.read_text()
props_text, count = re.subn(r'org\.gradle\.jvmargs=.*', 'org.gradle.jvmargs=-Xmx4g -Dfile.encoding=UTF-8', props_text, count=1)
if count != 1:
    raise SystemExit("Could not safely set CI Gradle heap")
props.write_text(props_text)

# NexCam opens in still-photo mode with a 4:3 frame and no Auto capture sub-mode.
settings_model = root / "core/settings/src/main/java/com/google/jetpackcamera/settings/model/CameraAppSettings.kt"
replace_once(settings_model, "val captureMode: CaptureMode = CaptureMode.STANDARD,", "val captureMode: CaptureMode = CaptureMode.IMAGE_ONLY,", "default Photo-only capture mode")
replace_once(settings_model, "val aspectRatio: AspectRatio = AspectRatio.NINE_SIXTEEN,", "val aspectRatio: AspectRatio = AspectRatio.THREE_FOUR,", "default 4:3 aspect ratio")
replace_once(settings_model, "val defaultCaptureSubModeSelections: Map<CaptureMode, CaptureSubModeId> = emptyMap()", "val defaultCaptureSubModeSelections: Map<CaptureMode, CaptureSubModeId> = mapOf(\n        CaptureMode.IMAGE_ONLY to CaptureSubModeId.DEFAULT\n    )", "disable Auto capture sub-mode by default")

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


# Add a real in-camera video quality menu backed by CameraSystem settings.
capture_scaffold = root / "ui/components/capture/src/main/java/com/google/jetpackcamera/ui/components/capture/CaptureScaffold.kt"
replace_once(
    capture_scaffold,
    """import androidx.compose.foundation.focusGroup""",
    """import androidx.compose.foundation.clickable
import androidx.compose.foundation.focusGroup""",
    "video quality clickable import",
)
replace_once(
    capture_scaffold,
    """import androidx.compose.material3.MaterialTheme""",
    """import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text""",
    "video quality dropdown imports",
)
replace_once(
    capture_scaffold,
    """import com.google.jetpackcamera.model.LensToZoom""",
    """import com.google.jetpackcamera.model.LensToZoom
import com.google.jetpackcamera.model.VideoQuality""",
    "VideoQuality model import",
)
replace_once(
    capture_scaffold,
    """            modifier = slotModifier,
            orientation = orientation
        )
    },
    captureButton:""",
    """            modifier = slotModifier,
            orientation = orientation,
            quickSettingsController = quickSettingsController
        )
    },
    captureButton:""",
    "wire QuickSettingsController to video quality menu",
)
replace_once(
    capture_scaffold,
    """    fun TopBar(
        uiState: () -> CaptureUiState.Ready,
        modifier: Modifier = Modifier,
        orientation: Orientation = Orientation.Horizontal
    ) {""",
    """    fun TopBar(
        uiState: () -> CaptureUiState.Ready,
        modifier: Modifier = Modifier,
        orientation: Orientation = Orientation.Horizontal,
        quickSettingsController: QuickSettingsController? = null
    ) {""",
    "TopBar QuickSettingsController parameter",
)
replace_once(
    capture_scaffold,
    """        val captureSubModeIndicatorState =
            remember { derivedStateOf { currentUiState().captureSubModeIndicatorUiState } }

        IndicatorPill(""",
    """        val captureSubModeIndicatorState =
            remember { derivedStateOf { currentUiState().captureSubModeIndicatorUiState } }
        var isVideoQualityMenuExpanded by remember { mutableStateOf(false) }

        IndicatorPill(""",
    "video quality dropdown state",
)
replace_once(
    capture_scaffold,
    """            VideoQualityIcon(
                videoQuality = videoQualityState.value,
                modifier = Modifier.testTag(VIDEO_QUALITY_TAG)
            )
            StabilizationIcon""",
    """            androidx.compose.foundation.layout.Box {
                VideoQualityIcon(
                    videoQuality = videoQualityState.value,
                    modifier = Modifier
                        .clickable { isVideoQualityMenuExpanded = true }
                        .testTag(VIDEO_QUALITY_TAG)
                )
                DropdownMenu(
                    expanded = isVideoQualityMenuExpanded,
                    onDismissRequest = { isVideoQualityMenuExpanded = false }
                ) {
                    DropdownMenuItem(
                        text = { Text("HD 720p") },
                        onClick = {
                            quickSettingsController?.setVideoQuality(VideoQuality.HD)
                            isVideoQualityMenuExpanded = false
                        }
                    )
                    DropdownMenuItem(
                        text = { Text("FHD 1080p") },
                        onClick = {
                            quickSettingsController?.setVideoQuality(VideoQuality.FHD)
                            isVideoQualityMenuExpanded = false
                        }
                    )
                    DropdownMenuItem(
                        text = { Text("UHD 4K") },
                        onClick = {
                            quickSettingsController?.setVideoQuality(VideoQuality.UHD)
                            isVideoQualityMenuExpanded = false
                        }
                    )
                }
            }
            StabilizationIcon""",
    "video quality popup applies selected CameraX quality",
)

# Route video-quality selection through the existing CameraSystem settings pipeline.
quick_settings_api = root / "ui/controller/src/main/java/com/google/jetpackcamera/ui/controller/quicksettings/QuickSettingsController.kt"
replace_once(
    quick_settings_api,
    """import com.google.jetpackcamera.model.LensFacing""",
    """import com.google.jetpackcamera.model.LensFacing
import com.google.jetpackcamera.model.VideoQuality""",
    "QuickSettingsController VideoQuality import",
)
replace_once(
    quick_settings_api,
    """    fun setImageFormat(imageOutputFormat: ImageOutputFormat)

    /**""",
    """    fun setImageFormat(imageOutputFormat: ImageOutputFormat)

    /** Sets the video recording quality. */
    fun setVideoQuality(videoQuality: VideoQuality)

    /**""",
    "QuickSettingsController video quality API",
)
quick_settings_impl = root / "ui/controller/impl/src/main/java/com/google/jetpackcamera/ui/controller/impl/QuickSettingsControllerImpl.kt"
replace_once(
    quick_settings_impl,
    """    override fun setCaptureMode(captureMode: CaptureMode) {""",
    """    override fun setVideoQuality(videoQuality: VideoQuality) {
        scope.launch {
            cameraSystemProvider().setVideoQuality(videoQuality)
        }
    }

    override fun setCaptureMode(captureMode: CaptureMode) {""",
    "QuickSettingsControllerImpl video quality handler",
)
replace_once(
    quick_settings_impl,
    """import com.google.jetpackcamera.model.LensFacing""",
    """import com.google.jetpackcamera.model.LensFacing
import com.google.jetpackcamera.model.VideoQuality""",
    "QuickSettingsControllerImpl VideoQuality import",
)
quick_settings_fake = root / "ui/controller/testing/src/main/java/com/google/jetpackcamera/ui/controller/testing/FakeQuickSettingsController.kt"
replace_once(
    quick_settings_fake,
    """import com.google.jetpackcamera.model.LensFacing""",
    """import com.google.jetpackcamera.model.LensFacing
import com.google.jetpackcamera.model.VideoQuality""",
    "FakeQuickSettingsController VideoQuality import",
)
replace_once(
    quick_settings_fake,
    """    var setImageFormatAction: (ImageOutputFormat) -> Unit = {},
    var setCaptureModeAction:""",
    """    var setImageFormatAction: (ImageOutputFormat) -> Unit = {},
    var setVideoQualityAction: (VideoQuality) -> Unit = {},
    var setCaptureModeAction:""",
    "FakeQuickSettingsController video quality action",
)
replace_once(
    quick_settings_fake,
    """    override fun setCaptureMode(captureMode: CaptureMode) {""",
    """    override fun setVideoQuality(videoQuality: VideoQuality) {
        setVideoQualityAction(videoQuality)
    }

    override fun setCaptureMode(captureMode: CaptureMode) {""",
    "FakeQuickSettingsController video quality handler",
)

# The Compose preview/test no-op controller must implement the extended API too.
quick_settings_screen = root / "ui/components/capture/src/main/java/com/google/jetpackcamera/ui/components/capture/quicksettings/QuickSettingsScreen.kt"
replace_once(
    quick_settings_screen,
    """import com.google.jetpackcamera.model.LensFacing""",
    """import com.google.jetpackcamera.model.LensFacing
import com.google.jetpackcamera.model.VideoQuality""",
    "NoOpQuickSettingsController VideoQuality import",
)
replace_once(
    quick_settings_screen,
    """    override fun setImageFormat(imageOutputFormat: ImageOutputFormat) {}

    override fun setCaptureMode(captureMode: CaptureMode) {}""",
    """    override fun setImageFormat(imageOutputFormat: ImageOutputFormat) {}

    override fun setVideoQuality(videoQuality: VideoQuality) {}

    override fun setCaptureMode(captureMode: CaptureMode) {}""",
    "NoOpQuickSettingsController video quality implementation",
)


# Add a device-level regression test for NexCam's in-camera video-quality popup.
capture_mode_test = root / "app/src/androidTest/java/com/google/jetpackcamera/CaptureModeSettingsTest.kt"
replace_once(
    capture_mode_test,
    """import androidx.compose.ui.test.onNodeWithTag""",
    """import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText""",
    "video quality popup test text matcher import",
)
replace_once(
    capture_mode_test,
    """import com.google.jetpackcamera.ui.components.capture.ROW_QUICK_SETTINGS_CAPTURE_MODE""",
    """import com.google.jetpackcamera.ui.components.capture.ROW_QUICK_SETTINGS_CAPTURE_MODE
import com.google.jetpackcamera.ui.components.capture.VIDEO_QUALITY_TAG""",
    "video quality popup test tag import",
)
replace_once(
    capture_mode_test,
    """    @Test
    fun concurrent_switchingToImageOnly_exitsDualMode() {""",
    """    @Test
    fun video_quality_indicator_opens_menu_and_selects_fhd() = runMainActivityScenarioTest {
        composeTestRule.waitForCaptureButton()
        composeTestRule.setCaptureMode(CaptureMode.VIDEO_ONLY)
        composeTestRule.waitForNodeWithTag(VIDEO_QUALITY_TAG, DEFAULT_TIMEOUT_MILLIS)

        composeTestRule.onNodeWithTag(VIDEO_QUALITY_TAG).performClick()
        composeTestRule.onNodeWithText("HD 720p").assertExists()
        composeTestRule.onNodeWithText("FHD 1080p").assertExists()
        composeTestRule.onNodeWithText("UHD 4K").assertExists()

        composeTestRule.onNodeWithText("FHD 1080p").performClick()
        composeTestRule.onNodeWithText("HD 720p").assertDoesNotExist()
    }

    @Test
    fun concurrent_switchingToImageOnly_exitsDualMode() {""",
    "video quality popup interaction regression test",
)

# The upstream toggle intentionally hides itself while the legacy STANDARD mode is selected.
# Keep the two explicit choices visible and display legacy STANDARD as Photo until the user switches.
capture_mode_adapter = root / "ui/uistateadapter/capture/src/main/java/com/google/jetpackcamera/ui/uistateadapter/capture/CaptureModeUiStateAdapter.kt"
replace_once(
    capture_mode_adapter,
    """    return if (cameraState.videoRecordingState !is VideoRecordingState.Inactive ||
        cameraAppSettings.captureMode == CaptureMode.STANDARD ||
        config is OptionVisibility.Hidden
    ) {""",
    """    return if (cameraState.videoRecordingState !is VideoRecordingState.Inactive ||
        config is OptionVisibility.Hidden
    ) {""",
    "keep Photo Video toggle visible for legacy STANDARD setting",
)
replace_once(
    capture_mode_adapter,
    """                selectedCaptureMode = cameraAppSettings.captureMode,
                imageOnlyUiState = imageOnlyState,""",
    """                selectedCaptureMode = if (cameraAppSettings.captureMode == CaptureMode.VIDEO_ONLY) {
                    CaptureMode.VIDEO_ONLY
                } else {
                    CaptureMode.IMAGE_ONLY
                },
                imageOnlyUiState = imageOnlyState,""",
    "map legacy STANDARD to Photo in two-way toggle",
)

# Keep still photos at the user's 4:3 preference, but configure the video
# recorder as 16:9. CameraX UHD video streams are 16:9; carrying the photo
# 4:3 crop into Recorder can make QualitySelector silently fall back to FHD.
camera_session = root / "core/camera/src/main/java/com/google/jetpackcamera/core/camera/CameraSession.kt"
replace_once(
    camera_session,
    """    val recorder = Recorder.Builder()
        .setAspectRatio(
            getAspectRatioForUseCase(sensorLandscapeRatio, aspectRatio)
        )""",
    """    val recorder = Recorder.Builder()
        .setAspectRatio(androidx.camera.core.AspectRatio.RATIO_16_9)""",
    "use 16:9 video recording aspect ratio so UHD can be selected",
)

# UHD must be a strict request. The previous open-ended fallback could silently
# select FHD when the HAL/stream combination could not satisfy UHD. Keep the
# fallback behavior for HD/FHD, but never label a lower-resolution stream as UHD.
replace_once(
    camera_session,
    """                setQualitySelector(
                    QualitySelector.from(
                        quality,
                        FallbackStrategy.lowerQualityOrHigherThan(quality)
                    )
                )""",
    """                val qualitySelector = if (quality == androidx.camera.video.Quality.UHD) {
                    QualitySelector.from(quality)
                } else {
                    QualitySelector.from(
                        quality,
                        FallbackStrategy.lowerQualityOrHigherThan(quality)
                    )
                }
                setQualitySelector(qualitySelector)""",
    "disable silent quality fallback when UHD is requested",
)

# Keep requested EIS active for UHD whenever CameraX reports the combination as supported.
# OIS is handled by the camera hardware and is independent of this CameraX EIS mode.
camera_system = root / "core/camera/src/main/java/com/google/jetpackcamera/core/camera/CameraXCameraSystem.kt"
replace_once(
    camera_system,
    """                    val resolvedStabilizationMode = resolveStabilizationMode(
                        requestedStabilizationMode = currentCameraSettings.stabilizationMode,
                        captureMode = currentCameraSettings.captureMode,
                        targetFrameRate = currentCameraSettings.targetFrameRate,
                        cameraConstraints = cameraConstraints
                    )""",
    """                    val resolvedStabilizationMode = if (
                        currentCameraSettings.captureMode == CaptureMode.VIDEO_ONLY &&
                        currentCameraSettings.videoQuality == VideoQuality.UHD
                    ) {
                        // 4K stream combinations commonly reject EIS. Prefer hardware OIS
                        // when available; otherwise leave stabilization off rather than
                        // preventing UHD recording from binding.
                        if (StabilizationMode.OPTICAL in cameraConstraints.supportedStabilizationModes) {
                            StabilizationMode.OPTICAL
                        } else {
                            StabilizationMode.OFF
                        }
                    } else {
                        resolveStabilizationMode(
                            requestedStabilizationMode = currentCameraSettings.stabilizationMode,
                            captureMode = currentCameraSettings.captureMode,
                            targetFrameRate = currentCameraSettings.targetFrameRate,
                            cameraConstraints = cameraConstraints
                        )
                    }""",
    "prioritize UHD-compatible optical stabilization over EIS",
)

# Keep the rear lens quality preference across flips. The front lens automatically
# uses FHD (or the best lower supported quality) and its normal EIS preference.
replace_once(
    camera_system,
    """    private val currentSettings = MutableStateFlow<CameraAppSettings?>(null)""",
    """    private val currentSettings = MutableStateFlow<CameraAppSettings?>(null)
    private var preferredBackVideoQuality: VideoQuality? = null""",
    "remember rear-camera video quality across lens flips",
)
replace_once(
    camera_system,
    """                old?.copy(cameraLensFacing = lensFacing)
                    ?.tryApplyDynamicRangeConstraints()
                    ?.tryApplyImageFormatConstraints()
                    ?.tryApplyFlashModeConstraints()
                    ?.tryApplyCaptureModeConstraints()
                    ?.tryApplyTestPatternConstraints()
                    ?.tryApplyCaptureSubModeConstraints()""",
    """                old?.let { previous ->
                    if (previous.cameraLensFacing == LensFacing.BACK) {
                        preferredBackVideoQuality = previous.videoQuality
                    }
                    val switched = if (lensFacing == LensFacing.BACK) {
                        previous.copy(
                            cameraLensFacing = lensFacing,
                            videoQuality = preferredBackVideoQuality ?: previous.videoQuality
                        )
                    } else {
                        previous.copy(
                            cameraLensFacing = lensFacing,
                            videoQuality = VideoQuality.FHD
                        )
                    }
                    switched
                        .tryApplyDynamicRangeConstraints()
                        .tryApplyImageFormatConstraints()
                        .tryApplyFlashModeConstraints()
                        .tryApplyCaptureModeConstraints()
                        .tryApplyTestPatternConstraints()
                        .tryApplyVideoQualityConstraints()
                        .tryApplyCaptureSubModeConstraints()
                }""",
    "switch front to FHD and restore rear video quality",
)
replace_once(
    camera_system,
    """    override suspend fun setVideoQuality(videoQuality: VideoQuality) {
        currentSettings.update { old ->""",
    """    override suspend fun setVideoQuality(videoQuality: VideoQuality) {
        if (currentSettings.value?.cameraLensFacing == LensFacing.BACK) {
            preferredBackVideoQuality = videoQuality
        }
        currentSettings.update { old ->""",
    "remember manually selected rear video quality",
)
replace_once(
    camera_system,
    """                val newVideoQuality = get(dynamicRange).let {
                    if (it == null) {
                        VideoQuality.UNSPECIFIED
                    } else if (it.contains(videoQuality)) {
                        videoQuality
                    } else {
                        VideoQuality.UNSPECIFIED
                    }
                }""",
    """                val supportedQualities = get(dynamicRange)
                val newVideoQuality = if (cameraLensFacing == LensFacing.FRONT) {
                    when {
                        supportedQualities?.contains(VideoQuality.FHD) == true -> VideoQuality.FHD
                        supportedQualities?.contains(VideoQuality.HD) == true -> VideoQuality.HD
                        else -> VideoQuality.UNSPECIFIED
                    }
                } else {
                    when {
                        supportedQualities == null -> VideoQuality.UNSPECIFIED
                        supportedQualities.contains(videoQuality) -> videoQuality
                        else -> VideoQuality.UNSPECIFIED
                    }
                }""",
    "force front camera to FHD while preserving rear UHD preference",
)

# Remove the hybrid/Auto mode from the selectable capture modes. NexCam
# should always start in Photo and let the user explicitly switch to Video.
capture_mode_adapter = root / "ui/uistateadapter/capture/src/main/java/com/google/jetpackcamera/ui/uistateadapter/capture/CaptureModeUiStateAdapter.kt"
replace_once(
    capture_mode_adapter,
    """private val ORDERED_UI_SUPPORTED_CAPTURE_MODES = listOf(
    CaptureMode.STANDARD,
    CaptureMode.IMAGE_ONLY,
    CaptureMode.VIDEO_ONLY
)""",
    """private val ORDERED_UI_SUPPORTED_CAPTURE_MODES = listOf(
    CaptureMode.IMAGE_ONLY,
    CaptureMode.VIDEO_ONLY
)""",
    "remove Auto/hybrid capture mode and keep explicit Photo/Video choices",
)

# Use an original, Google Camera-inspired multicolor NexCam launcher mark.
manifest = root / "app/src/main/AndroidManifest.xml"
manifest_text = manifest.read_text()
match = re.search("<application" + chr(92) + "b[^>]*>", manifest_text, flags=re.DOTALL)
if not match:
    raise SystemExit("Could not locate Android application manifest element")
tag = match.group(0)
tag, count = re.subn("android:icon" + chr(92) + 's*="[^"]+"', 'android:icon="@mipmap/nexcam_launcher"', tag, count=1)
if count != 1:
    raise SystemExit("Could not safely replace launcher icon reference")
if re.search("android:roundIcon" + chr(92) + "s*=", tag):
    tag = re.sub("android:roundIcon" + chr(92) + 's*="[^"]+"', 'android:roundIcon="@mipmap/nexcam_launcher"', tag, count=1)
else:
    tag = tag[:-1] + ' android:roundIcon="@mipmap/nexcam_launcher">'
manifest.write_text(manifest_text[:match.start()] + tag + manifest_text[match.end():])

# Fail the build immediately if either launcher entry point does not reference
# the generated NexCam icon. This catches manifest/resource regressions.
patched_manifest = manifest.read_text()
application_tag = re.search("<application" + chr(92) + "b[^>]*>", patched_manifest, flags=re.DOTALL)
if not application_tag or '@mipmap/nexcam_launcher' not in application_tag.group(0):
    raise SystemExit("NexCam launcher icon was not applied to android:icon")
if 'android:roundIcon="@mipmap/nexcam_launcher"' not in application_tag.group(0):
    raise SystemExit("NexCam launcher icon was not applied to android:roundIcon")

res = root / "app/src/main/res"
(res / "values").mkdir(parents=True, exist_ok=True)
(res / "drawable").mkdir(parents=True, exist_ok=True)
(res / "mipmap-anydpi-v26").mkdir(parents=True, exist_ok=True)
(res / "mipmap-anydpi").mkdir(parents=True, exist_ok=True)
(res / "values/nexcam_icon_colors.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<resources><color name="nexcam_icon_background">#202124</color></resources>
''')
vector = '''<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp"
    android:viewportWidth="108" android:viewportHeight="108">
    <!-- White camera body with dark blue-violet glass lens and red status dot. -->
    <path android:fillColor="#F7F8FC" android:pathData="M30,31 L38,31 L42,26 L66,26 L70,31 L78,31 C83,31 85,34 85,39 L85,74 C85,79 82,82 77,82 L31,82 C26,82 23,79 23,74 L23,39 C23,34 25,31 30,31 Z"/>
    <path android:fillColor="#C9CED9" android:pathData="M54,27 A29,29 0,1 0,54 85 A29,29 0,1 0,54 27 Z"/>
    <path android:fillColor="#171A22" android:pathData="M54,30 A26,26 0,1 0,54 82 A26,26 0,1 0,54 30 Z"/>
    <path android:fillColor="#080B12" android:pathData="M54,36 A20,20 0,1 0,54 76 A20,20 0,1 0,54 36 Z"/>
    <path android:fillColor="#35345F" android:pathData="M54,40 A16,16 0,1 0,54 72 A16,16 0,1 0,54 40 Z"/>
    <path android:fillColor="#A66BE8" android:pathData="M54,40 A16,16 0,0 0,40 49 L54,56 Z"/>
    <path android:fillColor="#286EBD" android:pathData="M54,40 A16,16 0,0 1,68 63 L54,56 Z"/>
    <path android:fillColor="#39B8F5" android:pathData="M68,63 A16,16 0,0 1,54 72 L54,56 Z"/>
    <path android:fillColor="#111521" android:pathData="M54,49 A7,7 0,1 0,54 63 A7,7 0,1 0,54 49 Z"/>
    <path android:fillColor="#F20D18" android:pathData="M76,34 A4,4 0,1 0,76 42 A4,4 0,1 0,76 34 Z"/>
</vector>
'''
(res / "drawable/nexcam_launcher_foreground.xml").write_text(vector)
(res / "drawable/nexcam_launcher_legacy.xml").write_text(vector)
(res / "mipmap-anydpi-v26/nexcam_launcher.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/nexcam_icon_background"/>
    <foreground android:drawable="@drawable/nexcam_launcher_foreground"/>
</adaptive-icon>
''')
(res / "mipmap-anydpi/nexcam_launcher.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<inset xmlns:android="http://schemas.android.com/apk/res/android"
    android:drawable="@drawable/nexcam_launcher_legacy" android:inset="0dp"/>
''')

# Add a short, premium blur-and-focus transition when switching Photo/Video or
# front/rear cameras. Blur is applied to the embedded TextureView-backed
# viewfinder so Android can composite the effect; it only runs for 320 ms.
capture_scaffold = root / "ui/components/capture/src/main/java/com/google/jetpackcamera/ui/components/capture/CaptureScaffold.kt"
replace_once(
    capture_scaffold,
    """                    showGrid = controlsVisible
                )""",
    """                    showGrid = controlsVisible,
                    transitionKey = "${activeCaptureMode.value}:${(flipLensState.value as? FlipLensUiState.Available)?.selectedLensFacing}"
                )""",
    "pass Photo/Video and front/rear transition key to viewfinder",
)

preview_components = root / "ui/components/capture/src/main/java/com/google/jetpackcamera/ui/components/capture/CaptureScreenComponents.kt"
replace_once(
    preview_components,
    """import androidx.compose.ui.draw.drawBehind""",
    """import androidx.compose.ui.draw.blur
import androidx.compose.ui.draw.drawBehind""",
    "viewfinder blur modifier import",
)
replace_once(
    preview_components,
    """    useLandscapeAspectRatio: Boolean = true,
    showGrid: Boolean = true
) {
    val aspectRatio =""",
    """    useLandscapeAspectRatio: Boolean = true,
    showGrid: Boolean = true,
    transitionKey: String = "initial"
) {
    val transitionBlur = remember { Animatable(0f) }
    LaunchedEffect(transitionKey, surfaceRequest) {
        if (surfaceRequest != null) {
            // Wait for the replacement camera surface before animating; never blur an
            // empty viewfinder while CameraX is rebinding the lens or capture mode.
            delay(100)
            transitionBlur.snapTo(12f)
            transitionBlur.animateTo(
                targetValue = 0f,
                animationSpec = tween(durationMillis = 420, easing = FastOutSlowInEasing)
            )
        } else {
            transitionBlur.snapTo(0f)
        }
    }

    val aspectRatio =""",
    "animate blur when camera mode or lens changes",
)
replace_once(
    preview_components,
    """        modifier = modifier
            .fillMaxSize()
            .background(Color.Black),""",
    """        modifier = modifier
            .fillMaxSize()
            .blur(transitionBlur.value.dp)
            .background(Color.Black),""",
    "apply animated blur to the camera preview",
)
replace_once(
    preview_components,
    """                    val implementationMode = when {
                        Build.VERSION.SDK_INT > 24 -> ImplementationMode.EXTERNAL
                        else -> ImplementationMode.EMBEDDED
                    }""",
    """                    // TextureView-backed rendering allows Compose to apply the brief
                    // viewfinder blur during camera transitions.
                    val implementationMode = ImplementationMode.EMBEDDED""",
    "use composited viewfinder rendering for blur transitions",
)


# Keep the black container and camera preview separate during transitions. Blur only
# the active viewfinder after CameraX has supplied its replacement surface.
replace_once(
    preview_components,
    """        modifier = modifier
            .fillMaxSize()
            .blur(transitionBlur.value.dp)
            .background(Color.Black),""",
    """        modifier = modifier
            .fillMaxSize()
            .background(Color.Black),""",
    "remove blur from outer black container",
)
replace_once(
    preview_components,
    """                    CameraXViewfinder(
                        modifier = Modifier
                            .fillMaxSize()
                            .onSizeChanged { viewfinderSize = it }""",
    """                    CameraXViewfinder(
                        modifier = Modifier
                            .fillMaxSize()
                            .blur(transitionBlur.value.dp)
                            .onSizeChanged { viewfinderSize = it }""",
    "apply blur only to active camera viewfinder",
)

# Log the actual bound video stream so a requested UHD setting can be verified.
camera_session_quality_log = root / "core/camera/src/main/java/com/google/jetpackcamera/core/camera/CameraSession.kt"
replace_once(
    camera_session_quality_log,
    """                            val videoQuality = getVideoQualityFromResolution(
                                resolutionInfo?.resolution
                            )
                            if (resolutionInfo != null &&""",
    """                            val videoQuality = getVideoQualityFromResolution(
                                resolutionInfo?.resolution
                            )
                            Log.i(
                                TAG,
                                "NexCam bound video stream requested=${sessionSettings.videoQuality} " +
                                    "actual=${resolutionInfo?.resolution} quality=$videoQuality " +
                                    "stabilization=${sessionSettings.stabilizationMode} " +
                                    "dynamicRange=${sessionSettings.dynamicRange}"
                            )
                            if (resolutionInfo != null &&""",
    "log actual bound video resolution and stabilization",
)

# UHD is requested in SDR because some camera devices expose 4K only for SDR.
quality_method_pattern = re.compile(
    r"(    override suspend fun setVideoQuality\(videoQuality: VideoQuality\) \{).*?(\n    \}\n\n    override suspend fun setMirrorMode)",
    re.DOTALL,
)
quality_method_replacement = r"""\1
        currentSettings.update { old ->
            old?.withUserChange {
                copy(
                    videoQuality = videoQuality,
                    dynamicRange = if (videoQuality == VideoQuality.UHD) {
                        DynamicRange.SDR
                    } else {
                        dynamicRange
                    }
                )
            }
                ?.tryApplyDynamicRangeConstraints()
                ?.tryApplyVideoQualityConstraints()
                ?.tryApplyCaptureSubModeConstraints()
        }
        val appliedSettings = currentSettings.value
        Log.i(
            TAG,
            "NexCam quality request=$videoQuality applied=${appliedSettings?.videoQuality} " +
                "lens=${appliedSettings?.cameraLensFacing} mode=${appliedSettings?.captureMode} " +
                "dynamicRange=${appliedSettings?.dynamicRange}"
        )\2"""
camera_source = camera_system.read_text()
camera_source, quality_count = quality_method_pattern.subn(
    quality_method_replacement, camera_source, count=1
)
if quality_count != 1:
    raise SystemExit("Could not safely patch UHD/SDR video quality method")
camera_system.write_text(camera_source)

print("Prepared NexCam: app identity applied and camera thumbnail opens Android's default Gallery viewer.")
