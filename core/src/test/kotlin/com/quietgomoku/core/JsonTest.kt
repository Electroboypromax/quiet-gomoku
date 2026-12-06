package com.quietgomoku.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class JsonTest {

    @Test
    fun `写出并解析对象`() {
        val text = Json.write(
            linkedMapOf<String, Any?>(
                "a" to 1,
                "b" to "x\"y\n",
                "c" to true,
                "d" to null,
                "e" to listOf(1, 2),
                "f" to linkedMapOf("g" to 2.5),
            ),
        )
        val parsed = Json.parseObject(text)
        assertEquals(1L, parsed["a"])
        assertEquals("x\"y\n", parsed["b"])
        assertEquals(true, parsed["c"])
        assertNull(parsed["d"])
        assertEquals(listOf(1L, 2L), parsed["e"])
        @Suppress("UNCHECKED_CAST")
        assertEquals(2.5, (parsed["f"] as Map<String, Any?>)["g"])
    }

    @Test
    fun `解析转义与负数`() {
        val parsed = Json.parseObject("""{"s":"\u4f60\u597d\"","n":-12,"d":-0.5}""")
        assertEquals("你好\"", parsed["s"])
        assertEquals(-12L, parsed["n"])
        assertEquals(-0.5, parsed["d"])
    }

    @Test(expected = IllegalArgumentException::class)
    fun `拒绝非法 JSON`() {
        Json.parseObject("{oops}")
    }

    @Test
    fun `Raw 片段原样输出`() {
        val text = Json.write(linkedMapOf<String, Any?>("a" to Json.Raw("[1,2]"), "b" to true))
        assertEquals("""{"a":[1,2],"b":true}""", text)
    }
}
