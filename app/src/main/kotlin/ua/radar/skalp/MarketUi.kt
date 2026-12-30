package ua.radar.skalp

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.TextButton
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import ua.radar.core.Side
import ua.radar.core.Zony
import kotlin.math.abs

private val WORD = listOf("Не знаю", "Ледь схиляюсь", "Схиляюсь", "Сильний сигнал", "Дуже сильний сигнал")
@Composable internal fun Why(title: String, l: List<Pair<String, Double>>) { val top = l.maxOfOrNull { abs(it.second) }?.coerceAtLeast(1e-9) ?: return; T(title, 13.sp, Pal.muted); Spacer(Modifier.height(4.dp))
    l.take(6).forEach { (n, x) -> Row(Modifier.fillMaxWidth().padding(vertical = 5.dp), verticalAlignment = Alignment.CenterVertically) { T(n, 14.sp, m = Modifier.weight(1.3f)); Box(Modifier.weight(1f).height(8.dp)) { Box(Modifier.fillMaxWidth((abs(x) / top).toFloat().coerceIn(.02f, 1f)).fillMaxHeight().clip(RoundedCornerShape(4.dp)).background(if (x >= 0) Pal.accent else Pal.line)) }; T(if (x >= 0) "за" else "проти", 13.sp, if (x >= 0) Pal.accent else Pal.muted, m = Modifier.width(52.dp).padding(start = 8.dp)) } } }

@Composable
internal fun ColumnScope.MarketScreen(mind: Mind) { val all by mind.verdicts.collectAsState(); val ex by mind.exams.collectAsState(); val st by mind.state.collectAsState(); val mk by mind.market.collectAsState(); val js by mind.judge.collectAsState(); var coin by rememberSaveable { mutableStateOf("") }
    if (all.isEmpty() || js == null) { Card { T("Вивчаю ринок", 24.sp, w = FontWeight.Bold); T(st.ifEmpty { "Перша відповідь за кілька секунд…" }, 14.sp, Pal.muted) }; return }
    val j = js!!; val limit = mind.suddia?.limit ?: 1.0; val best = { c: String -> j.leans[c]?.let { maxOf(it.long, it.short) } ?: -9.0 }; val order = all.values.sortedByDescending { best(it.coin) }; val v = all[coin] ?: order.first(); val now = System.currentTimeMillis() / 1000
    mk?.let { m -> Card { T("Стан ринку", 13.sp, Pal.muted); T(m.regime.ua, 20.sp, w = FontWeight.Bold); Spacer(Modifier.height(8.dp)); Row { Fact("BTC від піка року", "−" + share(m.fall), Modifier.weight(1f)); Fact("Сесія", Zony.session(now), Modifier.weight(1.3f)) }
        if (m.regime.hit < .53) { Spacer(Modifier.height(8.dp)); T("За такого ринку прогноз ШІ на іспиті майже не вгадував (${share(m.regime.hit)}).", 13.sp, Pal.accent) } } }
    Card { val e = j.entries.firstOrNull { it.coin == v.coin }; val l = j.leans[v.coin]; val s = if (l == null || l.long >= l.short) Side.LONG else Side.SHORT
        Row(verticalAlignment = Alignment.CenterVertically) { T(v.coin, 24.sp, w = FontWeight.Bold, m = Modifier.weight(1f)); T("станом на ${timeAt(v.at)}", 12.sp, Pal.muted) }
        T("Суддя входу", 13.sp, Pal.muted, m = Modifier.padding(top = 8.dp)); T(if (e != null) "Пропускає ${e.side.arrow} ${e.side.ua}" else if (l == null) "Замало історії" else "Входу немає", 20.sp, if (e != null) Pal.of(e.side) else Pal.ink, FontWeight.Bold)
        if (l != null) { Spacer(Modifier.height(8.dp)); Row { Fact("LONG", signed(l.long) + "R", Modifier.weight(1f), if (l.long >= limit) Pal.up else Pal.ink); Fact("SHORT", signed(l.short) + "R", Modifier.weight(1f), if (l.short >= limit) Pal.down else Pal.ink); Fact("Потрібно", signed(limit) + "R", Modifier.weight(1f)) }; Spacer(Modifier.height(8.dp)); Bar((l.of(s) / limit).toFloat().coerceAtLeast(0f), if (e != null) Pal.of(s) else Pal.muted) }
        if (e != null) { Spacer(Modifier.height(12.dp)); Why("Чому", e.why) }
        Spacer(Modifier.height(14.dp)); T("Прогноз ШІ на 4 години", 13.sp, Pal.muted); T((if (v.a.side == Side.LONG) "▲ Вгору" else "▼ Вниз") + ", " + WORD[v.a.power].lowercase(), 16.sp, if (v.a.power == 0) Pal.muted else Pal.of(v.a.side), FontWeight.SemiBold); T("Справджується приблизно ${share(v.a.chance)} таких відповідей. Звичайний рух ±${num(v.a.sigma * 100, 1)}%.", 13.sp, Pal.muted)
        if (v.a.power > 0) { Spacer(Modifier.height(12.dp)); Why("Що вплинуло на прогноз", v.a.why) } }
    Card { Row { T("Монета", 12.sp, Pal.muted, m = Modifier.width(70.dp)); T("Суддя", 12.sp, Pal.muted, m = Modifier.weight(1f)); T("Прогноз ШІ", 12.sp, Pal.muted) }
        order.forEach { x -> val l = j.leans[x.coin]; val s = if (l == null || l.long >= l.short) Side.LONG else Side.SHORT; val go = l != null && l.of(s) >= limit; Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(8.dp)).clickable { coin = x.coin }.padding(vertical = 10.dp), verticalAlignment = Alignment.CenterVertically) {
            T(x.coin, 16.sp, if (x.coin == v.coin) Pal.accent else Pal.ink, FontWeight.SemiBold, Modifier.width(70.dp)); T(if (l == null) "—" else "${s.arrow} ${signed(l.of(s))}R" + if (go) " вхід" else "", 15.sp, if (go) Pal.of(s) else Pal.muted, if (go) FontWeight.SemiBold else FontWeight.Normal, Modifier.weight(1f)); T("${x.a.side.arrow} ${listOf("слабко", "ледь", "помірно", "сильно", "дуже сильно")[x.a.power]}", 14.sp, if (x.a.power >= 3) Pal.of(x.a.side) else Pal.muted) } }
        T("R — ризик на угоду. +0,30R означає: на такому вході суддя чекає в середньому 30% ризику прибутку. Нова відповідь щогодини.", 12.sp, Pal.muted, m = Modifier.padding(top = 6.dp)) }
    val d = ex.filter { it.done }; Card { var ask by remember { mutableStateOf(false) }; val s = d.filter { it.strong }; T("Іспит прогнозу наживо", 13.sp, Pal.muted); Spacer(Modifier.height(8.dp)); Row { Fact("Перевірено", "${d.size}", Modifier.weight(1f)); Fact("Вгадано", if (d.isEmpty()) "—" else share(d.count { it.right }.toDouble() / d.size), Modifier.weight(1f)); Fact("Сильні", if (s.isEmpty()) "—" else "${s.count { it.right }} з ${s.size}", Modifier.weight(1f)) }
        T("Кожен прогноз додаток звіряє з ціною через 4 години. Для висновків потрібно кілька тижнів.", 12.sp, Pal.muted, m = Modifier.padding(top = 8.dp)); if (d.isNotEmpty()) TextButton({ if (ask) { mind.clear(); ask = false } else ask = true }) { T(if (ask) "Натисніть ще раз, щоб стерти" else "Почати наново", 14.sp, Pal.down) } }
}
@Composable internal fun Sources(mind: Mind) { val s by mind.sources.collectAsState(); if (s.isEmpty()) return
    Card { T("Джерела даних", 13.sp, Pal.muted); Spacer(Modifier.height(4.dp)); s.forEach { (n, x) -> Row(Modifier.fillMaxWidth().padding(vertical = 4.dp)) { T(n, 14.sp, m = Modifier.weight(1f)); T(if (x >= .99) "є" else if (x > 0) "частково" else "немає", 14.sp, if (x >= .99) Pal.up else if (x > 0) Pal.accent else Pal.muted, FontWeight.Medium) } }
        T("Обов'язкові лише свічки MEXC. Якщо решта мовчить, ШІ й суддя відповідають без неї, трохи слабше.", 12.sp, Pal.muted) } }

// ---------------------------------------------------------------- Стакан
@Composable
internal fun DepthScreen(mind: Mind) { val ctx = androidx.compose.ui.platform.LocalContext.current; val a by mind.book.state.collectAsState(); var coin by rememberSaveable { mutableStateOf(a.deals.firstOrNull()?.p?.coin ?: "BTC") }; var part by rememberSaveable { mutableStateOf(.005) }; DisposableEffect(coin) { ctx.potik.watch(coin); onDispose { ctx.potik.stop() } }; val d by ctx.potik.depth.collectAsState(); DepthBody(coin, { coin = it }, part, { part = it }, d?.takeIf { it.coin == coin }, mind) }
@Composable
internal fun DepthBody(coin: String, set: (String) -> Unit, part: Double, zoom: (Double) -> Unit, d: Depth?, mind: Mind) { val a by mind.book.state.collectAsState(); val px by mind.book.prices.collectAsState()
    Column(Modifier.verticalScrollable().padding(vertical = 12.dp), Arrangement.spacedBy(12.dp)) { Coins(coin, set)
        Column(Modifier.padding(horizontal = 16.dp), Arrangement.spacedBy(12.dp)) {
            if (d == null) Card { T("Завантажую стакан $coin…", 14.sp, Pal.muted) } else {
                val size = a.deals.firstOrNull { it.p.coin == coin }?.p?.let { it.value(px[coin] ?: it.entry) } ?: (a.work(px) * .25).coerceAtLeast(10.0); val c = d.book.roundTrip(size); val wide = c == null || c > WIDE
                Card { T(if (wide) "Спред широкий: краще зачекати" else "Спред нормальний", 18.sp, if (wide) Pal.down else Pal.up, FontWeight.Bold); T(if (c == null) "На ${num(size)} USDT у стакані не вистачить заявок." else "Увійти й вийти на ${num(size)} USDT коштує ${share(c, 3)}.", 14.sp, Pal.muted); Spacer(Modifier.height(10.dp)); Row { Fact("Поруч, 0,2%", lean(d.near), Modifier.weight(1f), if (d.near >= 0) Pal.up else Pal.down); Fact("Ширше, 1%", lean(d.far), Modifier.weight(1f), if (d.far >= 0) Pal.up else Pal.down) } }
                Card { Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) { T("Обсяг, USDT", 13.sp, Pal.muted, m = Modifier.weight(1f)); listOf(.002 to "0,2%", .005 to "0,5%", .02 to "2%").forEach { (v, n) -> OptChip(n, part == v) { zoom(v) } } }; Spacer(Modifier.height(10.dp)); BookView(d, part, Modifier.fillMaxWidth().height(420.dp)) }
                Card { T("Великі лімітки", 13.sp, Pal.muted); if (d.walls.isEmpty()) T("Немає помітно великих заявок у межах 2% від ціни.", 14.sp, m = Modifier.padding(top = 6.dp))
                    d.walls.take(6).forEach { w -> Row(Modifier.fillMaxWidth().padding(vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) { Column(Modifier.weight(1f)) { T("${if (w.bid) "Купівля" else "Продаж"} ${px(w.price)}", 14.sp, if (w.bid) Pal.up else Pal.down, FontWeight.Medium); T("стоїть ${age(d.at - w.since)} · ${if (w.orders == 1) "одна заявка" else "заявок: ${w.orders}"}", 12.sp, Pal.muted) }; T(short(w.usd), 15.sp, w = FontWeight.SemiBold) } } }
                if (d.gone.isNotEmpty() || d.ices.isNotEmpty()) Card { T("Що сталося", 13.sp, Pal.muted)
                    d.ices.take(3).forEach { Event("Айсберг ${px(it.price)}", "проторгували ${short(it.usd)}, а видно було ${short(it.shown)}", d.at - it.at, if (it.bid) Pal.up else Pal.down) }
                    d.gone.take(5).forEach { Event("${if (it.eaten) "З'їли" else "Зняли"} ${if (it.bid) "купівлю" else "продаж"} ${px(it.price)}", "${short(it.usd)}, простояла ${age(it.age)}", d.at - it.at, if (it.eaten) Pal.accent else Pal.muted) } }
                Card { T("Футпринт: продажі × купівлі за хвилину", 13.sp, Pal.muted); Spacer(Modifier.height(8.dp)); val f = d.print; if (f == null || f.columns.isEmpty()) T("Збираю угоди…", 14.sp, Pal.muted) else FootprintView(f, Modifier.fillMaxWidth().height(330.dp)) }
                T("Це підказка, а не сигнал. Перевірено на 640 монето-днях стакана 2024–2026: від великої лімітки ціна відбивається в середньому лише на 0,02%, а угоди за ліміткою, айсбергом чи перекосом після спреду прибутку не дали. Надійно працює одне: на широкому спреді не входити.", 12.sp, Pal.muted) } } } }
@Composable private fun Event(t: String, s: String, ago: Long, c: androidx.compose.ui.graphics.Color) = Row(Modifier.fillMaxWidth().padding(vertical = 6.dp)) { Column(Modifier.weight(1f)) { T(t, 14.sp, c, FontWeight.Medium); T(s, 12.sp, Pal.muted) }; T(if (ago < 5) "щойно" else "${age(ago)} тому", 12.sp, Pal.muted) }
/** Понад цю вартість входу й виходу угода втрачає помітну частину переваги. */
const val WIDE = 1e-3
private fun lean(x: Double) = (if (x >= 0) "покупці +" else "продавці +") + share(abs(x))
private fun age(s: Long) = if (s < 60) "$s с" else if (s < 3600) "${s / 60} хв" else "${s / 3600} год ${s % 3600 / 60} хв"
@Composable private fun Modifier.verticalScrollable() = this.then(Modifier.verticalScroll(androidx.compose.foundation.rememberScrollState()))
