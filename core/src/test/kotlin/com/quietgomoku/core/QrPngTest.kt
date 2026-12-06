package com.quietgomoku.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.ByteArrayInputStream
import javax.imageio.ImageIO

class QrPngTest {

    @Test
    fun `二维码是合法 PNG 且含黑白像素`() {
        val url = "http://192.168.1.23:8080/j/0123456789abcdef"
        val png = Qr.png(url, modulePx = 4, quietModules = 2)
        assertTrue(png.size > 400)
        assertEquals(0x89.toByte(), png[0])

        // 关闭 ImageIO 磁盘缓存，避免受系统临时目录权限影响导致测试失败
        ImageIO.setUseCache(false)
        val image = ImageIO.read(ByteArrayInputStream(png))
        assertTrue(image != null)
        assertEquals(image.width, image.height)

        var black = 0
        var white = 0
        for (y in 0 until image.height) {
            for (x in 0 until image.width) {
                val rgb = image.getRGB(x, y) and 0xFFFFFF
                if (rgb == 0) black++ else white++
            }
        }
        assertTrue("应包含黑色模块", black > 100)
        assertTrue("应包含白色模块", white > 100)
    }
}
