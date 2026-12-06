package com.quietgomoku.harness

import com.quietgomoku.core.GameServer
import com.quietgomoku.core.ResourceProvider
import java.io.File

/**
 * 桌面验收工具：用项目内同一套 core 服务器与网页资源启动对局，
 * 便于在没有 Android 设备时用两个浏览器窗口验证联机闭环并截图。
 */
private class FileAssets(private val dir: File) : ResourceProvider {
    override fun read(name: String): ByteArray? {
        val file = File(dir, name)
        return if (file.isFile) file.readBytes() else null
    }
}

fun main(args: Array<String>) {
    val wwwDir = File(args.getOrNull(0) ?: "app/src/main/assets/www")
    val requestedPort = args.getOrNull(1)?.toIntOrNull() ?: 8088
    val server = GameServer(FileAssets(wwwDir), requestedPort)
    server.start()
    println("HOST_URL=${server.hostUrl()}")
    println("INVITE_URL=${server.inviteUrl()}")
    println("INVITE_TOKEN=${server.inviteToken}")
    println("PORT=${server.port}")
    println("ASSETS=${wwwDir.absolutePath}")
    Runtime.getRuntime().addShutdownHook(Thread { server.stop() })
    Thread.currentThread().join()
}
