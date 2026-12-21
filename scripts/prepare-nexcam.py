#!/usr/bin/env python3
"""Prepare Google's Jetpack Camera App source for the cam.eo build."""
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
settings_text, count = re.subn(r'rootProject\.name\s*=\s*"[^"]+"', 'rootProject.name = "cam.eo"', settings_text, count=1)
if count != 1:
    raise SystemExit("Could not safely rename Gradle root project")
settings.write_text(settings_text)

strings_text = strings.read_text()
strings_text, full_count = re.subn(r'(<string name="app_name_full"[^>]*>)[^<]*(</string>)', r'\1cam.eo\2', strings_text, count=1)
strings_text, short_count = re.subn(r'(<string name="app_name_short"[^>]*>)[^<]*(</string>)', r'\1cam.eo\2', strings_text, count=1)
if full_count != 1 or short_count != 1:
    raise SystemExit("Could not safely set cam.eo launcher labels")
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
import android.util.Log
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.statusBarsPadding""",
    "PreviewScreen Uri and status bar inset imports",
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
import com.google.jetpackcamera.model.VideoQuality
import com.google.jetpackcamera.ui.components.capture.quicksettings.ui.HdrIndicator""",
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
            )""",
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
            }""",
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
    """                    val isUhdVideo = currentCameraSettings.captureMode == CaptureMode.VIDEO_ONLY &&
                        currentCameraSettings.videoQuality == VideoQuality.UHD
                    val preferredEisMode = if (
                        currentCameraSettings.captureMode == CaptureMode.VIDEO_ONLY
                    ) {
                        StabilizationMode.HIGH_QUALITY
                    } else {
                        // Keep electronic preview stabilization active in Photo and its sub-modes.
                        StabilizationMode.ON
                    }
                    val resolvedStabilizationMode = when {
                        isUhdVideo -> {
                            // UHD takes priority over EIS: request hardware OIS when the lens exposes it.
                            if (StabilizationMode.OPTICAL in cameraConstraints.supportedStabilizationModes) {
                                StabilizationMode.OPTICAL
                            } else {
                                StabilizationMode.OFF
                            }
                        }
                        preferredEisMode in cameraConstraints.supportedStabilizationModes &&
                            currentCameraSettings.targetFrameRate !in
                                cameraConstraints.unsupportedStabilizationFpsMap[preferredEisMode]
                                    .orEmpty() -> {
                            preferredEisMode
                        }
                        else -> resolveStabilizationMode(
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

# Use the exact PNG committed in the repository at the user's request.
# Do not resize, recolor, crop, or otherwise transform this source artwork.
repo_root = Path(__file__).resolve().parent.parent
uploaded_icon = repo_root / "file_000000000b608211b7d1505791f875a5.png"
if not uploaded_icon.is_file():
    raise SystemExit(f"Required uploaded NexCam icon is missing from the repository: {uploaded_icon}")
icon_bytes = uploaded_icon.read_bytes()
if not icon_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
    raise SystemExit("The requested repository launcher icon is not a valid PNG")

manifest = root / "app/src/main/AndroidManifest.xml"
manifest_text = manifest.read_text()
match = re.search("<application" + chr(92) + "b[^>]*>", manifest_text, flags=re.DOTALL)
if not match:
    raise SystemExit("Could not locate Android application manifest element")
tag = match.group(0)
tag, icon_count = re.subn("android:icon" + chr(92) + 's*="[^"]+"', 'android:icon="@mipmap/nexcam_launcher"', tag, count=1)
if icon_count != 1:
    raise SystemExit("Could not safely set android:icon to the uploaded NexCam artwork")
tag, round_count = re.subn("android:roundIcon" + chr(92) + 's*="[^"]+"', 'android:roundIcon="@mipmap/nexcam_launcher"', tag, count=1)
if round_count == 0:
    tag = tag[:-1] + ' android:roundIcon="@mipmap/nexcam_launcher">'
manifest.write_text(manifest_text[:match.start()] + tag + manifest_text[match.end():])

patched_manifest = manifest.read_text()
application_tag = re.search("<application" + chr(92) + "b[^>]*>", patched_manifest, flags=re.DOTALL)
if not application_tag or 'android:icon="@mipmap/nexcam_launcher"' not in application_tag.group(0):
    raise SystemExit("NexCam launcher icon was not applied to android:icon")
if 'android:roundIcon="@mipmap/nexcam_launcher"' not in application_tag.group(0):
    raise SystemExit("NexCam launcher icon was not applied to android:roundIcon")

res = root / "app/src/main/res"
(res / "values").mkdir(parents=True, exist_ok=True)
(res / "drawable-nodpi").mkdir(parents=True, exist_ok=True)
(res / "mipmap-nodpi").mkdir(parents=True, exist_ok=True)
(res / "mipmap-anydpi-v26").mkdir(parents=True, exist_ok=True)
(res / "values/nexcam_icon_colors.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<resources><color name="nexcam_icon_background">#202124</color></resources>
''')
drawable_icon = res / "drawable-nodpi/nexcam_launcher.png"
legacy_icon = res / "mipmap-nodpi/nexcam_launcher.png"
drawable_icon.write_bytes(icon_bytes)
legacy_icon.write_bytes(icon_bytes)
if drawable_icon.read_bytes() != uploaded_icon.read_bytes() or legacy_icon.read_bytes() != uploaded_icon.read_bytes():
    raise SystemExit("Packaged NexCam launcher PNG differs from the requested repository image")
(res / "mipmap-anydpi-v26/nexcam_launcher.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/nexcam_icon_background"/>
    <foreground android:drawable="@drawable/nexcam_launcher"/>
</adaptive-icon>
''')
print(f"Prepared the exact user-requested NexCam launcher PNG without modification: {uploaded_icon.name}")
print(f"Source bytes: {len(icon_bytes)}; SHA-256: {__import__('hashlib').sha256(icon_bytes).hexdigest()}")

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

print("Prepared cam.eo: app identity applied and camera thumbnail opens Android's default Gallery viewer.")


# NexCam photo filters: non-destructive post-capture editing.
filter_file = root / "feature/postcapture/src/main/java/com/google/jetpackcamera/feature/postcapture/NexCamPhotoFilter.kt"
filter_file.write_text("""package com.google.jetpackcamera.feature.postcapture

import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.ColorMatrix
import android.graphics.ColorMatrixColorFilter
import android.graphics.Paint

enum class NexCamPhotoFilter(val label: String) {
    OFF("OFF"),
    NAT("NAT"),
    VIV("VIV"),
    BWHC("BWHC");

    fun apply(source: Bitmap): Bitmap {
        if (this == OFF) return source
        val matrix = ColorMatrix()
        when (this) {
            OFF -> return source
            NAT -> {
                matrix.setSaturation(0.92f)
                matrix.postConcat(ColorMatrix(floatArrayOf(
                    1.04f, 0f, 0f, 0f, 2f,
                    0f, 1.04f, 0f, 0f, 2f,
                    0f, 0f, 1.04f, 0f, 2f,
                    0f, 0f, 0f, 1f, 0f
                )))
            }
            VIV -> {
                matrix.setSaturation(1.28f)
                matrix.postConcat(ColorMatrix(floatArrayOf(
                    1.08f, 0f, 0f, 0f, 0f,
                    0f, 1.08f, 0f, 0f, 0f,
                    0f, 0f, 1.08f, 0f, 0f,
                    0f, 0f, 0f, 1f, 0f
                )))
            }
            BWHC -> {
                // Convert to luminance first, then apply a strong contrast curve.
                val r = 0.2126f * 1.55f
                val g = 0.7152f * 1.55f
                val b = 0.0722f * 1.55f
                val offset = -70.125f
                matrix.set(floatArrayOf(
                    r, g, b, 0f, offset,
                    r, g, b, 0f, offset,
                    r, g, b, 0f, offset,
                    0f, 0f, 0f, 1f, 0f
                ))
            }
        }
        val output = Bitmap.createBitmap(source.width, source.height, Bitmap.Config.ARGB_8888)
        val paint = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG).apply {
            colorFilter = ColorMatrixColorFilter(matrix)
        }
        Canvas(output).drawBitmap(source, 0f, 0f, paint)
        return output
    }
}
""")

post_capture = root / "feature/postcapture/src/main/java/com/google/jetpackcamera/feature/postcapture/PostCaptureScreen.kt"
replace_once(
    post_capture,
    """import android.util.Log""",
    """import android.graphics.Bitmap
import android.util.Log
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Text
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.unit.dp""",
    "post-capture photo filter UI imports",
)
replace_once(
    post_capture,
    """    val context = LocalContext.current

    LaunchedEffect(Unit) {""",
    """    val context = LocalContext.current
    var selectedPhotoFilter by remember { mutableStateOf(NexCamPhotoFilter.OFF) }

    LaunchedEffect(Unit) {""",
    "post-capture selected filter state",
)
replace_once(
    post_capture,
    """        onSaveMedia = viewModel::saveCurrentMedia,
        onShareCurrentMedia = viewModel::onShareCurrentMedia,""",
    """        onSaveMedia = viewModel::saveCurrentMedia,
        selectedPhotoFilter = selectedPhotoFilter,
        onPhotoFilterSelected = { selectedPhotoFilter = it },
        onShareCurrentMedia = viewModel::onShareCurrentMedia,""",
    "wire post-capture filter state and save action",
)
replace_once(
    post_capture,
    """    onSaveMedia: () -> Unit,
    onShareCurrentMedia: () -> Unit,""",
    """    onSaveMedia: (Bitmap?) -> Unit,
    selectedPhotoFilter: NexCamPhotoFilter = NexCamPhotoFilter.OFF,
    onPhotoFilterSelected: (NexCamPhotoFilter) -> Unit = {},
    onShareCurrentMedia: () -> Unit,""",
    "post-capture component filter parameters",
)
replace_once(
    post_capture,
    """                        uiState = uiState.viewerUiState
                    )""",
    """                        uiState = uiState.viewerUiState,
                        photoFilter = selectedPhotoFilter
                    )""",
    "apply selected filter to captured image preview",
)
replace_once(
    post_capture,
    """                saveButton = {
                    SaveCurrentMediaButton(modifier = it, onClick = onSaveMedia)
                },""",
    """                filterControls = { modifier ->
                    if (uiState.viewerUiState is MediaViewerUiState.Content.Image) {
                        Row(
                            modifier = modifier
                                .horizontalScroll(rememberScrollState())
                                .padding(horizontal = 12.dp),
                        ) {
                            NexCamPhotoFilter.entries.forEach { filter ->
                                FilterChip(
                                    selected = selectedPhotoFilter == filter,
                                    onClick = { onPhotoFilterSelected(filter) },
                                    label = { Text(filter.label) },
                                    modifier = Modifier.padding(horizontal = 4.dp)
                                )
                            }
                        }
                    }
                },
                saveButton = {
                    SaveCurrentMediaButton(
                        modifier = it,
                        onClick = {
                            val image = (uiState.viewerUiState as? MediaViewerUiState.Content.Image)
                                ?.imageBitmap
                            onSaveMedia(
                                if (selectedPhotoFilter == NexCamPhotoFilter.OFF || image == null) {
                                    null
                                } else {
                                    selectedPhotoFilter.apply(image)
                                }
                            )
                        }
                    )
                },""",
    "add filter selector and save processed photo copy",
)


# Complete the post-capture filter pipeline: preview, controls, and non-destructive save.
post_capture_layout = root / "feature/postcapture/src/main/java/com/google/jetpackcamera/feature/postcapture/ui/PostCaptureLayout.kt"
replace_once(
    post_capture_layout,
    """    deleteButton: @Composable (Modifier) -> Unit,
    snackBar: @Composable (Modifier, SnackbarHostState) -> Unit
) {""",
    """    deleteButton: @Composable (Modifier) -> Unit,
    snackBar: @Composable (Modifier, SnackbarHostState) -> Unit,
    filterControls: @Composable (Modifier) -> Unit = {}
) {""",
    "post-capture filter-controls slot",
)
replace_once(
    post_capture_layout,
    """                    PillSnackbarHost(snackbarHostState = snackbarHostState)

                    // Using a Row""",
    """                    PillSnackbarHost(snackbarHostState = snackbarHostState)
                    filterControls(Modifier.fillMaxWidth())

                    // Using a Row""",
    "render post-capture filter controls above action row",
)

post_capture_components = root / "feature/postcapture/src/main/java/com/google/jetpackcamera/feature/postcapture/ui/PostCaptureScreenComponents.kt"
replace_once(
    post_capture_components,
    """fun MediaViewer(
    uiState: MediaViewerUiState,
    onLoadVideo: () -> Unit,
    modifier: Modifier = Modifier
) {""",
    """fun MediaViewer(
    uiState: MediaViewerUiState,
    onLoadVideo: () -> Unit,
    photoFilter: com.google.jetpackcamera.feature.postcapture.NexCamPhotoFilter =
        com.google.jetpackcamera.feature.postcapture.NexCamPhotoFilter.OFF,
    modifier: Modifier = Modifier
) {""",
    "MediaViewer photo filter parameter",
)
replace_once(
    post_capture_components,
    """            ImageFromBitmap(modifier, uiState.imageBitmap)""",
    """            ImageFromBitmap(modifier, photoFilter.apply(uiState.imageBitmap))""",
    "render filtered bitmap in post-capture viewer",
)

post_capture_vm = root / "feature/postcapture/src/main/java/com/google/jetpackcamera/feature/postcapture/PostCaptureViewModel.kt"
replace_once(
    post_capture_vm,
    """import android.content.Context
import android.net.Uri""",
    """import android.content.Context
import android.graphics.Bitmap
import android.net.Uri""",
    "filtered photo save Bitmap import",
)
replace_once(
    post_capture_vm,
    """import java.util.concurrent.atomic.AtomicBoolean""",
    """import java.io.File
import java.io.IOException
import java.util.concurrent.atomic.AtomicBoolean""",
    "filtered photo cache file imports",
)
replace_once(
    post_capture_vm,
    """    fun saveCurrentMedia() {
        viewModelScope.launch {
            currentMediaDescriptor?.let {
                saveMedia(it)
            }
        }
    }""",
    """    fun saveCurrentMedia(filteredBitmap: Bitmap? = null) {
        viewModelScope.launch {
            currentMediaDescriptor?.let { descriptor ->
                if (filteredBitmap != null && descriptor is MediaDescriptor.Content.Image) {
                    val temporaryFile = File(
                        context.cacheDir,
                        "nexcam-filter-" + System.nanoTime() + ".jpg"
                    )
                    try {
                        temporaryFile.outputStream().use { output ->
                            if (!filteredBitmap.compress(Bitmap.CompressFormat.JPEG, 96, output)) {
                                throw IOException("Could not encode filtered NexCam photo")
                            }
                        }
                        saveMedia(
                            descriptor.copy(
                                uri = Uri.fromFile(temporaryFile),
                                thumbnail = filteredBitmap,
                                isCached = true
                            )
                        )
                    } catch (exception: Exception) {
                        Log.e(TAG, "Could not save filtered NexCam photo", exception)
                    } finally {
                        temporaryFile.delete()
                    }
                } else {
                    saveMedia(descriptor)
                }
            }
        }
    }""",
    "save filtered photo as separate non-destructive MediaStore copy",
)


# Keep the MediaViewer's existing positional Modifier API source-compatible and
# avoid regenerating a full-resolution filtered bitmap on unrelated recompositions.
replace_once(
    post_capture_components,
    """import androidx.compose.runtime.LaunchedEffect""",
    """import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.remember""",
    "remember filtered photo preview bitmap",
)
replace_once(
    post_capture_components,
    """    onLoadVideo: () -> Unit,
    photoFilter: com.google.jetpackcamera.feature.postcapture.NexCamPhotoFilter =
        com.google.jetpackcamera.feature.postcapture.NexCamPhotoFilter.OFF,
    modifier: Modifier = Modifier
) {""",
    """    onLoadVideo: () -> Unit,
    modifier: Modifier = Modifier,
    photoFilter: com.google.jetpackcamera.feature.postcapture.NexCamPhotoFilter =
        com.google.jetpackcamera.feature.postcapture.NexCamPhotoFilter.OFF
) {""",
    "preserve MediaViewer positional Modifier parameter",
)
replace_once(
    post_capture_components,
    """            ImageFromBitmap(modifier, photoFilter.apply(uiState.imageBitmap))""",
    """            val filteredBitmap = remember(uiState.imageBitmap, photoFilter) {
                photoFilter.apply(uiState.imageBitmap)
            }
            ImageFromBitmap(modifier, filteredBitmap)""",
    "cache filtered preview bitmap between recompositions",
)
replace_once(
    post_capture,
    """NexCamPhotoFilter.entries.forEach { filter ->""",
    """NexCamPhotoFilter.values().forEach { filter ->""",
    "use Kotlin-version-compatible filter enum iteration",
)


# NexCam live viewfinder filters (Android 15+).
live_filter = root / "ui/components/capture/src/main/java/com/google/jetpackcamera/ui/components/capture/NexCamLiveFilter.kt"
live_filter.write_text("""package com.google.jetpackcamera.ui.components.capture

import android.graphics.ColorMatrix
import android.graphics.ColorMatrixColorFilter
import android.graphics.RenderEffect
import androidx.compose.runtime.staticCompositionLocalOf

enum class NexCamLiveFilter(val label: String) {
    BWHC("BWHC"),
    NAT("NAT"),
    VIV("VIV"),
    OFF("OFF");

    fun renderEffect(): RenderEffect? {
        if (this == OFF) return null
        val matrix = ColorMatrix()
        when (this) {
            OFF -> return null
            NAT -> {
                matrix.setSaturation(0.92f)
                matrix.postConcat(ColorMatrix(floatArrayOf(
                    1.04f, 0f, 0f, 0f, 2f,
                    0f, 1.04f, 0f, 0f, 2f,
                    0f, 0f, 1.04f, 0f, 2f,
                    0f, 0f, 0f, 1f, 0f
                )))
            }
            VIV -> {
                matrix.setSaturation(1.28f)
                matrix.postConcat(ColorMatrix(floatArrayOf(
                    1.08f, 0f, 0f, 0f, 0f,
                    0f, 1.08f, 0f, 0f, 0f,
                    0f, 0f, 1.08f, 0f, 0f,
                    0f, 0f, 0f, 1f, 0f
                )))
            }
            BWHC -> {
                // Convert to luminance first, then apply a strong contrast curve.
                val r = 0.2126f * 1.55f
                val g = 0.7152f * 1.55f
                val b = 0.0722f * 1.55f
                val offset = -70.125f
                matrix.set(floatArrayOf(
                    r, g, b, 0f, offset,
                    r, g, b, 0f, offset,
                    r, g, b, 0f, offset,
                    0f, 0f, 0f, 1f, 0f
                ))
            }
        }
        return RenderEffect.createColorFilterEffect(ColorMatrixColorFilter(matrix))
    }
}

val LocalNexCamLiveFilter = staticCompositionLocalOf { NexCamLiveFilter.OFF }
""")

replace_once(
    gradle,
    'applicationId = "com.nexcam.camera"',
    'applicationId = "com.nexcam.camera"\n        minSdk = 35',
    "set NexCam minimum Android version to 15",
)
replace_once(gradle, "minSdk = libs.versions.minSdk.get().toInt()", "", "remove upstream minimum SDK override")

replace_once(
    preview_components,
    """import androidx.compose.ui.graphics.graphicsLayer""",
    """import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.asComposeRenderEffect""",
    "Compose RenderEffect conversion import",
)
replace_once(
    preview_components,
    """    val aspectRatio =
        (previewDisplayUiState.aspectRatioUiState as? AspectRatioUiState.Available)""",
    """    val liveFilterEffect = LocalNexCamLiveFilter.current.renderEffect()?.asComposeRenderEffect()
    val aspectRatio =
        (previewDisplayUiState.aspectRatioUiState as? AspectRatioUiState.Available)""",
    "read selected NexCam live filter effect",
)
replace_once(
    preview_components,
    """.blur(transitionBlur.value.dp)
                            .onSizeChanged { viewfinderSize = it }""",
    """.blur(transitionBlur.value.dp)
                            .graphicsLayer { renderEffect = liveFilterEffect }
                            .onSizeChanged { viewfinderSize = it }""",
    "apply selected color filter to live camera viewfinder",
)

replace_once(
    preview_screen,
    """import androidx.compose.runtime.Composable""",
    """import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.TransformOrigin
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.material3.Button
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.text.font.FontWeight
""",
    "camera filter selector Compose imports",
)
replace_once(
    preview_screen,
    """import com.google.jetpackcamera.ui.components.capture.CaptureScaffoldDefaults""",
    """import com.google.jetpackcamera.ui.components.capture.CaptureScaffoldDefaults
import com.google.jetpackcamera.ui.components.capture.LocalNexCamLiveFilter
import com.google.jetpackcamera.ui.components.capture.NexCamLiveFilter
import com.google.jetpackcamera.model.CaptureMode
import com.google.jetpackcamera.model.DynamicRange
import com.google.jetpackcamera.model.ImageOutputFormat
import com.google.jetpackcamera.ui.uistate.capture.HdrUiState
import com.google.jetpackcamera.ui.uistate.capture.CaptureModeUiState
import com.google.jetpackcamera.ui.uistate.capture.ZoomControlUiState""",
    "camera filter selector imports",
)
replace_once(
    preview_screen,
    """    CaptureScaffold(
        captureUiState = readyStateProvider,""",
    """    var selectedNexCamFilter by remember { mutableStateOf(NexCamLiveFilter.OFF) }
    var showNexCamFilters by remember { mutableStateOf(false) }
    var showNexCamHdrMenu by remember { mutableStateOf(false) }
    val nexCamHaptics = LocalHapticFeedback.current
    val nexCamFilterOptions = NexCamLiveFilter.values()
    CompositionLocalProvider(LocalNexCamLiveFilter provides selectedNexCamFilter) {
    CaptureScaffold(
        captureUiState = readyStateProvider,""",
    "provide active NexCam filter to camera viewfinder",
)
replace_once(
    preview_screen,
    """        overlay = { slotModifier ->
            if (currentDebugUiState is DebugUiState.Enabled) {
                DebugOverlay(
                    modifier = slotModifier,
                    onChangeZoomRatio = { ratio ->
                        setAbsoluteZoom(ratio, LensToZoom.PRIMARY)
                    },
                    debugUiState = currentDebugUiState,
                    {
                        val currentAudioState = audioState.value
                        AmplitudeToggleButton(
                            audioUiState = currentAudioState,
                            onToggleAudio = {
                                viewModel.captureController.setAudioEnabled(
                                    currentAudioState !is AudioUiState.Enabled.On
                                )
                            }
                        )
                    },
                    {
                        PauseResumeToggleButton(
                            onSetPause = viewModel.captureController::setPaused,
                            currentRecordingStateProvider = { videoRecordingState.value }
                        )
                    },
                    debugController = debugController
                )
            }
        }
    )""",
    """        zoomControls = { slotModifier ->
            Box(
                modifier = slotModifier,
                contentAlignment = Alignment.Center
            ) {
                AnimatedVisibility(
                    visible = !showNexCamFilters,
                    enter = fadeIn() + slideInVertically { it / 3 },
                    exit = fadeOut() + slideOutVertically { it / 3 }
                ) {
                    CaptureScaffoldDefaults.ZoomControls(
                        uiState = readyStateProvider().zoomControlUiState,
                        onChangeZoom = { ratio -> animateZoomTo(ratio, LensToZoom.PRIMARY) },
                        modifier = Modifier
                            .fillMaxWidth(0.76f)
                            .graphicsLayer {
                                scaleX = 0.92f
                                scaleY = 0.92f
                                transformOrigin = TransformOrigin(0.5f, 0.5f)
                            }
                    )
                }

                val hdrState = readyStateProvider().hdrUiState
                if (hdrState is HdrUiState.Available && hdrState.isSupported) {
                    Box(
                        modifier = Modifier.align(Alignment.CenterStart)
                    ) {
                        Box(
                            modifier = Modifier
                                .clip(androidx.compose.foundation.shape.RoundedCornerShape(50))
                                .background(Color.Black.copy(alpha = 0.58f))
                                .border(
                                    width = 1.dp,
                                    color = Color.White.copy(alpha = 0.18f),
                                    shape = androidx.compose.foundation.shape.RoundedCornerShape(50)
                                )
                                .clickable {
                                    nexCamHaptics.performHapticFeedback(HapticFeedbackType.LongPress)
                                    showNexCamHdrMenu = true
                                }
                                .padding(horizontal = 9.dp)
                                .height(26.dp),
                            contentAlignment = Alignment.Center
                        ) {
                            Text(
                                "HDR",
                                fontSize = 9.sp,
                                color = if (showNexCamHdrMenu) Color.Red else Color.White
                            )
                        }
                        DropdownMenu(
                            expanded = showNexCamHdrMenu,
                            onDismissRequest = { showNexCamHdrMenu = false }
                        ) {
                            DropdownMenuItem(
                                text = { Text("OFF") },
                                onClick = {
                                    val mode = (readyStateProvider().quickSettingsUiState as? com.google.jetpackcamera.ui.uistate.capture.compound.QuickSettingsUiState.Available)
                                        ?.captureModeUiState as? CaptureModeUiState.Available
                                    when (mode?.selectedCaptureMode) {
                                        CaptureMode.IMAGE_ONLY -> viewModel.quickSettingsController.setImageFormat(ImageOutputFormat.JPEG)
                                        CaptureMode.VIDEO_ONLY -> viewModel.quickSettingsController.setDynamicRange(DynamicRange.SDR)
                                        else -> Unit
                                    }
                                    showNexCamHdrMenu = false
                                }
                            )
                            DropdownMenuItem(
                                text = { Text("HDR") },
                                onClick = {
                                    val mode = (readyStateProvider().quickSettingsUiState as? com.google.jetpackcamera.ui.uistate.capture.compound.QuickSettingsUiState.Available)
                                        ?.captureModeUiState as? CaptureModeUiState.Available
                                    when (mode?.selectedCaptureMode) {
                                        CaptureMode.IMAGE_ONLY -> viewModel.quickSettingsController.setImageFormat(ImageOutputFormat.JPEG_ULTRA_HDR)
                                        CaptureMode.VIDEO_ONLY -> viewModel.quickSettingsController.setDynamicRange(DynamicRange.HLG10)
                                        else -> Unit
                                    }
                                    showNexCamHdrMenu = false
                                }
                            )
                        }
                    }
                }

                AnimatedVisibility(
                    visible = showNexCamFilters,
                    modifier = Modifier
                        .align(Alignment.TopCenter)
                        .offset(y = (-38).dp)
                        .fillMaxWidth(0.82f)
                        .clip(androidx.compose.foundation.shape.RoundedCornerShape(18.dp))
                        .background(Color.Black.copy(alpha = 0.62f))
                        .border(
                            1.dp,
                            Color.White.copy(alpha = 0.16f),
                            androidx.compose.foundation.shape.RoundedCornerShape(18.dp)
                        )
                        .padding(horizontal = 7.dp, vertical = 5.dp),
                    enter = fadeIn() + slideInVertically { it / 2 },
                    exit = fadeOut() + slideOutVertically { it / 2 }
                ) {
                    Row(
                        horizontalArrangement = androidx.compose.foundation.layout.Arrangement.SpaceEvenly,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        nexCamFilterOptions.forEach { filter ->
                            Column(
                                modifier = Modifier
                                    .weight(1f)
                                    .clip(androidx.compose.foundation.shape.RoundedCornerShape(11.dp))
                                    .background(
                                        if (selectedNexCamFilter == filter) {
                                            Color.White.copy(alpha = 0.11f)
                                        } else {
                                            Color.Transparent
                                        }
                                    )
                                    .clickable {
                                        nexCamHaptics.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                                        selectedNexCamFilter = filter
                                        showNexCamFilters = false
                                    }
                                    .padding(vertical = 7.dp),
                                horizontalAlignment = Alignment.CenterHorizontally,
                                verticalArrangement = androidx.compose.foundation.layout.Arrangement.Center
                            ) {
                                Text(
                                    text = filter.label,
                                    fontSize = 10.sp,
                                    letterSpacing = 1.1.sp,
                                    color = if (selectedNexCamFilter == filter) {
                                        Color.White
                                    } else {
                                        Color.White.copy(alpha = 0.62f)
                                    }
                                )
                                Box(
                                    modifier = Modifier
                                        .padding(top = 4.dp)
                                        .width(5.dp)
                                        .height(2.dp)
                                        .clip(androidx.compose.foundation.shape.RoundedCornerShape(2.dp))
                                        .background(
                                            if (selectedNexCamFilter == filter) Color(0xFFE53935)
                                            else Color.Transparent
                                        )
                                )
                            }
                        }
                    }
                }

                Box(
                    modifier = Modifier
                        .align(Alignment.CenterEnd)
                        .clip(androidx.compose.foundation.shape.RoundedCornerShape(50))
                        .background(Color.Black.copy(alpha = 0.58f))
                        .border(
                            width = 1.dp,
                            color = Color.White.copy(alpha = 0.18f),
                            shape = androidx.compose.foundation.shape.RoundedCornerShape(50)
                        )
                        .clickable {
                            nexCamHaptics.performHapticFeedback(HapticFeedbackType.LongPress)
                            showNexCamFilters = !showNexCamFilters
                        }
                        .padding(horizontal = 8.dp)
                        .height(26.dp),
                    contentAlignment = Alignment.Center
                ) {
                    Text(
                        "LOOKS",
                        fontSize = 9.sp,
                        letterSpacing = 1.2.sp,
                        color = if (showNexCamFilters) Color(0xFFE53935) else Color.White
                    )
                }
            }
        },
        overlay = { slotModifier ->
            if (currentDebugUiState is DebugUiState.Enabled) {
                DebugOverlay(
                    modifier = slotModifier,
                    onChangeZoomRatio = { ratio ->
                        setAbsoluteZoom(ratio, LensToZoom.PRIMARY)
                    },
                    debugUiState = currentDebugUiState,
                    {
                        val currentAudioState = audioState.value
                        AmplitudeToggleButton(
                            audioUiState = currentAudioState,
                            onToggleAudio = {
                                viewModel.captureController.setAudioEnabled(
                                    currentAudioState !is AudioUiState.Enabled.On
                                )
                            }
                        )
                    },
                    {
                        PauseResumeToggleButton(
                            onSetPause = viewModel.captureController::setPaused,
                            currentRecordingStateProvider = { videoRecordingState.value }
                        )
                    },
                    debugController = debugController
                )
            }
        }
    )
    }""",
    "place filter selector directly above the native zoom controls",
)

# Give the camera a restrained Leica-inspired identity bar and use the camera's
# actual supported zoom stops as tactile focal-length selectors.
replace_once(
    preview_screen,
    """        zoomControls = { slotModifier ->""",
    """        topBar = { slotModifier ->
            Row(
                modifier = slotModifier
                    .fillMaxWidth()
                    .padding(horizontal = 16.dp, vertical = 5.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = "cam.eo",
                    fontSize = 12.sp,
                    fontWeight = FontWeight.SemiBold,
                    letterSpacing = 2.4.sp,
                    color = Color.White
                )
                Box(
                    modifier = Modifier
                        .padding(start = 5.dp)
                        .width(4.dp)
                        .height(4.dp)
                        .clip(androidx.compose.foundation.shape.CircleShape)
                        .background(Color(0xFFE53935))
                )
                Spacer(Modifier.weight(1f))
                CaptureScaffoldDefaults.TopBar(
                    uiState = readyStateProvider,
                    modifier = Modifier.weight(1f),
                    orientation = orientation
                )
            }
        },
        zoomControls = { slotModifier ->""",
    "cam.eo identity top bar and native status indicators",
)
replace_once(
    preview_screen,
    """                    CaptureScaffoldDefaults.ZoomControls(
                        uiState = readyStateProvider().zoomControlUiState,
                        onChangeZoom = { ratio -> animateZoomTo(ratio, LensToZoom.PRIMARY) },
                        modifier = Modifier
                            .fillMaxWidth(0.76f)
                            .graphicsLayer {
                                scaleX = 0.92f
                                scaleY = 0.92f
                                transformOrigin = TransformOrigin(0.5f, 0.5f)
                            }
                    )""",
    """                    val zoomUiState = readyStateProvider().zoomControlUiState
                    if (zoomUiState is ZoomControlUiState.Enabled) {
                        val activeZoom = zoomUiState.animatingToValue
                            ?: zoomUiState.primarySettingZoomRatio
                            ?: zoomUiState.primaryZoomRatio
                            ?: zoomUiState.initialZoomRatio
                            ?: 1f
                        Row(
                            horizontalArrangement = androidx.compose.foundation.layout.Arrangement.spacedBy(8.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            zoomUiState.zoomLevels.forEach { ratio ->
                                val isSelected = kotlin.math.abs(activeZoom - ratio) < 0.04f
                                Box(
                                    modifier = Modifier
                                        .widthIn(min = 42.dp)
                                        .height(38.dp)
                                        .clip(androidx.compose.foundation.shape.CircleShape)
                                        .background(
                                            if (isSelected) Color.White.copy(alpha = 0.20f)
                                            else Color.Transparent
                                        )
                                        .clickable {
                                            nexCamHaptics.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                                            animateZoomTo(ratio, LensToZoom.PRIMARY)
                                        }
                                        .padding(horizontal = 9.dp, vertical = 7.dp),
                                    contentAlignment = Alignment.Center
                                ) {
                                    Text(
                                        text = if (ratio == ratio.toInt().toFloat()) {
                                            "${ratio.toInt()}x"
                                        } else {
                                            "${ratio}x"
                                        },
                                        fontSize = if (isSelected) 13.sp else 12.sp,
                                        fontWeight = if (isSelected) FontWeight.SemiBold else FontWeight.Medium,
                                        color = if (isSelected) Color.White else Color.White.copy(alpha = 0.82f)
                                    )
                                }
                            }
                        }
                    } else {
                        CaptureScaffoldDefaults.ZoomControls(
                            uiState = zoomUiState,
                            onChangeZoom = { ratio -> animateZoomTo(ratio, LensToZoom.PRIMARY) },
                            modifier = Modifier
                                .fillMaxWidth(0.76f)
                                .graphicsLayer {
                                    scaleX = 0.92f
                                    scaleY = 0.92f
                                    transformOrigin = TransformOrigin(0.5f, 0.5f)
                                }
                        )
                    }""",
    "native camera zoom stops as Leica-inspired focal length selector",
)


# Keep the Photo / Night / Portrait carousel present while the camera's first
# lens-capability query is still loading. It is displayed disabled until the
# active lens reports its real supported modes, avoiding premature selection.
submode_adapter = root / "ui/uistateadapter/capture/src/main/java/com/google/jetpackcamera/ui/uistateadapter/capture/CaptureSubModeUiStateAdapter.kt"
replace_once(
    submode_adapter,
    """    val currentLensConstraints = systemConstraints.forCurrentLens(cameraAppSettings)
        ?: return CaptureSubModeUiState.Unavailable

    val parentCaptureMode = cameraAppSettings.captureMode""",
    """    val parentCaptureMode = cameraAppSettings.captureMode
    val currentLensConstraints = systemConstraints.forCurrentLens(cameraAppSettings) ?: run {
        val loadingDescriptors = systemConstraints.captureSubModeDescriptors.values
            .filter { it.parentCaptureMode == parentCaptureMode }
            .filter { descriptor ->
                val subModePolicy = systemConstraints.captureSubModePolicies[descriptor.id]
                if (cameraFeaturePolicy != null && subModePolicy != null) {
                    cameraFeaturePolicy.isCompatibleWith(subModePolicy)
                } else {
                    true
                }
            }
        if (loadingDescriptors.isEmpty()) {
            return CaptureSubModeUiState.Unavailable
        }
        val loadingDefaultLabelResId = when (parentCaptureMode) {
            CaptureMode.STANDARD -> R.string.capture_mode_standard_default
            CaptureMode.IMAGE_ONLY -> R.string.capture_mode_photo_default
            CaptureMode.VIDEO_ONLY -> R.string.capture_mode_video_default
        }
        val loadingDefaultDescriptor = CaptureSubModeDescriptor(
            id = CaptureSubModeId.DEFAULT,
            parentCaptureMode = parentCaptureMode,
            labelResId = loadingDefaultLabelResId,
            sortOrder = 0
        )
        val loadingOptions = (loadingDescriptors + loadingDefaultDescriptor)
            .sortedWith(compareBy<CaptureSubModeDescriptor> { it.sortOrder }.thenBy { it.id.value })
            .map { descriptor ->
                SingleSelectableUiState.SelectableUi(
                    CaptureSubModeOption(
                        id = descriptor.id,
                        labelResId = descriptor.labelResId
                    )
                )
            }
        val loadingSelectedId = if (
            loadingDescriptors.any { it.id == cameraAppSettings.captureSubModeId }
        ) {
            cameraAppSettings.captureSubModeId
        } else {
            CaptureSubModeId.DEFAULT
        }
        return CaptureSubModeUiState.Available(
            selectedSubMode = loadingSelectedId,
            availableSubModes = loadingOptions,
            isEnabled = false
        )
    }""",
    "show camera mode carousel while initial lens capabilities load",
)

print("Prepared NexCam: Android 15 minimum and live viewfinder filters OFF/NAT/VIV/BWHC.")

# NexCam Portrait mode: native CameraX Bokeh extension on supported cameras.
# f/4.0 is a creative-look label; Android cannot change the physical lens aperture.
portrait_key = root / "core/camera/portrait/src/main/java/com/google/jetpackcamera/core/camera/portrait/PortraitCaptureSubModeKey.kt"
portrait_key.parent.mkdir(parents=True, exist_ok=True)
portrait_key.write_text("""package com.google.jetpackcamera.core.camera.portrait

import com.google.jetpackcamera.core.camera.submode.CaptureSubModeFeatureKey
import com.google.jetpackcamera.model.CaptureSubModeId

val PORTRAIT_SUB_MODE_ID = CaptureSubModeId("portrait")

object PortraitCaptureSubModeKey : CaptureSubModeFeatureKey {
    override val id = PORTRAIT_SUB_MODE_ID
}
""")

portrait_provider = root / "core/camera/portrait/src/main/java/com/google/jetpackcamera/core/camera/portrait/PortraitCaptureSubModeProvider.kt"
portrait_provider.write_text("""package com.google.jetpackcamera.core.camera.portrait

import android.content.Context
import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraMetadata
import android.os.Build
import android.util.Log
import androidx.camera.camera2.interop.Camera2CameraInfo
import androidx.camera.camera2.interop.ExperimentalCamera2Interop
import androidx.camera.core.CameraInfo
import androidx.camera.extensions.ExtensionMode
import androidx.camera.extensions.ExtensionsManager
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.concurrent.futures.await
import com.google.jetpackcamera.core.camera.submode.CameraSessionBinding
import com.google.jetpackcamera.core.camera.submode.CaptureSubModeProvider
import com.google.jetpackcamera.model.CaptureMode
import com.google.jetpackcamera.model.CaptureSubModeDescriptor
import com.google.jetpackcamera.model.ExternalCaptureMode
import com.google.jetpackcamera.settings.model.CameraAppSettings
import com.google.jetpackcamera.settings.model.CameraSystemConstraints
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock

private const val TAG = "NexCamPortrait"

class PortraitCaptureSubModeProvider(
    private val applicationContext: Context
) : CaptureSubModeProvider {
    private val mutex = Mutex()
    private var cachedExtensionsManager: ExtensionsManager? = null

    override val descriptor = CaptureSubModeDescriptor(
        id = PORTRAIT_SUB_MODE_ID,
        parentCaptureMode = CaptureMode.IMAGE_ONLY,
        labelResId = R.string.capture_mode_portrait,
        sortOrder = 10
    )

    override val maxInFlightCaptures = 1

    private suspend fun extensionsManager(
        cameraProvider: ProcessCameraProvider
    ): ExtensionsManager = mutex.withLock {
        cachedExtensionsManager ?: ExtensionsManager
            .getInstanceAsync(applicationContext, cameraProvider)
            .await()
            .also { cachedExtensionsManager = it }
    }

    @OptIn(ExperimentalCamera2Interop::class)
    private fun supportsHalBokeh(cameraInfo: CameraInfo): Boolean {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.R) return false
        return try {
            Camera2CameraInfo.from(cameraInfo)
                .getCameraCharacteristic(
                    CameraCharacteristics.CONTROL_AVAILABLE_EXTENDED_SCENE_MODE_CAPABILITIES
                )
                ?.any {
                    it.mode == CameraMetadata.CONTROL_EXTENDED_SCENE_MODE_BOKEH_STILL_CAPTURE
                } == true
        } catch (exception: Exception) {
            Log.i(TAG, "Camera2 HAL does not expose extended-scene Bokeh", exception)
            false
        }
    }

    @OptIn(ExperimentalCamera2Interop::class)
    private fun supportsHalPortraitScene(cameraInfo: CameraInfo): Boolean {
        return try {
            Camera2CameraInfo.from(cameraInfo)
                .getCameraCharacteristic(CameraCharacteristics.CONTROL_AVAILABLE_SCENE_MODES)
                ?.contains(CameraMetadata.CONTROL_SCENE_MODE_PORTRAIT) == true
        } catch (exception: Exception) {
            Log.i(TAG, "Camera2 HAL does not expose the Portrait scene mode", exception)
            false
        }
    }

    private fun supportsHalPortrait(cameraInfo: CameraInfo): Boolean =
        supportsHalBokeh(cameraInfo) || supportsHalPortraitScene(cameraInfo)

    override fun camera2ExtendedSceneMode(cameraInfo: CameraInfo): Int? =
        if (supportsHalBokeh(cameraInfo)) {
            CameraMetadata.CONTROL_EXTENDED_SCENE_MODE_BOKEH_STILL_CAPTURE
        } else {
            null
        }

    override fun camera2SceneMode(cameraInfo: CameraInfo): Int? =
        if (!supportsHalBokeh(cameraInfo) && supportsHalPortraitScene(cameraInfo)) {
            CameraMetadata.CONTROL_SCENE_MODE_PORTRAIT
        } else {
            null
        }

    override suspend fun isSupported(
        context: Context,
        cameraProvider: ProcessCameraProvider,
        cameraInfo: CameraInfo
    ): Boolean {
        if (supportsHalPortrait(cameraInfo)) return true
        return try {
            extensionsManager(cameraProvider)
                .isExtensionAvailable(cameraInfo.cameraSelector, ExtensionMode.BOKEH)
        } catch (exception: CancellationException) {
            throw exception
        } catch (exception: Exception) {
            Log.i(TAG, "Portrait Bokeh unavailable through Camera2 HAL and CameraX Extensions", exception)
            false
        }
    }

    override fun isCompatibleWith(
        settings: CameraAppSettings,
        systemConstraints: CameraSystemConstraints,
        externalCaptureMode: ExternalCaptureMode
    ): Boolean = super.isCompatibleWith(settings, systemConstraints, externalCaptureMode) &&
        externalCaptureMode != ExternalCaptureMode.VideoCapture

    override val sessionBinding = CameraSessionBinding.SingleCamera {
            cameraProvider, baseSelector ->
        val baseCameraInfo = cameraProvider.getCameraInfo(baseSelector)
        if (supportsHalPortrait(baseCameraInfo)) {
            // Use the standard Camera2 request path so the device HAL performs native Bokeh.
            baseSelector
        } else {
            val manager = extensionsManager(cameraProvider)
            check(manager.isExtensionAvailable(baseSelector, ExtensionMode.BOKEH)) {
                "Portrait Bokeh is unavailable through both Camera2 HAL and CameraX Extensions"
            }
            @Suppress("DEPRECATION")
            manager.getExtensionEnabledCameraSelector(baseSelector, ExtensionMode.BOKEH)
        }
    }
}
""")


# Add an optional Camera2 HAL extended-scene request hook to capture sub-modes.
capture_sub_mode_provider = root / "core/camera/src/main/java/com/google/jetpackcamera/core/camera/submode/CaptureSubModeProvider.kt"
replace_once(
    capture_sub_mode_provider,
    """    /**
     * Returns true if this sub-mode is supported on the given [cameraInfo] / [cameraProvider].
     */
    suspend fun isSupported(""",
    """    /**
     * Optional Camera2 extended-scene mode to apply to the active camera session.
     * Return a value only when the current camera advertises that mode through HAL metadata.
     */
    fun camera2ExtendedSceneMode(cameraInfo: CameraInfo): Int? = null

    /** Optional standard Camera2 scene mode (for example, PORTRAIT) advertised by HAL. */
    fun camera2SceneMode(cameraInfo: CameraInfo): Int? = null

    /**
     * Returns true if this sub-mode is supported on the given [cameraInfo] / [cameraProvider].
     */
    suspend fun isSupported(""",
    "CaptureSubModeProvider optional Camera2 mode hook",
)

camera_session = root / "core/camera/src/main/java/com/google/jetpackcamera/core/camera/CameraSession.kt"
replace_once(
    camera_session,
    """    val camera2OptionsBuilder = CaptureRequestOptions.Builder()
    updateCamera2RequestOptions(""",
    """    val activeSubModeProvider = sessionSettings?.activeCaptureSubMode?.let { subModeKey ->
        captureSubModeProviders[subModeKey]
    }
    val activeHalExtendedSceneMode =
        activeSubModeProvider?.camera2ExtendedSceneMode(camera.cameraInfo)
    val activeHalSceneMode = activeSubModeProvider?.camera2SceneMode(camera.cameraInfo)

    val camera2OptionsBuilder = CaptureRequestOptions.Builder()
    updateCamera2RequestOptions(""",
    "resolve Portrait HAL modes in CameraSessionContext",
)
camera_session_source = camera_session.read_text()
call_pattern = re.compile(r"(?m)^([ \t]*)sessionSettings,\n\1camera2OptionsBuilder\n([ \t]*)\)")
def add_portrait_hal_args(match):
    indent, closing_indent = match.groups()
    return (
        f"{indent}sessionSettings,\n"
        f"{indent}activeHalExtendedSceneMode,\n"
        f"{indent}activeHalSceneMode,\n"
        f"{indent}camera2OptionsBuilder\n"
        f"{closing_indent})"
    )
camera_session_source, call_count = call_pattern.subn(
    add_portrait_hal_args, camera_session_source
)
if call_count != 2:
    raise SystemExit(
        f"Expected two Camera2 request helper call sites with indentation-aware matching, found {call_count}"
    )
camera_session.write_text(camera_session_source)
replace_once(
    camera_session,
    """    sessionSettings: PerpetualSessionSettings.SingleCamera?,
    optionsBuilder: CaptureRequestOptions.Builder
) {""",
    """    sessionSettings: PerpetualSessionSettings.SingleCamera?,
    extendedSceneMode: Int?,
    standardSceneMode: Int?,
    optionsBuilder: CaptureRequestOptions.Builder
) {""",
    "pass HAL Portrait modes into Camera2 request helper",
)
replace_once(
    camera_session,
    """    if (needsUpdate) {
        Camera2CameraControl.from(camera.cameraControl)""",
    """    if (prevTransientSettings == null && extendedSceneMode != null) {
        optionsBuilder.setCaptureRequestOption(
            CaptureRequest.CONTROL_MODE,
            CameraMetadata.CONTROL_MODE_USE_EXTENDED_SCENE_MODE
        )
        optionsBuilder.setCaptureRequestOption(
            CaptureRequest.CONTROL_EXTENDED_SCENE_MODE,
            extendedSceneMode
        )
        needsUpdate = true
    } else if (prevTransientSettings == null && standardSceneMode != null) {
        optionsBuilder.setCaptureRequestOption(
            CaptureRequest.CONTROL_MODE,
            CameraMetadata.CONTROL_MODE_USE_SCENE_MODE
        )
        optionsBuilder.setCaptureRequestOption(
            CaptureRequest.CONTROL_SCENE_MODE,
            standardSceneMode
        )
        needsUpdate = true
    }

    if (needsUpdate) {
        Camera2CameraControl.from(camera.cameraControl)""",
    "CameraSession HAL extended-scene request options",
)

(root / "core/camera/portrait/src/main/res/values").mkdir(parents=True, exist_ok=True)
(root / "core/camera/portrait/src/main/res/values/strings.xml").write_text(
    '<resources><string name="capture_mode_portrait">Potrait</string></resources>\n'
)
(root / "core/camera/portrait/build.gradle.kts").write_text("""plugins {
    alias(libs.plugins.android.library)
}
android {
    namespace = "com.google.jetpackcamera.core.camera.portrait"
    compileSdk {
        version = release(libs.versions.compileSdk.get().toInt()) {
            minorApiLevel = libs.versions.compileSdkMinor.get().toInt()
        }
    }
    defaultConfig { minSdk = libs.versions.minSdk.get().toInt() }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlin { jvmToolchain(17) }
}
dependencies {
    implementation(project(":core:camera"))
    implementation(project(":core:model"))
    implementation(project(":core:settings"))
    implementation(libs.camera.core)
    implementation(libs.camera.camera2)
    implementation(libs.camera.lifecycle)
    implementation(libs.camera.extensions)
    implementation(libs.futures.ktx)
    implementation(libs.kotlinx.coroutines.core)
}
""")
(root / "core/camera/portrait/portrait-di").mkdir(parents=True, exist_ok=True)
(root / "core/camera/portrait/portrait-di/build.gradle.kts").write_text("""plugins {
    alias(libs.plugins.android.library)
    alias(libs.plugins.android.legacy.kapt)
    alias(libs.plugins.dagger.hilt.android)
}
android {
    namespace = "com.google.jetpackcamera.core.camera.portrait.di"
    compileSdk {
        version = release(libs.versions.compileSdk.get().toInt()) {
            minorApiLevel = libs.versions.compileSdkMinor.get().toInt()
        }
    }
    defaultConfig { minSdk = libs.versions.minSdk.get().toInt() }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlin { jvmToolchain(17) }
}
dependencies {
    implementation(project(":core:camera"))
    implementation(project(":core:camera:portrait"))
    implementation(project(":core:model"))
    implementation(project(":data:camera"))
    implementation(libs.dagger.hilt.android)
    kapt(libs.dagger.hilt.compiler)
}
kapt { correctErrorTypes = true }
""")
di = root / "core/camera/portrait/portrait-di/src/main/java/com/google/jetpackcamera/core/camera/portrait/di/PortraitCaptureSubModeModule.kt"
di.parent.mkdir(parents=True, exist_ok=True)
di.write_text("""package com.google.jetpackcamera.core.camera.portrait.di

import android.content.Context
import com.google.jetpackcamera.core.camera.portrait.PortraitCaptureSubModeKey
import com.google.jetpackcamera.core.camera.portrait.PortraitCaptureSubModeProvider
import com.google.jetpackcamera.core.camera.submode.CaptureSubModeFeatureKey
import com.google.jetpackcamera.core.camera.submode.CaptureSubModeProvider
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.android.qualifiers.ApplicationContext
import dagger.hilt.components.SingletonComponent
import dagger.multibindings.IntoSet
import java.util.AbstractMap
import javax.inject.Provider

@Module
@InstallIn(SingletonComponent::class)
internal object PortraitCaptureSubModeModule {
    @Provides
    @IntoSet
    fun providePortraitCaptureSubModeEntry(
        @ApplicationContext context: Context
    ): Map.Entry<
        CaptureSubModeFeatureKey,
        @JvmSuppressWildcards Provider<CaptureSubModeProvider>
        > = AbstractMap.SimpleImmutableEntry(
            PortraitCaptureSubModeKey,
            Provider { PortraitCaptureSubModeProvider(context) }
        )
}
""")

replace_once(settings, 'include(":core:camera:auto:auto-di")', 'include(":core:camera:auto:auto-di")\ninclude(":core:camera:portrait")\ninclude(":core:camera:portrait:portrait-di")', "register Portrait CameraX Bokeh modules")
replace_once(gradle, 'implementation(project(":core:camera:auto:auto-di"))', 'implementation(project(":core:camera:auto:auto-di"))\n    implementation(project(":core:camera:portrait:portrait-di"))', "wire Portrait Bokeh sub-mode into app")
print("Prepared NexCam: Portrait CameraX Bokeh mode (only exposed on supported cameras).")


# Refine the complete camera top toolbar into a single restrained Leica-style glass surface.
# Keep the upstream status controls and their actions intact; only improve their shared
# container, spacing, and hierarchy so the bar reads as one coherent camera instrument.
replace_once(
    preview_screen,
    """                modifier = slotModifier
                    .fillMaxWidth()
                    .padding(horizontal = 16.dp, vertical = 5.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = "cam.eo",
                    fontSize = 12.sp,
                    fontWeight = FontWeight.SemiBold,
                    letterSpacing = 2.4.sp,""",
    """                modifier = slotModifier
                    .fillMaxWidth()
                    .offset(y = 28.dp)
                    .padding(horizontal = 12.dp, vertical = 5.dp)
                    .clip(androidx.compose.foundation.shape.RoundedCornerShape(18.dp))
                    .background(
                        Brush.horizontalGradient(
                            listOf(
                                Color(0xE61B1B1B),
                                Color(0xCC101010),
                                Color(0xB30A0A0A)
                            )
                        )
                    )
                    .border(
                        width = 1.dp,
                        color = Color.White.copy(alpha = 0.16f),
                        shape = androidx.compose.foundation.shape.RoundedCornerShape(18.dp)
                    )
                    .padding(horizontal = 13.dp, vertical = 7.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = "cam.eo",
                    fontSize = 12.sp,
                    fontWeight = FontWeight.SemiBold,
                    letterSpacing = 1.9.sp,""",
    "unified glass-style top toolbar with refined brand spacing",
)

print("Prepared cam.eo: unified glass-style camera top toolbar.")


# Give the settings area the same restrained dark, camera-instrument language as the
# live preview. Keep all upstream setting state, controls, dialogs, and accessibility intact.
settings_screen = root / "feature/settings/src/main/java/com/google/jetpackcamera/settings/SettingsScreen.kt"
replace_once(
    settings_screen,
    """import androidx.compose.ui.input.nestedscroll.nestedScroll""",
    """import androidx.compose.ui.input.nestedscroll.nestedScroll
import androidx.compose.ui.graphics.Color""",
    "SettingsScreen dark palette import"
)
replace_once(
    settings_screen,
    """                            modifier = pageSemantics
                                .fillMaxSize()
                                .background(color = MaterialTheme.colorScheme.background)
                                .verticalScroll(settingsScrollState)""",
    """                            modifier = pageSemantics
                                .fillMaxSize()
                                .background(color = Color(0xFF090909))
                                .verticalScroll(settingsScrollState)""",
    "cam.eo dark settings canvas"
)

settings_components = root / "feature/settings/src/main/java/com/google/jetpackcamera/settings/ui/SettingsComponents.kt"
replace_once(
    settings_components,
    """import androidx.compose.foundation.clickable""",
    """import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.shape.RoundedCornerShape""",
    "settings rounded-card shape import"
)
replace_once(
    settings_components,
    """import androidx.compose.foundation.layout.Column""",
    """import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues""",
    "settings card content padding import"
)
replace_once(
    settings_components,
    """import androidx.compose.material3.ListItem""",
    """import androidx.compose.material3.ListItem
import androidx.compose.material3.ListItemDefaults""",
    "settings transparent list item colors import"
)
replace_once(
    settings_components,
    """import androidx.compose.material3.TopAppBar
""",
    """import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
""",
    "settings top bar colors import"
)
replace_once(
    settings_components,
    """import androidx.compose.ui.Alignment""",
    """import androidx.compose.ui.Alignment
import androidx.compose.ui.draw.clip""",
    "settings clip modifier import"
)
replace_once(
    settings_components,
    """import androidx.compose.ui.text.font.FontStyle""",
    """import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight""",
    "settings typography weight import"
)
replace_once(
    settings_components,
    """        title = {
            // Fades between titles when the page under the app bar changes.
            Crossfade(targetState = title, label = "SettingsPageHeaderTitle") { Text(it) }
        },""",
    """        title = {
            // Fades between titles when the page under the app bar changes.
            Crossfade(targetState = title, label = "SettingsPageHeaderTitle") {
                Text(
                    text = it,
                    fontSize = 20.sp,
                    fontWeight = FontWeight.SemiBold,
                    letterSpacing = 0.2.sp
                )
            }
        },""",
    "cam.eo settings header typography"
)
replace_once(
    settings_components,
    """        scrollBehavior = scrollBehavior
    )
}

@Composable
fun SectionHeader""",
    """        colors = TopAppBarDefaults.topAppBarColors(
            containerColor = Color(0xFF171717),
            titleContentColor = Color.White,
            navigationIconContentColor = Color.White
        ),
        scrollBehavior = scrollBehavior
    )
}

@Composable
fun SectionHeader""",
    "cam.eo settings header dark surface"
)
replace_once(
    settings_components,
    """        modifier = modifier
            .padding(start = 20.dp, top = 10.dp)
            // Lets screen readers navigate between sections by heading.
            .semantics { heading() },
        text = title,
        color = MaterialTheme.colorScheme.primary,
        fontSize = 18.sp""",
    """        modifier = modifier
            .padding(start = 22.dp, top = 22.dp, bottom = 8.dp)
            // Lets screen readers navigate between sections by heading.
            .semantics { heading() },
        text = title.uppercase(),
        color = Color(0xFFD7B56D),
        fontSize = 12.sp,
        fontWeight = FontWeight.SemiBold,
        letterSpacing = 1.6.sp""",
    "cam.eo Leica-inspired section labels"
)
replace_once(
    settings_components,
    """    ListItem(
        modifier = modifier,
        headlineContent = {""",
    """    ListItem(
        modifier = Modifier
            .padding(horizontal = 14.dp, vertical = 4.dp)
            .clip(RoundedCornerShape(16.dp))
            .background(Color(0xFF171717))
            .then(modifier),
        colors = ListItemDefaults.colors(containerColor = Color.Transparent),
        contentPadding = PaddingValues(horizontal = 16.dp, vertical = 10.dp),
        headlineContent = {""",
    "cam.eo rounded settings control cards"
)

print("Prepared cam.eo: Leica-inspired dark settings surface and grouped control cards.")
