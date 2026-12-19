# GREEN DEFENSE — audio asset credits

The samples below are embedded in the standalone HTML build. All listed source assets are released under **Creative Commons CC0 1.0**. They may be used, modified and redistributed as part of the game; attribution is not legally required, but is recorded here for provenance.

## Kenney — CC0 1.0

- **Impact Sounds**: grass and RPG footsteps; soft, punch, metal, wood and bell impacts; mining/digging texture.
  https://kenney.nl/assets/impact-sounds
- **RPG Audio**: additional footstep variations.
  https://kenney.nl/assets/rpg-audio
- **Digital Audio**: pickup/power-up cue.
  https://kenney.nl/assets/digital-audio
- **UI Audio**: menu click.
  https://kenney.nl/assets/ui-audio
- **Interface Sounds**: confirmation cue.
  https://kenney.nl/assets/interface-sounds

## OpenGameArt — CC0 1.0

- **RPG Sound Pack** by artisticdude: creature vocalisations (gutteral beast, giant, ogre, shade), magic cast, weapon swing and inventory/pickup textures.
  https://opengameart.org/content/rpg-sound-pack

## OpenGameArt — CC0 1.0 (music)

- **Spooky Dungeon** by Memoraphile / You're Perfect Studio — ambient gameplay loop.
  https://opengameart.org/content/spooky-dungeon
- **Epic Boss Battle** by Juhani Junkala — boss battle loop.
  https://opengameart.org/content/boss-battle-music

These recordings are sourced from the CC0-verified audio credits of
[jarlah/dungeon-haskell](https://github.com/jarlah/dungeon-haskell/blob/master/assets/CREDITS.md).
The source project explicitly documents both tracks as CC0.

## Runtime processing

Original source files are preserved as compact Base64 payloads in `assets/audio/` so the final HTML can remain standalone with no remote audio requests. At runtime, the browser decodes them into AudioBuffers; playback adds small pitch/level variation, per-event cooldowns, stereo position, bus routing and voice limits. The underlying recordings are not represented as original work by this project.
