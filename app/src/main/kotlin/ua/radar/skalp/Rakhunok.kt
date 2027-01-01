package ua.radar.skalp

import org.json.JSONArray
import org.json.JSONObject
import ua.radar.core.Breakout
import ua.radar.core.Candle
import ua.radar.core.Entry
import ua.radar.core.Exit
import ua.radar.core.Lean
import ua.radar.core.Position
import ua.radar.core.Ryzyk
import ua.radar.core.Side
import ua.radar.core.Vault
import ua.radar.core.Way
import ua.radar.core.Zony
import java.io.File
import java.time.Instant
import java.time.ZoneId
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlin.math.abs
import kotlin.math.floor

/** Умови контракту: найгірша комісія тейкера, найменша позиція в монетах і розмір контракту. */
data class Contract(val fee: Double, val unit: Double, val size: Double = unit)
/** Думка судді для рахунку: leans — оцінки за монетами, ema — відстань від EMA50, consent і strength — пороги, regime — стан ринку. */
data class View(val leans: Map<String, Lean>, val ema: Map<String, Double>, val consent: Double, val strength: Double, val regime: Zony.Regime? = null) { /** Частка звичного обсягу за станом ринку, 0 — не входити. */ fun part(s: Side) = regime?.let { Ryzyk.part(it, s) } ?: 1.0 }
/** Налаштування рахунку. sleep — від і до якої години не турбувати, null — цілодобово. breaks — чи брати пробої, judge — чи брати входи судді, most — скільки угод можна тримати водночас (0 — без межі). */
data class Plan(val deposit: Double = 100.0, val risk: Double = .03, val real: Boolean = false, val sleep: Pair<Int, Int>? = 1 to 9, val vault: Vault = Vault(), val breaks: Boolean = true, val judge: Boolean = true, val most: Int = 2)
/** Стан угоди: NEW — чекаємо «Я увійшов», OPEN — відкрита, CLOSE — треба закрити. На папері все відбувається одразу. */
enum class Step { NEW, OPEN, CLOSE }
data class Deal(val p: Position, val step: Step, val why: Exit? = null, val checked: Long = p.at, val since: Long = p.at, /** Чим саме хороший вхід. */ val note: String = "")
data class Closed(val coin: String, val side: Side, val at: Long, val end: Long, val entry: Double, val exit: Double, val money: Double, val share: Double, val why: Exit, val way: Way = Way.AI)
/** Переказ між роботою та сейфом. to > 0 — у сейф, менше нуля — назад у роботу. done — користувач зробив переказ на біржі. */
data class Move(val at: Long, val to: Double, val done: Boolean)
data class Account(val plan: Plan = Plan(), val cash: Double = plan.deposit, val safe: Double = 0.0, val peak: Double = plan.deposit, val month: Int = 0, val monthStart: Double = plan.deposit, val top: Double = plan.deposit, val drop: Double = 0.0, val deals: List<Deal> = emptyList(), val closed: List<Closed> = emptyList(), val moves: List<Move> = emptyList(), /** Уже використані пробої. */ val seen: List<String> = emptyList()) {
    /** Робочий капітал: гроші плюс незакритий результат. */
    fun work(px: Map<String, Double>) = cash + deals.filter { it.step != Step.NEW }.sumOf { it.p.floating(px[it.p.coin] ?: it.p.entry) }
    fun total(px: Map<String, Double>) = work(px) + safe
    /** Сума позицій ШІ в один бік: межа перекосу стосується лише їх. */
    fun sum(px: Map<String, Double>, side: Side) = deals.filter { it.p.side == side && it.p.way == Way.AI }.sumOf { it.p.value(px[it.p.coin] ?: it.p.entry) }
    fun net(px: Map<String, Double>) = sum(px, Side.LONG) - sum(px, Side.SHORT)
}
sealed interface AccountEvent { data class Enter(val d: Deal, val lev: Int) : AccountEvent; data class Close(val d: Deal, val price: Double) : AccountEvent; data class Done(val x: Closed) : AccountEvent; data class Transfer(val m: Move) : AccountEvent }

/** Веде рахунок за правилами Ryzyk. На біржі додаток нічого не відкриває: каже, що робити, і рахує. */
class Rakhunok(private val file: File, private val zone: ZoneId = ZoneId.systemDefault()) {
    val state = MutableStateFlow(load()); val prices = MutableStateFlow<Map<String, Double>>(emptyMap()); val events = MutableSharedFlow<AccountEvent>(extraBufferCapacity = 64)
    @Volatile var terms: Map<String, Contract> = emptyMap()
    companion object { /** Скільки секунд чинний пробій: він повільний, запізнення до 4 годин на історії не шкодило. */ const val FRESH_BREAK = 4 * 3600L; /** Скільки секунд сигнал чинний, щоб ще увійти. */ const val FRESH = 1800L }
    private fun fee(c: String) = terms[c]?.fee ?: 0.0
    private fun touch(n: Int) = "$n " + if (n in 2..4) "дотики" else "дотиків"
    private fun hour(t: Long) = Instant.ofEpochSecond(t).atZone(zone).hour
    fun asleep(t: Long): Boolean { val (a, b) = state.value.plan.sleep ?: return false; val h = hour(t); return if (a <= b) h in a until b else h >= a || h < b }
    private fun put(a: Account) { state.value = a; val t = File(file.path + ".tmp"); t.writeText(write(a)); t.renameTo(file) }
    private fun close(a: Account, d: Deal, price: Double, now: Long, why: Exit): Account { val q = Ryzyk.settle(d.p, price, fee(d.p.coin)); val m = q - d.p.paid; val x = Closed(d.p.coin, d.p.side, d.p.at, now, d.p.entry, price, m, m / d.p.base, why, d.p.way); events.tryEmit(AccountEvent.Done(x)); return a.copy(cash = a.cash + q, deals = a.deals.filter { it.p !== d.p }, closed = (a.closed + x).takeLast(3000)) }

    /** Нова година. scores — оцінка ШІ для кожної монети, sigma — звичний рух за 4 години, funding — ставка, списана цієї години. */
    @Synchronized fun onHour(at: Long, now: Long, scores: Map<String, Double>, sigma: Map<String, Double>, funding: Map<String, Double>, limit: Double, breaks: List<Breakout> = emptyList(), entries: List<Entry> = emptyList(), view: View? = null) {
        var a = calendar(state.value, now); val px = prices.value; val rest = asleep(now)
        a = a.copy(deals = a.deals.map { d -> val f = funding[d.p.coin]; if (f == null || f == 0.0 || d.step == Step.NEW || d.p.at >= at) d else { val z = d.p.side.sign * f * d.p.value(px[d.p.coin] ?: d.p.entry); a = a.copy(cash = a.cash - z); d.copy(p = d.p.copy(paid = d.p.paid + z)) } })
        if (!rest) for (d in a.deals.filter { it.step == Step.OPEN }) { val e = Ryzyk.exit(d.p, scores[d.p.coin], at, limit) ?: continue; val p = px[d.p.coin] ?: continue
            if (a.plan.real) { val n = d.copy(step = Step.CLOSE, why = e, since = now); a = a.copy(deals = a.deals.map { if (it.p === d.p) n else it }); events.tryEmit(AccountEvent.Close(n, p)) } else a = close(a, d, p, now, e) }
        // Спільна межа на всі три джерела. Черга: прогноз ШІ, суддя, пробої — на історії найрівніша.
        val full = { a.plan.most > 0 && a.deals.size >= a.plan.most }
        // Суддя не відкриває угод ШІ сам, але заперечує проти найгірших із них.
        val part = { s: Side -> view?.part(s) ?: 1.0 }; val shut = { s: Side -> part(s) == 0.0 }; val agree = { c: String -> !shut(if (scores.getValue(c) > 0) Side.LONG else Side.SHORT) && (view == null || !a.plan.judge || (view.leans[c]?.of(if (scores.getValue(c) > 0) Side.LONG else Side.SHORT) ?: 9.0) >= view.consent) }
        if (!rest && now - at < FRESH) for (c in scores.keys.filter { c -> abs(scores.getValue(c)) >= limit && agree(c) && a.deals.none { it.p.coin == c } && px[c] != null && sigma[c] != null }.sortedByDescending { abs(scores.getValue(it)) }) { if (full() || a.deals.count { it.p.way == Way.AI } >= Ryzyk.SLOTS) break
            val side = if (scores.getValue(c) > 0) Side.LONG else Side.SHORT; val p = px.getValue(c); val v = a.work(px); val s = sigma.getValue(c); val want = Ryzyk.size(v, a.plan.risk, a.net(px), side, s, part(side)); if (want == 0.0) break
            val n = whole(c, want, p); if (n == 0.0) continue
            val x = Ryzyk.open(c, side, n, p, s, now, v, fee(c)); val d = Deal(x, if (a.plan.real) Step.NEW else Step.OPEN); a = a.copy(cash = if (a.plan.real) a.cash else a.cash - x.paid, deals = a.deals + d); events.tryEmit(AccountEvent.Enter(d, Ryzyk.leverage(x))) }
        if (!rest && a.plan.judge && now - at < FRESH) for (e in entries) { val l = a.deals.filter { it.p.way == Way.JUDGE }; if (full() || l.size >= Ryzyk.JUDGE_SLOTS) break; val p = px[e.coin] ?: continue
            if (shut(e.side) || a.deals.any { it.p.coin == e.coin } || l.count { it.p.side == e.side } >= Ryzyk.JUDGE_SAME || !Ryzyk.alive(e, p)) continue
            val v = a.work(px); val n = whole(e.coin, Ryzyk.size(e, v, a.plan.risk, p) * part(e.side), p); if (n == 0.0) continue; val x = Ryzyk.open(e, n, p, now, v, fee(e.coin)); val d = Deal(x, if (a.plan.real) Step.NEW else Step.OPEN, note = reason(e)); a = a.copy(cash = if (a.plan.real) a.cash else a.cash - x.paid, deals = a.deals + d); events.tryEmit(AccountEvent.Enter(d, Ryzyk.leverage(x))) }
        if (!rest && a.plan.breaks) for (b in breaks.filter { it.good && at - it.at in 0..Ryzyk.BREAK_LATE * 3600L }.sortedWith(compareBy<Breakout> { it.at }.thenByDescending { it.volume })) { val l = a.deals.filter { it.p.way == Way.BREAK }; val key = "${b.coin}:${b.at}"; val p = px[b.coin] ?: continue; if (full() || l.size >= Ryzyk.BREAK_SLOTS) break
            if (key in a.seen || "-$key" in a.seen) continue
            // Кволий пробій, що ледь відійшов від EMA50, на історії збитковий: відкидаємо, щойно побачили.
            if (view != null && b.side.sign * (view.ema[b.coin] ?: 9.0) < view.strength) { a = a.copy(seen = (a.seen + "-$key").takeLast(200)); continue }
            if (shut(b.side) || a.deals.any { it.p.coin == b.coin } || l.count { it.p.side == b.side } >= Ryzyk.BREAK_SAME || !Ryzyk.alive(b, p)) continue
            val v = a.work(px); val n = whole(b.coin, Ryzyk.size(b, v, a.plan.risk, p) * part(b.side), p); if (n == 0.0) continue; val x = Ryzyk.open(b, n, p, now, v, fee(b.coin))
            val d = Deal(x, if (a.plan.real) Step.NEW else Step.OPEN, note = (if (b.base > 0) "Проштовхування: база ${b.base / 6} днів, межа ${px(b.level)}" else "Рівень ${px(b.level)}, ${touch(b.touches)}") + ", обсяг ×${num(b.volume, 1)}"); a = a.copy(cash = if (a.plan.real) a.cash else a.cash - x.paid, deals = a.deals + d, seen = (a.seen + key).takeLast(200)); events.tryEmit(AccountEvent.Enter(d, Ryzyk.leverage(x))) }
        put(a)
    }
    /** Три головні причини входу людськими словами. */
    private fun reason(e: Entry): String { val y = e.why.filter { it.second > 0 }.take(3).joinToString(", ") { it.first }; val n = e.why.firstOrNull { it.second < 0 }?.first; return if (y.isEmpty()) "" else "За: $y" + (n?.let { ". Проти: $it" } ?: "") }
    /** Обсяг, кратний найменшому контракту MEXC. 0 — депозит замалий для цієї монети. */
    fun whole(c: String, want: Double, price: Double): Double { val u = (terms[c]?.unit ?: 0.0) * price; if (u <= 0) return want; val k = floor(want / u); return if (k >= 1) k * u else if (want >= .8 * u) u else 0.0 }
    /** Живі ціни кожні 20 секунд. candles дає 5-хвилинні свічки, щоб не пропустити стоп, коли додаток спав. */
    @Synchronized fun onPrices(px: Map<String, Double>, now: Long, candles: (String, Long) -> List<Candle>?) { prices.value = prices.value + px; var a = calendar(state.value, now); val before = a
        for (d in a.deals) { if (d.step == Step.NEW) { if (now - d.p.at > (if (d.p.way == Way.BREAK) FRESH_BREAK else FRESH)) a = a.copy(deals = a.deals.filter { it.p !== d.p }); continue }; val p = px[d.p.coin] ?: continue
            var why = Exit.STOP; val test = { o: Double, h: Double, l: Double -> Ryzyk.hit(d.p, o, h, l)?.also { why = Exit.STOP } ?: Ryzyk.taken(d.p, h, l)?.also { why = Exit.TAKE } }; var out = test(d.p.stop, p, p); var c = d
            if (out == null && now - d.checked >= 300) { val b = candles(d.p.coin, d.checked - d.checked % 300); if (b != null) { out = b.filter { it.t + 300 > maxOf(d.checked, d.p.at + 60) }.firstNotNullOfOrNull { test(it.o, it.h, it.l) }; c = d.copy(checked = now) } }
            a = if (out != null) close(a, d, out, now, why) else a.copy(deals = a.deals.map { if (it.p === d.p) c else it }) }
        val t = a.total(prices.value); val top = maxOf(a.top, t); a = a.copy(top = top, drop = maxOf(a.drop, 1 - t / top)); if (a != before || a != state.value) put(a) }
    /** Кінець місяця: частина прибутку в сейф. Раз на рік частина сейфа може повернутися в роботу. */
    private fun calendar(a0: Account, now: Long): Account { val z = Instant.ofEpochSecond(now).atZone(zone); val m = z.year * 12 + z.monthValue; if (a0.month == m) return a0; if (a0.month == 0) return a0.copy(month = m, monthStart = a0.work(prices.value)); var a = a0; val v = a.work(prices.value); val moves = ArrayList<Move>()
        val t = minOf(a.plan.vault.monthly(v, a.monthStart, a.peak), a.cash.coerceAtLeast(0.0)); if (t >= .01) { a = a.copy(cash = a.cash - t, safe = a.safe + t); moves += Move(now, t, !a.plan.real) }
        if ((m - 1) / 12 != (a0.month - 1) / 12) { val b = a.plan.vault.yearly(a.safe); if (b >= .01) { a = a.copy(cash = a.cash + b, safe = a.safe - b); moves += Move(now, -b, !a.plan.real) } }
        val w = a.work(prices.value); moves.forEach { events.tryEmit(AccountEvent.Transfer(it)) }; return a.copy(month = m, monthStart = w, peak = maxOf(a.peak, w), moves = (a.moves + moves).takeLast(200)) }

    // ---------- кнопки
    /** «Я увійшов»: рахуємо від поточної ціни. Для прогнозу ШІ стоп лишається на тій самій відстані, для решти стоп і тейк стоять там, де були. */
    @Synchronized fun entered(coin: String, now: Long) { val a = state.value; val d = a.deals.firstOrNull { it.p.coin == coin && it.step == Step.NEW } ?: return; val p = prices.value[coin] ?: d.p.entry; val k = d.p.stop / d.p.entry; val y = d.p.copy(entry = p, at = now, paid = d.p.value(p) * (Ryzyk.SLIP + fee(coin))); val x = if (d.p.way != Way.AI) y.copy(risk = abs(p - d.p.stop) * d.p.qty) else y.copy(stop = p * k); put(a.copy(cash = a.cash - x.paid, deals = a.deals.map { if (it.p === d.p) Deal(x, Step.OPEN, note = d.note) else it })) }
    @Synchronized fun skip(coin: String) { val a = state.value; put(a.copy(deals = a.deals.filterNot { it.p.coin == coin && it.step == Step.NEW })) }
    @Synchronized fun shut(coin: String, now: Long) { val a = state.value; val d = a.deals.firstOrNull { it.p.coin == coin && it.step != Step.NEW } ?: return; put(close(a, d, prices.value[coin] ?: return, now, d.why ?: Exit.USER)) }
    @Synchronized fun moved() { val a = state.value; put(a.copy(moves = a.moves.map { it.copy(done = true) })) }
    @Synchronized fun plan(p: Plan) { put(state.value.copy(plan = p)) }
    /** Почати наново з цим депозитом. */
    @Synchronized fun restart(p: Plan) { put(Account(p)) }
    /** Виправити робочий баланс, якщо на біржі інша сума. */
    @Synchronized fun correct(work: Double) { val a = state.value; val k = work - a.work(prices.value); put(a.copy(cash = a.cash + k, peak = (a.peak + k).coerceAtLeast(0.0), monthStart = (a.monthStart + k).coerceAtLeast(0.0), top = (a.top + k).coerceAtLeast(work))) }

    // ---------- файл
    private fun write(a: Account): String { val p = a.plan; val deals = JSONArray(); a.deals.forEach { d -> val x = d.p; deals.put(JSONObject().put("c", x.coin).put("s", x.side.name).put("q", x.qty).put("e", x.entry).put("st", x.stop).put("t", x.at).put("r", x.risk).put("p", x.paid).put("b", x.base).put("z", d.step.name).put("w", d.why?.name ?: "").put("k", d.checked).put("n", d.since).put("y", x.way.name).put("tk", x.take).put("nt", d.note)) }
        val done = JSONArray(); a.closed.forEach { x -> done.put(JSONArray().put(x.coin).put(x.side.name).put(x.at).put(x.end).put(x.entry).put(x.exit).put(x.money).put(x.share).put(x.why.name).put(x.way.name)) }; val mv = JSONArray(); a.moves.forEach { mv.put(JSONArray().put(it.at).put(it.to).put(it.done)) }
        return JSONObject().put("dep", p.deposit).put("risk", p.risk).put("real", p.real).put("sa", p.sleep?.first ?: -1).put("sb", p.sleep?.second ?: -1).put("vs", p.vault.share).put("vp", p.vault.fromPeak).put("vb", p.vault.back).put("cash", a.cash).put("safe", a.safe).put("peak", a.peak).put("m", a.month).put("ms", a.monthStart).put("top", a.top).put("drop", a.drop).put("deals", deals).put("closed", done).put("moves", mv).put("br", p.breaks).put("jd", p.judge).put("mx", p.most).put("seen", JSONArray(a.seen)).toString() }
    private fun load(): Account = runCatching { val o = JSONObject(file.readText()); val sa = o.getInt("sa"); val plan = Plan(o.getDouble("dep"), o.getDouble("risk"), o.getBoolean("real"), if (sa < 0) null else sa to o.getInt("sb"), Vault(o.getDouble("vs"), o.getBoolean("vp"), o.getDouble("vb")), o.optBoolean("br", true), o.optBoolean("jd", true), o.optInt("mx", 2)); val d = o.getJSONArray("deals"); val c = o.getJSONArray("closed"); val m = o.getJSONArray("moves")
        Account(plan, o.getDouble("cash"), o.getDouble("safe"), o.getDouble("peak"), o.getInt("m"), o.getDouble("ms"), o.getDouble("top"), o.getDouble("drop"), List(d.length()) { i -> val x = d.getJSONObject(i); Deal(Position(x.getString("c"), Side.valueOf(x.getString("s")), x.getDouble("q"), x.getDouble("e"), x.getDouble("st"), x.getLong("t"), x.getDouble("r"), x.getDouble("p"), x.getDouble("b"), Way.valueOf(x.optString("y", "AI")), x.optDouble("tk", 0.0)), Step.valueOf(x.getString("z")), x.getString("w").takeIf { it.isNotEmpty() }?.let { Exit.valueOf(it) }, x.getLong("k"), x.getLong("n"), x.optString("nt", "")) },
            List(c.length()) { i -> val x = c.getJSONArray(i); Closed(x.getString(0), Side.valueOf(x.getString(1)), x.getLong(2), x.getLong(3), x.getDouble(4), x.getDouble(5), x.getDouble(6), x.getDouble(7), Exit.valueOf(x.getString(8)), Way.valueOf(x.optString(9, "AI"))) }, List(m.length()) { i -> val x = m.getJSONArray(i); Move(x.getLong(0), x.getDouble(1), x.getBoolean(2)) }, o.optJSONArray("seen")?.let { q -> List(q.length()) { q.getString(it) } }.orEmpty()) }.getOrDefault(Account())
}
