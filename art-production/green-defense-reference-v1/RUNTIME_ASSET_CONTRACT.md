# Runtime Asset Contract — Production Acceptance

## Concept/reference vs runtime asset
Concept sheets in this pack are **not** game-ready sprite sheets. They contain opaque gray backgrounds, multiple camera views/poses per image, and may have cross-panel anatomical inconsistencies. They must not be blindly sliced into frames.

## Required runtime deliverables per character
- Isolated transparent RGBA PNG frame sequence or atlas.
- Equal-sized cells, one stable camera, consistent scale and baseline.
- Correct facing for the existing renderer.
- Separate effect layers where useful.
- No gray matte, checkerboard, baked captions, borders or UI.
- Editable layered source (when available).
- Per-character JSON metadata.

## Required metadata
```json
{
  "characterId": "shield_skeleton",
  "assetVersion": "art_v2",
  "frameWidth": 0,
  "frameHeight": 0,
  "rows": 0,
  "columns": 0,
  "frameCount": 0,
  "fps": 24,
  "durationsMs": [],
  "pivot": {"x": 0, "y": 0},
  "baselineY": 0,
  "facing": "left",
  "eventFrames": {},
  "alphaBounds": [],
  "sha256": ""
}
```
Replace all zero values with measured values. Never invent pivot or dimensions; verify against the renderer and actual image bounds.

## Recommended frame budgets
- Standard biped enemy: idle 8, locomotion 8, attack 6–8, hit 4, death 8, entrance 18–30 frames.
- Special/airborne/large enemy: idle 8–12, locomotion 8–12, attack 8–12, hit 4, death 8–12, entrance 24–36 frames.
- Boss: idle 12, locomotion 8, telegraph 10, each attack 12, hit 4, phase transition 18–24, death 24, intro 36–60 frames.
- Defender: idle 8, anticipation 6, charge 8, release 2, recoil 4; recovery follows the real combat event/cooldown and is not an independent gameplay timer.

These are art-production targets, not changes to game simulation timing. Real attack release must be driven by the existing engine event.

## Animation acceptance
- Sword/shield/spear/weapon stay attached to their intended hands.
- No frame-to-frame identity or prop mutation.
- Planted-foot drift target <=2 logical px at reference scale.
- Feet do not move while planted; lift before swing.
- Flying units do not receive fake foot contacts.
- Armor, cloth, branches, leaves, tendrils and wings use appropriate secondary motion.
- Ground shadows remain grounded while the character moves or hovers.
- Entrance states: PRE_SIGNAL → ORIGIN_CUE → SILHOUETTE_REVEAL → BODY_ASSEMBLY → LANDING/STABILIZE → COMBAT_HANDOFF.
- Collision/targeting becomes active only at the approved handoff point.
- Defender projectiles release only on the real combat event; visuals never create independent damage.
- Pause, resume, fast-forward and reduced-motion behavior are tested.

## Preservation / rollback
- Original files remain untouched.
- New candidates live under `public/assets/art_v2/`.
- Use a feature flag and retain rollback.
- Preserve actual game balance, combat values, economy, waves, upgrades and SaveDataV2.
- Verify standalone HTML remains fully offline.
