package de.weihnachtszauber.app

import android.Manifest
import android.app.Activity
import android.content.ContentValues
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.os.Environment
import android.provider.MediaStore
import android.webkit.*
import android.widget.Toast
import android.view.ViewGroup
import android.widget.FrameLayout
import java.net.HttpURLConnection
import java.net.Socket
import java.net.URL

class MainActivity : Activity() {
    private lateinit var web: WebView
    private lateinit var nfc: NfcBridge
    private var fileCallback: ValueCallback<Array<Uri>>? = null
    private var serverReady = false
    private var pendingPath: String? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED)
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 1)

        web = WebView(this)
        setContentView(FrameLayout(this).apply { addView(web, ViewGroup.LayoutParams(-1, -1)) })
        nfc = NfcBridge(this, web) { token ->
            // Seiten, auf denen Sticker gerade bewusst gelesen/beschrieben werden, nicht verlassen
            runOnUiThread { if (web.url?.contains("/schreiben") != true) openToken(token) }
        }
        web.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            mediaPlaybackRequiresUserGesture = false
            allowFileAccess = false
        }
        web.addJavascriptInterface(nfc, "WZNative")
        web.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(v: WebView, r: WebResourceRequest): Boolean {
                val u = r.url
                if ((u.host == "127.0.0.1" || u.host == "localhost") && u.port == Config.PORT) return false
                startActivity(Intent(Intent.ACTION_VIEW, u)); return true
            }
            override fun onReceivedError(v: WebView, r: WebResourceRequest, e: WebResourceError) {
                if (r.isForMainFrame) v.loadData(
                    "<meta name=viewport content='width=device-width'><body style='font-family:sans-serif;padding:1.5rem'><h2>Server startet …</h2>" +
                        "<p>Einen Moment. Falls das so bleibt: App schließen und neu öffnen.</p>" +
                        (ServerService.lastError?.let { "<pre>${TextUtilsEscape.html(it)}</pre>" } ?: "") +
                        "<script>setTimeout(()=>location.href='${Config.LOCAL_URL}',1500)</script>", "text/html", "utf-8")
            }
        }
        web.webChromeClient = object : WebChromeClient() {
            override fun onShowFileChooser(v: WebView, cb: ValueCallback<Array<Uri>>, p: FileChooserParams): Boolean {
                fileCallback?.onReceiveValue(null)
                fileCallback = cb
                val i = Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*")
                    .putExtra(Intent.EXTRA_ALLOW_MULTIPLE, p.mode == FileChooserParams.MODE_OPEN_MULTIPLE)
                startActivityForResult(Intent.createChooser(i, "Dateien wählen"), 7)
                return true
            }
        }
        web.setDownloadListener { url, _, cd, mime, _ -> download(url, cd, mime) }

        startForegroundService(Intent(this, ServerService::class.java))
        Thread {
            // warten, bis der Server antwortet (Python-Start dauert beim ersten Mal einige Sekunden)
            repeat(120) {
                try { Socket("127.0.0.1", Config.PORT).close(); runOnUiThread { serverReady = true; web.loadUrl(Config.LOCAL_URL + (pendingPath ?: "")); pendingPath = null }; return@Thread }
                catch (_: Exception) { Thread.sleep(500) }
            }
            runOnUiThread { web.loadUrl(Config.LOCAL_URL) }
        }.start()
        handleIntent(intent)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleIntent(intent)
    }

    /** Sticker-URL (…/t/<Token>, beliebiger Host) → Token lokal öffnen, unabhängig von der IP auf dem Chip. */
    private fun handleIntent(i: Intent?) {
        val u = i?.data ?: return
        val seg = u.pathSegments
        if (seg.size >= 2 && seg[0] == "t") openToken(seg[1])
    }

    private fun openToken(token: String) {
        if (!token.matches(Regex("[A-Za-z0-9]+"))) return
        val path = "t/$token"
        if (serverReady) web.loadUrl(Config.LOCAL_URL + path) else pendingPath = path
    }

    private fun download(url: String, cd: String?, mime: String?) {
        Thread {
            try {
                val c = URL(url).openConnection() as HttpURLConnection
                val name = URLUtil.guessFileName(url, c.getHeaderField("Content-Disposition") ?: cd, c.contentType ?: mime)
                val v = ContentValues().apply {
                    put(MediaStore.Downloads.DISPLAY_NAME, name)
                    put(MediaStore.Downloads.MIME_TYPE, c.contentType ?: mime ?: "application/octet-stream")
                    put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS)
                }
                val out = contentResolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v)!!
                contentResolver.openOutputStream(out)!!.use { o -> c.inputStream.use { it.copyTo(o) } }
                runOnUiThread { Toast.makeText(this, "Gespeichert in Downloads: $name", Toast.LENGTH_LONG).show() }
            } catch (e: Exception) {
                runOnUiThread { Toast.makeText(this, "Download fehlgeschlagen: ${e.message}", Toast.LENGTH_LONG).show() }
            }
        }.start()
    }

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(req: Int, res: Int, data: Intent?) {
        if (req != 7) return super.onActivityResult(req, res, data)
        val uris = if (res != RESULT_OK || data == null) null else
            data.clipData?.let { c -> Array(c.itemCount) { c.getItemAt(it).uri } } ?: data.data?.let { arrayOf(it) }
        fileCallback?.onReceiveValue(uris); fileCallback = null
    }

    override fun onResume() { super.onResume(); web.onResume(); nfc.resume() }
    override fun onPause() { nfc.pause(); web.onPause(); super.onPause() }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() { if (web.canGoBack()) web.goBack() else super.onBackPressed() }
}

private object TextUtilsEscape {
    fun html(s: String) = s.replace("&", "&amp;").replace("<", "&lt;")
}
