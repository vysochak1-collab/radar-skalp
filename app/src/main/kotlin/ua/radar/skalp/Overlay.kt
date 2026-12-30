package ua.radar.skalp

import android.annotation.SuppressLint
import android.content.Context
import android.content.Intent
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.PixelFormat
import android.graphics.Typeface
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.ViewConfiguration
import android.view.WindowManager
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.launch
import ua.radar.core.Side
import kotlin.math.hypot

/** Плаваючий віджет поверх MEXC: згорнутий — кружок із підсумком, розгорнутий — картка угоди. Тягнеться пальцем. */
class Overlay(private val ctx: Context, private val scope: CoroutineScope, private val onClose: () -> Unit) {
    private val wm = ctx.getSystemService(WindowManager::class.java); private val view = WidgetView(ctx); private var job: Job? = null; private val book get() = ctx.mind.book
    private val lp = WindowManager.LayoutParams(view.wantW(), view.wantH(), WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
        WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS, PixelFormat.TRANSLUCENT).apply { gravity = Gravity.TOP or Gravity.START; x = ctx.store.widgetX; y = ctx.store.widgetY }

    @SuppressLint("ClickableViewAccessibility")
    fun attach() {
        val slop = ViewConfiguration.get(ctx).scaledTouchSlop; var dx = 0f; var dy = 0f; var sx = 0; var sy = 0; var moved = false
        view.setOnTouchListener { _, e ->
            when (e.actionMasked) {
                MotionEvent.ACTION_DOWN -> { dx = e.rawX; dy = e.rawY; sx = lp.x; sy = lp.y; moved = false }
                MotionEvent.ACTION_MOVE -> { if (hypot(e.rawX - dx, e.rawY - dy) > slop) moved = true
                    if (moved) { lp.x = sx + (e.rawX - dx).toInt(); lp.y = sy + (e.rawY - dy).toInt(); clamp(); wm.updateViewLayout(view, lp) } }
                MotionEvent.ACTION_UP -> if (moved) { ctx.store.widgetX = lp.x; ctx.store.widgetY = lp.y } else tap(e.x, e.y)
            }
            true
        }
        clamp(); wm.addView(view, lp)
        job = scope.launch { combine(book.state, book.prices) { a, p -> a to p }.collect { (a, p) -> view.put(a, p) } }
    }
    private fun clamp() { val m = ctx.resources.displayMetrics; lp.x = lp.x.coerceIn(0, (m.widthPixels - lp.width).coerceAtLeast(0)); lp.y = lp.y.coerceIn(0, (m.heightPixels - lp.height).coerceAtLeast(0)) }
    private fun size() { lp.width = view.wantW(); lp.height = view.wantH(); clamp(); wm.updateViewLayout(view, lp); view.invalidate() }
    private fun app() = ctx.startActivity(Intent(ctx, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    private fun tap(x: Float, y: Float) { val d = view.deal; val t = System.currentTimeMillis() / 1000
        when (view.hit(x, y)) {
            WidgetView.Hit.TOGGLE -> { view.open = !view.open; size() }
            WidgetView.Hit.NEXT -> view.next()
            WidgetView.Hit.LEFT -> when (d?.step) { null -> app(); Step.NEW -> book.entered(d.p.coin, t); Step.CLOSE -> book.shut(d.p.coin, t); Step.OPEN -> app() }
            WidgetView.Hit.RIGHT -> ctx.openMexc(d?.p?.coin ?: "BTC")
            WidgetView.Hit.CLOSE -> onClose()
        }
    }
    /** Новий вхід або команда закрити: розгортаємо картку, щоб кнопки були під пальцем. */
    fun wake() { view.first(); if (!view.open) { view.open = true; size() } }
    fun detach() { job?.cancel(); runCatching { wm.removeView(view) } }
}

class WidgetView(ctx: Context) : View(ctx) {
    enum class Hit { TOGGLE, LEFT, RIGHT, CLOSE, NEXT }
    var open = false; private var list: List<Deal> = emptyList(); private var px: Map<String, Double> = emptyMap(); private var at = 0
    /** Спершу те, що вимагає дії. */
    fun put(a: Account, p: Map<String, Double>) { val old = deal?.p?.coin; list = a.deals.sortedBy { when (it.step) { Step.CLOSE -> 0; Step.NEW -> 1; Step.OPEN -> 2 } }; px = p; at = if (list.any { it.step != Step.OPEN }) 0 else list.indexOfFirst { it.p.coin == old }.coerceAtLeast(0); invalidate() }
    val deal get() = list.getOrNull(at)
    fun next() { if (list.isNotEmpty()) at = (at + 1) % list.size; invalidate() }
    fun first() { at = 0; invalidate() }
    private val d = resources.displayMetrics.density; private val p = Paint(Paint.ANTI_ALIAS_FLAG); private val bold = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
    fun wantW() = ((if (open) 252 else 76) * d).toInt()
    fun wantH() = ((if (open) 204 else 76) * d).toInt()
    private val btnY get() = 150 * d
    fun hit(x: Float, y: Float): Hit = when { !open -> Hit.TOGGLE; y < 40 * d && x > 208 * d -> Hit.CLOSE; y < 40 * d && x > 164 * d && list.size > 1 -> Hit.NEXT; y >= btnY && x < 126 * d -> Hit.LEFT; y >= btnY -> Hit.RIGHT; else -> Hit.TOGGLE }
    private fun col(s: Side) = if (s == Side.LONG) UP else DOWN
    private fun result(x: Deal) = x.p.floating(px[x.p.coin] ?: x.p.entry) - x.p.paid
    override fun onDraw(c: Canvas) = if (open) panel(c) else bubble(c)
    private fun text(c: Canvas, s: String, x: Float, y: Float, size: Float, color: Int, b: Boolean = false, a: Paint.Align = Paint.Align.LEFT) { p.style = Paint.Style.FILL; p.textSize = size * d; p.color = color; p.typeface = if (b) bold else Typeface.DEFAULT; p.textAlign = a; c.drawText(s, x, y, p) }
    private fun bubble(c: Canvas) { val cx = width / 2f; val m = Paint.Align.CENTER; val q = deal; val act = q != null && q.step != Step.OPEN
        p.style = Paint.Style.FILL; p.color = if (q?.step == Step.CLOSE) CLOSE else BG; c.drawCircle(cx, cx, cx - 4 * d, p); p.style = Paint.Style.STROKE; p.strokeWidth = 4 * d; p.color = if (act) col(q!!.p.side) else LINE; c.drawCircle(cx, cx, cx - 6 * d, p)
        if (q == null) { text(c, "Чекаю", cx, cx + 1 * d, 13f, INK, true, m); text(c, "сигналу", cx, cx + 15 * d, 11f, MUTED, a = m); return }
        if (act) { text(c, if (q.step == Step.NEW) "ВХОДЬ" else "ЗАКРИЙ", cx, cx - 2 * d, 12f, INK, true, m); text(c, q.p.coin, cx, cx + 14 * d, 13f, INK, true, m); return }
        val r = list.filter { it.step == Step.OPEN }.sumOf { result(it) }; text(c, "Угод ${list.size}", cx, cx - 6 * d, 11f, MUTED, a = m); text(c, signed(r, if (kotlin.math.abs(r) >= 100) 0 else 1), cx, cx + 13 * d, 16f, if (r >= 0) UP else DOWN, true, m) }
    private fun panel(c: Canvas) { val w = width.toFloat(); val h = height.toFloat(); val r = 16 * d; val q = deal; val alarm = q?.step == Step.CLOSE; val fresh = q?.step == Step.NEW; val sub = if (alarm) INK else MUTED
        p.style = Paint.Style.FILL; p.color = if (alarm) CLOSE else BG; c.drawRoundRect(0f, 0f, w, h, r, r, p); p.style = Paint.Style.STROKE; p.strokeWidth = (if (fresh) 3 else 1) * d; p.color = if (fresh) col(q!!.p.side) else LINE; c.drawRoundRect(d, d, w - d, h - d, r, r, p)
        text(c, "✕", w - 20 * d, 26 * d, 15f, sub, a = Paint.Align.CENTER); val x = 14 * d; val rx = w - 14 * d; val rt = Paint.Align.RIGHT
        if (q == null) { text(c, "Чекаю сигналу", x, 27 * d, 14f, INK, true); text(c, "Перевіряю 20 монет щогодини.", x, 62 * d, 12.5f, MUTED); text(c, "Коли з'явиться вхід, картка", x, 86 * d, 12.5f, MUTED); text(c, "розгорнеться сама.", x, 104 * d, 12.5f, MUTED); buttons(c, w, h, "Додаток", "MEXC", INK, ACCENT); return }
        val t = q.p; if (list.size > 1) text(c, "${at + 1}/${list.size} ›", w - 48 * d, 26 * d, 13f, sub, a = rt)
        text(c, "${t.side.arrow} ${t.coin} ${t.side.ua}", x, 27 * d, 14f, if (alarm) INK else col(t.side), true); text(c, if (fresh) "ВХОДЬ" else if (alarm) "ЗАКРИВАЙ" else "ТРИМАЙ", x, 62 * d, if (alarm) 21f else 24f, INK, true)
        val m = result(q); if (fresh) text(c, "${num(t.value(t.entry))} USDT", rx, 62 * d, 15f, INK, true, rt) else text(c, signed(m), rx, 62 * d, 20f, if (alarm) INK else if (m >= 0) UP else DOWN, true, rt)
        text(c, t.way.ua, x, 80 * d, 11.5f, sub); text(c, if (fresh) "плече ×${ua.radar.core.Ryzyk.leverage(t)}" else "${signed(m / t.risk, 1)}R", rx, 80 * d, 11.5f, sub, a = rt)
        text(c, "вхід ${px(t.entry)}", x, 108 * d, 12f, sub); text(c, "зараз ${px(px[t.coin] ?: t.entry)}", rx, 108 * d, 12f, sub, a = rt); text(c, "стоп ${px(t.stop)}", x, 130 * d, 12f, if (alarm) INK else DOWN); if (t.take > 0) text(c, "тейк ${px(t.take)}", rx, 130 * d, 12f, if (alarm) INK else UP, a = rt)
        buttons(c, w, h, if (fresh) "Я увійшов" else if (alarm) "Я закрив" else "Додаток", "MEXC", if (alarm) INK else ACCENT, INK) }
    private fun buttons(c: Canvas, w: Float, h: Float, a: String, b: String, ca: Int, cb: Int) { p.color = LINE; p.style = Paint.Style.STROKE; p.strokeWidth = d; c.drawLine(0f, btnY, w, btnY, p); c.drawLine(w / 2, btnY, w / 2, h, p); text(c, a, w / 4, btnY + 33 * d, 14f, ca, true, Paint.Align.CENTER); text(c, b, w * 3 / 4, btnY + 33 * d, 14f, cb, true, Paint.Align.CENTER) }
    companion object { val BG = Color.parseColor("#F2151A22"); val LINE = Color.parseColor("#2C3440"); val INK = Color.parseColor("#F3F6FA"); val MUTED = Color.parseColor("#97A3B4"); val UP = Color.parseColor("#2BB89A"); val DOWN = Color.parseColor("#F0616D"); val ACCENT = Color.parseColor("#F2B84B"); val CLOSE = Color.parseColor("#C23A46") }
}
