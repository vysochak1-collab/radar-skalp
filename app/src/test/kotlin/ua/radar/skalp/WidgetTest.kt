package ua.radar.skalp

import android.content.ComponentName
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.ActivityInfo
import android.content.pm.PackageInfo
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config
import org.robolectric.shadows.ShadowSettings

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "w393dp-h852dp-420dpi")
class WidgetTest {
    private val app get() = RuntimeEnvironment.getApplication() as App
    private fun views(): List<View> = Class.forName("android.view.WindowManagerGlobal").let { c -> val g = c.getMethod("getInstance").invoke(null); @Suppress("UNCHECKED_CAST") (c.getDeclaredField("mViews").apply { isAccessible = true }.get(g) as List<View>).filterIsInstance<WidgetView>() }
    private fun touch(v: View, vararg p: Triple<Int, Float, Float>) = p.forEach { (a, x, y) -> val e = MotionEvent.obtain(0, 0, a, x, y, 0); v.dispatchTouchEvent(e); e.recycle() }
    private fun installMexc() {
        val pm = shadowOf(app.packageManager); val cn = ComponentName(MEXC_PKG, "$MEXC_PKG.Main")
        pm.installPackage(PackageInfo().apply { packageName = MEXC_PKG }); pm.addOrUpdateActivity(ActivityInfo().apply { packageName = MEXC_PKG; name = cn.className })
        pm.addIntentFilterForActivity(cn, IntentFilter(Intent.ACTION_MAIN).apply { addCategory(Intent.CATEGORY_LAUNCHER); addCategory(Intent.CATEGORY_DEFAULT) })
    }

    @Test fun `віджет тягнеться, розгортається і закривається`() {
        ShadowSettings.setCanDrawOverlays(true); installMexc()
        val c = Robolectric.buildService(RadarService::class.java, Intent(app, RadarService::class.java).setAction("show")).create().startCommand(0, 1)
        assertTrue(RadarService.running.value); assertTrue(RadarService.widget.value); assertNotNull(shadowOf(c.get()).lastForegroundNotification)
        val v = views().single() as WidgetView; val lp = v.layoutParams as WindowManager.LayoutParams; val x0 = lp.x; val y0 = lp.y; val d = app.resources.displayMetrics.density
        fun tap(x: Float, y: Float) = touch(v, Triple(MotionEvent.ACTION_DOWN, x, y), Triple(MotionEvent.ACTION_UP, x, y))
        touch(v, Triple(MotionEvent.ACTION_DOWN, 50f, 50f), Triple(MotionEvent.ACTION_MOVE, 250f, 350f), Triple(MotionEvent.ACTION_UP, 250f, 350f)); assertEquals(x0 + 200, lp.x); assertEquals(y0 + 300, lp.y); assertFalse(v.open)
        tap(50f, 50f); assertTrue(v.open); tap(190 * d, 180 * d); shadowOf(app).nextStartedActivity.let { assertEquals(MEXC_PKG, it.component?.packageName ?: it.`package`) }
        tap(232 * d, 20 * d); assertFalse(RadarService.widget.value); shadowOf(android.os.Looper.getMainLooper()).idle(); assertTrue(views().isEmpty()); assertTrue(RadarService.running.value); c.destroy(); assertFalse(RadarService.running.value)
    }
    @Test fun `без дозволу віджет не падає`() { ShadowSettings.setCanDrawOverlays(false); val c = Robolectric.buildService(RadarService::class.java, Intent(app, RadarService::class.java).setAction("show")).create().startCommand(0, 1); assertFalse(RadarService.widget.value); c.destroy() }
}
