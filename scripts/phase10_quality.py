from __future__ import annotations


def audit_quality_surface(html: str) -> tuple[str, dict]:
    """Fail the build if a previous phase silently loses a critical runtime contract.

    This phase is intentionally non-invasive: it audits the assembled standalone
    document but does not mutate game balance, rendering, storage, or input behavior.
    The browser-level edge cases live in test_cinematic.py.
    """
    required = {
        "campaign stage records": "greenDefenseStageRecordsV1",
        "first-clear boss relic profile": "greenDefenseBossRelicV1",
        "repeatable Garden Oath profile": "greenDefenseChallengeBookV1",
        "idempotent Garden Oath run guard": "gardenChallengesRecordedForRun",
        "combat/harvest cause-aware death lifecycle": "function destroyDef(d,cause='combat'){",
        "single completion entry point": "function finishStage(){",
        "Rootglass Sigil award gate": "function awardRootglassSigil(e){",
        "three-phase final boss": "bossPhase",
        "challenge collection screen": "function drawGardenChallengeBook(){",
        "challenge screen render route": "state.screen==='challenges'",
        "QA-only browser instrumentation": "window.__GREEN_DEFENSE_QA__=Object.freeze({",
        "logical-to-client input mapping": "clientPointForLogical:",
        "hit-region inspection": "hitRegions:()=>hits.map",
        "audio diagnostics": "audioDiagnostics",
        "offline embedded media": "data:audio/",
    }
    checks = []
    missing = []
    for label, marker in required.items():
        passed = marker in html
        checks.append({"check": label, "passed": passed})
        if not passed:
            missing.append(label)
    if missing:
        raise RuntimeError("Phase 10 quality-surface audit failed: " + ", ".join(missing))

    report = {
        "version": 10,
        "mode": "non-invasive assembled-build integrity audit",
        "scope": [
            "versioned stage, boss-relic, and Garden Oath profile contracts",
            "single-award and per-run idempotency guards",
            "combat-only defender death lifecycle",
            "final boss and challenge-book render paths",
            "QA-gated browser diagnostics and logical input-coordinate mapping",
            "embedded audio media for offline standalone playback",
        ],
        "dynamicBrowserCoverage": [
            "profile schema and numeric boundary normalization",
            "bronze/silver/gold thresholds at exactly 1/3/5 clears",
            "storage read denial and write-quota failure recovery",
            "duplicate defender-death idempotency and per-attempt reset",
            "harvest-versus-combat casualty accounting with explicit cause tags",
            "touch input and hit-region bounds on a real mobile viewport",
            "canvas overflow and visible-pixel checks across responsive viewports",
        ],
        "checks": checks,
        "productionBehaviorChanged": False,
    }
    return html, report
