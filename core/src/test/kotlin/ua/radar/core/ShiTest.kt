package ua.radar.core

import java.io.DataInputStream
import java.io.File
import java.util.zip.GZIPInputStream
import kotlin.math.abs
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull
import kotlin.test.assertTrue

/** Код додатка мусить рахувати те саме, що й навчальний код на Python: 234 показники, мережі, дерева, ключ пам'яті. */
class ShiTest {
    private val dir = File("../app/src/main/assets"); private val shi by lazy { Shi(File(dir, "rozum.bin").inputStream()) }
    private class Ref(val x: DoubleArray, val q: DoubleArray, val net: Double, val tree: Double, val sigma: Double, val key: DoubleArray)
    companion object { fun read(d: DataInputStream): Feed { val h0 = d.readInt(); val n = d.readInt(); val r = { k: Int -> DoubleArray(k) { d.readDouble() } }; val f = Feed(h0, n); r(n).copyInto(f.dvol); r(n).copyInto(f.fear)
        for (c in f.coins) { val p = r(n * 5); val s = r(n * 6); for (i in 0 until n) { c.o[i] = p[i * 5]; c.h[i] = p[i * 5 + 1]; c.l[i] = p[i * 5 + 2]; c.c[i] = p[i * 5 + 3]; c.v[i] = p[i * 5 + 4]; c.spotV[i] = s[i * 6 + 4]; c.spotBuy[i] = s[i * 6 + 5] }; r(n).copyInto(c.mark); r(n).copyInto(c.index); r(n).copyInto(c.fund); val m = r(n * 5); for (i in 0 until n) for (k in 0 until 5) c.met[k][i] = m[i * 5 + k]; val q = d.readInt(); c.days = Days(r(q), r(q), r(q)) }
        return f }
        fun feed(s: java.io.InputStream) = DataInputStream(GZIPInputStream(s).buffered(1 shl 16)).use(::read) }
    private val data by lazy { DataInputStream(GZIPInputStream(javaClass.getResourceAsStream("/etalon.bin.gz")!!).buffered(1 shl 16)).use { d -> val f = read(d); val r = { k: Int -> DoubleArray(k) { d.readDouble() } }
        f to List(20) { val x = r(234); val q = r(384); val z = r(3); Ref(x, q, z[0], z[1], z[2], r(32)) } } }
    @Test fun `назви показників у тому ж порядку`() { assertEquals(javaClass.getResource("/nazvy.txt")!!.readText().trim().split("\n"), Pokaznyky.NAMES); assertEquals(listOf(-1), Pokaznyky.NAMES.filter { Pokaznyky.group(it) < 0 }.map { -1 }.distinct()); println(Pokaznyky.GROUPS.indices.associate { g -> Pokaznyky.GROUPS[g] to Pokaznyky.NAMES.count { Pokaznyky.group(it) == g } }) }
    @Test fun `показники, мережі, дерева й пам'ять збігаються з еталоном`() { val m = Pokaznyky.Market(data.first); val bad = ArrayList<String>()
        for ((i, c) in Shi.COINS.withIndex()) { val r = data.second[i]; val x = Pokaznyky.of(m, i); for (k in x.indices) if (abs(x[k] - r.x[k]) > 4e-3) bad += "$c ${Pokaznyky.NAMES[k]} ${x[k]} замість ${r.x[k]}"; val q = Look.input(Look.bars(data.first, i), Look.bars(data.first, 0))!!; for (k in q.indices) if (abs(q[k] - r.q[k]) > 2e-3) { bad += "$c рисунок $k ${q[k]} замість ${r.q[k]}"; break }
            val fx = FloatArray(234) { r.x[it].toFloat() }; val fq = FloatArray(384) { r.q[it].toFloat() }; assertEquals(r.net, shi.net(fx, fq), 1e-3, c); assertEquals(r.tree, shi.wood(fx), 1e-5, c); assertEquals(r.sigma * 2 / 1e4, m.sigma(i), 1e-7)
            val n = shi.net(x, q); val t = shi.wood(x); println("%-5s мережа %.4f / %.4f  дерева %.5f / %.5f".format(c, n, r.net, t, r.tree)); assertEquals(r.net, n, .03, c); assertEquals(r.tree, t, .06, c) }
        assertTrue(bad.isEmpty(), bad.take(20).joinToString("\n")) }
    @Test fun `відповідь повна, без Binance ШІ теж працює`() { val f = data.first; val m = Pokaznyky.Market(f); val a = shi.answer(m, "SOL")!!; val t = System.nanoTime(); repeat(5) { shi.answer(m, "SOL") }; println("відповідь ${(System.nanoTime() - t) / 5_000_000} мс, дерев ${shi.trees}\n$a"); assertEquals(12, a.why.size)
        val g = Feed(f.h0, f.n); f.coins.zip(g.coins).forEach { (x, y) -> x.o.copyInto(y.o); x.h.copyInto(y.h); x.l.copyInto(y.l); x.c.copyInto(y.c); x.v.copyInto(y.v); y.days = x.days }; val b = shi.answer(Pokaznyky.Market(g), "SOL")!!; assertEquals(8, b.why.size); assertTrue(b.score.isFinite()); assertNull(shi.answer(Pokaznyky.Market(Feed(f.h0, f.n)), "SOL")); assertNull(shi.answer(m, "НЕМА")) }
    @Test fun `пропуски свічок заповнюються без руху`() { val c = CoinFeed(10); for (i in listOf(0, 1, 4, 5)) { c.o[i] = 1.0; c.h[i] = 2.0; c.l[i] = 1.0; c.c[i] = 1.5 + i; c.v[i] = 3.0; c.mark[i] = c.c[i] }; c.fill(); assertEquals(listOf(1.5, 2.5, 2.5, 2.5, 5.5, 6.5, 6.5), c.c.take(7)); assertEquals(0.0, c.v[2]) }
    @Test fun `сесії враховують літній час`() { val t = { x: String -> java.time.Instant.parse(x).epochSecond }; assertEquals("Лондон", Zony.session(t("2026-01-15T08:30:00Z"))); assertEquals("Азія", Zony.session(t("2026-01-15T07:30:00Z"))); assertEquals("Лондон", Zony.session(t("2026-07-15T07:30:00Z"))); assertEquals("Лондон і Нью-Йорк", Zony.session(t("2026-07-15T13:30:00Z"))); assertEquals("Лондон", Zony.session(t("2026-01-15T13:30:00Z"))); assertEquals("Нью-Йорк", Zony.session(t("2026-01-15T17:00:00Z")))
        assertEquals(8 to 13, java.time.LocalDate.parse("2026-03-10").toEpochDay().let { Zony.london(it) to Zony.newYork(it) }); assertEquals(8 to 13, java.time.LocalDate.parse("2026-10-27").toEpochDay().let { Zony.london(it) to Zony.newYork(it) }) }
    @Test fun `режим ринку`() { val d = { p: (Int) -> Double -> val c = DoubleArray(400, p); Days(c, c, c) }; assertEquals(Zony.Regime.PEAK, Zony.regime(200.0, d { 100.0 + it / 4 })); assertEquals(Zony.Regime.DEEP, Zony.regime(40.0, d { 100.0 })); assertEquals(Zony.Regime.BEAR, Zony.regime(70.0, d { 100.0 })); assertEquals(null, Zony.regime(70.0, Days(DoubleArray(5), DoubleArray(5), DoubleArray(5)))) }
}
