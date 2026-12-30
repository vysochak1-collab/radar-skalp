package ua.radar.skalp

import android.annotation.SuppressLint
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.media.AudioManager
import android.media.ToneGenerator
import android.os.Handler
import android.os.Looper
import android.os.VibrationEffect
import android.os.Vibrator
import androidx.core.app.NotificationCompat

/** Гучні команди: різний звук і вібрація для входу та закриття, щоб розрізняти не дивлячись. */
class Alerts(private val ctx: Context) {
    companion object { const val CH = "komandy" }
    private val nm = ctx.getSystemService(NotificationManager::class.java); private val h = Handler(Looper.getMainLooper())
    init { nm.createNotificationChannel(NotificationChannel(CH, "Команди входу й закриття", NotificationManager.IMPORTANCE_HIGH).apply { setSound(null, null); enableVibration(false) }) }   // звук і вібрацію робимо самі
    /** Команди рахунку. Уночі, коли «не турбувати», лишається тихе сповіщення. */
    fun on(e: AccountEvent, quiet: Boolean) { val usd = { x: Double -> num(x, 2) + " USDT" }; val n = 20 + when (e) { is AccountEvent.Enter -> e.d.p.coin; is AccountEvent.Close -> e.d.p.coin; is AccountEvent.Done -> e.x.coin; else -> "" }.hashCode().mod(1000)
        when (e) {
            is AccountEvent.Enter -> { if (!quiet) { beep(listOf(ToneGenerator.TONE_DTMF_1 to 200, ToneGenerator.TONE_DTMF_5 to 200, ToneGenerator.TONE_DTMF_9 to 400)); buzz(longArrayOf(0, 250, 120, 250)) }; note("ВХОДЬ ${e.d.p.side.arrow} ${e.d.p.side.ua} ${e.d.p.coin} на ${usd(e.d.p.value(e.d.p.entry))}", "Плече ×${e.lev}, маржа ${usd(e.d.p.value(e.d.p.entry) / e.lev)}. ${e.d.p.way.ua}. ${if (e.d.p.take > 0) "Тейк ${px(e.d.p.take)}. " else ""}Стоп ${px(e.d.p.stop)}, на ньому втрата ${usd(e.d.p.risk)}.", n) }
            is AccountEvent.Close -> { if (!quiet) { beep(List(3) { ToneGenerator.TONE_CDMA_EMERGENCY_RINGBACK to 170 }); buzz(longArrayOf(0, 400, 120, 400)) }; note("ЗАКРИВАЙ ${e.d.p.side.ua} ${e.d.p.coin}", "${e.d.why?.ua}. Зараз ${signed(e.d.p.floating(e.price))} USDT.", n) }
            is AccountEvent.Done -> { if (!quiet) buzz(longArrayOf(0, 300)); note("${e.x.coin}: ${e.x.why.ua.lowercase()}", "Результат ${signed(e.x.money)} USDT, ${signed(e.x.share * 100)}% рахунку.", n) }
            is AccountEvent.Transfer -> note(if (e.m.to > 0) "Місяць закрито: ${usd(e.m.to)} у сейф" else "Рік закрито: ${usd(-e.m.to)} із сейфа в роботу", "Переказ зробіть на біржі й натисніть «Зробив» у додатку.", 12)
        } }
    private fun beep(l: List<Pair<Int, Int>>) { if (!ctx.store.settings.value.sound) return
        val g = runCatching { ToneGenerator(AudioManager.STREAM_NOTIFICATION, 100) }.getOrNull() ?: return; var at = 0L
        for ((tone, ms) in l) { h.postDelayed({ runCatching { g.startTone(tone, ms) } }, at); at += ms + 70 }; h.postDelayed({ g.release() }, at + 200) }
    @SuppressLint("MissingPermission") private fun buzz(p: LongArray) { if (ctx.store.settings.value.vibrate) runCatching { ctx.getSystemService(Vibrator::class.java).vibrate(VibrationEffect.createWaveform(p, -1)) } }
    private fun note(t: String, s: String, id: Int = 10) {
        val b = NotificationCompat.Builder(ctx, CH).setSmallIcon(R.drawable.ic_radar).setContentTitle(t).setContentText(s).setPriority(NotificationCompat.PRIORITY_HIGH).setAutoCancel(true).setTimeoutAfter(180_000)
            .setContentIntent(PendingIntent.getActivity(ctx, 0, Intent(ctx, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE))
        ctx.packageManager.getLaunchIntentForPackage(MEXC_PKG)?.let { b.addAction(0, "Відкрити MEXC", PendingIntent.getActivity(ctx, 1, it, PendingIntent.FLAG_IMMUTABLE)) }
        nm.notify(id, b.build())
    }
}
