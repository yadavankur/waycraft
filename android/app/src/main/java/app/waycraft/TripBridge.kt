package app.waycraft

import android.content.ActivityNotFoundException
import android.content.Intent
import android.provider.AlarmClock
import android.webkit.JavascriptInterface

/**
 * window.Native in the web app. Methods are called from a WebView background thread,
 * so anything touching the UI hops onto the main thread.
 */
class TripBridge(private val act: MainActivity) {

    @JavascriptInterface
    fun getTrip(): String? = TripStore.trip(act)

    /** The web app mirrors its day choices and skipped stops here, so reminders follow them. */
    @JavascriptInterface
    fun syncState(json: String) {
        TripStore.saveState(act, json)
        Reminders.scheduleAll(act.applicationContext)
    }

    @JavascriptInterface
    fun reminderCount(): Int = TripStore.lastScheduled(act)

    @JavascriptInterface
    fun testReminder() {
        ReminderReceiver.notify(act, 999, "🔔 Test reminder", "This is how trip reminders will look.")
    }

    @JavascriptInterface
    fun keepAwake(on: Boolean) = act.runOnUiThread { act.keepAwake(on) }

    /** Distance to the next stop: position updates on or off. Answers through window.__loc / window.__locErr. */
    @JavascriptInterface
    fun locate(on: Boolean) = act.runOnUiThread { act.locator.want(on) }

    @JavascriptInterface
    fun canSpeak(lang: String): Boolean = act.speaker.canSpeak(lang)

    @JavascriptInterface
    fun speak(text: String, lang: String) = act.speaker.speak(text, lang)

    /** Puts a one-off alarm into the phone's Clock app (rings even if this app is closed). */
    @JavascriptInterface
    fun setAlarm(minuteOfDay: Int, label: String) = act.runOnUiThread {
        val i = Intent(AlarmClock.ACTION_SET_ALARM)
            .putExtra(AlarmClock.EXTRA_HOUR, minuteOfDay / 60)
            .putExtra(AlarmClock.EXTRA_MINUTES, minuteOfDay % 60)
            .putExtra(AlarmClock.EXTRA_MESSAGE, label)
            .putExtra(AlarmClock.EXTRA_SKIP_UI, true)
        try { act.startActivity(i) } catch (e: ActivityNotFoundException) { act.toast("No clock app found") }
    }

    /** Pasted trip JSON from the web import screen. */
    @JavascriptInterface
    fun importTrip(text: String) = act.runOnUiThread { act.importText(text) }

    /** An update file waiting to be merged into the trip (one-shot). */
    @JavascriptInterface
    fun takePatch(): String? = TripStore.takePending(act)

    @JavascriptInterface
    fun applyUpdate(json: String, summary: String) = act.runOnUiThread { act.applyUpdate(json, summary) }

    @JavascriptInterface
    fun shareText(name: String, text: String) = act.runOnUiThread { act.shareFile(name, text) }

    /** Address of the "Build with A·I" page (empty in local builds). */
    @JavascriptInterface
    fun docsUrl(): String = BuildConfig.DOCS_URL

    @JavascriptInterface
    fun pickTrip() = act.runOnUiThread { act.pickTripFile() }
}
