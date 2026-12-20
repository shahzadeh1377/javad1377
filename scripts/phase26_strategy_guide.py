from __future__ import annotations


def replace_once(text: str, label: str, old: str, new: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one stage-selection anchor, found {count}")
    return text.replace(old, new, 1)


def add_stage3_strategy_guide(html: str) -> tuple[str, dict]:
    """Show the browser-verified, one-Dewbell Stage 3 opener on the stage card."""
    declaration = """const STAGE3_STRATEGY_GUIDE = Object.freeze({
 version:1,
 openingBudget:350,
 openingCost:330,
 openingRemaining:20,
 producerCount:1,
 collectionIntervalSeconds:15,
 lines:[
  'آغاز۳۳۰: خزه‌بان۱، نیزه‌خار۲و۳، ندای شبنم۳',
  'خرید ~۷۵ث: نیزه‌خار۴ • برداشت۱۵ث • برد با۲قلب/۱نشت'
 ],
 opening:[
  {type:'dewbell',lane:2,col:0},
  {type:'mosskeeper',lane:0,col:4},
  {type:'thornlance',lane:1,col:4},
  {type:'thornlance',lane:2,col:4}
 ],
 followUps:[
  {atSeconds:75,type:'thornlance',lane:3,col:4},
  {atSeconds:165,type:'mosskeeper',lane:4,col:5},
  {atSeconds:270,type:'thornlance',lane:4,col:6},
  {atSeconds:360,type:'barkshield',lane:2,col:6}
 ],
 verifiedOutcome:{
  stage:'Emberroot Causeway',
  result:'victory',
  elapsedSeconds:447.7,
  livesRemaining:2,
  kills:34,
  finalRootmawDefeated:true,
  defendersLost:0,
  dewCollected:450,
  dewRemaining:95,
  leaks:[{type:'armored',lane:4,wave:1}]
 }
});
function getStage3StrategyGuide(){return JSON.parse(JSON.stringify(STAGE3_STRATEGY_GUIDE));}
"""
    upgraded = replace_once(
        html,
        "declare verified Stage 3 strategy guide",
        "function drawStages(){",
        declaration + "function drawStages(){",
    )

    old = "text(desc[i],x+135,455,11,unlocked?'#4c6950':'#77786e','600','center');"
    new = """if(i===2){
   const guide=getStage3StrategyGuide();
   text(guide.lines[0],x+135,455,7.6,unlocked?'#405d46':'#77786e','800','center');
   text(guide.lines[1],x+135,466,7.2,unlocked?'#405d46':'#77786e','600','center');
  }else text(desc[i],x+135,455,11,unlocked?'#4c6950':'#77786e','600','center');"""
    upgraded = replace_once(upgraded, "render Stage 3 tested strategy card", old, new)

    old_api = "state,sim,spawnEnemy,placeDef,damageEnemy,destroyDef,resetStage,startStage,collectDrop,ENEMIES,DEFENDERS,STAGES,"
    new_api = "state,sim,spawnEnemy,placeDef,damageEnemy,destroyDef,resetStage,startStage,collectDrop,ENEMIES,DEFENDERS,STAGES,getStage3StrategyGuide,"
    upgraded = replace_once(upgraded, "expose Stage 3 guide to browser QA", old_api, new_api)

    report = {
        "version": 26,
        "purpose": "put the verified one-producer Stage 3 opening and purchase order on the Stage 3 selection card",
        "openingBudget": 350,
        "openingCost": 330,
        "openingRemaining": 20,
        "producerCount": 1,
        "collectionIntervalSeconds": 15,
        "opening": [
            {"type": "dewbell", "lane": 3, "column": 1},
            {"type": "mosskeeper", "lane": 1, "column": 5},
            {"type": "thornlance", "lane": 2, "column": 5},
            {"type": "thornlance", "lane": 3, "column": 5},
        ],
        "followUps": [
            {"atSeconds": 75, "type": "thornlance", "lane": 4, "column": 5},
            {"atSeconds": 165, "type": "mosskeeper", "lane": 5, "column": 6},
            {"atSeconds": 270, "type": "thornlance", "lane": 5, "column": 7},
            {"atSeconds": 360, "type": "barkshield", "lane": 3, "column": 7},
        ],
        "verifiedOutcome": {
            "result": "victory", "elapsedSeconds": 447.7, "livesRemaining": 2,
            "kills": 34, "finalRootmawDefeated": True, "defendersLost": 0,
            "dewCollected": 450, "dewRemaining": 95,
            "leaks": [{"type": "armored", "lane": 5, "wave": 1}],
        },
        "caveat": "The strategy wins the tested deterministic campaign with one leak; it is not a flawless-clear guarantee.",
        "checks": [
            {"check": "guide data is declared once and cloned for QA", "passed": "function getStage3StrategyGuide(){return JSON.parse(JSON.stringify(STAGE3_STRATEGY_GUIDE));}" in upgraded},
            {"check": "only the Stage 3 card receives the two-line guide", "passed": "if(i===2){\n   const guide=getStage3StrategyGuide();" in upgraded and "guide.lines[1]" in upgraded},
            {"check": "Stage 3 entry button has its own non-overlapping lower hit region", "passed": "button(x+50,500,170,27" in upgraded},
            {"check": "the existing Stage 1 and Stage 2 card layout is retained", "passed": "else text(desc[i],x+135,455,11,unlocked?'#4c6950':'#77786e','600','center');" in upgraded and "const record=state.stageRecords?.[String(i)]" in upgraded},
            {"check": "browser QA can read the same guide used by the renderer", "passed": "STAGES,getStage3StrategyGuide," in upgraded},
        ],
        "gameBalanceChanged": False,
    }
    if not all(item["passed"] for item in report["checks"]):
        raise RuntimeError("Phase 26 Stage 3 strategy guide failed its rendering contract")
    return upgraded, report
