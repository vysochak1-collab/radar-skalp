package ua.radar.core

import java.time.DayOfWeek
import java.time.LocalDate
import java.time.temporal.TemporalAdjusters
import kotlin.math.abs
import kotlin.math.exp
import kotlin.math.ln
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

/** Завершені дні монети (UTC), від старих до нових; останній — учора відносно останньої закритої години. */
class Days(val h: DoubleArray, val l: DoubleArray, val c: DoubleArray) { val size get() = c.size
    private fun tail(x: DoubleArray, k: Int) = x.copyOfRange(max(0, x.size - k), x.size).filter { !it.isNaN() }
    fun mean(k: Int, least: Int) = tail(c, k).let { if (it.size < least) Double.NaN else it.average() }
    val top = tail(h, 365).let { if (it.size < 60) Double.NaN else it.max() }; val bottom = tail(l, 365).let { if (it.size < 60) Double.NaN else it.min() }
    fun ago(k: Int) = c.getOrElse(c.size - k) { Double.NaN }
    private val r = DoubleArray(c.size) { if (it == 0) Double.NaN else ln(c[it] / c[it - 1]) }
    fun vol(k: Int, least: Int): Double { val x = tail(r, k); if (x.size < least) return Double.NaN; val m = x.average(); return sqrt(x.sumOf { (it - m) * (it - m) } / (x.size - 1)) } }

/** Режим ринку, торгові сесії, рівні, ліквідність і оцінка зон ліквідацій: 30 дзеркальних показників і 14 інших. */
object Zony { private const val NO = Double.NaN
    val S = "BTC до 200д|BTC 30д|BTC 90д|BTC 180д|BTC у річному діапазоні|монета до 200д|монета 30д|монета 90д|монета у річному діапазоні|ширина 50д|Азія рух|Лондон рух|НьюЙорк рух|азійський діапазон|зняття азійського|день відкриття|тиждень відкриття|місяць відкриття|вчора діапазон|вчора зняття|минулий тиждень діапазон|POC|зона вартості|обсяг над/під|вузол над/під|ліквідність над/під|ліквідність кількість|ліквідації 1%|ліквідації 3%|ліквідації 6%".split('|')
    val U = "BTC режим волатильності|BTC просадка від піку|BTC від дна|сесія Азія|сесія Лондон|сесія НьюЙорк|перетин|вихідні|від відкриття Лондона|від відкриття НьюЙорка|ширина Азії|ліквідність поруч|ліквідації поруч|ширина зони вартості".split('|')
    private fun sunday(y: Int, m: Int, n: Int) = LocalDate.of(y, m, 1).let { if (n > 0) it.with(TemporalAdjusters.dayOfWeekInMonth(n, DayOfWeek.SUNDAY)) else it.with(TemporalAdjusters.lastInMonth(DayOfWeek.SUNDAY)) }
    /** Відкриття Лондона (8:00) і Нью-Йорка (9:30, тож година 9–10) у годинах UTC з урахуванням літнього часу. */
    fun london(day: Long): Int { val d = LocalDate.ofEpochDay(day); return if (d >= sunday(d.year, 3, 0) && d < sunday(d.year, 10, 0)) 7 else 8 }
    fun newYork(day: Long): Int { val d = LocalDate.ofEpochDay(day); return if (d >= sunday(d.year, 3, 2) && d < sunday(d.year, 11, 1)) 13 else 14 }
    /** Стан ринку за BTC і частка сильних сигналів, що справдились за такого стану на іспиті 2023–2026. На рішення ШІ не впливає: він бачить самі числа. */
    enum class Regime(val ua: String, val hit: Double) { PEAK("Бичачий, біля максимуму", .64), PULLBACK("Бичачий, відкат", .58), MIXED("Невизначений", .55), BEAR("Ведмежий", .55), DEEP("Глибокий ведмежий", .51) }
    fun fall(price: Double, d: Days) = 1 - price / max(d.top, price)
    fun regime(price: Double, d: Days): Regime? { val m = d.mean(200, 60); if (m.isNaN() || d.top.isNaN()) return null; val x = fall(price, d); return if (price >= m) { if (x < .1) Regime.PEAK else Regime.PULLBACK } else if (x > .5) Regime.DEEP else if (x > .2) Regime.BEAR else Regime.MIXED }
    /** Сесія на момент t (секунди UTC). */
    fun session(t: Long): String { val day = Math.floorDiv(t, 86400L); val h = (Math.floorMod(t, 86400L) / 3600).toInt(); val l = london(day); val n = newYork(day); return when { h in n until l + 8 -> "Лондон і Нью-Йорк"; h in l until l + 8 -> "Лондон"; h in n until n + 7 -> "Нью-Йорк"; h < 8 -> "Азія"; else -> "між сесіями" } }

    /** w — монета, b — BTC; sg — звична годинна волатильність монети; width — частка монет вище 50-денної середньої, −1…+1. */
    fun of(w: CoinFeed, b: CoinFeed, d: Days, bd: Days, h0: Int, sg: Double, width: Double): Pair<DoubleArray, DoubleArray> {
        val n = w.c.size; val i = n - 1; val c = w.c[i]; val bc = b.c[i]; val o = w.o; val h = w.h; val l = w.l; val s = ArrayList<Double>(30); val u = ArrayList<Double>(14); val sd = sg * sqrt(24.0)
        val bs = max(bd.vol(30, 20), .005); val cs = max(d.vol(30, 20), .005)
        s += ln(bc / bd.mean(200, 60)) / (bs * 10); s += ln(bc / bd.ago(30)) / (bs * 5.5); s += ln(bc / bd.ago(90)) / (bs * 9.5); s += ln(bc / bd.ago(180)) / (bs * 13.4); val bh = max(bd.top, bc); val bl = min(bd.bottom, bc); s += 2 * (ln(bc / bl) / ln(bh / bl) - .5)
        s += ln(c / d.mean(200, 60)) / (cs * 10); s += ln(c / d.ago(30)) / (cs * 5.5); s += ln(c / d.ago(90)) / (cs * 9.5); val ch = max(d.top, c); val cl = min(d.bottom, c); s += 2 * (ln(c / cl) / ln(ch / cl) - .5); s += width
        u += ln(bd.vol(30, 20) / bd.vol(365, 60)); u += sqrt(max(ln(bh / bc), 0.0)) * 2; u += sqrt(max(ln(bc / bl), 0.0))
        val hour = Shi.T0 / 3600 + h0 + i; val hj = (hour % 24).toInt(); val dj = hour / 24; val st = i - hj; val ld = london(dj); val ny = newYork(dj); fun at(k: Int) = o.getOrElse(k) { NO }
        fun sq(k: Int) = sqrt(max(k, 1) / 24.0)
        val ae = min(hj + 1, ld); s += ln(w.c.getOrElse(st + ae - 1) { NO } / at(st)) / (sd * sq(ae)); s += if (hj >= ld) ln(w.c.getOrElse(st + min(hj, ny - 1)) { NO } / at(st + ld)) / (sd * sq(min(hj + 1 - ld, 6))) else 0.0; s += if (hj >= ny) ln(c / at(st + ny)) / (sd * sq(hj + 1 - ny)) else 0.0
        var ah = -1e300; var al = 1e300; for (k in max(0, st)..min(i, st + ld - 1)) { ah = max(ah, h[k]); al = min(al, l[k]) }
        fun box(lo: Double, hi: Double) = (2 * ((c - lo) / (hi - lo + 1e-300) - .5)).let { if (it.isNaN()) it else it.coerceIn(-4.0, 4.0) }
        fun sweep(lo: Double, hi: Double) = (if (l[i] < lo && c > lo) 1.0 else 0.0) - (if (h[i] > hi && c < hi) 1.0 else 0.0)
        s += box(al, ah); s += if (hj >= ld) sweep(al, ah) else 0.0
        val wd = ((dj + 3) % 7).toInt(); val wk = wd * 24 + hj; val md = (LocalDate.ofEpochDay(dj).dayOfMonth - 1) * 24 + hj
        s += ln(c / at(st)) / (sd * sq(hj + 1)); s += ln(c / at(i - wk)) / (sd * sq(wk + 1)); s += ln(c / at(i - md)) / (sd * sq(md + 1))
        val ph = d.h.lastOrNull() ?: NO; val pl = d.l.lastOrNull() ?: NO; s += box(pl, ph); s += sweep(pl, ph)
        val e = d.size - wd; val a = e - 7; s += if (a < 0) NO else box((a until e).minOf { d.l[it] }, (a until e).maxOf { d.h[it] })
        val z = levels(w, sg); for (k in 0..8) s += z[k]
        val dn = (hour + 1) / 24; val hr = ((hour + 1) % 24).toInt(); val l1 = london(dn); val n1 = newYork(dn); fun flag(x: Boolean) = if (x) 1.0 else 0.0
        u += flag(hr < 8); u += flag(hr in l1 until l1 + 8); u += flag(hr in n1 until n1 + 7); u += flag(hr in n1 until l1 + 8); u += flag((dn + 3) % 7 >= 5); u += Math.floorMod(hr - l1, 24) / 12.0 - 1; u += Math.floorMod(hr - n1, 24) / 12.0 - 1; u += ln((ah - al) / (c * sd) + .05); for (k in 9..11) u += z[k]
        check(s.size == S.size && u.size == U.size); return s.toDoubleArray() to u.toDoubleArray()
    }
    private val LEV = doubleArrayOf(10.0, 25.0, 50.0, 100.0); private val WT = doubleArrayOf(.25, .35, .25, .15)
    /** Профіль обсягу за 30 днів, незняті екстремуми за 500 годин, оцінка ліквідацій за 7 днів. */
    private fun levels(w: CoinFeed, sg: Double): DoubleArray { val out = DoubleArray(12) { NO }; val h = w.h; val l = w.l; val c = w.c; val v = w.v; val i = c.size - 1; val a = max(0, i - 719); val p = c[i]; val f = c.indexOfFirst { !it.isNaN() }; if (f < 0 || i - max(a, f) < 300 || max(a, f) != a) return out
        var atr = NO; for (j in f..i) { val q = if (j == 0) c[0] else c[j - 1]; val tr = if (q.isNaN()) h[j] - l[j] else max(h[j] - l[j], max(abs(h[j] - q), abs(l[j] - q))); if (!tr.isNaN()) atr = if (atr.isNaN()) tr else atr + (tr - atr) / 14 }; if (!(atr > 0)) return out
        var lo = 1e300; var hi = -1e300; for (j in a..i) { lo = min(lo, l[j]); hi = max(hi, h[j]) }; if (!(hi > lo)) return out; val b = DoubleArray(60); val bw = (hi - lo) / 60; var tot = 0.0; for (j in a..i) { val k = min(59, (((h[j] + l[j] + c[j]) / 3 - lo) / bw).toInt()); b[k] += v[j]; tot += v[j] }; if (tot <= 0) return out
        var m = 0; for (k in 0 until 60) if (b[k] > b[m]) m = k; var s = b[m]; var x = m; var y = m; while (s < .7 * tot) { val q = if (x > 0) b[x - 1] else -1.0; val r = if (y < 59) b[y + 1] else -1.0; if (r >= q) { y++; s += r } else { x--; s += q } }
        val val_ = lo + x * bw; val vah = lo + (y + 1) * bw; out[0] = ln(p / (lo + (m + .5) * bw)) / (sg * 27); out[1] = 2 * ((p - val_) / (vah - val_) - .5); out[11] = ln(vah / val_) / (sg * 27)
        var up = 0.0; var dn = 0.0; var nu = 1e9; var nd = 1e9; val av = tot / 60; val pb = (p - lo) / bw; for (k in 0 until 60) { val z = (k + .5 - pb) * bw / atr; if (z > 0 && z < 8) up += b[k] else if (z < 0 && z > -8) dn += b[k]; if (b[k] > 1.5 * av) { if (z > 0) nu = min(nu, z) else nd = min(nd, -z) } }; out[2] = 2 * (up - dn) / (up + dn + 1e-300); out[3] = exp(-nu / 4) - exp(-nd / 4)
        var mh = -1e300; var ml = 1e300; var bu = 1e9; var bd = 1e9; var cu = 0; var cd = 0; for (j in i downTo max(5, i - 499)) { if (j <= i - 5) { var t = true; var k = true; for (g in 1..5) { if (h[j - g] > h[j] || h[j + g] > h[j]) t = false; if (l[j - g] < l[j] || l[j + g] < l[j]) k = false }; if (t && mh < h[j] && h[j] > p) { val z = (h[j] - p) / atr; bu = min(bu, z); if (z < 6) cu++ }; if (k && ml > l[j] && l[j] < p) { val z = (p - l[j]) / atr; bd = min(bd, z); if (z < 6) cd++ } }; mh = max(mh, h[j]); ml = min(ml, l[j]) }
        val eu = if (bu < 1e8) exp(-bu / 3) else 0.0; val ed = if (bd < 1e8) exp(-bd / 3) else 0.0; out[4] = eu - ed; out[5] = (cu - cd) / 3.0; out[9] = eu + ed
        mh = -1e300; ml = 1e300; val q = DoubleArray(6); var tv = 0.0; for (j in i downTo max(0, i - 167)) { val e = (h[j] + l[j] + c[j]) / 3; for (g in 0..3) { val sl = e * (1 - 1 / LEV[g] + .004); val ss = e * (1 + 1 / LEV[g] - .004); val vv = v[j] * WT[g]; if (sl < ml && sl < p) { val z = p / sl - 1; if (z < .01) q[3] += vv; if (z < .03) q[4] += vv; if (z < .06) q[5] += vv }; if (ss > mh && ss > p) { val z = ss / p - 1; if (z < .01) q[0] += vv; if (z < .03) q[1] += vv; if (z < .06) q[2] += vv } }; tv += v[j]; mh = max(mh, h[j]); ml = min(ml, l[j]) }
        tv += 1e-300; out[6] = 6 * (q[0] - q[3]) / tv; out[7] = 4 * (q[1] - q[4]) / tv; out[8] = 3 * (q[2] - q[5]) / tv; out[10] = 4 * (q[1] + q[4]) / tv; return out }
}
