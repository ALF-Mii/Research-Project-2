# Proposal: Painterly Normals Tool for Substance 3D Painter

**Working title:** PN Tool (ABN-inspired painterly normals)
**Date:** 2026-12-12
**Status:** Proposal / technical recon complete
**Reference:** ABN Painterly Normals by Aysu Hoşcan — <https://aysuhoscan.gumroad.com/l/abntools>

> This is a study/recreation of the *technique*, not a copy of the product, its assets,
> or its exact presets. No files from the original tool are used.

---

## 1. Goal

Build a Substance 3D Painter tool that turns hand-painted **albedo / base color** value
changes into **stylized normal detail**, so painted brush strokes react to light while
keeping a painterly look. It should be usable on a real model in the artist's current
Painter project, with a small GUI for the main controls.

Success = on a test model with baked maps, pressing **Apply** produces a visible
painterly normal response that can be masked, erased, and exported, without hand-painting
normal detail.

---

## 2. What the reference tool does (feature breakdown)

| Area | Reference behaviour |
|---|---|
| Core | Albedo value → stylized normal detail (automatic) |
| Manual | Paint stroke data; generated normal updates live |
| Brush styles | 30 styles (25 unique + 5 mixed presets) |
| Direction | Global stroke flow or hand-painted direction |
| Erase | Paint away strokes |
| Color | Stroke colors from base color or custom palette |
| Normal controls | Intensity, opacity/blend with existing normal |
| Conventions | DirectX mode, invert WSN green |
| UVs | UDIM support, mirrored-UV handling, seam fix |
| Extra | Albedo-based roughness variation |
| Workflow | Drag-and-drop setup, single control layer |

The core is effectively **value → height → normal**, plus a **stroke/direction layer** and
a set of quality-of-life fixes (blend, conventions, seams, UDIM).

---

## 3. Environment and constraints (verified in this session)

- **Substance 3D Painter 12.2.1** is installed and running.
- **Substance 3D Designer is not installed** → we cannot author/compile a custom `.sbsar`
  graph right now.
- Painter exposes a **Python API** (`substance_painter`), including:
  - `layerstack.insert_fill / insert_filter_effect / insert_generator_effect / insert_group`,
  - `FillLayerNode.set_source(ResourceID)`, `active_channels`,
  - `resource.import_project_resource(...)`,
  - `export.export_project_textures(json_config)` with per-channel export maps,
  - `ui.add_dock_widget(...)` / toolbar / menu entries,
  - `event` callbacks.
- Painter's Python API **does not expose a public way to drive effect (filter)
  parameters**, so a pure in-Painter filter stack would not be fully controllable from a
  custom GUI.
- Stock effect resources are available (e.g. `height_to_normal`, `height_adjust`, `blur`,
  `blur_directional`, `sharpen`, `grayscale_conversion`, `stylization`,
  `matfx_oil_paint`, `highpass`, `warp`, `posterize`, `threshold`).

---

## 4. Options considered

### Option A — Stock filter stack inside Painter (no custom graph)
Insert a chain: grayscale → height adjust → height-to-normal → normal blend.
- ✅ Everything stays live/editable, no external processing.
- ✅ Fast to prototype with the Python layer-stack API.
- ❌ Painter's filter chain is per-channel; converting *Base Color* into *Height* and then
  into *Normal* is awkward, and filter parameters cannot be driven by our GUI.
- ❌ Little control over brush-stroke synthesis.

### Option B — External processor + Painter plugin (recommended)
Plugin exports maps, a Python processor generates the painterly normal, the plugin
imports it and applies it as a fill layer.
- ✅ Full control over the algorithm (value sensitivity, stroke styles, direction,
  intensity, blend, DirectX, seam fix, roughness).
- ✅ Proper GUI with presets; parameters are ours.
- ✅ Works today with Painter 12.2.1 and no Designer.
- ✅ Generated layer is a normal fill layer → still maskable/paintable/erasable in Painter.
- ❌ Not truly "live while painting": regeneration is a button press (seconds at 1–2K).
- ❌ Needs a reliable export/import round-trip and color-management care.

### Option C — Custom `.sbsar` in Substance Designer
- ✅ Most faithful and live; closest to the original product architecture.
- ❌ Requires installing/learning Designer and authoring a graph; cannot land before the
  Dec 15 showcase.
- Verdict: **post-showcase upgrade**, once the algorithm in Option B is proven.

**Decision: build Option B first**, keep Option C as the later "native" version. The
Option B processor is written so its math can be moved into a Designer graph 1:1.

---

## 5. Technical design (Option B)

### 5.1 Pipeline

```
Painter project (active Texture Set)
  │
  ├─ Export  BaseColor        (PNG/TIFF, 8/16-bit, 1K/2K/4K)
  ├─ Export  Normal (opt.)    (current tangent normal)
  └─ Export  World Space Normal (opt., if baked)
        │
        ▼
  Python processor (NumPy + Pillow)
   1. Decode to linear float; luminance (Rec.709)
   2. Value sensitivity: contrast/remap + histogram normalization
   3. Detail extraction: high-pass (albedo − blurred albedo) → base height
   4. Stroke synthesis: oriented blur / LIC on a flow field + style kernel
   5. Height → tangent normal (Sobel)
   6. Blend with existing normal (tangent space, whiteout-style)
   7. Strength, opacity, DirectX green flip
   8. Seam fix: infinite padding + edge dilation
   9. Optional roughness from albedo
        │
        ▼
  Import as project resource(s)
        │
        ▼
  Plugin creates fill layer "PN Painterly Normals"
   • Normal channel only (+ optional Roughness)
   • source = generated texture
   • layer opacity / blend configurable
   • layer mask stays paintable → erase / localize with any Painter brush
```

### 5.2 Stroke styles (parameterized, not 25 hand-authored assets)

Each style is a parameter set over four building blocks:

| Block | Control |
|---|---|
| Flow field | global angle, follow albedo gradient, follow UV axes, painted direction map |
| Stroke shape | length, width, roundness (round / flat / chisel), taper |
| Stroke density | frequency, jitter, breakup (dry-brush threshold) |
| Surface | granularity, edge emphasis, mixed blend of two styles |

Starter style families for MVP:
`Oil`, `Dry Brush`, `Ink`, `Chalk`, `Soft Wash`, `Stipple`, plus 2 mixed presets.
Parameterized families can later be expanded to a 25–30 style library without new code.

### 5.3 Direction / erase

- **Direction**: global angle slider + optional "follow albedo" mode; a painted
  direction channel is a Phase 2 addition.
- **Erase**: because the output is a normal *fill layer*, the user paints the layer's
  own mask in Painter — fully live, no regeneration needed.

### 5.4 Color / palettes

ABN colors strokes using base color or a palette. For MVP, the generated layer only
affects normal; a Phase 2 "stroke color" layer can tint using the same stroke mask.

### 5.5 GUI (PySide6 dock)

- Style preset dropdown
- Value Sensitivity, Normal Intensity, Layer Opacity
- Stroke Direction (angle), Stroke Scale, Stroke Length, Breakup
- Follow Albedo toggle, Seam Fix, DirectX, Invert WSN Green
- Roughness Variation amount
- Buttons: **Apply / Refresh**, **Reset**, **Save Preset / Load Preset**
- Resolution selector (1K / 2K / 4K) and a short status/log panel
- Parameters persisted to a JSON prefs file beside the plugin

### 5.6 Performance targets

- 1K: < 1 s processing after export
- 2K: 1–3 s processing (recommended working size)
- 4K: allowed but slower (matches the reference's own 4K warning)
- Export time dominates; measure separately from processing.

---

## 6. Feature mapping (reference → ours)

| Reference feature | MVP (by Dec 15) | Later |
|---|---|---|
| Albedo → normal detail | ✅ | |
| Value sensitivity | ✅ | |
| Normal intensity / opacity | ✅ | |
| Brush style presets | ✅ 6 families + 2 mixed | 25–30 library |
| Stroke direction | ✅ global + follow albedo | painted direction map |
| Erase strokes | ✅ via layer mask | dedicated erase channel |
| Blend with existing normal | ✅ | |
| DirectX / invert green | ✅ | |
| Seam fix | ✅ basic dilation/pad | edge-aware / mirrored UVs |
| Roughness variation | ✅ optional | fuller roughness model |
| UDIM | ➖ | ✅ per-tile pipeline |
| Mirrored UVs | ➖ | ✅ direction correction |
| Live-while-painting | ➖ (button) | ✅ native SBSAR (Option C) |
| Drag-and-drop setup | ✅ plugin menu/button | smart material export |

---

## 7. Milestones

**M1 — Round-trip (Dec 12–13)**
- Painter plugin skeleton (menu + dock), export BaseColor + Normal of active Texture Set.
- Processor v0 (luminance → high-pass → height → normal).
- Import + create fill layer with Normal channel only.
- Verify on the user's model.

**M2 — Painterly strokes + GUI (Dec 14)**
- Stroke synthesis (oriented blur/LIC), 6 style families, direction controls.
- Full dock UI, Apply/Refresh, intensity/opacity, DirectX.
- Layer mask erase test.

**M3 — Showcase build (Dec 15)**
- Seam fix, optional roughness, presets save/load.
- README + 1–3 min demo recording.
- Before/after and seam/DirectX validation captures.

**Post-showcase**
- UDIM + mirrored UVs, painted direction/erase channels, stroke color, native SBSAR in
  Designer, performance tuning.

---

## 8. Risks and mitigations

| Risk | Mitigation |
|---|---|
| No Designer → no custom filter graph | Option B external pipeline; design math to port to SBSAR later |
| Painter API can't set effect params | Keep parameters in our own GUI, not in Painter filter effects |
| Export color management wrong | Export linear/16-bit; validate luminance against Painter viewport |
| Normal blend artifacts | Tangent-space blend + strength control; document convention |
| UV seams | Infinite padding, dilation, seam test on sphere/box |
| Mirrored UVs | Detect/defer to Phase 2; expose a "flip one tile" manual fix |
| 4K speed | Default to 2K; explicit resolution choice |
| Plugin drift across Painter versions | Target 12.2.1; guard API calls and log failures |

---

## 9. Deliverables

- `PainterlyNormals/` plugin source (Python + PySide6 dock)
- `PainterlyNormals/core/` processor (pure Python/NumPy, testable outside Painter)
- Presets JSON + default style definitions
- README with install/run steps and screenshots
- 1–3 minute demo (before/after on the user's model)
- Validation notes: seams, DirectX, performance

---

## 10. Validation plan

1. **Round-trip**: export → process → import → apply on a simple baked asset.
2. **Visual**: albedo strokes create readable normal response under a moving light.
3. **Seams**: test sphere + hard-surface box; no visible seam lines.
4. **Convention**: DirectX flip toggles correctly in a DirectX viewer/Painter.
5. **Masking**: paint the layer mask → strokes erase locally.
6. **Performance**: time 1K/2K/4K processing separately from export.
7. **Real asset**: apply to the user's current model and render in Maya/Redshift via
   exported maps.

---

## 11. Open questions

1. Working resolution for the user's model (1K / 2K / 4K, UDIM count)?
2. Is the model already baked (Normal + World Space Normal)?
3. Target render pipeline (Painter viewport only, or Maya/Redshift via exported maps)?
4. Priority: more brush styles, or more blend/seam control?
