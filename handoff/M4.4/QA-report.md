# Green Defense M4.4 — QA & delivery report

## Scope

Stage 1 only. Three playable guardians, the existing four-wave schedule and 25-enemy budget are preserved. No new plant, world, boss system or progression layer was added.

## Plant identity

- Dewbell: cyan Dewlight water-drop resource and droplet effects.
- Thornloom: bloom-cannon barbed coral petal-seed, with a data-driven projectile palette and impact/muzzle profile. The shot is emitted at the animation release event.
- Cairnroot: defensive rootstone identity; angular stone-chip damage feedback and rune-fracture destruction feedback, not a generic projectile.
- Future bean/corn-style plants are documented as requiring their own recognizable payload and effect language; they are not added to Level 1.

## Size optimization

- Standalone HTML: 7,915,977 bytes (7.55 MiB), compared with 12,671,176 bytes in M4.3: 37.53% smaller.
- Compact Stage-1 source ZIP: 5,556,194 bytes as measured on 2026-12-14 (the packaged notes record 5,556,193 bytes; the actual current file is one byte larger).
- Runtime `public/assets`: 5,546,990 bytes compared with 16,147,392 bytes in the M4.3 archive: 65.65% smaller.
- Eleven active transparent PNG images were converted to WebP quality 96 / alpha quality 100. Dimensions are preserved; their decoded alpha channels compare byte-for-byte identical against the archived M4.3 PNGs.
- All 41 runtime OGGs remain included unchanged (2,923,459 bytes). The loader now decodes 41 unique image paths for 53 manifest keys, sharing image objects for aliases.

The compact source ZIP is not a byte-for-byte replacement for the full archive: it omits archival WAV masters, screenshots, unused animation revisions and superseded PNG copies. The full archival M4.3 source remains separate and unchanged.

## Test results

- Offline compatibility test runner: **152/152 passed**. This is the repository's offline compatibility runner, not official Vitest.
- Animation QA: **98 checks passed**.
- Renderer smoke QA: **PASS**; all four characters and Thornloom's projectile render; Thornloom faces right; impact feedback includes damage and lethal `POP!`.
- Real Chromium app QA using 39 real application modules, real HTML/CSS and inlined local assets: **PASS** on desktop 1280×720 and landscape mobile 812×375. It loaded 53/53 manifest keys; no console errors, page errors or failed requests; pause/restart and action-state showcases passed.
- Exact standalone HTML content executed in Chromium through `page.set_content`: **PASS**. It embedded 41 OGG data URIs; after tapping Start, AudioContext state was `running`, seven audio buffers decoded, and both `music` and `ambience` loops were active. Zero console errors, page errors or failed requests; no external network request was needed.

## Explicit limitations

- This environment blocks direct `file://` navigation with `ERR_BLOCKED_BY_ADMINISTRATOR`; therefore the standalone HTML was executed by injecting its exact content into Chromium instead. The Android file-manager `content://` route and actual phone-speaker output still need device confirmation.
- Official Vite build and Vitest were not run because npm dependencies could not be installed in this offline environment. The Chromium module QA and compatibility tests are not a substitute for those commands.
- This delivery is HTML + compact source; it is not an Android APK.
