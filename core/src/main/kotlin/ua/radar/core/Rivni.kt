package ua.radar.core

import java.time.Instant
import java.time.LocalDate
import java.time.ZoneOffset

/** Максимуми й мінімуми минулих завершених дня, тижня, місяця й року (UTC). */
object Rivni { fun of(days: List<Candle>): List<Pair<String, Double>> { val now = days.lastOrNull() ?: return emptyList(); val d = { c: Candle -> Instant.ofEpochSecond(c.t).atZone(ZoneOffset.UTC).toLocalDate() }; val t = d(now); val out = ArrayList<Pair<String, Double>>()
        val add = { n: String, a: LocalDate, b: LocalDate -> val x = days.filter { val q = d(it); q >= a && q < b }; if (x.isNotEmpty() && d(days[0]) <= a.plusDays(1)) { out += "Макс. $n" to x.maxOf { it.h }; out += "Мін. $n" to x.minOf { it.l } } }
        add("дня", t.minusDays(1), t); val w = t.minusDays((t.dayOfWeek.value - 1).toLong()); add("тижня", w.minusDays(7), w); val m = t.withDayOfMonth(1); add("місяця", m.minusMonths(1), m); val y = t.withDayOfYear(1); add("року", y.minusYears(1), y); return out } }
