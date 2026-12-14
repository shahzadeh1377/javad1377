# Green Defense — M4.4 Stage 1 Source Handoff

This branch indexes the compact Stage 1 source handoff for GLM review and development.

## Source archive identity

- File: `green-defense-stage1-m44-source.zip`
- Actual local file size: **5,556,194 bytes** (about 5.30 MiB)
- SHA-256: `1dff61f5fd19b7f73d38c2f8dcdf36a4659e8d25f79ef533e1ca52b98e13ef9a`
- ZIP integrity: verified; all entries pass `unzip -t`.
- Archive contents: 181 files; Stage 1 source, tests, docs, 41 unique runtime image assets, and 41 OGG runtime audio files.

**Important:** this branch contains the source manifest and QA documentation, not the 5.3 MiB ZIP binary itself. The available GitHub connection can create source-control text files but does not expose a binary Release-asset upload operation. The ZIP is provided separately in the ChatGPT conversation as a downloadable attachment. Do not treat this documentation branch as the source archive.

## Scope

- Stage 1 only.
- 3 playable guardians: Dewbell, Thornloom, Cairnroot.
- Existing 4-wave schedule and 25-enemy budget.
- No new plants, campaign worlds, boss layer, or progression system.
- Guardian-specific visual identity: Dewlight droplet, Thornloom barbed coral petal-seed, Cairnroot stone/root impact.

## Local setup

Requires Node.js 22 or newer.

```bash
npm ci
npm run dev
npm run test:offline:compat
```

## Verification summary

- Offline compatibility suite: 152/152 passed (not official Vitest).
- Animation QA: 98 checks passed.
- Chromium app QA: 39 app modules, 53/53 manifest keys loaded, no console/page/request errors; desktop and landscape-mobile runs passed.
- Standalone HTML content test: 41 OGG data URIs embedded; after Start, AudioContext was running, 7 buffers decoded, and music/ambience loops active.
- Official Vite build and official Vitest were not run because npm dependencies could not be installed in the offline environment.
- Physical Android `content://` and speaker verification remain outstanding.

See:
- [M4.4 QA report](QA-report.md)
- [Machine-readable QA results](QA-results.json)
- [Source checksum](SHA256SUMS.txt)
- [Compact package notes](COMPACT_PACKAGE_NOTES.md)
- [Stage 1 signature and size notes](STAGE1_SIGNATURE_AND_SIZE.md)
