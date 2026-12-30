package ua.radar.skalp

import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancelChildren
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import okhttp3.WebSocket
import ua.radar.core.Book
import ua.radar.core.Footprint
import ua.radar.core.Gone
import ua.radar.core.Ice
import ua.radar.core.Stakan
import ua.radar.core.Wall

/** Усе, що видно в стакані зараз. cost — вхід і вихід за ринком на розмір угоди, частка ціни. */
data class Depth(val coin: String, val at: Long, val book: Book, val walls: List<Wall>, val gone: List<Gone>, val ices: List<Ice>, val near: Double, val far: Double, val print: Footprint?)

/** Живий стакан і стрічка угод однієї монети. Працює, лише поки відкрито вкладку «Стакан». */
class Potik(private val size: (String) -> Double?) { val depth = MutableStateFlow<Depth?>(null); private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO); private var ws: WebSocket? = null
    @Synchronized fun watch(coin: String) { stop(); depth.value = null; val s = Stakan(); var f: Footprint? = null
        scope.launch { while (isActive) { val k = size(coin); if (k != null) Net.depth(coin, k)?.let { b -> val t = System.currentTimeMillis() / 1000; s.on(t, b); depth.value = Depth(coin, t, b, s.walls, s.gone, s.ices, s.skew(.002), s.skew(.01), f) }; delay(1000) } }
        scope.launch { while (isActive) { if (ws == null) ws = Net.tape(coin, { t, p, v, buy -> val u = (size(coin) ?: 0.0) * v * p; if (u > 0) { s.deal(t, p, u, buy); val x = f ?: Footprint(p).also { f = it }; synchronized(x) { x.add(t, p, u, buy) } } }) { dead -> if (ws === dead) ws = null }; delay(3000) } } }
    @Synchronized fun stop() { scope.coroutineContext[Job]?.cancelChildren(); ws?.cancel(); ws = null }
}
