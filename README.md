# Research Project 2: Painterly / Toon Lighting Tool (Unreal Engine)

**Course:** Programming for Animators – SVA (Fall 2026)  
**Student:** Alfredo M.  
**Engine:** Unreal Engine 5.8  
**Project:** `ToonLightTool.uproject`  
**Status:** In progress (proposal approved, UE project created)

An in-editor Unreal Engine tool for authoring stylized **painterly/toon lighting** looks with live preview and reusable presets. The goal is to make stylized lighting iteration fast and animator-friendly (instead of manually rebuilding shader/material setups for each look).

> This project is being developed as a follow-up to RP1 (Maya squash & stretch rigging tool), shifting from Maya rigging into a real-time engine workflow.

> **Update (2026-12-12):** Work has shifted to a new painterly tool prototype — an
> ABN-inspired **painterly normals** workflow for Substance 3D Painter. Proposal and
> status live in [`PainterlyNormals/`](PainterlyNormals/PROPOSAL.md). The Unreal
> toon-light work below is paused, not deleted.

---

## What I Set Out To Do

Build a small Unreal Engine tool that lets an animator:
- control a toon/painterly lighting look through a simple in-editor UI,
- preview changes live on a test mesh/character,
- use painted masks (or preset masks) to drive stylized shading,
- save/load reusable lighting presets.

**Approved scope (adjusted by feedback):**
- Start with an **Editor Utility Widget** (Blueprint/Python) for fast iteration (no Slate/C++ required at first).
- Use an **Unlit toon/painterly material** driven by a **Material Parameter Collection (MPC)**.
- Try Unreal’s built-in **Mesh Paint mode** before building a custom paint system.
- Save presets as **Data Assets** (`.uasset`) and use Unreal’s **Migrate** workflow to move them between projects.

See [`PROPOSAL.md`](PROPOSAL.md) for the full proposal and feedback adjustments.

---

## What I Made (So Far)

- Project planning/scaffold started (this repo structure).
- Proposal captured and revised to match instructor/agent feedback.
- Session log created in [`NOTES.md`](NOTES.md) (updated every session).
- Unreal Engine 5.8 project created: `ToonLightTool.uproject` (Blank Blueprint project, base Config/Content included).

**Not built yet (next milestone):**
- Toon material lit from MPC
- Editor Utility Widget with one light-control slider
- Mask-driven painterly/toon look
- Preset save/load (Data Assets)

---

## How To Run It (Current / Planned)

### Current (repo only)
1. Clone/download this repo.
2. Read [`NOTES.md`](NOTES.md) for the latest status and next steps.
3. Read [`PROPOSAL.md`](PROPOSAL.md) for the planned scope and milestones.

### Run (UE project)
1. Open `ToonLightTool.uproject` in **Unreal Engine 5.8**.
2. Open the main test level/map (to be named once created).
3. (Planned) Open the **Editor Utility Widget** tool panel.
4. (Planned) Use the slider/controls to adjust toon/painterly light settings (driven by a Material Parameter Collection).
5. (Planned) Paint/select a mask and switch lighting presets (Data Assets).

> I will update this section with exact UE version, asset names, and click-by-click run steps as the project is implemented.

---

## What I Learned (So Far)

- Scoping matters more in a real-time engine project: the fastest path to a working result is a tiny vertical slice (material + MPC + one UI slider) before adding painting/preset systems.
- Unreal already has workflows (Mesh Paint, Data Assets, Migrate) that can replace risky custom systems if used well.

---

## What Doesn't Work Yet

- No Unreal project/files yet.
- No toon/painterly material implemented yet.
- No Editor Utility Widget UI yet.
- No mask-paint integration yet.
- No preset save/load system yet.
- No demo recording yet.

---

## What I'd Do Next

1. **Dec 1 milestone (first working slice):**
   - Create the UE5 project.
   - Build an unlit toon material on a test mesh.
   - Drive light direction/color via a Material Parameter Collection.
   - Add one Editor Utility Widget slider that controls the light.
2. **Dec 8 milestone:**
   - Integrate mask-driven look (Mesh Paint / mask texture first).
   - Add painterly/toon controls (bands, softness, hatch/paint influence).
3. **Dec 14 milestone:**
   - Save/load presets as Data Assets.
   - Polish UI and record the 1–3 minute demo.
   - Finalize README for a stranger.

---

## Repository Contents

- `README.md` — project overview, run instructions, progress, and reflection
- `PROPOSAL.md` — approved proposal + feedback adjustments
- `NOTES.md` — session-by-session progress log (what works / what’s next / what broke)
- `PainterlyNormals/` — new tool prototype: proposal + README for the Substance Painter
  painterly-normals workflow
- `.gitignore` — Unreal/OS ignores

---

## Demo / Recording

- Demo video: *TBD (will be linked here)*

## Notes on Process

This repo will use small, frequent commits with real messages across the project timeline (per assignment requirements). `NOTES.md` is kept current so work can resume quickly between sessions.