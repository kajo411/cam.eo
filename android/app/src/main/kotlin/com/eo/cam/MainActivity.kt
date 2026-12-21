package com.eo.cam

import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraManager
import androidx.exifinterface.media.ExifInterface
import android.os.Build
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    private val channelName = "cam_eo/camera2"
    private var proSession: ProCamera2Session? = null

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, channelName)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "getCameraCapabilities" -> {
                        val cameraId = call.argument<String>("cameraId")
                        result.success(getCameraCapabilities(cameraId))
                    }
                    "startProPreview" -> {
                        try {
                            proSession?.close()
                            val session = ProCamera2Session(this, flutterEngine.renderer)
                            proSession = session
                            val cameraId = call.argument<String>("cameraId") ?: cameraManagerDefaultId()
                            val width = call.argument<Int>("width") ?: 1920
                            val height = call.argument<Int>("height") ?: 1080
                            result.success(session.start(cameraId, width, height))
                        } catch (error: Exception) {
                            proSession?.close()
                            proSession = null
                            result.error("PRO_START_FAILED", error.message, null)
                        }
                    }
                    "setProManualSettings" -> {
                        val settings = call.arguments as? Map<*, *> ?: emptyMap<Any, Any>()
                        proSession?.setManualSettings(settings)
                        result.success(true)
                    }
                    "captureProJpeg" -> {
                        val session = proSession
                        if (session == null) result.error("PRO_NOT_READY", "Pro camera is not running.", null)
                        else session.captureJpeg(result)
                    }
                    "captureProRaw" -> {
                        val session = proSession
                        if (session == null) result.error("PRO_NOT_READY", "Pro camera is not running.", null)
                        else session.captureRaw(result)
                    }
                    "stopProPreview" -> {
                        proSession?.close()
                        proSession = null
                        result.success(true)
                    }
                    "copyExifMetadata" -> {
                        try {
                            val sourcePath = call.argument<String>("sourcePath")
                                ?: throw IllegalArgumentException("Missing sourcePath")
                            val destinationPath = call.argument<String>("destinationPath")
                                ?: throw IllegalArgumentException("Missing destinationPath")
                            val sourceExif = ExifInterface(sourcePath)
                            val destinationExif = ExifInterface(destinationPath)
                            val tags = listOf(
                                ExifInterface.TAG_MAKE,
                                ExifInterface.TAG_MODEL,
                                ExifInterface.TAG_DATETIME,
                                ExifInterface.TAG_DATETIME_ORIGINAL,
                                ExifInterface.TAG_EXPOSURE_TIME,
                                ExifInterface.TAG_F_NUMBER,
                                ExifInterface.TAG_ISO_SPEED_RATINGS,
                                ExifInterface.TAG_FOCAL_LENGTH,
                                ExifInterface.TAG_WHITE_BALANCE,
                                ExifInterface.TAG_ORIENTATION
                            )
                            tags.forEach { tag ->
                                sourceExif.getAttribute(tag)?.let { value ->
                                    destinationExif.setAttribute(tag, value)
                                }
                            }
                            val latitude = call.argument<Number>("latitude")?.toDouble()
                            val longitude = call.argument<Number>("longitude")?.toDouble()
                            if (latitude != null && longitude != null) {
                                destinationExif.setLatLong(latitude, longitude)
                            }
                            destinationExif.saveAttributes()
                            result.success(true)
                        } catch (error: Exception) {
                            result.error("EXIF_COPY_FAILED", error.message, null)
                        }
                    }
                    else -> result.notImplemented()
                }
            }
    }

    private fun cameraManagerDefaultId(): String = (getSystemService(CAMERA_SERVICE) as CameraManager).cameraIdList.firstOrNull() ?: "0"

    override fun onDestroy() {
        proSession?.close()
        proSession = null
        super.onDestroy()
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
