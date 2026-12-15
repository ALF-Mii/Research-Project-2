# NOTES (Session Log)

Running log for Research Project 2 so work can be picked up quickly across sessions/agents.

**Rule:** update this at the end of every working session.

## Current status
- **Date:** 2026-12-13
- **Phase:** PN Tool M1 (Painterly Normals for Substance Painter). UE toon-light tool is paused.
- **What works:** `MPC_ToonLight`, `M_ToonLight`, `EUW_ToonLightTool` exist in the UE project (paused; mesh still stays black when moving the slider). PN Tool **Legacy (Base Color -> Normal)** mode works (value/luminance → painterly normal, maskable layer). A **Manual Setup** button now creates a real-time paint-layer + Height-to-Normal filter stack. Native Light+Blur Slope mode exists but produced a flat blue normal on `Shirt_M` (likely missing baked Position map); kept as experimental.
- **What doesn't work yet:** Native Light+Blur Slope not validated (needs Position bake + log check). Manual setup not live-tested in Painter yet. UDIM/mirroring unsupported.
- **Next concrete step:** Reload plugin in Painter, test **Manual Setup** on `Shirt_M`, then commit/push.

## Decisions (from feedback)
- Start with **Editor Utility Widget** (Blueprint/Python), not Slate/C++.
- Try **Unreal Mesh Paint mode** before building a custom paint system.
- Toon material should be **Unlit** and driven by a **Material Parameter Collection**.
- Save presets as **Data Assets** (`.uasset`); use Unreal **Migrate** to move between projects.
- Keep scope small first: Dec 1 = material + MPC + one EUW slider.

## Session log

### 2026-12-07 — Setup
- **Done**
  - Created local project scaffold (`README.md`, `PROPOSAL.md`, `NOTES.md`, `.gitignore`).
  - Captured instructor/agent feedback and adjusted plan (EUW, Mesh Paint first, MPC-driven unlit toon material, Data Assets, Dec 1 milestone).
  - Connected local repo to `https://github.com/ALF-Mii/Research-Project-2` and pushed scaffold to `main`.
- **Problems / blockers**
  - UE project was created in default location (`Documents/Unreal Projects/ToonLightTool`) and copied into repo; going forward, work from the repo copy to keep commits clean.
  - No toon material / MPC / EUW built yet.
- **Next**
  - Build remaining Dec 1 milestone piece: Editor Utility Widget slider controlling MPC light.
  - Assign `M_ToonLight` to a test mesh and verify live response.
  - Commit Dec 1 assets.

## Quick pickup checklist
- Read this file first.
- For the active work: read `PainterlyNormals/README.md` and `PainterlyNormals/PROPOSAL.md`.
- Painter is installed (12.2.1); Substance Designer is NOT installed.
- Plugin source: `PainterlyNormals/plugin/pn_tool/`; installed as a junction into
  `Documents/Adobe/Adobe Substance 3D Painter/python/plugins/pn_tool`.
- Continue from the “Next concrete step” above.

### 2026-12-07/08 — Dec 1 slice attempt (UE Python + manual EUW)
- **Done**
  - Installed/confirmed UE 5.8 available; project `ToonLightTool.uproject` created and copied into repo.
  - Built UE Python scripts in `Tools/` (`build_dec1_slice.py`, `create_euw.py`) to create assets.
  - Created `/Game/RP2/MPC_ToonLight` and `/Game/RP2/M_ToonLight` via script.
  - Created `/Game/RP2/EUW_ToonLightTool`; user manually added slider + OnValueChanged -> Set Scalar Parameter Value (LightIntensity) wiring.
  - Synced UE assets into repo.
- **Problems / blockers**
  - Could not fully automate UE UMG designer/graph wiring (UIA can't see UE controls; UE Python widget-tree/graph API limited/fragile).
  - EUW was opened in editor when script tried to delete/rebuild it, causing a failed delete/corrupt-package warning; recovered by deleting uasset on disk and restarting UE.
  - Current blocker: test mesh stays black when moving slider (needs debug).
- **Next**
  - Open `MPC_ToonLight` and confirm slider updates `LightIntensity`.
  - If not updating: fix EUW binding (collection/param name/value pin).
  - If updating but mesh still black: debug `M_ToonLight` graph (MPC param names, normal/light dot, default light direction, emissive output) and test with known values.
  - Once working: Save All, sync assets to repo, commit Dec 1 milestone, record quick proof.

### 2026-12-12 — Direction change: Painterly Normals tool (Substance Painter)
- **Context**
  - User paused the UE toon-light tool and asked to recreate the technique behind
    ABN Painterly Normals (`https://aysuhoscan.gumroad.com/l/abntools`) for use on a
    model they are working on.
- **Done**
  - Researched the reference product and 80.lv coverage: albedo/value → stylized normal
    detail, manual painting, 30 brush styles, direction/erase, DirectX/WSN controls,
    UDIM, seam fix, roughness variation.
  - Environment recon:
    - Substance 3D Painter **12.2.1** installed and running.
    - Substance 3D Designer **not** installed → no custom `.sbsar` authoring.
    - Verified Painter Python API: layer stack insert/source/active channels, texture
      export with JSON config, resource import, PySide6 dock/toolbar/menu, events.
    - Verified stock effects available (`height_to_normal`, `height_adjust`, `blur`,
      `blur_directional`, `sharpen`, `grayscale_conversion`, `stylization`,
      `matfx_oil_paint`, `highpass`, `warp`, `posterize`, `threshold`).
    - Noted Painter API does not expose filter-effect parameters → parameters must live
      in our own GUI.
  - Wrote [`PainterlyNormals/PROPOSAL.md`](PainterlyNormals/PROPOSAL.md): options,
    recommended external-processor + plugin architecture, algorithm, style system,
    GUI, milestones, risks, validation.
  - Added [`PainterlyNormals/README.md`](PainterlyNormals/README.md).
- **Decisions**
  - Build **Option B** first: Painter plugin exports BaseColor/Normal, a pure-Python
    processor generates the painterly normal, plugin imports it and applies a
    normal-only fill layer (mask stays paintable → erase).
  - Keep Option C (custom SBSAR in Designer) as the post-showcase "native" upgrade.
  - Plugin math must be portable 1:1 into a Designer graph later.
- **Problems / blockers**
  - No Designer → cannot ship a live SBSAR version by Dec 15.
  - Button-based regeneration (a few seconds at 1–2K) instead of live-while-painting.
  - Export color management and tangent-space normal blending need validation.
- **Next**
  - M1: plugin skeleton (menu + dock), export/import round-trip, processor v0
    (luminance → high-pass → height → normal), apply as normal-only fill layer.
  - Test on the user's current model; confirm baked maps and working resolution.

### 2026-12-13 — PN Tool M1 implementation
- **Done**
  - Built `PainterlyNormals/plugin/pn_tool/`:
    - `__init__.py`: Painter plugin start/close, **PN Tool** menu, **PN** toolbar button.
    - `dock.py`: PySide6 dock with style/response/options controls, Apply/Reset/Open Cache,
      log view, and a worker `QThread` that runs only the external processor.
    - `bridge.py`: Painter-side export (Base Color + `Normal_OpenGL` virtual map) →
      processor subprocess → import PNG → normal-only fill layer + white mask.
    - `config.py`: `%LOCALAPPDATA%\PNTool` prefs/cache, interpreter discovery, caching.
    - `core/processor.py`: sRGB→linear luminance, FFT high-pass, anisotropic stroke blur,
      breakup/grain/contrast, wrapped-gradient seam fix, whiteout normal blend, DirectX flip.
    - `core/styles.py`: 8 parameter families (Oil, Dry Brush, Ink, Chalk, Soft Wash,
      Stipple, Oil + Chalk, Ink + Wash).
    - `core/run.py`: CLI entry point; tolerates BOM in params JSON.
  - `PainterlyNormals/tests/test_processor.py`: standalone checks for every style, DirectX
    green flip, height preview. All pass with the bundled interpreter.
  - Installed NumPy 2.5.5 + Pillow 13.0.0 into Painter's bundled Python user site.
  - Installed the plugin as a directory junction in
    `Documents/Adobe/Adobe Substance 3D Painter/python/plugins/pn_tool`.
  - Updated `PainterlyNormals/README.md` to match the implementation.
- **Problems / blockers**
  - **Windows Store Python sandboxing:** the `python.exe` alias redirects `%LOCALAPPDATA%`
    into `...\Packages\PythonSoftwareFoundation...\LocalCache`, so generated maps were
    invisible to Painter. Fixed by preferring Painter's bundled `pythonsdk\python.exe`
    and by adding a filesystem write probe that rejects Store Python.
  - BOM in params JSON caused `json.load` to fail; fixed with `utf-8-sig`.
  - UI logging was removed from the worker thread (Qt/widget access off the main thread is unsafe).
  - Plugin has not been loaded in a live Painter session yet; Painter is currently running
    with the user's project open, so the plugin needs a restart to appear.
- **Validation**
  - Processor warm runtime ≈ 0.25 s at 512 px; all 7 tested style families produced
    non-flat normal responses.
  - Interpreter probe ≈ 0.31 s first call, ≈ 0.004 s cached.
  - Seam fix changes only border gradients (interior unchanged).
- **Next**
  - Save the Painter project, restart Painter, then open **PN Tool** and press **Apply**.
  - Verify: normal detail appears, DirectX toggle flips green, mask paints strokes away.
  - Then commit/push M1 and record any tuning needed for the 2K model.

### 2026-12-13 — Live 2K test + normal visibility fix
- **Done**
  - Live round trip succeeded on `C:\Users\alfre\Desktop\SUBS_EXP.spp`, texture set
    `Shirt_M`: exported Base Color + Normal, generated a 2048² painterly normal in ~3.1 s,
    and created the `PN Painterly Normals` normal-only fill layer with no errors.
  - Hid the existing `PN Painterly Normals` layer during export so re-applying does not
    feed the previous generated normal back into the processor.
- **Problem**
  - First result looked flat: the generated normal tilted only **0.76° mean / 3.71° p99**.
    The height→normal gradient was applied in pixel units, so higher resolutions produced
    a weaker slope (fine at 512 px, invisible at 2K).
- **Fix**
  - Added `_SLOPE_SCALE_PER_PIXEL = 9.0 / 2048.0` and multiply the gradients by the image's
    short edge, making the tilt resolution-independent.
- **Validation (real `Shirt_M` exports, 2048²)**
  - strength 1.0 → mean **5.4°** / p95 15.0° / p99 29.6° (≈7× stronger than before)
  - strength 1.5 → 7.8° / 21.9° / 40.3°
  - strength 2.0 → 10.2° / 28.2° / 48.5°
  - strength 3.0 → 14.5° / 38.8° / 59.6°
  - `tests/test_processor.py` now asserts p95 tilt > 8° and that 512 px vs 1K mean tilt
    stays within 2× (measured ratio 0.98). Full suite passes with the bundled interpreter.
- **Next**
  - Re-apply in Painter; raise **Normal intensity** to 1.5–2.5 if more relief is wanted.
  - Longer term: resource reuse, UDIM, preset saving (see README limitations).

### 2026-12-13 — Native painterly stack + radial angle control
- **Decision**
  - Recreate the user's native recipe instead of the external processor: Fill layer +
    stock **Light** generator + stock **Blur Slope** filter + paintable mask.
  - Keep the legacy NumPy/Pillow round trip in `bridge.py` / `core/` as reference only.
- **Done**
  - Inspected `SUBS_EXP.spp` (HDF5, `paint/document.bin`) with `h5py` installed into
    Painter's bundled Python to read the actual `Shirt_M` Light/Blur Slope parameters:
    Light `invert=1`, `Horizontal_Angle=0.25` (90°), `Vertical_Angle=0.25`,
    `Highlight_Glossiness=0.5`, `Highlight_Level=0`, `light_attenuation=0.57`;
    Blur Slope `intensity=0.337`, `intensity_divider=1`, `mode_blend=1`, `quality=1.0`,
    `source_type=0` (Default Noise), `noise_*` defaults.
  - Added `plugin/pn_tool/native.py`:
    - finds stock `Light` (generator) and `Blur Slope` (filter) via `resource.search`,
    - removes any previous `PN Painterly Normals` layer,
    - inserts a Normal-only Fill layer at the top of the active stack,
    - inserts the Light generator inside it and binds baked **World Space Normal** and
      **Position** via `set_source`,
    - sets Light parameters with `source.set_parameters`,
    - inserts the Blur Slope filter **above** the generator so it filters its output,
    - adds a white mask and sets Normal-channel opacity.
  - Rewrote `dock.py` around the native stack: custom PySide6 `AngleDial` (radial light
    angle), Light / Blur Slope / Layer groups, Apply / Reset, log view, prefs persistence.
  - Replaced `config.DEFAULTS` with the native Light/Blur/Layer values.
- **API checks against bundled docs**
  - `get_root_layer_nodes(stack)` takes the stack argument (fixed).
  - `InsertPosition.from_textureset_stack`, `inside_node`, `above_node` confirmed.
  - `insert_generator_effect` / `insert_filter_effect` require a `ResourceID`.
  - `TextureSet.get_mesh_map_resource(usage)` returns a `ResourceID`; `set_source`
    accepts it.
  - Boolean/int parameters must be passed as integers.
- **Validation**
  - `py_compile` passes for `native.py`, `dock.py`, `config.py` with Painter's bundled
    interpreter.
  - Live test pending: the running Painter session still has the old dock loaded.
- **Next**
  - Restart Painter (or reload the plugin) and press **Apply** on `Shirt_M`.
  - Confirm stack order `PN Painterly Normals → Light → Blur Slope → Mask`, no parameter
    warnings in the dock log, and visible Normal-channel detail.
  - Tune `config.DEFAULTS` if the light is too weak/strong, then commit and push.

