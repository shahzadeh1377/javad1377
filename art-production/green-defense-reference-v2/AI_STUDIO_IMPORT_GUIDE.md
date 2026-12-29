# AI Studio Import Guide — GREEN DEFENSE Art Reference v1

## Downloads
1. This reference pack is published as the GitHub Release asset:
   https://github.com/shahzadeh1377/javad1377/releases/download/green-defense-art-design-reference-v1/green-defense-art-design-reference-v1.zip
2. Original game art/source pack:
   https://github.com/shahzadeh1377/javad1377/releases/download/new/green-defense-art-source-pack.zip

## Download with GitHub CLI
```bash
gh release download green-defense-art-design-reference-v1 --repo shahzadeh1377/javad1377 --pattern "green-defense-art-design-reference-v1.zip"
gh release download new --repo shahzadeh1377/javad1377 --pattern "green-defense-art-source-pack.zip"
```

## Download with curl
```bash
curl -L "https://github.com/shahzadeh1377/javad1377/releases/download/green-defense-art-design-reference-v1/green-defense-art-design-reference-v1.zip" -o green-defense-art-design-reference-v1.zip
curl -L "https://github.com/shahzadeh1377/javad1377/releases/download/new/green-defense-art-source-pack.zip" -o green-defense-art-source-pack.zip
```

If command-line download fails, open the two URLs above in a browser and download the ZIP assets from the Releases page. A developer can also use GitHub's Releases UI: open the release, click the ZIP asset, and extract it in the project workspace.

## Required developer workflow
1. Verify the downloaded ZIP with `unzip -t`.
2. Read `README.md`, `CHARACTER_PRODUCTION_REGISTER.md`, and `RUNTIME_ASSET_CONTRACT.md`.
3. Extract the original source pack and use it to inspect actual sprites, dimensions and alpha.
4. Treat the concept board as a visual direction aid only. Do not use the low-resolution board as game art.
5. Produce clean, character-specific model sheets and isolated runtime frames. Maintain the existing GREEN DEFENSE painterly botanical-fantasy style.
6. Implement new art in `public/assets/art_v2/`; leave source assets untouched and retain rollback.
7. For the four skeleton IDs, produce four visibly distinct runtime sprites; do not use recoloring as a substitute for unique silhouettes and equipment.
8. Wire entrance and attack animations to actual game events. Visual animation must not create damage or projectiles independently.
9. Deliver per-character preview videos, screenshots, asset metadata, test results and checksums.

## If GitHub download fails in the AI Studio environment
Use one of these alternatives:
- Download both ZIPs in a normal browser and upload them as project files in AI Studio Build.
- Download with GitHub CLI on a development computer, then copy/upload the archives into the AI Studio project.
- If the project workspace supports terminal networking but GitHub CLI is not installed, use the curl commands above.

Do not claim successful extraction or integration until the actual files have been verified in the workspace.
