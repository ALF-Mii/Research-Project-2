# NOTES (Session Log)

Running log for Research Project 2 so work can be picked up quickly across sessions/agents.

**Rule:** update this at the end of every working session.

## Current status
- **Date:** 2026-12-07
- **Phase:** Planning / project setup
- **What works:** Proposal + feedback captured; local scaffold created; git remote connected to https://github.com/ALF-Mii/Research-Project-2 and pushed.
- **What doesn't work yet:** Unreal Engine not confirmed/installed on this machine (Epic Games Launcher appears installed, but UE version install needs Epic sign-in/UI); no UE project; no toon material; no Editor Utility Widget; no presets.
- **Next concrete step (Dec 1 milestone):** Install/confirm UE5, create UE project, make an unlit toon material on a test mesh lit from a Material Parameter Collection (MPC), and add one Editor Utility Widget slider that moves/controls the light.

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
  - Unreal Engine not confirmed installed on this machine (Epic Games Launcher appears installed already). UE install requires Epic account sign-in and launcher UI/download.
  - Unreal project not created yet (needs UE5 installed/project setup in editor).
  - Need to confirm UE version installed and target project name/path conventions.
- **Next**
  - Install/confirm UE5 (via Epic Games Launcher).
  - Create Unreal project `UnrealPainterlyLighting` (or agreed name).
  - Build Dec 1 milestone: unlit toon material + MPC + EUW slider controlling light direction/color.

## Quick pickup checklist
- Read this file first.
- Check `README.md` for the current plan/run instructions.
- Confirm UE version and open the Unreal project.
- Continue from the “Next concrete step” above.
