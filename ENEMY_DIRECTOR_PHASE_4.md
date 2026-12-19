# GREEN DEFENSE — Enemy director and combat phase 4

## Design targets

Phase 4 focuses on how enemies enter, move, pressure lanes, choose targets, attack, react to hits, and leave the battlefield.

## Changes

- **Enemy count and formations:** authored schedules now add more enemies after the tutorial, including simultaneous cross-lane arrivals and mixed groups. The three stage schedules contain 1/4/6/11, 4/5/5/16, and 4/5/6/20 enemies per successive wave.
- **Formation spacing:** same-entry-lane enemies receive a controlled horizontal entrance offset to reduce sprite overlap.
- **Kinetic movement:** ground enemies accelerate and decelerate rather than moving at a constant speed. Footstep animation phase advances from measured travel distance.
- **Walker packs:** nearby walkers build a capped momentum bonus, producing up to 18% additional speed. A restrained trailing visual communicates the pack state.
- **Armored charge:** Shardback telegraphs for 0.72 seconds, bursts forward for 0.86 seconds, and gets a short contact-damage bonus. A hit during wind-up interrupts the charge.
- **Smarter Hushcap:** its disable target is chosen by strategic value and distance, so it is more likely to disrupt important ranged or support defenders instead of only selecting the nearest target.
- **Class-specific deaths:** walker foliage, raider wing fragments, armored crystal shards, disruptor arcane particles, and siege debris each use a distinct impact profile.
- **Forecast integration:** simultaneous scheduled groups are counted and their lanes shown in the tactical forecast.

No enemy HP pools, armor values, enemy contact intervals, defender costs, or core-lives count are changed. Baseline travel speeds are nudged modestly; most added pressure comes from group composition and telegraphed abilities.

## Automated coverage

Chromium tests check formation acceleration, pack bonus, armored telegraph and burst, all five death-effect types, the complete authored wave counts, and a three-enemy cross-lane burst spawning in one simulation tick. The existing cinematic, combat-interruption, siege, pause, shovel, responsive-layout, and audio decoding tests still run.
