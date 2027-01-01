package ua.radar.skalp

import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.TextButton
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import ua.radar.core.Ryzyk
import ua.radar.core.Side
import ua.radar.core.Vault
import ua.radar.core.Way
import kotlin.math.abs

private const val HOW = "Перевірка на 2023–2026, ШІ щороку вчився лише на минулому. Руками: сон 1–9, запізнення 15 хвилин, комісії, спред і фандинг враховано, весь прибуток у роботі. "
private const val LESS = " Правила обрано на цих самих роках, а монети взято з нинішнього топа, тож наживо чекайте помітно менше. Минуле не гарантує майбутнього."
/** Історія за певної межі угод: угод на місяць, частка в плюс, далі для кожного ризику з RISKS — прибуток 2025, 2026 і найгірша просадка за 2023–2026, %. */
internal class Past(val deals: Int, val plus: Int, val rows: List<Triple<Int, Int, Int>>)
internal val RISKS = listOf(.005, .01, .015, .02, .03, .04, .05)
/** Номер у списку — межа угод водночас, 0 — без межі. Рахує navchannia/suddia/z7.py. */
internal val PAST = listOf(
    Past(62, 54, listOf(Triple(30, 72, 8), Triple(67, 189, 15), Triple(110, 376, 22), Triple(162, 656, 29), Triple(283, 1618, 41), Triple(427, 2506, 52), Triple(585, 4739, 61))),
    Past(7, 53, listOf(Triple(4, 6, 4), Triple(9, 13, 7), Triple(13, 19, 11), Triple(18, 26, 14), Triple(27, 41, 20), Triple(36, 57, 26), Triple(45, 74, 32))),
    Past(14, 52, listOf(Triple(14, 11, 4), Triple(28, 24, 7), Triple(45, 37, 11), Triple(63, 51, 14), Triple(103, 82, 20), Triple(150, 116, 26), Triple(205, 157, 32))),
    Past(20, 51, listOf(Triple(17, 22, 5), Triple(35, 48, 10), Triple(55, 79, 15), Triple(78, 114, 19), Triple(129, 198, 28), Triple(188, 301, 35), Triple(265, 429, 41))),
    Past(26, 50, listOf(Triple(21, 32, 5), Triple(45, 73, 11), Triple(73, 123, 16), Triple(105, 186, 20), Triple(180, 357, 29), Triple(271, 595, 37), Triple(380, 962, 45))))
private fun pc(r: Double) = num(r * 100, if (abs(r * 1000 % 10) < 1e-6) 0 else 1) + "%"
/** Що показала історія саме за ваших налаштувань. */
internal fun evidence(most: Int, risk: Double): String { val p = PAST[most.coerceIn(0, 4)]; val i = RISKS.indices.minByOrNull { abs(RISKS[it] - risk) }!!; val (a, b, d) = p.rows[i]; val lim = when (most) { 0 -> "Без межі угод"; 1 -> "Одна угода"; else -> "Не більше $most угод водночас" }; return HOW + "$lim, ризик ${pc(RISKS[i])}: 2025 +$a%, 2026 +$b%, найгірша просадка $d%. Близько ${p.deals} угод на місяць, ${p.plus}% у плюс." + LESS }
/** Найгірша просадка на історії для кожного ризику. */
internal fun falls(most: Int) = RISKS.indices.joinToString(", ") { "${pc(RISKS[it])} → ${PAST[most.coerceIn(0, 4)].rows[it].third}%" }
private fun usd(x: Double) = num(x, 2) + " USDT"
private fun tint(x: Double) = if (abs(x) < .005) Pal.muted else if (x > 0) Pal.up else Pal.down

@Composable
internal fun BookScreen(mind: Mind) { val book = mind.book; val a by book.state.collectAsState(); val px by book.prices.collectAsState(); val terms by mind.fees.collectAsState(); val v by mind.verdicts.collectAsState(); val now = System.currentTimeMillis() / 1000; val work = a.work(px); val cap = Ryzyk.NET * a.plan.risk * work
    val st by mind.state.collectAsState(); val bad by mind.trouble.collectAsState(); if (st.isNotEmpty()) Card { T(if (bad.isEmpty()) "Завантажую ринок" else "Немає свіжих даних", 16.sp, if (bad.isEmpty()) Pal.ink else Pal.accent, FontWeight.SemiBold); T(st, 13.sp, Pal.muted) }
    a.moves.filter { !it.done }.takeIf { it.isNotEmpty() }?.let { m -> val s = m.sumOf { it.to }; Card { T("Переказ", 13.sp, Pal.accent, FontWeight.SemiBold); T(if (s > 0) "Переведіть ${usd(s)} у сейф" else "Поверніть ${usd(-s)} із сейфа в роботу", 20.sp, w = FontWeight.Bold); Spacer(Modifier.height(10.dp)); Btn("Зробив", Modifier.fillMaxWidth()) { book.moved() } } }
    Card { T(if (a.plan.real) "Рахунок" else "Рахунок, на папері", 13.sp, Pal.muted); T(usd(work + a.safe), 30.sp, w = FontWeight.Bold); Spacer(Modifier.height(8.dp)); val g = work - a.monthStart
        Row { Fact("У роботі", num(work, 2), Modifier.weight(1f)); Fact("Сейф", num(a.safe, 2), Modifier.weight(1f)); Fact("Цей місяць", signed(g), Modifier.weight(1f), tint(g)) }; Spacer(Modifier.height(10.dp)); val t = a.plan.vault.monthly(work, a.monthStart, a.peak)
        T(if (t >= .01) "Якби місяць закінчився зараз, у сейф пішло б ${usd(t)}." else if (a.plan.vault.fromPeak && work < a.peak) "До нового максимуму ${usd(a.peak - work)}, доти сейф не чіпає роботу." else "Сейф поповниться наприкінці прибуткового місяця.", 13.sp, Pal.muted); if (a.drop > .005) T("Найбільша просадка ${share(a.drop)}", 13.sp, Pal.muted) }
    val mk by mind.market.collectAsState(); mk?.regime?.let { r -> if (r == ua.radar.core.Zony.Regime.MIXED) Card { T("Ринок невизначений: нових угод не відкриваю", 16.sp, Pal.accent, FontWeight.SemiBold); T("BTC нижче 200-денної середньої, але недалеко від максимуму. На історії всі три джерела тут були збиткові. Відкриті угоди веду далі.", 13.sp, Pal.muted) } else if (r == ua.radar.core.Zony.Regime.DEEP) Card { T("Глибокий ведмежий ринок: SHORT не відкриваю", 16.sp, Pal.accent, FontWeight.SemiBold); T("BTC більш ніж удвічі нижче річного максимуму. SHORT тут на історії були збиткові, LONG беру.", 13.sp, Pal.muted) } }; val costs by mind.costs.collectAsState(); a.deals.sortedBy { when (it.step) { Step.CLOSE -> 0; Step.NEW -> 1; Step.OPEN -> 2 } }.forEach { d -> DealCard(book, d, px[d.p.coin] ?: d.p.entry, terms[d.p.coin] ?: 0.0, costs[d.p.coin], now) }
    if (a.plan.most > 0 && a.deals.size >= a.plan.most) T("Угод ${a.deals.size} з ${a.plan.most}: нові входи пропускаю, доки не звільниться місце.", 13.sp, Pal.accent)
    if (a.deals.any { it.step == Step.OPEN && it.p.way != Way.AI }) T("Стопи й тейки суддівських угод і пробоїв стоять на біржі. Не переносьте стоп у беззбиток.", 12.sp, Pal.muted)
    if (a.deals.isEmpty() && st.isEmpty()) Card { T(if (book.asleep(now)) "Ніч: нових угод немає" else "Чекаю сильного сигналу", 20.sp, w = FontWeight.Bold); T(if (book.asleep(now)) "Стопи на біржі працюють і вночі. Нові відповіді — з ${a.plan.sleep?.second}:00." else "${if (a.plan.most in 1..2) "Близько 14 угод на місяць." else "У середньому 2 угоди на день."} Щогодини перевіряю ${MIND_COINS.size} монет: прогноз ШІ, пробої та входи, які пропустив суддя.", 14.sp, Pal.muted) }
    if (a.deals.any { it.p.way == Way.AI }) { val lo = a.sum(px, Side.LONG); val sh = a.sum(px, Side.SHORT); Card { T("Баланс LONG і SHORT, прогнози ШІ", 13.sp, Pal.muted); Spacer(Modifier.height(6.dp)); Row { Fact("LONG", num(lo, 2), Modifier.weight(1f), Pal.up); Fact("SHORT", num(sh, 2), Modifier.weight(1f), Pal.down); Fact("Перекіс / межа", "${num(abs(lo - sh))} / ${num(cap)}", Modifier.weight(1.2f)) }; Spacer(Modifier.height(8.dp)); Bar((abs(lo - sh) / cap.coerceAtLeast(1e-9)).toFloat(), Pal.accent); T("Монети ходять разом, тому перекіс в один бік обмежено.", 12.sp, Pal.muted, m = Modifier.padding(top = 6.dp)) } }
    Breaks(mind, a, px, now)
    small(book, v.values, work, a.plan.risk).takeIf { it.isNotEmpty() }?.let { Card { T("Депозит замалий для: ${it.joinToString(", ")}", 14.sp, Pal.accent); T("Найменший контракт MEXC більший за потрібну позицію, тож ці монети пропускаю.", 12.sp, Pal.muted) } }
    History(a); Card { T("Чого чекати", 13.sp, Pal.muted); Spacer(Modifier.height(6.dp)); T(evidence(a.plan.most, a.plan.risk), 13.sp) } }
/** Свіжі пробої: які взято, а які ні й чому. */
@Composable private fun Breaks(mind: Mind, a: Account, px: Map<String, Double>, now: Long) { val l by mind.breaks.collectAsState(); if (!a.plan.breaks) return
    Card { T("Пробої та проштовхування за добу", 13.sp, Pal.muted); if (l.isEmpty()) T("Немає. Перевіряю кожні 4 години.", 14.sp, m = Modifier.padding(top = 6.dp)); l.sortedByDescending { it.good }.distinctBy { it.coin to it.at }.sortedByDescending { it.at }.take(8).forEach { b -> val price = px[b.coin] ?: b.price; val note = when { "${b.coin}:${b.at}" in a.seen -> "взято"; "-${b.coin}:${b.at}" in a.seen -> "кволий"; b.base == 0 && b.touches < 2 -> "один дотик"; b.volume < 2 -> "малий обсяг"; b.side.sign * (price - b.level) <= 0 -> "повернулась"; now - b.at > (Ryzyk.BREAK_LATE + 1) * 3600 -> "запізно"; else -> "немає місця" }
        Row(Modifier.fillMaxWidth().padding(vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) { Column(Modifier.weight(1f)) { T("${b.side.arrow} ${b.coin}", 14.sp, Pal.of(b.side), FontWeight.Medium); T("${dateAt(b.at).dropLast(3)} · ${if (b.base > 0) "база ${b.base / 6} дн" else "рівень"} ${px(b.level)} · обсяг ×${num(b.volume, 1)}", 12.sp, Pal.muted) }; T(note, 13.sp, if (note == "взято") Pal.accent else Pal.muted) } } } }
/** Монети, для яких навіть повна позиція менша за один контракт. */
private fun small(book: Rakhunok, v: Collection<Verdict>, work: Double, risk: Double) = v.filter { x -> val w = Ryzyk.size(work, risk, 0.0, Side.LONG, x.a.sigma); w > 0 && book.whole(x.coin, w, x.price) == 0.0 }.map { it.coin }

@Composable private fun DealCard(book: Rakhunok, d: Deal, price: Double, fee: Double, cost: Double?, now: Long) { val ctx = LocalContext.current; val p = d.p; val alarm = d.step == Step.CLOSE; val fresh = d.step == Step.NEW; val sub = if (alarm) Pal.ink else Pal.muted; val r = p.floating(price) - p.paid; val lev = Ryzyk.leverage(p); val n = p.value(p.entry)
    Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(if (alarm) androidx.compose.ui.graphics.Color(0xFFB4323E) else Pal.card).padding(16.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) { Column(Modifier.weight(1f)) { T("${p.side.arrow} ${p.side.ua} ${p.coin}", 18.sp, if (alarm) Pal.ink else Pal.of(p.side), FontWeight.SemiBold); T(p.way.ua, 12.sp, sub) }; T(if (fresh) "ВХОДЬ" else if (alarm) "ЗАКРИВАЙ" else "ТРИМАЙ", 18.sp, w = FontWeight.Black) }
        if (fresh) T("Позиція ${usd(n)}: плече ×$lev, маржа ${usd(n / lev)}. Одразу поставте стоп${if (p.take > 0) " і тейк" else ""}.", 14.sp) else { Row(verticalAlignment = Alignment.Bottom) { T("${signed(r)} USDT", 28.sp, if (alarm) Pal.ink else tint(r), FontWeight.Bold, Modifier.weight(1f)); T("${signed(r / p.risk)}R", 16.sp, sub, FontWeight.Medium) }; if (alarm) T("${d.why?.ua}. Закрийте за ринком.", 14.sp) }
        if (fresh && cost != null && cost > WIDE) T("Спред широкий: вхід і вихід коштує ${share(cost, 2)}. Зачекайте кілька хвилин або пропустіть.", 13.sp, Pal.accent, m = Modifier.padding(top = 6.dp))
        Spacer(Modifier.height(12.dp)); Row { Fact("Вхід", px(p.entry), Modifier.weight(1f), kc = sub); Fact("Зараз", px(price), Modifier.weight(1f), kc = sub); Fact("Стоп", px(p.stop), Modifier.weight(1f), kc = sub) }
        Spacer(Modifier.height(8.dp)); Row { Fact("Обсяг", num(p.value(price), 2), Modifier.weight(1f), kc = sub); Fact("Втрата на стопі", num(p.risk, 2), Modifier.weight(1f), kc = sub); Fact(if (fresh) "Плече" else "Тривалість", if (fresh) "×$lev" else "${p.hours(now)} год", Modifier.weight(1f), kc = sub) }
        if (p.take > 0) { Spacer(Modifier.height(8.dp)); Row { Fact("Тейк", px(p.take), Modifier.weight(1f), kc = sub); Fact("Плюс на тейку", num(abs(p.take - p.entry) * p.qty, 2), Modifier.weight(1f), kc = sub); Fact("Найдовше ще", "${(Ryzyk.BREAK_HOLD - p.hours(now)).coerceAtLeast(0) / 24} дн", Modifier.weight(1f), kc = sub) }; if (d.note.isNotEmpty()) T(d.note, 13.sp, sub, m = Modifier.padding(top = 8.dp)) }
        if (fee > 0) T("MEXC може взяти комісію ${num(2 * fee * 100, 2)}% обсягу.", 12.sp, sub, m = Modifier.padding(top = 8.dp)); if (fresh) T(if (p.way != Way.AI) "Стоп і тейк поставте на біржі й не чіпайте: перенесення стопа в беззбиток на історії забирало прибуток." else "Тейка немає навмисно: скажу закрити, коли ШІ передумає.", 12.sp, sub, m = Modifier.padding(top = 8.dp))
        Spacer(Modifier.height(12.dp)); Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) { if (fresh) { Btn("Я увійшов", Modifier.weight(1f)) { book.entered(p.coin, System.currentTimeMillis() / 1000) }; Btn("Пропустити", Modifier.weight(1f), main = false) { book.skip(p.coin) } } else { Btn(if (alarm) "Я закрив" else "Закрити зараз", Modifier.weight(1f), main = alarm) { book.shut(p.coin, System.currentTimeMillis() / 1000) }; Btn("MEXC", Modifier.weight(1f), main = false) { ctx.openMexc(p.coin) } } } } }

@Composable private fun History(a: Account) { val c = a.closed; if (c.isEmpty()) return; var all by remember { mutableStateOf(false) }; val w = c.filter { it.money > 0 }; val l = c.filter { it.money <= 0 }
    Card { T("Закриті угоди", 13.sp, Pal.muted); Spacer(Modifier.height(8.dp)); val s = c.sumOf { it.money }; Row { Fact("Угод", "${c.size}", Modifier.weight(1f)); Fact("У плюс", share(w.size.toDouble() / c.size), Modifier.weight(1f)); Fact("Разом", signed(s), Modifier.weight(1f), tint(s)) }
        if (w.isNotEmpty() && l.isNotEmpty()) { Spacer(Modifier.height(8.dp)); Row { Fact("Середній плюс", signed(w.map { it.money }.average()), Modifier.weight(1f)); Fact("Середній мінус", signed(l.map { it.money }.average()), Modifier.weight(1f)); Fact("RR", num(w.map { it.share }.average() / -l.map { it.share }.average(), 2), Modifier.weight(1f)) } }
        if (c.map { it.way }.distinct().size > 1) { Spacer(Modifier.height(8.dp)); Row { listOf(Way.JUDGE to "Суддя", Way.BREAK to "Пробої", Way.AI to "Прогноз").forEach { (w, n) -> val z = c.filter { it.way == w }; val m = z.sumOf { it.money }; Fact("$n, ${z.size}", if (z.isEmpty()) "—" else signed(m), Modifier.weight(1f), tint(m)) } } }
        c.asReversed().take(if (all) 200 else 6).forEach { x -> Row(Modifier.fillMaxWidth().padding(vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) { Column(Modifier.weight(1f)) { T("${x.side.arrow} ${x.coin}", 14.sp, Pal.of(x.side), FontWeight.Medium); T("${dateAt(x.end).dropLast(3)} · ${(x.end - x.at) / 3600} год · ${x.way.ua} · ${x.why.ua}", 12.sp, Pal.muted) }; T(signed(x.money), 15.sp, tint(x.money), FontWeight.SemiBold) } }
        if (c.size > 6) TextButton({ all = !all }) { T(if (all) "Згорнути" else "Показати більше", 14.sp, Pal.accent) } }
    val m = a.moves; if (m.isNotEmpty()) Card { T("Перекази", 13.sp, Pal.muted); m.asReversed().take(12).forEach { x -> Row(Modifier.fillMaxWidth().padding(vertical = 5.dp)) { T(dateAt(x.at).take(5), 14.sp, Pal.muted, m = Modifier.weight(1f)); T(if (x.to > 0) "у сейф ${num(x.to, 2)}" else "у роботу ${num(-x.to, 2)}", 14.sp) } } } }

@Composable private fun Pick(l: List<Pair<String, Boolean>>, click: (Int) -> Unit) = Row(Modifier.horizontalScroll(rememberScrollState()).padding(top = 8.dp), Arrangement.spacedBy(6.dp)) { l.forEachIndexed { i, (s, on) -> OptChip(s, on) { click(i) } } }
@Composable internal fun PlanScreen(mind: Mind) { val book = mind.book; val a by book.state.collectAsState(); val pr by book.prices.collectAsState(); val work = a.work(pr); val p = a.plan; var sum by remember { mutableStateOf("") }; var ask by remember { mutableStateOf(0) }; var turn by remember { mutableStateOf(false) }; val x = sum.replace(',', '.').toDoubleOrNull()?.takeIf { it in 1.0..1e7 }
    Card { T("Правила рахунку", 13.sp, Pal.muted); Spacer(Modifier.height(8.dp)); T("Режим", 15.sp); Pick(listOf("На папері" to !p.real, "Справжні гроші" to p.real)) { if ((it == 1) != p.real) { if (turn) { book.restart(p.copy(real = it == 1)); turn = false } else turn = true } else turn = false }; T(if (turn) "Натисніть ще раз. Почнеться чистий рахунок на ${usd(p.deposit)}, угоди й сейф цього режиму зітруться." else if (p.real) "Натискайте «Я увійшов» і «Я закрив», щоб рахунок збігався з біржею." else "Додаток сам веде угоди. Почніть звідси.", 12.sp, if (turn) Pal.accent else Pal.muted, m = Modifier.padding(top = 6.dp))
        Spacer(Modifier.height(14.dp)); T("Ризик на угоду", 15.sp); val rs = RISKS; Pick(rs.map { num(it * 100, if (it * 100 % 1 == 0.0) 0 else 1) + "%" to (abs(p.risk - it) < 1e-6) }) { book.plan(p.copy(risk = rs[it])) }
        T("Це ризик прогнозу ШІ; пробій і вхід судді беруть половину. Найгірша просадка на історії: ${falls(p.most)}.", 12.sp, Pal.muted, m = Modifier.padding(top = 6.dp))
        Spacer(Modifier.height(14.dp)); T("Угод водночас, не більше", 15.sp); val mx = listOf(1, 2, 3, 4, 0); Pick(mx.map { (if (it == 0) "Без межі" else "$it") to (p.most == it) }) { book.plan(p.copy(most = mx[it])) }; T("Менше угод — менша просадка, але й менший прибуток. Уже відкриті угоди межа не закриває.", 12.sp, Pal.muted, m = Modifier.padding(top = 6.dp))
        Spacer(Modifier.height(14.dp)); T("Пробої та проштовхування", 15.sp); Pick(listOf("Брати" to p.breaks, "Не брати" to !p.breaks)) { book.plan(p.copy(breaks = it == 0)) }; T("Пробій: рівень із 2+ дотиками, 4-годинна свічка закрилася за ним, обсяг подвійний. Проштовхування: вихід із боковика на 8–30 днів із подвійним обсягом, ціна тримається за межею.", 12.sp, Pal.muted, m = Modifier.padding(top = 6.dp))
        Spacer(Modifier.height(14.dp)); T("Суддя входу", 15.sp); Pick(listOf("Брати" to p.judge, "Не брати" to !p.judge)) { book.plan(p.copy(judge = it == 0)) }; T("Щогодини оцінює кожну монету в обидва боки з п'ятьма стопами й пропускає лише найкращі входи. Також відкидає найгірші прогнози ШІ.", 12.sp, Pal.muted, m = Modifier.padding(top = 6.dp))
        Spacer(Modifier.height(14.dp)); T("Не турбувати", 15.sp); val sl = listOf(null, 23 to 7, 0 to 8, 1 to 9, 2 to 10); Pick(sl.map { (it?.let { (f, t) -> "$f–$t" } ?: "Цілодобово") to (p.sleep == it) }) { book.plan(p.copy(sleep = sl[it])) }; T("У ці години немає нових угод і команд, працює лише стоп. На історії сон 1–9 або 2–10 був кращий за 23–7: сигнали пізно ввечері цінні.", 12.sp, Pal.muted, m = Modifier.padding(top = 6.dp)) }
    Card { val v = p.vault; val set = { q: Vault -> book.plan(p.copy(vault = q)) }; T("Сейф і реінвест", 13.sp, Pal.muted); Spacer(Modifier.height(8.dp)); T("Прибуток місяця: у роботу / у сейф", 15.sp); val sh = listOf(.2, .4, .5, .6, .8, 1.0); Pick(sh.map { "${num(it * 100)}/${num(100 - it * 100)}" to (abs(v.share - it) < 1e-6) }) { set(v.copy(share = sh[it])) }
        Spacer(Modifier.height(14.dp)); T("Коли поповнювати сейф", 15.sp); Pick(listOf("З нового максимуму" to v.fromPeak, "З кожного плюсового місяця" to !v.fromPeak)) { set(v.copy(fromPeak = it == 0)) }; T("З максимуму краще: спершу рахунок відіграє мінус, потім ділиться прибутком. На моделі це +10% до підсумку за три роки.", 12.sp, Pal.muted, m = Modifier.padding(top = 6.dp))
        Spacer(Modifier.height(14.dp)); T("Раз на рік із сейфа в роботу", 15.sp); val bk = listOf(0.0, .3, .5, .7); Pick(bk.map { (if (it == 0.0) "Не чіпати" else num(it * 100) + "%") to (abs(v.back - it) < 1e-6) }) { set(v.copy(back = bk[it])) } }
    Card { T("Сума, USDT", 13.sp, Pal.muted); Spacer(Modifier.height(8.dp)); OutlinedTextField(sum, { s -> sum = s.filter { it.isDigit() || it == ',' || it == '.' }.take(10); ask = 0 }, Modifier.fillMaxWidth(), textStyle = TextStyle(color = Pal.ink, fontSize = 18.sp), placeholder = { T(num(work, 2), 18.sp, Pal.muted) }, singleLine = true, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal), colors = OutlinedTextFieldDefaults.colors(focusedBorderColor = Pal.accent, unfocusedBorderColor = Pal.line, cursorColor = Pal.accent))
        Spacer(Modifier.height(10.dp)); Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) { Btn("Виправити баланс", Modifier.weight(1f), main = false) { if (x != null) { book.correct(x); sum = "" } }; Btn(if (ask == 1) "Точно стерти?" else "Почати наново", Modifier.weight(1f), main = false) { if (x != null) { if (ask == 1) { book.restart(p.copy(deposit = x)); sum = ""; ask = 0 } else ask = 1 } } }
        T("«Почати наново» ставить цю суму як депозит і стирає угоди та сейф. Зручно від 300 USDT: за меншої суми частина монет дорожча за потрібну позицію.", 12.sp, Pal.muted, m = Modifier.padding(top = 8.dp)) } }
