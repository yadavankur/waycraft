package app.waycraft

import android.app.AlarmManager
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.os.Build
import org.json.JSONArray
import org.json.JSONObject
import java.time.LocalDate
import java.time.LocalTime
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.Locale

/**
 * Turns the trip into timed notifications:
 *  - day alerts (wake-up at the time, others 10 min ahead)
 *  - "leave in 10 min" for every travel leg (time − travel − spare)
 *  - 15 min before booked time slots ("timed")
 * Times in the trip are local to where you are; zone = stop.tz ?: day.tz ?: ui.timezone.
 */
object Reminders {
    const val CHANNEL = "trip-reminders"
    private const val MAX = 400   // Android caps alarms per app at 500
    private val TRANSIT = setOf("train", "bus", "taxi")

    data class Event(val atMillis: Long, val title: String, val text: String)

    fun ensureChannel(ctx: Context) {
        val nm = ctx.getSystemService(NotificationManager::class.java)
        if (nm.getNotificationChannel(CHANNEL) == null) {
            val ch = NotificationChannel(CHANNEL, ctx.getString(R.string.channel_name), NotificationManager.IMPORTANCE_HIGH)
            ch.description = ctx.getString(R.string.channel_desc)
            nm.createNotificationChannel(ch)
        }
    }

    private val clock = DateTimeFormatter.ofPattern("h:mm a", Locale.ENGLISH)

    private fun minutes(t: String): Int { val p = t.split(":"); return p[0].trim().toInt() * 60 + p[1].trim().toInt() }

    private fun at(date: String, min: Int, zone: String): Long {
        val base = LocalDate.parse(date).atStartOfDay(ZoneId.of(zone))
        return base.plusMinutes(min.toLong()).toInstant().toEpochMilli()
    }

    private fun hhmm(min: Int): String = LocalTime.of(((min % 1440) + 1440) % 1440 / 60, ((min % 60) + 60) % 60).format(clock).lowercase(Locale.ENGLISH)

    private fun JSONArray?.objects(): List<JSONObject> {
        val arr = this ?: return emptyList()
        return (0 until arr.length()).mapNotNull { arr.optJSONObject(it) }
    }

    fun events(trip: JSONObject, state: JSONObject): List<Event> {
        val out = mutableListOf<Event>()
        val defZone = trip.optJSONObject("ui")?.optString("timezone")?.takeIf { it.isNotBlank() } ?: "UTC"
        val choices = state.optJSONObject("choice") ?: JSONObject()
        val skip = state.optJSONObject("skip") ?: JSONObject()
        val times = state.optJSONObject("times") ?: JSONObject()      // stops pushed back by one moved to this day
        val wetAlerts = state.optJSONObject("alerts") ?: JSONObject()  // a wet-weather plan can replace the day's alerts
        val added = state.optJSONArray("added").objects()
        for (day in trip.optJSONArray("days").objects()) {
            val date = day.optString("date")
            val dayZone = day.optString("tz").ifBlank { defZone }
            val title = day.optString("title")

            val alertEvents = mutableListOf<Pair<Boolean, Event>>()
            for (a in (wetAlerts.optJSONArray(date) ?: day.optJSONArray("alerts")).objects()) {
                val t = a.optString("time")
                if (t.isBlank()) continue
                val label = a.optString("label").ifBlank { "Reminder" }
                if (a.optString("type") == "alarm") alertEvents += true to Event(at(date, minutes(t), dayZone), "⏰ $label", "$title · ${hhmm(minutes(t))}")
                else alertEvents += false to Event(at(date, minutes(t) - 10, dayZone), "In 10 min: $label", "$title · ${hhmm(minutes(t))}")
            }

            val stops = day.optJSONArray("stops").objects().toMutableList()
            day.optJSONObject("choice")?.let { ch ->
                val sel = if (choices.has(date)) choices.optString(date) else ch.optString("selected")
                ch.optJSONArray("options").objects().firstOrNull { it.optString("key") == sel }?.let { stops += it.optJSONArray("stops").objects() }
            }
            added.filter { it.optString("date") == date }.forEach { stops += it.optJSONArray("stops").objects() }
            fun timeOf(s: JSONObject) = times.optString(s.optString("id")).ifBlank { s.optString("time") }
            // Same rule as the app: no "leave" row for the day's first stop or for a leg that is part of a train/bus/taxi ride.
            var prevType = ""
            val dayEvents = mutableListOf<Event>()
            for (s in stops.sortedBy { st -> timeOf(st).let { if (it.isBlank()) 0 else minutes(it) } }) {
                if (skip.optBoolean(s.optString("id"), false)) continue
                val afterTransit = prevType.isEmpty() || prevType in TRANSIT   // first stop's leave is covered by the day's alerts
                prevType = s.optString("type")
                val time = timeOf(s)
                if (time.isBlank()) continue
                val zone = s.optString("tz").ifBlank { dayZone }
                val arrive = minutes(time)
                val name = s.optString("title")
                val tr = s.optJSONObject("travel")
                if (tr != null && !s.optBoolean("inPark", false) && !afterTransit) {
                    val mins = tr.optInt("minutes", 0); val spare = tr.optInt("bufferMinutes", 0)
                    val leave = arrive - mins - spare
                    val how = when (tr.optString("mode")) { "walk" -> "walk"; "train" -> "by train"; "bus" -> "by bus"; "taxi" -> "by taxi"; else -> "" }
                    val head = if (s.optString("type") == "flight") "Head to the gate in 10 min" else "Leave in 10 min"
                    dayEvents += Event(at(date, leave - 10, zone), "$head · ${hhmm(leave)}", "$name · $mins min $how, arrive ${hhmm(arrive)}".replace("  ", " "))
                }
                val timed = s.optString("timed")
                if (timed.isNotBlank()) {
                    val start = Regex("(\\d{1,2}):(\\d{2})").find(timed)?.value?.let { minutes(it) } ?: arrive
                    dayEvents += Event(at(date, start - 15, zone), "🕒 $name in 15 min", "Your slot: $timed")
                }
            }
            out += dayEvents
            for ((isAlarm, e) in alertEvents) {
                if (isAlarm || dayEvents.none { kotlin.math.abs(it.atMillis - e.atMillis) <= 5 * 60_000L }) out += e
            }
        }
        return out.sortedBy { it.atMillis }
    }

    /** Cancel everything we set before, then schedule the future events. Safe to call any time. */
    fun scheduleAll(ctx: Context): Int {
        ensureChannel(ctx)
        val am = ctx.getSystemService(AlarmManager::class.java)
        val before = TripStore.lastScheduled(ctx)
        for (i in 0 until before) am.cancel(pending(ctx, i, null))
        val trip = TripStore.tripJson(ctx) ?: run { TripStore.setLastScheduled(ctx, 0); TripWidget.refresh(ctx); return 0 }
        val now = System.currentTimeMillis()
        val list = if (BuildConfig.REMINDERS) events(trip, TripStore.state(ctx)).filter { it.atMillis > now }.take(MAX) else emptyList()
        val exact = Build.VERSION.SDK_INT < Build.VERSION_CODES.S || am.canScheduleExactAlarms()
        list.forEachIndexed { i, e ->
            val pi = pending(ctx, i, e)
            if (exact) am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, e.atMillis, pi)
            else am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, e.atMillis, pi)
        }
        TripStore.setLastScheduled(ctx, list.size)
        TripWidget.refresh(ctx)
        return list.size
    }

    private fun pending(ctx: Context, i: Int, e: Event?): PendingIntent {
        val intent = Intent(ctx, ReminderReceiver::class.java).setAction("app.waycraft.REMIND.$i")
        if (e != null) intent.putExtra("title", e.title).putExtra("text", e.text).putExtra("id", i)
        return PendingIntent.getBroadcast(ctx, i, intent, PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
    }
}
