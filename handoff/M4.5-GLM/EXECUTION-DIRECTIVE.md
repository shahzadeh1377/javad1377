# M4.5 EXECUTION DIRECTIVE

Read the full GLM_EXECUTION_PROMPT.md in the supplied green-defense-M4.5-GLM-handoff.zip. This branch is only a concise index; the ZIP contains the complete instructions and inputs.

You are expected to IMPLEMENT, integrate, test, and deliver—not only propose a plan.

## Source and baseline

Use the verified M4.4 archive:
- SHA-256: 1dff61f5fd19b7f73d38c2f8dcdf36a4659e8d25f79ef533e1ca52b98e13ef9a
- 5,556,194 bytes; ZIP integrity verified.
- Keep the original ZIP unchanged and create a rollback point before editing.
- Use the standalone HTML included in the handoff ZIP as a visual/runtime reference. The source ZIP remains the editable source of truth.
- Some README text inside the source archive is stale (M4.2.1); prioritize the actual source and dated M4.4 milestone/QA documents.

## Scope lock

Only refine the existing Stage 1. Keep three guardians, four waves, and 25 scheduled enemies. Add no plants, enemies, levels, currencies, bosses, upgrades, worlds, or progression. Preserve all gameplay numbers and existing audio.

## Priorities

A. Enemy locomotion first. Trace the live enemy implementations and render path. Give each active archetype a distinct, species-appropriate motion profile. Briar Skitter must feel quick and low with believable quadruped foot contacts; Spore Ravager heavy and fungal with deliberate weight transfer; Ruin Thornback armored and weighty; Feral Gloamling spectral and floating, not walking. Verify actual mappings from runtime source before assuming all assets are active. Use authored frames or a proper articulated rig, stable anchors, planted feet for grounded creatures, speed-synchronized gait, anticipation/follow-through, and distinct attack/hit/death states. No sliding, teleporting, arbitrary jitter, or whole-sprite wobble as the main locomotion solution.

B. Guardian-specific action polish. Dewbell stays a cyan Dewlight resource producer and does not gain a generic weapon. Thornloom uses its body-integrated organic bloom cannon and coral barbed petal-seed; synchronize projectile creation exactly to the release frame. Cairnroot remains a defensive rootstone character with mineral/rune impact language, not a generic shooter. Do not regress M4.4 behaviors that already work.

## Technical constraints

Keep presentation independent from simulation. Preserve stats, costs, HP, damage, speed, attack intervals, collision, targeting, spawn timing, lane rules, win/loss rules, 41 runtime OGGs and audio unlock behavior. Keep the 812x375 DPR2 landscape mobile layout and 1280x720 desktop layout clean. Maintain fallbacks, pooling, asset reuse and deterministic QA captures. No new dependencies without a strong reason.

## Required delivery

Return:
1. Complete updated M4.5 source ZIP.
2. Fresh standalone HTML generated from that exact source revision.
3. Changelog, QA report and machine-readable QA results.
4. Enemy animation contact sheet / state preview integrated into the live game.
5. Real before/after screenshots from desktop and mobile runtime.
6. Exact sizes and SHA-256 hashes.

Run the existing tests and browser checks that the environment supports. Do not claim official build, Vitest, Android file-manager, or physical-speaker checks unless actually executed. Mark anything unavailable BLOCKED / NOT RUN, not PASS. Do not stop after the audit or a plan; complete the implementation and handoff.