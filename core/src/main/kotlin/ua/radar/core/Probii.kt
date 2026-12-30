package ua.radar.core

import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/** Пробій ключового рівня або проштовхування з бази. at — коли закрилася свічка, touches — дотики до рівня, volume — у скільки разів обсяг більший за звичний, base — довжина бази у свічках (0 — це пробій рівня). */
data class Breakout(val coin: String, val at: Long, val side: Side, val level: Double, val stop: Double, val touches: Int, val volume: Double, val price: Double, val base: Int = 0) {
    /** За правилом: подвійний обсяг, а для рівня ще й два дотики. */
    val good get() = volume >= Probii.VOLUME && (base > 0 || touches >= Probii.TOUCHES) }

/**
 * Пробій рівня на 4-годинних свічках: правила Bikotrading, переведені в числа й перевірені (navchannia/bikotrading).
 * Рівень — екстремум тіні, від якого ціна відійшла щонайменше на 2 ATR і якого після того не закривала. Сигнал — закриття за рівнем.
 * Хибний пробій, падаюча зірка, молот, поглинання та їхні поєднання з обсягом на тій самій історії збиткові, тому їх тут немає.
 */
object Probii {
    const val TOUCHES = 2; const val VOLUME = 2.0; private const val WINDOW = 200; private const val SIDE = 5; private const val WARM = 60
    /** Усі пробої на закритих свічках, від найстарішого. */
    fun scan(coin: String, b: List<Candle>, hours: Int = 4): List<Breakout> { val f = { g: (Candle) -> Double, k: Double -> DoubleArray(b.size) { k * g(b[it]) } }; val v = f({ it.v }, 1.0)
        return (one(coin, b, f({ it.h }, 1.0), f({ it.l }, 1.0), f({ it.c }, 1.0), v, Side.LONG, hours) + one(coin, b, f({ it.l }, -1.0), f({ it.h }, -1.0), f({ it.c }, -1.0), v, Side.SHORT, hours)).sortedBy { it.at } }
    private class Top(val i: Int, var broken: Boolean, var low: Double)
    /** Пробій угору. Для SHORT ціни подано з мінусом. */
    private fun one(coin: String, b: List<Candle>, h: DoubleArray, l: DoubleArray, c: DoubleArray, v: DoubleArray, side: Side, hours: Int): List<Breakout> { val n = c.size; val out = ArrayList<Breakout>(); if (n < WARM) return out; val k = side.sign.toDouble()
        val a = atr(h, l, c)
        val tops = ArrayList<Top>(); for (i in SIDE until n) { val j = i - SIDE
            if (j >= SIDE && (1..SIDE).all { h[j - it] <= h[j] && h[j + it] < h[j] }) { var m = l[j + 1]; for (g in j + 1 until i) m = min(m, l[g]); tops += Top(j, false, m) }
            while (tops.isNotEmpty() && tops[0].i < i - WINDOW) tops.removeAt(0)
            if (i >= WARM && a[i] > 0) { val t = a[i - 1]; var best = -1; var level = 0.0
                for (p in tops) { val x = h[p.i]; if (p.i > i - 10 || x - p.low < 2 * t || p.broken || h[i] <= x || c[i] <= x) continue; val z = tops.count { h[it.i] <= x + 1e-12 && h[it.i] >= x - .3 * t }; if (z > best) { best = z; level = x } }
                if (best > 0) { var s = 0.0; for (g in i - 20 until i) s += v[g]; var low = l[i]; for (g in i - 5 until i) low = min(low, l[g]); if (s > 0) out += Breakout(coin, b[i].t + hours * 3600L, side, k * level, k * (low - .1 * t), best, v[i] / (s / 20), k * c[i]) } }
            for (p in tops) { if (c[i] > h[p.i]) p.broken = true; p.low = min(p.low, l[i]) } }
        return out }
    /** Бази для проштовхування: скільки свічок і скільки ATR заввишки щонайбільше. */
    private val BASES = listOf(48 to 7.0, 96 to 10.0, 180 to 14.0); private val PUSHES = intArrayOf(3, 6, 12); private const val PUSH_WARM = 260; private const val PUSH_PAUSE = 24
    /**
     * «Проштовхування»: боковик 8–30 днів, вихід за 3–12 свічок, ціна закрилася за межею бази й за середньою ціною об'єму виходу.
     * Автор вимагає ще й росту відкритого інтересу, але на історії він нічого не додав (navchannia/bikotrading2), тому тут лише ціна й обсяг.
     */
    fun push(coin: String, b: List<Candle>, hours: Int = 4): List<Breakout> { val n = b.size; if (n <= PUSH_WARM) return emptyList(); val a = atr(DoubleArray(n) { b[it].h }, DoubleArray(n) { b[it].l }, DoubleArray(n) { b[it].c })
        return listOf(Side.LONG, Side.SHORT).flatMap { side -> val up = side == Side.LONG; val f = { x: Double -> if (up) x else 1 / x }; val h = DoubleArray(n) { f(if (up) b[it].h else b[it].l) }; val l = DoubleArray(n) { f(if (up) b[it].l else b[it].h) }; val c = DoubleArray(n) { f(b[it].c) }; val r = atr(h, l, c); val out = ArrayList<Breakout>(); var last = -999
            for (i in PUSH_WARM until n) { if (i - last <= PUSH_PAUSE || !(r[i] > 0)) continue; var mean = 0.0; for (g in i - 50 until i) mean += b[g].v; mean /= 50; if (!(mean > 0)) continue
                search@ for ((w, tall) in BASES) for (m in PUSHES) { val s = i - m - w; if (s < 1) continue; var top = h[s]; var low = l[s]; for (g in s..i - m) { top = max(top, h[g]); low = min(low, l[g]) }; if ((top - low) / r[i - m] > tall || c[i] <= top) continue
                    var v = 0.0; var q = 0.0; for (g in i - m + 1..i) { v += b[g].v; q += b[g].v * (h[g] + l[g] + c[g]) / 3 }; if (c[i] <= q / (v + 1e-300)) continue
                    var st = if (up) b[i].l else b[i].h; for (g in i - 5..i) st = if (up) min(st, b[g].l) else max(st, b[g].h)
                    out += Breakout(coin, b[i].t + hours * 3600L, side, f(top), st - side.sign * .1 * a[i], 0, v / m / mean, b[i].c, w); last = i; break@search } }
            out }.sortedBy { it.at } }
    private fun atr(h: DoubleArray, l: DoubleArray, c: DoubleArray): DoubleArray { val a = DoubleArray(c.size); a[0] = h[0] - l[0]; for (i in 1 until c.size) a[i] = a[i - 1] + (max(h[i] - l[i], max(abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))) - a[i - 1]) / 14; return a }
    /** Закриті 4-годинні свічки MEXC, рівні за UTC. Пропуски — без руху й обсягу. */
    fun candles(f: Feed, i: Int, q: Int = 4): List<Candle> { val w = f.coins[i]; val a = w.c.indexOfFirst { !it.isNaN() }; if (a < 0) return emptyList(); val s = a + Math.floorMod(-(f.h0 + a), q); var last = w.c[a]
        return List((f.n - s) / q) { x -> val z = s + x * q; var o = Double.NaN; var h = -1e300; var l = 1e300; var v = 0.0; for (j in z until z + q) { val gap = w.c[j].isNaN(); if (j == z) o = if (gap) last else w.o[j]; h = max(h, if (gap) last else w.h[j]); l = min(l, if (gap) last else w.l[j]); if (!gap) { last = w.c[j]; if (!w.v[j].isNaN()) v += w.v[j] } }; Candle(Shi.T0 + (f.h0 + z) * 3600L, o, h, l, last, v) } }
}
