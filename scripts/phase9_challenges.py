from __future__ import annotations


def replace_once(text: str, label: str, old: str, new: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one anchor, found {count}")
    return text.replace(old, new, 1)


def enhance_garden_challenges(html: str) -> tuple[str, dict]:
    h, changes = html, []

    def patch(label: str, old: str, new: str) -> None:
        nonlocal h
        h = replace_once(h, label, old, new)
        changes.append(label)

    challenge_logic = """const GARDEN_CHALLENGE_DEFS={
 'three-hearts':{title:'سه قلب، یک پیروزی',description:'هر پناهگاه را با هر سه قلب به پایان برسان.',condition:'state.lives===3'},
 'dew-reserve':{title:'ذخیرهٔ سبز',description:'با دست‌کم ۲۵۰ شبنم باقی‌مانده پیروز شو.',condition:'state.dew>=250'},
 'untouched-garden':{title:'باغ بی‌زخم',description:'یک مرحله را بدون از دست دادن نگهبان تمام کن.',condition:'state.destroyedDefenders===0'},
 'rootglass-hunter':{title:'شکارچی ریشه‌شیشه',description:'ریشه‌ماو باستانی را در پناهگاه سوم شکست بده.',condition:'state.stage===2&&state.bossDefeatedThisRun===true'}
};
function emptyGardenChallengeBook(){
 const contracts={};
 for(const id of Object.keys(GARDEN_CHALLENGE_DEFS))contracts[id]={clears:0};
 return {version:1,contracts};
}
function loadGardenChallengeBook(){
 const fresh=emptyGardenChallengeBook();
 state.gardenChallengesPersisted=true;
 try{
  const saved=JSON.parse(localStorage.getItem('greenDefenseChallengeBookV1')||'null');
  if(saved&&saved.version===1&&saved.contracts&&typeof saved.contracts==='object'&&!Array.isArray(saved.contracts)){
   for(const id of Object.keys(GARDEN_CHALLENGE_DEFS)){
    const value=saved.contracts[id],count=Number(value?.clears);
    fresh.contracts[id].clears=Number.isFinite(count)?Math.max(0,Math.min(99,Math.floor(count))):0;
   }
  }
 }catch(error){state.gardenChallengesPersisted=false;}
 state.gardenChallenges=fresh;
 state.gardenChallengesRecordedForRun=false;
 if(!Number.isFinite(state.destroyedDefenders))state.destroyedDefenders=0;
 return fresh;
}
function gardenChallengeTier(clears){
 const n=Math.max(0,Number(clears)||0);
 return n>=5?3:n>=3?2:n>=1?1:0;
}
function saveGardenChallengeBook(){
 try{
  localStorage.setItem('greenDefenseChallengeBookV1',JSON.stringify(state.gardenChallenges));
  state.gardenChallengesPersisted=true;
 }catch(error){state.gardenChallengesPersisted=false;}
 return state.gardenChallengesPersisted;
}
function challengeBookSummary(){
 const book=state.gardenChallenges||emptyGardenChallengeBook(),out={};
 for(const id of Object.keys(GARDEN_CHALLENGE_DEFS)){
  const clears=book.contracts?.[id]?.clears||0;
  out[id]={clears,tier:gardenChallengeTier(clears)};
 }
 return {version:1,persisted:!!state.gardenChallengesPersisted,contracts:out};
}
function recordGardenChallenges(){
 if(state.gardenChallengesRecordedForRun)return challengeBookSummary();
 const book=state.gardenChallenges||loadGardenChallengeBook();
 state.gardenChallengesRecordedForRun=true;
 const passed={
  'three-hearts':state.lives===3,
  'dew-reserve':state.dew>=250,
  'untouched-garden':(state.destroyedDefenders||0)===0,
  'rootglass-hunter':state.stage===2&&state.bossDefeatedThisRun===true
 };
 const newlyRanked=[];
 let changed=false;
 for(const id of Object.keys(GARDEN_CHALLENGE_DEFS)){
  if(!passed[id])continue;
  const entry=book.contracts[id]||(book.contracts[id]={clears:0});
  const previous=gardenChallengeTier(entry.clears);
  if(entry.clears>=99)continue;
  entry.clears++;
  changed=true;
  const next=gardenChallengeTier(entry.clears);
  if(next>previous)newlyRanked.push({id,tier:next,title:GARDEN_CHALLENGE_DEFS[id].title});
 }
 if(changed)saveGardenChallengeBook();
 for(const item of newlyRanked){
  const rank=['','نشان برنزی','نشان نقره‌ای','نشان طلایی'][item.tier];
  addFloat(640,214+newlyRanked.indexOf(item)*20,item.title+' • '+rank,'#f1d59d');
 }
 return challengeBookSummary();
}
loadGardenChallengeBook();
"""
    patch(
        "install persistent repeatable Garden Oaths and their tier progression",
        "function awardRootglassSigil(e){",
        challenge_logic + "function awardRootglassSigil(e){"
    )

    patch(
        "classify voluntary shovel removal separately from combat death",
        """function removeDefAt(lane,col){
  const d=state.defenders.find(v=>!v.dead&&v.lane===lane&&v.col===col);
  if(!d){message('در این خانه گیاهی برای برداشت نیست.');sfx('click');return false;}
  const spec=DEFENDERS.find(x=>x.id===d.type),refund=Math.floor((spec?.cost||0)*.5);
  state.dew+=refund;
  destroyDef(d);
  addParticles(d.x,d.y,'#d7c58b',15,.9);
  addFloat(d.x,d.y-42,'+'+refund+' شبنم','#ffe5a2');
  message('گیاه برداشته شد؛ نصف هزینه بازگشت.');
  sfx('shovel');
  return true;
}""",
        """function removeDefAt(lane,col){
  const d=state.defenders.find(v=>!v.dead&&v.lane===lane&&v.col===col);
  if(!d){message('در این خانه گیاهی برای برداشت نیست.');sfx('click');return false;}
  const spec=DEFENDERS.find(x=>x.id===d.type),refund=Math.floor((spec?.cost||0)*.5);
  state.dew+=refund;
  destroyDef(d,'harvest');
  addParticles(d.x,d.y,'#d7c58b',15,.9);
  addFloat(d.x,d.y-42,'+'+refund+' شبنم','#ffe5a2');
  message('گیاه برداشته شد؛ نصف هزینه بازگشت.');
  sfx('shovel');
  return true;
}"""
    )

    patch(
        "give defender death an explicit cause with combat as the safe default",
        "function destroyDef(d){",
        "function destroyDef(d,cause='combat'){"
    )

    patch(
        "count combat deaths exactly once but exclude voluntary harvesting",
        """if(d.dead||d.dying>0)return;
 d.dead=true;d.dying=.75;d.attackAnim=0;d.attackKind=null;d.muzzleFlash=0;""",
        """if(d.dead||d.dying>0)return;
 if(cause==='combat')state.destroyedDefenders=(state.destroyedDefenders||0)+1;
 d.dead=true;d.dying=.75;d.attackAnim=0;d.attackKind=null;d.muzzleFlash=0;"""
    )

    patch(
        "reset per-attempt Garden Oath and defender-loss state",
        "state.totalKills=0;state.victoryStage=false;state.bossDefeatedThisRun=false;state.bossRelicNewThisRun=false;",
        "state.totalKills=0;state.victoryStage=false;state.destroyedDefenders=0;state.gardenChallengesRecordedForRun=false;state.bossDefeatedThisRun=false;state.bossRelicNewThisRun=false;"
    )

    patch(
        "record Garden Oaths once when a stage is successfully completed",
        "function finishStage(){recordStageVictory();",
        "function finishStage(){recordStageVictory();recordGardenChallenges();"
    )

    patch(
        "add a visible doorway to the Garden Oath book",
        """ const back=button(205,568,150,43,'بازگشت',()=>state.screen='menu');addHit(back.x,back.y,back.w,back.h,back.action);
 text('با تکمیل هر ناحیه، مسیر بعدی آزاد می‌شود',640,590,11,'#7b866d','600','center');""",
        """ const back=button(205,568,150,43,'بازگشت',()=>state.screen='menu');addHit(back.x,back.y,back.w,back.h,back.action);
 const book=button(535,568,210,43,'دفتر سوگندهای باغ',()=>state.screen='challenges',false,true);addHit(book.x,book.y,book.w,book.h,book.action);
 text('با تکمیل هر ناحیه، مسیر بعدی آزاد می‌شود',640,590,11,'#7b866d','600','center');"""
    )

    challenge_ui = """function drawGardenChallengeBook(){
 const tm=state.visualTime||0;
 drawBackground();ctx.fillStyle='rgba(19,43,32,.42)';ctx.fillRect(0,0,W,H);
 panel(160,70,960,580,.97);
 text('دفتر سوگندهای باغ',640,115,27,'#3d5945','900','center');
 text('چالش‌ها را بارها کامل کن و نشان‌های برنزی، نقره‌ای و طلایی بگیر.',640,145,13,'#718067','600','center');
 const ids=Object.keys(GARDEN_CHALLENGE_DEFS),book=state.gardenChallenges||emptyGardenChallengeBook();
 for(let i=0;i<ids.length;i++){
  const id=ids[i],def=GARDEN_CHALLENGE_DEFS[id],entry=book.contracts?.[id]||{clears:0};
  const clears=Math.max(0,Number(entry.clears)||0),tier=gardenChallengeTier(clears);
  const x=205+(i%2)*445,y=170+Math.floor(i/2)*188;
  panel(x,y,420,164,.92);
  ctx.save();ctx.shadowColor='rgba(128,105,65,.25)';ctx.shadowBlur=10;
  ell(ctx,x+38,y+40,19,19,tier?'#d7c18e':'#c8d0bb',tier?'#987447':'#82917b',1.5);
  text(tier?'✦':'○',x+38,y+46,19,tier?'#70552d':'#788875','900','center');ctx.restore();
  text(def.title,x+75,y+34,16,'#3e5a44','900');
  text(def.description,x+75,y+61,11,'#6d7b64','600');
  const rank=['هنوز نشان نگرفته','برنزی','نقره‌ای','طلایی'][tier];
  text(rank,x+392,y+34,10,tier?'#8a6c3e':'#89927f','800','right');
  text('تکمیل موفق: '+clears+' بار',x+28,y+105,11,'#586e55','700');
  rr(ctx,x+28,y+119,364,9,5,'rgba(91,112,83,.16)','none');
  const progress=clamp(clears/5,0,1);
  if(progress>0)rr(ctx,x+28,y+119,364*progress,9,5,tier===3?'#d0ad6c':tier===2?'#9cae92':'#86a985','none');
  text(clears>=5?'رتبهٔ نهایی • قابل تکرار':'گام بعدی: '+(clears<1?1:clears<3?3:5)+' بار',x+392,y+145,9,'#7b876f','700','right');
 }
 const back=button(535,568,210,43,'بازگشت به ناحیه‌ها',()=>state.screen='stages',false,true);addHit(back.x,back.y,back.w,back.h,back.action);
 text('سوگندها افتخاری‌اند و هیچ تغییری در قدرت یا اقتصاد بازی نمی‌دهند.',640,590,10,'#7b866d','600','center');
}
"""
    patch(
        "render the persistent Garden Oath collection page",
        "function drawHelp(){",
        challenge_ui + "function drawHelp(){"
    )

    patch(
        "route the challenge-book screen through the main render loop",
        "else if(state.screen==='stages')drawStages();else if(state.screen==='help')drawHelp();",
        "else if(state.screen==='stages')drawStages();else if(state.screen==='challenges')drawGardenChallengeBook();else if(state.screen==='help')drawHelp();"
    )

    patch(
        "expose challenge persistence and loss tracking to deterministic browser QA",
        "recordStageVictory,finishStage,finishDefeat,",
        "recordStageVictory,finishStage,finishDefeat,recordGardenChallenges,loadGardenChallengeBook,challengeBookSummary,drawGardenChallengeBook,destroyDef,"
    )

    required = [
        "const GARDEN_CHALLENGE_DEFS=",
        "greenDefenseChallengeBookV1",
        "function recordGardenChallenges()",
        "function challengeBookSummary()",
        "if(cause==='combat')state.destroyedDefenders=(state.destroyedDefenders||0)+1",
        "function destroyDef(d,cause='combat'){",
        "destroyDef(d,'harvest')",
        "state.gardenChallengesRecordedForRun=false",
        "recordStageVictory();recordGardenChallenges();",
        "دفتر سوگندهای باغ",
        "function drawGardenChallengeBook()",
        "state.screen==='challenges'",
        "recordGardenChallenges,loadGardenChallengeBook,challengeBookSummary,drawGardenChallengeBook,destroyDef,"
    ]
    for marker in required:
        if marker not in h:
            raise RuntimeError(f"Garden challenge verification missing marker: {marker}")

    report = {
        "version": 9,
        "contracts": {
            "three-hearts": "win with all 3 core lives",
            "dew-reserve": "win with at least 250 Dewlight",
            "untouched-garden": "win without losing a defender to enemy combat",
            "rootglass-hunter": "defeat the final Rootmaw in Stage 3"
        },
        "progression": "repeatable clears advance bronze/silver/gold ranks at 1/3/5 completions; capped at 99 recorded clears",
        "persistence": "validated versioned localStorage profile with graceful fallback and one completion record per stage attempt",
        "balance": "honorary collection progress only; no gameplay stats, currencies, unlock gates, or enemy balance changes",
        "loss-accounting": "combat deaths use the default destroyDef cause and increment once; voluntary shovel harvesting passes an explicit harvest cause and never counts toward the untouched-garden oath",
        "ui": "Garden Oath collection page reachable from stage selection, showing contract descriptions, clear counts, ranks, and progress",
        "changes": changes
    }
    return h, report
