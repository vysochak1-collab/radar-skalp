package ua.radar.core

import kotlin.math.abs
import kotlin.math.ln
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

/** Свічка. t — час відкриття (секунди UTC), tb — об'єм ринкових купівель (для дельти). */
data class Candle(val t: Long, val o: Double, val h: Double, val l: Double, val c: Double, val v: Double, val tb: Double = Double.NaN) {
    val hasDelta get() = !tb.isNaN()
    val delta get() = if (hasDelta) 2 * tb - v else 0.0
}

enum class Tf(val label: String, val sec: Int, val api: String) {
    M1("1хв", 60, "1m"), M5("5хв", 300, "5m"), M15("15хв", 900, "15m"),
    H1("1год", 3600, "1h"), H4("4год", 14400, "4h"), D1("1д", 86400, "1d")
}

/** Незаповнений розрив ціни (Fair Value Gap). */
data class Fvg(val lo: Double, val hi: Double, val t: Long, val bull: Boolean)
/** Незнятий екстремум: за ним зазвичай стоять стопи (ліквідність). */
data class Liq(val price: Double, val t: Long, val high: Boolean)

object Ind {
    fun ema(x: DoubleArray, n: Int) = smooth(x, 2.0 / (n + 1))
    fun rma(x: DoubleArray, n: Int) = smooth(x, 1.0 / n)
    private fun smooth(x: DoubleArray, a: Double): DoubleArray {
        val y = DoubleArray(x.size); if (x.isEmpty()) return y
        y[0] = x[0]; for (i in 1 until x.size) y[i] = y[i - 1] + a * (x[i] - y[i - 1]); return y
    }
    fun atr(b: List<Candle>, n: Int = 14): DoubleArray = rma(DoubleArray(b.size) { i ->
        val pc = if (i == 0) b[0].c else b[i - 1].c
        max(b[i].h - b[i].l, max(abs(b[i].h - pc), abs(b[i].l - pc)))
    }, n)
    fun rsi(b: List<Candle>, n: Int = 14): DoubleArray {
        val d = DoubleArray(b.size) { if (it == 0) 0.0 else b[it].c - b[it - 1].c }
        val u = rma(DoubleArray(d.size) { max(d[it], 0.0) }, n); val w = rma(DoubleArray(d.size) { max(-d[it], 0.0) }, n)
        return DoubleArray(d.size) { if (u[it] + w[it] < 1e-12) 50.0 else 100 * u[it] / (u[it] + w[it]) }
    }
    /** Волатильність Паркінсона на 1-хв свічку за останні k свічок. */
    fun parkinson(b: List<Candle>, k: Int): Double {
        val from = max(0, b.size - k); var s = 0.0
        for (i in from until b.size) { val r = ln(b[i].h / b[i].l); s += r * r }
        return sqrt(s / max(1, b.size - from) / (4 * ln(2.0))) + 1e-6
    }
    fun resample(b: List<Candle>, sec: Int): List<Candle> {
        val out = ArrayList<Candle>()
        for (c in b) {
            val t = c.t / sec * sec; val p = out.lastOrNull()
            if (p == null || p.t != t) out += c.copy(t = t)
            else out[out.size - 1] = Candle(t, p.o, max(p.h, c.h), min(p.l, c.l), c.c, p.v + c.v, p.tb + c.tb)
        }
        return out
    }

    class Zones(val fvg: List<Fvg>, val liq: List<Liq>, val lastSweep: Int)

    /** Живі FVG та незнята ліквідність. lastSweep: +1 — зняли мінімум і повернулись вгору, −1 — зняли максимум і повернулись вниз (за останні 3 свічки). */
    fun zones(b: List<Candle>, life: Int = 60, k: Int = 3): Zones {
        var f = ArrayList<Pair<Fvg, Int>>(); var q = ArrayList<Pair<Liq, Int>>(); var sweep = 0; var sweepAt = -99
        for (i in b.indices) {
            val c = b[i]
            f = f.filterTo(ArrayList()) { (z, j) -> i - j < life && if (z.bull) c.l > z.lo else c.h < z.hi }
            val sh = q.filter { it.first.high && c.h > it.first.price }; val sl = q.filter { !it.first.high && c.l < it.first.price }
            var s = 0
            if (sh.isNotEmpty() && c.c < sh.maxOf { it.first.price }) s -= 1
            if (sl.isNotEmpty() && c.c > sl.minOf { it.first.price }) s += 1
            if (s != 0) { sweep = s; sweepAt = i }
            q = q.filterTo(ArrayList()) { (z, j) -> i - j < life * 3 && if (z.high) c.h <= z.price else c.l >= z.price }
            if (i >= 2) {
                val a = b[i - 2]
                if (c.l > a.h) f += Fvg(a.h, c.l, b[i - 1].t, true) to i
                if (c.h < a.l) f += Fvg(c.h, a.l, b[i - 1].t, false) to i
            }
            if (i >= 2 * k) {
                val m = b[i - k]; var hi = true; var lo = true
                for (j in i - 2 * k..i) { if (b[j].h > m.h) hi = false; if (b[j].l < m.l) lo = false }
                if (hi) q += Liq(m.h, m.t, true) to i - k
                if (lo) q += Liq(m.l, m.t, false) to i - k
            }
        }
        return Zones(f.map { it.first }, q.map { it.first }, if (b.size - 1 - sweepAt <= 2) sweep else 0)
    }
}
