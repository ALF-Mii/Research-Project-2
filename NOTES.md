# NOTES (Session Log)

Running log for Research Project 2 so work can be picked up quickly across sessions/agents.

**Rule:** update this at the end of every working session.

## Current status
- **Date:** 2026-12-12
- **Phase:** Direction change — new tool prototype (Painterly Normals for Substance Painter). UE toon-light tool is paused.
- **What works:** `MPC_ToonLight`, `M_ToonLight`, `EUW_ToonLightTool` exist in the UE project (paused; mesh still stays black when moving the slider). New: ABN-style painterly-normals proposal written and committed under [`PainterlyNormals/`](PainterlyNormals/PROPOSAL.md); Painter 12.2.1 environment recon done.
- **What doesn't work yet:** UE toon light still needs debug if resumed. Painterly Normals tool has no code yet (proposal only).
- **Next concrete step:** Start PN Tool M1 — plugin skeleton, export/import round-trip, luminance → height → normal prototype, apply as a normal-only fill layer on the user's model.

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
- For the active work: read `PainterlyNormals/PROPOSAL.md`.
- Painter is installed (12.2.1); Substance Designer is NOT installed.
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

