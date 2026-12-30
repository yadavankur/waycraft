package app.waycraft

import android.Manifest
import android.annotation.SuppressLint
import android.content.Context
import android.content.pm.PackageManager
import android.location.Location
import android.location.LocationListener
import android.location.LocationManager
import android.os.Bundle
import android.os.Looper
import androidx.core.content.ContextCompat

/**
 * Where the phone is, for "how far is the next stop". Plain Android location, so it works offline.
 * Runs only while the app is on screen and the web app wants it. Nothing is stored or sent.
 */
class Locator(private val ctx: Context, private val ask: () -> Unit, private val js: (String) -> Unit) {
    private val lm = ctx.getSystemService(Context.LOCATION_SERVICE) as LocationManager
    private var wanted = false
    private var visible = true
    private var running = false

    // An object, not a lambda: Android 10 and older call the other methods too.
    private val listener = object : LocationListener {
        override fun onLocationChanged(l: Location) = tell(l)
        override fun onProviderEnabled(provider: String) {}
        override fun onProviderDisabled(provider: String) {}
        @Deprecated("Needed on Android 9 and older")
        override fun onStatusChanged(provider: String?, status: Int, extras: Bundle?) {}
    }

    fun want(on: Boolean) {
        wanted = on
        if (!on) stop() else if (allowed()) start() else ask()
    }

    fun answered(ok: Boolean) {
        if (ok) start() else { wanted = false; js("window.__locErr && __locErr('denied')") }
    }

    fun pause() { visible = false; stop() }
    fun resume() { visible = true; if (wanted && allowed()) start() }

    private fun has(p: String) = ContextCompat.checkSelfPermission(ctx, p) == PackageManager.PERMISSION_GRANTED
    private fun allowed() = has(Manifest.permission.ACCESS_FINE_LOCATION) || has(Manifest.permission.ACCESS_COARSE_LOCATION)

    @SuppressLint("MissingPermission")
    private fun start() {
        if (running || !wanted || !visible) return
        val on = lm.getProviders(true).filter { it != LocationManager.PASSIVE_PROVIDER }
        if (on.isEmpty()) { js("window.__locErr && __locErr('off')"); return }
        for (p in on) {
            try {
                lm.getLastKnownLocation(p)?.let { if (System.currentTimeMillis() - it.time < 120_000) tell(it) }
                lm.requestLocationUpdates(p, 8_000L, 0f, listener, Looper.getMainLooper())
                running = true
            } catch (e: SecurityException) { /* approximate location only: this source isn't allowed */ }
              catch (e: IllegalArgumentException) { /* source not on this phone */ }
        }
        if (!running) js("window.__locErr && __locErr('off')")
    }

    private fun stop() { if (running) lm.removeUpdates(listener); running = false }

    private fun tell(l: Location) =
        js("window.__loc && __loc(${l.latitude}, ${l.longitude}, ${if (l.hasAccuracy()) l.accuracy else 100f}, ${l.time})")
}
