# GREEN DEFENSE — Art Design Reference Pack v1

This package is a production brief and visual direction handoff for GREEN DEFENSE. It is aligned to the existing project's art style and character IDs.

## What is included
- `ART_REFERENCE_BOARD.webp`: compact visual board for the generated concept references.
- `CHARACTER_PRODUCTION_REGISTER.md`: per-character identity, movement language, entrance/attack choreography and frame planning for all 32 tracked IDs.
- `AI_STUDIO_IMPORT_GUIDE.md`: exact instructions for the developer to integrate the references safely.
- `RUNTIME_ASSET_CONTRACT.md`: technical acceptance contract for production-ready sprite frames and metadata.

## Scope
The register covers 18 regular enemies, 4 bosses and 10 defenders (32 character IDs total). The original pack lists 22 hostile IDs when bosses are counted.

## Critical limitation
The generated sheets are concept/model/animation references, **not runtime-ready sprite sheets**. They have opaque backgrounds, multiple poses per sheet, and may contain small inconsistencies. Do not slice them blindly into game sprites. Rebuild approved poses into separate transparent RGBA frames with consistent camera, scale, baseline, pivots, and timing.

## Preserve the existing game
- Preserve the six worlds, all gameplay IDs, combat balance, economy, waves, upgrades and SaveDataV2.
- Preserve the original artwork untouched.
- Add approved candidates under `public/assets/art_v2/` behind a feature flag.
- Do not change damage, HP, armor, speed or cooldown values as part of art integration.
- Keep the standalone HTML fully offline.

## Original project art source pack
https://github.com/shahzadeh1377/javad1377/releases/download/new/green-defense-art-source-pack.zip

Original source pack SHA-256:
`f5b80de56af246fc40f2d4e8bf5d9e6a00c010333eb50b3a2ca4dbaa8235b91d`

## Current delivery status
- Concept references: included.
- Character-specific production plan: included.
- Transparent production animation frames: not included yet.
- Runtime integration: not included yet.
