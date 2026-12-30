package ua.radar.skalp

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.provider.Settings
import androidx.core.content.FileProvider
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.launch
import okhttp3.Request
import org.json.JSONObject
import java.io.File
import java.security.MessageDigest

/** Нова версія на GitHub. sha — контрольна сума файла. */
data class Fresh(val version: String, val notes: String, val url: String, val size: Long, val sha: String)
sealed interface Upd { data object Idle : Upd; data object Asking : Upd; data object Latest : Upd; data class New(val f: Fresh) : Upd; data class Loading(val f: Fresh, val part: Float) : Upd; data class Ready(val f: Fresh, val file: File) : Upd; data class Fail(val why: String) : Upd }

/** Оновлення з папки apk репозиторію: перевіряє версію, завантажує APK, звіряє суму й передає системному встановлювачу. Чужий підпис Android відхилить сам. */
class Onovlennia(private val ctx: Context) { companion object { const val REPO = "vysochak1-collab/radar-skalp"; const val PAGE = "https://github.com/$REPO/tree/main/apk"; const val RAW = "https://raw.githubusercontent.com/$REPO/main/apk/"; private const val DAY = 12 * 3600_000L
        /** Чи новіша версія a за b: 2.10 новіша за 2.9. */
        fun newer(a: String, b: String): Boolean { val p = { s: String -> s.trim().removePrefix("v").split(".").map { it.takeWhile(Char::isDigit).toIntOrNull() ?: 0 } }; val x = p(a); val y = p(b); for (i in 0 until maxOf(x.size, y.size)) { val d = x.getOrElse(i) { 0 } - y.getOrElse(i) { 0 }; if (d != 0) return d > 0 }; return false }
        /** Розбирає apk/versiia.json. null — файл неповний або вказує не на APK із цієї папки. */
        fun parse(s: String): Fresh? = runCatching { val o = JSONObject(s); val f = o.getString("file"); val sha = o.getString("sha256").lowercase(); if (!Regex("Radar-Skalp-[0-9.]+\\.apk").matches(f) || !Regex("[0-9a-f]{64}").matches(sha)) null else Fresh(o.getString("version"), o.optString("notes").trim(), RAW + f, o.getLong("size"), sha) }.getOrNull() }
    val state = MutableStateFlow<Upd>(Upd.Idle); private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO); private val sp = ctx.getSharedPreferences("onovlennia", Context.MODE_PRIVATE)
    val version: String = runCatching { ctx.packageManager.getPackageInfo(ctx.packageName, 0).versionName }.getOrNull() ?: "0"
    /** Тиха перевірка при відкритті, двічі на добу. Невдачу не показує. */
    fun quiet() { if (state.value == Upd.Idle && System.currentTimeMillis() - sp.getLong("at", 0) > DAY) check(false) }
    fun check(loud: Boolean = true) { if (state.value.let { it is Upd.Asking || it is Upd.Loading }) return; if (loud) state.value = Upd.Asking; scope.launch { val r = ask(); if (r !is Upd.Fail) sp.edit().putLong("at", if (r is Upd.New) 0 else System.currentTimeMillis()).apply(); state.value = if (loud || r is Upd.New) r else Upd.Idle } }
    private fun ask(): Upd = try { Net.http.newCall(Request.Builder().url(RAW + "versiia.json").build()).execute().use { r -> when { r.code == 404 -> Upd.Fail("GitHub не показує оновлень: репозиторій приватний. Відкрийте сторінку з APK у браузері, де ви увійшли в GitHub."); !r.isSuccessful -> Upd.Fail("GitHub відповів помилкою ${r.code}. Спробуйте пізніше."); else -> parse(r.body!!.string())?.let { if (newer(it.version, version)) Upd.New(it) else Upd.Latest } ?: Upd.Fail("Опис оновлення пошкоджений.") } } } catch (e: Exception) { Upd.Fail("GitHub: ${reason(e)}.") }
    fun load(f: Fresh) { state.value = Upd.Loading(f, 0f); scope.launch { state.value = try { val dir = File(ctx.cacheDir, "onovlennia").apply { deleteRecursively(); mkdirs() }; val to = File(dir, "Radar-Skalp-${f.version.filter { it.isDigit() || it == '.' }}.apk"); val md = MessageDigest.getInstance("SHA-256")
        Net.http.newBuilder().callTimeout(15, java.util.concurrent.TimeUnit.MINUTES).build().newCall(Request.Builder().url(f.url).build()).execute().use { r -> check(r.isSuccessful) { "GitHub відповів помилкою ${r.code}" }; val b = r.body!!; val all = maxOf(b.contentLength(), f.size, 1L); var n = 0L; var shown = 0f; b.byteStream().use { i -> to.outputStream().use { o -> val buf = ByteArray(1 shl 16); while (true) { val k = i.read(buf); if (k < 0) break; o.write(buf, 0, k); md.update(buf, 0, k); n += k; val p = n.toFloat() / all; if (p - shown > .01f) { shown = p; state.value = Upd.Loading(f, p) } } } } }
        val sum = md.digest().joinToString("") { "%02x".format(it) }; if (sum != f.sha) { to.delete(); Upd.Fail("Файл завантажився пошкодженим. Спробуйте ще раз.") } else Upd.Ready(f, to) } catch (e: java.io.IOException) { Upd.Fail("Не завантажилося: ${reason(e)}.") } catch (e: Exception) { Upd.Fail("Не завантажилося: ${e.message}.") }; (state.value as? Upd.Ready)?.let { scope.launch(Dispatchers.Main) { install(it.file) } } } }
    /** Відкриває встановлювач. Без дозволу «Встановлювати невідомі додатки» веде в потрібне місце налаштувань. */
    fun install(file: File) { if (!ctx.packageManager.canRequestPackageInstalls()) { runCatching { ctx.startActivity(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:${ctx.packageName}")).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) }; return }
        runCatching { ctx.startActivity(Intent(Intent.ACTION_VIEW).setDataAndType(FileProvider.getUriForFile(ctx, "${ctx.packageName}.faily", file), "application/vnd.android.package-archive").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_GRANT_READ_URI_PERMISSION)) }.onFailure { state.value = Upd.Fail("Не вдалося відкрити встановлювач.") } }
    fun page() { runCatching { ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(PAGE)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) } }
}
