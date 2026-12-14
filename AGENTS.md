# Green Defense — chat.z.ai Agent Mode instructions

This project is being continued in the **chat.z.ai website**, not ZCode desktop. Do not direct the user to install ZCode or AutoClaw.

## Start the work without asking the user for an upload

The verified M4.4 source is already public on GitHub. Download it directly from the Release URL below, from your own workspace terminal. Do not rely on the chat attachment uploader.

URL:
https://github.com/shahzadeh1377/javad1377/releases/download/new/green-defense-stage1-m44-source.zip

Expected size: 5,556,194 bytes
Expected SHA-256: 1dff61f5fd19b7f73d38c2f8dcdf36a4659e8d25f79ef533e1ca52b98e13ef9a

1. Confirm the current working directory and inspect the actual filesystem and git status before editing.
2. Keep all work under the workspace root (chat.z.ai Agent Mode commonly uses /home/z/my-project). Do not write to /tmp, home, or system folders.
3. Download the Release asset using curl/wget or Python requests with redirect support and a bounded retry. First test network access to the Release URL.
4. Verify exact byte size and SHA-256, then run ZIP integrity validation before extraction. If a download attempt fails, retry once with an alternate downloader. If both fail, report the exact network/status error and stop; never ask the user to upload the same ZIP.
5. Extract to a clean `game/` subfolder. Inspect the archive before extraction and locate its real project root (package.json, runtime source, assets and tests). Do not overwrite the Agent workspace scaffold.
6. Read `handoff/M4.5-GLM/README.md` and `handoff/M4.5-GLM/EXECUTION-DIRECTIVE.md` in the extracted project or fetch those documents from the public branch if they are not in the archive.
7. Do implementation and QA in this same Agent task. Do not stop after an audit or plan, and do not ask the user to say “continue”. The user expects implementation.

## chat.z.ai workspace persistence and file delivery

The chat.z.ai Agent workspace is temporary. Do not assume uncommitted changes or background processes survive another user turn. Commit checkpoints and final deliverables before ending this task.

The user-visible “All files in task” panel is populated from committed files in `download/`. Create deliverables inside `/home/z/my-project/download/` (or the verified workspace-root `download/` directory), then stage them explicitly even when ignored:

`git add -f download/green-defense-stage1-m45-source.zip download/green-defense-stage1-m45.html download/M4.5-CHANGELOG.md download/M4.5-QA-report.md download/M4.5-QA-results.json download/M4.5-SHA256SUMS.txt download/M4.5-enemy-contact-sheet.png download/M4.5-desktop.png download/M4.5-mobile.png`

Commit before the turn ends. Confirm the commit contains the files and `git status` is clean. Do not assume that merely creating a file makes it visible in the task panel. If there is no git repository or the task-panel commit mechanism is unavailable, state that precisely and use whatever native file artifact mechanism the website exposes; do not claim delivery succeeded until verified.

Do not push to any remote or modify the user's GitHub repository. No GitHub write credentials were provided. Deliver the updated source ZIP, standalone HTML, QA evidence, and screenshots in the chat.z.ai task files.

## Non-negotiable Stage 1 scope

- Existing three playable guardians only: Dewbell, Thornloom, Cairnroot.
- Existing four waves and 25 scheduled enemies only.
- No new plants, enemies, levels, currencies, bosses, upgrades, worlds, or progression.
- Preserve gameplay numbers, collision, targeting, spawn timing, lane rules, win/loss rules, and all 41 runtime OGG audio files.
- Read runtime code to verify which enemy archetypes and assets are actually active before changing them.

## Visual and gameplay priorities

1. Enemy locomotion first. Distinct, natural motion by species. Briar Skitter is low, quick and quadrupedal with believable planted-foot contacts; Spore Ravager is fungal and heavy with deliberate weight transfer; Ruin Thornback is armored and weighty; Feral Gloamling is spectral and hovering rather than fake-legged walking. Use actual authored frames or a proper articulated rig, stable pivots, foot planting, gait synchronized to movement speed, anticipation, follow-through, and unique attack/hit/death states. No sliding, teleporting, arbitrary jitter, or whole-sprite wobble as the main locomotion solution.
2. Guardian-specific attacks. Dewbell remains a cyan Dewlight resource producer and does not gain a generic weapon. Thornloom uses its body-integrated organic bloom cannon and coral barbed petal-seed; synchronize projectile creation exactly to the release frame. Cairnroot remains a defensive rootstone character with mineral/rune impact language, not a generic shooter.
3. Preserve the existing Stage 1 look, mobile performance and audio. No scope expansion.

## Required delivery

- Updated M4.5 source ZIP.
- Fresh standalone HTML generated from that exact source revision.
- Changelog, human-readable QA report and machine-readable QA results.
- Integrated enemy animation contact sheet/state preview.
- Real desktop and landscape-mobile runtime screenshots.
- Exact file sizes and SHA-256 hashes.

Run the tests and browser/runtime checks available in this environment. Historical M4.4 QA is not evidence that M4.5 passes. Never claim official Vite build, Vitest, Android content://, or physical-speaker checks unless actually executed. Mark unavailable checks BLOCKED / NOT RUN, not PASS. Do not fabricate screenshots, hashes, or pass counts.
