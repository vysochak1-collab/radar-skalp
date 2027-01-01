plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

android {
    namespace = "ua.radar.skalp"
    compileSdk = 35
    defaultConfig {
        applicationId = "ua.radar.skalp"
        minSdk = 26
        targetSdk = 35
        versionCode = 16
        versionName = "2.4"

    }
    // Постійний ключ: завдяки йому оновлення ставляться поверх. У репозиторії його немає: лежить поруч у kliuch.jks (пароль у kliuch.properties) або приходить із секретів GitHub Actions.
    val pass = System.getenv("KLIUCH_PAROL")?.takeIf { it.isNotEmpty() } ?: rootProject.file("kliuch.properties").takeIf { it.exists() }?.let { f -> f.readLines().firstOrNull { it.startsWith("parol=") }?.substringAfter("=")?.trim() }
    val own = if (pass != null && rootProject.file("kliuch.jks").exists()) signingConfigs.create("own") { storeFile = rootProject.file("kliuch.jks"); storePassword = pass; keyAlias = "radar"; keyPassword = pass } else signingConfigs.getByName("debug")
    buildTypes {
        release { isMinifyEnabled = false; signingConfig = own }
        debug { signingConfig = own }
    }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17" }
    buildFeatures { compose = true }
    testOptions { unitTests { isIncludeAndroidResources = true; all { it.maxHeapSize = "2g"; it.systemProperty("robolectric.graphicsMode", "NATIVE") } } }
    lint { disable += setOf("BatteryLife", "QueryAllPackagesPermission") }
}

dependencies {
    implementation(project(":core"))
    implementation(platform("androidx.compose:compose-bom:2024.12.01"))
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.8.7")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.9.0")
    implementation("com.squareup.okhttp3:okhttp:4.12.0")
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.robolectric:robolectric:4.14.1")
    testImplementation("androidx.compose.ui:ui-test-junit4")
    debugImplementation("androidx.compose.ui:ui-test-manifest")
}
