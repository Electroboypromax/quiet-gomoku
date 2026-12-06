package com.quietgomoku.core

import java.io.ByteArrayOutputStream
import java.util.zip.CRC32
import java.util.zip.Deflater

/** 最小 PNG 编码器：仅支持 8bit 灰度、无隔行，用于本地生成邀请二维码图片。 */
internal object Png {

    fun grayscale(width: Int, height: Int, pixels: ByteArray): ByteArray {
        require(pixels.size == width * height) { "像素数量与尺寸不匹配" }
        val raw = ByteArray((width + 1) * height)
        var source = 0
        for (y in 0 until height) {
            val rowStart = y * (width + 1)
            raw[rowStart] = 0 // filter: None
            System.arraycopy(pixels, source, raw, rowStart + 1, width)
            source += width
        }

        val deflater = Deflater(Deflater.DEFAULT_COMPRESSION)
        deflater.setInput(raw)
        deflater.finish()
        val compressed = ByteArrayOutputStream()
        val buffer = ByteArray(16384)
        while (!deflater.finished()) {
            val n = deflater.deflate(buffer)
            compressed.write(buffer, 0, n)
        }
        deflater.end()

        val out = ByteArrayOutputStream()
        out.write(byteArrayOf(0x89.toByte(), 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A))
        val ihdr = ByteArrayOutputStream()
        writeInt(ihdr, width)
        writeInt(ihdr, height)
        ihdr.write(8) // bit depth
        ihdr.write(0) // color type: grayscale
        ihdr.write(0) // compression
        ihdr.write(0) // filter
        ihdr.write(0) // interlace
        writeChunk(out, "IHDR", ihdr.toByteArray())
        writeChunk(out, "IDAT", compressed.toByteArray())
        writeChunk(out, "IEND", ByteArray(0))
        return out.toByteArray()
    }

    private fun writeInt(out: ByteArrayOutputStream, value: Int) {
        out.write((value ushr 24) and 0xFF)
        out.write((value ushr 16) and 0xFF)
        out.write((value ushr 8) and 0xFF)
        out.write(value and 0xFF)
    }

    private fun writeChunk(out: ByteArrayOutputStream, type: String, data: ByteArray) {
        writeInt(out, data.size)
        val typeBytes = type.toByteArray(Charsets.US_ASCII)
        out.write(typeBytes)
        out.write(data)
        val crc = CRC32()
        crc.update(typeBytes)
        crc.update(data)
        writeInt(out, crc.value.toInt())
    }
}
