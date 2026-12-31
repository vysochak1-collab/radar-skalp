package ua.radar.skalp

import androidx.compose.foundation.layout.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.async
import kotlinx.coroutines.awaitAll
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/** Перевірка зв'язку: кожна адреса окремо, з часом відповіді або причиною. */
@Composable internal fun Link(mind: Mind) { val bad by mind.trouble.collectAsState(); val all by mind.verdicts.collectAsState(); val scope = rememberCoroutineScope(); var busy by remember { mutableStateOf(false) }; var res by remember { mutableStateOf<List<Triple<String, Long?, String>>>(emptyList()) }
    Card { T("Зв'язок", 13.sp, Pal.muted); T(if (bad.isNotEmpty()) "Немає даних: $bad" else if (all.isEmpty()) "Завантажую…" else "MEXC на зв'язку", 16.sp, if (bad.isNotEmpty()) Pal.accent else Pal.ink, FontWeight.SemiBold); T("Працюю через ${Net.host}. Якщо адреса не відповідає, додаток сам бере іншу.${if (Net.careful()) " Великі відповіді тут завмирають, тому качаю малими порціями." else ""}", 12.sp, Pal.muted)
        res.forEach { (n, ms, why) -> Row(Modifier.fillMaxWidth().padding(vertical = 5.dp)) { T(n, 14.sp, m = Modifier.weight(2f)); T(if (ms != null) "$ms мс" else why, 13.sp, if (ms != null) Pal.up else Pal.down, m = Modifier.weight(1f)) } }
        Spacer(Modifier.height(10.dp)); Btn(if (busy) "Перевіряю…" else "Перевірити зв'язок", Modifier.fillMaxWidth(), main = false) { if (!busy) { busy = true; scope.launch { res = withContext(Dispatchers.IO) { coroutineScope { ((Net.hosts.map { "MEXC, $it" to "https://$it/api/v1/contract/ping" } + listOf("Спот Binance" to "https://data-api.binance.vision/api/v3/ping", "Ф'ючерси Binance" to "https://fapi.binance.com/fapi/v1/ping", "GitHub" to "https://github.com/robots.txt")).map { (n, u) -> async { val (ms, why) = Net.check(u); Triple(n, ms, why) } } + async { val (ms, why) = Net.big(); Triple("MEXC, велика відповідь", ms, why) }).awaitAll() } }; busy = false } } } } }

/** Версія та оновлення. brief — лише картка про нову версію, для першої вкладки. */
@Composable internal fun Version(brief: Boolean = false) { val u = LocalContext.current.onovlennia; val st by u.state.collectAsState(); VersionBody(st, u.version, brief, u::check, u::load, u::install, u::page) }
@Composable internal fun VersionBody(st: Upd, version: String, brief: Boolean, check: () -> Unit, load: (Fresh) -> Unit, install: (java.io.File) -> Unit, page: () -> Unit) { if (brief && st !is Upd.New && st !is Upd.Loading && st !is Upd.Ready) return
    Card { if (!brief) T("Версія $version", 13.sp, Pal.muted)
        when (st) { is Upd.New -> { T("Є нова версія ${st.f.version}", 18.sp, w = FontWeight.Bold); if (st.f.notes.isNotEmpty()) T(st.f.notes.take(600), 13.sp, Pal.muted, m = Modifier.padding(top = 4.dp)); Spacer(Modifier.height(10.dp)); Btn("Оновити, ${num(st.f.size / 1e6)} МБ", Modifier.fillMaxWidth()) { load(st.f) } }
            is Upd.Loading -> { T("Завантажую ${st.f.version}: ${share(st.part.toDouble())}", 16.sp, w = FontWeight.SemiBold); Spacer(Modifier.height(8.dp)); Bar(st.part, Pal.accent) }
            is Upd.Ready -> { T("Версія ${st.f.version} завантажена", 16.sp, w = FontWeight.SemiBold); T("Якщо Android попросить, дозвольте встановлення з цього джерела й натисніть ще раз. Рахунок і налаштування збережуться.", 13.sp, Pal.muted); Spacer(Modifier.height(10.dp)); Btn("Встановити", Modifier.fillMaxWidth()) { install(st.file) } }
            else -> { if (st is Upd.Latest) T("У вас остання версія", 16.sp, w = FontWeight.SemiBold); if (st is Upd.Fail) T(st.why, 14.sp, Pal.accent); Spacer(Modifier.height(10.dp)); Btn(if (st is Upd.Asking) "Перевіряю…" else "Перевірити оновлення", Modifier.fillMaxWidth(), main = false) { check() }; if (st is Upd.Fail) { Spacer(Modifier.height(8.dp)); Btn("Відкрити сторінку з APK", Modifier.fillMaxWidth(), main = false) { page() } } } } } }
