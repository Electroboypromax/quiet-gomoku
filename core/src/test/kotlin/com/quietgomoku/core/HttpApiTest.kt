package com.quietgomoku.core

import org.junit.After
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import java.io.InputStream
import java.net.Socket

/** 直接用 Socket 说话的最小 HTTP 客户端，避免代理设置干扰本机回环测试。 */
private class TestHttpClient(private val port: Int) {

    class Response(val status: Int, val contentType: String, val body: ByteArray) {
        val text: String get() = String(body, Charsets.UTF_8)
    }

    fun get(path: String): Response = request("GET", path, null)

    fun post(path: String, json: String): Response = request("POST", path, json)

    private fun request(method: String, path: String, body: String?): Response {
        Socket("127.0.0.1", port).use { socket ->
            socket.soTimeout = 5000
            val payload = body?.toByteArray(Charsets.UTF_8) ?: ByteArray(0)
            val head = buildString {
                append(method).append(' ').append(path).append(" HTTP/1.1\r\n")
                append("Host: 127.0.0.1\r\n")
                if (body != null) append("Content-Type: application/json\r\n")
                append("Content-Length: ").append(payload.size).append("\r\n")
                append("\r\n")
            }
            val out = socket.getOutputStream()
            out.write(head.toByteArray(Charsets.US_ASCII))
            out.write(payload)
            out.flush()

            val input = socket.getInputStream()
            val statusLine = readLine(input) ?: error("无响应")
            val status = statusLine.split(' ')[1].toInt()
            var contentType = ""
            var contentLength = 0
            while (true) {
                val line = readLine(input) ?: break
                if (line.isEmpty()) break
                val colon = line.indexOf(':')
                if (colon <= 0) continue
                val name = line.substring(0, colon).trim().lowercase()
                val value = line.substring(colon + 1).trim()
                if (name == "content-type") contentType = value
                if (name == "content-length") contentLength = value.toIntOrNull() ?: 0
            }
            val data = ByteArray(contentLength)
            var read = 0
            while (read < contentLength) {
                val n = input.read(data, read, contentLength - read)
                if (n < 0) break
                read += n
            }
            return Response(status, contentType, if (read == data.size) data else data.copyOf(read))
        }
    }

    private fun readLine(input: InputStream): String? {
        val sb = StringBuilder()
        while (true) {
            val b = input.read()
            if (b < 0) return if (sb.isEmpty()) null else sb.toString()
            if (b == '\n'.code) {
                if (sb.isNotEmpty() && sb.last() == '\r') sb.setLength(sb.length - 1)
                return sb.toString()
            }
            sb.append(b.toChar())
        }
    }
}

private class MapAssets : ResourceProvider {
    private val files = mapOf(
        "index.html" to "<!doctype html><html><body>闲弈</body></html>",
        "app.js" to "console.log('qg')",
        "style.css" to "body{}",
    )
    override fun read(name: String): ByteArray? = files[name]?.toByteArray(Charsets.UTF_8)
}

class HttpApiTest {

    private lateinit var server: GameServer
    private lateinit var client: TestHttpClient

    @Before
    fun setUp() {
        server = GameServer(MapAssets(), 0)
        server.start()
        client = TestHttpClient(server.port)
    }

    @After
    fun tearDown() {
        server.stop()
    }

    private fun state(token: String): Map<String, Any?> =
        Json.parseObject(client.get("/api/state?t=$token").text)

    private fun joinGuest(): String {
        val response = client.post("/api/join", """{"invite":"${server.inviteToken}"}""")
        assertEquals(200, response.status)
        val token = Json.parseObject(response.text)["token"] as String
        return token
    }

    private fun move(token: String, x: Int, y: Int, version: Number): TestHttpClient.Response =
        client.post("/api/move", """{"t":"$token","x":$x,"y":$y,"v":$version}""")

    @Test
    fun `静态页面与资源可访问`() {
        val root = client.get("/")
        assertEquals(200, root.status)
        assertTrue(root.text.contains("闲弈"))
        assertTrue(root.contentType.startsWith("text/html"))

        val joinPath = client.get("/j/${server.inviteToken}")
        assertEquals(200, joinPath.status)
        assertTrue(joinPath.text.contains("闲弈"))

        assertEquals(200, client.get("/app.js").status)
        assertEquals(200, client.get("/style.css").status)
        assertEquals(404, client.get("/nope").status)
    }

    @Test
    fun `主机信息与二维码`() {
        val info = client.get("/api/info?t=${server.hostToken}")
        assertEquals(200, info.status)
        val infoJson = Json.parseObject(info.text)
        val url = infoJson["url"] as String
        assertTrue(url.contains("/j/${server.inviteToken}"))

        val qr = client.get("/api/qr.png?t=${server.hostToken}")
        assertEquals(200, qr.status)
        assertEquals("image/png", qr.contentType)
        assertTrue(qr.body.size > 200)
        assertEquals(0x89.toByte(), qr.body[0])
        assertArrayEquals(byteArrayOf(0x50, 0x4E, 0x47), qr.body.copyOfRange(1, 4))
    }

    @Test
    fun `未授权访问被拒绝`() {
        assertEquals(401, client.get("/api/state").status)
        assertEquals(401, client.get("/api/state?t=deadbeef").status)
        assertEquals(401, client.get("/api/info").status)
        assertEquals(401, client.get("/api/qr.png").status)
        assertEquals(401, client.post("/api/move", """{"t":"deadbeef","x":0,"y":0,"v":0}""").status)
    }

    @Test
    fun `加入对局与第三名玩家限制`() {
        val guest = joinGuest()
        val hostState = state(server.hostToken)
        assertEquals("playing", hostState["status"])
        assertEquals(1, (hostState["you"] as Number).toInt())

        val guestState = state(guest)
        assertEquals(2, (guestState["you"] as Number).toInt())

        val third = client.post("/api/join", """{"invite":"${server.inviteToken}"}""")
        assertEquals(409, third.status)

        val badInvite = client.post("/api/join", """{"invite":"wrong"}""")
        assertEquals(403, badInvite.status)
    }

    @Test
    fun `双方交替落子并拒绝非法请求`() {
        val guest = joinGuest()
        val hostVersion = (state(server.hostToken)["v"] as Number).toLong()
        assertEquals(200, move(server.hostToken, 7, 7, hostVersion).status)

        // 主机再次落子：还没轮到
        val afterHost = state(server.hostToken)
        assertEquals(409, move(server.hostToken, 8, 8, afterHost["v"] as Number).status)
        // 过期版本
        assertEquals(409, move(guest, 8, 8, 0).status)
        // 已占位置
        assertEquals(409, move(guest, 7, 7, afterHost["v"] as Number).status)
        // 正常落子
        assertEquals(200, move(guest, 8, 8, afterHost["v"] as Number).status)

        val finalState = state(guest)
        assertEquals(2, (finalState["moves"] as Number).toInt())
        assertEquals('1', (finalState["board"] as String)[7 * 15 + 7])
        assertEquals('2', (finalState["board"] as String)[8 * 15 + 8])
    }

    @Test
    fun `通过接口完成五连获胜`() {
        val guest = joinGuest()
        for (i in 0 until 5) {
            val hostVersion = (state(server.hostToken)["v"] as Number)
            assertEquals(200, move(server.hostToken, i, 0, hostVersion).status)
            if (i < 4) {
                val guestVersion = (state(guest)["v"] as Number)
                assertEquals(200, move(guest, i, 5, guestVersion).status)
            }
        }
        val result = state(server.hostToken)
        assertEquals("finished", result["status"])
        assertEquals(1, (result["winner"] as Number).toInt())
        assertEquals(5, (result["winLine"] as List<*>).size)
    }

    @Test
    fun `悔棋申请与确认流程`() {
        val guest = joinGuest()
        var hostVersion = (state(server.hostToken)["v"] as Number)
        move(server.hostToken, 1, 1, hostVersion)
        hostVersion = (state(server.hostToken)["v"] as Number)
        move(guest, 2, 2, hostVersion)

        val request = client.post("/api/undo", """{"t":"$guest","action":"request"}""")
        assertEquals(200, request.status)
        assertEquals(2, ((state(server.hostToken))["undoBy"] as Number).toInt())

        // 悔棋期间落子被拒绝
        val hostNow = state(server.hostToken)
        assertEquals(409, move(server.hostToken, 3, 3, hostNow["v"] as Number).status)

        val accept = client.post("/api/undo", """{"t":"${server.hostToken}","action":"accept"}""")
        assertEquals(200, accept.status)
        val after = state(server.hostToken)
        assertEquals(2, (after["turn"] as Number).toInt())
        assertEquals(1, (after["moves"] as Number).toInt())
        assertEquals('0', (after["board"] as String)[2 * 15 + 2])
    }

    @Test
    fun `认输与再来一局交换身份`() {
        val guest = joinGuest()
        assertEquals(200, client.post("/api/resign", """{"t":"${server.hostToken}"}""").status)
        assertEquals(2, ((state(guest))["winner"] as Number).toInt())

        assertEquals(200, client.post("/api/restart", """{"t":"$guest","action":"request"}""").status)
        val accept = client.post("/api/restart", """{"t":"${server.hostToken}","action":"accept"}""")
        assertEquals(200, accept.status)

        val hostAfter = state(server.hostToken)
        val guestAfter = state(guest)
        assertEquals(2, (hostAfter["you"] as Number).toInt())
        assertEquals(1, (guestAfter["you"] as Number).toInt())
        assertEquals("playing", hostAfter["status"])
        assertEquals(0, (hostAfter["moves"] as Number).toInt())
    }

    @Test
    fun `只有主机能结束对局`() {
        val guest = joinGuest()
        assertEquals(403, client.post("/api/close", """{"t":"$guest"}""").status)
        assertEquals(200, client.post("/api/close", """{"t":"${server.hostToken}"}""").status)
        val third = client.post("/api/join", """{"invite":"${server.inviteToken}"}""")
        assertEquals(410, third.status)
    }

    @Test
    fun `错误请求体返回 400`() {
        val response = client.post("/api/move", "not-json")
        assertEquals(400, response.status)
    }
}
