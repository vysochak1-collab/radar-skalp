package ua.radar.skalp

import android.content.Context
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.async
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancelChildren
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import org.json.JSONArray
import org.json.JSONObject
import ua.radar.core.Answer
import ua.radar.core.Breakout
import ua.radar.core.Candle
import ua.radar.core.Pokaznyky
import ua.radar.core.Probii
import ua.radar.core.Shi
import ua.radar.core.Side
import ua.radar.core.Suddia
import ua.radar.core.Tf
import ua.radar.core.Zony
import java.io.File
import kotlin.math.ln

/** Монети, які дивиться додаток: сім без комісії та 13 найбільших за обсягом і з досить довгою історією. */
val MIND_COINS = listOf("PEPE", "ARB", "ENA", "FET", "SUI", "BNB", "SOL", "BTC", "ETH", "XRP", "ZEC", "DOGE", "LINK", "LTC", "AVAX", "NEAR", "ADA", "DOT", "TAO", "WLD")
/** Відповідь ШІ на закриття години at. */
data class Verdict(val coin: String, val at: Long, val price: Double, val a: Answer) { val until get() = at + Shi.HOURS * 3600 }
/** Іспит наживо: що ШІ сказав і що сталося. exit = 0, доки 4 години не минули. move — рух у названий бік. */
data class Exam(val coin: String, val side: Side, val t: Long, val price: Double, val power: Int, val exit: Double = 0.0) {
    val until get() = t + Shi.HOURS * 3600; val done get() = exit > 0; val move get() = side.sign * ln(exit / price); val right get() = move > 0; val strong get() = power >= Shi.STRONG }
/** Стан ринку на останню годину: режим, наскільки BTC нижче річного максимуму. */
data class Market(val regime: Zony.Regime, val fall: Double)

/** Щогодини збирає дані, питає ШІ й суддю про кожну монету та веде рахунок. */
class Mind(private val ctx: Context) {
    val verdicts = MutableStateFlow<Map<String, Verdict>>(emptyMap()); val exams = MutableStateFlow<List<Exam>>(emptyList()); val state = MutableStateFlow("Завантажую ШІ…"); val sources = MutableStateFlow<Map<String, Double>>(emptyMap()); val market = MutableStateFlow<Market?>(null)
    /** Найгірша комісія тейкера з кількох відповідей MEXC. */
    val fees = MutableStateFlow<Map<String, Double>>(emptyMap()); private var feesAt = 0L
    /** Порожньо — зв'язок є, інакше причина, чому немає свіжих даних. */
    val trouble = MutableStateFlow("")
    /** Що думає суддя входу про кожну монету. */
    val judge = MutableStateFlow<Suddia.Result?>(null)
    /** Свіжі пробої за добу, від найновішого. */
    val breaks = MutableStateFlow<List<Breakout>>(emptyList())
    /** Скільки коштує увійти й вийти за живим стаканом на розмір нової угоди, частка ціни. */
    val costs = MutableStateFlow<Map<String, Double>>(emptyMap())
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default); private var users = 0; private val file = File(ctx.filesDir, "ispyt4.json"); private var asked = 0L; private var misses = 0; private var turn = 0; private val sp = ctx.getSharedPreferences("umovy", Context.MODE_PRIVATE)
    private val data = lazy { Dzherela(Net::get, Zapas(File(ctx.filesDir, "svichky2.bin")) { ctx.assets.open("svichky.bin") }, why = Net::why, portion = Net::portion, step = { k, n -> if (verdicts.value.isEmpty()) state.value = if (k >= n) "Збираю решту даних і рахую прогноз…" else if (Net.careful()) "Завантажую малими порціями: $k з $n" else "Завантажую свічки: $k з $n" }) }
    /** Рахунок: угоди, ризик і сейф. */
    val book = Rakhunok(File(ctx.filesDir, "rakhunok.json"))
    @Volatile private var shi: Shi? = null; @Volatile var suddia: Suddia? = null; private set
    init { exams.value = load(); book.terms = MIND_COINS.mapNotNull { c -> sp.getString(c, null)?.split(" ")?.mapNotNull { it.toDoubleOrNull() }?.takeIf { it.size == 3 }?.let { c to Contract(it[0], it[1], it[2]) } }.toMap(); fees.value = book.terms.mapValues { it.value.fee }; listOf("ispyt3.json", "zhurnal.json", "svichky.bin").forEach { File(ctx.filesDir, it).delete() } }
    fun acquire() = synchronized(this) { if (users++ == 0) scope.launch(Dispatchers.IO) { run() } }
    fun release() = synchronized(this) { if (users > 0 && --users == 0) scope.coroutineContext[Job]?.cancelChildren() }
    private suspend fun run() = coroutineScope {
        // ШІ читаємо з пам'яті, поки шукаємо робочу адресу біржі: чекати одне одного їм не треба.
        val brains = async(Dispatchers.Default) { shi != null || runCatching { suddia = Suddia(ctx.assets.open("suddia.bin")); shi = Shi(ctx.assets.open("rozum.bin")) }.isSuccess }
        launch(Dispatchers.IO) { Net.race(); Net.prices(MIND_COINS)?.let { book.onPrices(it, now(), ::missed) }; while (isActive) { runCatching { terms() }; delay(60_000) } }
        if (!brains.await()) { state.value = "Не вдалося завантажити ШІ"; return@coroutineScope }
        while (isActive) { val t = now(); val hour = t / 3600 * 3600
            if (asked != hour && t - hour >= 5) { if (verdicts.value.isEmpty()) state.value = "З'єднуюся з MEXC…"; val ok = runCatching { ask(hour) }.getOrElse { trouble.value = "помилка в додатку: ${it.javaClass.simpleName}"; false }
                if (ok) { misses = 0; trouble.value = "" } else { misses++; if (!trouble.value.startsWith("помилка")) trouble.value = why() }
                state.value = if (ok) "" else if (verdicts.value.isEmpty()) "Немає даних MEXC: ${trouble.value}. Пробую ще…" else "Дані на ${timeAt(verdicts.value.values.maxOf { it.at })}. Нових немає: ${trouble.value}" }
            // Обережний режим: щоразу ціни угод і ще п'ять монет по черзі.
            val l = if (!Net.careful()) MIND_COINS else (book.state.value.deals.map { it.p.coin } + List(5) { MIND_COINS[(turn + it) % MIND_COINS.size] }).distinct(); turn += 5
            runCatching { Net.prices(l)?.let { book.onPrices(it, now(), ::missed) } }; runCatching { settle(now()) }; delay(if (asked != hour) (if (misses < 5) 3000 else 10_000) else if (book.state.value.deals.isEmpty()) 20_000 else 10_000) } }
    private fun why(): String { val cm = ctx.getSystemService(android.net.ConnectivityManager::class.java); return if (cm?.activeNetwork == null) "телефон без інтернету" else (if (data.isInitialized()) data.value.trouble else "").ifEmpty { Net.trouble }.ifEmpty { "біржа не відповіла" } }
    /** Комісії та розміри контрактів. MEXC час від часу називає різну комісію, тож питаємо п'ять разів і беремо найгіршу. Не затримує сигналів: до відповіді діють збережені. */
    private fun terms() { if (now() - feesAt < 6 * 3600) return; var n = 0; repeat(5) { k -> if (k > 0) Thread.sleep(700); val x = MIND_COINS.chunked(5).flatMap { l -> l.map { c -> java.util.concurrent.CompletableFuture.supplyAsync { Net.contract(c)?.let { c to it } } }.mapNotNull { it.join() } }.toMap(); n = maxOf(n, x.size)
        val y = book.terms + x.mapValues { (c, v) -> v.copy(fee = maxOf(v.fee, if (k == 0 && feesAt == 0L) 0.0 else book.terms[c]?.fee ?: 0.0)) }; book.terms = y; fees.value = y.mapValues { it.value.fee } }
        if (n == MIND_COINS.size) { feesAt = now(); sp.edit().apply { book.terms.forEach { (c, v) -> putString(c, "${v.fee} ${v.unit} ${v.size}") } }.apply() } }
    /** Лише закриті години: свічка, що ще малюється, у відповідь не потрапляє. Після трьох невдач відповідаємо й без кількох монет. */
    @Synchronized private fun ask(hour: Long): Boolean { if (asked == hour) return true; val gaps = if (misses >= 3) 5 else 0; val r = data.value.load(hour, MIND_COINS, gaps) ?: return false; var w = 0; while (book.terms.isEmpty() && w++ < 25) Thread.sleep(200); sources.value = r.sources
        val btc = r.feed.coins[0]; market.value = Zony.regime(btc.c.last(), btc.days)?.let { Market(it, Zony.fall(btc.c.last(), btc.days)) }; val brain = shi ?: return false; val m = Pokaznyky.Market(r.feed)
        val all = MIND_COINS.mapNotNull { c -> brain.answer(m, c)?.let { Verdict(c, hour, r.feed.coins[Shi.COINS.indexOf(c)].c.last(), it) } }; all.sortedByDescending { kotlin.math.abs(it.a.score) }.forEach(::take); if (all.size < MIND_COINS.size - gaps) { trouble.value = "помилка в додатку: ШІ відповів лише на ${all.size} монет"; return false }
        val s = (suddia ?: return false).look(r.feed, all.associate { it.coin to it.a.score }); judge.value = s
        breaks.value = MIND_COINS.flatMap { c -> val b = Probii.candles(r.feed, Shi.COINS.indexOf(c)); (Probii.scan(c, b) + Probii.push(c, b)).filter { hour - it.at in 0..86400 } }.sortedWith(compareByDescending<Breakout> { it.at }.thenByDescending { it.good }.thenByDescending { it.volume })
        Net.prices(MIND_COINS)?.let { book.onPrices(it, now(), ::missed) }; val fund = MIND_COINS.associateWith { c -> r.feed.coins[Shi.COINS.indexOf(c)].fund.last().let { if (it.isNaN()) 0.0 else it / 1e4 } }
        book.onHour(hour, now(), all.associate { it.coin to it.a.score }, all.associate { it.coin to it.a.sigma }, fund, brain.limit, breaks.value, s.entries, View(s.leans, s.ema, suddia!!.consent, suddia!!.strength, market.value?.regime)); asked = hour; price(); return true }
    /** Вартість входу для щойно відкритих угод: широкий спред — єдине, що стакан надійно каже проти угоди. */
    private fun price() { val l = book.state.value.deals.filter { now() - it.p.at < 3600 }; costs.value = l.mapNotNull { d -> Net.depth(d.p.coin, book.terms[d.p.coin]?.size ?: return@mapNotNull null)?.roundTrip(d.p.value(d.p.entry))?.let { d.p.coin to it } }.toMap() }
    private fun missed(c: String, from: Long) = Net.range(c, Tf.M5, from, null)
    /** Записує відповідь в іспит напряму: одна незавершена на монету. */
    internal fun take(v: Verdict) { verdicts.value = verdicts.value + (v.coin to v); val l = exams.value; if (l.any { it.coin == v.coin && (it.t == v.at || !it.done && it.until > v.at) }) return; exams.value = (l + Exam(v.coin, v.a.side, v.at, v.price, v.a.power)).takeLast(4000); save() }
    private fun settle(now: Long) { for (x in exams.value.filter { !it.done && now >= it.until + 5 }) { val b = Net.range(x.coin, Tf.M5, x.until - 1800, x.until) ?: continue; close(x, b.filter { it.t < x.until && it.t + 300 <= now }, now)?.let { y -> exams.value = exams.value.map { if (it === x) y else it }; save() } } }
    private fun now() = System.currentTimeMillis() / 1000
    companion object { /** Ціна наприкінці строку за 5-хвилинними свічками. null — ще рано або даних немає. */
        fun close(x: Exam, b: List<Candle>, now: Long): Exam? = if (now >= x.until && b.isNotEmpty() && b.last().t >= x.until - 900) x.copy(exit = b.last().c) else null }
    fun clear() { exams.value = emptyList(); save() }
    private fun save() { val a = JSONArray(); exams.value.forEach { x -> a.put(JSONObject().put("c", x.coin).put("s", x.side.name).put("t", x.t).put("p", x.price).put("w", x.power).put("e", x.exit)) }; val t = File(file.path + ".tmp"); t.writeText(a.toString()); t.renameTo(file) }
    private fun load() = runCatching { val a = JSONArray(file.readText()); List(a.length()) { i -> val o = a.getJSONObject(i); Exam(o.getString("c"), Side.valueOf(o.getString("s")), o.getLong("t"), o.getDouble("p"), o.getInt("w"), o.getDouble("e")) } }.getOrDefault(emptyList())
}
