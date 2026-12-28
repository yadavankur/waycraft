package app.waycraft

import android.app.AlarmManager
import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.view.View
import android.widget.RemoteViews
import org.json.JSONArray
import org.json.JSONObject
import java.time.LocalDate
import java.time.ZoneId
import java.time.ZonedDateTime
import java.time.format.DateTimeFormatter
import java.time.temporal.ChronoUnit
import java.util.Locale

/**
 * Home-screen widget: what's next, when to leave for it, and what comes after.
 * Before the trip it counts down; after the last stop of a day it shows tomorrow's wake-up.
 * It redraws itself at the next moment something changes (a leave time or an arrival).
 */
class TripWidget : AppWidgetProvider() {

    override fun onUpdate(ctx: Context, mgr: AppWidgetManager, ids: IntArray) = refresh(ctx)

    override fun onReceive(ctx: Context, intent: Intent) {
        if (intent.action == ACTION_TICK) refresh(ctx) else super.onReceive(ctx, intent)
    }

    override fun onDisabled(ctx: Context) {
        ctx.getSystemService(AlarmManager::class.java).cancel(tick(ctx))
    }

    companion object {
        private const val ACTION_TICK = "app.waycraft.WIDGET_TICK"
        private val TRANSIT = setOf("train", "bus", "taxi")
        private val EMO = mapOf("flight" to "✈️", "train" to "🚆", "bus" to "🚌", "taxi" to "🚕", "walk" to "🚶", "sight" to "📍",
            "food" to "🍽️", "shop" to "🛍️", "hotel" to "🏨", "checkout" to "🧳", "rest" to "🛋️")
        private val clock = DateTimeFormatter.ofPattern("h:mm a", Locale.ENGLISH)
        private val dayFmt = DateTimeFormatter.ofPattern("EEE d MMM", Locale.ENGLISH)

        private class Item(val day: Int, val date: String, val title: String, val emoji: String,
                           val arrive: ZonedDateTime, val leave: ZonedDateTime?, val travelEmoji: String, val timed: String)

        private class Day(val date: String, val title: String, val zone: ZoneId, val wake: ZonedDateTime?)

        private fun JSONArray?.objects(): List<JSONObject> {
            val arr = this ?: return emptyList()
            val out = ArrayList<JSONObject>()
            for (i in 0 until arr.length()) arr.optJSONObject(i)?.let { out.add(it) }
            return out
        }

        private fun minutes(t: String): Int? {
            val m = Regex("^\\s*(\\d{1,2}):(\\d{2})").find(t) ?: return null
            return m.groupValues[1].toInt() * 60 + m.groupValues[2].toInt()
        }

        private fun zoneOf(id: String, fallback: ZoneId): ZoneId = try { if (id.isBlank()) fallback else ZoneId.of(id) } catch (e: Exception) { fallback }

        private fun at(date: String, min: Int, zone: ZoneId): ZonedDateTime =
            LocalDate.parse(date.take(10)).atStartOfDay(zone).plusMinutes(min.toLong())

        private fun fmt(t: ZonedDateTime) = t.format(clock).lowercase(Locale.ENGLISH)

        /** Every timed stop of the trip in order, with the same choice/skip/leave rules as the app. */
        private fun build(trip: JSONObject, state: JSONObject): Pair<List<Day>, List<Item>> {
            val defZone = zoneOf(trip.optJSONObject("ui")?.optString("timezone") ?: "", ZoneId.systemDefault())
            val choices = state.optJSONObject("choice") ?: JSONObject()
            val skip = state.optJSONObject("skip") ?: JSONObject()
            val times = state.optJSONObject("times") ?: JSONObject()      // stops pushed back by one moved to this day
            val wetAlerts = state.optJSONObject("alerts") ?: JSONObject()
            val added = state.optJSONArray("added").objects()
            val days = ArrayList<Day>()
            val items = ArrayList<Item>()
            trip.optJSONArray("days").objects().forEachIndexed { di, day ->
                val date = day.optString("date").take(10)
                if (date.length < 10) return@forEachIndexed
                val dz = zoneOf(day.optString("tz"), defZone)
                val wakeMin = (wetAlerts.optJSONArray(date) ?: day.optJSONArray("alerts")).objects().firstOrNull { it.optString("type") == "alarm" }?.let { minutes(it.optString("time")) }
                days.add(Day(date, day.optString("title"), dz, wakeMin?.let { at(date, it, dz) }))

                val stops = ArrayList(day.optJSONArray("stops").objects())
                day.optJSONObject("choice")?.let { ch ->
                    val sel = if (choices.has(date)) choices.optString(date) else ch.optString("selected")
                    ch.optJSONArray("options").objects().firstOrNull { it.optString("key") == sel }?.let { stops.addAll(it.optJSONArray("stops").objects()) }
                }
                added.filter { it.optString("date") == date }.forEach { stops.addAll(it.optJSONArray("stops").objects()) }
                fun timeOf(s: JSONObject) = times.optString(s.optString("id")).ifBlank { s.optString("time") }
                stops.sortBy { minutes(timeOf(it)) ?: 0 }
                var prevType = ""
                for (s in stops) {
                    if (skip.optBoolean(s.optString("id"), false)) continue
                    val afterTransit = prevType.isEmpty() || prevType in TRANSIT
                    val type = s.optString("type")
                    prevType = type
                    val arriveMin = minutes(timeOf(s)) ?: continue
                    val z = zoneOf(s.optString("tz"), dz)
                    val arrive = at(date, arriveMin, z)
                    val tr = s.optJSONObject("travel")
                    var leave: ZonedDateTime? = null
                    var how = ""
                    if (tr != null && !s.optBoolean("inPark", false) && !afterTransit) {
                        leave = arrive.minusMinutes((tr.optInt("minutes", 0) + tr.optInt("bufferMinutes", 0)).toLong())
                        how = EMO[tr.optString("mode")] ?: "🚶"
                    }
                    val emoji = s.optString("emoji").ifBlank { EMO[type] ?: "📍" }
                    items.add(Item(di, date, s.optString("title"), emoji, arrive, leave, how, s.optString("timed")))
                }
            }
            return days to items
        }

        fun refresh(ctx: Context) {
            val mgr = AppWidgetManager.getInstance(ctx)
            val ids = mgr.getAppWidgetIds(ComponentName(ctx, TripWidget::class.java))
            if (ids.isEmpty()) return
            val v = RemoteViews(ctx.packageName, R.layout.widget_trip)
            val open = PendingIntent.getActivity(ctx, 0, Intent(ctx, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
            v.setOnClickPendingIntent(R.id.w_root, open)
            val nextTick = try { fill(ctx, v) } catch (e: Exception) {
                show(v, "Waycraft", "Tap to open your trip", null, null); null
            }
            mgr.updateAppWidget(ids, v)
            schedule(ctx, nextTick)
        }

        private fun show(v: RemoteViews, head: String, big: String, line: String?, sub: String?) {
            v.setTextViewText(R.id.w_head, head)
            v.setTextViewText(R.id.w_big, big)
            v.setTextViewText(R.id.w_line, line ?: "")
            v.setViewVisibility(R.id.w_line, if (line.isNullOrBlank()) View.GONE else View.VISIBLE)
            v.setTextViewText(R.id.w_sub, sub ?: "")
            v.setViewVisibility(R.id.w_sub, if (sub.isNullOrBlank()) View.GONE else View.VISIBLE)
        }

        /** Fills the views and returns when the widget should next redraw. */
        private fun fill(ctx: Context, v: RemoteViews): Long? {
            val trip = TripStore.tripJson(ctx) ?: run { show(v, "Waycraft", "No trip yet", "Tap to open a trip file", null); return null }
            val (days, items) = build(trip, TripStore.state(ctx))
            val now = ZonedDateTime.now()
            if (days.isEmpty()) { show(v, "Waycraft", "Tap to open your trip", null, null); return null }

            val next = items.firstOrNull { it.arrive.isAfter(now) }
            if (next == null) {
                val endOfLast = LocalDate.parse(days.last().date).plusDays(1).atStartOfDay(days.last().zone)
                return if (now.isBefore(endOfLast)) {
                    val d = days.last()
                    show(v, d.title, "That's everything for today", null, "Last day of the trip"); endOfLast.toInstant().toEpochMilli()
                } else { show(v, "Waycraft", "Trip finished", "Welcome home 🪷", null); null }
            }
            val d = days.getOrNull(next.day) ?: days.first()
            val nextDayStart = LocalDate.parse(next.date).atStartOfDay(d.zone)

            // Before the trip: countdown.
            if (next.day == 0 && items.firstOrNull() === next && now.isBefore(nextDayStart)) {
                val n = ChronoUnit.DAYS.between(now.withZoneSameInstant(d.zone).toLocalDate(), nextDayStart.toLocalDate())
                val big = if (n <= 1) "Tomorrow: ${d.title}" else "$n days to go"
                show(v, "Waycraft · ${trip.optJSONObject("trip")?.optString("name") ?: ""}".trimEnd(' ', '·'), big,
                    d.wake?.let { "⏰ Get up at ${fmt(it)}" } ?: "${next.emoji} First: ${next.title} · ${fmt(next.arrive)}",
                    LocalDate.parse(next.date).format(dayFmt))
                return nextDayStart.toInstant().toEpochMilli()
            }

            // The rest of today is done: show tomorrow.
            if (now.isBefore(nextDayStart)) {
                show(v, "Tonight", "Tomorrow: ${d.title}",
                    d.wake?.let { "⏰ Get up at ${fmt(it)}" } ?: "${next.emoji} ${next.title} · ${fmt(next.arrive)}",
                    LocalDate.parse(next.date).format(dayFmt))
                return nextDayStart.toInstant().toEpochMilli()
            }

            // During the day.
            val after = items.getOrNull(items.indexOf(next) + 1)?.takeIf { it.day == next.day }
            val leave = next.leave
            val line = when {
                leave == null -> null
                leave.isAfter(now) -> "${next.travelEmoji} Leave at ${fmt(leave)}"
                else -> "${next.travelEmoji} On the way · arrive ${fmt(next.arrive)}"
            }
            val big = "${next.emoji} ${next.title}"
            val head = "${d.title} · ${fmt(next.arrive)}" + if (next.timed.isNotBlank()) " 🕒" else ""
            show(v, head, big, line, after?.let { "Then ${it.emoji} ${it.title} · ${fmt(it.arrive)}" })
            val t = if (leave != null && leave.isAfter(now)) leave else next.arrive
            return t.toInstant().toEpochMilli()
        }

        private fun tick(ctx: Context): PendingIntent = PendingIntent.getBroadcast(ctx, 9001,
            Intent(ctx, TripWidget::class.java).setAction(ACTION_TICK), PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)

        private fun schedule(ctx: Context, at: Long?) {
            val am = ctx.getSystemService(AlarmManager::class.java)
            val pi = tick(ctx)
            am.cancel(pi)
            if (at == null) return
            val t = maxOf(at + 1_000L, System.currentTimeMillis() + 60_000L)
            am.setWindow(AlarmManager.RTC, t, 60_000L, pi)
        }
    }
}
