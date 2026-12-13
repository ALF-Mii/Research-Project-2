# PN Tool — Painterly Normals for Substance 3D Painter

A working recreation of the *albedo → painterly normal* technique (inspired by ABN
Painterly Normals). It reads the Base Color of the active Texture Set, turns painted value
changes into stylized brush-stroke normal detail, and applies the result as a maskable
fill layer inside Substance 3D Painter.

**Status:** M1 working prototype, live-tested in Painter on a 2K baked texture set
(`Shirt_M`). Normal detail is resolution-independent and clearly visible.

## Requirements

- Substance 3D Painter **12.2.1** (tested)
- A baked project with a **Base Color** and **Normal** channel
- `numpy` + `Pillow` installed for **Painter's bundled Python**
  (`resources/pythonsdk/python.exe`). The plugin auto-detects that interpreter.

## Install

1. Link or copy the plugin package into Painter's plugins folder:

   `Documents/Adobe/Adobe Substance 3D Painter/python/plugins/pn_tool`

   For development, a directory junction keeps edits live:

   ```powershell
   New-Item -ItemType Junction `
     -Path "$HOME\Documents\Adobe\Adobe Substance 3D Painter\python\plugins\pn_tool" `
     -Target "C:\path\to\PainterlyNormals\plugin\pn_tool"
   ```

2. Make sure the bundled interpreter has the dependencies:

   ```powershell
   & "C:\Program Files\Adobe\Adobe Substance 3D Painter\resources\pythonsdk\python.exe" `
     -m pip install --user numpy pillow
   ```

3. Restart Painter. A **PN Tool** menu and a small **PN** toolbar button appear.

## Use

1. Select the Texture Set you want to affect.
2. Open **PN Tool** (menu or toolbar button).
3. Pick a brush style and adjust response values.
4. Press **Apply**.
5. A fill layer named `PN Painterly Normals` appears with only the Normal channel active
   and a white mask. Paint the mask with black to erase/localize stroke detail.

> **Tuning visibility:** the slope is scaled by the image's short edge so the relief reads
> the same at 512 px and 2K. If the result still feels subtle, raise **Normal intensity**
> to **1.5–2.5**, lower **Detail scale** for larger strokes, or try **Ink** / **Dry Brush**.
> Re-applying is safe: the tool hides its own existing layer while exporting so the previous
> normal is not fed back into the processor.

### Parameters

| Control | Effect |
| --- | --- |
| Brush style | Parameter family: Oil, Dry Brush, Ink, Chalk, Soft Wash, Stipple, Oil + Chalk, Ink + Wash |
| Direction | Rotation of the anisotropic stroke blur |
| Stroke scale | How elongated the brush bands are |
| Detail scale | Size of the detail high-pass |
| Breakup | Dry-brush gaps (removes weak detail) |
| Value sensitivity | How strongly albedo value changes drive detail |
| Normal intensity | Overall relief strength |
| Blend with base | Whiteout blend amount over the existing Normal channel |
| Layer opacity | Opacity of the generated fill layer |
| DirectX normal map | Flips green and tags the texture as DirectX |
| Add paintable layer mask | White mask for erasing/localizing |
| Write height preview | Saves a `_height.png` next to the output for debugging |

The **Processor** row lets you point at a different Python interpreter; **Detect** probes
candidates (a filesystem write test rejects Windows Store Python, which redirects
`%LOCALAPPDATA%` and hides generated maps from Painter).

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
port to a Substance Designer graph later (Option C; Designer is not installed here).

## Repository layout

```
PainterlyNormals/
  PROPOSAL.md        plan, options, milestones, risks
  README.md          this file
  plugin/pn_tool/    Painter plugin (menu, toolbar, PySide6 dock)
    bridge.py        export/import round trip, fill layer + mask
    config.py        prefs, cache, interpreter discovery/caching
    core/            pure-NumPy/Pillow processor + style library + CLI
  tests/             standalone processor checks
```

## What works today

- Processor runs all eight style families; DirectX green flip and height preview verified.
- Seam fix (wrapped gradient) keeps border detail continuous.
- `run.py` CLI validated end-to-end with the bundled interpreter (~0.25 s at 512 px warm).
- Interpreter discovery prefers Painter's bundled Python and caches probe results.
- Live in-Painter round trip verified on a 2048² baked set: Base Color + Normal exported,
  painterly normal generated in ~3 s, normal-only fill layer created.
- Height→normal slope scales with the short edge (resolution independent). On the real 2K
  `Shirt_M` export: strength 1.0 ≈ 5.4° mean / 29.6° p99 tilt; 2.0 ≈ 10.2° / 48.5°.
- Regression tests assert a meaningful p95 tilt (> 8°) and ~constant tilt across
  512 px vs 1K.
- Re-applying hides the tool's own previous layer during export, preventing feedback.

## Known limitations

- Single-tile 2K only; UDIM and mirrored UVs are deferred.
- Button-based regeneration (a few seconds), not live while painting.
- Each Apply imports a new project resource; old imported maps can accumulate in the
  project (prototype limitation).
- `PN Tool` does not yet autosave/version presets beyond `prefs.json`.

## Next

- Verify the live round trip on the target 2K model (normal response, DirectX toggle,
  mask painting).
- Add resource reuse/replacement to avoid accumulation.
- Add UDIM handling and more style presets.
