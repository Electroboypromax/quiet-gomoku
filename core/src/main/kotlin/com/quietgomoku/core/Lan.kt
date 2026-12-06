package com.quietgomoku.core

import java.net.Inet4Address
import java.net.NetworkInterface
import java.security.SecureRandom

/** 安全随机的邀请凭据与玩家令牌。 */
object Tokens {
    private val random = SecureRandom()
    private val hex = "0123456789abcdef".toCharArray()

    fun newToken(): String {
        val bytes = ByteArray(32)
        random.nextBytes(bytes)
        val chars = CharArray(bytes.size * 2)
        for (i in bytes.indices) {
            val value = bytes[i].toInt() and 0xFF
            chars[i * 2] = hex[value ushr 4]
            chars[i * 2 + 1] = hex[value and 0x0F]
        }
        return String(chars)
    }
}

/** 局域网地址识别（不硬编码 192.168.43.1 等热点固定地址）。 */
object Lan {

    fun siteLocalIPv4(): List<String> {
        val result = ArrayList<String>()
        try {
            val interfaces = NetworkInterface.getNetworkInterfaces() ?: return result
            for (nif in interfaces) {
                if (!nif.isUp || nif.isLoopback) continue
                for (address in nif.inetAddresses) {
                    if (address is Inet4Address && address.isSiteLocalAddress && !address.isLinkLocalAddress) {
                        val host = address.hostAddress ?: continue
                        if (host !in result) result.add(host)
                    }
                }
            }
        } catch (_: Exception) {
        }
        return result
    }
}
