package ua.radar.skalp

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.IBinder
import android.os.PowerManager
import android.provider.Settings
import androidx.core.app.NotificationCompat
import androidx.core.app.ServiceCompat
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.launch

/** Фонова робота: щогодини нова відповідь, між ними стеження за стопами й тейками. */
class RadarService : Service() {
    companion object {
        val running = MutableStateFlow(false); val widget = MutableStateFlow(false)
        private const val START = "start"; private const val STOP = "stop"; private const val SHOW = "show"; private const val HIDE = "hide"; private const val CH = "fon"; private const val WAKE = 15 * 60_000L
        private fun go(c: Context, a: String) = c.startForegroundService(Intent(c, RadarService::class.java).setAction(a))
        fun start(c: Context) = go(c, START)
        fun showWidget(c: Context) = go(c, SHOW)
        fun hideWidget(c: Context) { if (running.value) go(c, HIDE) }
        fun stop(c: Context) { c.stopService(Intent(c, RadarService::class.java)) }
        /** Один рядок про стан рахунку для сповіщення. */
        fun line(a: Account, px: Map<String, Double>, state: String): String { val new = a.deals.count { it.step == Step.NEW }; val out = a.deals.count { it.step == Step.CLOSE }; val open = a.deals.size - new; val r = a.deals.filter { it.step != Step.NEW }.sumOf { it.p.floating(px[it.p.coin] ?: it.p.entry) - it.p.paid }
            return when { out > 0 -> "Закрийте: ${a.deals.filter { it.step == Step.CLOSE }.joinToString { it.p.coin }}"; new > 0 -> "Нові входи: ${a.deals.filter { it.step == Step.NEW }.joinToString { "${it.p.side.arrow} ${it.p.coin}" }}"; open > 0 -> "Відкрито угод: $open, разом ${signed(r)} USDT"; state.isNotEmpty() -> state; else -> "Чекаю сигналу, 20 монет" } }
    }
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main); private var overlay: Overlay? = null; private var wake: PowerManager.WakeLock? = null; private var active = false
    override fun onBind(i: Intent?): IBinder? = null
    override fun onStartCommand(i: Intent?, flags: Int, id: Int): Int {
        if (i?.action == STOP) { stopSelf(); return START_NOT_STICKY }
        if (!active) begin()
        when (i?.action) { SHOW -> show(); HIDE -> hide(); null -> if (store.widgetOn) show() }
        return START_STICKY
    }
    private fun nm() = getSystemService(NotificationManager::class.java)
    private fun begin() {
        active = true; nm().createNotificationChannel(NotificationChannel(CH, "Фонова робота", NotificationManager.IMPORTANCE_LOW).apply { setShowBadge(false) })
        ServiceCompat.startForeground(this, 1, status("Запуск…"), if (Build.VERSION.SDK_INT >= 34) ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE else 0)
        wake = getSystemService(PowerManager::class.java).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "skalp:fon").apply { setReferenceCounted(false); acquire(WAKE) }
        mind.acquire(); running.value = true
        scope.launch { var old = ""; var k = 0; while (true) { if (++k % 15 == 0) wake?.acquire(WAKE); val s = line(mind.book.state.value, mind.book.prices.value, mind.state.value); if (s != old) { old = s; nm().notify(1, status(s)) }; delay(20_000) } }
        scope.launch { mind.book.events.collect { if (it is AccountEvent.Enter || it is AccountEvent.Close) overlay?.wake() } }
    }
    private fun show() { if (!Settings.canDrawOverlays(this)) return; if (overlay == null) overlay = Overlay(this, scope) { hide() }.also { it.attach() }; widget.value = true; store.widgetOn = true }
    private fun hide() { overlay?.detach(); overlay = null; widget.value = false; store.widgetOn = false }
    override fun onDestroy() { overlay?.detach(); overlay = null; widget.value = false; if (active) { mind.release(); active = false }; wake?.let { if (it.isHeld) it.release() }; running.value = false; scope.cancel(); super.onDestroy() }
    private fun status(t: String): Notification = NotificationCompat.Builder(this, CH).setSmallIcon(R.drawable.ic_radar).setContentTitle("Радар Скальп працює").setContentText(t).setOngoing(true).setOnlyAlertOnce(true).setSilent(true)
        .setContentIntent(PendingIntent.getActivity(this, 0, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE)).addAction(0, "Зупинити", PendingIntent.getService(this, 2, Intent(this, RadarService::class.java).setAction(STOP), PendingIntent.FLAG_IMMUTABLE)).build()
}
