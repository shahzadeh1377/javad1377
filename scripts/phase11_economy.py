from __future__ import annotations

import re


def audit_economy_surface(html: str) -> tuple[str, dict]:
    """Static economy contract audit for the assembled, runnable game document."""
    match = re.search(r"const DEFENDERS\\s*=\\s*\\[(.*?)\\n\\];", html, re.S)
    if not match:
        raise RuntimeError("Could not locate the authored defender catalogue")
    entries = re.findall(r"\\{id:'([a-z0-9]+)'[^}]*?cost:(\\d+),hp:(\\d+)", match.group(1))
    if len(entries) != 6:
        raise RuntimeError(f"Expected six authored defender definitions, found {len(entries)}")
    prices = {name: {"cost": int(cost), "hp": int(hp)} for name, cost, hp in entries}
    if len(prices) != len(entries) or any(row["cost"] <= 0 or row["hp"] <= 0 for row in prices.values()):
        raise RuntimeError("Defender catalogue contains duplicate IDs or non-positive cost/health")

    required = {
        "stage starting Dewlight": "state.stage=index;state.dew=350;state.lives=3;",
        "insufficient-funds guard before debit": "if(state.dew<spec.cost){message('شبنم کافی نیست.');return;}",
        "occupied-cell guard before debit": "if(state.defenders.some(v=>v.lane===lane&&v.col===col)){message('این خانه اشغال است.');return;}",
        "exact purchase debit": "state.dew-=spec.cost;",
        "Dewbell opening production delay": "productionFirst:20",
        "Dewbell repeat production interval": "productionEvery:24",
        "fixed Dewlight drop value": "dropValue:25",
        "finite Dewlight pickup window": "dropLife:18",
        "idempotent collection": "function collectDrop(drop){if(drop.dead)return;",
        "drop expiry cleanup": "if(drop.life<=0)drop.dead=true;",
        "pause guard before simulation": "if(state.screen!=='game'||state.paused)return;",
        "manual harvest refund": "Math.floor((spec?.cost||0)*.5)",
    }
    missing = [label for label, marker in required.items() if marker not in html]
    if missing:
        raise RuntimeError("Economy contract audit failed: " + ", ".join(missing))

    report = {
        "version": 11,
        "mode": "static economy-contract audit plus live browser simulations",
        "startingBudget": 350,
        "defenders": prices,
        "dewbell": {
            "initialCost": prices["dewbell"]["cost"],
            "firstDropAfterSeconds": 20,
            "repeatEverySeconds": 24,
            "dropValue": 25,
            "dropLifetimeSeconds": 18,
            "nominalBreakEvenAfterSeconds": 44,
            "collectionDeadlineGapSeconds": 6,
        },
        "manualHarvestRefund": "floor(50% of original defender cost)",
        "checks": [{"check": label, "passed": True} for label in required],
        "productionBehaviorChanged": False,
    }
    return html, report
