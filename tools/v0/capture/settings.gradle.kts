// Progetto separato e usa e getta (design, file 15): non entra nel build principale né in CI.
// Si compila con il wrapper della radice: .\gradlew -p tools/v0/capture assembleDebug
pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode = RepositoriesMode.FAIL_ON_PROJECT_REPOS
    repositories {
        google()
        mavenCentral()
    }
}

rootProject.name = "v0-capture"
