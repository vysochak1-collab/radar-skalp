package ua.radar.skalp

import android.graphics.Bitmap
import android.graphics.Canvas
import androidx.activity.ComponentActivity
import androidx.compose.foundation.layout.height
import androidx.compose.ui.unit.dp
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.GlobalScope
import kotlinx.coroutines.launch
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import ua.radar.core.Answer
import ua.radar.core.Candle
import ua.radar.core.Side
import java.io.File

@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [34], qualifiers = "w393dp-h3300dp-420dpi")
class MindTest {
    @get:org.junit.Rule val rule = createAndroidComposeRule<ComponentActivity>()
    private val app get() = RuntimeEnvironment.getApplication() as App; private val t0 = 1_800_000_000L
    private fun v(c: String, power: Int, at: Long, side: Side = Side.LONG) = Verdict(c, at, 100.0, Answer(side, power, .55, .02, 7.0))
    private fun bar(i: Int, l: Double, h: Double, c: Double) = Candle(t0 + i * 300L, 100.0, h, l, c, 1.0)
    @Test fun `одна незавершена відповідь на монету`() { File(app.filesDir, "ispyt4.json").delete(); val m = Mind(app); m.take(v("SOL", 1, t0)); m.take(v("SOL", 1, t0 + 3600)); assertEquals(1, m.exams.value.size); m.take(v("PEPE", 4, t0 + 3600)); assertTrue(m.exams.value.last().strong); m.take(v("SOL", 1, t0 + 4 * 3600)); assertEquals(2, m.exams.value.count { it.coin == "SOL" }); assertEquals(m.exams.value, Mind(app).exams.value) }
    @Test fun `підсумок рахує напрям`() { val x = Exam("SOL", Side.LONG, t0, 100.0, 4); val full = List(48) { bar(it, 99.0, 102.0, 101.0) }; assertNull(Mind.close(x, full, t0 + 3000)); assertNull(Mind.close(x, full.take(10), x.until + 10)); Mind.close(x, full, x.until + 10)!!.let { assertTrue(it.right && it.strong); assertEquals(Math.log(1.01), it.move, 1e-9) }; assertFalse(Mind.close(x.copy(side = Side.SHORT), full, x.until + 10)!!.right) }
    /** Формати Binance Futures, як у її документації: звідси сервер недоступний, тож перевіряємо розбір на зразках. */
    @Test fun `розбір джерел і робота без Binance`() { val end = 1_798_300_800L; val h = { k: Int -> end - k * 3600L }
        val web = { bn: Boolean -> { u: String -> when { "/kline/index_price/" in u -> """{"data":{"time":[${h(1)}],"close":[100.0]}}"""
            "interval=Day1" in u -> { val t = (0..401).map { (end / 86400 - it) * 86400 }.reversed(); val p = t.map { 100 + it / 86400 % 5 }; """{"data":{"time":$t,"open":$p,"high":$p,"low":$p,"close":$p,"vol":$p}}""" }
            "/kline/" in u -> { val t = (1..1990).map { h(it) }.reversed(); val p = t.map { 100 + it / 3600 % 7 }; """{"data":{"time":$t,"open":$p,"high":${p.map { it + 1 }},"low":${p.map { it - 1 }},"close":$p,"vol":$p}}""" }
            "data-api" in u -> """[[${h(1)}000,"1","1","1","1","50.0",0,"0",1,"30.0","0","0"]]"""; "funding_rate/history" in u -> """{"data":{"resultList":[{"settleTime":${h(3)}000,"fundingRate":0.0002}]}}"""; "deribit" in u -> """{"result":{"data":[[${h(1)}000,50,51,49,50.5]]}}"""; "alternative" in u -> """{"data":[{"value":"15","timestamp":"${h(10)}"}]}"""
            !bn -> null; "openInterestHist" in u -> """[{"symbol":"X","sumOpenInterest":"20403.6","sumOpenInterestValue":"1.5","timestamp":${h(1)}000},{"symbol":"X","sumOpenInterest":"20500.0","sumOpenInterestValue":"1.5","timestamp":${h(0)}000}]"""; "takerlongshortRatio" in u -> "[" + (1..12).joinToString(",") { """{"buySellRatio":"2.0","buyVol":"1","sellVol":"1","timestamp":${(end - it * 300) * 1000}}""" } + "]"
            "LongShort" in u -> """[{"symbol":"X","longShortRatio":"1.5","longAccount":"0.6","shortAccount":"0.4","timestamp":${h(0)}000}]"""; "/fapi/v1/fundingRate" in u -> "[" + (0..2).joinToString(",") { """{"symbol":"X","fundingRate":"0.00030000","fundingTime":${h(2 + 8 * it)}000}""" } + "]"; else -> error(u) } } }
        val a = Dzherela(web(true)) {}.load(end, MIND_COINS)!!; val n = Dzherela.HOURS; val w = a.feed.coins[2]; assertTrue(a.sources.values.toString(), a.sources.values.all { it == 1.0 }); assertEquals(Math.log(20403.6), w.met[0][n - 2], 1e-9); assertEquals(Math.log(20500.0), w.met[0][n - 1], 1e-9); assertEquals(Math.log(1.5), w.met[3][n - 1], 1e-9); assertEquals(Math.log(2.0), w.met[4][n - 1], 1e-9); assertEquals(3.0, w.fund[n - 2], 1e-9); assertEquals(100.0, w.index[n - 1], 0.0); assertEquals(30.0, w.spotBuy[n - 1], 0.0); assertEquals(50.5, a.feed.dvol[n - 1], 0.0); assertEquals(401, w.days.size); assertEquals(100.0 + ((end - 3600) / 86400 - 1) % 5, w.days.c.last(), 0.0); assertEquals(15.0, a.feed.fear[n - 1], 0.0)
        val b = Dzherela(web(false)) {}.load(end, MIND_COINS)!!; assertEquals(0.0, b.sources.getValue("Відкритий інтерес Binance"), 0.0); assertEquals(2.0, b.feed.coins[2].fund[n - 3], 1e-9); assertTrue(b.feed.coins[2].met[0].all { it.isNaN() }); assertNull("без свічок MEXC відповіді немає", Dzherela({ null }) {}.load(end, MIND_COINS)) }
    private fun shot(dir: String, n: String) { rule.waitForIdle(); val w = rule.activity.window.decorView; val b = Bitmap.createBitmap(w.width, w.height, Bitmap.Config.ARGB_8888); rule.runOnUiThread { w.draw(Canvas(b)) }; File(dir, "$n.png").outputStream().use { b.compress(Bitmap.CompressFormat.PNG, 100, it) } }
    /** Живі дані всіх джерел через справжню мережу: ШІ, суддя, рахунок, стакан, графік. Запуск: RADAR_LIVE=<тека>. */
    @Test fun `наживо`() { val dir = System.getenv("RADAR_LIVE"); assumeTrue(dir != null); dir!!; val m = app.mind; m.book.restart(Plan(1000.0, .03, false, null)); val a = System.currentTimeMillis(); m.acquire(); while (System.currentTimeMillis() - a < 200_000 && !(m.judge.value != null && m.state.value.isEmpty())) Thread.sleep(300); val sec = (System.currentTimeMillis() - a) / 1000.0; assertEquals(MIND_COINS.size, m.verdicts.value.size); val j = m.judge.value!!; assertEquals(20, j.leans.size); Thread.sleep(3000)
        File(dir, "ohliad.txt").writeText("готово за $sec с\nпоріг ${m.suddia!!.limit} згода ${m.suddia!!.consent} сила ${m.suddia!!.strength}\n" + m.verdicts.value.values.joinToString("\n") { "${it.coin} ${it.price} ${it.a.side} ${it.a.power} ${"%.2f".format(it.a.score)} суддя ${j.leans[it.coin]} ema ${j.ema[it.coin]}" } + "\nвходи ${j.entries}\nпробої ${m.breaks.value}\nугоди ${m.book.state.value.deals}\nвартість ${m.costs.value}\nджерела ${m.sources.value}\n${m.market.value}\n${m.fees.value}\n${m.book.terms}")
        val px = m.book.prices.value; assertEquals(MIND_COINS.size, px.size); rule.setContent { RadarApp(m) }; Thread.sleep(500); shot(dir, "1_uhody_zhyvi"); rule.onNodeWithText("Ринок").performClick(); shot(dir, "2_rynok"); m.book.restart(Plan(1000.0, .03, false, null)); rule.onNodeWithText("Стакан").performClick(); rule.waitUntil(20_000) { app.potik.depth.value != null }; Thread.sleep(45_000); repeat(5) { rule.waitForIdle(); Thread.sleep(300) }; shot(dir, "3_stakan"); val d = app.potik.depth.value!!; File(dir, "ohliad.txt").appendText("\nстакан ${d.coin} рівнів ${d.book.bids.size}/${d.book.asks.size} перекіс ${d.near} ${d.far} вартість 1000: ${d.book.roundTrip(1000.0)}\n${d.walls.joinToString("\n")}\nзникли ${d.gone}\nайсберги ${d.ices}"); assertTrue(d.book.bids.size > 100 && d.print != null)
        rule.onNodeWithText("Графік").performClick(); rule.waitUntil(40_000) { rule.onAllNodesWithText("Завантажую графік…").fetchSemanticsNodes().isEmpty() }; Thread.sleep(1500); shot(dir, "4_hrafik"); rule.onNodeWithText("Опції").performClick(); shot(dir, "5_optsii"); m.release()
        // Приклад для знімків: три джерела угод за справжніми цінами.
        val none = { _: String, _: Long -> null as List<Candle>? }; val now = System.currentTimeMillis() / 1000; val h = now / 3600 * 3600; m.book.restart(Plan(1000.0, .03, false, null, most = 3)); m.book.onPrices(px, now - 5000, none); val p = { c: String -> px.getValue(c) }; val why = listOf("Рух BTC" to .2, "Решта ринку" to .1, "Дельта" to .05, "Обсяг" to -.03)
        m.book.onHour(h - 3600, h - 3590, mapOf("SOL" to 5.0), mapOf("SOL" to .012), emptyMap(), 1.0, listOf(ua.radar.core.Breakout("LINK", h - 3600, Side.LONG, p("LINK") * .985, p("LINK") * .95, 3, 2.6, p("LINK"))), listOf(ua.radar.core.Entry("ETH", h - 3600, Side.SHORT, p("ETH"), .031, .42, why))); m.book.onPrices(mapOf("SOL" to p("SOL") * 1.013, "ETH" to p("ETH") * .978, "LINK" to p("LINK") * .991), now, none)
        m.book.plan(m.book.state.value.plan.copy(real = true, most = 4)); m.book.onHour(h, h + 10, emptyMap(), emptyMap(), emptyMap(), 1.0, emptyList(), listOf(ua.radar.core.Entry("AVAX", h, Side.LONG, p("AVAX"), .027, .51, why))); rule.onNodeWithText("Угоди").performClick(); Thread.sleep(300); shot(dir, "6_uhody_pryklad"); widget(dir, "7_vidzhet", m, true); widget(dir, "7_kruzhok", m, false); m.book.skip("AVAX"); widget(dir, "8_vidzhet", m, true); widget(dir, "8_kruzhok", m, false) }
    @Test fun `вигляд оновлення`() { val dir = System.getenv("RADAR_LIVE"); assumeTrue(dir != null); val f = Fresh("2.3", "Швидший запуск і нові адреси MEXC.", "u", 16264042, null); rule.setContent { androidx.compose.foundation.layout.Column { listOf(Upd.New(f), Upd.Loading(f, .42f), Upd.Ready(f, File("x")), Upd.Latest, Upd.Fail("GitHub не показує релізів: репозиторій приватний. Відкрийте сторінку релізів у браузері, де ви увійшли в GitHub.")).forEach { VersionBody(it, "2.2", false, {}, {}, {}, {}); androidx.compose.foundation.layout.Spacer(androidx.compose.ui.Modifier.height(12.dp)) } } }; shot(dir!!, "9_onovlennia") }
    private fun widget(dir: String, n: String, m: Mind, open: Boolean) { val v = WidgetView(rule.activity); v.put(m.book.state.value, m.book.prices.value); v.open = open; val w = v.wantW(); val h = v.wantH(); v.layout(0, 0, w, h); val b = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888); v.draw(Canvas(b)); File(dir, "$n.png").outputStream().use { b.compress(Bitmap.CompressFormat.PNG, 100, it) } }
}
