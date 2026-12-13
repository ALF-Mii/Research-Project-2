# PN Tool — Painterly Normals for Substance 3D Painter

A working recreation of the *albedo → painterly normal* technique (inspired by ABN
Painterly Normals). It reads the Base Color of the active Texture Set, turns painted value
changes into stylized brush-stroke normal detail, and applies the result as a maskable
fill layer inside Substance 3D Painter.

**Status:** proposal stage — see [`PROPOSAL.md`](PROPOSAL.md).

## Requirements

- Substance 3D Painter **12.2.1** (tested target)
- Baked mesh maps on the model (Normal; World Space Normal optional)
- Python 3.11+ with `numpy` / `Pillow` available to Painter's Python
  (the built-in interpreter is used by plugins)

## Install (planned)

1. Copy the `plugin/` folder to:
   `Documents/Adobe/Adobe Substance 3D Painter/python/plugins/pn_tool/`
2. Restart Painter.
3. Open the **PN Tool** dock (or run it from the plugin menu).

## Use (planned)

1. Select the Texture Set you want to affect.
2. Set resolution (1K/2K) and a style preset.
3. Press **Apply**.
4. A new fill layer named `PN Painterly Normals` appears with only the Normal channel
   active. Paint its mask to erase/localize strokes.

## Repository layout (planned)

```
PainterlyNormals/
  PROPOSAL.md        plan, options, milestones, risks
  README.md          this file
  plugin/            Painter plugin (menu + PySide6 dock)
  core/              pure-Python processor (testable without Painter)
  presets/           style + parameter presets (JSON)
  tests/             round-trip and image-processing checks
  docs/              validation captures, performance notes
```

## What works today

- Nothing shipped yet. This session produced the proposal and confirmed the environment:
  Painter 12.2.1 installed, Python API capabilities verified, no Designer installed.

## What doesn't work yet

- No processor, plugin, GUI, or presets yet.
- No UDIM / mirrored-UV handling yet.

## Next

Start M1: plugin skeleton + export/import round-trip + luminance-to-normal prototype.
