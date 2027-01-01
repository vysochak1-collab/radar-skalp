package ua.radar.core

import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/** Чому закрито позицію. */
enum class Exit(val ua: String) { STOP("Стоп"), AI("ШІ передумав"), TIME("Вийшов час"), USER("Закрито вручну"), TAKE("Тейк") }
/** Звідки угода: прогноз ШІ на 4 години, пробій рівня чи вхід, який пропустив суддя. */
enum class Way(val ua: String) { AI("Прогноз ШІ"), BREAK("Пробій"), JUDGE("Суддя входу") }
/** Відкрита позиція рахунку. qty — кількість монет, risk — скільки USDT втратимо на стопі, paid — уже сплачені комісії та фандинг, base — робочий капітал на момент входу. take — ціна тейка, 0 — без нього. */
data class Position(val coin: String, val side: Side, val qty: Double, val entry: Double, val stop: Double, val at: Long, val risk: Double, val paid: Double, val base: Double, val way: Way = Way.AI, val take: Double = 0.0) {
    fun value(price: Double) = qty * price
    fun move(price: Double) = side.sign * (price / entry - 1)
    fun floating(price: Double) = side.sign * (price - entry) * qty
    fun hours(now: Long) = ((now - at) / 3600).toInt()
}

/**
 * Правила рахунку. Підібрані на 2023–2024, перевірені на 2025–2026.
 * Широкий стоп, без тейка: 10% найбільших угод дають увесь прибуток, тож їх не можна зрізати. Виходимо, коли ШІ змінив думку.
 */
object Ryzyk {
    const val SLOTS = 4; const val STOP = 4.0; const val HOLD = 48
    /** Перекіс між LONG і SHORT не більший за NET × ризик: монети ходять разом, і п'ять лонгів — це одна велика ставка. */
    const val NET = 30.0
    /** Спред і прослизання за вхід або вихід, частка обсягу. */
    const val SLIP = 2.5e-4
    fun stop(price: Double, side: Side, sigma: Double) = price * (1 - side.sign * STOP * sigma)
    /** Обсяг позиції в USDT. capital — робочий капітал, risk — частка на угоду, net — LONG мінус SHORT у USDT. part — поправка на стан ринку. 0 — місця немає. */
    fun size(capital: Double, risk: Double, net: Double, side: Side, sigma: Double, part: Double = 1.0): Double { if (capital <= 0 || !(sigma > 0)) return 0.0
        val n = min(part * risk * capital / (STOP * sigma), max(0.0, NET * risk * capital - side.sign * net)); return if (n < .02 * capital * min(1.0, risk * 10)) 0.0 else n }
    fun open(coin: String, side: Side, notional: Double, price: Double, sigma: Double, at: Long, capital: Double, fee: Double) = Position(coin, side, notional / price, price, stop(price, side, sigma), at, notional * STOP * sigma, notional * (SLIP + fee), capital)
    // ---------- пробій рівня і проштовхування: стоп за рівнем, тейк є, виходу за ШІ немає
    const val BREAK_SLOTS = 5; /** Скільки пробоїв можуть дивитися в один бік. */ const val BREAK_SAME = 4; /** Частка від ризику угоди ШІ. */ const val BREAK_PART = .5; const val TAKE = 5.0; const val BREAK_HOLD = 400; /** Скільки годин після закриття свічки ще можна увійти. */ const val BREAK_LATE = 7
    /** Чи ціна досі за рівнем, а стоп не надто близько. */
    fun alive(b: Breakout, price: Double) = b.side.sign * (price - b.level) > 0 && b.side.sign * (price - b.stop) / price > .003
    fun size(b: Breakout, capital: Double, risk: Double, price: Double) = if (capital <= 0) 0.0 else min(risk * BREAK_PART * capital / (abs(price - b.stop) / price), capital)
    fun open(b: Breakout, notional: Double, price: Double, at: Long, capital: Double, fee: Double) = Position(b.coin, b.side, notional / price, price, b.stop, at, notional * abs(price - b.stop) / price, notional * (SLIP + fee), capital, Way.BREAK, price + b.side.sign * TAKE * abs(price - b.stop))
    // ---------- суддя входу: стоп обирає він сам, тейк і строк сталі
    const val JUDGE_SLOTS = 6; const val JUDGE_SAME = 4; /** Частка від ризику угоди ШІ. */ const val JUDGE_PART = .5; const val JUDGE_TAKE = 5.0; /** Найбільша позиція, частка капіталу. */ const val JUDGE_CAP = 2.0
    fun alive(e: Entry, price: Double) = e.side.sign * (price - e.stop) / price > .003
    fun size(e: Entry, capital: Double, risk: Double, price: Double) = if (capital <= 0) 0.0 else min(risk * JUDGE_PART * capital / (abs(price - e.stop) / price), JUDGE_CAP * capital)
    fun open(e: Entry, notional: Double, price: Double, at: Long, capital: Double, fee: Double) = Position(e.coin, e.side, notional / price, price, e.stop, at, notional * abs(price - e.stop) / price, notional * (SLIP + fee), capital, Way.JUDGE, price + e.side.sign * JUDGE_TAKE * abs(price - e.stop))
    /** Частка звичного обсягу за станом ринку. У невизначеному всі три джерела на історії були збиткові — не входимо. SHORT у глибокому ведмежому окупився лише в довгому падінні 2022 року, в інші роки трохи втрачав, тому беремо половину. */
    fun part(r: Zony.Regime, s: Side) = if (r == Zony.Regime.MIXED) 0.0 else if (r == Zony.Regime.DEEP && s == Side.SHORT) .5 else 1.0
    /** Скільки годин щонайбільше тримати угоду зі стопом і тейком. */
    fun hold(w: Way) = if (w == Way.AI) HOLD else BREAK_HOLD
    /** Ціна виходу, якщо свічка дістала тейк. Стоп перевіряємо раніше. */
    fun taken(p: Position, high: Double, low: Double): Double? = if (p.take > 0 && p.side.sign * ((if (p.side == Side.LONG) high else low) - p.take) >= 0) p.take else null
    /** Вихід на закритті години. score — нова оцінка ШІ (плюс — вгору), limit — межа сильного сигналу. */
    fun exit(p: Position, score: Double?, now: Long, limit: Double): Exit? { if (p.way != Way.AI) return if (p.hours(now) >= BREAK_HOLD) Exit.TIME else null; val s = score?.let { it * p.side.sign }; return if (s != null && s < 0) Exit.AI else if (p.hours(now) >= HOLD && (s == null || s < limit)) Exit.TIME else null }
    /** Ціна виходу, якщо свічка дістала стоп: гірша з двох — стоп або відкриття. */
    fun hit(p: Position, open: Double, high: Double, low: Double): Double? { val k = p.side.sign; val worst = if (k > 0) low else high; return if (k * (worst - p.stop) <= 0) (if (k * (open - p.stop) > 0) p.stop else open) else null }
    /** Результат закриття без уже сплаченого: рух ціни мінус комісія виходу. */
    fun settle(p: Position, price: Double, fee: Double) = p.floating(price) - p.value(price) * (SLIP + fee)
    /** Плече на біржі, за якого ліквідація щонайменше вдвічі далі за стоп. На розмір позиції не впливає, лише на заморожену маржу. */
    fun leverage(p: Position): Int { val d = abs(p.stop / p.entry - 1); return listOf(20, 15, 10, 5, 3, 2).firstOrNull { it * d <= .5 } ?: 1 }
}

/** Сейф. share — частка місячного прибутку, що лишається в роботі; fromPeak — рахувати прибуток лише понад попередній максимум; back — частка сейфа, що раз на рік повертається в роботу. */
data class Vault(val share: Double = .4, val fromPeak: Boolean = true, val back: Double = 0.0) {
    /** Скільки перевести в сейф наприкінці місяця. */
    fun monthly(work: Double, start: Double, peak: Double) = max(0.0, work - (if (fromPeak) peak else start)) * (1 - share)
    fun yearly(safe: Double) = safe * back
}
