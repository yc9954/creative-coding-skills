// OPENRNDR sketch: seeded "orbit trails". Particles circle a few attractors; each trail is one contour,
// drawn in one batch with a shade style that tints by position. Renders once into an offscreen render
// target, saves a PNG and exits, so it runs headless (xvfb) as well as in a window.
// Usage: gradle run --args="out.png [seed] [steps]"
import org.openrndr.application
import org.openrndr.color.ColorRGBa
import org.openrndr.draw.*
import org.openrndr.math.Vector2
import org.openrndr.shape.ShapeContour
import org.openrndr.shape.contour
import java.io.File
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin
import kotlin.random.Random

fun main(args: Array<String>) {
    val out = File(args.getOrElse(0) { "orbits.png" })
    val seed = args.getOrElse(1) { "7" }.toInt()
    val steps = args.getOrElse(2) { "260" }.toInt()

    application {
        configure {
            width = 900; height = 900
            title = "orbits"
        }
        program {
            val rnd = Random(seed)
            val c = Vector2(width / 2.0, height / 2.0)
            // attractors on a ring, each with its own pull and spin
            val attractors = List(4) { i ->
                val a = i * 2 * PI / 4 + rnd.nextDouble(-0.3, 0.3)
                Triple(c + Vector2(cos(a), sin(a)) * rnd.nextDouble(120.0, 230.0), rnd.nextDouble(0.6, 1.4), if (i % 2 == 0) 1.0 else -1.0)
            }
            fun trail(start: Vector2): ShapeContour {
                var p = start
                var v = (p - c).normalized.perpendicular() * 2.4   // start on a tangent so trails orbit
                return contour {
                    moveTo(p)
                    repeat(steps) {
                        var f = Vector2.ZERO
                        for ((q, m, spin) in attractors) {
                            val d = q - p
                            val r2 = d.squaredLength + 900.0
                            f += d * (m * 40.0 / r2) + d.perpendicular() * (spin * m * 28.0 / r2)
                        }
                        v = (v + f) * 0.96
                        p += v
                        continueTo(p)
                    }
                }
            }
            val trails = List(420) {
                val a = rnd.nextDouble(0.0, 2 * PI)
                trail(c + Vector2(cos(a), sin(a)) * rnd.nextDouble(60.0, 420.0))
            }

            val rt = renderTarget(width, height) {
                colorBuffer()
                depthBuffer()
            }
            drawer.isolatedWithTarget(rt) {
                clear(ColorRGBa.fromHex("#0b0b14"))
                fill = null
                strokeWeight = 0.8
                stroke = ColorRGBa.WHITE.opacify(0.16)
                // tint each fragment by its position: GLSL inside OPENRNDR's shade style hooks
                shadeStyle = shadeStyle {
                    parameter("size", Vector2(width.toDouble(), height.toDouble()))
                    fragmentTransform = """
                        vec2 q = v_viewPosition.xy / p_size;
                        vec3 a = vec3(1.0, 0.50, 0.30), b = vec3(0.30, 0.65, 1.0);
                        x_stroke.rgb = mix(a, b, clamp(q.x * 0.9 + q.y * 0.3 - 0.1, 0.0, 1.0));
                    """.trimIndent()
                }
                contours(trails)
                shadeStyle = null
                fill = ColorRGBa.fromHex("#f4efe6")
                stroke = null
                circles(attractors.map { it.first }, 4.0)
            }
            out.absoluteFile.parentFile?.mkdirs()
            rt.colorBuffer(0).saveToFile(out, async = false)
            println("openrndr: wrote ${out.path} (${width}x$height, seed $seed, ${trails.size} trails x $steps steps)")
            application.exit()
        }
    }
}
