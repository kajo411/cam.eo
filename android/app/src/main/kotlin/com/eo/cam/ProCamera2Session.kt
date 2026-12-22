package com.eo.cam

import android.content.Context
import android.graphics.SurfaceTexture
import android.hardware.camera2.CameraCaptureSession
import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraDevice
import android.hardware.camera2.CameraManager
import android.hardware.camera2.CameraMetadata
import android.hardware.camera2.CaptureRequest
import android.hardware.camera2.CaptureResult
import android.hardware.camera2.TotalCaptureResult
import android.hardware.camera2.DngCreator
import android.media.Image
import android.graphics.ImageFormat
import android.media.ImageReader
import android.os.Environment
import android.os.Handler
import android.os.HandlerThread
import android.util.Range
import android.util.Size
import android.hardware.camera2.params.RggbChannelVector
import android.view.Surface
import io.flutter.view.TextureRegistry
import io.flutter.plugin.common.MethodChannel
import java.io.File
import java.io.FileOutputStream
import java.util.concurrent.atomic.AtomicBoolean

class ProCamera2Session(
    private val context: Context,
    private val textureRegistry: TextureRegistry
) {
    private val cameraManager = context.getSystemService(Context.CAMERA_SERVICE) as CameraManager
    private var thread: HandlerThread? = null
    private var handler: Handler? = null
    private var textureEntry: TextureRegistry.SurfaceTextureEntry? = null
    private var previewSurface: Surface? = null
    private var jpegReader: ImageReader? = null
    private var rawReader: ImageReader? = null
    private var camera: CameraDevice? = null
    private var session: CameraCaptureSession? = null
    private var characteristics: CameraCharacteristics? = null
    private var previewBuilder: CaptureRequest.Builder? = null
    private var latestCaptureResult: CaptureResult? = null
    private var pendingRawResult: MethodChannel.Result? = null
    private var pendingJpegResult: MethodChannel.Result? = null
    private var sensorIso = 100
    private var exposureTimeNs = 10_000_000L
    private var focusDistance = 0f
    private var whiteBalanceKelvin = 5200
    private var manualSensorSupported = false
    private val closed = AtomicBoolean(false)

    fun start(cameraId: String, width: Int, height: Int): Long {
        if (textureEntry != null) return textureEntry!!.id()
        closed.set(false)
        thread = HandlerThread("cam.eo-camera2").also { it.start() }
        handler = Handler(thread!!.looper)
        val entry = textureRegistry.createSurfaceTexture()
        textureEntry = entry
        val texture: SurfaceTexture = entry.surfaceTexture()
        texture.setDefaultBufferSize(width, height)
        previewSurface = Surface(texture)

        val chars = cameraManager.getCameraCharacteristics(cameraId)
        characteristics = chars
        val streamMap = chars.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP)
        val jpegSize = streamMap?.getOutputSizes(ImageFormat.JPEG)
            ?.minByOrNull { size ->
                kotlin.math.abs(size.width - width) + kotlin.math.abs(size.height - height)
            } ?: Size(width, height)
        jpegReader = ImageReader.newInstance(jpegSize.width, jpegSize.height, ImageFormat.JPEG, 3).also {
            it.setOnImageAvailableListener({ reader -> onJpegAvailable(reader) }, handler)
        }
        manualSensorSupported = chars.get(CameraCharacteristics.REQUEST_AVAILABLE_CAPABILITIES)
            ?.contains(CameraCharacteristics.REQUEST_AVAILABLE_CAPABILITIES_MANUAL_SENSOR) == true
        val rawSize = streamMap?.getOutputSizes(ImageFormat.RAW_SENSOR)?.maxByOrNull { it.width.toLong() * it.height }
        if (rawSize != null) {
            rawReader = ImageReader.newInstance(rawSize.width, rawSize.height, ImageFormat.RAW_SENSOR, 2).also {
                it.setOnImageAvailableListener({ reader -> onRawAvailable(reader) }, handler)
            }
        }

        cameraManager.openCamera(cameraId, object : CameraDevice.StateCallback() {
            override fun onOpened(device: CameraDevice) {
                if (closed.get()) {
                    device.close()
                    return
                }
                camera = device
                createSession()
            }

            override fun onDisconnected(device: CameraDevice) {
                device.close()
                camera = null
            }

            override fun onError(device: CameraDevice, error: Int) {
                device.close()
                camera = null
            }
        }, handler)
        return entry.id()
    }

    private fun createSession() {
        val device = camera ?: return
        val surfaces = mutableListOf<Surface>()
        previewSurface?.let { surfaces.add(it) }
        jpegReader?.surface?.let { surfaces.add(it) }
        rawReader?.surface?.let { surfaces.add(it) }
        device.createCaptureSession(surfaces, object : CameraCaptureSession.StateCallback() {
            override fun onConfigured(configured: CameraCaptureSession) {
                if (closed.get()) {
                    configured.close()
                    return
                }
                session = configured
                val surface = previewSurface ?: return
                val builder = device.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW)
                builder.addTarget(surface)
                previewBuilder = builder
                applyManualValues(builder)
                configured.setRepeatingRequest(builder.build(), captureCallback, handler)
            }

            override fun onConfigureFailed(failed: CameraCaptureSession) {
                failed.close()
            }
        }, handler)
    }

    fun setManualSettings(settings: Map<*, *>) {
        sensorIso = (settings["iso"] as? Number)?.toInt() ?: sensorIso
        exposureTimeNs = (settings["exposureTimeNs"] as? Number)?.toLong() ?: exposureTimeNs
        whiteBalanceKelvin = (settings["kelvin"] as? Number)?.toInt() ?: whiteBalanceKelvin
        focusDistance = (settings["focusDistance"] as? Number)?.toFloat() ?: focusDistance
        handler?.post {
            val builder = previewBuilder ?: return@post
            applyManualValues(builder)
            try {
                session?.setRepeatingRequest(builder.build(), captureCallback, handler)
            } catch (_: Exception) {
            }
        }
    }

    private fun applyManualValues(builder: CaptureRequest.Builder) {
        val chars = characteristics ?: return
        if (!manualSensorSupported) {
            builder.set(CaptureRequest.CONTROL_AE_MODE, CaptureRequest.CONTROL_AE_MODE_ON)
            builder.set(CaptureRequest.CONTROL_AF_MODE, CaptureRequest.CONTROL_AF_MODE_CONTINUOUS_PICTURE)
            builder.set(CaptureRequest.CONTROL_AWB_MODE, CaptureRequest.CONTROL_AWB_MODE_AUTO)
            return
        }
        val isoRange: Range<Int>? = chars.get(CameraCharacteristics.SENSOR_INFO_SENSITIVITY_RANGE)
        val exposureRange: Range<Long>? = chars.get(CameraCharacteristics.SENSOR_INFO_EXPOSURE_TIME_RANGE)
        val focusMin = chars.get(CameraCharacteristics.LENS_INFO_MINIMUM_FOCUS_DISTANCE) ?: 0f

        builder.set(CaptureRequest.CONTROL_MODE, CameraMetadata.CONTROL_MODE_AUTO)
        builder.set(CaptureRequest.CONTROL_AE_MODE, CaptureRequest.CONTROL_AE_MODE_OFF)
        if (isoRange != null) {
            builder.set(CaptureRequest.SENSOR_SENSITIVITY, sensorIso.coerceIn(isoRange.lower, isoRange.upper))
        }
        if (exposureRange != null) {
            builder.set(CaptureRequest.SENSOR_EXPOSURE_TIME, exposureTimeNs.coerceIn(exposureRange.lower, exposureRange.upper))
        }
        builder.set(CaptureRequest.CONTROL_AF_MODE, CaptureRequest.CONTROL_AF_MODE_OFF)
        builder.set(CaptureRequest.LENS_FOCUS_DISTANCE, focusDistance.coerceIn(0f, focusMin))
        builder.set(CaptureRequest.CONTROL_AWB_MODE, CaptureRequest.CONTROL_AWB_MODE_OFF)
        builder.set(CaptureRequest.COLOR_CORRECTION_MODE, CaptureRequest.COLOR_CORRECTION_MODE_TRANSFORM_MATRIX)
        builder.set(CaptureRequest.COLOR_CORRECTION_GAINS, gainsForKelvin(whiteBalanceKelvin))
    }

    private fun gainsForKelvin(kelvin: Int): RggbChannelVector {
        val normalized = ((kelvin.coerceIn(2000, 9000) - 2000) / 7000f)
        val red = 2.25f - normalized * 1.1f
        val blue = 0.85f + normalized * 1.55f
        val green = 1.0f
        return RggbChannelVector(red.coerceAtLeast(1f), green, green, blue.coerceAtLeast(1f))
    }

    fun captureJpeg(result: MethodChannel.Result) {
        val device = camera
        val activeSession = session
        val reader = jpegReader
        if (device == null || activeSession == null || reader == null) {
            result.error("CAMERA_NOT_READY", "Camera2 Pro preview is not ready.", null)
            return
        }
        pendingJpegResult = result
        try {
            val builder = device.createCaptureRequest(CameraDevice.TEMPLATE_STILL_CAPTURE)
            builder.addTarget(reader.surface)
            applyManualValues(builder)
            activeSession.capture(builder.build(), captureCallback, handler)
        } catch (error: Exception) {
            pendingJpegResult = null
            result.error("CAPTURE_FAILED", error.message, null)
        }
    }

    fun captureRaw(result: MethodChannel.Result) {
        val device = camera
        val activeSession = session
        val reader = rawReader
        if (reader == null) {
            result.error("RAW_UNAVAILABLE", "This camera does not advertise RAW_SENSOR output.", null)
            return
        }
        if (device == null || activeSession == null) {
            result.error("CAMERA_NOT_READY", "Camera2 Pro preview is not ready.", null)
            return
        }
        pendingRawResult = result
        try {
            val builder = device.createCaptureRequest(CameraDevice.TEMPLATE_STILL_CAPTURE)
            builder.addTarget(reader.surface)
            applyManualValues(builder)
            activeSession.capture(builder.build(), captureCallback, handler)
        } catch (error: Exception) {
            pendingRawResult = null
            result.error("RAW_CAPTURE_FAILED", error.message, null)
        }
    }

    private val captureCallback = object : CameraCaptureSession.CaptureCallback() {
        override fun onCaptureCompleted(
            session: CameraCaptureSession,
            request: CaptureRequest,
            result: TotalCaptureResult
        ) {
            latestCaptureResult = result
        }
    }

    private fun onJpegAvailable(reader: ImageReader) {
        val image = reader.acquireNextImage() ?: return
        try {
            val buffer = image.planes[0].buffer
            val bytes = ByteArray(buffer.remaining())
            buffer.get(bytes)
            val folder = mediaFolder()
            val file = File(folder, "cam_eo_pro_${System.currentTimeMillis()}.jpg")
            file.writeBytes(bytes)
            pendingJpegResult?.success(file.absolutePath)
            pendingJpegResult = null
        } catch (error: Exception) {
            pendingJpegResult?.error("JPEG_SAVE_FAILED", error.message, null)
            pendingJpegResult = null
        } finally {
            image.close()
        }
    }

    private fun onRawAvailable(reader: ImageReader) {
        val image = reader.acquireNextImage() ?: return
        try {
            val chars = characteristics
            val capture = latestCaptureResult
            if (chars == null || capture == null) {
                pendingRawResult?.error("RAW_METADATA_MISSING", "Camera2 did not return RAW metadata.", null)
                pendingRawResult = null
                return
            }
            val file = File(mediaFolder(), "cam_eo_pro_${System.currentTimeMillis()}.dng")
            FileOutputStream(file).use { output ->
                DngCreator(chars, capture).use { creator ->
                    creator.writeImage(output, image)
                }
            }
            pendingRawResult?.success(file.absolutePath)
            pendingRawResult = null
        } catch (error: Exception) {
            pendingRawResult?.error("DNG_SAVE_FAILED", error.message, null)
            pendingRawResult = null
        } finally {
            image.close()
        }
    }

    private fun mediaFolder(): File {
        val folder = File(context.getExternalFilesDir(Environment.DIRECTORY_PICTURES), "cam_eo_pro")
        if (!folder.exists()) folder.mkdirs()
        return folder
    }

    fun close() {
        if (!closed.compareAndSet(false, true)) return
        try {
            session?.stopRepeating()
        } catch (_: Exception) {
        }
        session?.close()
        session = null
        camera?.close()
        camera = null
        jpegReader?.close()
        jpegReader = null
        rawReader?.close()
        rawReader = null
        previewSurface?.release()
        previewSurface = null
        textureEntry?.release()
        textureEntry = null
        handlerThreadStop()
    }

    private fun handlerThreadStop() {
        thread?.quitSafely()
        thread = null
        handler = null
    }
}
