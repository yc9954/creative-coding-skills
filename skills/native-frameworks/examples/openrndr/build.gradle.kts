// Minimal OPENRNDR 0.5.0 project (Kotlin/JVM). Run: gradle run --args="out.png 7"
// Linux x64 natives only; for macOS/Windows swap the classifier (natives-macos-arm64, natives-windows).
plugins {
    kotlin("jvm") version "2.4.21"
    application
}

repositories { mavenCentral() }

val openrndrVersion = "0.5.0"
val lwjglVersion = "3.4.3"          // the version openrndr-application-glfw 0.5.0 depends on
val lwjglNatives = "natives-linux"

dependencies {
    implementation("org.openrndr:openrndr-application-glfw:$openrndrVersion")
    implementation("org.openrndr:openrndr-application:$openrndrVersion")
    implementation("org.openrndr:openrndr-draw:$openrndrVersion")
    implementation("org.openrndr:openrndr-math:$openrndrVersion")
    implementation("org.openrndr:openrndr-shape:$openrndrVersion")
    // every LWJGL module on the runtime classpath needs its native jar (gradle dependencies shows the list)
    for (m in listOf("lwjgl", "lwjgl-glfw", "lwjgl-jemalloc", "lwjgl-opengl", "lwjgl-opengles", "lwjgl-stb", "lwjgl-tinyexr")) {
        runtimeOnly("org.lwjgl:$m:$lwjglVersion:$lwjglNatives")
    }
    runtimeOnly("org.slf4j:slf4j-simple:2.0.17")
}

kotlin { jvmToolchain(21) }

application { mainClass.set("OrbitsKt") }
