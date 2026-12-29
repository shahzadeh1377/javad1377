# Character Production Register — 32 IDs

This is an art/animation plan, not a balance-data source. Preserve actual gameplay statistics from the game code; the notes below describe visual identity and movement only.

## 18 regular enemies

| ID | Character | Visual identity and biomechanical direction | Entrance / action signature |
|---|---|---|---|
| `greyling` | Greyling | Root-and-bark biped; low irregular root steps, branch crown and shoulders lag behind the torso. | Soil splits along root paths; two root-feet brace before torso rises. |
| `mirewing` | Mirewing | Flying insect scout; six-leg tuck/extend, paired wing phases, abdomen counterbalance, antenna lag. | Wing shadow crosses the lane; pollen stirs; shallow descent ends in a stable hover. |
| `shardback` | Shardback | Crystal-armored quadruped; four-beat heavy gait, low head, hindquarters drive, crystal plates settle with inertia. | Crystal glint and vibration precede emergence from rubble; front claws plant before hindquarters push. |
| `hushcap` | Hushcap | Floating mushroom/tendril creature; bell pulse drives lift, tendrils trail with secondary drag; no fake footsteps. | Spores drift upward; cap silhouette gathers from haze; tendrils unfurl before hover lock. |
| `blightrunner` | Blightrunner | Fast quadruped predator; diagonal gait, spine compression/extension, head leads and tail balances. | Low ash streak enters first; front paws brake, hindquarters catch up. |
| `sporehex` | Sporehex | Hooded staff caster/support; staff-led gestures, robe and sleeves follow through, measured steps. | Staff-tip glow and inward-orbiting spores precede body reveal; staff stays readable. |
| `shellmite` | Shellmite | Armored crawling arthropod; low center of gravity, alternating leg groups, shell mass lags behind crawl. | Shell ridge breaks leaf litter; front legs hook stone; abdomen clears ground last. |
| `galewisp` | Galewisp | Spectral flying wisp; core leads, ribbons trail and overshoot, hover stabilizes with slow oscillation. | Cold light appears first; ribbons trace in sequence; core coalesces last. |
| `sootwarden` | Sootwarden | Heavy armored shield infantry; heel-to-toe gait, shield mass drives shoulder/trunk inertia, plates settle separately. | Ground shadow and metal scrape precede reveal; shield edge appears before the body steps from ash. |
| `cinderimp` | Cinderimp | Small fire imp/fast biped; forward-leaning hop gait, tail counterbalances, flame tuft trails. | Ember vent and claw emerge first; imp vaults from a flame pocket into a low landing crouch. |
| `pinkstorm_witch` | Pinkstorm Witch | Floating summoner/caster; staff drives gestures, torso rotates before arm extension, cloak ornaments trail. | Storm motes gather at staff; cloak silhouette appears behind a gust; controlled descent. |
| `skeleton_guard` | Skeleton Guard | Disciplined medium infantry skeleton; upright measured gait, compact sword arm, plated shoulders; no shield silhouette. | Ash parts; sword hand and skull reveal before body; rise through one knee into a two-foot stance. |
| `bone_raider` | Bone Raider | Light scavenger skeleton; hunched posture, asymmetrical quick stride, curved/dual blades, shoulder feint. | Loose bones and scrap shift; raider rolls/hauls itself out low, then snaps into a hunched stance. |
| `shield_skeleton` | Shield Skeleton | Defensive skeleton; shield-bearing left side leads, sword hand stays readable, center of mass shifts behind shield. | Shield rim and left hand emerge first; bracing arm pulls torso up; legs plant independently; shield braces before sword guard. |
| `bone_spearman` | Bone Spearman | Reach infantry skeleton; long spear is a rigid continuous prop, two-hand grip and visible shaft leverage. | Spear butt anchors in soil; it acts as a lever to pull torso up; hands slide only during a visible regrip. |
| `root_devourer` | Root Devourer | Bulky root/wood predator; wide planted root feet, heavy jaw and branch crown counterbalance. | Roots crack pavement in a fan; forearms pull body upward; jaw remains closed until head clears ground. |
| `crystal_warden` | Crystal Warden | Armored crystal humanoid; heavy biped, rigid facets rotate around joints without deforming. | Shard resonance pulses; silhouette forms behind refractive crystal; one heavy step completes the reveal. |
| `mirrorleaf_phantom` | Mirrorleaf Phantom | Fast evasive leafy spectral humanoid; light hovering steps, leaf-blades and veil lag behind, refraction follows the body. | Leaf fragments align; core body resolves behind refractive echo; clearly establish hover/foot state before combat. |

## 4 bosses

| ID | Boss | Visual identity and biomechanics | Entrance / phase signature |
|---|---|---|---|
| `rootmaw` | Rootmaw | Massive root-and-magma nature boss; multiple root supports, branch shoulders, central heart/core. | Root tips enter first; cracks propagate from contact; trunk hauls up; branches unfurl in layers; heart glow revealed last. |
| `vesperion` | Vesperion | Spectral winged boss; wing joints drive lift, membranes flex secondarily, luminous core remains stable. | Distant wing silhouette passes; motes gather; wings unfold before body coalesces; controlled hover brake. |
| `pyrecolossus` | Pyrecolossus | Molten armored giant; heavy biped, heat vents and cracks pulse during anticipation. | Heat shimmer and ember leakage first; armor silhouette forms through smoke; first foot lands before delayed torso settle; furnace core ignites. |
| `magma_colossus` | Magma Colossus | Distinct basalt/magma giant; blockier armor plates, exposed seams, slower plate inertia, core shielded until telegraph. | Molten surface bulges; basalt plates lift independently; arm braces on ground; torso rises; magma drains from seams after landing. |

## 10 defenders

| ID | Defender | Distinct attack anatomy and motion | Event-synchronized attack sequence |
|---|---|---|---|
| `dewbell` | Dewbell | Crown leaves cup inward; dew gathers at fixed leaf tips; stem bends under liquid weight. | Droplets coalesce, launch from leaf-tip emitters, crown relaxes only after the actual resource event. |
| `thornlance` | Thornlance | Stem braces; lance leaf aligns to target; rear leaves counterbalance thrust. | Root brace → lance alignment → actual projectile release from thorn tip → stem recoil/recovery. |
| `embercup` | Embercup | Core brightens; petals cup inward; calyx forms a stable launch socket. | Continuous charge → molten orb formation at muzzle → real engine launch event → release flash/core dim → collision-only fragments. |
| `barkshield` | Barkshield | Roots widen stance; bark plates interlock; shield surface pulses center-out. | Roots anchor → plates close with stagger → barrier pulse follows actual activation and radius. |
| `mosskeeper` | Mosskeeper | Moss fronds expand; spore sacs inhale/exhale; tendrils point toward actual lane. | Gather spores → release cloud from real emitter → frond recoil and settle. |
| `bloomweaver` | Bloomweaver | Petal layers open in sequence; core flower rotates slightly; stem/leaves form support gesture. | Bloom anticipation → pollen ring from core → expand only to actual eligible allies → gradual close. |
| `snaptrap` | Snaptrap | Jaw petals load with hinge tension; tendrils brace; closure is fast but readable. | Open/hold → valid target enters actual trigger area → engine-triggered snap → tendril recoil/reopen. |
| `voltfern` | Voltfern | Fronds lift in sequence; conductive tips align; arcs converge to actual target list. | Frond rise → charge gather → primary arc → chain hops in real engine target order → recoil. |
| `sunspire` | Sunspire | Petal-lens array aligns symmetrically; central lens brightens; stem stiffens under beam load. | Lens alignment → charge → beam grows from real origin to target → shutdown follows actual beam end/cooldown event. |
| `willowward` | Willowward | Long willow fronds sweep with delayed motion; body remains calm; cleanse motes orbit allies. | Frond sweep → motes attach to actual eligible allies → displayed radius matches real cleanse radius. |

## Skeleton variant differentiation — mandatory
The original source pack maps four IDs to the same `skeleton_warrior.png`. New art must create genuinely different silhouettes, proportions/equipment and movement:
- Shield Skeleton: broad shield-first defensive profile.
- Skeleton Guard: disciplined medium infantry with sword, no shield silhouette.
- Bone Raider: light hunched scavenger with agile asymmetric movement.
- Bone Spearman: long spear, two-hand spacing, shaft leverage and measured thrust.

Changing only tint, scale or opacity is not sufficient.
