package ua.radar.skalp

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import ua.radar.core.Shi
import ua.radar.core.Tf
import java.io.File
import java.util.concurrent.ConcurrentLinkedQueue

@RunWith(RobolectricTestRunner::class) @Config(sdk = [34], application = android.app.Application::class)
class ZviazokTest { @get:Rule val dir = TemporaryFolder(); private val end = 1_798_300_800L
    /** Несправжня біржа: віддає рівно ті години, які просять, крім монет зі списку dead. */
    private fun web(asked: ConcurrentLinkedQueue<String>, dead: Set<String> = emptySet()): (String) -> String? = { u -> asked += u; val q = { k: String -> Regex("[?&]$k=(\\d+)").find(u)!!.groupValues[1].toLong() }; val c = Regex("/kline/([A-Z]+)_USDT").find(u)?.groupValues?.get(1)
        if (c == null || c in dead) null else { val s = if ("Day1" in u) 86400L else 3600L; val t = generateSequence((q("start") + s - 1) / s * s) { it + s }.takeWhile { it <= q("end") }.toList(); val p = t.map { 100.0 + it / s % 7 }; """{"data":{"time":$t,"open":$p,"high":${p.map { it + 1 }},"low":${p.map { it - 1 }},"close":$p,"vol":$p}}""" } }
    private fun hourly(q: Collection<String>) = q.filter { "Min60" in it && "index_price" !in it }
    @Test fun `після невдачі докачує лише те, чого бракує, а щогодини - лише хвіст`() { val f = File(dir.root, "s.bin"); val a = ConcurrentLinkedQueue<String>(); val shown = MIND_COINS
        assertNull(Dzherela(web(a, setOf("SOL")), Zapas(f), portion = { 2000 }) {}.load(end, shown)); assertEquals("SOL двічі", 21, hourly(a).size)
        val b = ConcurrentLinkedQueue<String>(); val r = Dzherela(web(b), Zapas(f), portion = { 2000 }) {}.load(end, shown)!!; assertEquals(1, hourly(b).size); assertTrue("SOL_USDT" in hourly(b)[0]); assertEquals("дні лише для SOL", 1, b.count { "Day1" in it }); val g = Dzherela(web(ConcurrentLinkedQueue(), setOf("BTC", "SOL")), why = { "сервер не відповів вчасно" }) {}; g.load(end, shown); assertEquals("сервер не відповів вчасно (BTC, SOL)", g.trouble)
        val c = ConcurrentLinkedQueue<String>(); val x = Dzherela(web(c), Zapas(f)) {}.load(end + 3600, shown)!!; assertEquals(20, hourly(c).size); assertTrue(hourly(c).all { "start=${end - 3 * 3600}" in it }); assertEquals(0, c.count { "Day1" in it })
        val whole = Dzherela(web(ConcurrentLinkedQueue())) {}.load(end + 3600, shown)!!; for (i in Shi.COINS.indices) { assertEquals(whole.feed.coins[i].c.toList(), x.feed.coins[i].c.toList()); assertEquals(whole.feed.coins[i].mark.toList(), x.feed.coins[i].mark.toList()); assertEquals(whole.feed.coins[i].days.c.toList(), x.feed.coins[i].days.c.toList()) }; assertEquals(r.feed.coins[0].c.last(), x.feed.coins[0].c[Dzherela.HOURS - 2], 0.0) }
    @Test fun `великі відповіді не проходять - качає порціями й збирає те саме`() { var small = 500; val w = web(ConcurrentLinkedQueue()); val q = ConcurrentLinkedQueue<Int>()
        val r = Dzherela({ u -> w(u)?.let { b -> val n = Regex("\"time\":\\[([^]]*)").find(b)!!.groupValues[1].split(",").size; q += n; if (n > 200) { small = 120; null } else b } }, portion = { small }) {}.load(end, MIND_COINS)!!; val x = Dzherela(w) {}.load(end, MIND_COINS)!!; assertTrue(q.any { it > 200 })
        for (i in Shi.COINS.indices) { assertEquals(x.feed.coins[i].c.toList(), r.feed.coins[i].c.toList()); assertEquals(400, r.feed.coins[i].days.size); assertEquals(x.feed.coins[i].days.c.toList(), r.feed.coins[i].days.c.toList()) } }
    @Test fun `день минув - денні свічки докачує хвостом`() { val z = Zapas(File(dir.root, "d.bin")); val w = web(ConcurrentLinkedQueue()); Dzherela(w, z) {}.load(end, MIND_COINS)!!; val q = ConcurrentLinkedQueue<String>(); val later = end + 3 * 86400; val r = Dzherela(web(q), z) {}.load(later, MIND_COINS)!!; val x = Dzherela(w) {}.load(later, MIND_COINS)!!; assertTrue(q.filter { "Day1" in it }.all { "start=${((end - 3600) / 86400 - 1) * 86400}&" in it }); for (i in Shi.COINS.indices) { assertEquals(x.feed.coins[i].days.c.toList(), r.feed.coins[i].days.c.toList()); assertEquals(x.feed.coins[i].c.toList(), r.feed.coins[i].c.toList()) } }
    /** Запас із додатка плюс живий хвіст мають дати рівно те саме, що повне завантаження. */
    @Test fun `наживо запас із додатка збігається з повним завантаженням`() { assumeTrue(System.getenv("RADAR_LIVE") != null); val e = System.currentTimeMillis() / 3600000 * 3600; val t = System.nanoTime(); val a = Dzherela(Net::get, Zapas(null) { File("src/main/assets/svichky.bin").inputStream() }) {}.load(e, MIND_COINS)!!; val sec = (System.nanoTime() - t) / 1e9; val b = Dzherela(Net::get) {}.load(e, MIND_COINS)!!; var bad = 0
        for (i in Shi.COINS.indices) for (g in listOf<(ua.radar.core.CoinFeed) -> DoubleArray>({ it.o }, { it.h }, { it.l }, { it.c }, { it.v }, { it.mark }, { it.spotV }, { it.spotBuy }, { it.days.h }, { it.days.l }, { it.days.c })) { val u = g(a.feed.coins[i]); val v = g(b.feed.coins[i]); assertEquals(v.size, u.size); for (k in u.indices) if (u[k] != v[k] && !(u[k].isNaN() && v[k].isNaN())) bad++ }; println("із запасом за $sec с, розбіжностей $bad"); assertEquals(0, bad); assertEquals(1.0, a.sources.getValue("Спот Binance"), 0.0) }
    @Test fun `без кількох монет можна, без BTC ні`() { val q = ConcurrentLinkedQueue<String>(); val r = Dzherela(web(q, setOf("SOL", "WLD"))) {}.load(end, MIND_COINS, 5)!!; assertTrue(r.feed.coins[Shi.COINS.indexOf("SOL")].c.last().isNaN()); assertEquals(.9, r.sources.getValue("Свічки MEXC"), 1e-9); assertNull(Dzherela(web(q, setOf("BTC"))) {}.load(end, MIND_COINS, 5)) }
    @Test fun `пошкоджений запас не заважає`() { val f = File(dir.root, "s.bin"); f.writeText("сміття"); assertNotNull(Dzherela(web(ConcurrentLinkedQueue()), Zapas(f)) {}.load(end, MIND_COINS)) }
    @Test fun `повільні необов'язкові джерела не затримують`() { val w = web(ConcurrentLinkedQueue()); val a = System.nanoTime(); assertNotNull(Dzherela({ u -> if ("binance" in u || "deribit" in u) { Thread.sleep(60_000); null } else w(u) }, Zapas(null), 1500) {}.load(end, MIND_COINS)); assertTrue((System.nanoTime() - a) / 1e9 < 8) }
    @Test fun `версії й опис оновлення`() { assertTrue(Onovlennia.newer("2.10", "2.9")); assertTrue(Onovlennia.newer("v3.0", "2.2")); assertFalse(Onovlennia.newer("2.2", "2.2")); assertFalse(Onovlennia.newer("2.1.9", "2.2"))
        val h = "ab".repeat(32); val r = { f: String, x: String -> """{"version":"2.3","file":"$f","size":16000000,"sha256":"$x","notes":"Нове"}""" }; assertEquals(Fresh("2.3", "Нове", Onovlennia.RAW + "Radar-Skalp-2.3.apk", 16000000, h), Onovlennia.parse(r("Radar-Skalp-2.3.apk", h))); assertNull("чужий шлях", Onovlennia.parse(r("../../zlo/Radar-Skalp-2.3.apk", h))); assertNull("без суми", Onovlennia.parse(r("Radar-Skalp-2.3.apk", ""))); assertNull(Onovlennia.parse("404: Not Found")) }
    /** Через справжню мережу: перша адреса мертва, друга віддає чужу сторінку, третя — біржа. */
    @Test fun `наживо переходить на робочу адресу`() { assumeTrue(System.getenv("RADAR_LIVE") != null); val old = Net.hosts; try { Net.hosts = listOf("nemaie.invalid", "github.com", "contract.mexc.co"); Net.host = "nemaie.invalid"; val b = Net.candles("BTC", Tf.H1, 10); assertNotNull(Net.trouble + " " + Net.host + Net.hosts.map { Net.check("https://$it/api/v1/contract/ping") }, b); assertEquals("contract.mexc.co", Net.host); assertEquals("", Net.trouble); Net.hosts = listOf("nemaie.invalid"); Net.host = "nemaie.invalid"; Thread.sleep(3100); assertNull(Net.candles("BTC", Tf.H1, 10)); assertTrue(Net.trouble, Net.trouble.isNotEmpty()); println("причина: ${Net.trouble}") } finally { Net.hosts = old; Net.host = old[0]; Thread.sleep(3100); Net.race() } }
}
