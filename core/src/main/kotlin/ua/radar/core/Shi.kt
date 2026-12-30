package ua.radar.core

import java.io.DataInputStream
import java.io.InputStream
import kotlin.math.abs
import kotlin.math.exp
import kotlin.math.ln
import kotlin.math.ln1p
import kotlin.math.sqrt
import kotlin.math.tanh

/** Рисунок останніх 64 чотиригодинних свічок для згорткової частини мережі. */
object Look { const val BARS = 64; const val CH = 6
    /** Чотиригодинні свічки, що закінчуються останньою закритою годиною. */
    fun four(h: List<Candle>): List<Candle> = h.drop(h.size % 4).chunked(4) { q -> Candle(q[0].t, q[0].o, q.maxOf { it.h }, q.minOf { it.l }, q[3].c, q.sumOf { it.v }) }
    fun bars(f: Feed, i: Int): List<Candle> { val w = f.coins[i]; val a = w.c.indexOfFirst { !it.isNaN() }; return if (a < 0) emptyList() else four((a until f.n).map { Candle(Shi.T0 + (f.h0 + it) * 3600L, w.o[it], w.h[it], w.l[it], w.c[it], w.v[it]) }) }
    private fun past(x: DoubleArray, from: Int): DoubleArray { val a = 1 - 2.0 / 201; var s = 0.0; var w = 0.0; val y = DoubleArray(x.size) { Double.NaN }; for (i in x.indices) { if (w > 0) y[i] = s / w; if (i >= from) { s = s * a + x[i]; w = w * a + 1 } }; return y }
    /** Рух, верх, низ, тіло, обсяг, рух BTC — у звичній волатильності монети. */
    fun input(c: List<Candle>, btc: List<Candle>): FloatArray? {
        val n = minOf(c.size, btc.size); if (n < 180) return null; val b = btc.takeLast(n); val k0 = c.takeLast(n); if (k0.last().t != b.last().t || k0.first().t != b.first().t) return null
        val r = { q: List<Candle> -> DoubleArray(q.size) { if (it == 0) 0.0 else ln(q[it].c / q[it - 1].c) } }; val sd = { x: DoubleArray -> past(DoubleArray(x.size) { x[it] * x[it] }, 1).also { m -> for (i in m.indices) m[i] = sqrt(m[i]) } }
        val rc = r(c); val s = sd(rc); val rb = r(btc); val sb = sd(rb); val vm = past(DoubleArray(c.size) { c[it].v }, 0); val x = FloatArray(CH * BARS)
        for (k in 0 until BARS) { val i = c.size - BARS + k; val j = btc.size - BARS + k; val q = c[i]; val lc = ln(q.c); val f = doubleArrayOf(rc[i] / s[i], (ln(q.h) - lc) / s[i], (ln(q.l) - lc) / s[i], (lc - ln(q.o)) / s[i], ln1p(q.v / (vm[i] + 1e-9)) - .69, rb[j] / sb[j])
            for (z in 0 until CH) x[z * BARS + k] = if (f[z].isFinite()) f[z].coerceIn(-8.0, 8.0).toFloat() else 0f }
        return x
    }
    private val P = intArrayOf(0, 2, 1, 3, 4, 5); private val F = floatArrayOf(-1f, -1f, -1f, -1f, 1f, -1f)
    /** Той самий графік догори дном. ШІ порівнює обидва, тому не має схильності «завжди вгору». */
    fun mirror(x: FloatArray) = FloatArray(x.size) { val q = it / BARS; x[P[q] * BARS + it % BARS] * F[q] }
    fun mirrorNumbers(x: FloatArray) = FloatArray(x.size) { if (it < Pokaznyky.S) -x[it] else x[it] }
}

private fun DataInputStream.floats(n: Int): FloatArray { val b = ByteArray(n * 4); readFully(b); return FloatArray(n).also { java.nio.ByteBuffer.wrap(b).asFloatBuffer().get(it) } }
/** Нейромережа: 234 показники і рисунок свічок → 32 числа, що описують момент → напрям. Близько 360 тисяч ваг. */
class Brain(d: DataInputStream, private val inputs: Int) {
    private class W(val w: FloatArray, val b: FloatArray)
    private val a: W; private val b: W; private val n1: W; private val n2: W; private val c1: W; private val c2: W; private val c3: W; private val f: W; private val e: W; private val o: W
    init { val r = { w: Int, k: Int -> W(d.floats(w), d.floats(k)) }; a = r(384 * inputs, 384); b = r(384 * 384, 384); n1 = r(384, 384); n2 = r(384, 384); c1 = r(32 * 6 * 4, 32); c2 = r(48 * 32 * 4, 48); c3 = r(64 * 48 * 4, 64); f = r(96 * 384, 96); e = r(32 * 480, 32); o = r(8 * 32, 8) }
    private fun gelu(x: Double): Double = x * .5 * (1 + erf(x / 1.4142135623730951))
    private fun erf(x: Double): Double { val t = 1 / (1 + .3275911 * abs(x)); val y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - .284496736) * t + .254829592) * t * exp(-x * x); return if (x >= 0) y else -y }
    private fun conv(x: FloatArray, ci: Int, n: Int, w: W): FloatArray { val m = (n - 4) / 2 + 1; return FloatArray(w.b.size * m) { val q = it / m; val p = it % m * 2; var s = w.b[q].toDouble(); for (c in 0 until ci) for (k in 0..3) s += w.w[(q * ci + c) * 4 + k] * x[c * n + p + k]; gelu(s).toFloat() } }
    private fun dense(x: FloatArray, w: W) = DoubleArray(w.b.size) { q -> var s = w.b[q].toDouble(); val p = q * x.size; for (i in x.indices) s += w.w[p + i] * x[i]; s }
    private fun norm(x: DoubleArray, w: W): FloatArray { val m = x.average(); var v = 0.0; for (y in x) v += (y - m) * (y - m); val s = sqrt(v / x.size + 1e-5); return FloatArray(x.size) { ((x[it] - m) / s * w.w[it] + w.b[it]).toFloat() } }
    fun embed(x: FloatArray, q: FloatArray): FloatArray { val y = dense(x, a); for (i in y.indices) y[i] = gelu(y[i]); val z = norm(y, n1); val g = dense(z, b); val h = norm(DoubleArray(384) { z[it] + gelu(g[it]) }, n2); val t = dense(conv(conv(conv(q, 6, 64, c1), 32, 31, c2), 48, 14, c3), f)
        val r = dense(FloatArray(480) { if (it < 384) h[it] else gelu(t[it - 384]).toFloat() }, e); return FloatArray(32) { tanh(r[it]).toFloat() } }
    /** Схильність до росту за 4 години. */
    fun lean(v: FloatArray) = dense(v, o)[5]
}
/** Ліс дерев рішень, навчений на тих самих показниках. */
class Forest(d: DataInputStream) {
    private class Tree(val f: ShortArray, val t: DoubleArray, val l: ShortArray, val r: ShortArray, val v: DoubleArray)
    private val trees = List(d.readInt()) { val n = d.readInt(); val k = d.readInt(); val f = ShortArray(n); val t = DoubleArray(n); val l = ShortArray(n); val r = ShortArray(n); for (i in 0 until n) { f[i] = d.readShort(); t[i] = d.readDouble(); l[i] = d.readShort(); r[i] = d.readShort() }; Tree(f, t, l, r, DoubleArray(k) { d.readDouble() }) }
    val size get() = trees.size
    fun lean(x: FloatArray): Double { var s = 0.0; for (q in trees) { var i = if (q.f.isEmpty()) -1 else 0; while (i >= 0) i = (if (x[q.f[i].toInt()] <= q.t[i]) q.l[i] else q.r[i]).toInt(); s += q.v[-i - 1] }; return s }
}

/** Відповідь ШІ. power 0–4, chance — як часто така відповідь справджувалась на роках, яких ШІ не бачив. why — внесок груп даних: плюс підтримує відповідь, мінус суперечить. */
data class Answer(val side: Side, val power: Int, val chance: Double, val sigma: Double, val score: Double, val why: List<Pair<String, Double>> = emptyList())

class Shi(mind: InputStream) {
    companion object {
        val COINS = "BTC ETH SOL BNB XRP DOGE ADA LINK AVAX LTC DOT PEPE SUI ENA ARB FET ZEC TAO NEAR WLD".split(" "); const val T0 = 1609459200L; const val HOURS = 4; const val STRONG = 3
        /** Частка влучань за силою відповіді: іспит 2023–2026, 20 монет. */
        val CHANCE = doubleArrayOf(.504, .527, .548, .576, .60)
        private val GROUP = Pokaznyky.NAMES.map { Pokaznyky.group(it) }.toIntArray()
    }
    private val nets: List<Brain>; private val woods: List<Forest>; private val netW: FloatArray; private val woodW: FloatArray; private val steps: FloatArray
    init {
        DataInputStream(mind.buffered(1 shl 16)).use { d -> val k = d.readInt(); val n = d.readInt() + d.readInt(); check(n == Pokaznyky.S + Pokaznyky.U); steps = d.floats(4); netW = d.floats(k); nets = List(k) { Brain(d, n) }; val t = d.readInt(); woodW = d.floats(t); woods = List(t) { Forest(d) } }
    }
    /** Межа сильного сигналу: найсильніші 5% відповідей. */
    val limit get() = steps[STRONG - 1].toDouble()
    val trees = woods.sumOf { it.size }
    /** Зважена думка мереж і дерев. few — лише частина мереж, для швидких пояснень. */
    internal fun net(x: FloatArray, q: FloatArray, few: Boolean = false): Double { val a = Look.mirrorNumbers(x); val b = Look.mirror(q); var s = 0.0; val step = if (few) 3 else 1; for (i in nets.indices step step) s += netW[i] * step * (nets[i].lean(nets[i].embed(x, q)) - nets[i].lean(nets[i].embed(a, b))) / 2; return s }
    internal fun wood(x: FloatArray): Double { val a = Look.mirrorNumbers(x); var s = 0.0; for (i in woods.indices) s += woodW[i] * (woods[i].lean(x) - woods[i].lean(a)) / 2; return s }
    private fun score(x: FloatArray, q: FloatArray, few: Boolean = false) = net(x, q, few) + wood(x)
    fun answer(m: Pokaznyky.Market, coin: String): Answer? {
        val i = COINS.indexOf(coin); if (i < 0 || !m.ready(i) || !m.ready(0)) return null; val x = Pokaznyky.of(m, i); val q = Look.input(Look.bars(m.f, i), Look.bars(m.f, 0)) ?: return null; val s = score(x, q); if (!s.isFinite()) return null
        val side = if (s >= 0) Side.LONG else Side.SHORT; val k = side.sign; val power = steps.count { abs(s) >= it }
        val s1 = score(x, q, true); val why = Pokaznyky.GROUPS.mapIndexedNotNull { g, n -> if (x.indices.none { GROUP[it] == g && x[it] != 0f }) null else n to k * (s1 - score(FloatArray(x.size) { if (GROUP[it] == g) 0f else x[it] }, q, true)) }.sortedByDescending { abs(it.second) }
        return Answer(side, power, CHANCE[power], m.sigma(i), s, why)
    }
}
