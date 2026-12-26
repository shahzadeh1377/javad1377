# GREEN DEFENSE — Art & Animation Production Brief v1

**Status:** production specification and source references only. This is not a replacement sprite pack. Existing character PNGs are mostly single-frame 280x280 assets; concept illustrations must never be mistaken for runtime sprite sheets.

## Visual bible
Preserve the source style: hand-painted fantasy botanical diorama, painterly gradients, ink-darkened edges (#101a14–#1d2430), textured materials and restrained translucent magic. Defenders use botanical greens, sun-gold, lotus pink, aqua and amber. Enemies use ash, bark, obsidian, violet, spectral cyan and ember. No plastic 3D, flat vector redesign, baked text, baked checkerboard or inconsistent camera/scale.

## Priority 1: four distinct skeletons
The source mapping confirms shield_skeleton, skeleton_guard, bone_raider and bone_spearman all reuse skeleton_warrior.png. Create unique silhouettes and equipment:
- Shield Skeleton: heavy defensive stance, broad shield, brace/bash/block.
- Skeleton Guard: disciplined medium infantry, straight sword, guard/slash.
- Bone Raider: light scavenger, curved blade, forward lean, feint/double slash.
- Bone Spearman: long spear and clear hand grips, measured thrust/retract.
For each: front 3/4, exact gameplay side-left, back 3/4 and rear model views; gameplay side view mandatory. Animation: idle 8, walk 8, attack 8, hit 3, death 8, entrance 12 frames. Separate pivots for pelvis, chest, head, upper/lower arms, hands, thighs, shins, feet and weapon. 24fps authoring; root pivot at ground midpoint.

## Priority 2: four bosses
Rootmaw: roots dig in, cracks propagate from contact, branches unfurl, staged heart reveal.
Vesperion: mote constellation, wing silhouette, body coalescence, wing-driven hover, refraction phase changes.
Pyrecolossus: heat shimmer, ember leakage, heavy foot landing, ground shockwave, staged furnace ignition.
Magma Colossus: distinct basalt armor and magma seams; emerge from molten ground, settle weight, magma drains from plates. Do not reuse Pyrecolossus choreography.
Boss animation: idle 12, locomotion 8, telegraph 10, attacks 12 each, hit 4, phase transition 18–24, death 24, unique intro 36–60 frames.

## Priority 3: all remaining enemies
Create per-archetype locomotion, not one generic cycle: biped stride; quadruped diagonal gait; insect six-leg gait with independent attached wings; multi-legged armor weight transfer; jellyfish bell propulsion; caster staff/robe follow-through; spectral hover with secondary ribbon lag; shield-bearing mass inertia. Respect source facing (Cinderimp faces left). Preserve all 22 enemy/boss identities and six world palettes.

## Enemy entrance event state machine
Never spawn at full opacity/scale in one frame. Sequence:
1. PRE_SIGNAL 0–250ms: lane environmental cue.
2. ORIGIN_CUE 250–600ms: soil split, spores, mist, wing shadow, crystal fracture or flame vent.
3. SILHOUETTE_REVEAL 300–700ms: coherent silhouette reveal.
4. BODY_ASSEMBLY 300–900ms: anatomy settles; secondary parts lag.
5. LANDING_OR_STABILIZE 150–350ms: foot/paw contact, hover stabilization or rooted brace; shadow aligns.
6. COMBAT_HANDOFF: only now enable collision, targeting and movement.
Normal 0.9–1.5s; elite 1.4–2.0s; boss 2.5–4.0s. Stagger simultaneous entrances. Fast-forward may compress duration but must preserve sequence and final state.

## Grounded locomotion acceptance
Feet remain planted during stance; swing foot lifts before advancing; toe-off, swing, contact and weight transfer are ordered. Foot sliding <=2 logical pixels during stance at reference scale. Flying units must not fake footsteps. Shadows remain on ground and respond to lift. Animation phase derives from simulation delta and actual movement speed.

## Defender attack cycles synchronized to actual combat
Use anticipation → charge → release → recoil → recovery. The real combat event drives release; no independent visual timer may spawn damage. Cancelled attacks produce neither projectile nor damage. Projectile origin follows real attachment point.
- Dewbell: gather dew, compress cup, launch droplet.
- Thornlance: brace stem, align thorn, sheath opens, thrust.
- Embercup: core brightens during cooldown, petals cup, molten orb forms, release flash, core dims; impact fragments only on collision.
- Barkshield: roots brace, bark plates interlock, ward pulse.
- Mosskeeper: canopy gathers spores, support pulse reaches actual eligible allies.
- Bloomweaver: petals open in sequence, pollen ring matches actual buff targets.
- Snaptrap: trap loads, snaps on valid target, tendrils recoil.
- Voltfern: fronds rise, arcs converge, chain hops match actual target list.
- Sunspire: lens petals align, beam charges; focus stacks alter beam.
- Willowward: fronds sweep, cleanse motes attach to actual allies, ring matches cleanse radius.

## Audio
Use an ominous cinematic palette: low rumbles, organic creaks, spectral breaths, bone/armor foley, unique creature calls and boss phase motifs. Avoid simply increasing volume or stacking constant roars. Use original synthesis or commercially licensed assets only; document license/source. Implement ducking, limiter, priority/cooldown, volume controls, mute and offline bundling.

## Asset delivery format
Transparent RGBA PNG masters, consistent baseline/camera/scale, no matte fringe. Model sheets: front/3-quarter/gameplay side/back, material callouts, silhouette, palette, scale/baseline, pivots and attachment points. Animation sheets: equal-sized cells, identical camera/scale/light/baseline, one action per sheet, no captions in cells. Supply JSON/CSV timing and pivot metadata. Do not submit a cinematic poster as a sprite sheet.

## Required QA
1. Asset audit: dimensions, alpha, fringe, bounds, baseline, duplicate hashes, equal atlas cells, manifest.
2. Frame continuity: bounding boxes, pivots, foot contact, centroid jumps.
3. Capture every archetype entrance/walk/attack/hit/death; all plant attacks/cooldowns; all boss phases.
4. Integration: spawn ↔ entrance ↔ collision activation ↔ movement; attack ↔ projectile ↔ damage ↔ cooldown.
5. Run existing QA/economy/balance suites; no economy/balance changes without approval.
6. Visual review at 640x360, 720x360, 1280x720, 1920x1080 and all six worlds.
7. Offline check: zero external requests.
8. 10-minute stress test and actual device frame-time/memory profiling.
9. Attach before/after screenshots, video captures, exact test counts, failures, hashes and device/browser details.

## Integration safeguards
Add new assets under art_v2 with a manifest; do not overwrite originals initially. Feature-flag new art and retain rollback. Preserve gameplay, economy, saves, standalone offline HTML and desktop behavior. Do not claim completion until assets are integrated and visually reviewed in live gameplay.

## Source-pack facts
Original pack: 99 files; 18 non-boss enemy entries/15 unique PNGs; four skeleton IDs share one PNG; four boss PNGs; ten defender PNGs; six world images. Upgrade visuals, projectiles and VFX are substantially procedural Canvas 2D.