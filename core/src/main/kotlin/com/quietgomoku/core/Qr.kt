package com.quietgomoku.core

import com.google.zxing.BarcodeFormat
import com.google.zxing.EncodeHintType
import com.google.zxing.qrcode.QRCodeWriter
import com.google.zxing.qrcode.decoder.ErrorCorrectionLevel

/** 本地二维码生成（ZXing core，纯 Java，无网络、无 Android 依赖）。 */
object Qr {

    fun png(text: String, modulePx: Int = 6, quietModules: Int = 4): ByteArray {
        require(modulePx in 1..32) { "modulePx 超出范围" }
        val hints = HashMap<EncodeHintType, Any>()
        hints[EncodeHintType.MARGIN] = 0
        hints[EncodeHintType.ERROR_CORRECTION] = ErrorCorrectionLevel.M
        val matrix = QRCodeWriter().encode(text, BarcodeFormat.QR_CODE, 0, 0, hints)

        val modules = matrix.width + quietModules * 2
        val size = modules * modulePx
        val pixels = ByteArray(size * size) { 255.toByte() }
        for (my in 0 until matrix.height) {
            for (mx in 0 until matrix.width) {
                if (!matrix.get(mx, my)) continue
                val left = (mx + quietModules) * modulePx
                val top = (my + quietModules) * modulePx
                for (dy in 0 until modulePx) {
                    val row = (top + dy) * size + left
                    for (dx in 0 until modulePx) {
                        pixels[row + dx] = 0
                    }
                }
            }
        }
        return Png.grayscale(size, size, pixels)
    }
}
