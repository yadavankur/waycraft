package app.waycraft

import android.Manifest
import android.annotation.SuppressLint
import android.content.ActivityNotFoundException
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.view.WindowManager
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.widget.FrameLayout
import androidx.core.content.FileProvider
import java.io.File
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import androidx.core.content.IntentCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.webkit.WebViewAssetLoader
import androidx.webkit.WebViewClientCompat

/**
 * A thin native shell around the web app (assets/web/index.html).
 * The web app draws everything; this class adds what a browser can't do:
 * reminders, phone alarms, keep-awake for show cards, speech, and opening trip files.
 */
/** The only address the app may contact: the rain forecast. It gets a rounded location from the trip file, nothing else. */
private const val WEATHER = "api.open-meteo.com"

class MainActivity : ComponentActivity() {
    private lateinit var web: WebView
    lateinit var speaker: Speaker
    lateinit var locator: Locator

    private val pickTrip = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri -> if (uri != null) importFrom(uri) }
    private val askLocation = registerForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { locator.answered(it.values.any { ok -> ok }) }
    private val askNotify = registerForActivityResult(ActivityResultContracts.RequestPermission()) { reschedule() }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        speaker = Speaker(this)
        locator = Locator(this, { askLocation.launch(arrayOf(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION)) }) { js -> web.evaluateJavascript(js, null) }
        web = WebView(this)
        // A WebView ignores its own padding, so it sits inside a frame that takes the system-bar insets.
        val root = FrameLayout(this)
        root.addView(web, FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT))
        setContentView(root)

        // Keep content clear of the status and navigation bars (Android 15 draws edge to edge).
        ViewCompat.setOnApplyWindowInsetsListener(root) { v, insets ->
            val b = insets.getInsets(WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.displayCutout())
            v.setPadding(b.left, b.top, b.right, b.bottom)
            WindowInsetsCompat.CONSUMED
        }

        val assets = WebViewAssetLoader.Builder()
            .addPathHandler("/assets/", WebViewAssetLoader.AssetsPathHandler(this))
            .build()
        web.webViewClient = object : WebViewClientCompat() {
            override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse? =
                when {
                    request.url.host == WebViewAssetLoader.DEFAULT_DOMAIN -> assets.shouldInterceptRequest(request.url)
                    request.url.scheme == "https" && request.url.host == WEATHER -> null      // let it through
                    request.url.scheme == "data" || request.url.scheme == "blob" -> null
                    else -> WebResourceResponse("text/plain", "utf-8", 403, "Blocked", emptyMap(), "".byteInputStream())
                }

            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                val u = request.url
                if (u.host == WebViewAssetLoader.DEFAULT_DOMAIN) return false
                openExternal(u)
                return true
            }
        }
        with(web.settings) {
            javaScriptEnabled = true
            domStorageEnabled = true
            allowFileAccess = false
            allowContentAccess = false
            mediaPlaybackRequiresUserGesture = true
        }
        web.addJavascriptInterface(TripBridge(this), "Native")

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                web.evaluateJavascript("(window.__back && window.__back()) || false") { handled ->
                    if (handled != "true") { isEnabled = false; onBackPressedDispatcher.onBackPressed(); isEnabled = true }
                }
            }
        })

        if (!handleIntent(intent)) loadApp()
        reschedule()
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        handleIntent(intent)
    }

    override fun onResume() {
        super.onResume()
        locator.resume()
        web.evaluateJavascript("window.render && render()", null)   // catch up on "now" after the phone slept
    }

    override fun onPause() {
        locator.pause()
        super.onPause()
    }

    override fun onDestroy() {
        speaker.shutdown()
        super.onDestroy()
    }

    fun loadApp() = web.loadUrl("https://${WebViewAssetLoader.DEFAULT_DOMAIN}/assets/web/index.html")

    /** Opened with / shared a trip file. Returns true if it started an import. */
    private fun handleIntent(intent: Intent?): Boolean {
        intent ?: return false
        when (intent.action) {
            Intent.ACTION_VIEW -> intent.data?.let { importFrom(it); return true }
            Intent.ACTION_SEND -> {
                IntentCompat.getParcelableExtra(intent, Intent.EXTRA_STREAM, Uri::class.java)?.let { importFrom(it); return true }
                intent.getStringExtra(Intent.EXTRA_TEXT)?.let { importText(it); return true }
            }
        }
        return false
    }

    private fun importFrom(uri: Uri) {
        val text = try {
            contentResolver.openInputStream(uri)?.use { it.readBytes().toString(Charsets.UTF_8) }
        } catch (e: Exception) { null }
        if (text == null) { toast("Couldn't read that file"); loadApp(); return }
        importText(text)
    }

    fun importText(text: String) {
        if (TripStore.isPatch(text)) {
            if (TripStore.trip(this) == null) { toast("That's an update for part of a trip. Load the whole trip first."); loadApp(); return }
            TripStore.savePending(this, text)   // the web app merges it on load
            loadApp()
            return
        }
        val problem = TripStore.problem(text)
        if (problem != null) { toast("This isn't a Waycraft trip or update file ($problem)"); loadApp(); return }
        TripStore.saveTrip(this, text)
        toast("Trip loaded")
        loadApp()
        askForNotifications()
        reschedule()
    }

    fun pickTripFile() = pickTrip.launch(arrayOf("application/json", "application/octet-stream", "text/plain", "*/*"))

    private fun askForNotifications() {
        if (Build.VERSION.SDK_INT >= 33 &&
            ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            askNotify.launch(Manifest.permission.POST_NOTIFICATIONS)
        }
    }

    fun reschedule() {
        Thread { Reminders.scheduleAll(applicationContext) }.start()
        if (TripStore.trip(this) != null) askForNotifications()
    }

    fun keepAwake(on: Boolean) {
        if (on) window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        else window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        window.attributes = window.attributes.apply {
            screenBrightness = if (on) 1f else WindowManager.LayoutParams.BRIGHTNESS_OVERRIDE_NONE
        }
    }

    fun openExternal(u: Uri) {
        val i = if (u.scheme == "tel") Intent(Intent.ACTION_DIAL, u) else Intent(Intent.ACTION_VIEW, u)
        try { startActivity(i) } catch (e: ActivityNotFoundException) { toast("No app can open that link") }
    }

    /** Merged update from the web app: keep this phone's choices and ticks. */
    fun applyUpdate(json: String, summary: String) {
        TripStore.saveTrip(this, json, keepState = true)
        toast(summary)
        loadApp()
        reschedule()
    }

    /** Shares an export as a .json file (WhatsApp, Drive, e-mail…). */
    fun shareFile(name: String, text: String) {
        val dir = File(cacheDir, "exports").apply { mkdirs() }
        val safe = name.replace(Regex("[^A-Za-z0-9._-]"), "_").ifBlank { "trip.json" }
        val f = File(dir, safe).apply { writeText(text) }
        val uri = FileProvider.getUriForFile(this, "$packageName.files", f)
        val send = Intent(Intent.ACTION_SEND).setType("application/json")
            .putExtra(Intent.EXTRA_STREAM, uri).putExtra(Intent.EXTRA_SUBJECT, safe)
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        try { startActivity(Intent.createChooser(send, safe)) } catch (e: ActivityNotFoundException) { toast("No app can share that") }
    }

    fun toast(msg: String) = Toast.makeText(this, msg, Toast.LENGTH_SHORT).show()
}
