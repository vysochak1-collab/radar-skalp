package ua.radar.core

import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.exp
import kotlin.math.ln
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin
import kotlin.math.sqrt

/** Погодинні дані однієї монети з усіх джерел. NaN — даних немає. met: ln OI, ln топ-рахунки, ln топ-позиції, ln натовп, ln тейкери. */
class CoinFeed(n: Int) { private fun e(n: Int) = DoubleArray(n) { Double.NaN }
    val o = e(n); val h = e(n); val l = e(n); val c = e(n); val v = e(n); val mark = e(n); val index = e(n); val spotV = e(n); val spotBuy = e(n); val fund = e(n); val met = Array(5) { e(n) }; var days = Days(DoubleArray(0), DoubleArray(0), DoubleArray(0))
    /** Дрібні пропуски свічок (до 6 годин) — без руху й обсягу. */
    fun fill() { var k = 0; for (i in 1 until c.size) if (c[i].isNaN() && !c[i - 1].isNaN() && ++k <= 6) { o[i] = c[i - 1]; h[i] = c[i - 1]; l[i] = c[i - 1]; c[i] = c[i - 1]; v[i] = 0.0 } else if (!c[i].isNaN() && !mark[i].isNaN()) k = 0 } }
/** Усі монети на спільній сітці годин. h0 — номер першої години від 2021-01-01. */
class Feed(val h0: Int, val n: Int) { val coins = Array(Shi.COINS.size) { CoinFeed(n) }; val dvol = DoubleArray(n) { Double.NaN }; val fear = DoubleArray(n) { Double.NaN } }

/** 34 індикатори, що перевертаються разом із графіком, і 8, що ні. Порядок і формули ті самі, що в навчальному коді. */
object Indykatory {
    fun of(o: DoubleArray, h: DoubleArray, l: DoubleArray, c: DoubleArray, v: DoubleArray): Pair<DoubleArray, DoubleArray>? {
        val n = c.size; if (n < 61) return null; val z = 1e-300; val i = n - 1
        fun hi(a: Int, b: Int): Double { var m = h[a]; for (j in a + 1..b) if (h[j] > m) m = h[j]; return m }
        fun lo(a: Int, b: Int): Double { var m = l[a]; for (j in a + 1..b) if (l[j] < m) m = l[j]; return m }
        fun std(e: Int): Double { var s = 0.0; for (j in e - 19..e) s += c[j]; val m = s / 20; s = 0.0; for (j in e - 19..e) s += (c[j] - m) * (c[j] - m); return sqrt(s / 20) }
        var e9 = c[0]; var e21 = c[0]; var e50 = c[0]; var e200 = c[0]; var e12 = c[0]; var e26 = c[0]; var sg = 0.0; var t1 = c[0]; var t2 = c[0]; var t3 = c[0]; var p3 = c[0]; var up = 0.0; var dn = 0.0; var up7 = 0.0; var dn7 = 0.0
        var atr = h[0] - l[0]; var atr50 = atr; var pdm = 0.0; var mdm = 0.0; var adx = 0.0; var bwm = 0.0; var w = 0.0; var sd = 1; var fu = 1e300; var fl = -1e300; var ps = l[0]; var pd = 1; var ep = h[0]; var af = .02; var m = 0.0
        for (k in 1 until n) { val x = c[k]; e9 += .2 * (x - e9); e21 += 2 / 22.0 * (x - e21); e50 += 2 / 51.0 * (x - e50); e200 += 2 / 201.0 * (x - e200); e12 += 2 / 13.0 * (x - e12); e26 += 2 / 27.0 * (x - e26); m = e12 - e26; sg += .2 * (m - sg)
            t1 += 2 / 16.0 * (x - t1); t2 += 2 / 16.0 * (t1 - t2); p3 = t3; t3 += 2 / 16.0 * (t2 - t3); val d = x - c[k - 1]; val g = max(d, 0.0); val b = max(-d, 0.0); up += (g - up) / 14; dn += (b - dn) / 14; up7 += (g - up7) / 7; dn7 += (b - dn7) / 7
            val tr = max(h[k] - l[k], max(abs(h[k] - c[k - 1]), abs(l[k] - c[k - 1]))); atr += (tr - atr) / 14; atr50 += (tr - atr50) / 50; val um = h[k] - h[k - 1]; val dm = l[k - 1] - l[k]
            pdm += ((if (um > dm && um > 0) um else 0.0) - pdm) / 14; mdm += ((if (dm > um && dm > 0) dm else 0.0) - mdm) / 14; adx += (abs(pdm - mdm) / (pdm + mdm + z) - adx) / 14
            val mid = (h[k] + l[k]) / 2; val bu = mid + 3 * atr; val bl = mid - 3 * atr; if (bu < fu || c[k - 1] > fu) fu = bu; if (bl > fl || c[k - 1] < fl) fl = bl; if (sd == 1 && x < fl) sd = -1 else if (sd == -1 && x > fu) sd = 1
            ps += af * (ep - ps); if (pd == 1) { if (l[k] < ps) { pd = -1; ps = ep; ep = l[k]; af = .02 } else if (h[k] > ep) { ep = h[k]; af = min(af + .02, .2) } } else { if (h[k] > ps) { pd = 1; ps = ep; ep = h[k]; af = .02 } else if (l[k] < ep) { ep = l[k]; af = min(af + .02, .2) } }
            if (k >= 20) { w = (if (k >= 60) std(k) + z else std(k)) / atr; bwm = if (k == 20) w else bwm + 2 / 51.0 * (w - bwm) } }
        val a = atr + z; val s = DoubleArray(34); val u = DoubleArray(8); val x = c[i]
        s[0] = (up / (up + dn + z) - .5) * 4; s[1] = (up7 / (up7 + dn7 + z) - .5) * 4; val k3 = DoubleArray(3) { j -> val q = lo(i - j - 13, i - j); (c[i - j] - q) / (hi(i - j - 13, i - j) - q + z) - .5 }; s[2] = 2 * k3[0]; s[3] = 2 * (k3[0] - k3.average()); s[4] = (m - sg) / a; s[5] = m / a; s[6] = (pdm - mdm) / (pdm + mdm + z)
        val tp = DoubleArray(20) { (h[i - 19 + it] + l[i - 19 + it] + c[i - 19 + it]) / 3 }; val tm = tp.average(); s[7] = (tp[19] - tm) / (.015 * tp.sumOf { abs(it - tm) } / 20 + z) / 100
        var pf = 0.0; var nf = 0.0; for (j in i - 13..i) { val q1 = h[j] + l[j] + c[j]; val q0 = h[j - 1] + l[j - 1] + c[j - 1]; if (q1 > q0) pf += q1 * v[j] else if (q1 < q0) nf += q1 * v[j] }; s[8] = 2 * (pf / (pf + nf + z) - .5)
        var mu = 0.0; for (j in i - 19..i) mu += c[j]; mu /= 20; s[9] = (x - mu) / (std(i) + z) / 2; s[10] = (x - e9) / a; s[11] = (x - e21) / a; s[12] = (x - e50) / a / 2; s[13] = (x - e200) / a / 4
        val l20 = lo(i - 19, i); s[14] = 2 * ((x - l20) / (hi(i - 19, i) - l20 + z) - .5); val l55 = lo(i - 54, i); s[15] = 2 * ((x - l55) / (hi(i - 54, i) - l55 + z) - .5); s[16] = (x - c[i - 6]) / a / 2.5
        var cm = 0.0; var vs = 0.0; var ob = 0.0; var pv = 0.0; for (j in i - 19..i) { val r = h[j] - l[j]; cm += (if (r > 0) (2 * c[j] - h[j] - l[j]) / r else 0.0) * v[j]; vs += v[j]; ob += v[j] * (if (c[j] > c[j - 1]) 1 else if (c[j] < c[j - 1]) -1 else 0); pv += (h[j] + l[j] + c[j]) / 3 * v[j] }; vs += z; s[17] = 2 * cm / vs; s[18] = 2 * ob / vs
        var ih = 0; var il = 0; var mh = -1e300; var ml = 1e300; for (j in 0 until 26) { if (h[i - j] > mh) { mh = h[i - j]; ih = j }; if (l[i - j] < ml) { ml = l[i - j]; il = j } }; s[19] = (il - ih) / 25.0; s[20] = (t3 - p3) / a * 5; s[21] = sd.toDouble(); s[22] = (x - (if (sd == 1) fl else fu)) / a / 3
        val tk = (hi(i - 8, i) + lo(i - 8, i)) / 2; val kj = (hi(i - 25, i) + lo(i - 25, i)) / 2; s[23] = (tk - kj) / a; val e = i - 25; val sa = ((hi(i - 33, e) + lo(i - 33, e)) / 2 + (hi(i - 50, e) + lo(i - 50, e)) / 2) / 2; val b0 = max(0, i - 76); val sb = (hi(b0, e) + lo(b0, e)) / 2; s[24] = (x - (sa + sb) / 2) / a / 3
        s[25] = (x - pv / vs) / a; s[26] = (x - ps) / a / 2; var sx = 0.0; for (j in 0 until 20) sx += (j - 9.5) * c[i - 19 + j]; s[27] = sx / 665 * 20 / a / 3
        var vp = 0.0; var vm = 0.0; var trs = 0.0; for (j in i - 13..i) { vp += abs(h[j] - l[j - 1]); vm += abs(l[j] - h[j - 1]); trs += max(h[j] - l[j], max(abs(h[j] - c[j - 1]), abs(l[j] - c[j - 1]))) }; s[28] = 2 * (vp - vm) / (trs + z); s[29] = (x - o[i]) / a; s[30] = ((h[i] - max(o[i], x)) - (min(o[i], x) - l[i])) / a
        var du = 1e300; var dd = 1e300; var mxh = -1e300; var mnl = 1e300; for (j in i downTo i - 28) { if (j < i) { mxh = max(mxh, h[j + 1]); mnl = min(mnl, l[j + 1]) }; if (l[j - 2] > h[j] && mxh < l[j - 2]) du = min(du, (max(max(mxh, h[j]), x) - x) / a); if (h[j - 2] < l[j] && mnl > h[j - 2]) dd = min(dd, (x - min(min(mnl, l[j]), x)) / a) }
        val fup = if (du < 1e200) exp(-du / 2) else 0.0; val fdn = if (dd < 1e200) exp(-dd / 2) else 0.0; s[31] = fup - fdn; val ph = hi(i - 20, i - 1); val pl = lo(i - 20, i - 1); s[32] = (if (l[i] < pl && x > pl) 1.0 else 0.0) - (if (h[i] > ph && x < ph) 1.0 else 0.0)
        var k = 0; for (j in i downTo i - 7) { val q = if (c[j] > o[j]) 1 else if (c[j] < o[j]) -1 else 0; if (q == 0 || (k != 0 && q * k < 0)) break; k += q }; s[33] = k / 4.0
        u[0] = adx * 2 - .5; u[1] = ln(atr / atr50 + z); u[2] = ln(w / (bwm + z) + z); u[3] = (ln(trs / (hi(i - 13, i) - lo(i - 13, i) + z)) / ln(14.0) - .5) * 4; u[4] = ln(v[i] * 20 / vs + 1e-3); u[5] = fup + fdn; u[6] = ln((h[i] - l[i]) / a + .05); u[7] = ln(a / x) + 4.5
        return s to u
    }
}

/** 234 показники для ШІ на кінець останньої години: спершу 180 «дзеркальних», потім 54 інших. */
object Pokaznyky { const val S = 180; const val U = 54; private const val NO = Double.NaN
    private val HR = intArrayOf(1, 4, 12, 24, 72, 168, 336)
    /** Групи для пояснень на екрані. Рахуються за назвою показника. */
    val GROUPS = listOf("Індикатори", "Рух монети", "BTC, ETH і ринок", "Спот Binance", "Фандинг і премія", "Відкритий інтерес", "Лонги й шорти", "Страх і волатильність", "Режим ринку", "Торгові сесії", "Рівні й ліквідність", "Зони ліквідацій")
    private val REGIME = (Zony.S.take(10) + Zony.U.take(3)).toSet(); private val SESSION = (Zony.S.subList(10, 16) + Zony.U.subList(3, 11)).toSet(); private val LIQ = setOf("ліквідації 1%", "ліквідації 3%", "ліквідації 6%", "ліквідації поруч"); private val LEVEL = (Zony.S + Zony.U).toSet() - REGIME - SESSION - LIQ
    fun group(name: String): Int { val a = name.substringBefore(' '); return when { name in REGIME -> 8; name in SESSION -> 9; name in LEVEL -> 10; name in LIQ -> 11; name.endsWith("г") && a == "рух" -> 1; name.endsWith(" 1г") && a in IND || name.endsWith(" 4г") && a in IND || name.endsWith(" 1д") -> 0; a in setOf("BTC", "ETH", "ринок", "відносно", "зв'язок") -> 2; a.startsWith("спот") -> 3; a in setOf("премія", "фандинг") -> 4; a.startsWith("OI") -> 5; a in setOf("топ-рахунки", "топ-позиції", "натовп", "тейкери") -> 6; a in setOf("DVOL", "страх/жадібність", "волатильність") -> 7; else -> -1 } }
    private val IS = "rsi14 rsi7 stoch stochd macdh macd di cci mfi bb ema9 ema21 ema50 ema200 don20 don55 roc6 cmf obv aroon trix stdir stdist tenkij cloud vwap psar slope vortex body wick fvg sweep streak".split(" "); private val IU = "adx atrr bbw chop volr fvgs rng atrp".split(" "); private val IND = (IS + IU).toSet()
    val NAMES: List<String> = listOf("1г", "4г", "1д").flatMap { t -> IS.map { "$it $t" } } + HR.map { "рух ${it}г" } + listOf(1, 4, 24, 72).flatMap { listOf("BTC ${it}г", "ETH ${it}г", "ринок ${it}г") } + listOf(4, 24, 72, 168).map { "відносно ринку ${it}г" } + listOf(1, 4, 24).map { "спот-дельта ${it}г" } + listOf("премія", "премія 24г", "премія зміна", "фандинг", "фандинг 3д") + listOf(1, 4, 24, 72).map { "OI×рух ${it}г" } +
        listOf("топ-рахунки", "топ-позиції", "натовп").flatMap { listOf("$it рівень", "$it 4г", "$it 24г") } + listOf("тейкери 1г", "тейкери 4г", "страх/жадібність", "страх/жадібність 7д") + Zony.S + listOf("1г", "4г", "1д").flatMap { t -> IU.map { "$it $t" } } + listOf("волатильність BTC", "волатильність монети", "волатильність зараз/звична", "зв'язок з BTC", "год sin", "год cos", "день sin", "день cos", "спот обсяг", "спот/ферч", "OI 1г", "OI 4г", "OI 24г", "OI 72г", "DVOL", "DVOL 24г") + Zony.U
    private fun DoubleArray.back(k: Int) = getOrElse(size - 1 - k) { NO }
    private fun dif(x: DoubleArray, k: Int) = x.back(0) - x.back(k)
    /** Зважене середнє (pandas ewm, adjust) на позиції end. */
    private fun ewm(x: DoubleArray, span: Int, least: Int, end: Int = x.size - 1): Double { val a = 1 - 2.0 / (span + 1); var s = 0.0; var w = 0.0; var c = 0; for (i in 0..end) { s *= a; w *= a; if (!x[i].isNaN()) { s += x[i]; w += 1; c++ } }; return if (c >= least) s / w else NO }
    private fun zs(x: DoubleArray): Double { val a = 1 - 2.0 / 401; var s = 0.0; var q = 0.0; var w = 0.0; var w2 = 0.0; var c = 0; val sh = x.lastOrNull { !it.isNaN() } ?: return NO; for (y in x) { s *= a; q *= a; w *= a; w2 *= a * a; if (!y.isNaN()) { val d = y - sh; s += d; q += d * d; w += 1; w2 += 1; c++ } }; if (c < 200 || x.back(0).isNaN()) return NO; val m = s / w; return (x.back(0) - sh - m) / (sqrt(max(0.0, (q / w - m * m) * w * w / (w * w - w2))) + 1e-9) }
    private fun sum(x: DoubleArray, k: Int, e: Int = x.size - 1): Double { if (e - k + 1 < 0) return NO; var s = 0.0; for (i in e - k + 1..e) s += x[i]; return s }
    private fun mean(x: DoubleArray, k: Int, least: Int): Double { var s = 0.0; var c = 0; for (i in max(0, x.size - k) until x.size) if (!x[i].isNaN()) { s += x[i]; c++ }; return if (c >= least) s / c else NO }
    private fun recent(x: DoubleArray, limit: Int): Double { for (k in 0..limit) { val v = x.back(k); if (!v.isNaN()) return v }; return NO }

    /** Дані, спільні для всіх монет. */
    class Market(val f: Feed) { internal val lc = Array(f.coins.size) { i -> DoubleArray(f.n) { ln(f.coins[i].c[it]) } }; internal val r = Array(lc.size) { i -> DoubleArray(f.n) { if (it == 0) NO else lc[i][it] - lc[i][it - 1] } }
        internal val sq = Array(lc.size) { i -> DoubleArray(f.n) { r[i][it] * r[i][it] } }; internal val sh = DoubleArray(lc.size) { sqrt(ewm(sq[it], 400, 200, f.n - 2)) }; internal val sg = DoubleArray(lc.size) { sqrt(ewm(sq[it], 400, 200)) }
        internal val ret = Array(HR.size) { k -> DoubleArray(lc.size) { i -> dif(lc[i], HR[k]) / (sh[i] * sqrt(HR[k].toDouble())) } }; internal val mk = DoubleArray(HR.size) { k -> ret[k].filter { !it.isNaN() }.let { if (it.isEmpty()) NO else it.average() } }
        /** Частка монет, що стоять вище своєї 50-денної середньої: від −1 до +1. */
        val width = f.coins.mapNotNull { w -> val m = w.days.mean(50, 30); val c = w.c.back(0); if (m.isNaN() || c.isNaN()) null else if (c > m) 1.0 else -1.0 }.let { if (it.isEmpty()) NO else it.average() }
        fun ready(i: Int) = !sg[i].isNaN() && !f.coins[i].c.back(0).isNaN()
        /** Звичний рух монети за 4 години (частка ціни). */
        fun sigma(i: Int) = sg[i] * 2 }
    fun of(mk: Market, i: Int): FloatArray { val f = mk.f; val w = f.coins[i]; val s = ArrayList<Double>(S); val u = ArrayList<Double>(U); val n = f.n; val R = { h: Int, j: Int -> mk.ret[HR.indexOf(h)][j] }; val M = { h: Int -> mk.mk[HR.indexOf(h)] }
        val from = w.c.indexOfFirst { !it.isNaN() }.coerceAtLeast(0); val us = ArrayList<DoubleArray>()
        for (q in intArrayOf(1, 4, 24)) { val m = (n - from) / q; val a = n - m * q; val x = if (m < 61) null else Indykatory.of(DoubleArray(m) { w.o[a + it * q] }, DoubleArray(m) { k -> (0 until q).maxOf { w.h[a + k * q + it] } }, DoubleArray(m) { k -> (0 until q).minOf { w.l[a + k * q + it] } }, DoubleArray(m) { w.c[a + it * q + q - 1] }, DoubleArray(m) { k -> var t = 0.0; for (z in 0 until q) t += w.v[a + k * q + z]; t })
            if (x != null) x.first.forEach { s += it } else repeat(34) { s += NO }; us += x?.second ?: DoubleArray(8) { NO } }
        s[34 * 2 + 13] = 0.0                                    // EMA200 на днях: у телефоні замало історії, тож ШІ вчився без неї
        for (h in HR) s += R(h, i); for (h in intArrayOf(1, 4, 24, 72)) { s += R(h, 0); s += R(h, 1); s += M(h) }; for (h in intArrayOf(4, 24, 72, 168)) s += R(h, i) - M(h)
        for (x in us) x.forEach { u += it }; u += ln(mk.sh[0]) + 5; u += ln(mk.sh[i]) + 5; u += ln(sqrt(sum(mk.sq[i], 24) / 24) / mk.sh[i]); u += if (i == 0) 1.0 else corr(mk.r[i], mk.r[0])
        val t = f.h0 + n; val hr = t % 24; val dw = (t / 24 + 4) % 7; u += sin(hr * Math.PI / 12); u += cos(hr * Math.PI / 12); u += sin(dw * 2 * Math.PI / 7); u += cos(dw * 2 * Math.PI / 7)
        val sd = DoubleArray(n) { 2 * w.spotBuy[it] - w.spotV[it] }; for (h in intArrayOf(1, 4, 24)) s += 5 * (sum(sd, h) / (sum(w.spotV, h) + 1e-9)); u += ln(sum(w.spotV, 4) / (4 * ewm(w.spotV, 400, 200, n - 2)) + 1e-2); u += zs(DoubleArray(n) { ln((sum(w.spotV, 24, it) + 1) / (sum(w.v, 24, it) + 1)) })
        val pr = DoubleArray(n) { ((w.mark[it] / w.index[it] - 1) * 1e4).let { x -> if (x.isNaN()) x else x.coerceIn(-60.0, 60.0) } }; val p24 = mean(pr, 24, 12); s += pr.back(0) / 10; s += p24 / 10; s += (pr.back(0) - p24) / 10
        val fr = recent(w.fund, 24); val settled = w.fund.filter { !it.isNaN() }.takeLast(9); val f3 = if (settled.size >= 3 && !fr.isNaN()) settled.average() else NO; for (x in doubleArrayOf(fr, f3)) s += if (x.isNaN()) NO else (x - 1).coerceIn(-15.0, 15.0) / 3
        val oi = w.met[0]; val so = sqrt(ewm(DoubleArray(n) { if (it == 0) NO else (oi[it] - oi[it - 1]).let { d -> d * d } }, 400, 100, n - 2)); for (h in intArrayOf(1, 4, 24, 72)) { val x = dif(oi, h) / (so * sqrt(h.toDouble())); val y = if (x.isNaN()) NO else x.coerceIn(-6.0, 6.0); u += y; s += y * (if (R(h, i).isNaN()) NO else R(h, i).coerceIn(-2.0, 2.0)) }
        for (j in 1..3) { val x = w.met[j]; s += zs(x); s += dif(x, 4) * 10; s += dif(x, 24) * 5 }; s += w.met[4].back(0) * 3; s += mean(w.met[4], 4, 2) * 5
        val dv = ln(recent(f.dvol, 6)); u += dv - 4; u += (dv - ln(recent(f.dvol.copyOf(max(1, n - 24)), 6))) * 10; s += (f.fear.back(0) - 50) / 25; s += dif(f.fear, 168) / 25
        val zz = Zony.of(w, f.coins[0], w.days, f.coins[0].days, f.h0, mk.sg[i], mk.width); zz.first.forEach { s += it }; zz.second.forEach { u += it }
        check(s.size == S && u.size == U); return FloatArray(S + U) { k -> val x = if (k < S) s[k] else u[k - S]; if (x.isNaN()) 0f else x.coerceIn(-8.0, 8.0).toFloat() }
    }
    private fun corr(a: DoubleArray, b: DoubleArray): Double { var c = 0; var sa = 0.0; var sb = 0.0; val n = a.size; for (i in max(0, n - 168) until n) if (!a[i].isNaN() && !b[i].isNaN()) { c++; sa += a[i]; sb += b[i] }; if (c < 100) return NO; sa /= c; sb /= c; var x = 0.0; var y = 0.0; var z = 0.0; for (i in max(0, n - 168) until n) if (!a[i].isNaN() && !b[i].isNaN()) { x += (a[i] - sa) * (b[i] - sb); y += (a[i] - sa) * (a[i] - sa); z += (b[i] - sb) * (b[i] - sb) }; return x / sqrt(y * z) }
}
