package ua.radar.core

import java.io.DataInputStream
import java.io.File
import java.util.zip.GZIPInputStream
import kotlin.math.abs
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull
import kotlin.test.assertTrue

/** Суддя в додатку мусить бачити й казати те саме, що й у дослідженні. */
class SuddiaTest { private val dir = File("../app/src/main/assets"); private val judge by lazy { Suddia(File(dir, "suddia.bin").inputStream()) }
    private val feed by lazy { ShiTest.feed(javaClass.getResourceAsStream("/etalon.bin.gz")!!) }
    private fun ref() = DataInputStream(GZIPInputStream(javaClass.getResourceAsStream("/suddia.bin.gz")!!).buffered(1 shl 16))
    @Test fun `ознаки й оцінки збігаються з дослідженням`() { val m = Oznaky.Market(feed); val bad = ArrayList<String>(); assertEquals(64, Oznaky.NAMES.size); assertTrue(Oznaky.NAMES.all { Oznaky.group(it) in Oznaky.GROUPS.indices })
        ref().use { d -> val names = d.readUTF().split("|"); assertEquals(names, Oznaky.NAMES); for ((i, c) in Shi.COINS.withIndex()) { val ai = d.readDouble(); val vol = d.readDouble(); val x = DoubleArray(64) { d.readDouble() }; val s = DoubleArray(10) { d.readDouble() }; val (y, v) = Oznaky.of(m, i, ai)!!; assertEquals(vol, v, vol * 1e-4)
            for (k in x.indices) if (x[k].isNaN() != y[k].isNaN() || abs(x[k] - y[k]) > 1e-2 + 2e-3 * abs(x[k])) bad += "$c ${Oznaky.NAMES[k]}: ${y[k]} замість ${x[k]}"
            for (q in 0..9) { val side = Side.entries[q / 5]; val st = Suddia.STOPS[q % 5]; val row = { a: DoubleArray, w: Double -> (if (side == Side.LONG) a else Oznaky.flip(a)) + doubleArrayOf(st, w * st, side.sign.toDouble()) }; if (s[q].isNaN()) continue
                assertEquals(s[q], judge.score(row(DoubleArray(64) { x[it].toFloat().toDouble() }, vol)), 2e-4, "$c дерева $q"); val z = judge.score(row(y, v)); if (abs(z - s[q]) > .06) bad += "$c вхід $q: $z замість ${s[q]}" } } }
        assertTrue(bad.isEmpty(), bad.joinToString("\n")) }
    @Test fun `погляд на ринок`() { val t = System.nanoTime(); val r = judge.look(feed, Shi.COINS.associateWith { 0.0 }); println("суддя: ${(System.nanoTime() - t) / 1_000_000} мс, дерев ${judge.size}, поріг ${judge.limit}, входів ${r.entries.size}"); assertEquals(20, r.leans.size); assertEquals(20, r.ema.size); assertTrue(r.entries.all { it.score >= judge.limit && it.stopPart in .002..0.4 && it.why.isNotEmpty() }); assertEquals(r.entries.size, r.entries.distinctBy { it.coin }.size)
        assertNull(Oznaky.of(Oznaky.Market(Feed(0, 2000)), 0, 1.0)); val (x, _) = Oznaky.of(Oznaky.Market(feed), 2, 1.0)!!; val y = x + doubleArrayOf(1.0, .03, 1.0); val none = x.copyOf().also { it[11] = Double.NaN; it[18] = Double.NaN } + doubleArrayOf(1.0, .03, 1.0); assertTrue(judge.score(none).isFinite()); println(judge.why(y).take(4)) }
    @Test fun `вхід судді в рахунку`() { val e = Entry("SOL", 0, Side.SHORT, 100.0, .04, .5); assertEquals(104.0, e.stop, 1e-9); assertTrue(Ryzyk.alive(e, 100.0) && !Ryzyk.alive(e, 104.1)); val n = Ryzyk.size(e, 1000.0, .01, 100.0); assertEquals(125.0, n, 1e-9); val p = Ryzyk.open(e, n, 100.0, 0, 1000.0, 0.0); assertEquals(80.0, p.take, 1e-9); assertEquals(5.0, p.risk, 1e-9); assertEquals(null, Ryzyk.exit(p, 9.0, 3600, 6.0)); assertEquals(Exit.TIME, Ryzyk.exit(p, 9.0, 400 * 3600, 6.0)); assertEquals(2000.0, Ryzyk.size(e.copy(stopPart = .004), 1000.0, .03, 100.0), 1e-6) }
    @Test fun `стакан - лімітки, зникнення, айсберг`() { val s = Stakan(); val book = { big: Double, top: Double -> Book(List(40) { Level(top - it * .01, if (it == 5) big else 10.0, if (it == 5) 1 else 3) }, List(40) { Level(top + .01 + it * .01, 10.0) }) }
        for (t in 0L..20L) s.on(t, book(500.0, 100.0)); val w = s.walls.single(); assertEquals(99.95, w.price, 1e-9); assertEquals(50.0, w.times, 1e-9); assertEquals(0L, w.since); assertEquals(1, w.orders); assertTrue(s.skew(.01) > .3)
        s.on(21, book(0.0, 100.0)); assertTrue(s.walls.isEmpty()); assertEquals(false, s.gone.single().eaten); for (t in 30L..45L) s.on(t, book(500.0, 100.0)); s.deal(46, 99.95, 450.0, false); s.on(46, book(5.0, 99.95)); assertEquals(true, s.gone.first().eaten)
        repeat(20) { s.deal(50, 99.95, 10.0, false) }; s.on(50, book(500.0, 99.95)); assertTrue(s.ices.any { it.bid && it.usd >= 200.0 }) }
    @Test fun `рівні минулих періодів`() { val z = java.time.ZoneOffset.UTC; val a = java.time.LocalDate.parse("2024-12-20"); val b = List(740) { i -> val t = a.plusDays(i.toLong()); if (t > java.time.LocalDate.parse("2026-12-28")) null else Candle(t.atStartOfDay(z).toEpochSecond(), 1.0, 10.0 + t.dayOfYear, 1.0 / t.dayOfYear, 1.0, 1.0) }.filterNotNull(); val r = Rivni.of(b).toMap(); assertEquals(8, r.size); assertEquals(10.0 + 361, r["Макс. дня"]); assertEquals(10.0 + 361, r["Макс. тижня"]); assertEquals(10.0 + 334, r["Макс. місяця"]); assertEquals(375.0, r["Макс. року"]) }
}
