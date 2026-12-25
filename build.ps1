$ErrorActionPreference = 'Stop'
Push-Location "$PSScriptRoot/src"
try {
    python demo18.py
    if ($LASTEXITCODE) { throw 'Demo generation failed' }
    python -m PyInstaller --noconfirm --onedir --windowed --name ThieleSim --distpath ../dist --workpath ../build --add-data "demo.bin;." --add-data "overload.bin;." --add-data "*.wgsl;." --add-data "enclosures.zip;." --collect-all fast_simplification --hidden-import wgpu.backends.wgpu_native --collect-binaries imgui_bundle --collect-binaries glfw --hidden-import rendercanvas.glfw --hidden-import rendercanvas.offscreen --hidden-import _cffi_backend --hidden-import _miniaudio --exclude-module PIL --exclude-module matplotlib --exclude-module scipy --exclude-module IPython --exclude-module tkinter app.py
    if ($LASTEXITCODE) { throw 'Packaging failed' }
    Copy-Item ../licenses,../README.md,../PRINTING.md ../dist/ThieleSim -Recurse -Force
} finally {
    Pop-Location
}
