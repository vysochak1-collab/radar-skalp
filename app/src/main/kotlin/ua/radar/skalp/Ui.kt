package ua.radar.skalp

import android.provider.Settings.canDrawOverlays
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.LifecycleResumeEffect
import ua.radar.core.Rivni
import ua.radar.core.Side
import ua.radar.core.Tf
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.async
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext
import kotlin.math.abs
import ua.radar.core.Candle

object Pal {
    val bg = Color(0xFF10141B); val card = Color(0xFF181E27); val line = Color(0xFF28303C); val ink = Color(0xFFE9EDF3); val muted = Color(0xFF97A3B4)
    val up = Color(0xFF2BB89A); val down = Color(0xFFF0616D); val accent = Color(0xFFF2B84B); val ema1 = Color(0xFF6FA8FF); val ema2 = Color(0xFFC58BF2); val liq = Color(0xFFB9C2CF); val oi = Color(0xFF5CC8E8)
    fun of(s: Side) = if (s == Side.LONG) up else down
}

@Composable internal fun T(s: String, size: TextUnit = 14.sp, color: Color = Pal.ink, w: FontWeight = FontWeight.Normal, m: Modifier = Modifier, align: TextAlign? = null, max: Int = Int.MAX_VALUE) =
    Text(s, m, color, size, fontWeight = w, textAlign = align, maxLines = max, lineHeight = size * 1.35, style = TextStyle(fontFeatureSettings = "tnum"))
@Composable internal fun Card(m: Modifier = Modifier, c: @Composable ColumnScope.() -> Unit) = Column(m.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(Pal.card).padding(16.dp), content = c)
@Composable internal fun Chip(s: String, on: Boolean, click: () -> Unit) = Box(Modifier.heightIn(min = 40.dp).clip(RoundedCornerShape(10.dp)).background(if (on) Pal.ink else Pal.card).clickable(onClick = click).padding(horizontal = 14.dp), Alignment.Center) { T(s, 14.sp, if (on) Pal.bg else Pal.muted, FontWeight.Medium, max = 1) }
@Composable internal fun Btn(s: String, m: Modifier = Modifier, main: Boolean = true, click: () -> Unit) = Button(click, m.heightIn(min = 50.dp), shape = RoundedCornerShape(12.dp),
    colors = ButtonDefaults.buttonColors(if (main) Pal.accent else Pal.line, if (main) Pal.bg else Pal.ink)) { Text(s, fontSize = 15.sp, fontWeight = FontWeight.SemiBold, textAlign = TextAlign.Center) }

@Composable
fun RadarApp(mind: Mind, startTab: Int = 0) { var tab by rememberSaveable { mutableIntStateOf(startTab) }
    MaterialTheme(darkColorScheme(background = Pal.bg, surface = Pal.bg, primary = Pal.accent, onPrimary = Pal.bg)) {
        Column(Modifier.fillMaxSize().background(Pal.bg).safeDrawingPadding()) {
            Box(Modifier.weight(1f).fillMaxWidth()) { when (tab) { 0 -> Page { Version(brief = true); BookScreen(mind) }; 1 -> Page { MarketScreen(mind) }; 2 -> DepthScreen(mind); 3 -> ChartScreen(mind); else -> Page { SettingsScreen(mind) } } }
            Row(Modifier.fillMaxWidth().background(Pal.card)) { listOf("Угоди", "Ринок", "Стакан", "Графік", "Опції").forEachIndexed { i, t -> Column(Modifier.weight(1f).clickable { tab = i }.padding(vertical = 14.dp), horizontalAlignment = Alignment.CenterHorizontally) { T(t, 13.sp, if (tab == i) Pal.accent else Pal.muted, if (tab == i) FontWeight.SemiBold else FontWeight.Normal, max = 1) } } }
        }
    }
}
@Composable internal fun Page(c: @Composable ColumnScope.() -> Unit) = Column(Modifier.verticalScroll(rememberScrollState()).padding(16.dp), Arrangement.spacedBy(12.dp), content = c)
private val ROW = listOf("BTC", "ETH", "SOL") + MIND_COINS.filter { it !in setOf("BTC", "ETH", "SOL") }
@Composable internal fun Coins(coin: String, set: (String) -> Unit) { val sc = rememberScrollState(); val d = androidx.compose.ui.platform.LocalDensity.current.density; LaunchedEffect(Unit) { sc.scrollTo(((ROW.indexOf(coin) - 1).coerceAtLeast(0) * 68 * d).toInt()) }
    Row(Modifier.horizontalScroll(sc).padding(horizontal = 16.dp), Arrangement.spacedBy(6.dp)) { ROW.forEach { c -> Chip(c, c == coin) { set(c) } } } }
@Composable internal fun Fact(k: String, v: String, m: Modifier = Modifier, c: Color = Pal.ink, kc: Color = Pal.muted) = Column(m) { T(k, 12.sp, kc, max = 1); T(v, 15.sp, c, FontWeight.Medium, max = 1) }
@Composable internal fun Bar(part: Float, c: Color) = Box(Modifier.fillMaxWidth().height(8.dp).clip(RoundedCornerShape(4.dp)).background(Pal.line)) { Box(Modifier.fillMaxWidth(part.coerceIn(.01f, 1f)).fillMaxHeight().clip(RoundedCornerShape(4.dp)).background(c)) }

// ---------------------------------------------------------------- Графік
private class ChartData(val c: List<Candle>, val oi: List<Pair<Long, Double>>, val liq: List<ua.radar.core.LiqLevel>, val days: List<Candle>)
@Composable
private fun ChartScreen(mind: Mind) { val a by mind.book.state.collectAsState(); val prices by mind.book.prices.collectAsState(); var coin by rememberSaveable { mutableStateOf(a.deals.firstOrNull()?.p?.coin ?: "BTC") }; var tf by rememberSaveable { mutableStateOf(Tf.H1) }; var l by remember { mutableStateOf(Layers(ema = true, liqMap = false)) }; var data by remember(coin, tf) { mutableStateOf<ChartData?>(null) }; var lost by remember { mutableStateOf("") }
    // Свічки малюємо одразу, решту шарів додаємо, щойно прийдуть: жоден із них не затримує графік.
    LaunchedEffect(coin, tf) { while (true) { coroutineScope {
        val k = async(Dispatchers.IO) { Net.candles(coin, tf, 500) }; val d = async(Dispatchers.IO) { Net.delta(coin, tf, 500) }; val oi = async(Dispatchers.IO) { Net.oi(coin, tf).orEmpty() }; val m5 = async(Dispatchers.IO) { Net.candles(coin, Tf.M5, 120).orEmpty() }; val oi5 = async(Dispatchers.IO) { Net.oi(coin, Tf.M5).orEmpty() }; val days = async(Dispatchers.IO) { Net.candles(coin, Tf.D1, 740).orEmpty() }
        val b = k.await(); lost = if (b == null) Net.trouble.ifEmpty { "біржа не відповіла" } else ""
        if (b != null) { if (data == null) data = ChartData(b, emptyList(), emptyList(), emptyList()); val dd = d.await(); val full = b.let { l -> if (dd == null) l else l.map { x -> x.copy(tb = x.v * (1 + (dd[x.t] ?: 0.0)) / 2) } }; val a5 = m5.await(); val o5 = oi5.await(); data = ChartData(full, oi.await(), withContext(Dispatchers.Default) { ua.radar.core.LiqMap.estimate(a5, o5) }, days.await()) } }
        delay(if (data == null) 3000 else if (tf == Tf.M1) 6000 else 20_000)
    } }
    val o = a.deals.firstOrNull { it.p.coin == coin }?.p; val b = data?.c.orEmpty()
    val lines = (if (o == null) emptyList() else listOf(ChartLine("Вхід", o.entry, Pal.ink), ChartLine("Стоп", o.stop, Pal.down)) + if (o != null && o.take > 0) listOf(ChartLine("Тейк", o.take, Pal.up)) else emptyList()) + if (l.levels) Rivni.of(data?.days.orEmpty()).map { ChartLine(it.first, it.second, Pal.ema1) } else emptyList()
    Column(Modifier.verticalScroll(rememberScrollState()).padding(vertical = 12.dp), Arrangement.spacedBy(10.dp)) {
        Coins(coin) { coin = it }
        Row(Modifier.horizontalScroll(rememberScrollState()).padding(horizontal = 16.dp), Arrangement.spacedBy(6.dp)) { Tf.entries.forEach { t -> Chip(t.label, tf == t) { tf = t } } }
        if (b.isEmpty()) Box(Modifier.fillMaxWidth().height(460.dp), Alignment.Center) { T(if (lost.isEmpty()) "Завантажую графік…" else "Немає даних: $lost. Пробую ще…", 14.sp, Pal.muted) } else CandleChart(b, tf, l, lines, data?.oi.orEmpty(), data?.liq.orEmpty(), Modifier.fillMaxWidth().height(460.dp).padding(start = 8.dp, end = 4.dp))
        Row(Modifier.horizontalScroll(rememberScrollState()).padding(horizontal = 16.dp), Arrangement.spacedBy(6.dp)) { Chip("Рівні", l.levels) { l = l.copy(levels = !l.levels) }; Chip("EMA 50/200", l.ema) { l = l.copy(ema = !l.ema) }; Chip("FVG", l.fvg) { l = l.copy(fvg = !l.fvg) }; Chip("Ліквідність", l.liq) { l = l.copy(liq = !l.liq) }; Chip("Дельта", l.delta) { l = l.copy(delta = !l.delta) }; Chip("OI", l.oi) { l = l.copy(oi = !l.oi) }; Chip("Карта ліквідацій", l.liqMap) { l = l.copy(liqMap = !l.liqMap) } }
        if (l.levels) T("Рівні: максимум і мінімум минулого дня, тижня, місяця й року. Видно ті, що поруч із ціною.", 12.sp, Pal.muted, m = Modifier.padding(horizontal = 16.dp))
        if (l.liqMap) T("Смуги праворуч — оцінка, де стоять ліквідації: червоні LONG, зелені SHORT.", 12.sp, Pal.muted, m = Modifier.padding(horizontal = 16.dp))
        o?.let { x -> val r = x.floating(prices[coin] ?: x.entry) - x.paid; Row(Modifier.padding(horizontal = 16.dp)) { Fact("${x.side.arrow} ${x.side.ua}", signed(r) + " USDT", Modifier.weight(1f), if (r >= 0) Pal.up else Pal.down); Fact("Результат", "${signed(r / x.risk)}R", Modifier.weight(1f)) } }
    }
}

// ---------------------------------------------------------------- Опції
@Composable
private fun SettingsScreen(mind: Mind) { val ctx = LocalContext.current; val st by ctx.store.settings.collectAsState(); val run by RadarService.running.collectAsState(); val wid by RadarService.widget.collectAsState(); var over by remember { mutableStateOf(canDrawOverlays(ctx)) }; var bat by remember { mutableStateOf(ctx.batteryFree()) }
    LifecycleResumeEffect(Unit) { over = canDrawOverlays(ctx); bat = ctx.batteryFree(); onPauseOrDispose {} }
    Card { T("Робота", 13.sp, Pal.muted)
        Sw("Працювати у фоні", "Без цього сигнали приходять, лише поки додаток відкритий", run) { if (it) RadarService.start(ctx) else RadarService.stop(ctx) }
        Sw("Плаваючий віджет", if (over) "Тягніть пальцем, торкніться, щоб розгорнути" else "Потрібен дозвіл «Поверх інших додатків»", wid) { if (it) { if (over) RadarService.showWidget(ctx) else ctx.askOverlay() } else RadarService.hideWidget(ctx) }
        Sw("Звук команд", "Гучність сповіщень телефона", st.sound) { ctx.store.save(st.copy(sound = it)) }; Sw("Вібрація", null, st.vibrate) { ctx.store.save(st.copy(vibrate = it)) }
        if (!bat) { Spacer(Modifier.height(6.dp)); Btn("Зняти обмеження батареї", main = false) { ctx.askBattery() } } }
    Link(mind)
    Version()
    PlanScreen(mind)
    Sources(mind)
    T("Додаток не має доступу до акаунта MEXC: відкриваєте й закриваєте ви. Нульова комісія діє лише для ручної торгівлі. Це не фінансова порада.", 12.sp, Pal.muted)
}
@Composable internal fun OptChip(s: String, on: Boolean, click: () -> Unit) = Box(Modifier.heightIn(min = 40.dp).clip(RoundedCornerShape(10.dp)).background(if (on) Pal.accent else Pal.line).clickable(onClick = click).padding(horizontal = 14.dp), Alignment.Center) { T(s, 14.sp, if (on) Pal.bg else Pal.ink, FontWeight.Medium, max = 1) }
@Composable
private fun Sw(t: String, sub: String?, on: Boolean, ch: (Boolean) -> Unit) = Row(Modifier.fillMaxWidth().clickable { ch(!on) }.padding(vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) {
    Column(Modifier.weight(1f)) { T(t, 15.sp); if (sub != null) T(sub, 12.sp, Pal.muted) }; Spacer(Modifier.width(12.dp)); Switch(on, ch, colors = SwitchDefaults.colors(checkedTrackColor = Pal.accent, checkedThumbColor = Pal.bg, uncheckedTrackColor = Pal.line, uncheckedBorderColor = Pal.line, uncheckedThumbColor = Pal.muted))
}
