# GREEN DEFENSE — audio asset credits

All third-party audio in the standalone build is embedded at build time as OGG/Vorbis data URIs. The browser does not request external audio files at runtime, so the exported HTML can be played offline.

## Music — OpenGameArt, CC0 1.0

| Track | Creator | In-game role | Source |
|---|---|---|---|
| Biolumina | Tsorthan Grove | Forest ambience and calm intervals | https://opengameart.org/content/biolumina |
| Attack! | onehundredthousand | Standard wave combat | https://opengameart.org/content/attack-1 |
| Massive Battle | Eldritch Grim | Siege/boss combat | https://opengameart.org/content/massive-battle |

The WAV battle tracks are converted to OGG/Vorbis at build time. Original source checksums are Git blob IDs pinned in `scripts/audio_asset_pipeline.py`.

## Sound effects — Kenney, CC0 1.0

- Kenney Impact Sounds: five grass footsteps, metal impact, mining impact, plank impact, medium/heavy punch, and heavy soft impact. https://kenney.nl/assets/impact-sounds
- Kenney RPG Audio: chop, coin handling variants, and metal click. https://kenney.nl/assets/rpg-audio
- Kenney Sci-Fi Sounds: explosion crunch and low-frequency explosion. https://kenney.nl/assets/sci-fi-sounds

## Reproducibility

The asset downloader pins immutable source commits and verifies each source file's byte count and Git blob SHA-1 before packaging. The build report `dist/audio-assets-report.json` records source provenance, license, packaged byte size, and packaged SHA-256 for each asset. The included Kenney pack licences and the OpenGameArt source pages identify the used assets as CC0 1.0.
