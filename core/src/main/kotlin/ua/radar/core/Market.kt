package ua.radar.core

import kotlin.math.abs
import kotlin.math.floor
import kotlin.math.pow
import kotlin.math.log10

enum class Side(val ua: String, val sign: Int) { LONG("LONG", 1), SHORT("SHORT", -1) }

/** Рівень стакана: ціна й сума в USDT. */
data class Level(val price: Double, val usd: Double, val orders: Int = 1)

/** Верх стакана. bids — від найкращої вниз, asks — від найкращої вгору. */
class Book(val bids: List<Level>, val asks: List<Level>) {
    private fun vwap(l: List<Level>, usd: Double): Double? { var q = 0.0; var v = 0.0; for (x in l) { val t = minOf(x.usd, usd - q); q += t; v += t / x.price; if (q >= usd * .9999) return q / v }; return null }
    /** Скільки коштує увійти й вийти за ринком на суму usd: спред разом із прослизанням, частка ціни. null — стакана не вистачає. */
    fun roundTrip(usd: Double): Double? { val a = vwap(asks, usd) ?: return null; val b = vwap(bids, usd) ?: return null; return a / b - 1 }
    /** Перекіс −1…+1: плюс — покупців у видимій частині більше. */
    val skew: Double get() { val b = bids.sumOf { it.usd }; val a = asks.sumOf { it.usd }; return if (a + b > 0) (b - a) / (a + b) else 0.0 }
    /** Стіни: рівні, помітно більші за типовий. */
    fun walls(l: List<Level>, k: Double = 3.5): Set<Double> { if (l.size < 5) return emptySet(); val m = l.map { it.usd }.sorted()[l.size / 2]; return l.filter { it.usd > k * m }.map { it.price }.toSet() }
}

/** Клітинка футпринта: ринкові купівлі й продажі на ціновому кроці, USDT. */
class Cell(var buy: Double = 0.0, var sell: Double = 0.0) { val total get() = buy + sell; val delta get() = buy - sell }
class Column(val t: Long) {
    val cells = java.util.TreeMap<Long, Cell>()
    val delta get() = cells.values.sumOf { it.delta }; val total get() = cells.values.sumOf { it.total }
    /** Ціновий крок із найбільшим обсягом (POC). */
    val poc: Long? get() = cells.maxByOrNull { it.value.total }?.key
}
/** Футпринт (кластери) по хвилинах із живої стрічки угод. */
class Footprint(price: Double, private val keep: Int = 30) {
    /** Крок кластера ≈ 0,03% ціни, округлений до 1/2/5. */
    val step: Double = run { val x = price * 3e-4; val p = 10.0.pow(floor(log10(x))); val m = x / p; p * (if (m < 1.5) 1.0 else if (m < 3.5) 2.0 else if (m < 7.5) 5.0 else 10.0) }
    val columns = ArrayDeque<Column>()
    fun add(t: Long, price: Double, usd: Double, buy: Boolean) {
        val m = t / 60 * 60; val c = columns.lastOrNull()?.takeIf { it.t == m } ?: if (columns.isNotEmpty() && columns.last().t > m) columns.firstOrNull { it.t == m } ?: return else Column(m).also { columns.addLast(it); while (columns.size > keep) columns.removeFirst() }
        val x = c.cells.getOrPut(floor(price / step + 1e-9).toLong()) { Cell() }; if (buy) x.buy += usd else x.sell += usd
    }
    fun price(k: Long) = k * step
}

/** Оцінка, де стоять ліквідації: приріст OI × типові плечі, мінус рівні, які ціна вже пройшла. Це модель, а не дані біржі. */
data class LiqLevel(val price: Double, val weight: Double, val long: Boolean)
object LiqMap {
    private val LEV = listOf(10 to .25, 25 to .35, 50 to .25, 100 to .15)
    fun estimate(bars: List<Candle>, oi: List<Pair<Long, Double>>, bin: Double = 1.5e-3): List<LiqLevel> {
        if (bars.size < 10 || oi.size < 5) return emptyList(); val now = bars.last().c; val m = HashMap<Pair<Long, Boolean>, Double>()
        for (i in 1 until oi.size) { val d = oi[i].second - oi[i - 1].second; if (d <= 0) continue; val k = bars.indexOfLast { it.t <= oi[i].first }; if (k < 0) continue; val p = bars[k].c; val after = bars.subList(minOf(k + 1, bars.size), bars.size)
            for ((lv, w) in LEV) for (long in listOf(true, false)) { val q = if (long) p * (1 - 1.0 / lv + .004) else p * (1 + 1.0 / lv - .004); if (if (long) q >= now || after.any { it.l <= q } else q <= now || after.any { it.h >= q }) continue; val key = Math.round(Math.log(q / now) / bin) to long; m[key] = (m[key] ?: 0.0) + d * w } }
        val top = m.values.maxOrNull() ?: return emptyList(); return m.map { (k, v) -> LiqLevel(now * Math.exp(k.first * bin), v / top, k.second) }.filter { it.weight > .12 }.sortedBy { abs(it.price / now - 1) }
    }
}
