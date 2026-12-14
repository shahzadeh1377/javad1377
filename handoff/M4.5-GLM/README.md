# Green Defense — M4.5 GLM Start Handoff

This branch is a text-only handoff index for the M4.5 continuation. It does not modify main.

## Start here

1. Download the complete handoff bundle attached in the ChatGPT conversation: green-defense-M4.5-GLM-handoff.zip.
2. Upload that ZIP to GLM and ask it to read START_HERE.md and execute GLM_EXECUTION_PROMPT.md completely.
3. The editable M4.4 source archive is also available as a standalone Release asset:
https://github.com/shahzadeh1377/javad1377/releases/download/new/green-defense-stage1-m44-source.zip
4. GLM must return a real M4.5 source ZIP and a regenerated standalone HTML from the same revision, plus QA evidence and hashes.

## Verified baseline inputs

- M4.4 source: 5,556,194 bytes
- SHA-256: 1dff61f5fd19b7f73d38c2f8dcdf36a4659e8d25f79ef533e1ca52b98e13ef9a
- ZIP integrity: PASS
- M4.4 standalone HTML: 7,915,977 bytes
- HTML SHA-256: 3f7c5a1c4a5941e48489bce601bf510434977976efa6dd11d3cd10ec759a3be0

The complete handoff bundle includes both verified inputs, M4.4 QA report/results, project rules, and the full execution prompt. The source archive is the editable source of truth; the standalone HTML is a runtime reference.

## M4.5 scope and priority

Stage 1 only: keep the existing three guardians, four waves, and 25 scheduled enemies. Do not add content or progression.

1. First priority: natural, species-specific motion for the active enemies. Grounded creatures need real planted-foot locomotion and believable weight transfer; the spectral Gloamling should hover naturally, not walk on fake legs. No whole-sprite wobble as a substitute.
2. Second priority: finish guardian-specific action feedback. Dewbell remains a Dewlight resource producer; Thornloom's integrated bloom cannon releases a barbed coral petal-seed on the authored release event; Cairnroot remains a rootstone defender, not a generic shooter.
3. Preserve gameplay numbers, audio, mobile performance and existing Stage 1 schedule.
4. Integrate all art/code into the live game, regenerate the standalone HTML, and report PASS / FAIL / BLOCKED truthfully.

## Historical QA limits

M4.4 recorded 152/152 offline compatibility checks and 98 animation checks passing, plus Chromium desktop/mobile smoke checks. These are historical M4.4 results, not M4.5 results. Official Vite build/Vitest and physical Android content:// / speaker checks were not run in that environment.