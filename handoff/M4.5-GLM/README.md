# Green Defense — M4.5 GLM Start Handoff

This branch is now a **direct ZCode workspace bootstrap**. No ZIP upload is required.

## One-time setup

1. Open this repository branch as a local project in the official Z.ai ZCode desktop app.
2. ZCode automatically reads the root `AGENTS.md` at the start of a task.
3. In a new task, enter this Goal Mode command:

   `/goal Finish M4.5 Stage 1 implementation, regenerate the standalone HTML from the same source revision, run the available QA, and produce all required artifacts and hashes. Do not stop until all achievable checks pass and unavailable checks are explicitly marked BLOCKED / NOT RUN.`

4. The Agent downloads the public M4.4 source Release asset itself, verifies its SHA-256, extracts it into `game/`, and begins implementation. Do not attach or upload an archive.

You can also invoke the project's saved `/m45-stage1` command from the slash-command menu.

## Source available to the Agent

- Direct Release URL: https://github.com/shahzadeh1377/javad1377/releases/download/new/green-defense-stage1-m44-source.zip
- Size: **5,556,194 bytes**
- SHA-256: `1dff61f5fd19b7f73d38c2f8dcdf36a4659e8d25f79ef533e1ca52b98e13ef9a`
- The source ZIP is public and the ZIP integrity was verified when prepared.

The current Release contains the M4.4 source ZIP and the older M3 archive. It does **not** contain a standalone M4.4 HTML attachment. GLM must generate a fresh standalone HTML from the updated M4.5 source.

## M4.5 scope and priority

Stage 1 only: keep the existing three guardians, four waves, and 25 scheduled enemies. Do not add content or progression.

1. First priority: natural, species-specific motion for active enemies. Grounded creatures need planted-foot locomotion and believable weight transfer; the spectral Gloamling should hover naturally, not walk on fake legs. No whole-sprite wobble as a substitute.
2. Second priority: finish guardian-specific action feedback. Dewbell remains a Dewlight resource producer; Thornloom's integrated bloom cannon releases a barbed coral petal-seed on the authored release event; Cairnroot remains a rootstone defender, not a generic shooter.
3. Preserve gameplay numbers, audio, mobile performance and existing Stage 1 schedule.
4. Integrate changes into the live game, regenerate standalone HTML from the same source revision, and report PASS / FAIL / BLOCKED truthfully.

## Historical QA limits

M4.4 recorded 152/152 offline compatibility checks and 98 animation checks passing, plus Chromium desktop/mobile smoke checks. These are historical M4.4 results, not M4.5 results. Official Vite build/Vitest and physical Android content:// / speaker checks were not run in that environment.
