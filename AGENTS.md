# Green Defense — M4.5 ZCode workspace instructions

You are the coding agent operating in the official Z.ai ZCode workspace. These instructions are the project's source of truth for starting M4.5.

## Start automatically; never request an upload

At the beginning of the first task:
1. Read `handoff/M4.5-GLM/README.md` and `handoff/M4.5-GLM/EXECUTION-DIRECTIVE.md`.
2. Inspect the current Git branch and working tree. Expected starting branch: `handoff/m45-glm-start`.
3. Do **not** ask the user to attach, upload, drag-and-drop, or paste the source ZIP. The M4.4 archive is a public GitHub Release asset. Download it yourself from:
   `https://github.com/shahzadeh1377/javad1377/releases/download/new/green-defense-stage1-m44-source.zip`
4. Save the archive in a temporary folder outside the Git working tree (e.g. OS temp directory). Expected byte size: `5556194`. Expected SHA-256:
   `1dff61f5fd19b7f73d38c2f8dcdf36a4659e8d25f79ef533e1ca52b98e13ef9a`.
5. Verify the byte size, SHA-256, and ZIP integrity before extraction. If any verification fails, delete the partial download and retry once. If it still fails, report the exact error; do not ask for a user upload.
6. Extract the verified archive into a new `game/` folder in this workspace. Inspect the archive layout first and identify the actual project root (package.json, source entry points, assets, tests). Do not arbitrarily flatten paths or overwrite existing files.
7. Create or switch to `work/m45-stage1` before making source changes. Keep `main` untouched. Keep the original ZIP outside the Git working tree; do not commit the downloaded archive.

## Execute, do not stop at a plan

After bootstrap, proceed directly to the M4.5 implementation defined in `handoff/M4.5-GLM/EXECUTION-DIRECTIVE.md`. The user wants working code and tested deliverables, not another plan or a request to attach files. Use ZCode Goal Mode with the checkable objective: **Finish M4.5 Stage 1 implementation, regenerate the standalone HTML from the same source revision, run the available QA, and produce all required artifacts and hashes; do not stop until all achievable checks pass and every unavailable check is explicitly marked BLOCKED / NOT RUN.**

If you are not already in Goal Mode, continue the task with iterative implementation and verification rather than stopping after inspection.

## Non-negotiable Stage 1 scope

- Existing three playable guardians only: Dewbell, Thornloom, Cairnroot.
- Existing four waves and 25 scheduled enemies only.
- No new plants, enemies, levels, currencies, bosses, upgrades, worlds, or progression.
- Preserve gameplay numbers, collision, targeting, spawn timing, lane rules, win/loss rules, and audio.
- Read actual runtime source to confirm which enemies/assets are active before changing them.

## Visual and gameplay priorities

1. **Enemy locomotion first.** Distinct natural motion by species. Briar Skitter is low, quick and quadrupedal with grounded foot contacts; Spore Ravager is fungal and heavy with deliberate weight transfer; Ruin Thornback is armored and weighty; Feral Gloamling is spectral and hovering rather than fake-legged walking. Use actual frame animation or a well-structured articulated rig, stable pivots, foot planting, gait synchronized to movement speed, anticipation, follow-through, and unique attack/hit/death states. No foot sliding, teleporting, random jitter, or whole-sprite wobble as a substitute.
2. **Guardian-specific attacks.** Dewbell creates cyan Dewlight and is not turned into a generic shooter. Thornloom uses its body-integrated organic bloom cannon and coral barbed petal-seed, with projectile creation synchronized to the actual release frame. Cairnroot uses rootstone/stone defensive impact language and is not given a generic bullet.
3. Keep the art readable and lively on desktop and landscape mobile. Preserve the current Stage 1 look and all audio.

## Required deliverables

- Updated M4.5 source ZIP.
- New standalone HTML generated from that exact source revision.
- Changelog, human-readable QA report and machine-readable QA results.
- Integrated enemy animation contact sheet/state preview.
- Real desktop and landscape-mobile runtime screenshots.
- Exact file sizes and SHA-256 hashes.
- Commit source changes and the small QA/handoff files to `work/m45-stage1`. Keep large generated binaries as workflow artifacts or Release assets if appropriate. Do not modify `main`.

## Truthful verification

Run the tests and browser/runtime checks available in the workspace. Report exact commands and results. Historical M4.4 QA is not evidence that M4.5 passes. Never claim official Vite build, Vitest, Android content://, or physical-device speaker checks unless they were actually run. Mark them BLOCKED / NOT RUN when unavailable. Do not fake screenshots, hashes, or pass counts.
