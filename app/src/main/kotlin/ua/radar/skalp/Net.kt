package ua.radar.skalp

import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import org.json.JSONArray
import org.json.JSONObject
import ua.radar.core.Book
import ua.radar.core.Candle
import ua.radar.core.Level
import ua.radar.core.Tf
import java.util.concurrent.TimeUnit


/** Чому запит не вдався — словами, які зрозуміє людина. */
fun reason(e: Throwable): String = when (e) { is java.net.UnknownHostException -> "телефон не знаходить адресу сервера"; is java.net.SocketTimeoutException, is java.io.InterruptedIOException -> "сервер не відповів вчасно"; is javax.net.ssl.SSLException -> "не вдалося встановити захищене з'єднання, перевірте час на телефоні"; is java.net.ConnectException, is java.net.NoRouteToHostException -> "з'єднання відхилено"; else -> "з'єднання обірвалося" }

object Net {
    /** Та сама біржа на різних адресах: якщо оператор чи мережа не пускає на одну, додаток бере іншу. */
    var hosts = listOf("contract.mexc.com", "contract.mexc.co", "futures.mexc.co"); internal set
    @Volatile var host = hosts[0]; internal set
    /** Остання невдача з MEXC. Порожньо — зв'язок є. */
    @Volatile var trouble = ""; private set
    // IPv4 спершу: на частині мобільних мереж IPv6 є лише на папері, і кожен запит чекав би на нього до кінця.
    private val v4 = object : okhttp3.Dns { override fun lookup(hostname: String) = okhttp3.Dns.SYSTEM.lookup(hostname).sortedBy { if (it is java.net.Inet4Address) 0 else 1 } }
    internal val http = OkHttpClient.Builder().dns(v4).connectTimeout(5, TimeUnit.SECONDS).readTimeout(8, TimeUnit.SECONDS).callTimeout(20, TimeUnit.SECONDS).pingInterval(15, TimeUnit.SECONDS).build()
    private val quick = http.newBuilder().callTimeout(7, TimeUnit.SECONDS).build()
    private fun req(url: String) = Request.Builder().url(url).header("User-Agent", "Mozilla/5.0 (Android)").build()
    private const val FIRST = "https://contract.mexc.com/"; private const val MX = FIRST + "api/v1/contract"
    /** Обережне з'єднання: на кожен запит нове, без спільного каналу. Для мереж, де довгі відповіді завмирають посередині, а короткі проходять. */
    private val thin = http.newBuilder().protocols(listOf(okhttp3.Protocol.HTTP_1_1)).connectionPool(okhttp3.ConnectionPool(0, 1, TimeUnit.SECONDS)).readTimeout(7, TimeUnit.SECONDS).callTimeout(15, TimeUnit.SECONDS).build()
    private val stuck: MutableSet<String> = java.util.concurrent.ConcurrentHashMap.newKeySet()
    private fun group(url: String) = url.substringAfter("://").substringBefore("/").let { if ("mexc" in it) "mexc" else it }
    /** Чи завмирали відповіді цього сервера: тоді просимо малими порціями. */
    fun careful(url: String = FIRST) = group(url) in stuck
    /** Скільки свічок просити за раз. */
    fun portion(url: String = FIRST) = if (careful(url)) 120 else 500
    private val last = ThreadLocal<String>()
    /** Чому не вдався останній запит цього потоку. */
    fun why(): String = last.get().orEmpty()
    /** Один запит: тіло відповіді або причина невдачі. */
    private fun once(c: OkHttpClient, url: String): Pair<String?, String> = try { c.newCall(req(url)).execute().use { r -> if (r.isSuccessful) r.body?.string() to "" else null to "сервер відповів помилкою ${r.code}" } } catch (e: java.io.IOException) {
        val alive = e !is java.net.UnknownHostException && e !is java.net.ConnectException && e !is javax.net.ssl.SSLException && e.message?.contains("connect") != true && e.message != "interrupted" && !Thread.currentThread().isInterrupted
        if (alive && c !== quick) stuck += group(url); null to reason(e) } catch (e: Exception) { null to reason(e) }
    private var raced = 0L; private const val ALIEN = "замість біржі відповіла чужа сторінка"
    /** Перегони адрес: беремо ту, що відповіла першою; ту, що щойно підвела (bad), — лише коли інші мовчать. Перегони не частіше ніж раз на 3 секунди, між ними просто пробуємо наступну. */
    @Synchronized fun race(bad: String? = null): Boolean { if (bad != null && bad != host) return true
        if (raced != 0L && System.nanoTime() - raced < 3_000_000_000L) { if (bad != null) host = hosts[(hosts.indexOf(bad) + 1) % hosts.size]; return true }
        val q = java.util.concurrent.LinkedBlockingQueue<Pair<String, String?>>(); hosts.forEach { h -> Thread { val (s, why) = once(quick, "https://$h/api/v1/contract/ping"); q.put(h to if (s != null && "success" in s) null else why.ifEmpty { ALIEN }) }.apply { isDaemon = true }.start() }
        var why = ""; var spare: String? = null; for (z in hosts.indices) { val (h, no) = q.poll(if (spare == null) 8000 else 1500, TimeUnit.MILLISECONDS) ?: break; if (no != null) why = no else if (h == bad) spare = h else { spare = h; break } }
        raced = System.nanoTime(); spare?.let { host = it }; trouble = if (spare != null) "" else why.ifEmpty { "сервер не відповів вчасно" }; return spare != null }
    /** Час відповіді кожної адреси, мс, або причина невдачі. Для перевірки зв'язку в «Опціях». */
    fun check(url: String): Pair<Long?, String> { val a = System.nanoTime(); val (s, why) = once(quick, url); return if (s != null) (System.nanoTime() - a) / 1_000_000 to "" else null to why }
    /** Скільки кілобайтів і за який час прийшло: показує, чи проходять великі відповіді. */
    fun big(): Pair<Long?, String> = check("https://$host/api/v1/contract/kline/BTC_USDT?interval=Min60&start=${System.currentTimeMillis() / 1000 - 2000 * 3600}")
    /** Запити до MEXC ідуть на робочу адресу. Не вийшло — шукаємо іншу й повторюємо; «забагато запитів» — чекаємо. */
    internal fun get(url: String): String? { last.set(""); if (!url.startsWith(FIRST)) { val (s, why) = once(if (careful(url)) thin else http, url); last.set(why); return s }
        val was = careful(); var busy = 0; repeat(5) { k -> val h = host; val (s, why) = once(if (careful()) thin else http, "https://$h/" + url.removePrefix(FIRST)); val head = s?.take(300).orEmpty()
            if (s != null && s.startsWith("{") && "\"success\":false" !in head) { trouble = ""; last.set(""); return s }
            if (Thread.currentThread().isInterrupted) return null
            val code = Regex("\"code\":(\\d+)").find(head)?.groupValues?.get(1); val text = if (code == "510") "біржа просить робити запити рідше" else if (code != null) "біржа відмовила, код $code" else why.ifEmpty { ALIEN }; last.set(text); trouble = text
            if (code == "510") Thread.sleep(800L * ++busy) else if (code != null || k >= 3 || !race(h) || careful() && !was) return null }; return null }
    private fun <T> parse(s: String?, f: (String) -> T): T? = s?.let { runCatching { f(it) }.getOrNull() }

    /** Стрічка угод однієї монети: час, ціна, обсяг у контрактах, чи купівля. */
    fun tape(coin: String, onDeal: (Long, Double, Double, Boolean) -> Unit, onEnd: (WebSocket) -> Unit): WebSocket = http.newWebSocket(Request.Builder().url("wss://$host/edge").build(), object : WebSocketListener() {
        override fun onOpen(webSocket: WebSocket, response: Response) { webSocket.send("""{"method":"sub.deal","param":{"symbol":"${coin}_USDT"}}""") }
        override fun onMessage(webSocket: WebSocket, text: String) { runCatching { val o = JSONObject(text); if (o.optString("channel") == "push.deal") { val d = o.get("data"); val l = if (d is JSONArray) (0 until d.length()).map { d.getJSONObject(it) } else listOf(d as JSONObject); for (x in l) onDeal(x.getLong("t") / 1000, x.getDouble("p"), x.getDouble("v"), x.getInt("T") == 1) } } }
        override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) = onEnd(webSocket)
        override fun onClosing(webSocket: WebSocket, code: Int, reason: String) { webSocket.close(1000, null); onEnd(webSocket) }
        override fun onClosed(webSocket: WebSocket, code: Int, reason: String) = onEnd(webSocket)
    })
    /** Повний стакан MEXC: 500 рівнів на бік. size — монет в одному контракті. */
    fun depth(coin: String, size: Double, levels: Int = 500): Book? = parse(get("$MX/depth/${coin}_USDT?limit=${if (careful()) minOf(levels, 100) else levels}")) { s -> val d = JSONObject(s).getJSONObject("data"); val f = { k: String -> d.getJSONArray(k).let { a -> List(a.length()) { i -> val r = a.getJSONArray(i); val p = r.getDouble(0); Level(p, p * r.getDouble(1) * size, r.optInt(2, 1)) } } }; Book(f("bids"), f("asks")).takeIf { it.bids.isNotEmpty() && it.asks.isNotEmpty() } }
    /** Комісія й найменший контракт, по одній монеті: повний список важить 4 МБ. null — відповіді немає. */
    fun contract(c: String): Contract? = parse(get("$MX/detail?symbol=${c}_USDT")) { s -> val o = JSONObject(s).get("data").let { if (it is JSONArray) it.getJSONObject(0) else it as JSONObject }; Contract(o.getDouble("takerFeeRate"), o.getDouble("contractSize") * o.optDouble("minVol", 1.0), o.getDouble("contractSize")) }
    /** Останні ціни, по одній монеті: спільна відповідь важить 130 КБ і не всюди проходить. null — жодна не прийшла. */
    fun prices(coins: List<String>): Map<String, Double>? { val pool = java.util.concurrent.Executors.newFixedThreadPool(5); return try { coins.map { c -> pool.submit(java.util.concurrent.Callable { parse(get("$MX/ticker?symbol=${c}_USDT")) { s -> c to JSONObject(s).getJSONObject("data").getDouble("lastPrice") } }) }.mapNotNull { runCatching { it.get() }.getOrNull() }.toMap().ifEmpty { null } } finally { pool.shutdownNow() } }
    private val IV = mapOf(Tf.M1 to "Min1", Tf.M5 to "Min5", Tf.M15 to "Min15", Tf.H1 to "Min60", Tf.H4 to "Hour4", Tf.D1 to "Day1")
    fun candles(coin: String, tf: Tf, count: Int): List<Candle>? = range(coin, tf, System.currentTimeMillis() / 1000 - count.toLong() * tf.sec, null)
    /** Свічки за проміжок [from, to] — щоб дорахувати угоду, навіть якщо телефон був вимкнений. Довгий проміжок качаємо порціями. */
    fun range(coin: String, tf: Tf, from: Long, to: Long?): List<Candle>? { val end = to ?: (System.currentTimeMillis() / 1000); val out = java.util.TreeMap<Long, Candle>(); var a = from
        while (a <= end) { val b = minOf(end, a + portion() * tf.sec.toLong()); (part(coin, tf, a, b) ?: if (b - a > 120L * tf.sec && careful()) continue else return null).forEach { out[it.t] = it }; a = b + 1 }; return out.values.toList() }
    private fun part(coin: String, tf: Tf, from: Long, to: Long): List<Candle>? = parse(get("$MX/kline/${coin}_USDT?interval=${IV[tf]}&start=$from&end=$to")) { s ->
        val d = JSONObject(s).getJSONObject("data")
        fun c(k: String) = d.getJSONArray(k)
        val t = c("time")
        List(t.length()) { Candle(t.getLong(it), c("open").getDouble(it), c("high").getDouble(it), c("low").getDouble(it), c("close").getDouble(it), c("vol").getDouble(it)) }
    }
    fun delta(coin: String, tf: Tf, count: Int): Map<Long, Double>? = parse(get("https://data-api.binance.vision/api/v3/klines?symbol=${coin}USDT&interval=${tf.api}&limit=$count")) { s ->
        val a = JSONArray(s); (0 until a.length()).associate { i -> val k = a.getJSONArray(i); val v = k.getString(5).toDouble(); k.getLong(0) / 1000 to if (v > 0) 2 * k.getString(9).toDouble() / v - 1 else 0.0 }
    }
    fun oi(coin: String, tf: Tf): List<Pair<Long, Double>>? = parse(get("https://www.okx.com/api/v5/rubik/stat/contracts/open-interest-history?instId=$coin-USDT-SWAP&period=${when (tf) { Tf.M1, Tf.M5 -> "5m"; Tf.M15 -> "15m"; Tf.H1 -> "1H"; Tf.H4 -> "4H"; Tf.D1 -> "1D" }}&limit=100")) { s ->
        val a = JSONObject(s).getJSONArray("data"); List(a.length()) { val r = a.getJSONArray(it); r.getString(0).toLong() / 1000 to r.getString(2).toDouble() }.sortedBy { it.first }
    }
}
