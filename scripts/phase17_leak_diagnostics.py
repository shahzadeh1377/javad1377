from __future__ import annotations


def replace_once(text: str, label: str, old: str, new: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one leak-site anchor, found {count}")
    return text.replace(old, new, 1)


def instrument_exact_leak_events(html: str) -> tuple[str, dict]:
    """Record the exact actor that crosses the core boundary, only in ?qa=1 builds."""
    old = "if(e.x<BOARD.x-32){e.dead=true;e.dying=0;state.lives--;"
    new = """if(e.x<BOARD.x-32){
    if(new URLSearchParams(location.search).get('qa')==='1'){
     (state.qaLeakEvents||(state.qaLeakEvents=[])).push({
      time:Math.round((state.elapsed||0)*100)/100,
      type:e.type,lane:e.lane,x:e.x,y:e.y,hp:e.hp,wave:state.wave+1
     });
    }
    e.dead=true;e.dying=0;state.lives--;"""
    upgraded = replace_once(html, "exact core leak event instrumentation", old, new)
    report = {
        "version": 17,
        "change": "exact enemy type/lane/position/health/wave/time captured at the core-leak branch",
        "scope": "only when the standalone QA query parameter is exactly ?qa=1",
        "normalGameBehaviorChanged": False,
        "checks": [
            {"check": "instrumentation at the actual lives decrement branch", "passed": "state.lives--" in upgraded and "state.qaLeakEvents" in upgraded},
            {"check": "QA-only guard", "passed": "get('qa')==='1'" in upgraded},
            {"check": "captured exact enemy identity and route", "passed": all(k in upgraded for k in ("type:e.type","lane:e.lane","x:e.x","hp:e.hp","wave:state.wave+1"))},
        ],
    }
    if not all(item["passed"] for item in report["checks"]):
        raise RuntimeError("Phase 17 leak-event instrumentation failed verification")
    return upgraded, report
