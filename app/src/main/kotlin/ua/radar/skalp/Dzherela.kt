package ua.radar.skalp

import org.json.JSONArray
import org.json.JSONObject
import ua.radar.core.Days
import ua.radar.core.Feed
import ua.radar.core.Shi
import java.io.DataInputStream
import java.io.DataOutputStream
import java.io.File
import java.util.concurrent.Callable
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors
import java.util.concurrent.Future
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import java.util.zip.GZIPInputStream
import java.util.zip.GZIPOutputStream
import kotlin.math.ln

/** Свічки, що вже є на телефоні: погодинні за HOURS годин і денні. Завдяки їм щогодини докачуються лише останні години, а після невдачі — лише те, чого бракує. */
class Zapas(private val file: File?) { private val n = Dzherela.HOURS; private val k = Shi.COINS.size
    @Volatile var h0 = 0; private set; var rows = Array(k) { Array(5) { DoubleArray(n) { Double.NaN } } }; private set; val days = arrayOfNulls<Days>(k); val dayOf = LongArray(k)
    init { runCatching { file?.takeIf { it.exists() }?.let { f -> DataInputStream(GZIPInputStream(f.inputStream(), 1 shl 16).buffered(1 shl 16)).use { d -> check(d.readInt() == MARK && d.readInt() == n && d.readInt() == k); val h = d.readInt(); val r = Array(k) { Array(5) { DoubleArray(n) { d.readDouble() } } }; val q = List(k) { d.readLong() to d.readInt().let { m -> if (m < 0) null else Days(DoubleArray(m) { d.readDouble() }, DoubleArray(m) { d.readDouble() }, DoubleArray(m) { d.readDouble() }) } }; h0 = h; rows = r; q.forEachIndexed { i, x -> dayOf[i] = x.first; days[i] = x.second } } } } }
    /** Пересуває вікно на нову годину. */
    fun move(to: Int) { val s = to - h0; if (s == 0) return; for (c in rows) for (q in c.indices) { val a = c[q]; c[q] = DoubleArray(n) { a.getOrElse(it + s) { Double.NaN } } }; h0 = to }
    /** З якої години качати: null — нічого не бракує. Три останні відомі години беремо ще раз, бо щойно закриту свічку біржа інколи уточнює. */
    fun from(i: Int): Int? { val c = rows[i][3]; val last = c.indexOfLast { !it.isNaN() }; return if (last == n - 1) null else maxOf(0, last - 2) }
    fun save() { val f = file ?: return; runCatching { val t = File(f.path + ".tmp"); DataOutputStream(object : GZIPOutputStream(t.outputStream(), 1 shl 16) { init { def.setLevel(1) } }.buffered(1 shl 16)).use { d -> d.writeInt(MARK); d.writeInt(n); d.writeInt(k); d.writeInt(h0); for (c in rows) for (q in c) for (x in q) d.writeDouble(x); for (i in 0 until k) { d.writeLong(dayOf[i]); val y = days[i]; d.writeInt(y?.size ?: -1); if (y != null) for (q in listOf(y.h, y.l, y.c)) for (x in q) d.writeDouble(x) } }; t.renameTo(f) } }
    private companion object { const val MARK = 0x52534b31 }
}

/** Збирає для ШІ живі дані з усіх джерел на спільну сітку годин. Обов'язкові лише свічки MEXC: решта може мовчати, ШІ навчений працювати й без неї. */
class Dzherela(private val get: (String) -> String?, private val zapas: Zapas = Zapas(null), private val patience: Long = 10_000, private val step: (Int, Int) -> Unit = { _, _ -> }, private val pause: (Long) -> Unit = Thread::sleep) {
    companion object { const val HOURS = 2000; private const val MX = "https://contract.mexc.com/api/v1/contract"; private const val BN = "https://fapi.binance.com"
        val NAMES = listOf("Свічки MEXC", "Індексна ціна MEXC", "Спот Binance", "Фандинг", "Очікувана волатильність (Deribit)", "Індекс страху й жадібності", "Відкритий інтерес Binance", "Лонги й шорти Binance") }
    /** Скільки монет із запитаних дало кожне джерело, частка 0–1. */
    class Result(val feed: Feed, val sources: Map<String, Double>)
    private fun <T> ask(url: String, tries: Int = 2, f: (String) -> T): T? { repeat(tries) { k -> if (k > 0) pause(600); get(url)?.let { s -> runCatching { f(s) }.getOrNull()?.let { return it } } }; return null }
    private fun num(o: JSONObject, k: String) = o.optString(k).toDoubleOrNull() ?: Double.NaN
    /** Необов'язковий запит. Відповідь читає у своєму потоці, а в спільні дані її записує лише потік load — запізніла відповідь нічого не зіпсує. */
    private inner class Late(val pool: ExecutorService) { val l = ArrayList<Future<(() -> Unit)?>>()
        fun <T> add(url: String, tries: Int = 2, read: (String) -> T, write: (T) -> Unit) { l += pool.submit(Callable { ask(url, tries, read)?.let { x -> { write(x) } } }) }
        fun take(until: Long) { for (f in l) runCatching { f.get(maxOf(0L, until - System.nanoTime()), TimeUnit.NANOSECONDS)?.invoke() }; l.clear() } }
    /** end — початок поточної години (секунди): усе, що пізніше, ще не закрите. gaps — без скількох монет (крім BTC) можна обійтися. */
    @Synchronized fun load(end: Long, shown: List<String>, gaps: Int = 0): Result? {
        val h0 = ((end - Shi.T0) / 3600).toInt() - HOURS; val f = Feed(h0, HOURS); val from = end - HOURS * 3600L; val t0 = System.nanoTime(); val hit = IntArray(NAMES.size); val at = { sec: Long -> Math.floorDiv(sec - from, 3600L).toInt() }; val fits = { x: Int -> x in 0 until HOURS }
        val pool = Executors.newFixedThreadPool(8); val side = Executors.newFixedThreadPool(8)
        try {
            zapas.move(h0); val today = (end - 3600) / 86400; val must = ArrayList<Future<*>>(); val left = AtomicInteger(); val n = Shi.COINS.size
            // Спершу обов'язкове: погодинні свічки, далі денні (лише завершені дні перед днем останньої закритої години — для режиму ринку й рівнів).
            for ((i, c) in Shi.COINS.withIndex()) zapas.from(i)?.let { k -> must += pool.submit { ask("$MX/kline/${c}_USDT?interval=Min60&start=${from + k * 3600L}&end=$end") { s -> val d = JSONObject(s).getJSONObject("data"); val t = d.getJSONArray("time"); val a = listOf("open", "high", "low", "close", "vol").map { d.getJSONArray(it) }; val x = IntArray(t.length()) { at(t.getLong(it)) }; check(x.any { it == HOURS - 1 }) { "остання година ще не готова" }
                for (q in 0..4) for (z in x.indices) if (fits(x[z])) zapas.rows[i][q][x[z]] = a[q].getDouble(z) }; step(left.incrementAndGet(), must.size) } }
            for ((i, c) in Shi.COINS.withIndex()) if (zapas.dayOf[i] != today || zapas.days[i] == null) must += pool.submit { ask("$MX/kline/${c}_USDT?interval=Day1&start=${(today - 400) * 86400}&end=$end") { s -> val d = JSONObject(s).getJSONObject("data"); val t = d.getJSONArray("time"); val k = (0 until t.length()).filter { t.getLong(it) / 86400 < today }; check(k.isNotEmpty()); val g = { m: String -> d.getJSONArray(m).let { a -> DoubleArray(k.size) { a.getDouble(k[it]) } } }; zapas.days[i] = Days(g("high"), g("low"), g("close")); zapas.dayOf[i] = today }; step(left.incrementAndGet(), must.size) }
            // Решта джерел вантажиться водночас, в окремій черзі, і не може затримати відповідь надовго.
            val late = Late(side); val idx = { c: String -> f.coins[Shi.COINS.indexOf(c)] }
            late.add("https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=BTC&start_timestamp=${(end - 48 * 3600) * 1000}&end_timestamp=${end * 1000}&resolution=3600", read = { s -> val a = JSONObject(s).getJSONObject("result").getJSONArray("data"); check(a.length() > 0); List(a.length()) { k -> val r = a.getJSONArray(k); at(r.getLong(0) / 1000) to r.getDouble(4) } }) { l -> l.forEach { (x, v) -> if (fits(x)) f.dvol[x] = v }; hit[4]++ }
            late.add("https://api.alternative.me/fng/?limit=12", read = { s -> val a = JSONObject(s).getJSONArray("data"); check(a.length() > 0); List(a.length()) { k -> val r = a.getJSONObject(k); at(r.getString("timestamp").toLong()) to r.getString("value").toDouble() } }) { l -> l.forEach { (x, v) -> for (z in maxOf(0, x) until minOf(HOURS, x + 24)) f.fear[z] = v }; hit[5]++ }
            // Binance Futures: у деяких країнах недоступна. Якщо перша відповідь не прийшла — не наполягаємо до наступної години.
            val sym = { c: String -> if (c == "PEPE") "1000PEPEUSDT" else "${c}USDT" }; val got = HashMap<String, Int>()
            val row = { l: Late, c: String, path: String, key: String, m: Int, done: () -> Unit -> l.add("$BN/futures/data/$path?symbol=${sym(c)}&period=1h&limit=500", 1, { s -> val a = JSONArray(s); check(a.length() > 0); List(a.length()) { k -> val r = a.getJSONObject(k); at(r.getLong("timestamp") / 1000) - 1 to num(r, key) } }) { q -> q.forEach { (x, v) -> if (fits(x) && v > 0) idx(c).met[m][x] = ln(v) }; done() } }
            val probe = Late(side); row(probe, "BTC", "openInterestHist", "sumOpenInterest", 0) { hit[6]++ }
            for (c in shown) { val w = idx(c)
                late.add("https://data-api.binance.vision/api/v3/klines?symbol=${c}USDT&interval=1h&limit=1000", read = { s -> val a = JSONArray(s); List(a.length()) { k -> val r = a.getJSONArray(k); Triple(at(r.getLong(0) / 1000), r.getString(5).toDouble(), r.getString(9).toDouble()) } }) { l -> l.forEach { (x, v, b) -> if (fits(x)) { w.spotV[x] = v; w.spotBuy[x] = b } }; hit[2]++ }
                late.add("$MX/kline/index_price/${c}_USDT?interval=Min60&start=${end - 60 * 3600}&end=$end", read = { s -> val d = JSONObject(s).getJSONObject("data"); val t = d.getJSONArray("time"); val x = d.getJSONArray("close"); List(t.length()) { at(t.getLong(it)) to x.getDouble(it) } }) { l -> l.forEach { (x, v) -> if (fits(x)) w.index[x] = v }; hit[1]++ }
                late.add("$MX/funding_rate/history?symbol=${c}_USDT&page_num=1&page_size=20", read = { s -> val a = JSONObject(s).getJSONObject("data").getJSONArray("resultList"); List(a.length()) { k -> val r = a.getJSONObject(k); at(r.getLong("settleTime") / 1000) to r.getDouble("fundingRate") * 1e4 } }) { l -> l.forEach { (x, v) -> if (fits(x)) w.fund[x] = v }; hit[3]++ } }
            step(0, must.size); must.forEach { runCatching { it.get() } }; if (must.isNotEmpty()) zapas.save()
            for ((i, w) in f.coins.withIndex()) { val d = zapas.days[i]; if (zapas.from(i) != null || d == null || zapas.dayOf[i] != today) continue; hit[0]++; w.days = d; for ((q, to) in listOf(w.o, w.h, w.l, w.c, w.v, w.mark).withIndex()) System.arraycopy(zapas.rows[i][if (q == 5) 3 else q], 0, to, 0, HOURS); w.fill() }
            if (f.coins[0].c[HOURS - 1].isNaN() || n - hit[0] > gaps) return null
            val until = maxOf(t0 + patience * 1_000_000, System.nanoTime() + patience * 500_000); probe.take(until)
            if (hit[6] > 0) for (c in shown) { val w = idx(c); if (c != "BTC") row(late, c, "openInterestHist", "sumOpenInterest", 0) { hit[6]++ }
                for ((m, path) in listOf("topLongShortAccountRatio", "topLongShortPositionRatio", "globalLongShortAccountRatio").withIndex()) row(late, c, path, "longShortRatio", m + 1) { if ((got.merge(c, 1, Int::plus) ?: 0) == 3) hit[7]++ }
                late.add("$BN/futures/data/takerlongshortRatio?symbol=${sym(c)}&period=5m&limit=100", 1, { s -> val a = JSONArray(s); val m = HashMap<Int, ArrayList<Double>>(); for (k in 0 until a.length()) { val r = a.getJSONObject(k); val v = num(r, "buySellRatio"); if (v > 0) m.getOrPut(at(r.getLong("timestamp") / 1000)) { ArrayList() } += ln(v.coerceIn(.05, 20.0)) }; m }) { m -> for ((x, l) in m) if (fits(x) && l.size >= 4) w.met[4][x] = l.average() }
                late.add("$BN/fapi/v1/fundingRate?symbol=${sym(c)}&limit=20", 1, { s -> val a = JSONArray(s); check(a.length() > 2); List(a.length()) { k -> val r = a.getJSONObject(k); at(r.getLong("fundingTime") / 1000) to num(r, "fundingRate") * 1e4 } }) { l -> w.fund.fill(Double.NaN); l.forEach { (x, v) -> if (fits(x)) w.fund[x] = v } } }
            late.take(until)
            for (w in f.coins) for (m in w.met.take(4)) hold(m)
            val need = mapOf(0 to n, 4 to 1, 5 to 1); return Result(f, NAMES.indices.associate { NAMES[it] to hit[it].toDouble() / (need[it] ?: shown.size) })
        } finally { pool.shutdownNow(); side.shutdownNow() }
    }
    /** Останнє значення чинне ще до двох годин: Binance публікує ці дані із запізненням. */
    private fun hold(m: DoubleArray) { val n = m.size; for (k in 1..2) { val i = n - 3 + k; if (i > 0 && m[i].isNaN()) m[i] = m[i - 1] } }
}
