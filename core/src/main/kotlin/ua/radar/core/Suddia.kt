package ua.radar.core

import java.io.DataInputStream
import java.io.InputStream
import kotlin.math.abs
import kotlin.math.ln
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

/** Вхід, який пропустив суддя. stopPart — відстань до стопа (частка ціни), score — очікуваний результат у R, why — що було за вхід і проти. */
data class Entry(val coin: String, val at: Long, val side: Side, val price: Double, val stopPart: Double, val score: Double, val why: List<Pair<String, Double>> = emptyList()) { val stop get() = price * (1 - side.sign * stopPart) }
/** Думка судді про монету: найкраща оцінка для LONG і SHORT, у R. */
data class Lean(val long: Double, val short: Double) { fun of(s: Side) = if (s == Side.LONG) long else short }

/**
 * 64 ознаки моменту входу на годинних свічках: лише те, що телефон завантажує й так. Формули й порядок ті самі, що в навчальному коді (navchannia/suddia/oznaky.py).
 * Перша літера назви: s — змінює знак для SHORT, p — стає 1−x, n — однакова для обох боків.
 */
object Oznaky { private const val NO = Double.NaN; const val WARM = 750
    private val H4 = listOf(1 to "1г", 4 to "4г", 24 to "1д", 168 to "7д"); private val H5 = H4 + (720 to "30д")
    val NAMES: List<String> = buildList { add("n vol"); for ((_, n) in H5) { add("s рух $n"); add("s BTC $n") }; for ((_, n) in H4) add("n OI $n"); for (n in listOf("1г", "4г", "1д")) add("n об'єм $n"); for ((_, n) in H4) add("s дельта $n"); add("s EMA200 4г"); add("s BTC EMA200"); add("s EMA50 1г")
        for (n in listOf("доби", "тижня", "місяця")) { add("p місце в діапазоні $n"); add("n ширина діапазону $n") }; add("s VWAP доби"); add("s VWAP тижня"); for ((_, n) in H4) add("p монет росте $n"); add("s оцінка ШІ"); add("s фандинг"); add("n година"); add("n день")
        for (k in listOf(14, 56)) { add("p RSI $k"); add("s DI $k"); add("n ADX $k"); add("s Боллінджер $k"); add("n ширина Боллінджера $k"); add("p MFI $k"); add("n ATR $k") }; add("s MACD"); add("s EMA 9/21"); add("s розбіжність дельти 24г"); add("s розбіжність дельти 96г"); add("n кореляція з BTC"); add("s сила до ринку 1д"); add("s сила до ринку 7д"); add("s тіні 12г"); add("s ефективність 1д") }
    val GROUPS = listOf("Рух BTC", "Рух монети", "Відкритий інтерес", "Обсяг", "Дельта", "Тренд EMA", "Місце в діапазоні", "VWAP", "Решта ринку", "Прогноз ШІ", "Фандинг", "Час і сесія", "Індикатори", "Стоп і волатильність")
    fun group(n: String): Int { val x = n.drop(2); return when { "дельт" in x -> 4; "BTC" in x -> 0; x.startsWith("рух") || "ефективність" in x || "тіні" in x -> 1; x.startsWith("OI") -> 2; "об'єм" in x -> 3; x.startsWith("EMA") -> 5; "діапазон" in x -> 6; "VWAP" in x -> 7; "монет росте" in x || "сила до" in x -> 8; "ШІ" in x -> 9; "фандинг" in x -> 10; x == "година" || x == "день" -> 11; x == "vol" || x.startsWith("ATR") -> 13; else -> 12 } }
    /** Те саме для SHORT. */
    fun flip(x: DoubleArray) = DoubleArray(x.size) { when (NAMES[it][0]) { 's' -> -x[it]; 'p' -> 1 - x[it]; else -> x[it] } }

    private inline fun mean(n: Int, i: Int, least: Int = max(2, n / 2), f: (Int) -> Double): Double { var s = 0.0; var k = 0; for (j in max(0, i - n + 1)..i) { val v = f(j); if (!v.isNaN()) { s += v; k++ } }; return if (k >= least) s / k else NO }
    private inline fun ewm(n: Int, alpha: Double, f: (Int) -> Double): DoubleArray { var a = 0.0; var w = 0.0; val y = DoubleArray(n) { NO }; for (i in 0 until n) { a *= 1 - alpha; w *= 1 - alpha; val v = f(i); if (!v.isNaN()) { a += v; w += 1 }; if (w > 0) y[i] = a / w }; return y }
    private fun span(x: DoubleArray, k: Int) = ewm(x.size, 2.0 / (k + 1)) { x[it] }
    private fun top(x: DoubleArray, n: Int, i: Int, k: Int): Double { var m = NO; var c = 0; for (j in max(0, i - n + 1)..i) if (!x[j].isNaN()) { c++; if (m.isNaN() || k * x[j] > k * m) m = x[j] }; return if (c >= max(2, n / 2)) m else NO }

    /** EMA200 на 4 годинах — це 800 годинних свічок, у вікні їх замало: старішу частину беремо з денних закриттів. */
    private fun ema800(w: CoinFeed, h0: Int): Double { val q = 1 - 2.0 / 801; val n = w.c.size; val d = w.days; val last = (h0 + n - 1) / 24 - 1; var a = 0.0; var b = 0.0; var k = 0.0; for (j in 0 until 24) k = k * q + 1; val day = Math.pow(q, 24.0)
        val from = w.c.indexOfFirst { !it.isNaN() }; if (from == 0) for (j in 0 until d.size) { val z = last - d.size + 1 + j; if ((z + 1) * 24 > h0) break; a *= day; b *= day; if (!d.c[j].isNaN()) { a += d.c[j] * k; b += k } }
        val gap = if (b > 0) h0 - (0 until d.size).map { (last - d.size + 2 + it) * 24 }.last { it <= h0 } else 0; val g = Math.pow(q, gap.toDouble()); a *= g; b *= g; if (b > 0 && gap > 0) { var z = 0.0; for (j in 0 until gap) z = z * q + 1; a += w.c[0] * z; b += z }
        for (i in 0 until n) { a *= q; b *= q; if (!w.c[i].isNaN()) { a += w.c[i]; b += 1 } }; return a / b }
    /** Спільне для всіх монет: BTC, частка монет, що ростуть, середній рух ринку. */
    class Market(val f: Feed) { val n = f.n; val i = n - 1; val logs = Array(f.coins.size) { c -> DoubleArray(n) { ln(f.coins[c].c[it]) } }; val btc = logs[0]
        val up = H4.map { (w, _) -> var k = 0; var g = 0; for (l in logs) { val d = l[i] - l[i - w]; if (!d.isNaN()) { k++; if (d > 0) g++ } }; if (k == 0) NO else g.toDouble() / k }
        private val step = DoubleArray(n) { j -> if (j == 0) 0.0 else { var s = 0.0; var k = 0; for (l in logs) { val d = l[j] - l[j - 1]; if (!d.isNaN()) { s += d; k++ } }; if (k == 0) 0.0 else s / k } }
        fun moved(w: Int): Double { var s = 0.0; for (j in i - w + 1..i) s += step[j]; return s }
        val ema200 = ln(ema800(f.coins[0], f.h0)) }
    /** Ознаки для LONG на останній закритій годині та звичний рух за добу. null — історії замало. ai — оцінка ШІ на цю годину. */
    fun of(m: Market, coin: Int, ai: Double?): Pair<DoubleArray, Double>? { val w = m.f.coins[coin]; val n = m.n; val i = n - 1; val a = w.c.indexOfFirst { !it.isNaN() }; if (a < 0 || n - a < WARM || w.c[i].isNaN()) return null
        val o = w.o; val h = w.h; val l = w.l; val c = w.c; val v = w.v; val lg = m.logs[coin]; val r = DoubleArray(n) { if (it == 0) lg[0] - lg[0] else lg[it] - lg[it - 1] }
        val vol = mean(72, i) { abs(r[it]) } * sqrt(24.0) + 1e-9; if (vol.isNaN() || vol <= 1e-4) return null; val lag = { x: DoubleArray, k: Int -> x[i] - x[i - k] }; val y = ArrayList<Double>(64); y += vol
        for ((k, _) in H5) { val z = vol * sqrt(k / 24.0); y += lag(lg, k) / z; y += lag(m.btc, k) / z }
        val oi = w.met[0]; for ((k, _) in H4) y += lag(oi, k)
        val va = mean(168, i) { v[it] } + 1e-9; for (k in intArrayOf(1, 4, 24)) y += ln((if (k > 1) mean(k, i) { v[it] } else v[i]) / va + 1e-6)
        val sv = { j: Int -> val q = w.spotV[j]; if (q > 0) q else NO }; val sd = { j: Int -> 2 * w.spotBuy[j] - sv(j) }; val dl = { k: Int -> if (k > 1) mean(k, i, f = sd) / (mean(k, i, f = sv) + 1e-9) else sd(i) / (sv(i) + 1e-9) }; for ((k, _) in H4) y += dl(k)
        y += (lg[i] - ln(ema800(w, m.f.h0))) / vol; y += (m.btc[i] - m.ema200) / vol; y += (lg[i] - ln(span(c, 50)[i])) / vol
        for (k in intArrayOf(24, 168, 720)) { val t = top(h, k, i, 1); val b = top(l, k, i, -1); y += (c[i] - b) / (t - b + 1e-12); y += ln(t / b) / vol }
        val tp = DoubleArray(n) { (h[it] + l[it] + c[it]) / 3 }; for (k in intArrayOf(24, 168)) y += ln(c[i] / (mean(k, i) { tp[it] * v[it] } / (mean(k, i) { v[it] } + 1e-12))) / vol
        y += m.up; y += ai ?: NO; var fund = NO; for (j in i downTo max(0, i - 12)) if (!w.fund[j].isNaN() && w.fund[j] != 0.0) { fund = w.fund[j]; break }; y += fund; val t = m.f.h0 + n; y += (t % 24).toDouble(); y += ((t / 24 + 4) % 7).toDouble()
        val tr = DoubleArray(n) { val p = c[max(0, it - 1)]; max(h[it] - l[it], max(abs(h[it] - p), abs(l[it] - p))) }; var a14 = NO
        for (k in intArrayOf(14, 56)) { val e = 1.0 / k; val u = ewm(n, e) { max(r[it], 0.0) }[i]; val d = ewm(n, e) { max(-r[it], 0.0) }[i]; y += u / (u + d + 1e-12); val at = ewm(n, e) { tr[it] }; if (k == 14) a14 = at[i]
            val hi = { j: Int -> if (j == 0) 0.0 else max(h[j] - h[j - 1], 0.0) }; val lo = { j: Int -> if (j == 0) 0.0 else max(l[j - 1] - l[j], 0.0) }; val p1 = ewm(n, e) { val q = hi(it); if (q > lo(it)) q else 0.0 }; val p2 = ewm(n, e) { val q = lo(it); if (q > hi(it)) q else 0.0 }
            val dx = DoubleArray(n) { val x1 = p1[it] / at[it]; val x2 = p2[it] / at[it]; (x1 - x2) / (x1 + x2 + 1e-12) }; y += dx[i]; y += ewm(n, e) { abs(dx[it]) }[i]
            val b = k + 6; val width = { j: Int -> val q = mean(b, j) { c[it] }; if (q.isNaN()) NO else { var s = 0.0; var z = 0; for (g in max(0, j - b + 1)..j) if (!c[g].isNaN()) { s += (c[g] - q) * (c[g] - q); z++ }; sqrt(s / (z - 1)) / q } }; val now = width(i); val q = mean(b, i) { c[it] }; y += (c[i] - q) / (now * q + 1e-12); y += ln(now) - ln(mean(480, i) { width(it) })
            val fl = { s: Int -> mean(k, i) { val z = if (it == 0) 0.0 else tp[it] - tp[it - 1]; if (s * z > 0) tp[it] * v[it] else 0.0 } }; val f1 = fl(1); y += f1 / (f1 + fl(-1) + 1e-12); y += ln(at[i] / c[i]) - ln(mean(720, i) { at[it] / c[it] }) }
        val e1 = span(c, 48); val e2 = span(c, 104); val mc = DoubleArray(n) { e1[it] - e2[it] }; y += (mc[i] - span(mc, 36)[i]) / a14; y += (span(c, 9)[i] - span(c, 21)[i]) / a14; val av = mean(720, i) { abs(r[it]) }
        for (k in intArrayOf(24, 96)) y += 5 * (mean(k, i, f = sd) / (mean(k, i, f = sv) + 1e-9)) - lag(lg, k) / (av * sqrt(k.toDouble())); y += corr(r, m.btc, i)
        for (k in intArrayOf(24, 168)) y += (lag(lg, k) - m.moved(k)) / (vol * sqrt(k / 24.0)); y += mean(12, i) { (min(o[it], c[it]) - l[it]) - (h[it] - max(o[it], c[it])) } / (mean(12, i) { h[it] - l[it] } + 1e-12); y += lag(lg, 24) / (mean(24, i) { abs(r[it]) } * 24 + 1e-12)
        return DoubleArray(y.size) { y[it].let { q -> if (q.isFinite()) q else NO } } to vol }
    private fun corr(r: DoubleArray, btc: DoubleArray, i: Int): Double { var a = 0.0; var b = 0.0; val n = 168; val s = i - n + 1; val g = { j: Int -> btc[j] - btc[j - 1] }; for (j in s..i) { a += r[j]; b += g(j) }; a /= n; b /= n; var x = 0.0; var y = 0.0; var z = 0.0; for (j in s..i) { val p = r[j] - a; val q = g(j) - b; x += p * q; y += p * p; z += q * q }; return x / sqrt(y * z) }
}

/**
 * «Суддя входу»: ліс дерев рішень, що оцінює кожен можливий вхід — монета, бік, відстань до стопа — і пропускає лише найкращі 3%.
 * Вчився на 2021–2026, перевірений рік за роком лише на минулому (navchannia/suddia).
 */
class Suddia(s: InputStream) { companion object { val STOPS = doubleArrayOf(.35, .6, 1.0, 1.7, 3.0); private const val MAX = .4; private const val MIN = .002; private val GROUP = Oznaky.NAMES.map { Oznaky.group(it) }.toIntArray() + intArrayOf(13, 13, 1) }
    /** Дерево: f — номер ознаки, t — поріг, k — що робити з пропуском (0 — вважати нулем, 1 — праворуч, 2 — ліворуч), v — середнє у вузлі, від'ємний нащадок — лист. */
    private class Tree(val f: ShortArray, val t: DoubleArray, val k: ByteArray, val l: ShortArray, val r: ShortArray, val v: FloatArray, val leaf: DoubleArray)
    private val trees: List<Tree>; private val parts: Int; /** Поріг входу. */ val limit: Double; /** Найменша оцінка, за якої суддя не заперечує проти угоди ШІ. */ val consent: Double; /** Найменша сила пробою: відстань від EMA50 у бік угоди, у звичних добових рухах. */ val strength: Double
    init { DataInputStream(s.buffered(1 shl 16)).use { d -> check(d.readInt() == Oznaky.NAMES.size + 3); parts = d.readInt(); limit = d.readDouble(); consent = d.readDouble(); strength = d.readDouble()
        trees = List(d.readInt()) { val n = d.readInt(); val f = ShortArray(n); val t = DoubleArray(n); val k = ByteArray(n); val l = ShortArray(n); val r = ShortArray(n); val v = FloatArray(n); for (i in 0 until n) { f[i] = d.readShort(); t[i] = d.readDouble(); k[i] = d.readByte(); l[i] = d.readShort(); r[i] = d.readShort(); v[i] = d.readFloat() }; Tree(f, t, k, l, r, v, DoubleArray(n + 1) { d.readDouble() }) } } }
    val size get() = trees.size
    private fun go(q: Tree, x: DoubleArray, i: Int): Int { val v = x[q.f[i].toInt()]; return (if (if (v.isNaN()) (if (q.k[i].toInt() == 0) 0.0 <= q.t[i] else q.k[i].toInt() == 2) else v <= q.t[i]) q.l[i] else q.r[i]).toInt() }
    /** Очікуваний результат у R після витрат. */
    fun score(x: DoubleArray): Double { var s = 0.0; for (q in trees) { var i = 0; while (i >= 0) i = go(q, x, i); s += q.leaf[-i - 1] }; return s / parts }
    /** Внесок груп ознак: наскільки кожна змінила оцінку. */
    fun why(x: DoubleArray): List<Pair<String, Double>> { val s = DoubleArray(Oznaky.GROUPS.size); for (q in trees) { var i = 0; while (i >= 0) { val j = go(q, x, i); s[GROUP[q.f[i].toInt()]] += (if (j >= 0) q.v[j].toDouble() else q.leaf[-j - 1]) - q.v[i]; i = j } }; return s.indices.map { Oznaky.GROUPS[it] to s[it] / parts }.sortedByDescending { abs(it.second) } }
    private fun row(x: DoubleArray, vol: Double, stop: Double, side: Side) = (if (side == Side.LONG) x else Oznaky.flip(x)) + doubleArrayOf(stop, vol * stop, side.sign.toDouble())
    class Result(/** Входи вище порога, від найкращого. */ val entries: List<Entry>, val leans: Map<String, Lean>, /** Відстань від EMA50 у звичних рухах, плюс — ціна вище. */ val ema: Map<String, Double>)
    private val ema50 = Oznaky.NAMES.indexOf("s EMA50 1г")
    fun look(f: Feed, ai: Map<String, Double>): Result { val m = Oznaky.Market(f); val at = Shi.T0 + (f.h0 + f.n) * 3600L; val out = ArrayList<Entry>(); val leans = HashMap<String, Lean>(); val ema = HashMap<String, Double>()
        for ((i, c) in Shi.COINS.withIndex()) { val (x, vol) = Oznaky.of(m, i, ai[c]) ?: continue; ema[c] = x[ema50]; val best = DoubleArray(2) { Double.NaN }
            for ((k, side) in Side.entries.withIndex()) for (s in STOPS) { if (vol * s > MAX || vol * s < MIN) continue; val y = row(x, vol, s, side); val z = score(y); if (best[k].isNaN() || z > best[k]) best[k] = z; if (z >= limit) out += Entry(c, at, side, f.coins[i].c[f.n - 1], vol * s, z) }
            if (!best[0].isNaN()) leans[c] = Lean(best[0], best[1]) }
        // На одну монету — найкращий варіант; пояснення рахуємо лише для нього.
        val top = out.sortedByDescending { it.score }.distinctBy { it.coin }.map { e -> val (x, vol) = Oznaky.of(m, Shi.COINS.indexOf(e.coin), ai[e.coin])!!; e.copy(why = why(row(x, vol, STOPS.minBy { abs(it * vol - e.stopPart) }, e.side))) }; return Result(top, leans, ema) }
}
