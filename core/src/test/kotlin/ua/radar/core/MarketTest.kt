package ua.radar.core

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue

class MarketTest {
    private val book = Book(listOf(Level(100.0, 50.0), Level(99.9, 100.0), Level(99.8, 900.0)), listOf(Level(100.1, 50.0), Level(100.2, 1000.0), Level(100.3, 60.0)))
    @Test fun `вартість входу й виходу за стаканом`() {
        assertEquals(100.1 / 100 - 1, book.roundTrip(50.0)!!, 1e-12); assertTrue(book.roundTrip(500.0)!! > book.roundTrip(50.0)!!); assertNull(book.roundTrip(5000.0))
        val b = Book(List(10) { Level(100.0 - it, if (it == 6) 900.0 else 100.0) }, List(10) { Level(101.0 + it, 100.0) }); assertEquals(setOf(94.0), b.walls(b.bids)); assertTrue(b.skew > 0)
    }
    @Test fun `футпринт рахує кластери`() {
        val f = Footprint(100.0); assertEquals(.02, f.step, 1e-12); f.add(60, 100.001, 10.0, true); f.add(70, 100.015, 5.0, false); f.add(80, 100.03, 40.0, true); f.add(130, 100.0, 7.0, false)
        assertEquals(2, f.columns.size); val c = f.columns.first(); assertEquals(45.0, c.delta, 1e-9); assertEquals(100.02, f.price(c.poc!!), 1e-9); assertEquals(5.0, c.cells.firstEntry().value.sell, 1e-9)
        for (i in 0..50) f.add(200L + i * 60, 100.0, 1.0, true); assertEquals(30, f.columns.size)
    }
    @Test fun `карта ліквідацій знімає пройдені рівні`() {
        val flat = List(60) { Candle(it * 300L, 100.0, 100.05, 99.95, 100.0, 1.0) }; val oi = List(60) { it * 300L to 1000.0 + if (it >= 10) 100.0 else 0.0 }
        val a = LiqMap.estimate(flat, oi); assertNotNull(a.firstOrNull { it.long && it.price in 99.2..99.6 }); assertNotNull(a.firstOrNull { !it.long && it.price in 100.4..100.8 })
        val hit = flat.toMutableList(); hit[30] = Candle(30 * 300L, 100.0, 100.05, 99.0, 100.0, 1.0); assertNull(LiqMap.estimate(hit, oi).firstOrNull { it.long && it.price in 99.2..99.6 })
    }
}
