package org.fossify.camera.helpers

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.Rect
import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import java.io.File
import java.io.FileOutputStream
import java.net.HttpURLConnection
import java.net.URL
import java.nio.FloatBuffer
import kotlin.math.max
import kotlin.math.roundToInt

/**
 * Offline Real-ESRGAN general-wdn x4v3 runner.
 * The model is downloaded once into app-private storage; image inference is local.
 * A half-resolution working image is restored 4x and blended with the original sensor
 * pixels so generated texture does not replace genuine captured detail.
 */
object LeicamOfflineAiProcessor {
    private const val MODEL_FILE = "leicam_realesr_general_wdn_x4v3.onnx"
    private const val MODEL_URL = "https://huggingface.co/thisismert/real-esrgan-onnx/resolve/main/onnx/realesr-general-wdn-x4v3.onnx"
    private const val TILE = 128
    private const val SCALE = 4

    fun enhance(context: Context, source: Bitmap, strength: Int = 60): Bitmap? {
        val model = ensureModel(context) ?: return null
        val env = OrtEnvironment.getEnvironment()
        val options = OrtSession.SessionOptions()
        var session: OrtSession? = null
        try {
            runCatching { options.addNnapi() }
            session = runCatching { env.createSession(model.absolutePath, options) }.getOrNull()
            if (session == null) {
                options.close()
                val cpuOptions = OrtSession.SessionOptions()
                session = env.createSession(model.absolutePath, cpuOptions)
                cpuOptions.close()
            } else {
                options.close()
            }
            return runTiled(session!!, source, env, strength.coerceIn(0, 100))
        } catch (_: Exception) {
            runCatching { options.close() }
            return null
        } finally {
            runCatching { session?.close() }
        }
    }

    private fun ensureModel(context: Context): File? {
        val model = File(context.filesDir, MODEL_FILE)
        if (model.exists() && model.length() > 1_000_000L) return model
        val temp = File(context.filesDir, "$MODEL_FILE.part")
        var connection: HttpURLConnection? = null
        return try {
            connection = (URL(MODEL_URL).openConnection() as HttpURLConnection).apply {
                connectTimeout = 15000
                readTimeout = 90000
                instanceFollowRedirects = true
                requestMethod = "GET"
            }
            connection.connect()
            if (connection.responseCode !in 200..299) return null
            connection.inputStream.use { input ->
                FileOutputStream(temp).use { output ->
                    val buffer = ByteArray(64 * 1024)
                    while (true) {
                        val count = input.read(buffer)
                        if (count < 0) break
                        output.write(buffer, 0, count)
                    }
                    output.fd.sync()
                }
            }
            if (temp.length() < 1_000_000L) return null
            if (model.exists()) model.delete()
            if (!temp.renameTo(model)) return null
            model
        } catch (_: Exception) {
            null
        } finally {
            runCatching { temp.delete() }
            connection?.disconnect()
        }
    }

    private fun tileStarts(length: Int): List<Int> {
        if (length <= TILE) return listOf(0)
        val starts = mutableListOf<Int>()
        var position = 0
        while (position + TILE < length) {
            starts.add(position)
            position += 96
        }
        val last = length - TILE
        if (starts.lastOrNull() != last) starts.add(last)
        return starts
    }

    private fun runTiled(session: OrtSession, source: Bitmap, env: OrtEnvironment, strength: Int): Bitmap? {
        val workWidth = max(TILE, source.width / 2)
        val workHeight = max(TILE, source.height / 2)
        val working = Bitmap.createScaledBitmap(source, workWidth, workHeight, true)
        val restored = Bitmap.createBitmap(workWidth * 2, workHeight * 2, Bitmap.Config.ARGB_8888)
        val canvas = Canvas(restored)
        val paint = Paint(Paint.FILTER_BITMAP_FLAG or Paint.ANTI_ALIAS_FLAG)
        val xs = tileStarts(workWidth)
        val ys = tileStarts(workHeight)
        try {
            for (yi in ys.indices) {
                for (xi in xs.indices) {
                    val x = xs[xi]
                    val y = ys[yi]
                    val pixels = IntArray(TILE * TILE)
                    working.getPixels(pixels, 0, TILE, x, y, TILE, TILE)
                    val input = FloatArray(3 * TILE * TILE)
                    val plane = TILE * TILE
                    for (i in pixels.indices) {
                        val color = pixels[i]
                        input[i] = ((color shr 16) and 255) / 255f
                        input[plane + i] = ((color shr 8) and 255) / 255f
                        input[plane * 2 + i] = (color and 255) / 255f
                    }
                    val inputTensor = OnnxTensor.createTensor(
                        env, FloatBuffer.wrap(input), longArrayOf(1, 3, TILE.toLong(), TILE.toLong())
                    )
                    val outputPixels = try {
                        session.run(mapOf("input" to inputTensor)).use { result ->
                            val output = result[0] as OnnxTensor
                            val values = output.floatBuffer
                            val out = IntArray(TILE * SCALE * TILE * SCALE)
                            val outPlane = out.size
                            for (i in out.indices) {
                                val r = (values.get(i).coerceIn(0f, 1f) * 255f).roundToInt()
                                val g = (values.get(outPlane + i).coerceIn(0f, 1f) * 255f).roundToInt()
                                val b = (values.get(outPlane * 2 + i).coerceIn(0f, 1f) * 255f).roundToInt()
                                out[i] = (0xFF shl 24) or (r shl 16) or (g shl 8) or b
                            }
                            out
                        }
                    } finally {
                        inputTensor.close()
                    }
                    val superTile = Bitmap.createBitmap(outputPixels, TILE * SCALE, TILE * SCALE, Bitmap.Config.ARGB_8888)
                    val outputTile = Bitmap.createScaledBitmap(superTile, TILE * 2, TILE * 2, true)
                    superTile.recycle()

                    val coreLeft = if (xi == 0) 0 else (xs[xi - 1] + TILE + x) / 2
                    val coreRight = if (xi == xs.lastIndex) workWidth else (x + TILE + xs[xi + 1]) / 2
                    val coreTop = if (yi == 0) 0 else (ys[yi - 1] + TILE + y) / 2
                    val coreBottom = if (yi == ys.lastIndex) workHeight else (y + TILE + ys[yi + 1]) / 2
                    val srcRect = Rect(
                        (coreLeft - x) * 2, (coreTop - y) * 2,
                        (coreRight - x) * 2, (coreBottom - y) * 2
                    )
                    val dstRect = Rect(coreLeft * 2, coreTop * 2, coreRight * 2, coreBottom * 2)
                    canvas.drawBitmap(outputTile, srcRect, dstRect, paint)
                    outputTile.recycle()
                }
            }

            val scaledRestored = Bitmap.createScaledBitmap(restored, source.width, source.height, true)
            val blended = Bitmap.createBitmap(source.width, source.height, Bitmap.Config.ARGB_8888)
            val blendCanvas = Canvas(blended)
            blendCanvas.drawBitmap(source, 0f, 0f, Paint(Paint.FILTER_BITMAP_FLAG))
            blendCanvas.drawBitmap(
                scaledRestored, 0f, 0f,
                Paint(Paint.FILTER_BITMAP_FLAG).apply { alpha = (strength * 255 / 100) }
            )
            scaledRestored.recycle()
            return blended
        } catch (_: Exception) {
            return null
        } finally {
            if (working !== source) working.recycle()
            restored.recycle()
        }
    }
}
