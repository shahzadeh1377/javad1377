from __future__ import annotations


def replace_once(text: str, label: str, old: str, new: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one anchor, found {count}")
    return text.replace(old, new, 1)


def enhance_boss_progression(html: str) -> tuple[str, dict]:
    h, changes = html, []

    def patch(label: str, old: str, new: str) -> None:
        nonlocal h
        h = replace_once(h, label, old, new)
        changes.append(label)

    patch(
        "load the validated Rootglass Sigil profile",
        """try {
 const storedRecords=JSON.parse(localStorage.getItem('greenDefenseStageRecordsV1')||'{}');
 if(storedRecords&&typeof storedRecords==='object'&&!Array.isArray(storedRecords))state.stageRecords=storedRecords;
} catch(e) { state.stageRecords={}; }""",
        """state.bossRelicUnlocked=false;state.bossRelicNewThisRun=false;state.bossDefeatedThisRun=false;state.bossRelicPersisted=false;
try {
 const storedRecords=JSON.parse(localStorage.getItem('greenDefenseStageRecordsV1')||'{}');
 if(storedRecords&&typeof storedRecords==='object'&&!Array.isArray(storedRecords))state.stageRecords=storedRecords;
} catch(e) { state.stageRecords={}; }
try {
 const storedSigil=JSON.parse(localStorage.getItem('greenDefenseBossRelicV1')||'null');
 if(storedSigil&&storedSigil.version===1&&storedSigil.unlocked===true&&storedSigil.boss==='ancient-rootmaw'){
  state.bossRelicUnlocked=true;state.bossRelicPersisted=true;
 }
} catch(e) {}"""
    )

    patch(
        "reset per-attempt boss award flags without deleting profile unlocks",
        "state.speed=1;state.totalKills=0;state.victoryStage=false;",
        "state.speed=1;state.totalKills=0;state.victoryStage=false;state.bossDefeatedThisRun=false;state.bossRelicNewThisRun=false;"
    )

    award_helper = """function awardRootglassSigil(e){
 if(!e||!e.isBoss||state.stage!==2||state.wave!==3||state.bossDefeatedThisRun)return false;
 state.bossDefeatedThisRun=true;
 if(state.bossRelicUnlocked){state.bossRelicNewThisRun=false;return true;}
 state.bossRelicUnlocked=true;state.bossRelicNewThisRun=true;state.bossRelicPersisted=false;
 const profile={version:1,unlocked:true,boss:'ancient-rootmaw'};
 try{localStorage.setItem('greenDefenseBossRelicV1',JSON.stringify(profile));state.bossRelicPersisted=true;}
 catch(error){state.bossRelicPersisted=false;}
 addImpact(e.x,e.y-25,'boss-relic',1.8);
 addFloat(e.x,e.y-88,'نشان ریشه‌شیشه به‌دست آمد!','#ffe6ab');
 return true;
}
"""
    patch(
        "add idempotent first-clear sigil awarding on actual boss death",
        "function damageEnemy(e,amount,kind='normal',pierce=0,impactData=null){",
        award_helper + "function damageEnemy(e,amount,kind='normal',pierce=0,impactData=null){"
    )

    patch(
        "award only when the final boss enters its death lifecycle",
        "if(e.hp<=0){e.hp=0;e.dying=.75;e.dead=true;e.chargeBurst=0;state.totalKills++;enemyDeathBurst(e,kind);sfx(e.type==='siege'?'blast':'enemyDeath');}",
        "if(e.hp<=0){e.hp=0;if(e.isBoss)awardRootglassSigil(e);e.dying=.75;e.dead=true;e.chargeBurst=0;state.totalKills++;enemyDeathBurst(e,kind);sfx(e.type==='siege'?'blast':'enemyDeath');}"
    )

    patch(
        "show the persistent sigil in the final-stage selection card",
        "text(record?'بهترین: '+record.bestLives+' قلب • '+Math.ceil(record.bestTime)+' ثانیه • '+record.wins+' پیروزی':'هنوز رکوردی ثبت نشده',x+135,478,9,unlocked?'#526e55':'#77786e','700','center');",
        """text(record?'بهترین: '+record.bestLives+' قلب • '+Math.ceil(record.bestTime)+' ثانیه • '+record.wins+' پیروزی':'هنوز رکوردی ثبت نشده',x+135,474,9,unlocked?'#526e55':'#77786e','700','center');
  if(i===2&&state.bossRelicUnlocked)text('✦ نشان ریشه‌شیشه',x+135,490,9,'#fff2c4','900','center');"""
    )
    patch(
        "make room for the persistent final-stage sigil marker",
        "const b=button(x+50,492,170,34,unlocked?'ورود به ناحیه':'قفل است',()=>{if(unlocked)resetStage(i);},!unlocked,unlocked);",
        "const b=button(x+50,500,170,27,unlocked?'ورود به ناحیه':'قفل است',()=>{if(unlocked)resetStage(i);},!unlocked,unlocked);"
    )

    patch(
        "display first-clear and replay-safe boss reward on victory",
        """if(victory){
  const record=state.stageRecords?.[String(state.stage)];
  if(record)text('بهترین نتیجه: '+record.bestLives+' قلب • '+Math.ceil(record.bestTime)+' ثانیه',640,380,12,'#8a7147','800','center');
  text(state.stage<2?'ناحیهٔ بعدی اکنون گشوده شد.':'هر سه ناحیه پاک‌سازی شدند؛ آفرین، نگهبان!',640,407,13,'#6a7a5c','700','center');
  const b=button(470,445,340,46,state.stage<2?'مرحلهٔ بعد':'بازگشت به انتخاب مرحله',()=>{if(state.stage<2)resetStage(state.stage+1);else state.screen='stages';},false,true);addHit(b.x,b.y,b.w,b.h,b.action);
 }else{const b=button(510,440,260,46,'تلاش دوباره',()=>resetStage(state.stage),false,true);addHit(b.x,b.y,b.w,b.h,b.action);}""",
        """if(victory){
  const record=state.stageRecords?.[String(state.stage)];
  if(record)text('بهترین نتیجه: '+record.bestLives+' قلب • '+Math.ceil(record.bestTime)+' ثانیه',640,374,12,'#8a7147','800','center');
  if(state.stage===2&&state.bossDefeatedThisRun){
   panel(395,384,490,48,.94);
   ctx.save();ctx.shadowColor='#d7c18e';ctx.shadowBlur=14;ell(ctx,426,408,13,13,'#d7c18e','#997447',1.5);text('✦',426,413,14,'#5d482b','900','center');ctx.restore();
   text('یادگار ویژه: نشان ریشه‌شیشه',660,404,13,'#80613b','900','center');
   const rewardNote=state.bossRelicNewThisRun?(state.bossRelicPersisted?'اولین پیروزی ثبت شد؛ یادگار به مجموعه افزوده شد.':'یادگار آزاد شد، اما ذخیره‌سازی مرورگر در دسترس نبود.'):'این یادگار پیش‌تر ثبت شده؛ جایزهٔ تکراری ندارد.';
   text(rewardNote,660,421,9,'#68775f','700','center');
  }
  text(state.stage<2?'ناحیهٔ بعدی اکنون گشوده شد.':'هر سه ناحیه پاک‌سازی شدند؛ آفرین، نگهبان!',640,445,13,'#6a7a5c','700','center');
  const b=button(470,462,340,42,state.stage<2?'مرحلهٔ بعد':'بازگشت به انتخاب مرحله',()=>{if(state.stage<2)resetStage(state.stage+1);else state.screen='stages';},false,true);addHit(b.x,b.y,b.w,b.h,b.action);
 }else{const b=button(510,440,260,46,'تلاش دوباره',()=>resetStage(state.stage),false,true);addHit(b.x,b.y,b.w,b.h,b.action);}"""
    )

    patch(
        "expose finish and defeat paths for deterministic reward QA",
        "recordStageVictory,",
        "recordStageVictory,finishStage,finishDefeat,"
    )

    required = [
        "function awardRootglassSigil(e)",
        "greenDefenseBossRelicV1",
        "state.bossRelicUnlocked",
        "state.bossDefeatedThisRun",
        "state.bossRelicPersisted",
        "نشان ریشه‌شیشه",
        "این یادگار پیش‌تر ثبت شده؛ جایزهٔ تکراری ندارد.",
        "recordStageVictory,finishStage,finishDefeat,",
    ]
    for marker in required:
        if marker not in h:
            raise RuntimeError(f"Boss progression verification missing marker: {marker}")

    report = {
        "version": 8,
        "reward": "Rootglass Sigil is awarded only when the final Ancient Rootmaw dies in Stage 3 Wave 4",
        "persistence": "validated versioned localStorage profile; one-time unlock; replay clears per-run flags but never duplicates or removes the saved sigil",
        "countercases": "ordinary Rootmaws, non-final stages, and defeat without boss death cannot grant the sigil",
        "ui": "first-clear reward card on victory and persistent sigil marker on the final-stage selection card",
        "balance": "profile/cosmetic milestone only; no damage, health, Dewlight, or gameplay-stat bonuses",
        "changes": changes,
    }
    return h, report
