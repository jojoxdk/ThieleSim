# ThieleSim

A Windows speaker workbench using Python and Vulkan through wgpu. Edit a driver and enclosure, drive the speaker, inspect damage and bake a microphone take for replay.

## Run

Extract the Windows zip to a writable folder. Keep _internal beside ThieleSim.exe. Open ThieleSim.exe and choose Design a speaker or Break a speaker. Click the ThieleSim title to change your starting workspace. F4 opens the library. Select a design and choose Apply to workbench. Applying resets the simulation. Space runs or pauses. Repair resets damage. V opens the camera catalog. Front 3/4, Profile and Rear 3/4 use a long lens for inspecting proportions. F1 hides the controls. F2 restores the receiver. Drag either knob vertically and hold Shift for fine adjustments. Meters shows live temperature and spider damage. Damage opens the mounting and winding controls. Tests resets the run when you select an experiment.

### Chambers and microphone

Press F4 and choose **Chamber designs** for the example bank. Under **Enclosure & drivers**, choose a layout and pairing. Enter net volumes in litres and duct dimensions in millimetres. Apply to workbench, then open Section for the internal baffles. Use Full 3D. The new layouts do not support Axial 1x. Changing layout on a special assembly uses its main driver parameters in a conventional round frame and replaces its original enclosure.

MCP exposes the same choices through controls. Use design with changes such as `{"layout":5,"pair":3,"V":30,"front_l":18}` for parallel sixth order with two matching active drivers. Set apply to true to play it. Read chamber_pa in rear, front, centre order and port_m_s with status.

The chamber model estimates net space, air compliance, inertance and loss. Duct extensions can sit outside the quoted cabinet dimensions. Long ducts use up to 16 air cells. Infinite baffle uses a finite physical panel with an ideal isolated rear. The paired models use matched motors with separate circuits. The three-chamber preset drives both cones into the shared volume. Predicted response and overload limits need physical validation.

The reference volumes come from the [Dayton DCS205-4 listing](https://www.theloudspeakerkit.com/dayton-audio-dcs205-4-8-classic-subwoofer-4-ohm) and [JL Audio W7AE manual, page 11](https://www.jl-audio.nl/Files/8/131000/131303/Attachments/Product/S74783Z32o1r5442N0b38L7P8882426q.pdf#page=11). The JL study uses the published litre value and tuning with a circular port. Other chamber examples are starting points.

In Replay choose Physical Microphone to mount the stand or Virtual Microphone to remove it. Switching resets motion. Save the take before clearing it. USB port frames the floor socket. Connector details follow the support nodes. The plug can pull free. USB signals and power are not modeled.

### Impact tools

In Full 3D, choose **Mouse tools > Ball**. Pick **Baseball**, **.50** (bare lead), or **Marble**. Aim in the scene and click or press F. Use the Probe strip to adjust speed and spin. **Frame plate** aims the camera at the freestanding steel target, which appears on launch. Each shot replaces the previous projectile and plate. Repair resets the entire scene. Use Record here to capture a shot.

The 145 g baseball has a rubber core, three crossed layers of flexible yarn bundles, leather panels and 108 stitch pairs. Use **Show yarn under leather** to inspect the windings while the cover stays in the simulation. The 16 mm marble has a decorative internal ribbon. Contact is sampled at nodes against intact faces, wires, chips and the floor. Small fragments can pass through gaps. The steel plate is a compliant lattice. Peak temperatures estimate work lost to friction, damping and permanent deformation. Impact, fracture and heat coefficients are uncalibrated. This is a visual experiment and cannot predict material ratings or ballistic performance.

In Camera & display, select Workshop, Oak floor or Studio beside PNG. Finishes only change rendering.

Full 3D runs a 48 kHz node model, usually slower than real time. Axial 1x uses reduced axial motion without structural failure. Open Replay on the right. While stopped, choose Frame mic to see the probe. The meter shows estimated unweighted SPL relative to 20 µPa using up to 125 ms of simulated pressure during Full 3D, baking and playback. A stopped take shows its overall RMS level. Axial 1x has no mic sampling. The mic assumes sources on the cabinet baffle, so detached drivers are outside the model. During Bake fresh or Record here, use Nodes, Ball, H and the camera controls as usual. Space finishes the take early. In box gives a wide view inside panel cabinets. The box lamp starts off. The default bake is five seconds. Use Bake fresh and Play take for normal-speed replay. Air, material failure, combustion and microphone response are approximations.

Replay has two listening filters beside Record here. The 10 Hz high-pass reduces rumble. The 2.8 kHz low-pass reduces high-frequency noise. Both start on and affect playback and Listen WAV only. Turning off the low-pass can expose loud high frequencies. Pa WAV, SPL and pressure traces always use raw samples.

The selector beside ThieleSim changes Full 3D performance without resetting. Precision starts at 48 kHz. Balanced (24), Fast (12), Eco (8) and Minimum (6 kHz) reduce general node and metal-to-cabinet contact checks and constraint iterations. Fast impacts may be missed. Pressure and failure timing can change. Eco caps the main view at 70% scale. Minimum caps it at 45% with Simple rendering. Structure, motor gap, swept wire contacts and audio stay at 48 kHz. Bakes and power and cooling tests use Precision.

Open **Design / Library / Guitar combos**, select a model and apply it. Gain, Bass and Treble shape the signal before the simulated coil. Rated input sets the nominal sine voltage at the assumed load. Direct bypasses the amp. Power and cooling tests and the small-signal chart use direct drive.

Manufacturer links are in src/guitar.py. The [C10R](https://www.jensentone.com/specification-sheet/14) and [C12K](https://www.jensentone.com/specification-sheet/15) use Jensen 8-ohm data. Other T/S values, some dimensions, rear opening sizes, loads and hardware are estimates. Open backs use a rear aperture with lumped acoustic mass and resistance. EQ, clipping and supply sag are approximations. The cabinet knobs are decorative. Adjust the amp in the signal panel.

In Full 3D, **Damage / Faults** shows peak roll wear and glue fatigue. Opposite strokes advance local wear. Sustained overtravel progressively reduces adhesive strength. Discoloration and surface checking develop after repeated flexing. These indicators estimate relative damage. They cannot predict service life. Repair clears the history.

Close the rear inset with X and restore it with Rear PiP. Each bulb slider selects Fullbright, Softbox, Warm or Rim light. Simple lowers the render resolution and skips shadows, ambient occlusion and temporal reconstruction. The physics step stays the same.

The receiver shows instantaneous input watts and back EMF for the bass channel. Negative power means energy is returning to the source. The amber lamp tracks winding temperature with a short warm-up and cooldown. The six immunity keys protect against future damage. Hover for details.

Try Tests > Crush cap to press and release a dome. For manual control, choose Ball > Fingertip, hold the left button over the cap and scroll to change depth. Hold Shift for finer movement. Pressed pulp can retain a dent. The contact patch, crease thresholds and filament response are estimates.

## Designs and measurements

F4 opens the library. Search by diameter or family, audition in the designer, then choose Apply. Save a copy before editing a preset. The library includes 145 configurations. See [Printed enclosures](PRINTING.md) for custom STL and 3MF projects. Several use the same driver in different boxes. Third order uses a series capacitor with a sealed enclosure. Aperiodic boxes have a resistive vent.

Tests > 100% or 115% power resets the model and drives the bass channel at the design tuning or closed-box resonance. The reference watts come from the linear Xmax calculation. Rated uses the driver power entry. Lower limit takes the smaller value. A missing rating disables those two keys. Check the data sheet and test conditions before using a rating. A sine wave at tuning can exceed linear travel even at rated watts. To measure a specific input, type watts and choose Test watts. The test adjusts voltage using measured terminal power and holds five cycles within tolerance. Check the broken-link count separately. The designer estimate is open-loop. Neither test establishes thermal endurance or a safe real-world power rating.

Fields shows pressure, vent flow, diaphragm travel, temperature, smoke and air movement. Ordinary cabinets have a single cavity pressure and one mean velocity per duct. The spiral and compression horn use one-dimensional cells. The smoke grid is separate from the acoustic solver. Travel shows an estimated swept region.

Search for phones in F4 to try the bare 32, 40 and 50 mm drivers. Profile shows the complete depth. The PET film, winding, vent plate and felt are separate from the terminal board. The pressed ribs use surface shading over a coarser diaphragm. The thermal model estimates melting order, not a safe power rating.

Use F4 and search for Phantom, then choose Apply. Shell off exposes the castings and the electronics. The amplifier menu selects the bass pair or individual auxiliary drivers. The three finishes affect appearance only.

The Phantom and Nautilus studies use estimated internal geometry, crossover, suspension and motor data. Their auxiliary drivers have coarser winding models. The Phantom uses a shared bass volume and does not emulate the manufacturer's DSP. Amplifier boards are structural only. The horn is a compression diaphragm and flare. Headphones and radios are illustrative designs. Sources are recorded in src/catalogue.py. The side diaphragms use the spherical shell and recessed suspension described in [EP3078211B1](https://patents.google.com/patent/EP3078211B1/en). Both bass drivers have independent windings and use the same mesh resolution. Rear sockets and lettering are surface details. Nominal SPL and component gauges are estimates.

The Subs key above the preview shows the large-driver bank, including two retro Sony Xplod models. Manufacturer sources are listed in src/subwoofers.py. Unpublished parameters, enclosure layouts, trim and the two ASCENDO studies are estimates.

Replay > Physical Microphone mounts the stand. Select a profile, height and distance with Apply mic settings. The foam, case, PCB, stand and cable are breakable. The USB socket stays on the floor. Pickup uses the virtual baffled model at the capsule position, with a fixed sampling location for each bake.

## Compare motor vents

Use Full 3D and open Damage > Cooling. Choose Edit bore in designer, set the diameter and apply. Use Reset + test, wait for the stop, then Pin A. Edit the bore, apply and repeat the test at the same voltage and frequency. The sine runs 100 ms at 60× thermal speed. Keep the drive controls unchanged during the test. Compare heat out in joules and winding temperature. A larger vent can divert air away from the winding. The default bore is an estimate of 9.2% of frame diameter. Changing it alters the mesh and the pole mass.

Cap motion relative to the pole pumps two parallel air paths through the pole and the former clearance. The model estimates flow inertia, losses, cavity compression and heat carried away from the winding through the former. Positive air speed points out of the cap cavity. The heat meter covers only this gap path. The air sink stays at 20 °C. Cavity pressure does not act back on the cap. Field changes, fins, local turbulence and hot air recirculation are outside the model. These readings have no hardware calibration.

## Local MCP tools

Start ThieleSim.exe with the argument --mcp from a client that supplies standard input and output pipes. For source use python app.py --mcp from src. Each connection has a private offscreen GPU workbench. It shares Designs, Prints and Captures with the desktop app. It does not control an already open window.

List catalog and controls first. Use design to validate a draft, then set apply to true to rebuild. Use drive, step and status for live tests. The immunity tool sets individual protection switches. Use power_test with watts or fraction and step until power_test.complete is true. Set drive, call cooling_test and compare gap_j and temperature_C across bore sizes. Other tools include response, prints, inspect_print, save_design, experiment, nodes, microphone, bake and view. Long bakes require sufficient disk space and client timeout. Only connect clients you trust.

## Recommended system

Windows 11 x64, current Vulkan graphics driver, RTX 5070 Ti (16 GB), Ryzen 7 5800X3D, 32 GB RAM and a 1920 x 1080 display. This is the tested configuration. Minimum hardware is unknown. Allow 1 GB for installation and 10 GB or more free on an SSD for a 30-second take. Storage varies with damage and compression.

## Build and test

Use 64-bit Python 3.12 and PowerShell from the source root. The build uses the GPU to regenerate two replay files.

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
.\build.ps1
cd src
$env:PYTHONPATH = $PWD.Path
python app.py
python ../tests/layouttest.py
python ../tests/guide29.py
python ../tests/scope29.py
python ../tests/cooling29.py
python ../tests/rated29.py --mode lower 40 115
python ../tests/mcp29.py
python ../tests/transport29.py
python ../tests/mic29.py
python ../tests/flow29.py
python ../tests/phase29.py
python ../tests/printcheck29.py
python ../tests/printed29.py
python ../tests/recordtools29.py
python ../tests/menus29.py
python ../tests/impact29.py
python ../tests/networktest.py
python ../tests/applytest.py
python ../tests/featuretest.py
python ../tests/catalogue29.py
python ../tests/enclosures29.py
python ../tests/surrounds.py
python ../tests/fields.py
python ../tests/powerbench.py
python ../tests/overdrive.py --report overload.csv
~~~

The portable build is in dist/ThieleSim. Run tests from src in a fresh checkout to isolate generated designs and captures. Dependency notices are in licenses.
