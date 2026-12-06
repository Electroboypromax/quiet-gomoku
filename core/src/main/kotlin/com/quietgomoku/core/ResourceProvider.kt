package com.quietgomoku.core

/**
 * 静态资源来源抽象：Android 端读取 APK assets，桌面端读取本地目录，
 * 使同一套服务器与网页代码可以被单元测试和桌面验收工具复用。
 */
interface ResourceProvider {
    fun read(name: String): ByteArray?
}
