package com.eo.cam

import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraManager
import android.os.Build
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    private val channelName = "cam_eo/camera2"

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, channelName)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "getCameraCapabilities" -> {
                        val cameraId = call.argument<String>("cameraId")
                        result.success(getCameraCapabilities(cameraId))
                    }
                    else -> result.notImplemented()
                }
            }
    }

    private fun getCameraCapabilities(requestedId: String?): Map<String, Any?> {
        val manager = getSystemService(CAMERA_SERVICE) as CameraManager
        val id = requestedId ?: manager.cameraIdList.firstOrNull()
        if (id == null) return mapOf("available" to false)
        return try {
            val characteristics = manager.getCameraCharacteristics(id)
            val iso = characteristics.get(CameraCharacteristics.SENSOR_INFO_SENSITIVITY_RANGE)
            val exposure = characteristics.get(CameraCharacteristics.SENSOR_INFO_EXPOSURE_TIME_RANGE)
            val focus = characteristics.get(CameraCharacteristics.LENS_INFO_MINIMUM_FOCUS_DISTANCE)
            val focalLengths = characteristics.get(CameraCharacteristics.LENS_INFO_AVAILABLE_FOCAL_LENGTHS)
            val apertures = characteristics.get(CameraCharacteristics.LENS_INFO_AVAILABLE_APERTURES)
            val capabilities = characteristics.get(CameraCharacteristics.REQUEST_AVAILABLE_CAPABILITIES)
            val raw = capabilities?.contains(CameraCharacteristics.REQUEST_AVAILABLE_CAPABILITIES_RAW) == true
            mapOf(
                "available" to true,
                "cameraId" to id,
                "hardwareLevel" to characteristics.get(CameraCharacteristics.INFO_SUPPORTED_HARDWARE_LEVEL),
                "manualSensor" to (capabilities?.contains(CameraCharacteristics.REQUEST_AVAILABLE_CAPABILITIES_MANUAL_SENSOR) == true),
                "raw" to raw,
                "isoMin" to iso?.lower,
                "isoMax" to iso?.upper,
                "exposureMinNs" to exposure?.lower,
                "exposureMaxNs" to exposure?.upper,
                "minimumFocusDistance" to focus?.toDouble(),
                "focalLengthsMm" to focalLengths?.map { it.toDouble() },
                "apertures" to apertures?.map { it.toDouble() },
                "androidVersion" to Build.VERSION.SDK_INT
            )
        } catch (error: Exception) {
            mapOf("available" to false, "error" to (error.message ?: "Camera2 query failed"))
        }
    }
}
