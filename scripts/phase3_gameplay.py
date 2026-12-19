from __future__ import annotations

def replace_once(text: str, label: str, old: str, new: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one anchor, found {count}")
    return text.replace(old, new, 1)


def enhance_gameplay(html: str) -> tuple[str, dict]:
    h = html
    changes = []

    def patch(label: str, old: str, new: str) -> None:
        nonlocal h
        h = replace_once(h, label, old, new)
        changes.append(label)

    patch(
        "load persistent per-stage performance records",
        "try { state.unlocked = Math.max(0, Math.min(2, Number(localStorage.getItem('greenDefenseUnlocked')||0))); } catch(e) {}",
        """try { state.unlocked = Math.max(0, Math.min(2, Number(localStorage.getItem('greenDefenseUnlocked')||0))); } catch(e) {}
try {
 const storedRecords=JSON.parse(localStorage.getItem('greenDefenseStageRecordsV1')||'{}');
 if(storedRecords&&typeof storedRecords==='object'&&!Array.isArray(storedRecords))state.stageRecords=storedRecords;
} catch(e) { state.stageRecords={}; }"""
    )

    patch(
        "persist best stage performance on victory",
        "function finishStage(){state.screen='victory';state.paused=false;state.victoryStage=true;state.unlocked=Math.max(state.unlocked,Math.min(2,state.stage+1));try{localStorage.setItem('greenDefenseUnlocked',String(state.unlocked));}catch(e){}sfx('win');}",
        """function recordStageVictory(){
 const key=String(state.stage),records=state.stageRecords||{},old=records[key]||{};
 const attempt={lives:Math.max(0,Number(state.lives)||0),time:Math.round((Number(state.elapsed)||0)*100)/100,kills:Math.max(0,Number(state.totalKills)||0),dew:Math.floor(Number(state.dew)||0)};
 const oldBestTime=Number(old.bestTime),oldBestLives=Number(old.bestLives)||0;
 const hasOld=Number.isFinite(oldBestTime)&&oldBestTime>0;
 const better=!hasOld||attempt.lives>oldBestLives||(attempt.lives===oldBestLives&&attempt.time<oldBestTime);
 const record={
  wins:(Number(old.wins)||0)+1,
  bestLives:better?attempt.lives:oldBestLives,
  bestTime:better?attempt.time:oldBestTime,
  bestKills:better?attempt.kills:(Number(old.bestKills)||0),
  last:attempt
 };
 state.stageRecords={...records,[key]:record};
 try{localStorage.setItem('greenDefenseStageRecordsV1',JSON.stringify(state.stageRecords));}catch(e){}
 return record;
}
function finishStage(){recordStageVictory();state.screen='victory';state.paused=false;state.victoryStage=true;state.unlocked=Math.max(state.unlocked,Math.min(2,state.stage+1));try{localStorage.setItem('greenDefenseUnlocked',String(state.unlocked));}catch(e){}sfx('win');}"""
    )

    patch(
        "show stage records and best defence metrics on selection cards",
        """text(desc[i],x+135,461,11,unlocked?'#4c6950':'#77786e','600','center');
  const b=button(x+50,482,170,38,unlocked?'ورود به ناحیه':'قفل است',()=>{if(unlocked)resetStage(i);},!unlocked,unlocked);addHit(b.x,b.y,b.w,b.h,b.action);""",
        """text(desc[i],x+135,455,11,unlocked?'#4c6950':'#77786e','600','center');
  const record=state.stageRecords?.[String(i)];
  text(record?'بهترین: '+record.bestLives+' قلب • '+Math.ceil(record.bestTime)+' ثانیه • '+record.wins+' پیروزی':'هنوز رکوردی ثبت نشده',x+135,478,9,unlocked?'#526e55':'#77786e','700','center');
  const b=button(x+50,492,170,34,unlocked?'ورود به ناحیه':'قفل است',()=>{if(unlocked)resetStage(i);},!unlocked,unlocked);addHit(b.x,b.y,b.w,b.h,b.action);"""
    )

    patch(
        "show completion time, remaining hearts, dew, and saved best on result screen",
        """text('دشمنان از پا درآمده: '+state.totalKills,640,332,15,'#52634d','700','center');
 if(victory){text(state.stage<2?'ناحیهٔ بعدی اکنون گشوده شد.':'هر سه ناحیه پاک‌سازی شدند؛ آفرین، نگهبان!',640,374,14,'#6a7a5c','700','center');
  const b=button(470,438,340,48,state.stage<2?'مرحلهٔ بعد':'بازگشت به انتخاب مرحله',()=>{if(state.stage<2)resetStage(state.stage+1);else state.screen='stages';},false,true);addHit(b.x,b.y,b.w,b.h,b.action);
 }else{const b=button(510,430,260,48,'تلاش دوباره',()=>resetStage(state.stage),false,true);addHit(b.x,b.y,b.w,b.h,b.action);}
 const back=button(550,510,180,38,'انتخاب مرحله',()=>state.screen='stages');addHit(back.x,back.y,back.w,back.h,back.action);""",
        """text('دشمنان از پا درآمده: '+state.totalKills,640,326,15,'#52634d','700','center');
 text('زمان دفاع: '+Math.ceil(state.elapsed)+' ثانیه  •  قلب باقی: '+state.lives+'  •  شبنم: '+Math.floor(state.dew),640,354,12,'#61745b','700','center');
 if(victory){
  const record=state.stageRecords?.[String(state.stage)];
  if(record)text('بهترین نتیجه: '+record.bestLives+' قلب • '+Math.ceil(record.bestTime)+' ثانیه',640,380,12,'#8a7147','800','center');
  text(state.stage<2?'ناحیهٔ بعدی اکنون گشوده شد.':'هر سه ناحیه پاک‌سازی شدند؛ آفرین، نگهبان!',640,407,13,'#6a7a5c','700','center');
  const b=button(470,445,340,46,state.stage<2?'مرحلهٔ بعد':'بازگشت به انتخاب مرحله',()=>{if(state.stage<2)resetStage(state.stage+1);else state.screen='stages';},false,true);addHit(b.x,b.y,b.w,b.h,b.action);
 }else{const b=button(510,440,260,46,'تلاش دوباره',()=>resetStage(state.stage),false,true);addHit(b.x,b.y,b.w,b.h,b.action);}
 const back=button(550,515,180,36,'انتخاب مرحله',()=>state.screen='stages');addHit(back.x,back.y,back.w,back.h,back.action);"""
    )

    patch(
        "correct help timing and teach the tactical forecast",
        "۲. پیش از موج ۱۲ ثانیه فرصت چیدمان دارید. نخستین دشمن ۵ ثانیه پس از شروع موج می‌رسد؛ هر موج بعدی ۶٫۵ ثانیه فاصلهٔ بازآرایی دارد.",
        "۲. پیش از موج نخست ۱۲ ثانیه فرصت چیدمان دارید؛ نوار رصد تاکتیکی، دشمن بعدی، مسیر ورود و زمان تقریبی رسیدنش را نشان می‌دهد. بین موج‌ها ۶٫۵ ثانیه برای بازآرایی دارید."
    )

    patch(
        "add critical-heart visual warning",
        "text('قلب‌دانه',410,24,11,'#697c63','700');for(let i=0;i<3;i++){ell(ctx,480+i*19,24,7,9,i<state.lives?'#db8c72':'#c4bdb0',i<state.lives?'#95584c':'#9b9388',1);}",
        "text('قلب‌دانه',410,24,11,'#697c63','700');for(let i=0;i<3;i++){ell(ctx,480+i*19,24,7,9,i<state.lives?'#db8c72':'#c4bdb0',i<state.lives?'#95584c':'#9b9388',1);}if(state.lives===1){const pulse=.45+.4*Math.sin(state.visualTime*6);ctx.save();ctx.strokeStyle='rgba(202,85,68,'+pulse+')';ctx.lineWidth=2;ctx.strokeRect(467,7,67,34);ctx.restore();}"
    )

    forecast_code = """function getThreatForecast(){
 const stage=STAGES[state.stage];
 if(!stage)return {kind:'quiet',message:'میدان آرام است'};
 const current=stage.waves[state.wave]||[];
 let event=null,eta=null;
 if(state.prepTimer>0&&state.waveSpawn<current.length){
  event=current[state.waveSpawn];eta=state.prepTimer+event[0]-(state.waveTime||0);
 }else if(state.intermission>0&&state.wave<stage.waves.length-1){
  const next=stage.waves[state.wave+1]||[];
  if(next.length){event=next[0];eta=state.intermission+6.5+event[0];}
 }else if(state.waveSpawn<current.length){
  event=current[state.waveSpawn];eta=event[0]-(state.waveTime||0);
 }
 if(event){
  const counters={
   walker:'نیزه‌خار؛ جام اخگر برای خوشه‌ها',
   raider:'خزه‌بان؛ رهگیری دشمن هوایی',
   armored:'نیزه‌خار؛ نفوذ به زره',
   disruptor:'خزه‌بان؛ قطع تلگراف',
   siege:'سپرپوست؛ چیدمان پراکنده'
  };
  return {kind:'event',type:event[1],title:ENEMIES[event[1]]?.title||event[1],lane:event[2],eta:Math.max(0,eta||0),counter:counters[event[1]]||'خط دفاعی را بازبینی کنید'};
 }
 const alive=(state.enemies||[]).filter(e=>!e.dead&&(e.dying||0)<=0);
 if(alive.length)return {kind:'clearing',alive:alive.length,message:'پاکسازی میدان'};
 return {kind:'quiet',message:state.wave>=stage.waves.length-1?'موج پایانی پاکسازی شد':'فعلاً دشمن دیگری در صف نیست'};
}
function drawThreatForecast(){
 const f=getThreatForecast();
 panel(285,594,865,47,.88);
 const accent=f.kind==='event'?(f.eta<=5?'#dca36e':'#8dbb8b'):f.kind==='clearing'?'#d5bb78':'#93ad8b';
 rr(ctx,299,601,4,33,2,accent,'none');
 text('رصد تاکتیکی',320,611,12,'#415d46','900');
 if(f.kind==='event'){
  text(f.title+'  •  مسیر '+(f.lane+1),705,609,12,'#405e48','800','center');
  text('ورود تا '+Math.ceil(f.eta)+' ثانیه',705,628,10,'#71816a','700','center');
  text('پاسخ پیشنهادی',1126,608,9,'#78866d','700','right');
  text(f.counter,1126,628,10,'#4e684f','800','right');
 }else if(f.kind==='clearing'){
  text('در حال پاکسازی • '+f.alive+' دشمن باقی مانده',705,619,12,'#405e48','800','center');
  text('خط دفاع را ترمیم کنید',1126,619,10,'#63765e','700','right');
 }else{
  text(f.message,705,619,11,'#687963','700','center');
 }
}
function drawGame(){
 drawBackground();drawHUD();"""
    patch(
        "introduce contextual enemy forecast and tactical counter advice",
        "function drawGame(){\n drawBackground();drawHUD();",
        forecast_code
    )

    patch(
        "show lane telegraph five seconds before enemy entry",
        """// Incoming lane warning: the player sees which corridor will be attacked before spawn.
 if(state.incomingWarning){const w=state.incomingWarning,yy=laneGroundY(w.lane);ctx.save();ctx.globalAlpha=.55+.35*Math.sin(state.visualTime*12);ctx.strokeStyle=w.type==='raider'?'#d2fff1':'#ffd9a1';ctx.lineWidth=2.2;ctx.setLineDash([5,6]);ctx.beginPath();ctx.ellipse(BOARD.x+BOARD.w-18,yy,27,17,0,0,Math.PI*2);ctx.stroke();ctx.setLineDash([]);text('ردپا',BOARD.x+BOARD.w-20,yy-31,10,'#fff3d4','900','center');ctx.restore();}""",
        """// Lane telegraph begins five seconds before entry, then intensifies as the enemy approaches.
 const preview=getThreatForecast();
 if(preview.kind==='event'&&preview.eta<=5.2){
  const yy=laneGroundY(preview.lane),urgency=clamp(1-preview.eta/5.2,0,1);
  ctx.save();ctx.globalAlpha=.22+.52*urgency+.08*Math.sin(state.visualTime*12);
  ctx.strokeStyle=preview.type==='raider'?'#d2fff1':preview.type==='siege'?'#ff9b72':'#ffd9a1';
  ctx.lineWidth=2+urgency*1.1;ctx.setLineDash([5,6]);
  ctx.beginPath();ctx.ellipse(BOARD.x+BOARD.w-18,yy,27+urgency*7,17+urgency*4,0,0,Math.PI*2);ctx.stroke();
  ctx.setLineDash([]);text('ورود قریب',BOARD.x+BOARD.w-20,yy-31,10,'#fff3d4','900','center');ctx.restore();
 }"""
    )

    patch(
        "render the tactical forecast without covering the battlefield",
        """for(const f of state.floats){ctx.globalAlpha=clamp(f.life/f.max,0,1);text(f.text,f.x,f.y,13,f.color,'800','center');}ctx.globalAlpha=1;
 // A compact footer keeps the world open and explains the hidden placement snap.""",
        """for(const f of state.floats){ctx.globalAlpha=clamp(f.life/f.max,0,1);text(f.text,f.x,f.y,13,f.color,'800','center');}ctx.globalAlpha=1;
 drawThreatForecast();
 // A compact footer keeps the world open and explains the hidden placement snap."""
    )

    patch(
        "expose deterministic tactical and record APIs to browser QA",
        "state,sim,spawnEnemy,placeDef,damageEnemy,destroyDef,resetStage,startStage,collectDrop,ENEMIES,DEFENDERS,STAGES,",
        "state,sim,spawnEnemy,placeDef,damageEnemy,destroyDef,resetStage,startStage,collectDrop,ENEMIES,DEFENDERS,STAGES,getThreatForecast,recordStageVictory,"
    )

    required = [
        "function getThreatForecast()",
        "function drawThreatForecast()",
        "function recordStageVictory()",
        "greenDefenseStageRecordsV1",
        "رصد تاکتیکی",
        "ورود قریب",
        "بهترین نتیجه:",
        "نوار رصد تاکتیکی"
    ]
    for marker in required:
        if marker not in h:
            raise RuntimeError(f"Gameplay phase verification missing marker: {marker}")

    report = {
        "version": 3,
        "changes": changes,
        "checks": "exact-anchor patches and all gameplay feature markers verified",
        "persistent_records": "best hearts first, then fastest clear with that heart count",
        "forecast": "next enemy, lane, simulation-time ETA, and counter recommendation"
    }
    return h, report
