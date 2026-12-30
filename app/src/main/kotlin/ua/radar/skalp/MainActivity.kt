package ua.radar.skalp

import android.Manifest
import android.annotation.SuppressLint
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.PowerManager
import android.provider.Settings.ACTION_MANAGE_OVERLAY_PERMISSION
import android.provider.Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS
import android.provider.Settings.canDrawOverlays
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.runtime.LaunchedEffect

class MainActivity : ComponentActivity() {
    override fun onCreate(b: Bundle?) {
        enableEdgeToEdge(SystemBarStyle.dark(0), SystemBarStyle.dark(0)); super.onCreate(b)
        setContent {
            val ask = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) {}
            LaunchedEffect(Unit) { if (Build.VERSION.SDK_INT >= 33) ask.launch(Manifest.permission.POST_NOTIFICATIONS) }
            RadarApp(mind)
        }
    }
    override fun onStart() { super.onStart(); mind.acquire(); onovlennia.quiet() }
    override fun onStop() { mind.release(); potik.stop(); super.onStop() }
}
/** Вмикає віджет і одразу відкриває MEXC. Без дозволу веде на потрібний екран налаштувань. */
fun Context.widgetAndMexc() { if (!canDrawOverlays(this)) { askOverlay(); return }; RadarService.showWidget(this); openMexc(mind.book.state.value.deals.firstOrNull()?.p?.coin ?: "BTC") }
fun Context.askOverlay() = startActivity(Intent(ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
fun Context.batteryFree() = getSystemService(PowerManager::class.java).isIgnoringBatteryOptimizations(packageName)
@SuppressLint("BatteryLife")
fun Context.askBattery() { runCatching { startActivity(Intent(ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse("package:$packageName")).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) } }
