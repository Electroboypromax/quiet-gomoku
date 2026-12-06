package com.quietgomoku.core

/** HTTP 路由、鉴权与 JSON 接口。所有状态修改都委托给 Room 的同步方法。 */
class RoomApi(
    private val room: Room,
    private val assets: ResourceProvider,
    private val portProvider: () -> Int,
) {

    fun handle(request: HttpRequest): HttpResponse = try {
        route(request)
    } catch (e: RoomError) {
        error(e.status, e.message)
    } catch (e: IllegalArgumentException) {
        error(400, "请求格式错误")
    } catch (e: Exception) {
        error(500, "内部错误")
    }

    private fun route(request: HttpRequest): HttpResponse {
        val path = request.path
        if (request.method == "GET") {
            when {
                path == "/" || path == "/index.html" || path.startsWith("/j/") ->
                    return static("index.html", "text/html; charset=utf-8")
                path == "/app.js" -> return static("app.js", "application/javascript; charset=utf-8")
                path == "/style.css" -> return static("style.css", "text/css; charset=utf-8")
                path == "/favicon.ico" -> return HttpResponse(204, "image/x-icon", ByteArray(0))
                path == "/api/state" -> return state(request.q("t"))
                path == "/api/info" -> return info(request.q("t"))
                path == "/api/qr.png" -> return qr(request.q("t"))
                else -> return error(404, "未找到")
            }
        }
        if (request.method == "POST") {
            val body: Map<String, Any?> = if (request.body.isEmpty()) emptyMap() else request.json()
            return when (path) {
                "/api/join" -> join(body)
                "/api/move" -> move(body)
                "/api/undo" -> undo(body)
                "/api/resign" -> resign(body)
                "/api/restart" -> restart(body)
                "/api/close" -> close(body)
                else -> error(404, "未找到")
            }
        }
        return error(405, "方法不允许")
    }

    private fun static(name: String, contentType: String): HttpResponse {
        val bytes = assets.read(name) ?: throw RoomError(404, "资源不存在")
        return HttpResponse(200, contentType, bytes)
    }

    private fun auth(token: String?): Int {
        if (token.isNullOrEmpty()) throw RoomError(401, "缺少身份令牌")
        val color = room.colorOf(token)
        if (color == Rules.EMPTY) throw RoomError(401, "身份无效或对局已结束")
        return color
    }

    private fun state(token: String?): HttpResponse = stateResponse(auth(token))

    private fun info(token: String?): HttpResponse {
        val color = auth(token)
        if (!room.isHost(color)) throw RoomError(403, "只有主机可以查看邀请信息")
        val ips = Lan.siteLocalIPv4()
        val payload = linkedMapOf<String, Any?>(
            "url" to inviteUrl(ips),
            "ips" to ips,
            "port" to portProvider(),
            "v" to room.version,
        )
        return json(payload)
    }

    private fun qr(token: String?): HttpResponse {
        val color = auth(token)
        if (!room.isHost(color)) throw RoomError(403, "只有主机可以查看邀请二维码")
        return HttpResponse(200, "image/png", Qr.png(inviteUrl(Lan.siteLocalIPv4())))
    }

    private fun inviteUrl(ips: List<String>): String {
        val host = ips.firstOrNull() ?: "127.0.0.1"
        return "http://$host:${portProvider()}/j/${room.inviteToken}"
    }

    private fun join(body: Map<String, Any?>): HttpResponse {
        val invite = body["invite"] as? String
        val token = room.join(invite)
        val color = room.colorOf(token)
        return json(linkedMapOf("token" to token, "color" to color, "v" to room.version))
    }

    private fun move(body: Map<String, Any?>): HttpResponse {
        val color = auth(body["t"] as? String)
        val x = intOf(body["x"])
        val y = intOf(body["y"])
        val version = longOf(body["v"])
        room.move(color, x, y, version)
        return stateResponse(color)
    }

    private fun undo(body: Map<String, Any?>): HttpResponse {
        val color = auth(body["t"] as? String)
        room.undo(color, actionOf(body))
        return stateResponse(color)
    }

    private fun resign(body: Map<String, Any?>): HttpResponse {
        val color = auth(body["t"] as? String)
        room.resign(color)
        return stateResponse(color)
    }

    private fun restart(body: Map<String, Any?>): HttpResponse {
        val color = auth(body["t"] as? String)
        room.restart(color, actionOf(body))
        return stateResponse(color)
    }

    private fun close(body: Map<String, Any?>): HttpResponse {
        val color = auth(body["t"] as? String)
        if (!room.isHost(color)) throw RoomError(403, "只有主机可以结束对局")
        room.closeByHost(body["t"] as? String)
        return json(linkedMapOf("ok" to true))
    }

    private fun actionOf(body: Map<String, Any?>): String =
        body["action"] as? String ?: throw RoomError(400, "缺少操作类型")

    private fun intOf(value: Any?): Int = when (value) {
        is Number -> value.toInt()
        else -> throw RoomError(400, "参数类型错误")
    }

    private fun longOf(value: Any?): Long = when (value) {
        is Number -> value.toLong()
        else -> throw RoomError(400, "参数类型错误")
    }

    private fun stateJson(color: Int): String {
        val win = room.winLine.map { listOf(it % Rules.SIZE, it / Rules.SIZE) }
        val last = if (room.lastMove >= 0) listOf(room.lastMove % Rules.SIZE, room.lastMove / Rules.SIZE) else null
        val payload = linkedMapOf<String, Any?>(
            "v" to room.version,
            "you" to color,
            "host" to room.isHost(color),
            "status" to room.status,
            "turn" to room.turn,
            "winner" to room.winner,
            "winLine" to win,
            "last" to last,
            "board" to room.boardString(),
            "moves" to room.moveCount(),
            "undoBy" to room.undoRequestBy,
            "restartBy" to room.restartRequestBy,
            "oppOnline" to room.opponentOnline(color),
        )
        return Json.write(payload)
    }

    private fun stateResponse(color: Int): HttpResponse = HttpResponse(
        200,
        "application/json; charset=utf-8",
        stateJson(color).toByteArray(Charsets.UTF_8),
    )

    private fun json(payload: Map<String, Any?>): HttpResponse = HttpResponse(
        200,
        "application/json; charset=utf-8",
        Json.write(payload).toByteArray(Charsets.UTF_8),
    )

    private fun error(status: Int, message: String): HttpResponse = HttpResponse(
        status,
        "application/json; charset=utf-8",
        Json.write(linkedMapOf("error" to message)).toByteArray(Charsets.UTF_8),
    )
}
