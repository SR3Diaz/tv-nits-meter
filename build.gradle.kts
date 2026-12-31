// Plugin dichiarati qui una volta sola, applicati nei moduli. Versioni in gradle/libs.versions.toml (ADR 0005).
// Anche le librerie dei plugin hanno il lockfile (buildscript-gradle.lockfile), così osv-scanner le vede.
buildscript {
    configurations.classpath {
        resolutionStrategy.activateDependencyLocking()
    }
    // Librerie di AGP con vulnerabilità note (osv-scanner): solo strumenti di build, non entrano nell'APK (ADR 0017).
    dependencies {
        constraints {
            classpath("com.google.guava:guava:33.7.2-jre") { because("GHSA-xxph-c9ww-hj94") }
            classpath("org.apache.commons:commons-lang3:3.18.0") { because("GHSA-j288-q9x7-2f5v") }
            classpath("org.bitbucket.b_c:jose4j:0.9.6") { because("GHSA-3677-xxcr-wjqv") }
            classpath("org.bouncycastle:bcpkix-jdk18on:1.85") { because("GHSA-wg6q-6289-32hp") }
            classpath("org.bouncycastle:bcprov-jdk18on:1.85") { because("GHSA-9pwp-9qqc-pr26, GHSA-qp49-qgx5-5m26") }
            classpath("org.freemarker:freemarker:2.3.35") { because("GHSA-27j2-h3m2-8237") }
            classpath("org.jdom:jdom2:2.0.6.1") { because("GHSA-2363-cqg2-863c") }
        }
    }
}

plugins {
    alias(libs.plugins.android.application) apply false
    alias(libs.plugins.kotlin.jvm) apply false
    alias(libs.plugins.kover) apply false
    alias(libs.plugins.kotlin.serialization) apply false
}
