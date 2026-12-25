# Printed enclosures

Press F4 and search for a model, or choose New speaker and open 3D printed enclosures. Use the section view, check the driver seat, then choose Apply to workbench. Applying rebuilds the model and clears damage.

## Bring a print

1. Pick a conventional round driver. Open Prints folder, place a binary or ASCII STL in mm or an assembled 3MF there, then select it under STL / 3MF. Keep this file with the saved design. A file with changed geometry can invalidate a replay.
2. Set the outward baffle normal and the center of the mounting face in the original coordinates. Check the flange, motor clearance and chamber in section. Components on separate print beds must be assembled first.
3. Set sealed, round or slot loading. Enter usable air volume after subtracting driver and duct displacement. For a vent, enter an equivalent straight duct. The mesh supplies the structure. The volume and equivalent duct supply the acoustic model.
4. Set the material, layer height, line width, perimeters and infill. Use 3MF settings reads supported scalar settings from a Bambu-style project. Verify every setting, especially with multiple filaments or per-object overrides. An imported STL has no slicer settings. The local Z axis represents build direction by default. Layer normal can override it along a driver axis without rotating the assembly.
5. Check mesh & air path samples the interior from behind the driver after covering its aperture. An open path can mean a vent or a leak. Compare at several spacings with inspect_print over MCP. Very narrow channels can disappear at coarse resolution.
6. Save, apply and use Full 3D. Use Nodes to load a wall. Inspect breaks and loss of seal under Materials. For comparison, change one parameter per run and use Pin A on the designer chart.

## Dayton examples

The [DMA45-4 data sheet](https://www.daytonaudio.com/images/resources/295-580--dayton-audio-dma45-4-specification-sheet.pdf) is the driver reference. The supplied parts are retained in enclosures.zip. The original programs and printer projects are outside the portable app.

| Design | Structural input |
| --- | --- |
| Mochi V1 Bear | Original bear and lid |
| Mochi V2, V3 and Tower | Assembled supplied parts |
| Mochi Lite, Mochi V4 Thumb, Orbit | Supplied parts, 8% project infill |
| Sidecar 03, Recess 03, Arc Fixed | Supplied parts, 6% project infill |
| Arc Tilt | Three starting attitudes at 0°, 12° and 24°, 6% project infill |
| Orbit 01–10 | Estimated sealed reconstructions from the sketch sheet in Prints folder |

## Coverage

- **Checked in software** — mesh edge incidence, winding, component transforms, dimensions, seat proximity, assembly connectivity, two grid spacings, design round trip and initial GPU response. See printcheck29.py, catalogue29.py and networktest.py in tests. The grip test in printed29.py checks opening across layers and reset on three examples and a custom import.
- **Approximate** — the solver reduces each assembly to a surface mesh. Signed solid volume, nominal skins and infill set mass. Local build direction changes bond stiffness and opening strength. Slip, opening, heat, moisture, seam direction and load history affect failure. A coupon value replaces the estimated in-plane tensile strength in MPa. Z / XY is the relative bonding strength. The delayed elastic term and cumulative damage are exploratory. Break counts depend on mesh density.
- **Approximate** — pressure loads sampled walls and responds to their motion and estimated leak area. Contact joints, four-point mounts and hinge restraints are equivalent connections. Chamber size, vent loss, phase, group delay and SPL are engineering estimates. The pressure model cannot distinguish individual duct bends.
- **Unverified** — actual airtightness, preload and fastener pullout, local thickness at every point, hardware clearance, buckling, joint wear, creep, fatigue life, flow noise, diffraction and calibrated thermal or acoustic limits. No physical coupons or microphone traces were supplied for validation. Grid checks alone do not establish solution convergence.
- **Unsupported** — automatic reconstruction from loose print beds, individual extruded roads, per-object slicer overrides, moving hinge detents, resolved airflow and smoke through printed ducts. Printer commands are never executed.

For project files up to 64 MB, the importer reads printable mesh objects and transforms. It rejects non-manifold edges, missing parts and assemblies beyond the solver budget. A successful import cannot establish whether a design is printable or safe.
