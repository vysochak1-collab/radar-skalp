package ua.radar.skalp

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.detectTransformGestures
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.clipRect
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.text.TextMeasurer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import ua.radar.core.Candle
import ua.radar.core.Ind
import ua.radar.core.LiqLevel
import ua.radar.core.Tf
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/** Горизонтальна лінія на графіку: рівень, вхід, тейк, стоп. */
data class ChartLine(val name: String, val price: Double, val color: Color)
data class Layers(val ema: Boolean = true, val fvg: Boolean = true, val liq: Boolean = true, val delta: Boolean = true, val oi: Boolean = true, val liqMap: Boolean = true, val levels: Boolean = true)

private fun DrawScope.label(m: TextMeasurer, s: String, x: Float, y: Float, c: Color, bg: Color? = null, right: Boolean = false, size: Float = 10f) {
    val l = m.measure(s, TextStyle(color = c, fontSize = size.sp), maxLines = 1, softWrap = false); val x0 = if (right) x - l.size.width else x
    if (bg != null) drawRect(bg, Offset(x0 - 3.dp.toPx(), y - l.size.height / 2f), Size(l.size.width + 6.dp.toPx(), l.size.height.toFloat()))
    drawText(l, topLeft = Offset(x0, y - l.size.height / 2f))
}
private val dash = PathEffect.dashPathEffect(floatArrayOf(10f, 8f))

/** Свічковий графік: EMA 50/200, FVG, ліквідність, рівні, дельта об'ємів, OI. Тягни — гортання, щипок — масштаб. */
@Composable
fun CandleChart(all: List<Candle>, tf: Tf, layers: Layers, lines: List<ChartLine>, oi: List<Pair<Long, Double>>, liqs: List<LiqLevel>, modifier: Modifier) {
    val m = rememberTextMeasurer(); var count by remember(tf) { mutableFloatStateOf(70f) }; var shift by remember(tf) { mutableFloatStateOf(0f) }
    val hasDelta = all.lastOrNull()?.hasDelta == true
    Canvas(modifier.pointerInput(tf) {
        detectTransformGestures { _, pan, zoom, _ -> count = (count / zoom).coerceIn(20f, 220f); shift = (shift + pan.x / (size.width / count)).coerceAtLeast(0f) }
    }) {
        if (all.size < 5) return@Canvas
        val n = min(count.toInt(), all.size); val sh = min(shift.toInt(), all.size - n); val i1 = all.size - sh; val i0 = i1 - n; val b = all.subList(i0, i1)
        val axis = 64.dp.toPx(); val w = size.width - axis; val bottom = 18.dp.toPx()
        val dH = if (layers.delta && hasDelta) 52.dp.toPx() else 0f; val oH = if (layers.oi && oi.size > 5) 44.dp.toPx() else 0f
        val h = size.height - bottom - dH - oH; val cw = w / n
        var lo = b.minOf { it.l }; var hi = b.maxOf { it.h }; val near = (hi - lo) * .5
        lines.forEach { val t = it.price; if (sh == 0 && t > lo - near && t < hi + near) { lo = min(lo, t); hi = max(hi, t) } }
        val padv = (hi - lo) * .06; lo -= padv; hi += padv
        fun y(p: Double) = (h * (1 - (p - lo) / (hi - lo))).toFloat()
        fun x(i: Int) = (i - i0 + .5f) * cw
        fun xt(t: Long) = x(all.binarySearchBy(t) { it.t }.let { if (it < 0) max(-it - 2, 0) else it })
        for (k in 0..4) { val p = lo + (hi - lo) * (k + .5) / 5; drawLine(Pal.line, Offset(0f, y(p)), Offset(w, y(p)), 1f); label(m, px(p), w + 5.dp.toPx(), y(p), Pal.muted) }
        clipRect(0f, 0f, w, h) {
            val z = if (layers.fvg || layers.liq) Ind.zones(all) else null
            if (layers.fvg) z!!.fvg.takeLast(14).forEach { f -> val c = if (f.bull) Pal.up else Pal.down; val xa = xt(f.t); drawRect(c.copy(alpha = .16f), Offset(xa, y(f.hi)), Size(w - xa, max(2f, y(f.lo) - y(f.hi)))) }
            if (layers.liq) z!!.liq.sortedBy { abs(it.price - b.last().c) }.take(8).forEach { l -> drawLine(Pal.liq, Offset(xt(l.t), y(l.price)), Offset(w, y(l.price)), 1.2.dp.toPx(), pathEffect = dash) }
            b.forEachIndexed { k, c -> val xx = x(i0 + k); val col = if (c.c >= c.o) Pal.up else Pal.down
                drawLine(col, Offset(xx, y(c.h)), Offset(xx, y(c.l)), 1.dp.toPx()); val t = y(max(c.o, c.c)); drawRect(col, Offset(xx - cw * .34f, t), Size(cw * .68f, max(1.5f, y(min(c.o, c.c)) - t))) }
            if (layers.ema) { val c = DoubleArray(all.size) { all[it].c }; for ((per, col) in listOf(50 to Pal.ema1, 200 to Pal.ema2)) { val e = Ind.ema(c, per); val p = Path(); for (i in i0 until i1) if (i == i0) p.moveTo(x(i), y(e[i])) else p.lineTo(x(i), y(e[i])); drawPath(p, col, style = Stroke(1.4.dp.toPx())) } }
            if (layers.liqMap) liqs.forEach { q -> val yy = y(q.price); val ww = (w * .32f * q.weight).toFloat(); drawRect((if (q.long) Pal.down else Pal.up).copy(alpha = .38f), Offset(w - ww, yy - 3.dp.toPx()), Size(ww, 6.dp.toPx())) }
            lines.forEach { (nm, t, cl) -> val yy = y(t); drawLine(cl, Offset(0f, yy), Offset(w, yy), 1.4.dp.toPx()); label(m, nm, 6.dp.toPx(), yy, cl, Pal.bg) }
        }
        val last = all.last(); label(m, px(last.c), w + 5.dp.toPx(), y(last.c).coerceIn(0f, h), Pal.bg, if (last.c >= last.o) Pal.up else Pal.down)
        if (dH > 0) { // дельта об'ємів
            val top = h; val mid = top + dH / 2 + 5.dp.toPx(); val mx = b.maxOf { abs(it.delta) }.coerceAtLeast(1e-9)
            drawLine(Pal.line, Offset(0f, mid), Offset(w, mid), 1f)
            b.forEachIndexed { k, c -> val v = (c.delta / mx * (dH / 2 - 8.dp.toPx())).toFloat(); drawRect(if (v >= 0) Pal.up else Pal.down, Offset(x(i0 + k) - cw * .34f, min(mid, mid - v)), Size(cw * .68f, max(1f, abs(v)))) }
            label(m, "Дельта", w + 5.dp.toPx(), mid, Pal.muted)
        }
        if (oH > 0) { // OI
            val top = h + dH + 6.dp.toPx(); val hh = oH - 10.dp.toPx(); val t0 = b.first().t; val t1 = b.last().t + tf.sec; val v = oi.filter { it.first in t0..t1 }
            if (v.size > 1) { val a = v.minOf { it.second }; val z = v.maxOf { it.second }; val p = Path()
                v.forEachIndexed { i, (t, q) -> val xx = ((t - t0).toFloat() / (t1 - t0)) * w; val yy = (top + hh * (1 - (q - a) / (z - a).coerceAtLeast(1e-9))).toFloat(); if (i == 0) p.moveTo(xx, yy) else p.lineTo(xx, yy) }
                drawPath(p, Pal.oi, style = Stroke(1.5.dp.toPx())) }
            else label(m, "OI: за цей відрізок даних немає", 6.dp.toPx(), top + hh / 2, Pal.muted)
            label(m, "OI", w + 5.dp.toPx(), top + hh / 2, Pal.oi)
        }
        val f = DateTimeFormatter.ofPattern(if (tf.sec >= 14400) "dd.MM" else "HH:mm"); val st = max(1, n / 4)
        for (k in st / 2 until n step st) { val s = f.format(Instant.ofEpochSecond(b[k].t).atZone(ZoneId.systemDefault())); val l = m.measure(s, TextStyle(color = Pal.muted, fontSize = 10.sp)); drawText(l, topLeft = Offset((x(i0 + k) - l.size.width / 2).coerceIn(0f, w - l.size.width), size.height - l.size.height)) }
    }
}



/** Стакан: заявки згруповано в цінові смуги по 0,05% у межах part від ціни. Угорі продаж, унизу купівля. Великі лімітки виділено. */
@Composable
fun BookView(d: Depth, part: Double, modifier: Modifier) { val m = rememberTextMeasurer()
    Canvas(modifier) { val b = d.book; val bid = b.bids[0].price; val ask = b.asks[0].price; val mid = (bid + ask) / 2; val rows = 10; val step = part / rows; val gap = 26.dp.toPx(); val h = (size.height - gap) / (2 * rows)
        val sum = { l: List<ua.radar.core.Level>, k: Int -> l.sumOf { val z = abs(it.price / mid - 1); if (z >= k * step && z < (k + 1) * step) it.usd else 0.0 } }; val up = List(rows) { sum(b.asks, it) }; val dn = List(rows) { sum(b.bids, it) }; val mx = (up + dn).max().coerceAtLeast(1.0); val x0 = 66.dp.toPx(); val w = size.width - x0 - 52.dp.toPx()
        val big = { k: Int, bids: Boolean -> d.walls.any { val z = abs(it.price / mid - 1); it.bid == bids && z >= k * step && z < (k + 1) * step } }
        for (k in 0 until rows) for (s in 0..1) { val v = if (s == 0) up[k] else dn[k]; val c = if (s == 0) Pal.down else Pal.up; val y = if (s == 0) (rows - 1 - k) * h else rows * h + gap + k * h; val wall = big(k, s == 1); val ww = (w * v / mx).toFloat()
            drawRect(c.copy(alpha = if (wall) .7f else .26f), Offset(x0, y + 1.5f), Size(ww, h - 3)); label(m, px(mid * (1 + (if (s == 0) 1 else -1) * (k + .5) * step)), 0f, y + h / 2, c); label(m, short(v), size.width, y + h / 2, if (wall) Pal.accent else Pal.ink, right = true) }
        label(m, px(mid), 0f, rows * h + gap / 2, Pal.ink, size = 13f); label(m, "спред ${share(ask / bid - 1, 3)}", size.width, rows * h + gap / 2, Pal.muted, right = true, size = 11f) }
}
/** Футпринт: кожна колонка — хвилина, у клітинці «продажі × купівлі» в тисячах USDT. Рамка — кластер із найбільшим обсягом. */
@Composable
fun FootprintView(f: ua.radar.core.Footprint, modifier: Modifier) {
    val m = rememberTextMeasurer()
    Canvas(modifier) {
        val cols = synchronized(f) { f.columns.toList() }.takeLast(4); if (cols.isEmpty()) return@Canvas
        val axis = 62.dp.toPx(); val foot = 34.dp.toPx(); val rowsMax = 14; val last = cols.last(); val keys = cols.flatMap { it.cells.keys }; val c0 = last.poc ?: return@Canvas; var hi = keys.max(); var lo = keys.min(); if (hi - lo + 1 > rowsMax) { hi = minOf(hi, c0 + rowsMax / 2); lo = hi - rowsMax + 1 }
        val rows = (hi - lo + 1).toInt(); val h = ((size.height - foot) / maxOf(rows, 8)); val w = (size.width - axis) / 4; val mx = cols.maxOf { c -> c.cells.values.maxOf { it.total } }.coerceAtLeast(1.0)
        for (r in 0 until rows) label(m, px((hi - r) * f.step), size.width - axis + 5.dp.toPx(), r * h + h / 2, Pal.muted)
        cols.forEachIndexed { i, c -> val x = i * w; for ((k, v) in c.cells) { if (k !in lo..hi) continue; val y = (hi - k) * h; val a = (.12 + .6 * v.total / mx).toFloat(); drawRect((if (v.delta >= 0) Pal.up else Pal.down).copy(alpha = a), Offset(x + 2, y + 1), Size(w - 4, h - 2)); if (k == c.poc) drawRect(Pal.accent, Offset(x + 2, y + 1), Size(w - 4, h - 2), style = Stroke(1.4.dp.toPx())); label(m, "${short(v.sell)}×${short(v.buy)}", x + 6.dp.toPx(), y + h / 2, Pal.ink) }
            label(m, java.time.format.DateTimeFormatter.ofPattern("HH:mm").format(Instant.ofEpochSecond(c.t).atZone(ZoneId.systemDefault())), x + 6.dp.toPx(), size.height - foot + 10.dp.toPx(), Pal.muted); label(m, (if (c.delta >= 0) "+" else "−") + short(abs(c.delta)), x + 6.dp.toPx(), size.height - 8.dp.toPx(), if (c.delta >= 0) Pal.up else Pal.down) }
    }
}
fun short(x: Double) = if (x >= 1e6) num(x / 1e6, 1) + "М" else if (x >= 1e4) num(x / 1e3) + "к" else if (x >= 1e3) num(x / 1e3, 1) + "к" else num(x)
