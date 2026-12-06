package com.quietgomoku.app

import android.app.Activity
import android.app.AlertDialog
import android.content.res.AssetManager
import android.graphics.Color
import android.os.Bundle
import android.util.Log
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.WindowManager
import android.webkit.ConsoleMessage
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import com.quietgomoku.core.GameServer
import com.quietgomoku.core.ResourceProvider

/**
 * 唯一 Activity：首页 → 创建对局 → WebView 加载本机服务器页面。
 * 不申请无关权限；WebView 只允许访问本机 127.0.0.1 的对局页面。
 */
class MainActivity : Activity() {

    private lateinit var root: FrameLayout
    private lateinit var homeView: LinearLayout
    private lateinit var webView: WebView
    private var server: GameServer? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // 会议室/教室场景下保持屏幕常亮
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        buildUi()
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    private fun buildUi() {
        root = FrameLayout(this)

        homeView = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding(dp(28), dp(28), dp(28), dp(28))
            setBackgroundColor(Color.parseColor("#F6F2E9"))
        }
        val title = TextView(this).apply {
            text = "闲弈"
            textSize = 34f
            setTextColor(Color.parseColor("#2B2B2B"))
            gravity = Gravity.CENTER
        }
        val subtitle = TextView(this).apply {
            text = "局域网五子棋"
            textSize = 13f
            setTextColor(Color.parseColor("#8C8375"))
            gravity = Gravity.CENTER
            setPadding(0, dp(6), 0, dp(40))
        }
        val create = Button(this).apply {
            text = getString(R.string.create_room)
            textSize = 17f
            isAllCaps = false
            setOnClickListener { createRoom() }
        }
        val hint = TextView(this).apply {
            text = getString(R.string.home_hint)
            textSize = 12f
            setTextColor(Color.parseColor("#8C8375"))
            gravity = Gravity.CENTER
            maxWidth = dp(300)
            setPadding(0, dp(30), 0, 0)
        }
        homeView.addView(title)
        homeView.addView(subtitle)
        homeView.addView(create, LinearLayout.LayoutParams(dp(190), dp(52)))
        homeView.addView(hint)

        webView = WebView(this).apply {
            visibility = View.GONE
            setBackgroundColor(Color.parseColor("#F6F2E9"))
        }

        val match = FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.MATCH_PARENT,
        )
        root.addView(homeView, match)
        root.addView(webView, match)
        setContentView(root)
    }

    private fun createRoom() {
        if (server != null) return
        try {
            val instance = GameServer(AndroidAssetProvider(assets), 0)
            instance.start()
            server = instance
            configureWebView(instance.port)
            webView.loadUrl(instance.hostUrl())
            homeView.visibility = View.GONE
            webView.visibility = View.VISIBLE
        } catch (e: Exception) {
            Toast.makeText(this, getString(R.string.server_start_failed) + (e.message ?: ""), Toast.LENGTH_LONG).show()
        }
    }

    private fun configureWebView(port: Int) {
        val allowedPrefix = "http://127.0.0.1:$port/"
        webView.settings.javaScriptEnabled = true
        webView.settings.domStorageEnabled = true
        webView.settings.allowFileAccess = false
        webView.settings.allowContentAccess = false
        webView.settings.databaseEnabled = false
        webView.settings.mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
        webView.settings.mediaPlaybackRequiresUserGesture = true
        webView.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                return !request.url.toString().startsWith(allowedPrefix)
            }
        }
        // 页面内的确认框已改为普通 DOM 元素，不依赖 window.confirm；
        // 这里仍设置 WebChromeClient 以便接管 JS 对话框并把控制台日志转发到 logcat。
        webView.webChromeClient = object : WebChromeClient() {
            override fun onConsoleMessage(message: ConsoleMessage): Boolean {
                Log.d("QuietGomoku", message.message())
                return true
            }
        }
    }

    @Deprecated("按平台建议改用 OnBackPressedDispatcher；本应用无 AndroidX 依赖，保留直接覆写")
    override fun onBackPressed() {
        val current = server
        if (current == null) {
            super.onBackPressed()
            return
        }
        AlertDialog.Builder(this)
            .setTitle(R.string.exit_confirm_title)
            .setMessage(R.string.exit_confirm_message)
            .setNegativeButton(R.string.cancel, null)
            .setPositiveButton(R.string.exit) { _, _ -> finishRoom() }
            .show()
    }

    private fun finishRoom() {
        server?.stop()
        server = null
        webView.loadUrl("about:blank")
        webView.visibility = View.GONE
        homeView.visibility = View.VISIBLE
    }

    override fun onDestroy() {
        server?.stop()
        server = null
        webView.destroy()
        super.onDestroy()
    }
}

private class AndroidAssetProvider(private val assets: AssetManager) : ResourceProvider {
    override fun read(name: String): ByteArray? = try {
        assets.open("www/$name").use { it.readBytes() }
    } catch (_: Exception) {
        null
    }
}
