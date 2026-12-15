# PN Tool — Painterly Normals for Substance 3D Painter

A working recreation of the *albedo/value → painterly normal* technique (inspired by
[ABN Painterly Normals](https://aysuhoscan.gumroad.com/l/abntools)). It reads the
composed Base Color of the active Texture Set, turns painted value changes into
stylized brush-stroke normal detail, and applies the result as a maskable Normal-only
fill layer inside Substance 3D Painter.

## Demo

<!-- Replace with your video link/file -->
- Video: *(add demo video link here)*

## Status

- **Legacy (Base Color -> Normal): working.** Exports Base Color + current Normal,
  runs a pure NumPy/Pillow processor, imports the result as a Normal-only fill layer
  with a paintable mask. Live-tested on a 2K baked `Shirt_M` texture set.
- **Manual Setup: implemented (needs live test).** Creates a paint layer + Height to
  Normal filter so you can paint B/W strokes and see normal detail update in real time.
- **Native (Light + Blur Slope): experimental.** Builds a native Painter stack
  (Fill layer + Light generator + Blur Slope + mask) with a radial angle dial.
  Produced a flat result on `Shirt_M` (likely missing baked Position map); kept as an
  optional mode.

## Requirements

- Substance 3D Painter **12.2.1** (tested)
- A baked project with **Base Color** and **Normal** channels
- For **Legacy** mode: `numpy` + `Pillow` installed for Painter's bundled Python
  (`resources/pythonsdk/python.exe`). The plugin auto-detects that interpreter.
- For **Native** mode (experimental): baked **World Space Normal** and **Position** maps.

## Install

1. Link or copy the plugin package into Painter's plugins folder:

   `Documents/Adobe/Adobe Substance 3D Painter/python/plugins/pn_tool`

   For development, a directory junction keeps edits live:

   ```powershell
   New-Item -ItemType Junction `
     -Path "$HOME\Documents\Adobe\Adobe Substance 3D Painter\python\plugins\pn_tool" `
     -Target "C:\path\to\PainterlyNormals\plugin\pn_tool"
   ```

2. For Legacy mode, install dependencies into Painter's bundled Python:

   ```powershell
   & "C:\Program Files\Adobe\Adobe Substance 3D Painter\resources\pythonsdk\python.exe" `
     -m pip install --user numpy pillow
   ```

3. Restart Painter. A **PN Tool** menu and a small **PN** toolbar button appear.

## Use

### Legacy (Base Color -> Normal) — recommended

1. Select the Texture Set you want to affect.
2. Open **PN Tool** (menu or toolbar button).
3. Choose **Mode: Legacy (Base Color -> Normal)**.
4. Pick a brush style and adjust intensity/detail/blend.
5. Press **Apply**.

The tool exports the composed Base Color, generates painterly normal detail, and imports
it as a Normal-only fill layer named `PN Painterly Normals` with a white mask. Paint the
mask with black to erase/localize strokes.

Tip: to drive normals from only specific layers, hide/solo those layers before Apply
(Legacy exports the composed Base Color).

### Manual Setup (real-time)

1. Press **Manual Setup**.
2. The tool creates:
   - `PN Manual Paint (B/W strokes)` — paint layer (Height channel if available, else Base Color)
   - `PN Manual Normals` — Normal-only fill layer with a Height to Normal filter + mask
3. Paint white/black strokes on the paint layer; the normal updates in real time.

### Native (Light + Blur Slope) — experimental

Builds a native stack: `Fill layer (Normal) -> Light generator -> Blur Slope -> mask`.
Includes a radial light-angle dial. Requires baked World Space Normal + Position maps.

## Parameters (Legacy)

| Control | Effect |
| --- | --- |
| Brush style | Oil, Dry Brush, Ink, Chalk, Soft Wash, Stipple, Oil + Chalk, Ink + Wash |
| Normal intensity | Overall relief strength |
| Detail scale | Size of the detail high-pass |
| Direction | Rotation of the anisotropic stroke blur |
| Blend with base | Whiteout blend amount over the existing Normal channel |
| Layer opacity | Opacity of the generated fill layer |
| DirectX normal map | Flips green and tags the texture as DirectX |
| Add paintable layer mask | White mask for erasing/localizing |

## How it works

```
Base Color + current Normal  --Painter export-->  cache/export/*.png
        |
        v
external Python processor (NumPy + Pillow)
  sRGB -> linear luminance -> high-pass
  -> directional stroke blur -> breakup/grain/contrast
  -> height field -> wrapped Sobel gradients -> tangent-space normal
  -> whiteout blend over base normal -> optional DirectX flip -> PNG
        |
        v
Painter imports the PNG as a project resource
  -> normal-only fill layer + white mask
```

The heavy math lives in `plugin/pn_tool/core/processor.py` and runs in a subprocess so
Painter's embedded interpreter never needs NumPy. The same parameter model is intended to
port to a Substance Designer graph later.

## Repository layout

```
PainterlyNormals/
  PROPOSAL.md        plan, options, milestones, risks
  README.md          this file
  plugin/pn_tool/    Painter plugin (menu, toolbar, PySide6 dock)
    dock.py          PySide6 dock, mode selector, manual setup button
    bridge.py        legacy export/import round trip, fill layer + mask
    native.py        native Light+Blur Slope stack + manual Height-to-Normal setup
    config.py        prefs, cache, interpreter discovery/caching
    core/            pure-NumPy/Pillow processor + style library + CLI
  tests/             standalone processor checks
```

## Known limitations

- Single-tile 2K only; UDIM and mirrored UVs are deferred.
- Legacy mode is button-based regeneration (a few seconds), not live while painting.
- Each Apply imports a new project resource; old imported maps can accumulate.
- Manual setup uses Height channel when available, otherwise BaseColor (painting affects that channel).
- Native Light+Blur Slope mode is experimental and requires baked Position + World Space Normal.
- `PN Tool` does not yet autosave/version presets beyond `prefs.json`.

## Next

- Live-test Manual Setup on the target model.
- Add resource reuse/replacement to avoid accumulation.
- Add UDIM handling and more style presets.
- Validate/fix native Light+Blur Slope mode (Position bake + parameter tuning).
