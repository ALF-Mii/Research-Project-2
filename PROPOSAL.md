# Research Project 2 – Proposal

**Course:** Programming for Animators – SVA (Fall 2026)  
**Student:** Alfredo M.  
**Due:** Mon Nov 23 23:59 ET (same night as RP 1)  
**Status:** Approved (with feedback adjustments below)

---

## 1. Project in one sentence
An Unreal Engine tool that lets animators author custom painterly & toon lighting looks directly in-editor, with live preview and reusable lighting presets.

## 2. Why this one
- Extends the rig-driven, style-aware workflow we built in RP1 (squash & stretch in Maya) into a **real-time engine** workflow.
- Provides **immediate visual feedback** for stylized lighting, which is hard to iterate on with slower/offline shading workflows.
- Afterward I’ll be able to **design, iterate, and share toon/painterly lighting setups** in Unreal without hand-authoring a new shader setup each time, speeding up concept-art and previz for stylized scenes.

## 3. What you’ll show (Dec 15)
- An in-editor tool UI (Editor Utility Widget) with controls for painterly/toon lighting (light direction/color/intensity, shadow/toon steps, paint-mask influence).
- A toon/painterly material on a test character/mesh that reacts live to the tool controls.
- Painted or preset-driven mask input (using Unreal Mesh Paint mode where possible) feeding the stylized look.
- Reusable lighting presets saved as Unreal Data Assets (`.uasset`) that can be loaded/switched and migrated to another project.
- A short demo reel (1–3 min for submission; 7–8 min live showcase) showing the tool working.

## 4. Three-week schedule
| Week | Milestone (date) | Deliverable |
|------|------------------|-------------|
| **Week 1** (by **Dec 1**) | Foundations | UE5 project + toon material on a test mesh lit from a Material Parameter Collection (MPC), with one slider in an Editor Utility Widget that moves/controls the light. |
| **Week 2** (by **Dec 8**) | Mask + painterly controls | Integrate mask-driven stylized lighting (start with Unreal Mesh Paint / texture masks) and expose key painterly/toon controls in the UI with live preview. |
| **Week 3** (by **Dec 14**) | Presets + polish + demo | Save/load lighting presets as Data Assets, polish UI, document usage, record demo video, and prepare showcase. |

## 5. Smallest viable version (still counts)
If live/custom painting is too risky, the smallest version will use **Unreal’s existing Mesh Paint mode or pre-baked mask textures** as the mask input, with the tool focused on:
- toon/painterly material response,
- MPC-driven light controls,
- Editor Utility Widget UI,
- save/load/switch lighting presets (Data Assets).

This still proves the core idea: an animator-friendly in-editor stylized lighting workflow with reusable presets.

## 6. Riskiest part
| Risk | Why it’s risky | Mitigation |
|------|----------------|------------|
| Live paint pipeline in UE editor | Real-time paint/render-target workflows can be buggy or slow; UV/hit-result requirements add setup complexity. | Start with Unreal’s built-in Mesh Paint mode. If custom brush is needed: line trace → Find Collision UV → Draw Material to Render Target; enable “Support UV From Hit Results”, use static meshes with clean non-overlapping UVs. |
| Toon lighting vs Unreal’s default lit pipeline | Standard lights don’t map cleanly to a stylized per-light toon look. | Use an **Unlit** material driven by a **Material Parameter Collection** (light direction/color/params) written by the tool. |
| UI learning curve (Slate/C++ vs speed) | Slate/C++ is slower to iterate on. | Start with an **Editor Utility Widget** (no compile) scripted with Blueprints/Python. |
| Scope/time | RP2 is bigger and real-time-engine work is new. | Keep Dec 1 milestone tiny and working; keep a session NOTES log; fall back to mask presets + MPC controls if painting blocks progress. |

## 7. Feedback applied (from instructor/agent)
- **Approved** (start early, keep a schedule; usage is a concern).
- Use **Editor Utility Widget** first (no Qt in Unreal editor; avoid C++ compile early).
- Try **Unreal Mesh Paint mode** before building a custom paint system.
- If custom brush is needed: line trace → `Find Collision UV` → `Draw Material to Render Target` (requires “Support UV From Hit Results”, trace complex; paint static meshes with clean non-overlapping UVs).
- Use an **Unlit** toon material with light direction/color driven by a **Material Parameter Collection**.
- Save presets as **Data Assets** (`.uasset`); use **Migrate** for cross-project transfer (no separate export step).
- Keep `NOTES.md` updated every session (what works / what’s next / what broke).
- **Dec 1 milestone:** toon material on a test mesh, lit from an MPC, with one slider in an Editor Utility Widget that moves the light.
