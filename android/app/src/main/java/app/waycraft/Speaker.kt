package app.waycraft

import android.content.Context
import android.speech.tts.TextToSpeech
import java.util.Locale

/** Reads place names and phrases aloud with the phone's own (offline-capable) voices. */
class Speaker(ctx: Context) : TextToSpeech.OnInitListener {
    private val tts = TextToSpeech(ctx.applicationContext, this)
    @Volatile private var ready = false

    override fun onInit(status: Int) { ready = status == TextToSpeech.SUCCESS }

    fun canSpeak(lang: String): Boolean =
        ready && tts.isLanguageAvailable(Locale.forLanguageTag(lang)) >= TextToSpeech.LANG_AVAILABLE

    fun speak(text: String, lang: String) {
        if (!ready) return
        tts.setLanguage(Locale.forLanguageTag(lang))
        tts.setSpeechRate(0.85f)
        tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "trip")
    }

    fun shutdown() = tts.shutdown()
}
