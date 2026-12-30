package ua.radar.skalp

import android.app.Application
import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.net.Uri
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import ua.radar.core.Side
import java.util.Locale
import kotlin.math.abs
import kotlin.math.ceil
import kotlin.math.log10

class App : Application() {
    val store by lazy { Store(this) }; val mind by lazy { Mind(this) }; val onovlennia by lazy { Onovlennia(this) }; val potik by lazy { Potik { mind.book.terms[it]?.size } }
    override fun onCreate() { super.onCreate(); val a = Alerts(this); CoroutineScope(SupervisorJob() + Dispatchers.Main).launch { mind.book.events.collect { a.on(it, mind.book.asleep(System.currentTimeMillis() / 1000)) } } }
}
val Context.onovlennia get() = (applicationContext as App).onovlennia
val Context.potik get() = (applicationContext as App).potik
val Context.mind get() = (applicationContext as App).mind
val Context.store get() = (applicationContext as App).store
const val MEXC_PKG = "com.mexcpro.client"

fun Context.openMexc(coin: String = "SOL") {
    val i = packageManager.getLaunchIntentForPackage(MEXC_PKG) ?: Intent(Intent.ACTION_VIEW, Uri.parse("https://www.mexc.com/futures/${coin}_USDT"))
    try { startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) } catch (_: ActivityNotFoundException) {}
}
private val UA = Locale("uk", "UA")
fun px(x: Double, digits: Int? = null): String { val d = digits ?: if (x <= 0) 2 else ((if (x < .5) 5 else 4) - ceil(log10(x)).toInt()).coerceIn(0, 10); return String.format(UA, "%,.${d}f", x) }
fun num(x: Double, d: Int = 0) = String.format(UA, "%,.${d}f", x)
fun signed(x: Double, d: Int = 2) = (if (x >= 0) "+" else "−") + String.format(UA, "%,.${d}f", abs(x))
fun share(x: Double, d: Int = 0) = String.format(UA, "%.${d}f%%", x * 100)
fun dateAt(t: Long): String = java.time.format.DateTimeFormatter.ofPattern("dd.MM HH:mm:ss").format(java.time.Instant.ofEpochSecond(t).atZone(java.time.ZoneId.systemDefault()))
fun timeAt(t: Long): String = java.time.format.DateTimeFormatter.ofPattern("HH:mm").format(java.time.Instant.ofEpochSecond(t).atZone(java.time.ZoneId.systemDefault()))
val Side.arrow get() = if (this == Side.LONG) "▲" else "▼"
