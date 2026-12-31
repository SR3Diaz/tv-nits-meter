// AGP e Kotlin integrato: docs/adr/0009-dipendenze-v0.md
plugins {
    id("com.android.application") version "9.5.3"
}

android {
    namespace = "io.github.sr3diaz.tvnitsmeter.v0capture"
    compileSdk = 36

    defaultConfig {
        applicationId = "io.github.sr3diaz.tvnitsmeter.v0capture"
        minSdk = 29
        targetSdk = 36
        versionCode = 1
        versionName = "v0"
    }
}
