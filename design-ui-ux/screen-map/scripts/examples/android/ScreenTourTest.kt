// Sketch of the Android tour (Compose UI test + UiAutomator). Same rules as the iOS tour: asserts nothing, logs
// "TOUR SKIP: name - detail", one test per area with a fresh launch, a STACK of open screens for the manifest.
// Needs: androidx.compose.ui:ui-test-junit4, androidx.test.uiautomator. Write PNGs to the dir passed as the
// instrumentation argument screenTourDir (the runner pulls it). Replace tags and the seed with the app's own.
package tour

import android.os.Bundle
import android.util.Log
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.*
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.uiautomator.UiDevice
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import java.io.File

class ScreenTourTest {
    @get:Rule val rule = createAndroidComposeRule<MainActivity>()   // replace MainActivity
    private val args: Bundle = InstrumentationRegistry.getArguments()
    private val outDir: File? = args.getString("screenTourDir")?.let { File(it) }
    private val device = UiDevice.getInstance(InstrumentationRegistry.getInstrumentation())
    private var next = 1
    private val open = mutableListOf<String>()   // the stack
    private var via: String? = null

    @Before fun setUp() { assumeTrue("set screenTourDir", outDir != null); outDir!!.mkdirs(); open.clear(); via = null }

    @Test fun test01Home() {
        capture("home", marker = "home.screen")
        go("home.search", "home-search", marker = "search.screen")
        leave()
        go("home.profile", "home-profile")
    }

    private fun skip(name: String, detail: String) = Log.i("TOUR", "TOUR SKIP: $name - $detail").also { println("TOUR SKIP: $name - $detail") }

    private fun go(tag: String, name: String, marker: String? = null) {
        val node = rule.onNodeWithTag(tag)
        if (runCatching { node.assertExists() }.isFailure) { skip(name, "$tag not found"); open += name; return }
        node.performScrollTo().performClick(); via = tag
        capture(name, marker)
    }

    private fun capture(name: String, marker: String? = null) {
        if (marker != null && runCatching { rule.waitUntil(6000) { rule.onAllNodesWithTag(marker).fetchSemanticsNodes().isNotEmpty() } }.isFailure) {
            skip(name, "$marker not on screen"); open += name; return
        }
        Thread.sleep(800)
        val n = "%02d".format(next++)
        device.takeScreenshot(File(outDir, "$n-$name.png"))
        val from = open.lastOrNull()
        val line = buildString { append("""{"n":"$n","name":"$name"""");
            if (from != null) append(""","from":"$from""""); if (via != null) append(""","via":"$via""""); append("}") }
        File(outDir, "manifest.jsonl").appendText(line + "\n")
        open += name; via = null
    }

    /** Back/close/dismiss: pops the stack (never below one). */
    private fun leave() { if (open.size > 1) open.removeLast(); device.pressBack() }
}
