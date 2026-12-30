package ua.radar.core

import kotlin.math.abs

/** Велика лімітка. times — у скільки разів більша за типову заявку поруч, since — відколи стоїть (секунди), orders — зі скількох заявок складається. */
data class Wall(val price: Double, val usd: Double, val bid: Boolean, val times: Double, val since: Long, val orders: Int)
/** Що сталося з великою ліміткою: eaten — її викупили угодами, інакше зняли. */
data class Gone(val at: Long, val price: Double, val usd: Double, val bid: Boolean, val eaten: Boolean, val age: Long)
/** Айсберг: на ціні проторгували значно більше, ніж стояло на видноті. */
data class Ice(val price: Double, val usd: Double, val shown: Double, val bid: Boolean, val at: Long)

/**
 * Стежить за повним стаканом однієї монети. Це підказка, а не сигнал: на історії Bybit 2024–2026 відбиття від лімітки давало 0,02% за 5 хвилин,
 * а угоди за стаканом після спреду були біля нуля.
 */
class Stakan { companion object { const val TIMES = 10.0; const val ZONE = .02; private const val KEEP = 60L }
    private class Seen(var usd: Double, val since: Long, val bid: Boolean, var orders: Int, var top: Double, var typical: Double)
    private val big = HashMap<Double, Seen>(); private val tape = HashMap<Double, ArrayDeque<Triple<Long, Double, Boolean>>>(); private var book: Book? = null; private val shown = HashMap<Double, Double>()
    var walls: List<Wall> = emptyList(); private set
    var gone: List<Gone> = emptyList(); private set
    var ices: List<Ice> = emptyList(); private set
    private fun traded(p: Double, t: Long, from: Long = t - KEEP) = tape[p]?.sumOf { if (it.first >= from) it.second else 0.0 } ?: 0.0
    @Synchronized fun deal(t: Long, price: Double, usd: Double, buy: Boolean) { val q = tape.getOrPut(price) { ArrayDeque() }; q.addLast(Triple(t, usd, buy)); while (q.isNotEmpty() && q.first().first < t - KEEP) q.removeFirst() }
    @Synchronized fun on(t: Long, b: Book) { val bb = b.bids.firstOrNull()?.price ?: return; val ba = b.asks.firstOrNull()?.price ?: return; val mid = (bb + ba) / 2; val now = HashMap<Double, Pair<Level, Boolean>>()
        val typical = { l: List<Level> -> l.filter { abs(it.price / mid - 1) <= ZONE / 2 }.map { it.usd }.sorted().let { if (it.size < 8) 0.0 else maxOf(it[it.size / 2], it.sum() / 1000) } }; val tb = typical(b.bids); val ta = typical(b.asks)
        for ((l, bid) in b.bids.map { it to true } + b.asks.map { it to false }) if (abs(l.price / mid - 1) <= ZONE) now[l.price] = l to bid
        for ((p, x) in now) { val (l, bid) = x; val m = if (bid) tb else ta; if (m > 0 && l.usd >= m * TIMES / 2) big.getOrPut(p) { Seen(l.usd, t, bid, l.orders, l.usd, m) }.let { it.usd = l.usd; it.orders = l.orders; it.top = maxOf(it.top, l.usd); it.typical = m } }
        val it = big.entries.iterator(); while (it.hasNext()) { val (p, s) = it.next(); val l = now[p]; val left = if (l != null && l.second == s.bid) l.first.usd else 0.0; if (left >= s.typical * TIMES / 4) continue
            if (abs(p / mid - 1) <= ZONE && s.top >= s.typical * TIMES && t - s.since >= 10) gone = (listOf(Gone(t, p, s.top, s.bid, traded(p, t) >= .4 * s.top || if (s.bid) bb < p else ba > p, t - s.since)) + gone).take(12); it.remove() }
        walls = big.filter { it.value.usd >= it.value.typical * TIMES }.map { (p, s) -> Wall(p, s.usd, s.bid, s.usd / s.typical, s.since, s.orders) }.sortedByDescending { it.usd }.take(12)
        for (p in listOf(bb, ba)) { val l = now.getValue(p).first; shown[p] = maxOf(shown[p] ?: 0.0, l.usd); val v = traded(p, t); val m = if (p == bb) tb else ta; if (v >= 5 * shown.getValue(p) && m > 0 && v >= TIMES * m && ices.none { it.price == p && t - it.at < KEEP }) ices = (listOf(Ice(p, v, shown.getValue(p), p == bb, t)) + ices).take(6) }
        shown.keys.removeAll { it !in now }; tape.entries.removeAll { (_, q) -> q.isEmpty() || q.last().first < t - KEEP }; book = b }
    /** Перекіс −1…+1 у межах частки part від ціни: плюс — покупців більше. */
    @Synchronized fun skew(part: Double): Double { val b = book ?: return 0.0; val m = (b.bids[0].price + b.asks[0].price) / 2; val x = b.bids.sumOf { if (it.price >= m * (1 - part)) it.usd else 0.0 }; val y = b.asks.sumOf { if (it.price <= m * (1 + part)) it.usd else 0.0 }; return if (x + y > 0) (x - y) / (x + y) else 0.0 }
}
