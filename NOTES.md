# NOTES (Session Log)

Running log for Research Project 2 so work can be picked up quickly across sessions/agents.

**Rule:** update this at the end of every working session.

## Current status
- **Date:** 2026-12-08
- **Phase:** Dec 1 milestone in progress (backend done, EUW wiring needs debug)
- **What works:** Proposal + feedback captured; repo connected/pushed; UE 5.8 installed; `ToonLightTool.uproject` created; `/Game/RP2/MPC_ToonLight` and `/Game/RP2/M_ToonLight` created via UE Python script; `/Game/RP2/EUW_ToonLightTool` exists and has slider + OnValueChanged wiring (manual).
- **What doesn't work yet:** Slider/EUW does not visibly change lighting on test mesh yet (mesh stays black) — needs debug (check MPC value updates, material/MPC binding, light direction). No mask/preset system.
- **Next concrete step:** Debug why `M_ToonLight` stays black: (1) confirm EUW slider updates `MPC_ToonLight.LightIntensity`, (2) confirm material reads MPC, (3) adjust default light direction/intensity or material graph if needed, (4) verify live change on test mesh, then commit.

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
- Check `README.md` for the current plan/run instructions.
- Confirm UE version and open the Unreal project.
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

