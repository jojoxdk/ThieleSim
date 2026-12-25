<p align="center"><img width="420" src="docs/images/thielesim.png" alt="ThieleSim"></p>

<h2 align="center"><a href="https://github.com/jojoxdk/ThieleSim/releases/download/v1/ThieleSim-v1-Windows-x64.zip">Download ThieleSim v1 for Windows x64</a></h2>
<p align="center">Extract the ZIP and open <code>ThieleSim.exe</code>.</p>

<p align="center"><a href="docs/images/workbench.jpg"><img src="docs/images/workbench.jpg" width="100%" alt="Receiver workbench with the W3 and two passive radiators"></a></p>

It’s a speaker destruction sandbox that doesn’t take itself too seriously. Crank the amp until the voice coil unwinds, rip a driver out of its cabinet, or put a baseball through a woofer. Hit **Repair** and do it all again.

<p align="center"><a href="docs/images/through-cabinet.jpg"><img src="docs/images/through-cabinet.jpg" width="100%" alt="Baseball exiting the splintered cabinet behind the passive radiator"></a></p>

<p align="center"><a href="docs/images/baseball.jpg"><img src="docs/images/baseball.jpg" width="49%" alt="Baseball hitting Overkill 3"></a> <a href="docs/images/radiator.jpg"><img src="docs/images/radiator.jpg" width="49%" alt="Passive radiator pushed out after impact"></a></p>

<p align="center"><a href="docs/images/corner-impact.jpg"><img src="docs/images/corner-impact.jpg" width="49%" alt="Baseball splitting a cabinet corner"></a> <a href="docs/images/baffle.jpg"><img src="docs/images/baffle.jpg" width="49%" alt="Baffle torn away from the cabinet"></a></p>

<p align="center"><a href="docs/images/torn-cone.jpg"><img src="docs/images/torn-cone.jpg" width="100%" alt="Paper cone pulled open around the dust cap"></a></p>

<p align="center"><a href="docs/images/cone-fold.jpg"><img src="docs/images/cone-fold.jpg" width="49%" alt="Paper folded away from the spider"></a> <a href="docs/images/radio.jpg"><img src="docs/images/radio.jpg" width="49%" alt="Paper fragments flying through the radio grille"></a></p>

<p align="center"><a href="docs/images/sparks.jpg"><img src="docs/images/sparks.jpg" width="49%" alt="Sparks at the pulled rim"></a> <a href="docs/images/separated.jpg"><img src="docs/images/separated.jpg" width="49%" alt="Basket pulled clear of the baffle"></a></p>

<p align="center"><a href="docs/images/winding.jpg"><img src="docs/images/winding.jpg" width="49%" alt="Copper winding and braided leads"></a> <a href="docs/images/spider.jpg"><img src="docs/images/spider.jpg" width="49%" alt="Corrugated spider on the former"></a></p>

<p align="center"><a href="docs/images/pole-cut.jpg"><img src="docs/images/pole-cut.jpg" width="49%" alt="Pole piece cutaway"></a> <a href="docs/images/gap.jpg"><img src="docs/images/gap.jpg" width="49%" alt="Section through the magnetic gap"></a></p>

![Loose copper turns in the pole cut with rear inset](docs/images/coil-unwound.png)

<p align="center"><a href="docs/images/spider-tear.jpg"><img src="docs/images/spider-tear.jpg" width="49%" alt="Distorted spider under load"></a> <a href="docs/images/ignition.jpg"><img src="docs/images/ignition.jpg" width="49%" alt="Spider and former on fire"></a></p>

<p align="center"><a href="docs/images/loose-turns.jpg"><img src="docs/images/loose-turns.jpg" width="49%" alt="Unraveling copper winding"></a> <a href="docs/images/burnout.jpg"><img src="docs/images/burnout.jpg" width="49%" alt="Smoke over the exposed motor"></a></p>

<p align="center"><a href="docs/images/burning.jpg"><img src="docs/images/burning.jpg" width="49%" alt="Burning paper diaphragm"></a> <a href="docs/images/burned.jpg"><img src="docs/images/burned.jpg" width="49%" alt="Burned remnants around the driver"></a></p>

<p align="center"><a href="docs/images/twin-impact.jpg"><img src="docs/images/twin-impact.jpg" width="49%" alt="Baseball lodged in the side woofer"></a> <a href="docs/images/combo-impact.jpg"><img src="docs/images/combo-impact.jpg" width="49%" alt="Baseball tearing the guitar combo grille"></a></p>

You can also get some useful work done. Enter Thiele–Small parameters, compare box volumes and port tuning, or bake a virtual microphone recording for playback. Treat the results as estimates and check them against measurements before you build.

<p align="center"><a href="docs/images/spiral.jpg"><img src="docs/images/spiral.jpg" width="49%" alt="Spiral transmission line"></a> <a href="docs/images/opposed.jpg"><img src="docs/images/opposed.jpg" width="49%" alt="Twin active speaker"></a></p>

![Damaged side woofer with exposed copper and rear driver view](docs/images/opposed-damage.png)

<p align="center"><a href="docs/images/headphone.jpg"><img src="docs/images/headphone.jpg" width="49%" alt="Bare headphone driver"></a> <a href="docs/images/combo.jpg"><img src="docs/images/combo.jpg" width="49%" alt="Guitar combo"></a></p>

<p align="center"><a href="docs/images/bandpass.jpg"><img src="docs/images/bandpass.jpg" width="49%" alt="Three-chamber bandpass enclosure"></a> <a href="docs/images/section.jpg"><img src="docs/images/section.jpg" width="49%" alt="Section showing both drivers"></a></p>

## Quick start

Extract the Windows archive and open `ThieleSim.exe`. Press **F4** to choose a design, select **Apply to workbench**, then press **Space**. Press **V** for inspection views. Use **Repair** to reset damage.

## Running and building

Use Windows x64 and a Vulkan-capable graphics driver. The test machine used an RTX 5070 Ti. Full 3D can run slower than real time. Open **Replay** and choose **Bake fresh** for a take at normal playback speed.

Build from the repository root with Python 3.12 and PowerShell.

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
.\build.ps1
~~~

See the [workbench guide](docs/workbench.md) for controls, testing and MCP setup, and the [printing guide](PRINTING.md) for enclosure imports.

---

I set most of the creative and technical direction for ThieleSim. OpenAI Codex (6.3 Astra) handled all of the programming and implementation.

*ThieleSim is a love letter to Garret Claridge.*

[Buy me a coffee](https://buymeacoffee.com/jojoxdk)
