package app.waycraft

import android.content.Context
import org.json.JSONObject
import java.io.File

/** The trip lives only on this phone: app-private storage, excluded from backups. */
object TripStore {
    private fun tripFile(ctx: Context) = File(ctx.filesDir, "trip.json")
    private fun prefs(ctx: Context) = ctx.getSharedPreferences("trip", Context.MODE_PRIVATE)

    fun trip(ctx: Context): String? = tripFile(ctx).takeIf { it.exists() }?.readText()

    fun tripJson(ctx: Context): JSONObject? = try { trip(ctx)?.let { JSONObject(it) } } catch (e: Exception) { null }

    /** Returns an error message, or null if the text is a usable trip. */
    fun problem(text: String): String? = try {
        val o = JSONObject(text)
        when {
            o.optJSONObject("trip") == null -> "missing \"trip\""
            (o.optJSONArray("days")?.length() ?: 0) == 0 -> "missing \"days\""
            else -> null
        }
    } catch (e: Exception) { "not valid JSON" }

    fun saveTrip(ctx: Context, text: String, keepState: Boolean = false) {
        tripFile(ctx).writeText(text)
        if (!keepState) prefs(ctx).edit().remove("state").apply()   // choices/skips belong to the old trip
    }

    /** An update file changes part of a trip (a day, the packing list…). The web app merges it. */
    fun isPatch(text: String): Boolean = try { JSONObject(text).optString("waycraft") == "patch" } catch (e: Exception) { false }
    private fun pendingFile(ctx: Context) = File(ctx.filesDir, "update.json")
    fun savePending(ctx: Context, text: String) = pendingFile(ctx).writeText(text)
    fun takePending(ctx: Context): String? = pendingFile(ctx).takeIf { it.exists() }?.let { f -> f.readText().also { f.delete() } }

    /** Choices and skipped stops, mirrored from the web app so reminders follow them. */
    fun state(ctx: Context): JSONObject = try { JSONObject(prefs(ctx).getString("state", "{}") ?: "{}") } catch (e: Exception) { JSONObject() }
    fun saveState(ctx: Context, json: String) = prefs(ctx).edit().putString("state", json).apply()

    fun lastScheduled(ctx: Context) = prefs(ctx).getInt("scheduled", 0)
    fun setLastScheduled(ctx: Context, n: Int) = prefs(ctx).edit().putInt("scheduled", n).apply()
}
