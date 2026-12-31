plugins {
    alias(libs.plugins.kotlin.jvm)
    alias(libs.plugins.kover)
    alias(libs.plugins.kotlin.serialization)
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
    implementation(libs.kotlinx.serialization.json)
    testImplementation(platform(libs.junit.bom))
    testImplementation(libs.junit.jupiter)
    testRuntimeOnly(libs.junit.platform.launcher)
}

tasks.test {
    useJUnitPlatform()
    // PqTest e ManifestTest leggono la tabella dorata e il manifest da ../patterns/: se cambia, i test si rifanno
    inputs.file("../patterns/pq_golden.csv")
    inputs.file("../patterns/manifest.json")
}

// Confronto con gli script su tutte le catture in out/: solo sul PC, le catture non sono nel repository (RealCaptures.kt)
tasks.register<JavaExec>("realCaptures") {
    classpath = sourceSets.test.get().runtimeClasspath
    mainClass = "io.github.sr3diaz.tvnitsmeter.core.RealCapturesKt"
    args("../out")
}

kover {
    reports {
        verify {
            rule {
                minBound(90)
            }
        }
    }
}
