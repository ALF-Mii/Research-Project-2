# NOTES (Session Log)

Running log for Research Project 2 so work can be picked up quickly across sessions/agents.

**Rule:** update this at the end of every working session.

## Current status
- **Date:** 2026-12-07
- **Phase:** UE project created / starting Dec 1 milestone
- **What works:** Proposal + feedback captured; repo connected and pushed; UE 5.8 installed; `ToonLightTool.uproject` created; `/Game/RP2/MPC_ToonLight` and `/Game/RP2/M_ToonLight` (unlit toon material driven by MPC) created via UE Python script.
- **What doesn't work yet:** No Editor Utility Widget yet; no test level/material assignment recorded; no mask/preset system.
- **Next concrete step (Dec 1 milestone):** Create `EUW_ToonLightTool` with one slider that updates MPC light direction/intensity and verify live preview on a test mesh.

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
