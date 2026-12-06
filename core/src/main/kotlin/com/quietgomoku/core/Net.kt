package com.quietgomoku.core

import java.io.BufferedInputStream
import java.io.InputStream
import java.io.OutputStream
import java.net.InetAddress
import java.net.InetSocketAddress
import java.net.ServerSocket
import java.net.Socket
import java.net.URLDecoder
import java.util.concurrent.Executors

/** 一次 HTTP 请求。 */
class HttpRequest(
    val method: String,
    val path: String,
    val query: Map<String, String>,
    val headers: Map<String, String>,
    val body: ByteArray,
) {
    fun q(name: String): String? = query[name]

    fun json(): Map<String, Any?> =
        if (body.isEmpty()) emptyMap() else Json.parseObject(String(body, Charsets.UTF_8))
}

/** 一次 HTTP 响应。 */
class HttpResponse(
    val status: Int,
    val contentType: String,
    val body: ByteArray,
    val extraHeaders: Map<String, String> = emptyMap(),
)

private val STATUS_TEXT: Map<Int, String> = mapOf(
    200 to "OK",
    400 to "Bad Request",
    401 to "Unauthorized",
    403 to "Forbidden",
    404 to "Not Found",
    405 to "Method Not Allowed",
    409 to "Conflict",
    410 to "Gone",
    413 to "Payload Too Large",
    500 to "Internal Server Error",
)

/**
 * 极轻量 HTTP/1.1 服务器：每连接一个线程，Connection: close，仅接受局域网来源。
 * 只实现本项目需要的 GET/POST 与小 JSON 请求体，避免引入第三方服务器依赖。
 */
class HttpServer(
    private val requestedPort: Int = 0,
    private val handler: (HttpRequest) -> HttpResponse,
) {
    private var serverSocket: ServerSocket? = null
    private var acceptThread: Thread? = null
    private val workers = Executors.newCachedThreadPool { runnable ->
        Thread(runnable, "qg-http-worker").apply { isDaemon = true }
    }

    @Volatile
    var port: Int = -1
        private set

    fun start() {
        if (serverSocket != null) return
        val socket = ServerSocket()
        socket.reuseAddress = true
        socket.bind(InetSocketAddress(requestedPort), 64)
        serverSocket = socket
        port = socket.localPort
        acceptThread = Thread({ acceptLoop(socket) }, "qg-http-accept").apply {
            isDaemon = true
            start()
        }
    }

    fun stop() {
        val socket = serverSocket ?: return
        serverSocket = null
        try {
            socket.close()
        } catch (_: Exception) {
        }
        workers.shutdownNow()
    }

    private fun acceptLoop(socket: ServerSocket) {
        while (!socket.isClosed) {
            try {
                val client = socket.accept()
                workers.execute { handleClient(client) }
            } catch (_: Exception) {
                if (socket.isClosed) return
            }
        }
    }

    private fun handleClient(client: Socket) {
        try {
            client.use { socket ->
                socket.soTimeout = 8000
                if (!isAllowedRemote(socket.inetAddress)) {
                    writeResponse(socket.getOutputStream(), error(403, "仅允许局域网访问"))
                    return
                }
                val input = BufferedInputStream(socket.getInputStream())
                val requestLine = readLine(input) ?: return
                val parts = requestLine.split(' ').filter { it.isNotEmpty() }
                if (parts.size < 2) return
                val method = parts[0].uppercase()
                val target = parts[1]

                val headers = LinkedHashMap<String, String>()
                while (true) {
                    val line = readLine(input) ?: break
                    if (line.isEmpty()) break
                    val colon = line.indexOf(':')
                    if (colon > 0) {
                        headers[line.substring(0, colon).trim().lowercase()] = line.substring(colon + 1).trim()
                    }
                }

                val contentLength = headers["content-length"]?.toIntOrNull() ?: 0
                if (contentLength > 65536) {
                    writeResponse(socket.getOutputStream(), error(413, "请求体过大"))
                    return
                }
                val body = ByteArray(contentLength)
                readFully(input, body)

                val questionIndex = target.indexOf('?')
                val path = if (questionIndex >= 0) target.substring(0, questionIndex) else target
                val query = if (questionIndex >= 0) parseQuery(target.substring(questionIndex + 1)) else emptyMap()
                val response = handler(HttpRequest(method, path, query, headers, body))
                writeResponse(socket.getOutputStream(), response)
            }
        } catch (_: Exception) {
        }
    }

    private fun readLine(input: InputStream): String? {
        val buffer = StringBuilder()
        while (true) {
            val b = input.read()
            if (b < 0) return null
            if (b == '\n'.code) {
                if (buffer.isNotEmpty() && buffer.last() == '\r') buffer.setLength(buffer.length - 1)
                return buffer.toString()
            }
            buffer.append(b.toChar())
            if (buffer.length > 8192) throw IllegalArgumentException("请求行过长")
        }
    }

    private fun readFully(input: InputStream, body: ByteArray) {
        var offset = 0
        while (offset < body.size) {
            val read = input.read(body, offset, body.size - offset)
            if (read < 0) throw IllegalArgumentException("请求体不完整")
            offset += read
        }
    }

    private fun parseQuery(raw: String): Map<String, String> {
        if (raw.isEmpty()) return emptyMap()
        val result = LinkedHashMap<String, String>()
        for (pair in raw.split('&')) {
            if (pair.isEmpty()) continue
            val eq = pair.indexOf('=')
            val key = if (eq >= 0) pair.substring(0, eq) else pair
            val value = if (eq >= 0) pair.substring(eq + 1) else ""
            result[decode(key)] = decode(value)
        }
        return result
    }

    private fun decode(value: String): String = try {
        URLDecoder.decode(value, "UTF-8")
    } catch (_: Exception) {
        value
    }

    private fun writeResponse(output: OutputStream, response: HttpResponse) {
        val statusText = STATUS_TEXT[response.status] ?: "OK"
        val head = StringBuilder()
        head.append("HTTP/1.1 ").append(response.status).append(' ').append(statusText).append("\r\n")
        head.append("Content-Type: ").append(response.contentType).append("\r\n")
        head.append("Content-Length: ").append(response.body.size).append("\r\n")
        head.append("Cache-Control: no-store\r\n")
        head.append("X-Content-Type-Options: nosniff\r\n")
        head.append("Connection: close\r\n")
        for ((name, value) in response.extraHeaders) {
            head.append(name).append(": ").append(value).append("\r\n")
        }
        head.append("\r\n")
        output.write(head.toString().toByteArray(Charsets.US_ASCII))
        output.write(response.body)
        output.flush()
    }

    private fun error(status: Int, message: String): HttpResponse = HttpResponse(
        status,
        "application/json; charset=utf-8",
        Json.write(linkedMapOf("error" to message)).toByteArray(Charsets.UTF_8),
    )

    private fun isAllowedRemote(address: InetAddress): Boolean {
        if (address.isLoopbackAddress || address.isSiteLocalAddress || address.isAnyLocalAddress) return true
        val raw = address.address
        if (raw.size == 16) {
            // IPv6 唯一本地地址 fc00::/7（部分手机热点/网络会用到）
            if ((raw[0].toInt() and 0xFE) == 0xFC) return true
        }
        return false
    }
}
