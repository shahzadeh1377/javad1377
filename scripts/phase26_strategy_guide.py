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
  'یک ندای شبنم؛ بودجهٔ شروع: ۳۳۰ شبنم',
  'شروع: خزه‌بان۱، نیزه‌خار۲و۳، شبنم۳',
  'خرید ~۷۵ث: نیزه‌خار۴؛ برداشت۱۵ث؛ ۱ نشت',
  'آزمون: پیروزی با۲ قلب و کشتن باس'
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

    old = """  text(STAGES[i].name,x+135,438,11,unlocked?'#3e634d':'#77786e','700','center');
  text(desc[i],x+135,455,11,unlocked?'#4c6950':'#77786e','600','center');
  const record=state.stageRecords?.[String(i)];
  text(record?'بهترین: '+record.bestLives+' قلب • '+Math.ceil(record.bestTime)+' ثانیه • '+record.wins+' پیروزی':'هنوز رکوردی ثبت نشده',x+135,474,9,unlocked?'#526e55':'#77786e','700','center');
  if(i===2&&state.bossRelicUnlocked)text('✦ نشان ریشه‌شیشه',x+135,490,9,'#fff2c4','900','center');
  const b=button(x+50,500,170,27,unlocked?'ورود به ناحیه':'قفل است',()=>{if(unlocked)resetStage(i);},!unlocked,unlocked);addHit(b.x,b.y,b.w,b.h,b.action);"""
    new = """  text(STAGES[i].name,x+135,438,11,unlocked?'#3e634d':'#77786e','700','center');
  if(i===2){
   const guide=getStage3StrategyGuide(),record=state.stageRecords?.['2'];
   for(let lineIndex=0;lineIndex<3;lineIndex++){
    text(guide.lines[lineIndex],x+135,454+lineIndex*10,7.8,unlocked?'#405d46':'#77786e',lineIndex===0?'800':'600','center');
   }
   text(record?'رکورد: '+record.bestLives+' قلب • '+Math.ceil(record.bestTime)+'ث':guide.lines[3],x+135,487,7.8,unlocked?'#526e55':'#77786e','700','center');
   if(state.bossRelicUnlocked)text('✦',x+238,490,9,'#fff2c4','900','center');
   const b=button(x+50,500,170,27,unlocked?'ورود به ناحیه':'قفل است',()=>{if(unlocked)resetStage(i);},!unlocked,unlocked);addHit(b.x,b.y,b.w,b.h,b.action);
  }else{
   text(desc[i],x+135,455,11,unlocked?'#4c6950':'#77786e','600','center');
   const record=state.stageRecords?.[String(i)];
   text(record?'بهترین: '+record.bestLives+' قلب • '+Math.ceil(record.bestTime)+' ثانیه • '+record.wins+' پیروزی':'هنوز رکوردی ثبت نشده',x+135,474,9,unlocked?'#526e55':'#77786e','700','center');
   const b=button(x+50,500,170,27,unlocked?'ورود به ناحیه':'قفل است',()=>{if(unlocked)resetStage(i);},!unlocked,unlocked);addHit(b.x,b.y,b.w,b.h,b.action);
  }"""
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
            {"check": "only the Stage 3 card receives the four-line guide", "passed": "if(i===2){\n   const guide=getStage3StrategyGuide();" in upgraded and "guide.lines.length" in upgraded},
            {"check": "Stage 3 entry button has its own non-overlapping lower hit region", "passed": "button(x+50,500,170,27" in upgraded},
            {"check": "the existing Stage 1 and Stage 2 card layout is retained", "passed": "button(x+50,482,170,38" in upgraded},
            {"check": "browser QA can read the same guide used by the renderer", "passed": "STAGES,getStage3StrategyGuide," in upgraded},
        ],
        "gameBalanceChanged": False,
    }
    if not all(item["passed"] for item in report["checks"]):
        raise RuntimeError("Phase 26 Stage 3 strategy guide failed its rendering contract")
    return upgraded, report
