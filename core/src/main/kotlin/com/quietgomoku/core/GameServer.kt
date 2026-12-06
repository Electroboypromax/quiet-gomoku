package com.quietgomoku.core

/**
 * 一局游戏的服务端封装：持有一局状态、主机/邀请令牌与内置 HTTP 服务器。
 * Android 端与桌面验收工具共用。
 */
class GameServer(assets: ResourceProvider, requestedPort: Int = 0) {

    val hostToken: String = Tokens.newToken()
    val inviteToken: String = Tokens.newToken()
    val room = Room(hostToken, inviteToken)

    private val api: RoomApi by lazy { RoomApi(room, assets) { http.port } }
    private val http: HttpServer = HttpServer(requestedPort) { request -> api.handle(request) }

    val port: Int get() = http.port

    fun start() {
        http.start()
    }

    fun stop() {
        room.closeByHost(hostToken)
        http.stop()
    }

    fun hostUrl(): String = "http://127.0.0.1:$port/?t=$hostToken&host=1"

    fun inviteUrl(): String {
        val host = Lan.siteLocalIPv4().firstOrNull() ?: "127.0.0.1"
        return "http://$host:$port/j/$inviteToken"
    }
}
