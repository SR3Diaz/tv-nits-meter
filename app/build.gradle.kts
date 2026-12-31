// Plugin Android con il Kotlin integrato e controlli di Lint spenti: docs/adr/0008-app-android-e-lint.md
plugins {
    alias(libs.plugins.android.application)
}

android {
    namespace = "io.github.sr3diaz.tvnitsmeter.app"
    compileSdk = 37

    defaultConfig {
        applicationId = "io.github.sr3diaz.tvnitsmeter"
        minSdk = 29
        targetSdk = 37
        versionCode = 2
        versionName = "0.9.0-beta"
    }

    lint {
        warningsAsErrors = true
        abortOnError = true
        // Solo i controlli che confrontano le versioni con i repository in rete (ADR 0008)
        disable += setOf("GradleDependency", "AndroidGradlePluginVersion")
    }
}

kotlin {
    jvmToolchain(21)
    compilerOptions {
        allWarningsAsErrors = true
    }
}

dependencyLocking {
    lockAllConfigurations()
}

dependencies {
    implementation(project(":core"))
    // Librerie dello strumento Lint con vulnerabilità note (osv-scanner): non entrano nell'APK (ADR 0017).
    constraints {
        add("androidLintTool", "com.google.guava:guava:33.7.2-jre") { because("GHSA-xxph-c9ww-hj94") }
        add("androidLintTool", "org.apache.commons:commons-lang3:3.18.0") { because("GHSA-j288-q9x7-2f5v") }
        add("androidLintTool", "org.apache.httpcomponents:httpclient:4.5.13") { because("GHSA-7r82-7xv7-xcpj") }
        add("androidLintTool", "org.bouncycastle:bcpkix-jdk18on:1.85") { because("GHSA-wg6q-6289-32hp") }
        add("androidLintTool", "org.bouncycastle:bcprov-jdk18on:1.85") { because("GHSA-9pwp-9qqc-pr26, GHSA-qp49-qgx5-5m26") }
    }
}

// Il manifest delle sequenze entra negli asset a ogni build: una sola fonte, patterns/manifest.json (design, file 19).
abstract class CopyManifest : DefaultTask() {
    @get:InputFile
    abstract val source: RegularFileProperty

    @get:OutputDirectory
    abstract val outputDir: DirectoryProperty

    @TaskAction
    fun copy() {
        source.get().asFile.copyTo(outputDir.file("manifest.json").get().asFile, overwrite = true)
    }
}

val copyManifest = tasks.register<CopyManifest>("copyManifest") {
    source = rootProject.layout.projectDirectory.file("patterns/manifest.json")
}

androidComponents.onVariants { variant ->
    variant.sources.assets?.addGeneratedSourceDirectory(copyManifest, CopyManifest::outputDir)
}
