package ua.radar.skalp

import android.content.Context
import kotlinx.coroutines.flow.MutableStateFlow

data class Settings(val sound: Boolean = true, val vibrate: Boolean = true)

class Store(ctx: Context) { private val sp = ctx.getSharedPreferences("skalp", Context.MODE_PRIVATE)
    val settings = MutableStateFlow(Settings(sp.getBoolean("snd", true), sp.getBoolean("vib", true)))
    fun save(s: Settings) { settings.value = s; sp.edit().putBoolean("snd", s.sound).putBoolean("vib", s.vibrate).apply() }
    var widgetX: Int get() = sp.getInt("wx", 24); set(v) = sp.edit().putInt("wx", v).apply()
    var widgetY: Int get() = sp.getInt("wy", 320); set(v) = sp.edit().putInt("wy", v).apply()
    var widgetOn: Boolean get() = sp.getBoolean("won", false); set(v) = sp.edit().putBoolean("won", v).apply()
}
