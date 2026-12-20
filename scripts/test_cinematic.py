from pathlib import Path
# QA pass: transparent-frame blending, every character clip, attack interruption, and siege splash.
import json, os, subprocess, sys, time
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "dist" / "GREEN_DEFENSE_CINEMATIC_TEST.html"
SCREENSHOTS = ROOT / "dist" / "qa-screenshots"
SCREENSHOTS.mkdir(parents=True, exist_ok=True)

def main():
    if not HTML.exists() or HTML.stat().st_size < 20_000_000:
        raise RuntimeError("Expected complete standalone HTML with embedded assets")
    server = subprocess.Popen(
        [sys.executable, "-m", "http.server", "8765", "--directory", str(HTML.parent)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    errors, failed_requests, results = [], [], {}
    try:
        time.sleep(1)
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width":1280,"height":720}, device_scale_factor=1)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append("console: "+m.text) if m.type=="error" else None)
            page.on("requestfailed", lambda req: failed_requests.append(req.url+" :: "+str(req.failure)))
            page.goto("http://127.0.0.1:8765/GREEN_DEFENSE_CINEMATIC_TEST.html?qa=1", wait_until="load", timeout=120000)
            try:
                page.wait_for_function("window.GreenDefenseRigs && window.__GREEN_DEFENSE_QA__", timeout=30000)
            except Exception as exc:
                boot = page.evaluate("""() => {
                  let storageReadable=true;try{localStorage.getItem("greenDefenseBossRelicV1");}catch(e){storageReadable=false;}
                  return {
                    title:document.title,readyState:document.readyState,
                    rigGlobal:typeof window.GreenDefenseRigs,qaGlobal:typeof window.__GREEN_DEFENSE_QA__,
                    bodyText:(document.body?.innerText||"").slice(0,360),storageReadable,
                    scripts:Array.from(document.scripts).map(s=>({src:s.src||null,inlineBytes:s.textContent?.length||0,type:s.type||"classic"}))
                  };
                }""")
                raise RuntimeError("Browser boot timeout; captured page errors="+json.dumps(errors,ensure_ascii=False)+"; failed requests="+json.dumps(failed_requests,ensure_ascii=False)+"; page="+json.dumps(boot,ensure_ascii=False)) from exc
            page.wait_for_function("() => Object.values(window.GreenDefenseRigs.info().rigs).every(r => r.atlasBaked && r.atlasSize)", timeout=60000)
            page.wait_for_timeout(1800)

            boot = page.evaluate("""() => {
              const c=document.querySelector('canvas'), q=window.__GREEN_DEFENSE_QA__;
              const info=window.GreenDefenseRigs.info();
              const rigEntries=Object.entries(info.rigs);
              return {
                title:document.title, canvas:{width:c.width,height:c.height,rect:c.getBoundingClientRect().toJSON()},
                screen:q.state.screen, rigCount:rigEntries.length,
                atlases:rigEntries.map(([name,r])=>({name,baked:r.atlasBaked,clips:r.clips,size:r.atlasSize})),
                externalImages:[...document.images].filter(i=>!i.src.startsWith('data:')).length
              };
            }""")
            assert boot["rigCount"] == 11, f"Expected 11 rigs, got {boot['rigCount']}"
            assert all(x["baked"] and x["size"] for x in boot["atlases"]), "One or more animation atlases did not load"
            assert all(len(x["clips"]) >= 4 for x in boot["atlases"]), "Missing clips on one or more characters"
            assert boot["canvas"]["width"] == 1280 and boot["canvas"]["height"] == 720, f"Bad canvas size: {boot['canvas']}"
            assert boot["screen"] in ("title","game"), f"Unexpected initial screen {boot['screen']}"
            page.screenshot(path=str(SCREENSHOTS/"desktop-title.png"), full_page=True)
            results["boot"] = boot

            enemy_behavior = page.evaluate("""() => {
                const q = window.__GREEN_DEFENSE_QA__;
                const gd = window.GreenDefense;
                const spawnId=(type,lane)=>{const index=q.state.enemies.length;q.spawnEnemy(type,lane);const spawned=q.state.enemies[index];if(!spawned)throw new Error('Enemy spawn did not append an actor: '+type);return spawned.id;};
                q.resetStage(0);
                q.startStage();
                q.state.testMode = true;
                const soloId = spawnId("walker",0);
                const packAId = spawnId("walker",1);
                const packBId = spawnId("walker",1);
                const findEnemy = id => q.state.enemies.find(e => e.id === id);
                const solo=findEnemy(soloId),packA=findEnemy(packAId),packB=findEnemy(packBId);
                solo.x=1000;packA.x=1000;packB.x=1120;
                q.step(.4);
                const movement={soloSpeed:solo.moveSpeed,packSpeed:packA.moveSpeed,packCount:packA.packCount,packBoost:packA.packBoost,soloWalk:solo.walk,packWalk:packA.walk};
                const speedBeforeBrake=packA.moveSpeed,brakeStartX=packA.x;
                packA.rooted=.5;q.step(.2);
                const braking={speedBefore:speedBeforeBrake,speedAfter:packA.moveSpeed,travel:brakeStartX-packA.x};

                q.resetStage(0);
                q.startStage();
                q.placeDef("barkshield",2,1);
                const shield=q.state.defenders[0];
                const interruptId=spawnId("armored",2);
                let armored=findEnemy(interruptId);
                armored.x=shield.x+95;armored.chargeCooldown=0;
                q.step(1/60);
                const chargeTelegraph=armored.chargeWindup;
                q.damageEnemy(armored,1,"thorn",0,{vx:-300,vy:0});
                const interruptedCharge={windup:armored.chargeWindup,effect:q.state.impacts.some(i=>i.kind==="charge-interrupt")};

                q.resetStage(0);
                q.startStage();
                q.placeDef("barkshield",2,1);
                const chargeShield=q.state.defenders[0];
                const armoredId=spawnId("armored",2);
                armored=findEnemy(armoredId);
                armored.x=chargeShield.x+95;armored.chargeCooldown=0;
                q.step(1/60);
                for(let i=44;i>0;i--)q.step(1/60);
                const chargeAfterWindup={windup:armored.chargeWindup,burst:armored.chargeBurst,moveSpeed:armored.moveSpeed};
                const chargeStartX=armored.x;
                for(let i=22;i>0;i--)q.step(1/60);
                const chargeRun={distance:chargeStartX-armored.x,burst:armored.chargeBurst,moveSpeed:armored.moveSpeed};

                q.resetStage(0);
                q.startStage();
                for(const [index,type] of ["walker","raider","armored","disruptor","siege"].entries()){
                    const id=spawnId(type,index);
                    const e=findEnemy(id);
                    q.damageEnemy(e,e.hp+5,"normal",1); // pierce armor so the effect test isolates death rendering
                }
                const fx=q.state.impacts.filter(i=>String(i.kind).startsWith("enemy-death-")).map(i=>i.kind).sort();

                const waveCounts=gd.getStageWaves().map(stage=>stage.waves.map(w=>w.length));
                q.resetStage(2);
                q.startStage();
                q.state.wave=3;q.state.prepTimer=0;q.state.intermission=0;q.state.waveTime=3.99;q.state.waveSpawn=0;
                const forecast=q.getThreatForecast();
                q.step(1/60);
                const simultaneous=q.state.enemies.map(e=>({type:e.type,lane:e.lane,entryLane:e.entryLane,x:e.x}));
                return {movement,braking,chargeTelegraph,interruptedCharge,chargeAfterWindup,chargeRun,fx,waveCounts,forecast,simultaneous};
            }""")
            assert enemy_behavior["movement"]["packCount"] >= 1 and enemy_behavior["movement"]["packBoost"] > 1, f"Walker pack behavior did not engage: {enemy_behavior}"
            assert enemy_behavior["movement"]["packSpeed"] > enemy_behavior["movement"]["soloSpeed"]*1.03, f"Pack momentum did not raise movement speed: {enemy_behavior}"
            assert enemy_behavior["braking"]["speedAfter"] < enemy_behavior["braking"]["speedBefore"]*.25, f"Enemy did not decelerate after rooting: {enemy_behavior}"
            assert enemy_behavior["braking"]["travel"] < enemy_behavior["braking"]["speedBefore"]*.2, f"Enemy coast distance after rooting was not bounded: {enemy_behavior}"
            assert enemy_behavior["chargeTelegraph"] > .6, f"Armored charge did not telegraph: {enemy_behavior}"
            assert enemy_behavior["interruptedCharge"]["windup"] == 0 and enemy_behavior["interruptedCharge"]["effect"], f"A hit did not interrupt the armored charge: {enemy_behavior}"
            assert enemy_behavior["chargeAfterWindup"]["burst"] > .5, f"Armored charge burst did not activate: {enemy_behavior}"
            assert enemy_behavior["chargeRun"]["distance"] > 1.5, f"Armored charge did not produce visible forward motion: {enemy_behavior}"
            assert set(enemy_behavior["fx"]) == {"enemy-death-armored","enemy-death-disruptor","enemy-death-raider","enemy-death-siege","enemy-death-walker"}, f"Enemy-specific death effects missing: {enemy_behavior}"
            assert enemy_behavior["waveCounts"] == [[1,4,6,11],[4,5,5,16],[4,5,6,20]], f"Authored enemy pressure schedule changed unexpectedly: {enemy_behavior['waveCounts']}"
            assert enemy_behavior["forecast"]["groupSize"] == 3 and sorted(enemy_behavior["forecast"]["groupLanes"]) == [0,2,4], f"Simultaneous group forecast incorrect: {enemy_behavior}"
            assert len(enemy_behavior["simultaneous"]) == 3 and {e["lane"] for e in enemy_behavior["simultaneous"]} == {0,2,4}, f"Wave director failed to spawn the three-enemy cross-lane burst in one simulation tick: {enemy_behavior}"
            results["enemy-director-movement-and-effects"] = enemy_behavior
            page.screenshot(path=str(SCREENSHOTS/"enemy-director-phase-4.png"), full_page=True)

            enemy_ai = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state;
              const reset=()=>{q.resetStage(0);q.startStage();s.paused=false;};
              reset();
              for(let i=0;i<5;i++)q.spawnEnemy("walker",1);
              const formation=s.enemies.map(e=>e.x);
              const formationGaps=formation.slice(1).map((x,i)=>x-formation[i]);

              reset();
              const pack=[];
              for(let i=0;i<5;i++){q.spawnEnemy("walker",3);pack.push(s.enemies[s.enemies.length-1]);}
              pack.forEach((e,i)=>e.x=900+i*9);
              q.step(.12);
              const packCap=Math.max(...pack.map(e=>e.packBoost||1));

              const chargeDamage=charged=>{
                reset();
                q.placeDef("barkshield",2,1);
                const plant=s.defenders[0];
                q.spawnEnemy("armored",2);
                const enemy=s.enemies[s.enemies.length-1];
                enemy.attackKind="contact";enemy.attackHitFired=false;
                enemy.attackTargetId=plant.id;enemy.chargeBurst=charged?1:0;
                const before=plant.hp;
                q.resolveEnemyStrike(enemy);
                return before-plant.hp;
              };
              const normalDamage=chargeDamage(false),chargedDamage=chargeDamage(true);

              reset();
              q.placeDef("barkshield",2,2);
              q.placeDef("mosskeeper",2,0);
              const shield=s.defenders.find(d=>d.type==="barkshield");
              const moss=s.defenders.find(d=>d.type==="mosskeeper");
              q.spawnEnemy("disruptor",2);
              const hush=s.enemies[s.enemies.length-1];
              hush.x=shield.x+440;hush.y=shield.y;hush.special=0;hush.telegraph=0;hush.stagger=0;
              q.step(1/60);
              const castStarted=hush.telegraph>1.7;
              for(let i=0;i<112;i++)q.step(1/60);
              const targetPriority={castStarted,shieldDisabled:shield.disabled,mossDisabled:moss.disabled,remainingTelegraph:hush.telegraph};
              return {formation,formationGaps,packCap,normalDamage,chargedDamage,chargeDamageRatio:chargedDamage/normalDamage,targetPriority};
            }""")
            assert enemy_ai["formationGaps"] == [24,24,24,24], f"Same-lane enemies did not retain clear formation spacing: {enemy_ai}"
            assert enemy_ai["packCap"] >= 1.179, f"Walker formation speed bonus did not reach its intended 18% cap: {enemy_ai}"
            assert enemy_ai["normalDamage"] > 0 and enemy_ai["chargeDamageRatio"] >= 1.17, f"Armored charge multiplier was not applied at the contact strike frame: {enemy_ai}"
            assert enemy_ai["targetPriority"]["castStarted"] and enemy_ai["targetPriority"]["mossDisabled"] > 0 and enemy_ai["targetPriority"]["shieldDisabled"] == 0, f"Hushcap did not prioritize the high-value ranged defender over the nearer shield: {enemy_ai}"
            results["enemy-formation-pack-cap-charge-damage-and-ai"] = enemy_ai

            enemy_tactics = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state;
              const reset=()=>{q.resetStage(0);q.startStage();s.paused=false;s.dew=12000;};

              // The raider must re-score remaining lanes after its first scouting pass,
              // not remain bound to the spawn-time snapshot.
              reset();
              q.placeDef("barkshield",0,1);
              q.placeDef("thornlance",1,1);
              q.spawnEnemy("raider",2);
              const raider=s.enemies[s.enemies.length-1];
              const firstTarget=s.defenders.find(d=>d.id===raider.flightTargetId);
              const firstLane=firstTarget?.lane??-1;
              q.placeDef("dewbell",4,1);
              const lateDew=s.defenders.find(d=>d.type==="dewbell"&&d.lane===4);
              raider.flightStage="orbit";raider.flightTimer=q.ENEMIES.raider.flightOrbit;
              q.updateRaiderFlight(raider,1/60);
              const raiderRescan={
                firstLane,firstTargetType:firstTarget?.type??null,
                nextTargetType:s.defenders.find(d=>d.id===raider.flightTargetId)?.type??null,
                nextTargetLane:s.defenders.find(d=>d.id===raider.flightTargetId)?.lane??-1,
                lateDewId:lateDew?.id??null,visitedLanes:raider.flightVisitedLanes,
                stage:raider.flightStage
              };

              // Hushcap locks the selected target, retargets only after it disappears,
              // and restarts the full telegraph before applying silence to the replacement.
              reset();
              q.placeDef("barkshield",2,2);
              q.placeDef("mosskeeper",2,0);
              q.placeDef("thornlance",2,1);
              const shield=s.defenders.find(d=>d.type==="barkshield");
              const moss=s.defenders.find(d=>d.type==="mosskeeper");
              const thorn=s.defenders.find(d=>d.type==="thornlance");
              q.spawnEnemy("disruptor",2);
              const hush=s.enemies[s.enemies.length-1];
              hush.x=shield.x+440;hush.y=shield.y;hush.special=0;hush.telegraph=0;hush.stagger=0;
              q.step(1/60);
              const firstLock=hush.telegraphTargetId;
              const lockedStable=firstLock===moss.id;
              moss.dead=true;
              q.step(1/60);
              const retarget={
                targetId:hush.telegraphTargetId,expectedId:thorn.id,
                restarted:hush.telegraph>1.72,telegraph:hush.telegraph
              };
              q.damageEnemy(hush,1,"spore",0,{vx:-120,vy:0});
              const interrupt={telegraph:hush.telegraph,targetId:hush.telegraphTargetId,stagger:hush.stagger};

              // Rootmaw previews its exact blast radius and ally set, then cancels the
              // old strike if the marked primary blocker is removed during its wind-up.
              reset();
              q.placeDef("barkshield",2,1);
              q.placeDef("dewbell",3,1);
              const primary=s.defenders.find(d=>d.type==="barkshield");
              const ally=s.defenders.find(d=>d.type==="dewbell");
              q.spawnEnemy("siege",2);
              const siege=s.enemies[s.enemies.length-1];
              siege.x=primary.x+8;siege.y=primary.y;siege.attack=0;
              q.step(1/60);
              const preview=s.impacts.find(i=>i.kind==="siege-warning");
              const warning={
                windup:siege.windup,targetId:siege.windupTargetId,expectedId:primary.id,
                radius:preview?.radius??0,targets:preview?.targets??[],allyId:ally.id
              };
              q.destroyDef(primary);
              q.step(1/60);
              const canceled={windup:siege.windup,targetId:siege.windupTargetId,
                cancelEffect:s.impacts.some(i=>i.kind==="warning-cancel")};
              return {raiderRescan,lockedStable,retarget,interrupt,warning,canceled};
            }""")
            assert enemy_tactics["raiderRescan"]["nextTargetType"] == "dewbell" and enemy_tactics["raiderRescan"]["nextTargetLane"] == 4, f"Mirewing did not adapt its remaining scout route to the newly planted high-value target: {enemy_tactics}"
            assert enemy_tactics["lockedStable"], f"Hushcap did not initially lock the highest-value defender: {enemy_tactics}"
            assert enemy_tactics["retarget"]["targetId"] == enemy_tactics["retarget"]["expectedId"] and enemy_tactics["retarget"]["restarted"], f"Hushcap did not restart a full warning after its target was removed: {enemy_tactics}"
            assert enemy_tactics["interrupt"]["telegraph"] == 0 and enemy_tactics["interrupt"]["targetId"] is None, f"Spore hit did not clear the Hushcap telegraph lock: {enemy_tactics}"
            assert enemy_tactics["warning"]["windup"] > 1 and enemy_tactics["warning"]["targetId"] == enemy_tactics["warning"]["expectedId"], f"Rootmaw warning did not lock its primary blocker: {enemy_tactics}"
            assert abs(enemy_tactics["warning"]["radius"]-105) < 1e-8 and enemy_tactics["warning"]["allyId"] in enemy_tactics["warning"]["targets"], f"Rootmaw splash preview did not expose the real radius/affected ally set: {enemy_tactics}"
            assert enemy_tactics["canceled"]["windup"] == 0 and enemy_tactics["canceled"]["targetId"] is None and enemy_tactics["canceled"]["cancelEffect"], f"Rootmaw did not cancel its marked slam when the target disappeared: {enemy_tactics}"
            results["adaptive-raider-and-locked-telegraphs"] = enemy_tactics

            enemy_squads = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state;
              const reset=()=>{q.resetStage(0);q.startStage();s.paused=false;s.dew=12000;};

              // Recon-to-suppression relay: Hushcap must prefer the active Mirewing
              // scouting target, while keeping its own full telegraph and target lock.
              reset();
              q.placeDef("mosskeeper",2,0);
              q.placeDef("dewbell",2,1);
              const moss=s.defenders.find(d=>d.type==="mosskeeper");
              const dew=s.defenders.find(d=>d.type==="dewbell");
              q.spawnEnemy("raider",2);
              const scout=s.enemies[s.enemies.length-1];
              scout.airborne=true;scout.flightStage="orbit";scout.flightTargetId=dew.id;
              scout.flightOrbitX=dew.x;scout.flightOrbitY=dew.y;scout.flightTimer=0;
              q.spawnEnemy("disruptor",2);
              const hush=s.enemies[s.enemies.length-1];
              hush.x=moss.x+440;hush.y=moss.y;hush.special=0;hush.telegraph=0;hush.stagger=0;
              q.step(1/60);
              const reconRelay={
                targetId:hush.telegraphTargetId,expectedScoutedId:dew.id,
                defaultPriorityId:moss.id,telegraph:hush.telegraph,
                marker:s.impacts.some(i=>i.kind==="recon-mark")
              };

              // Without an active scout, Hushcap returns to its established threat score.
              scout.dead=true;
              q.spawnEnemy("disruptor",2);
              const fallback=s.enemies[s.enemies.length-1];
              fallback.x=moss.x+440;fallback.y=moss.y;fallback.special=0;fallback.telegraph=0;fallback.stagger=0;
              q.step(1/60);
              const fallbackPriority={targetId:fallback.telegraphTargetId,expectedId:moss.id};

              // A committed Shardback strike grants a short, capped follow-through
              // only to same-lane Greyling followers behind the breaker.
              reset();
              q.placeDef("barkshield",2,1);
              const blocker=s.defenders.find(d=>d.type==="barkshield");
              q.spawnEnemy("armored",2);
              const breaker=s.enemies[s.enemies.length-1];
              breaker.x=blocker.x+95;breaker.y=blocker.y;
              breaker.attackTargetId=blocker.id;breaker.attackKind="contact";
              breaker.attackHitFired=false;breaker.chargeBurst=1;
              const spawnWalker=(lane,x)=>{
                q.spawnEnemy("walker",lane);
                const e=s.enemies[s.enemies.length-1];e.x=x;e.prevX=x;
                return e;
              };
              const near=spawnWalker(2,breaker.x+100);
              const beyond=spawnWalker(2,breaker.x+225);
              const adjacent=spawnWalker(3,breaker.x+100);
              const control=spawnWalker(4,breaker.x+100);
              q.resolveEnemyStrike(breaker);
              const issued={
                near:near.squadSurgeTimer||0,beyond:beyond.squadSurgeTimer||0,
                adjacent:adjacent.squadSurgeTimer||0,control:control.squadSurgeTimer||0,
                nearFactor:near.squadSurgeFactor||1
              };
              q.step(.15);
              const movement={
                nearBoost:near.coordinatedBoost||1,nearSpeed:near.moveSpeed||0,
                controlBoost:control.coordinatedBoost||1,controlSpeed:control.moveSpeed||0,
                remaining:near.squadSurgeTimer||0
              };

              // An interrupted wind-up cannot issue the follow-through order.
              reset();
              q.placeDef("barkshield",2,1);
              q.spawnEnemy("armored",2);
              const interrupted=s.enemies[s.enemies.length-1];
              interrupted.chargeWindup=.6;interrupted.chargeCooldown=0;
              const waiting=spawnWalker(2,interrupted.x+100);
              q.damageEnemy(interrupted,1,"thorn",0,{vx:-300,vy:0});
              const interruptedOrder={windup:interrupted.chargeWindup,surge:waiting.squadSurgeTimer||0};
              return {reconRelay,fallbackPriority,issued,movement,interruptedOrder};
            }""")
            assert enemy_squads["reconRelay"]["targetId"] == enemy_squads["reconRelay"]["expectedScoutedId"], f"Hushcap did not honor the active Mirewing reconnaissance relay: {enemy_squads}"
            assert enemy_squads["reconRelay"]["targetId"] != enemy_squads["reconRelay"]["defaultPriorityId"], f"Recon relay did not override the normal priority in the targeted scenario: {enemy_squads}"
            assert enemy_squads["reconRelay"]["telegraph"] > 1.7 and enemy_squads["reconRelay"]["marker"], f"Recon relay lacked the normal warning or visible marker: {enemy_squads}"
            assert enemy_squads["fallbackPriority"]["targetId"] == enemy_squads["fallbackPriority"]["expectedId"], f"Hushcap did not fall back to normal target scoring after scout removal: {enemy_squads}"
            assert enemy_squads["issued"]["near"] > 1.3 and abs(enemy_squads["issued"]["nearFactor"]-1.08) < 1e-8, f"Committed Shardback strike did not issue the expected follower order: {enemy_squads}"
            assert enemy_squads["issued"]["beyond"] == 0 and enemy_squads["issued"]["adjacent"] == 0 and enemy_squads["issued"]["control"] == 0, f"Breach follow-through escaped its same-lane 210px boundary: {enemy_squads}"
            assert enemy_squads["movement"]["nearBoost"] > enemy_squads["movement"]["controlBoost"] and enemy_squads["movement"]["nearSpeed"] > enemy_squads["movement"]["controlSpeed"], f"Follow-through did not affect real movement: {enemy_squads}"
            assert enemy_squads["movement"]["nearBoost"] <= 1.220001 and enemy_squads["movement"]["remaining"] > 1.1, f"Combined squad momentum exceeded its cap or expired too early: {enemy_squads}"
            assert enemy_squads["interruptedOrder"]["windup"] == 0 and enemy_squads["interruptedOrder"]["surge"] == 0, f"Interrupted charge incorrectly issued a squad order: {enemy_squads}"
            results["coordinated-squad-synergies"] = enemy_squads
            page.screenshot(path=str(SCREENSHOTS/"enemy-squad-phase-6.png"), full_page=True)

            rootmaw_boss = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state;
              const reset=()=>{
                q.resetStage(2);q.startStage();s.paused=false;s.tutorial=false;
                s.prepTimer=0;s.intermission=0;s.dew=12000;
              };
              const prepareBoss=()=>{
                reset();
                q.placeDef("barkshield",2,4);
                q.placeDef("dewbell",2,5);
                const primary=s.defenders.find(d=>d.type==="barkshield");
                const ally=s.defenders.find(d=>d.type==="dewbell");
                const boss=q.spawnBossForTest(2);
                boss.x=primary.x+8;boss.y=primary.y;boss.attack=100;
                return {boss,primary,ally};
              };

              // Only the final authored Rootmaw of the final stage is promoted.
              reset();
              q.spawnEnemy("siege",2);
              const ordinary=s.enemies[s.enemies.length-1];
              const ordinaryRemainsNormal=!ordinary.isBoss;
              const encounter=prepareBoss();
              const {boss,primary,ally}=encounter;
              const spawn={
                isBoss:!!boss.isBoss,phase:boss.bossPhase,hp:boss.hp,maxHp:boss.maxHp,
                ordinaryRemainsNormal,phaseHud:typeof boss.bossExpose==="number"
              };

              // A real committed slam opens the core for the declared vulnerability window.
              boss.attackTargetId=primary.id;boss.attackKind="siege";boss.attackHitFired=false;
              q.resolveEnemyStrike(boss);
              const slamExposure={remaining:boss.bossExpose,marker:s.impacts.some(i=>i.kind==="boss-core-open")};

              // Cross the 66% threshold and verify the phase transition.
              q.damageEnemy(boss,900,"thorn",1);
              const phaseTwo={phase:boss.bossPhase,hpRatio:boss.hp/boss.maxHp,cooldown:boss.bossPulseCooldown};

              // The second phase locks the blocker and previews the exact pulse radius/targets.
              boss.attack=100;boss.bossPulseCooldown=0;
              q.step(1/60);
              const pulseWarning=s.impacts.find(i=>i.kind==="boss-pulse-warning");
              const warning={
                windup:boss.bossPulseWindup,targetId:boss.bossPulseTargetId,expectedId:primary.id,
                radius:pulseWarning?.radius??0,targets:pulseWarning?.targets??[],allyId:ally.id
              };

              // Destroying the marked defender cancels the pulse without transferring it.
              const allyBeforeCancel=ally.hp;
              q.destroyDef(primary);q.step(1/60);
              const canceled={
                windup:boss.bossPulseWindup,targetId:boss.bossPulseTargetId,
                cancelEffect:s.impacts.some(i=>i.kind==="warning-cancel"),
                allyDamage:allyBeforeCancel-ally.hp
              };

              // A separate encounter verifies a complete pulse: both marked defenders
              // take the configured splash and the core becomes vulnerable afterwards.
              const success=prepareBoss(),activeBoss=success.boss,front=success.primary,near=success.ally;
              q.damageEnemy(activeBoss,900,"thorn",1);
              activeBoss.attack=100;activeBoss.bossPulseCooldown=0;
              const frontBefore=front.hp,nearBefore=near.hp;
              q.step(1/60);
              const pulseStarted=activeBoss.bossPulseWindup>1.3;
              for(let i=0;i<81;i++)q.step(1/60);
              const pulse={
                pulseStarted,frontDamage:frontBefore-front.hp,allyDamage:nearBefore-near.hp,
                exposure:activeBoss.bossExpose,
                impact:s.impacts.some(i=>i.kind==="boss-pulse-impact")
              };

              // Mosskeeper's spore hit can interrupt the charged pulse and expose the core.
              const interrupted=prepareBoss(),interruptBoss=interrupted.boss,interruptTarget=interrupted.primary;
              q.damageEnemy(interruptBoss,900,"thorn",1);
              interruptBoss.attack=100;interruptBoss.bossPulseCooldown=0;
              q.step(1/60);
              const warningBeforeSpore=interruptBoss.bossPulseWindup;
              q.damageEnemy(interruptBoss,1,"spore",0,{vx:-120,vy:0});
              const sporeInterrupt={
                warningBefore:warningBeforeSpore,warningAfter:interruptBoss.bossPulseWindup,
                targetAfter:interruptBoss.bossPulseTargetId,exposure:interruptBoss.bossExpose,
                effect:s.impacts.some(i=>i.kind==="boss-pulse-interrupt")
              };

              // Final phase begins below 30%, with a tighter radius and faster pulse cycle.
              q.damageEnemy(interruptBoss,interruptBoss.hp*.72,"thorn",1);
              const phaseThree={
                phase:interruptBoss.bossPhase,hpRatio:interruptBoss.hp/interruptBoss.maxHp,
                nextPulseCooldown:interruptBoss.bossPulseCooldown
              };
              interruptBoss.bossPulseCooldown=0;interruptBoss.attack=100;
              q.step(1/60);
              const phaseThreeWarning=s.impacts.filter(i=>i.kind==="boss-pulse-warning").slice(-1)[0];
              const finalPulse={
                warning:interruptBoss.bossPulseWindup,radius:phaseThreeWarning?.radius??0
              };
              return {spawn,slamExposure,phaseTwo,warning,canceled,pulse,sporeInterrupt,phaseThree,finalPulse};
            }""")
            assert rootmaw_boss["spawn"]["isBoss"] and rootmaw_boss["spawn"]["maxHp"] == 2400 and rootmaw_boss["spawn"]["ordinaryRemainsNormal"], f"Final Rootmaw promotion or ordinary siege isolation failed: {rootmaw_boss}"
            assert rootmaw_boss["slamExposure"]["remaining"] >= 2.6 and rootmaw_boss["slamExposure"]["marker"], f"Committed Rootmaw slam did not expose the boss core: {rootmaw_boss}"
            assert rootmaw_boss["phaseTwo"]["phase"] == 2 and rootmaw_boss["phaseTwo"]["hpRatio"] < .66, f"Boss did not enter phase two at the 66% threshold: {rootmaw_boss}"
            assert rootmaw_boss["warning"]["windup"] > 1.3 and rootmaw_boss["warning"]["targetId"] == rootmaw_boss["warning"]["expectedId"], f"Boss pulse did not lock its primary target: {rootmaw_boss}"
            assert abs(rootmaw_boss["warning"]["radius"]-158) < 1e-8 and rootmaw_boss["warning"]["allyId"] in rootmaw_boss["warning"]["targets"], f"Boss pulse warning did not expose its exact 158px affected set: {rootmaw_boss}"
            assert rootmaw_boss["canceled"]["windup"] == 0 and rootmaw_boss["canceled"]["targetId"] is None and rootmaw_boss["canceled"]["cancelEffect"] and rootmaw_boss["canceled"]["allyDamage"] == 0, f"Removing the locked target did not cancel the boss pulse cleanly: {rootmaw_boss}"
            assert rootmaw_boss["pulse"]["pulseStarted"] and rootmaw_boss["pulse"]["frontDamage"] > 0 and rootmaw_boss["pulse"]["allyDamage"] > 0 and rootmaw_boss["pulse"]["exposure"] > 2.4 and rootmaw_boss["pulse"]["impact"], f"Root pulse did not damage the marked group and expose the core: {rootmaw_boss}"
            assert rootmaw_boss["sporeInterrupt"]["warningBefore"] > 1.3 and rootmaw_boss["sporeInterrupt"]["warningAfter"] == 0 and rootmaw_boss["sporeInterrupt"]["targetAfter"] is None and rootmaw_boss["sporeInterrupt"]["exposure"] >= 2.8 and rootmaw_boss["sporeInterrupt"]["effect"], f"Mosskeeper spore did not interrupt the boss pulse and expose its core: {rootmaw_boss}"
            assert rootmaw_boss["phaseThree"]["phase"] == 3 and rootmaw_boss["phaseThree"]["hpRatio"] <= .30 and rootmaw_boss["phaseThree"]["nextPulseCooldown"] == 2.6, f"Boss did not enter its final phase at 30% health: {rootmaw_boss}"
            assert rootmaw_boss["finalPulse"]["warning"] > 1.3 and abs(rootmaw_boss["finalPulse"]["radius"]-142) < 1e-8, f"Final phase did not use its tighter 142px pulse pattern: {rootmaw_boss}"
            results["three-phase-rootmaw-boss"] = rootmaw_boss
            page.screenshot(path=str(SCREENSHOTS/"rootmaw-boss-phase-7.png"), full_page=True)

            # Phase 8: the Rootglass Sigil is a persistent first-clear milestone, not a stat bonus.
            rootglass_reward = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state;
              const clearProfile=()=>{
                localStorage.removeItem("greenDefenseBossRelicV1");
                s.bossRelicUnlocked=false;s.bossRelicNewThisRun=false;
                s.bossDefeatedThisRun=false;s.bossRelicPersisted=false;
              };
              clearProfile();

              // Defeat without killing the boss must never grant the relic.
              q.resetStage(2);q.startStage();s.paused=false;
              q.spawnBossForTest(2);
              q.finishDefeat();
              const defeatNoReward={
                screen:s.screen,unlocked:s.bossRelicUnlocked,
                persisted:s.bossRelicPersisted,stored:localStorage.getItem("greenDefenseBossRelicV1")
              };

              // An ordinary siege enemy is not the final authored boss.
              clearProfile();
              q.resetStage(2);q.startStage();s.paused=false;
              q.spawnEnemy("siege",2);
              const ordinary=s.enemies[s.enemies.length-1];
              q.damageEnemy(ordinary,100000,"thorn",1);
              const ordinaryNoReward={
                isBoss:!!ordinary.isBoss,unlocked:s.bossRelicUnlocked,
                stored:localStorage.getItem("greenDefenseBossRelicV1")
              };

              // The real boss death grants and persists exactly one sigil.
              q.resetStage(2);q.startStage();s.paused=false;
              const boss=q.spawnBossForTest(2),killsBefore=s.totalKills;
              q.damageEnemy(boss,100000,"thorn",1);
              const firstProfile=JSON.parse(localStorage.getItem("greenDefenseBossRelicV1")||"null");
              const firstClear={
                isBoss:!!boss.isBoss,dead:!!boss.dead,
                unlocked:s.bossRelicUnlocked,newThisRun:s.bossRelicNewThisRun,
                defeatedThisRun:s.bossDefeatedThisRun,persisted:s.bossRelicPersisted,
                profile:firstProfile,killsDelta:s.totalKills-killsBefore
              };

              // Re-hitting the same dead actor cannot issue another award.
              q.damageEnemy(boss,100000,"thorn",1);
              const duplicateHit={
                killsDelta:s.totalKills-killsBefore,
                unlocked:s.bossRelicUnlocked,newThisRun:s.bossRelicNewThisRun,
                stored:JSON.parse(localStorage.getItem("greenDefenseBossRelicV1")||"null")
              };
              q.finishStage();
              const firstVictoryScreen={screen:s.screen,bossDefeated:s.bossDefeatedThisRun,newThisRun:s.bossRelicNewThisRun};
              return {defeatNoReward,ordinaryNoReward,firstClear,duplicateHit,firstVictoryScreen};
            }""")
            assert not rootglass_reward["defeatNoReward"]["unlocked"] and rootglass_reward["defeatNoReward"]["stored"] is None, f"Defeat without a boss kill incorrectly granted the sigil: {rootglass_reward}"
            assert rootglass_reward["ordinaryNoReward"]["isBoss"] is False and not rootglass_reward["ordinaryNoReward"]["unlocked"] and rootglass_reward["ordinaryNoReward"]["stored"] is None, f"An ordinary Rootmaw incorrectly granted the sigil: {rootglass_reward}"
            assert rootglass_reward["firstClear"]["isBoss"] and rootglass_reward["firstClear"]["dead"] and rootglass_reward["firstClear"]["unlocked"] and rootglass_reward["firstClear"]["newThisRun"] and rootglass_reward["firstClear"]["defeatedThisRun"] and rootglass_reward["firstClear"]["persisted"], f"First final-boss clear did not persist the Rootglass Sigil: {rootglass_reward}"
            assert rootglass_reward["firstClear"]["profile"] == {"version":1,"unlocked":True,"boss":"ancient-rootmaw"} and rootglass_reward["firstClear"]["killsDelta"] == 1, f"Saved sigil profile schema or boss-death accounting is wrong: {rootglass_reward}"
            assert rootglass_reward["duplicateHit"]["killsDelta"] == 1 and rootglass_reward["duplicateHit"]["newThisRun"] and rootglass_reward["duplicateHit"]["stored"] == rootglass_reward["firstClear"]["profile"], f"Repeated damage duplicated or mutated the first-clear reward: {rootglass_reward}"
            assert rootglass_reward["firstVictoryScreen"]["screen"] == "victory" and rootglass_reward["firstVictoryScreen"]["bossDefeated"] and rootglass_reward["firstVictoryScreen"]["newThisRun"], f"Victory flow did not retain the first-clear reward state: {rootglass_reward}"
            results["rootglass-sigil-first-clear"] = rootglass_reward
            page.wait_for_timeout(180)
            page.screenshot(path=str(SCREENSHOTS/"rootglass-sigil-first-clear.png"), full_page=True)

            # The profile must survive a full document reload, then remain owned on replay.
            page.reload(wait_until="load", timeout=120000)
            page.wait_for_function("window.__GREEN_DEFENSE_QA__", timeout=30000)
            reloaded_sigil = page.evaluate("""() => {
              const s=window.__GREEN_DEFENSE_QA__.state;
              return {
                unlocked:s.bossRelicUnlocked,persisted:s.bossRelicPersisted,
                newThisRun:s.bossRelicNewThisRun,defeatedThisRun:s.bossDefeatedThisRun,
                profile:JSON.parse(localStorage.getItem("greenDefenseBossRelicV1")||"null")
              };
            }""")
            assert reloaded_sigil["unlocked"] and reloaded_sigil["persisted"] and not reloaded_sigil["newThisRun"] and not reloaded_sigil["defeatedThisRun"], f"Rootglass Sigil did not reload as a saved profile unlock with clean run flags: {reloaded_sigil}"
            assert reloaded_sigil["profile"] == rootglass_reward["firstClear"]["profile"], f"Reload changed the saved Rootglass Sigil profile: {reloaded_sigil}"
            page.evaluate("window.__GREEN_DEFENSE_QA__.state.screen='stages'")
            page.wait_for_timeout(160)
            page.screenshot(path=str(SCREENSHOTS/"rootglass-sigil-collection.png"), full_page=True)

            replay_sigil = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state;
              q.resetStage(2);q.startStage();s.paused=false;
              const boss=q.spawnBossForTest(2);
              q.damageEnemy(boss,100000,"thorn",1);
              const replay={
                isBoss:!!boss.isBoss,unlocked:s.bossRelicUnlocked,
                newThisRun:s.bossRelicNewThisRun,defeatedThisRun:s.bossDefeatedThisRun,
                persisted:s.bossRelicPersisted,
                profile:JSON.parse(localStorage.getItem("greenDefenseBossRelicV1")||"null")
              };
              q.finishStage();
              replay.screen=s.screen;
              return replay;
            }""")
            assert replay_sigil["isBoss"] and replay_sigil["unlocked"] and replay_sigil["defeatedThisRun"] and replay_sigil["persisted"] and not replay_sigil["newThisRun"], f"Replay incorrectly re-awarded the one-time sigil or lost the profile unlock: {replay_sigil}"
            assert replay_sigil["profile"] == reloaded_sigil["profile"] and replay_sigil["screen"] == "victory", f"Replay mutated the owned sigil or failed the victory flow: {replay_sigil}"
            results["rootglass-sigil-reload-and-replay"] = {"reloaded":reloaded_sigil,"replay":replay_sigil}
            page.wait_for_timeout(140)
            page.screenshot(path=str(SCREENSHOTS/"rootglass-sigil-replay.png"), full_page=True)

            # Phase 9: repeated honorary contracts, combat-only losses, medal ranks and saved collection.
            garden_challenges = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state;
              localStorage.removeItem("greenDefenseChallengeBookV1");
              q.loadGardenChallengeBook();

              const completeAttempt=({stage=0,lives=3,dew=270,losses=0,boss=false}={})=>{
                q.resetStage(stage);q.startStage();s.paused=false;
                s.lives=lives;s.dew=dew;s.destroyedDefenders=0;
                if(losses>0){
                  q.placeDef("barkshield",2,1);
                  const plant=s.defenders.find(d=>d.type==="barkshield");
                  if(!plant)throw new Error("Could not place defender for loss-tracking test");
                  q.destroyDef(plant);
                  if(s.destroyedDefenders!==losses)throw new Error("Combat loss counter did not match the destroyed defender count");
                }
                if(boss){
                  const rootmaw=q.spawnBossForTest(2);
                  q.damageEnemy(rootmaw,rootmaw.hp+100,"thorn",1);
                  if(!s.bossDefeatedThisRun)throw new Error("Final Rootmaw kill did not set the per-run boss flag");
                }
                q.finishStage();
                return q.challengeBookSummary();
              };

              // First qualified clear earns one progress step on the three general oaths.
              const first=completeAttempt();
              // Calling the victory function again during the same attempt cannot double-credit.
              q.finishStage();
              const duplicate=q.challengeBookSummary();

              // One genuine combat casualty and sub-threshold stats should not pass any general oath.
              const failed=completeAttempt({stage:0,lives:2,dew:249,losses:1});
              const afterFailed=q.challengeBookSummary();

              // Four further perfect clears take the first three contracts to gold (5 total).
              const perfectRuns=[];
              for(let i=0;i<4;i++)perfectRuns.push(completeAttempt());
              const afterPerfect=q.challengeBookSummary();

              // Five real final-boss victories independently rank the Rootglass contract to gold.
              const bossRuns=[];
              for(let i=0;i<5;i++)bossRuns.push(completeAttempt({stage:2,lives:3,dew:270,boss:true}));
              const final=q.challengeBookSummary();
              const stored=JSON.parse(localStorage.getItem("greenDefenseChallengeBookV1")||"null");
              s.screen="challenges";
              return {first,duplicate,failed,afterFailed,afterPerfect,final,stored,
                lossesOnLastBossRun:s.destroyedDefenders,
                bossRuns:bossRuns.length,
                oneRunGuard:s.gardenChallengesRecordedForRun};
            }""")
            assert garden_challenges["first"]["contracts"]["three-hearts"]["clears"] == 1 and garden_challenges["first"]["contracts"]["dew-reserve"]["clears"] == 1 and garden_challenges["first"]["contracts"]["untouched-garden"]["clears"] == 1, f"First qualified win did not advance all three general Garden Oaths: {garden_challenges}"
            assert garden_challenges["duplicate"]["contracts"] == garden_challenges["first"]["contracts"], f"Duplicate finishStage call credited the same attempt twice: {garden_challenges}"
            assert garden_challenges["afterFailed"]["contracts"] == garden_challenges["first"]["contracts"], f"Failed contract conditions were incorrectly credited: {garden_challenges}"
            assert garden_challenges["failed"]["contracts"]["rootglass-hunter"]["clears"] == 0, f"Non-boss clear incorrectly advanced the Rootglass contract: {garden_challenges}"
            assert garden_challenges["afterPerfect"]["contracts"]["three-hearts"] == {"clears":5,"tier":3} and garden_challenges["afterPerfect"]["contracts"]["dew-reserve"] == {"clears":5,"tier":3} and garden_challenges["afterPerfect"]["contracts"]["untouched-garden"] == {"clears":5,"tier":3}, f"Repeatable general oaths did not reach gold at five qualified clears: {garden_challenges}"
            assert garden_challenges["final"]["contracts"]["rootglass-hunter"] == {"clears":5,"tier":3}, f"Five actual final Rootmaw kills did not rank the Rootglass contract to gold: {garden_challenges}"
            assert garden_challenges["final"]["contracts"]["three-hearts"]["clears"] == 10 and garden_challenges["final"]["contracts"]["dew-reserve"]["clears"] == 10 and garden_challenges["final"]["contracts"]["untouched-garden"]["clears"] == 10, f"Boss replays did not continue to count qualifying repeatable oaths: {garden_challenges}"
            assert garden_challenges["stored"]["version"] == 1 and garden_challenges["stored"]["contracts"] == {k:{"clears":v["clears"]} for k,v in garden_challenges["final"]["contracts"].items()}, f"Versioned challenge profile did not save its completion counters: {garden_challenges}"
            assert garden_challenges["lossesOnLastBossRun"] == 0 and garden_challenges["oneRunGuard"], f"Per-run combat casualty counter or completion guard was not reset: {garden_challenges}"
            results["garden-oath-contract-progression"] = garden_challenges
            page.wait_for_timeout(180)
            page.screenshot(path=str(SCREENSHOTS/"garden-oath-progress.png"), full_page=True)

            # Reload the page and verify the full challenge collection survives.
            page.reload(wait_until="load", timeout=120000)
            page.wait_for_function("window.__GREEN_DEFENSE_QA__", timeout=30000)
            challenge_reload = page.evaluate("""() => ({
              summary:window.__GREEN_DEFENSE_QA__.challengeBookSummary(),
              raw:JSON.parse(localStorage.getItem("greenDefenseChallengeBookV1")||"null")
            })""")
            assert challenge_reload["summary"]["persisted"] and challenge_reload["summary"]["contracts"] == garden_challenges["final"]["contracts"], f"Garden Oath ranks/counters did not survive a full reload: {challenge_reload}"
            results["garden-oath-profile-reload"] = challenge_reload

            # Open the collection page from stage selection, then return using its own control.
            page.evaluate("window.__GREEN_DEFENSE_QA__.state.screen='stages'")
            page.wait_for_timeout(180)
            challenge_button = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,r=q.hitRegions().filter(x=>x.x<650&&x.x+x.w>630&&x.y>560&&x.y<620);
              return {hits:r,canvas:q.clientPointForLogical(640,589)};
            }""")
            assert challenge_button["hits"], f"Stage-selection challenge-book entry was not rendered: {challenge_button}"
            page.mouse.click(challenge_button["canvas"]["x"],challenge_button["canvas"]["y"])
            page.wait_for_timeout(160)
            challenge_screen = page.evaluate("window.__GREEN_DEFENSE_QA__.state.screen")
            assert challenge_screen == "challenges", f"Challenge-book entry did not open the collection page: {challenge_screen}"
            page.screenshot(path=str(SCREENSHOTS/"garden-oath-collection.png"), full_page=True)
            challenge_back = page.evaluate("window.__GREEN_DEFENSE_QA__.clientPointForLogical(640,589)")
            page.mouse.click(challenge_back["x"],challenge_back["y"])
            page.wait_for_timeout(140)
            challenge_return = page.evaluate("window.__GREEN_DEFENSE_QA__.state.screen")
            assert challenge_return == "stages", f"Challenge-book return control did not restore stage selection: {challenge_return}"
            results["garden-oath-collection-navigation"] = {"opened":challenge_screen,"returned":challenge_return}

            # A malformed profile is ignored safely; restoring the saved profile recovers all ranks.
            challenge_corruption = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state;
              const valid=localStorage.getItem("greenDefenseChallengeBookV1");
              localStorage.setItem("greenDefenseChallengeBookV1","{broken-json");
              const recovered=q.loadGardenChallengeBook();
              const safe=q.challengeBookSummary();
              localStorage.setItem("greenDefenseChallengeBookV1",valid);
              const restored=q.loadGardenChallengeBook();
              return {safe: q.challengeBookSummary(),resetProfile:recovered.contracts,restored:q.challengeBookSummary(),valid:JSON.parse(valid)};
            }""")
            assert challenge_corruption["resetProfile"]["three-hearts"]["clears"] == 0, f"Malformed challenge profile was not safely reset: {challenge_corruption}"
            assert challenge_corruption["restored"]["contracts"] == garden_challenges["final"]["contracts"], f"Valid challenge profile could not be restored after malformed data: {challenge_corruption}"
            results["garden-oath-corrupt-profile-recovery"] = {"safeDefault":challenge_corruption["resetProfile"],"restored":challenge_corruption["restored"]}

            # Phase 10: numeric/profile boundaries, storage failures, and death-lifecycle idempotency.
            quality_edges = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state,key="greenDefenseChallengeBookV1";
              const original=localStorage.getItem(key);
              const readProfile=profile=>{
                localStorage.setItem(key,JSON.stringify(profile));
                q.loadGardenChallengeBook();
                return q.challengeBookSummary();
              };

              const normalized=readProfile({version:1,contracts:{
                "three-hearts":{clears:-4},
                "dew-reserve":{clears:3.9},
                "untouched-garden":{clears:500},
                "rootglass-hunter":{clears:"4.8"},
                "unknown-contract":{clears:77}
              }});
              const wrongVersion=readProfile({version:2,contracts:{
                "three-hearts":{clears:99}
              }});
              const wrongShape=readProfile({version:1,contracts:[]});

              // Verify every medal boundary, not just the first and final rank.
              q.loadGardenChallengeBook();
              const tierCases=[];
              for(const clears of [0,1,2,3,4,5,99]){
                s.gardenChallenges.contracts["three-hearts"].clears=clears;
                const current=q.challengeBookSummary().contracts["three-hearts"];
                tierCases.push({input:clears,clears:current.clears,tier:current.tier});
              }

              // A duplicate death notification for the same defender must count once.
              q.resetStage(0);q.startStage();s.paused=false;
              q.placeDef("barkshield",2,1);
              const defender=s.defenders.find(d=>d.type==="barkshield");
              if(!defender)throw new Error("Could not place defender for duplicate-death audit");
              q.destroyDef(defender);
              const firstLoss=s.destroyedDefenders;
              q.destroyDef(defender);
              const duplicateLoss=s.destroyedDefenders;
              q.resetStage(0);q.startStage();
              const resetLoss=s.destroyedDefenders;

              // A blocked read must fall back safely; a quota error must retain in-memory progress.
              const originalGet=Storage.prototype.getItem,originalSet=Storage.prototype.setItem;
              let blockedRead,quotaWrite;
              try{
                Storage.prototype.getItem=function(){throw new Error("storage read blocked by QA");};
                const volatileBook=q.loadGardenChallengeBook();
                blockedRead=q.challengeBookSummary();
                Storage.prototype.getItem=originalGet;
                Storage.prototype.setItem=function(){throw new Error("storage quota blocked by QA");};
                s.gardenChallenges=volatileBook;
                s.gardenChallengesRecordedForRun=false;
                s.lives=3;s.dew=270;s.stage=0;s.destroyedDefenders=0;
                q.recordGardenChallenges();
                quotaWrite={
                  persisted:s.gardenChallengesPersisted,
                  clears:q.challengeBookSummary().contracts["three-hearts"].clears,
                  runGuard:s.gardenChallengesRecordedForRun
                };
              }finally{
                Storage.prototype.getItem=originalGet;
                Storage.prototype.setItem=originalSet;
              }
              if(original===null)localStorage.removeItem(key);else localStorage.setItem(key,original);
              q.loadGardenChallengeBook();
              return {
                normalized:normalized.contracts,
                wrongVersion:wrongVersion.contracts,
                wrongShape:wrongShape.contracts,
                tierCases,firstLoss,duplicateLoss,resetLoss,
                blockedRead:{persisted:blockedRead.persisted,clears:blockedRead.contracts["three-hearts"].clears},
                quotaWrite
              };
            }""")
            assert quality_edges["normalized"]["three-hearts"] == {"clears":0,"tier":0} and quality_edges["normalized"]["dew-reserve"] == {"clears":3,"tier":2} and quality_edges["normalized"]["untouched-garden"] == {"clears":99,"tier":3} and quality_edges["normalized"]["rootglass-hunter"] == {"clears":4,"tier":2}, f"Numeric profile boundaries were not normalized safely: {quality_edges}"
            assert all(value["clears"] == 0 for value in quality_edges["wrongVersion"].values()) and all(value["clears"] == 0 for value in quality_edges["wrongShape"].values()), f"Unsupported profile versions/shapes did not fall back to empty defaults: {quality_edges}"
            assert [(x["input"],x["tier"]) for x in quality_edges["tierCases"]] == [(0,0),(1,1),(2,1),(3,2),(4,2),(5,3),(99,3)], f"Garden Oath medal thresholds changed or have off-by-one errors: {quality_edges}"
            assert quality_edges["firstLoss"] == 1 and quality_edges["duplicateLoss"] == 1 and quality_edges["resetLoss"] == 0, f"Defender loss accounting was not idempotent or did not reset per attempt: {quality_edges}"
            assert not quality_edges["blockedRead"]["persisted"] and quality_edges["blockedRead"]["clears"] == 0, f"Unavailable profile storage did not degrade safely: {quality_edges}"
            assert not quality_edges["quotaWrite"]["persisted"] and quality_edges["quotaWrite"]["clears"] == 1 and quality_edges["quotaWrite"]["runGuard"], f"Storage quota failure discarded in-memory progress or broke the run guard: {quality_edges}"
            results["phase-10-profile-and-lifecycle-edge-cases"] = quality_edges

            # Phase 11: real economy timings, purchase invariants, disabled/paused/dead producers, and stage schedule integrity.
            economy_audit = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state;
              const definitions=q.DEFENDERS.map(d=>({id:d.id,cost:d.cost,hp:d.hp}));
              const schedules=q.STAGES.map(stage=>({
                name:stage.fa,waves:stage.waves.map(w=>w.map(e=>({at:e[0],type:e[1],lane:e[2]}))),
                counts:stage.waves.map(w=>w.length)
              }));

              // Invalid, unaffordable, and occupied purchases must never debit Dewlight.
              q.resetStage(0);q.startStage();s.paused=false;
              const invalidBefore=s.dew;
              q.placeDef("unknown-defender",0,0);
              const invalid={dewBefore:invalidBefore,dewAfter:s.dew,defenders:s.defenders.length};
              s.dew=49;
              q.placeDef("dewbell",0,0);
              const unaffordable={dew:s.dew,defenders:s.defenders.length};
              s.dew=350;
              q.placeDef("dewbell",0,0);
              const purchased=s.defenders.find(d=>d.type==="dewbell");
              const afterPurchase=s.dew;
              q.placeDef("barkshield",0,0);
              const occupied={dew:s.dew,defenders:s.defenders.length};

              // A real Dewbell produces its first 25-Dewlight drop after 20 seconds,
              // then another every 24 seconds. Collect both and verify exact payback.
              q.resetStage(0);q.startStage();s.paused=false;
              const budgetBefore=s.dew;
              q.placeDef("dewbell",4,0);
              const bell=s.defenders.find(d=>d.type==="dewbell");
              const timing=[];
              const advanceUntil=(predicate,seconds)=>{
                const limit=Math.ceil(seconds*60);
                for(let i=0;i<limit&&!predicate();i++)q.step(1/60);
                return {elapsed:s.elapsed,found:predicate()};
              };
              const advanceFor=seconds=>{for(let i=0;i<Math.ceil(seconds*60);i++)q.step(1/60);};
              const firstWait=advanceUntil(()=>s.drops.length>0,24);
              const firstDrop=s.drops.find(d=>!d.dead);
              const firstAt=s.elapsed;
              const firstValue=firstDrop?.value??null,firstLife=firstDrop?.life??null;
              const dewBeforeFirst=s.dew;
              if(firstDrop){q.collectDrop(firstDrop);q.collectDrop(firstDrop);}
              const firstCollect={dewBefore:dewBeforeFirst,dewAfter:s.dew,dropCount:s.drops.length};
              const secondWait=advanceUntil(()=>s.drops.some(d=>!d.dead),28);
              const secondDrop=s.drops.find(d=>!d.dead);
              const secondAt=s.elapsed;
              const secondValue=secondDrop?.value??null;
              if(secondDrop)q.collectDrop(secondDrop);
              const afterTwoDrops=s.dew;

              // Leave the third drop untouched. It must expire after its 18-second lifetime.
              const thirdWait=advanceUntil(()=>s.drops.some(d=>!d.dead),28);
              const thirdDrop=s.drops.find(d=>!d.dead);
              const thirdAt=s.elapsed,thirdLife=thirdDrop?.life??null;
              const dewBeforeExpiry=s.dew;
              if(thirdDrop)advanceFor(18.2);
              const expired=!s.drops.some(d=>d.id===thirdDrop?.id);
              const afterExpiry={dew:s.dew,unchanged:s.dew===dewBeforeExpiry,drops:s.drops.length};

              // A disabled Dewbell's production clock pauses rather than silently advancing.
              q.resetStage(0);q.startStage();s.paused=false;
              q.placeDef("dewbell",4,0);
              const disabledBell=s.defenders.find(d=>d.type==="dewbell");
              disabledBell.disabled=5;
              const disabledStart=disabledBell.production;
              for(let i=0;i<180;i++)q.step(1/60);
              const afterDisabledThreeSeconds={production:disabledBell.production,drops:s.drops.length,disabled:disabledBell.disabled};
              // A paused simulation must freeze elapsed time and production.
              s.paused=true;
              const pausedBefore={elapsed:s.elapsed,production:disabledBell.production,drops:s.drops.length};
              q.sim(3);
              const pausedAfter={elapsed:s.elapsed,production:disabledBell.production,drops:s.drops.length};
              s.paused=false;
              // After combat death, the producer no longer creates drops.
              q.destroyDef(disabledBell,"combat");
              for(let i=0;i<1500;i++)q.step(1/60);
              const deadProducer={dead:disabledBell.dead,drops:s.drops.length};

              // Validate all authored wave timelines, lane indices and enemy types.
              const scheduleAudit=schedules.map(stage=>({
                waveCounts:stage.counts,
                monotonic:stage.waves.every(w=>w.every((e,i)=>Number.isFinite(e.at)&&e.at>=0&&e.lane>=0&&e.lane<5&&Object.prototype.hasOwnProperty.call(q.ENEMIES,e.type)&&(i===0||e.at>=w[i-1].at)))
              }));
              return {
                definitions,schedules:schedules.map(x=>({name:x.name,counts:x.counts,total:x.counts.reduce((a,b)=>a+b,0)})),scheduleAudit,
                invalid,unaffordable,afterPurchase,occupied,
                budgetBefore,bellCost:50,bellInitialProduction:bell?.productionMax??null,
                firstWait,firstAt,firstValue,firstLife,firstCollect,
                secondWait,secondAt,secondValue,afterTwoDrops,thirdWait,thirdAt,thirdLife,expired,afterExpiry,
                disabledStart,afterDisabledThreeSeconds,pausedBefore,pausedAfter,deadProducer,
                disabledClockStayedFrozen:afterDisabledThreeSeconds.production===disabledStart,
                pauseFrozen:JSON.stringify(pausedBefore)===JSON.stringify(pausedAfter)
              };
            }""")
            assert economy_audit["invalid"] == {"dewBefore":350,"dewAfter":350,"defenders":0}, f"Invalid defender ID mutated the economy: {economy_audit}"
            assert economy_audit["unaffordable"] == {"dew":49,"defenders":0}, f"Unaffordable purchase changed resources or grid: {economy_audit}"
            assert economy_audit["afterPurchase"] == 300 and economy_audit["occupied"] == {"dew":300,"defenders":1}, f"Valid purchase did not debit exactly once or occupied-cell guard failed: {economy_audit}"
            assert [x["cost"] for x in economy_audit["definitions"]] == [50,90,120,95,100,125] and all(x["hp"]>0 for x in economy_audit["definitions"]), f"Defender catalogue economics unexpectedly changed: {economy_audit}"
            assert all(x["waveCounts"]==expected for x,expected in zip(economy_audit["scheduleAudit"],[[1,4,6,11],[4,5,5,16],[4,5,6,20]])) and all(x["monotonic"] for x in economy_audit["scheduleAudit"]), f"An authored wave has invalid lanes, enemy IDs, or non-monotonic timing: {economy_audit}"
            assert economy_audit["firstWait"]["found"] and abs(economy_audit["firstAt"]-20)<.08 and economy_audit["firstValue"]==25 and economy_audit["firstLife"]<=18 and economy_audit["firstLife"]>17.8, f"Dewbell first production window does not match the authored 20s/25-Dewlight timing: {economy_audit}"
            assert economy_audit["firstCollect"]["dewAfter"]-economy_audit["firstCollect"]["dewBefore"]==25, f"A Dewbell drop was not collected exactly once: {economy_audit}"
            assert economy_audit["secondWait"]["found"] and abs(economy_audit["secondAt"]-44)<.1 and economy_audit["secondValue"]==25 and economy_audit["afterTwoDrops"]==350, f"Dewbell did not reach exact nominal break-even after the second 25-Dewlight drop: {economy_audit}"
            assert economy_audit["thirdWait"]["found"] and abs(economy_audit["thirdAt"]-68)<.12 and economy_audit["thirdLife"]<=18 and economy_audit["expired"] and economy_audit["afterExpiry"]["unchanged"], f"Uncollected Dewlight did not expire after its 18s lifetime without minting resources: {economy_audit}"
            assert economy_audit["disabledClockStayedFrozen"] and economy_audit["afterDisabledThreeSeconds"]["drops"]==0, f"Disabled Dewbell generated income or advanced its production clock: {economy_audit}"
            assert economy_audit["pauseFrozen"], f"Paused simulation advanced production or game time: {economy_audit}"
            assert economy_audit["deadProducer"]["dead"] and economy_audit["deadProducer"]["drops"]==0, f"A dead Dewbell continued to generate resources: {economy_audit}"
            results["phase-11-economy-and-stage-schedule-audit"] = economy_audit

            tactical = page.evaluate("""() => {
                const q = window.__GREEN_DEFENSE_QA__;
                q.resetStage(0);
                q.startStage();
                q.state.testMode = true;
                const first = q.getThreatForecast();
                q.state.prepTimer = 0;
                q.state.waveTime = 8;
                q.state.waveSpawn = 0;
                const imminent = q.getThreatForecast();
                q.state.intermission = 5;
                q.state.waveSpawn = 1;
                const intermission = q.getThreatForecast();
                q.state.intermission = 0;
                q.state.enemies = [{dead:false,dying:0},{dead:true,dying:0}];
                const clearing = q.getThreatForecast();

                localStorage.removeItem("greenDefenseStageRecordsV1");
                q.state.stageRecords = {};
                q.state.stage = 0;
                q.state.lives = 2;
                q.state.elapsed = 130;
                q.state.totalKills = 10;
                q.state.dew = 120;
                q.recordStageVictory();
                q.state.lives = 3;
                q.state.elapsed = 150;
                q.state.totalKills = 12;
                q.recordStageVictory();
                q.state.elapsed = 140;
                q.state.totalKills = 14;
                const bestRecord = q.recordStageVictory();

                q.state.prepTimer = 0;
                q.state.intermission = 0;
                q.state.waveTime = 8;
                q.state.waveSpawn = 0;
                q.state.enemies = [];
                // The normal render loop remains active while deterministic simulation is held.
                return {first,imminent,intermission,clearing,bestRecord,
                    stored:JSON.parse(localStorage.getItem("greenDefenseStageRecordsV1")||"{}")["0"]};
            }""")
            assert tactical["first"]["kind"] == "event" and tactical["first"]["type"] == "walker" and tactical["first"]["lane"] == 2, f"Initial threat forecast incorrect: {tactical}"
            assert abs(tactical["first"]["eta"]-21) < 1e-8, f"Initial forecast ETA must include 12s prep + 9s event time: {tactical}"
            assert abs(tactical["imminent"]["eta"]-1) < 1e-8, f"Imminent threat ETA incorrect: {tactical}"
            assert abs(tactical["intermission"]["eta"]-16.5) < 1e-8, f"Intermission forecast must include 5s break + 6.5s prep + 5s event time: {tactical}"
            assert tactical["clearing"]["kind"] == "clearing" and tactical["clearing"]["alive"] == 1, f"Wave clear state forecast incorrect: {tactical}"
            assert tactical["bestRecord"]["wins"] == 3 and tactical["bestRecord"]["bestLives"] == 3 and abs(tactical["bestRecord"]["bestTime"]-140) < 1e-8, f"Persistent best record ordering incorrect: {tactical}"
            assert tactical["stored"]["bestKills"] == 14, f"Best record did not persist its associated kill metric: {tactical}"
            results["tactical-forecast-and-stage-records"] = tactical
            page.screenshot(path=str(SCREENSHOTS/"tactical-forecast.png"), full_page=True)

            # Draw every baked clip to a transparent target and verify non-empty pixels.
            clip_render = page.evaluate("""() => {
              const rigs=window.GreenDefenseRigs.info().rigs, canvas=document.createElement('canvas');
              canvas.width=160;canvas.height=160;const ctx=canvas.getContext('2d'),rows=[];
              for(const [name,rig] of Object.entries(rigs)){
                for(const clip of rig.clips){
                  ctx.clearRect(0,0,160,160);
                  const ok=window.GreenDefenseRigs.drawBaked(ctx,name,clip,.12,8,8,144,144,null);
                  const data=ctx.getImageData(0,0,160,160).data;let filled=0;
                  for(let i=3;i<data.length;i+=4)if(data[i]>8)filled++;
                  rows.push({name,clip,ok,filled});
                }
              }
              return rows;
            }""")
            assert len(clip_render) >= 50, f"Expected all authored clips, got {len(clip_render)}"
            assert all(x["ok"] and x["filled"] > 100 for x in clip_render), f"At least one clip rendered blank: {[x for x in clip_render if not x['ok'] or x['filled']<=100]}"
            results["all-character-clips-render"] = {"count":len(clip_render),"blank":[]}

            # Entry motion must anticipate, accelerate into the walk, and settle into the correct loop.
            entry = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state;
              q.resetStage(0);q.startStage();s.paused=false;
              q.spawnEnemy('walker',2);
              const e=s.enemies[s.enemies.length-1];
              const spawnX=e.x;
              q.step(1/60);
              const first={speed:Math.abs(e.vx),clip:e.rigClip,time:e.entryTime};
              for(let i=1;i<19;i++)q.step(1/60);
              const middle={speed:Math.abs(e.vx),clip:e.rigClip,time:e.entryTime};
              for(let i=0;i<32;i++)q.step(1/60);
              const settled={speed:Math.abs(e.vx),clip:e.rigClip,time:e.entryTime};
              return {spawnX,finalX:e.x,first,middle,settled,entryDuration:e.entryDuration};
            }""")
            assert entry["first"]["clip"] == "walk", f"Enemy did not use the foot-phase-synced walk atlas during entry: {entry}"
            assert 0 < entry["first"]["speed"] < entry["middle"]["speed"] < entry["settled"]["speed"], f"Enemy root motion did not accelerate naturally: {entry}"
            assert entry["settled"]["clip"] == "walk", f"Enemy did not settle into the locomotion loop: {entry}"
            assert entry["finalX"] < entry["spawnX"], f"Enemy did not move forward from its spawn: {entry}"
            results["enemy-entry-and-acceleration"] = entry


            # Deterministic gameplay test: start, place, spawn, then verify attack timing.
            gameplay = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__, s=q.state;
              q.resetStage(0);q.startStage();s.paused=false;
              q.placeDef('barkshield',2,1);
              const defender=s.defenders.find(d=>d.type==='barkshield');
              if(!defender)throw new Error('Barkshield placement failed');
              const enemy=q.spawnEnemy('walker',2);
              const target=s.enemies[s.enemies.length-1];
              target.x=defender.x+8;target.y=defender.y;target.attack=0;
              const hpBefore=defender.hp,firstBlock={lane:target.lane,x:target.x,defX:defender.x,stopRange:q.ENEMIES.walker.stopRange};
              q.step(1/60);
              const afterFirst={stopped:target.stopped,attack:target.attack,attackAnim:target.attackAnim,attackKind:target.attackKind,attackTargetId:target.attackTargetId,targetId:defender.id,lane:target.lane,defLane:defender.lane,x:target.x,defX:defender.x};
              for(let i=1;i<80;i++)q.step(1/60);
              return {screen:s.screen,defenderHpBefore:hpBefore,defenderHpAfter:defender.hp,enemyAttackKind:target.attackKind,enemyAttackAnim:target.attackAnim,enemyCount:s.enemies.length,elapsed:s.elapsed,firstBlock,afterFirst,enemy:{dead:target.dead,dying:target.dying,attack:target.attack,stopped:target.stopped,hit:target.hit},defender:{dead:defender.dead,dying:defender.dying}};
            }""")
            assert gameplay["defenderHpAfter"] < gameplay["defenderHpBefore"], f"Enemy strike did not damage defender on strike frame: {gameplay}"
            results["combat-strike-frame"] = gameplay
            page.screenshot(path=str(SCREENSHOTS/"combat-strike.png"), full_page=True)

            # A projectile hit before contact must cancel an uncommitted enemy strike.
            interrupt = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state;
              q.resetStage(0);q.startStage();s.paused=false;q.placeDef('barkshield',2,1);
              const plant=s.defenders[0],before=plant.hp;
              q.spawnEnemy('walker',2);const enemy=s.enemies[s.enemies.length-1];
              enemy.x=plant.x+8;enemy.y=plant.y;enemy.attack=0;
              q.step(1/60);
              const attackStarted=enemy.attackKind==='contact'&&!enemy.attackHitFired;
              q.damageEnemy(enemy,8,'thorn',0,{vx:-150,vy:0});
              const cancelled=enemy.attackKind===null&&enemy.attackAnim===0;
              q.step(1/60);
              return {attackStarted,cancelled,plantHpBefore:before,plantHpAfter:plant.hp,enemyHit:enemy.hit};
            }""")
            assert interrupt["attackStarted"] and interrupt["cancelled"], f"Hit did not cancel pre-strike attack: {interrupt}"
            assert interrupt["plantHpAfter"] == interrupt["plantHpBefore"], f"Cancelled strike still damaged plant: {interrupt}"
            results["strike-interruption"] = interrupt

            # Heavy Rootmaw must hit its primary blocker and nearby allies once at its slam frame.
            siege = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state;
              q.resetStage(0);q.startStage();s.paused=false;
              q.placeDef('barkshield',2,1);q.placeDef('dewbell',3,1);
              const primary=s.defenders.find(d=>d.type==='barkshield');
              const ally=s.defenders.find(d=>d.type==='dewbell');
              const primaryBefore=primary.hp,allyBefore=ally.hp;
              q.spawnEnemy('siege',2);const boss=s.enemies[s.enemies.length-1];
              boss.x=primary.x+8;boss.y=primary.y;boss.attack=0;boss.windup=0;
              for(let i=0;i<180;i++)q.step(1/60);
              return {primaryBefore,primaryAfter:primary.hp,allyBefore,allyAfter:ally.hp,bossAttackKind:boss.attackKind,bossAttack:boss.attack};
            }""")
            assert siege["primaryAfter"] < siege["primaryBefore"], f"Rootmaw did not damage primary target: {siege}"
            assert siege["allyAfter"] < siege["allyBefore"], f"Rootmaw splash did not damage adjacent ally: {siege}"
            results["siege-slam-and-splash"] = siege

            # Death clips must keep actors in the scene during their .75s clip and then clean up.
            deaths = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__, s=q.state;
              const plant=s.defenders.find(d=>d.type==='barkshield');
              if(!plant)throw new Error('Plant missing before death test');
              q.destroyDef(plant);
              const plantRetained= s.defenders.some(d=>d.id===plant.id && d.dying>0);
              const enemy=s.enemies[s.enemies.length-1];
              q.damageEnemy(enemy,999999,'thorn');
              const enemyRetained= s.enemies.some(e=>e.id===enemy.id && e.dying>0);
              for(let i=0;i<55;i++)q.step(1/60);
              return {plantRetained,enemyRetained,plantRemoved:!s.defenders.some(d=>d.id===plant.id),enemyRemoved:!s.enemies.some(e=>e.id===enemy.id)};
            }""")
            assert deaths["plantRetained"] and deaths["enemyRetained"], f"Death clips did not retain actors: {deaths}"
            assert deaths["plantRemoved"] and deaths["enemyRemoved"], f"Dead actors were not cleaned up: {deaths}"
            results["death-lifecycle"] = deaths

            # Pause/resume correctness.
            pause = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state;
              s.paused=true;const before=s.elapsed;q.sim(.5);const during=s.elapsed;
              s.paused=false;q.sim(1/60);const after=s.elapsed;
              return {before,during,after};
            }""")
            assert abs(pause["during"]-pause["before"]) < 1e-8, f"Simulation advanced while paused: {pause}"
            assert pause["after"] > pause["during"], f"Simulation did not resume: {pause}"
            results["pause-resume"] = pause

            # Verify the actual shovel-card interaction, 50% refund, and plant death cleanup.
            harvest_setup = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state;
              q.resetStage(0);q.startStage();s.paused=false;
              q.placeDef('thornlance',2,1);
              return {dewBefore:s.dew,plant:s.defenders.find(d=>d.type==='thornlance')?.id};
            }""")
            assert harvest_setup["plant"] is not None, f"Could not place plant for harvest test: {harvest_setup}"
            page.wait_for_timeout(120)
            shovel_hit = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,regions=q.hitRegions();
              const matches=regions.filter(h=>h.name==='selectShovel'),x=1044,y=99;
              const covering=regions.filter(h=>x>=h.x&&x<=h.x+h.w&&y>=h.y&&y<=h.y+h.h);
              return {matches,covering,screen:q.state.screen,paused:q.state.paused,visible:document.querySelector('canvas')?.getBoundingClientRect().toJSON()};
            }""")
            assert shovel_hit["matches"] and shovel_hit["covering"] and shovel_hit["covering"][-1]["name"]=="selectShovel", f"Shovel control was not topmost at click point: {shovel_hit}"
            shovel_box = shovel_hit["matches"][-1]
            client_point = page.evaluate("""({x,y}) => {
              const q=window.__GREEN_DEFENSE_QA__,p=q.clientPointForLogical(x,y);
              return {...p,top:q.topElementAtClient(p.x,p.y)};
            }""", {"x":shovel_box["x"]+shovel_box["w"]/2,"y":shovel_box["y"]+shovel_box["h"]/2})
            page.mouse.click(client_point["x"],client_point["y"])
            page.wait_for_timeout(80)
            selected_tool = page.evaluate("window.__GREEN_DEFENSE_QA__.state.selected")
            assert selected_tool == "__shovel__", f"Shovel card did not activate: selected={selected_tool}, hit={shovel_hit}, client={client_point}, browser_errors={errors}"
            page.mouse.click(431.92,385.92)  # logical cell (lane 2, column 1)
            page.wait_for_timeout(120)
            harvest = page.evaluate("""() => {
              const s=window.__GREEN_DEFENSE_QA__.state;
              const oldId=__OLD_ID__;
              const actor=s.defenders.find(d=>d.id===oldId);
              return {dew:s.dew,selected:s.selected,retainedForDeath:!!actor&&actor.dead&&actor.dying>0,remaining:s.defenders.some(d=>d.id===oldId&&!d.dead),destroyedDefenders:s.destroyedDefenders||0};
            }""".replace("__OLD_ID__", str(harvest_setup["plant"])))
            expected_refund = int(90 * .5)
            assert harvest["dew"] == harvest_setup["dewBefore"] + expected_refund, f"Harvest refund mismatch: {harvest}"
            assert harvest["selected"] == "__shovel__", f"Shovel should stay selected for consecutive harvesting: {harvest}"
            assert harvest["retainedForDeath"] and not harvest["remaining"], f"Harvest did not play plant death lifecycle: {harvest}"
            assert harvest["destroyedDefenders"] == 0, f"Voluntary harvesting was incorrectly counted as a combat casualty: {harvest}"
            results["shovel-harvest-ui"] = {**harvest,"toolCardActivated":True,"hitRegion":shovel_hit["matches"][-1],"refund":expected_refund}

            # Test every enemy's multi-angle renderer with bank, hit, and attack poses.
            enemy_views = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state;
              q.resetStage(0);q.startStage();s.paused=false;
              const types=Object.keys(q.ENEMIES),out=[];
              for(let i=0;i<types.length;i++){
                const type=types[i],lane=i%5;q.spawnEnemy(type,lane);
                const e=s.enemies[s.enemies.length-1];
                e.x=650+i*4;e.y=250+i*48;e.vx=-40;e.vy=(i-2)*19;e.visualYaw=(i-2)*.16;
                e.hit=.12;e.impactAngle=(i-2)*.32;e.attackAnim=.22;e.attackAnimMax=.5;
                e.attackKind='contact';e.attackTargetId=9999;
                q.drawEnemy(type,e.x,e.y,s.visualTime,1,e);
                out.push({type,visualYaw:e.visualYaw,bank:e.flightBank||0});
              }
              return out;
            }""")
            assert len(enemy_views) == 5, f"Expected five enemy render profiles: {enemy_views}"
            results["multi-angle-enemy-render"] = enemy_views
            page.screenshot(path=str(SCREENSHOTS/"enemy-perspective-test.png"), full_page=True)

            # Exercise the pause overlay and both routes back to the main menu.
            page.mouse.click(975,24)  # pause
            page.wait_for_timeout(100)
            pause_ui = page.evaluate("({paused:window.__GREEN_DEFENSE_QA__.state.paused,screen:window.__GREEN_DEFENSE_QA__.state.screen})")
            assert pause_ui["paused"] and pause_ui["screen"] == "game", f"Pause control failed: {pause_ui}"
            page.mouse.click(640,468)  # pause overlay: return to main menu
            page.wait_for_timeout(100)
            menu_ui = page.evaluate("({paused:window.__GREEN_DEFENSE_QA__.state.paused,screen:window.__GREEN_DEFENSE_QA__.state.screen})")
            assert not menu_ui["paused"] and menu_ui["screen"] == "menu", f"Pause menu return failed: {menu_ui}"
            q_sound = page.evaluate("""async () => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state;
              q.stopMusic();q.resetStage(0);q.startStage();s.paused=false;
              q.audioInit();
              const samplesReady=await q.loadAudioSamples();
              q.startMusic();
              s.enemies=[{type:'walker',dead:false,dying:0}];q.refreshMusicScene();
              const battle=q.audioDiagnostics().musicTrack;
              s.enemies=[{type:'siege',dead:false,dying:0}];q.refreshMusicScene();
              const boss=q.audioDiagnostics().musicTrack;
              s.enemies=[];q.refreshMusicScene();
              const calm=q.audioDiagnostics().musicTrack;
              ['blast','shovel','enemySpawn','enemyDeath','heavyStep','armoredStep','raiderStep','softStep','plant','collect','siegeCharge','win'].forEach((kind,i)=>q.sfx(kind,220+i*82,.92));
              return {audioCreated:!!s.audio,sfxEnabled:s.sfxOn,samplesReady,battle,boss,calm,diagnostics:q.audioDiagnostics()};
            }""")
            page.wait_for_timeout(700)
            q_sound["afterTick"] = page.evaluate("window.__GREEN_DEFENSE_QA__.audioDiagnostics()")
            assert q_sound["audioCreated"] and q_sound["samplesReady"], f"Recorded audio samples did not decode: {q_sound}"
            assert q_sound["diagnostics"]["graphReady"] and all(q_sound["diagnostics"]["buses"].values()), f"Audio mixer/limiter graph did not initialize: {q_sound}"
            assert q_sound["diagnostics"]["samplesReady"] and q_sound["diagnostics"]["embeddedSamples"] >= 20 and q_sound["diagnostics"]["decodedSamples"] == q_sound["diagnostics"]["embeddedSamples"], f"Not all embedded samples decoded: {q_sound}"
            assert q_sound["battle"] == "musicBattle" and q_sound["boss"] == "musicBoss" and q_sound["calm"] is None, f"Adaptive soundtrack did not switch across combat states: {q_sound}"
            assert q_sound["diagnostics"]["events"] >= 10 and q_sound["diagnostics"]["voices"] >= 15, f"Recorded foley events were not scheduled: {q_sound}"
            assert q_sound["afterTick"]["musicTransitions"] >= 3 and q_sound["afterTick"]["musicVoices"] >= 1, f"Crossfaded music scheduler did not run: {q_sound}"
            assert not q_sound["afterTick"]["decodeError"], f"Audio decode error: {q_sound}"
            results["pause-menu-and-sound"] = {"pause":pause_ui,"mainMenu":menu_ui,"audio":q_sound}
            page.screenshot(path=str(SCREENSHOTS/"main-menu-after-pause.png"), full_page=True)

            # Render at common desktop and portrait-mobile viewports; ensure no JS errors and no blank canvas.
            for name, viewport in [
                ("desktop-1080p", {"width":1920,"height":1080}),
                ("android-portrait", {"width":412,"height":915}),
                ("android-landscape", {"width":915,"height":412}),
                ("compact-portrait", {"width":360,"height":640}),
                ("compact-landscape", {"width":740,"height":360})
            ]:
                page.set_viewport_size(viewport)
                page.wait_for_timeout(350)
                dims=page.evaluate("""() => {
                  const c=document.querySelector('canvas'),r=c.getBoundingClientRect();
                  const px=c.getContext('2d').getImageData(Math.max(0,Math.floor(c.width/2)),Math.max(0,Math.floor(c.height/2)),1,1).data;
                  const alphaSamples=[];for(const [fx,fy] of [[.08,.08],[.5,.08],[.92,.08],[.08,.5],[.5,.5],[.92,.5],[.08,.92],[.5,.92],[.92,.92]]){const p=c.getContext('2d').getImageData(Math.min(c.width-1,Math.floor(c.width*fx)),Math.min(c.height-1,Math.floor(c.height*fy)),1,1).data;alphaSamples.push(p[3]);}
                  return {canvas:[c.width,c.height],rect:[r.width,r.height],pixel:Array.from(px),alphaSamples,scroll:[document.documentElement.scrollWidth,document.documentElement.scrollHeight]};
                }""")
                assert dims["canvas"] == [viewport["width"],viewport["height"]], f"Canvas did not resize: {name} {dims}"
                assert dims["rect"] == [viewport["width"],viewport["height"]], f"Canvas CSS size mismatch: {name} {dims}"
                assert dims["scroll"][0] <= viewport["width"]+1, f"Horizontal overflow: {name} {dims}"
                assert dims["scroll"][1] <= viewport["height"]+1, f"Vertical overflow: {name} {dims}"
                assert sum(1 for alpha in dims["alphaSamples"] if alpha > 0) >= 5, f"Canvas appears blank or is not rendering across the viewport: {name} {dims}"
                page.screenshot(path=str(SCREENSHOTS/f"{name}.png"), full_page=True)
                results[name]=dims

            # Touch-specific smoke test: use actual touchscreen taps, not synthesized mouse clicks.
            mobile_page = browser.new_page(viewport={"width":412,"height":915}, device_scale_factor=1, is_mobile=True, has_touch=True)
            mobile_page.on("pageerror", lambda e: errors.append("mobile: "+str(e)))
            mobile_page.on("console", lambda m: errors.append("mobile console: "+m.text) if m.type=="error" else None)
            mobile_page.on("requestfailed", lambda req: failed_requests.append("mobile: "+req.url+" :: "+str(req.failure)))
            mobile_page.goto("http://127.0.0.1:8765/GREEN_DEFENSE_CINEMATIC_TEST.html?qa=1", wait_until="load", timeout=120000)
            mobile_page.wait_for_function("window.GreenDefenseRigs && window.__GREEN_DEFENSE_QA__", timeout=30000)
            mobile_page.wait_for_function("() => Object.values(window.GreenDefenseRigs.info().rigs).every(r => r.atlasBaked && r.atlasSize)", timeout=60000)
            mobile_page.evaluate("window.__GREEN_DEFENSE_QA__.state.screen='stages'")
            mobile_page.wait_for_timeout(220)
            mobile_stage = mobile_page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,hits=q.hitRegions(),point=q.clientPointForLogical(640,589);
              const invalid=hits.filter(h=>![h.x,h.y,h.w,h.h].every(Number.isFinite)||h.w<=0||h.h<=0||h.x<-.5||h.y<-.5||h.x+h.w>1280.5||h.y+h.h>720.5);
              const book=hits.filter(h=>h.x<650&&h.x+h.w>630&&h.y>560&&h.y<620);
              const minDimensionCss=book.length?Math.min(book[0].w,book[0].h)*point.scale:0;
              const slopCss=Math.min(22,Math.max(0,(44-minDimensionCss)*.5));
              const touchOffset=book.length?book[0].h*point.scale*.5+slopCss*.8:0;
              return {screen:q.state.screen,hitCount:hits.length,invalidHitRegions:invalid,bookHits:book,point,
                visualTargetCssHeight:book.length?book[0].h*point.scale:0,minDimensionCss,slopCss,
                effectiveMinTargetCss:minDimensionCss+2*slopCss,touchOffset,outsideExactRegion:touchOffset>book[0].h*point.scale*.5};
            }""")
            assert mobile_stage["bookHits"] and not mobile_stage["invalidHitRegions"], f"Mobile stage-selection hit regions are missing or outside the logical canvas: {mobile_stage}"
            assert mobile_stage["effectiveMinTargetCss"] >= 43.9 and mobile_stage["outsideExactRegion"], f"Touch fallback did not expand the small portrait hit target to an effective 44 CSS pixels: {mobile_stage}"
            mobile_page.touchscreen.tap(mobile_stage["point"]["x"], mobile_stage["point"]["y"]+mobile_stage["touchOffset"])
            mobile_page.wait_for_timeout(220)
            mobile_challenges = mobile_page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,hits=q.hitRegions(),point=q.clientPointForLogical(640,589);
              const invalid=hits.filter(h=>![h.x,h.y,h.w,h.h].every(Number.isFinite)||h.w<=0||h.h<=0||h.x<-.5||h.y<-.5||h.x+h.w>1280.5||h.y+h.h>720.5);
              const back=hits.filter(h=>h.x<650&&h.x+h.w>630&&h.y>560&&h.y<620);
              const minDimensionCss=back.length?Math.min(back[0].w,back[0].h)*point.scale:0;
              const slopCss=Math.min(22,Math.max(0,(44-minDimensionCss)*.5));
              const touchOffset=back.length?back[0].h*point.scale*.5+slopCss*.8:0;
              return {screen:q.state.screen,hitCount:hits.length,invalidHitRegions:invalid,point,
                visualTargetCssHeight:back.length?back[0].h*point.scale:0,slopCss,
                effectiveMinTargetCss:minDimensionCss+2*slopCss,touchOffset};
            }""")
            assert mobile_challenges["screen"] == "challenges" and not mobile_challenges["invalidHitRegions"], f"Touch edge-tap did not open the Garden Oath screen or its hit areas escaped bounds: {mobile_challenges}"
            mobile_page.screenshot(path=str(SCREENSHOTS/"mobile-garden-oath-touch.png"), full_page=True)
            mobile_page.touchscreen.tap(mobile_challenges["point"]["x"], mobile_challenges["point"]["y"]+mobile_challenges["touchOffset"])
            mobile_page.wait_for_timeout(180)
            mobile_return = mobile_page.evaluate("window.__GREEN_DEFENSE_QA__.state.screen")
            assert mobile_return == "stages", f"Touch edge-tap did not return from the Garden Oath screen: {mobile_return}"

            # Repeat the same off-center tap with a compact landscape phone geometry.
            mobile_page.set_viewport_size({"width":915,"height":412})
            mobile_page.evaluate("window.__GREEN_DEFENSE_QA__.state.screen='stages'")
            mobile_page.wait_for_timeout(220)
            landscape_stage = mobile_page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,hits=q.hitRegions(),point=q.clientPointForLogical(640,589);
              const button=hits.filter(h=>h.x<650&&h.x+h.w>630&&h.y>560&&h.y<620)[0];
              const minDimensionCss=button?Math.min(button.w,button.h)*point.scale:0;
              const slopCss=Math.min(22,Math.max(0,(44-minDimensionCss)*.5));
              return {screen:q.state.screen,point,button,scale:point.scale,slopCss,
                effectiveMinTargetCss:minDimensionCss+2*slopCss,
                touchOffset:button?button.h*point.scale*.5+slopCss*.8:0};
            }""")
            assert landscape_stage["button"] and landscape_stage["effectiveMinTargetCss"] >= 43.9, f"Landscape touch target did not meet the 44 CSS-pixel minimum: {landscape_stage}"
            mobile_page.touchscreen.tap(landscape_stage["point"]["x"],landscape_stage["point"]["y"]+landscape_stage["touchOffset"])
            mobile_page.wait_for_timeout(200)
            landscape_open = mobile_page.evaluate("window.__GREEN_DEFENSE_QA__.state.screen")
            assert landscape_open == "challenges", f"Off-center touch tap failed in landscape: {landscape_stage}"
            mobile_page.screenshot(path=str(SCREENSHOTS/"mobile-landscape-garden-oath-touch.png"),full_page=True)
            landscape_back = mobile_page.evaluate("window.__GREEN_DEFENSE_QA__.clientPointForLogical(640,589)")
            mobile_page.touchscreen.tap(landscape_back["x"],landscape_back["y"]+landscape_stage["touchOffset"])
            mobile_page.wait_for_timeout(160)
            landscape_return = mobile_page.evaluate("window.__GREEN_DEFENSE_QA__.state.screen")
            assert landscape_return == "stages", f"Landscape touch back edge-tap failed: {landscape_return}"

            # Mouse pointers retain the original exact bounds and do not receive touch slop.
            page.set_viewport_size({"width":1280,"height":720})
            page.evaluate("window.__GREEN_DEFENSE_QA__.state.screen='stages'")
            page.wait_for_timeout(180)
            mouse_edge = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,hits=q.hitRegions(),point=q.clientPointForLogical(640,589);
              const button=hits.filter(h=>h.x<650&&h.x+h.w>630&&h.y>560&&h.y<620)[0];
              return {point,button,edgeOffset:button?button.h*point.scale*.5+1:0};
            }""")
            assert mouse_edge["button"], f"Stage-selection button missing for mouse-precision regression: {mouse_edge}"
            page.mouse.click(mouse_edge["point"]["x"],mouse_edge["point"]["y"]+mouse_edge["edgeOffset"])
            page.wait_for_timeout(140)
            mouse_outside_screen=page.evaluate("window.__GREEN_DEFENSE_QA__.state.screen")
            assert mouse_outside_screen=="stages", f"Touch expansion leaked into mouse hit geometry: {mouse_edge} => {mouse_outside_screen}"
            results["phase-12-touch-target-and-mouse-precision"] = {
                "portrait":mobile_stage,
                "portraitReturn":mobile_return,
                "landscape":landscape_stage,
                "landscapeOpen":landscape_open,
                "landscapeReturn":landscape_return,
                "mouseOutsideRemainsUnclicked":mouse_outside_screen
            }
            mobile_page.close()

            # Phase 13: full authored-stage strategy sweep using real simulation, resource production, purchases and the final boss.
            campaign_strategy = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state;
              const originalRandom=Math.random;
              const seedFor=stage=>{
                let seed=(0x51f15e+stage*0x9e3779b9)>>>0;
                Math.random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
              };
              const initial=[
                {id:"dewbell",lane:2,col:0},
                {id:"thornlance",lane:2,col:4},
                {id:"embercup",lane:4,col:4}
              ];
              const buildOrder=[
                {id:"dewbell",lane:4,col:0},
                {id:"mosskeeper",lane:0,col:4},
                {id:"thornlance",lane:1,col:4},
                {id:"barkshield",lane:2,col:6},
                {id:"mosskeeper",lane:3,col:4},
                {id:"bloomweaver",lane:2,col:5},
                {id:"thornlance",lane:4,col:6},
                {id:"embercup",lane:1,col:6},
                {id:"bloomweaver",lane:0,col:5},
                {id:"thornlance",lane:3,col:6},
                {id:"mosskeeper",lane:4,col:5},
                {id:"embercup",lane:3,col:6},
                {id:"barkshield",lane:0,col:6},
                {id:"bloomweaver",lane:4,col:7}
              ];
              const outcomes=[];
              q.stopMusic();s.musicOn=false;s.sfxOn=false;s.muted=true;
              try{
                for(let stage=0;stage<3;stage++){
                  seedFor(stage);
                  q.resetStage(stage);q.startStage();s.paused=false;s.speed=1;s.tutorial=false;
                  const purchases=[];
                  const place=(item,kind)=>{
                    const before=s.defenders.length,dewBefore=s.dew;
                    q.placeDef(item.id,item.lane,item.col);
                    if(s.defenders.length>before){
                      purchases.push({kind,id:item.id,lane:item.lane,col:item.col,at:Math.round(s.elapsed*100)/100,cost:dewBefore-s.dew,remainingDew:s.dew});
                      return true;
                    }
                    return false;
                  };
                  for(const item of initial)if(!place(item,"opening"))throw new Error("Opening build failed: "+JSON.stringify({stage,item,dew:s.dew}));
                  let queue=buildOrder.map(x=>({...x})),collected=0,collectedValue=0,maxEnemies=0,maxDefenders=s.defenders.length;
                  // Model deliberate manual collection passes every 15 game seconds.
                  // This stays inside the authored 18-second drop lifetime with margin.
                  const collectionInterval=15;let nextCollectionAt=collectionInterval;
                  const maxSeconds=720,dt=1/30,maxSteps=Math.ceil(maxSeconds/dt);
                  let steps=0;
                  for(;steps<maxSteps&&s.screen==="game";steps++){
                    q.step(dt);
                    if(s.elapsed+1e-8>=nextCollectionAt){
                      const drops=s.drops.slice();
                      for(const drop of drops){
                        if(!drop.dead){q.collectDrop(drop);collected++;collectedValue+=drop.value||25;}
                      }
                      while(nextCollectionAt<=s.elapsed+1e-8)nextCollectionAt+=collectionInterval;
                    }
                    // Buy in authored priority order whenever the real purse can cover the exact cost.
                    for(let i=0;i<queue.length;){
                      const item=queue[i],spec=q.DEFENDERS.find(x=>x.id===item.id);
                      const occupied=s.defenders.some(d=>!d.dead&&d.lane===item.lane&&d.col===item.col);
                      if(spec&&s.dew>=spec.cost&&!occupied){
                        if(place(item,"earned")){queue.splice(i,1);continue;}
                      }
                      i++;
                    }
                    const living=s.enemies.filter(e=>!e.dead&&e.dying<=0).length;
                    maxEnemies=Math.max(maxEnemies,living);
                    maxDefenders=Math.max(maxDefenders,s.defenders.filter(d=>!d.dead).length);
                  }
                  outcomes.push({
                    stage,name:q.STAGES[stage].fa,screen:s.screen,
                    victory:s.screen==="victory",defeat:s.screen==="defeat",timedOut:s.screen==="game",
                    elapsed:Math.round(s.elapsed*100)/100,steps,wave:s.wave+1,waveTime:Math.round(s.waveTime*100)/100,
                    lives:s.lives,leaks:3-s.lives,kills:s.totalKills,bossDefeated:!!s.bossDefeatedThisRun,
                    defendersRemaining:s.defenders.filter(d=>!d.dead).length,maxDefenders,maxEnemies,
                    destroyedDefenders:s.destroyedDefenders||0,dewRemaining:s.dew,
                    dropsCollected:collected,dewCollected:collectedValue,purchases,unbuiltOrders:queue,collectionInterval
                  });
                }
              }finally{Math.random=originalRandom;}
              return {openingBudget:350,initialCost:260,openingRemainder:90,
                dewbellInvestment:"two producers; each 25 Dewlight every 24s after initial 20s delay; drops collected in deliberate manual passes every 15 game seconds (within 18s lifetime)",
                strategy:"one repeatable multi-lane build order across all three authored stages",
                maxSimulationSeconds:720,results:outcomes};
            }""")
            assert len(campaign_strategy["results"])==3 and all(x["elapsed"]>0 and x["steps"]>0 for x in campaign_strategy["results"]), f"Campaign strategy sweep did not execute all three authored stages: {campaign_strategy}"
            assert all(x["screen"]=="victory" and x["victory"] and not x["defeat"] and not x["timedOut"] for x in campaign_strategy["results"]), f"The same ordinary-budget strategy should clear all three authored stages with 15-second Dewlight collection passes: {campaign_strategy}"
            assert all(x["dropsCollected"]>0 and x["dewCollected"]>=50 and x["collectionInterval"]==15 for x in campaign_strategy["results"]), f"Economy strategy did not collect real Dewbell income on its manual collection cadence: {campaign_strategy}"
            assert all(x["purchases"][0]["id"]=="dewbell" and x["purchases"][0]["kind"]=="opening" for x in campaign_strategy["results"]), f"Opening strategy purchase order is inconsistent: {campaign_strategy}"
            assert all(x["destroyedDefenders"]==0 and x["lives"]>=1 for x in campaign_strategy["results"]), f"Strategy cleared while losing all lives or losing defenders unexpectedly: {campaign_strategy}"
            assert campaign_strategy["results"][2]["bossDefeated"] is True, f"Final stage was completed without defeating the actual Ancient Rootmaw boss: {campaign_strategy}"
            results["phase-13-full-campaign-strategy-sweep"] = campaign_strategy

            # Phase 15: single-producer final-stage stress test with an anti-air/armor-focused opening.
            single_producer = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state,originalRandom=Math.random;
              let seed=0x5a17e3;
              Math.random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
              q.stopMusic();s.musicOn=false;s.sfxOn=false;s.muted=true;
              try{
                q.resetStage(2);q.startStage();s.paused=false;s.speed=1;s.tutorial=false;
                const purchases=[];
                const place=(item,kind)=>{
                  const count=s.defenders.length,before=s.dew;
                  q.placeDef(item.id,item.lane,item.col);
                  if(s.defenders.length>count){
                    purchases.push({kind,id:item.id,lane:item.lane,col:item.col,at:Math.round(s.elapsed*100)/100,cost:before-s.dew,remainingDew:s.dew});
                    return true;
                  }
                  return false;
                };
                const opening=[
                  {id:"dewbell",lane:2,col:0},
                  {id:"mosskeeper",lane:0,col:4},
                  {id:"thornlance",lane:2,col:4},
                  {id:"barkshield",lane:4,col:4}
                ];
                for(const item of opening)if(!place(item,"opening"))throw new Error("Single-producer opening failed: "+JSON.stringify({item,dew:s.dew}));
                const queue=[
                  {id:"thornlance",lane:1,col:4},
                  {id:"embercup",lane:4,col:6},
                  {id:"mosskeeper",lane:3,col:4},
                  {id:"bloomweaver",lane:2,col:5},
                  {id:"thornlance",lane:4,col:6},
                  {id:"embercup",lane:1,col:6},
                  {id:"bloomweaver",lane:0,col:5},
                  {id:"thornlance",lane:3,col:6},
                  {id:"mosskeeper",lane:4,col:5},
                  {id:"embercup",lane:3,col:6},
                  {id:"barkshield",lane:0,col:6},
                  {id:"bloomweaver",lane:4,col:7}
                ];
                let remaining=queue.map(x=>({...x})),collected=0,collectedValue=0,maxEnemies=0,steps=0;
                const expiredIds=new Set(),collectionInterval=15;
                let nextCollectionAt=collectionInterval;
                const dt=1/30,maxSeconds=720,maxSteps=Math.ceil(maxSeconds/dt);
                for(;steps<maxSteps&&s.screen==="game";steps++){
                  const priorDrops=s.drops.slice();
                  q.step(dt);
                  for(const drop of priorDrops)if(drop.dead&&drop.life<=0)expiredIds.add(drop.id);
                  if(s.elapsed+1e-8>=nextCollectionAt){
                    for(const drop of s.drops.slice()){
                      if(!drop.dead){q.collectDrop(drop);collected++;collectedValue+=drop.value||25;}
                    }
                    while(nextCollectionAt<=s.elapsed+1e-8)nextCollectionAt+=collectionInterval;
                  }
                  for(let i=0;i<remaining.length;){
                    const item=remaining[i],spec=q.DEFENDERS.find(x=>x.id===item.id);
                    const occupied=s.defenders.some(d=>!d.dead&&d.lane===item.lane&&d.col===item.col);
                    if(spec&&s.dew>=spec.cost&&!occupied&&place(item,"earned")){remaining.splice(i,1);continue;}
                    i++;
                  }
                  maxEnemies=Math.max(maxEnemies,s.enemies.filter(e=>!e.dead&&e.dying<=0).length);
                }
                const producerCount=purchases.filter(p=>p.id==="dewbell").length;
                return {
                  stage:2,name:q.STAGES[2].fa,screen:s.screen,victory:s.screen==="victory",defeat:s.screen==="defeat",timedOut:s.screen==="game",
                  elapsed:Math.round(s.elapsed*100)/100,steps,wave:s.wave+1,waveTime:Math.round(s.waveTime*100)/100,
                  lives:s.lives,leaks:3-s.lives,kills:s.totalKills,bossDefeated:!!s.bossDefeatedThisRun,
                  defendersRemaining:s.defenders.filter(d=>!d.dead).length,destroyedDefenders:s.destroyedDefenders||0,
                  maxEnemies,dewRemaining:s.dew,dropsCollected:collected,dewCollected:collectedValue,expiredDrops:expiredIds.size,
                  collectionInterval,purchases,producerCount,unbuiltOrders:remaining,
                  openingCost:opening.reduce((sum,x)=>sum+q.DEFENDERS.find(d=>d.id===x.id).cost,0)
                };
              }finally{Math.random=originalRandom;}
            }""")
            assert single_producer["producerCount"]==1 and single_producer["openingCost"]==335, f"Single-producer scenario did not preserve the intended 335-Dewlight opening: {single_producer}"
            assert single_producer["steps"]>0 and single_producer["elapsed"]>0 and single_producer["dropsCollected"]>0, f"Single-producer economy scenario failed to simulate or collect any income: {single_producer}"
            assert single_producer["expiredDrops"]==0, f"A 15-second collection cadence should collect every 18-second Dewlight drop before expiry: {single_producer}"
            assert single_producer["screen"] in ("victory","defeat","game"), f"Single-producer stress test ended in an invalid state: {single_producer}"
            results["phase-15-single-producer-final-stage-stress"] = single_producer

            # Phase 16: alternate single-producer opener with per-event leak/death diagnostics.
            one_producer_matrix = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state,originalRandom=Math.random;
              let seed=0x16b00b5;
              Math.random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
              q.stopMusic();s.musicOn=false;s.sfxOn=false;s.muted=true;
              try{
                q.resetStage(2);s.qaLeakEvents=[];q.startStage();s.paused=false;s.speed=1;s.tutorial=false;
                const purchases=[],leaks=[],defenderDeaths=[],seenDead=new Set(),expiredIds=new Set();
                const place=(item,kind)=>{
                  const count=s.defenders.length,before=s.dew;
                  q.placeDef(item.id,item.lane,item.col);
                  if(s.defenders.length>count){
                    purchases.push({kind,id:item.id,lane:item.lane,col:item.col,at:Math.round(s.elapsed*100)/100,cost:before-s.dew,remainingDew:s.dew});
                    return true;
                  }
                  return false;
                };
                const opening=[
                  {id:"dewbell",lane:2,col:0},
                  {id:"mosskeeper",lane:0,col:4},
                  {id:"thornlance",lane:2,col:4},
                  {id:"thornlance",lane:4,col:4}
                ];
                for(const item of opening)if(!place(item,"opening"))throw new Error("Alternate single-producer opening failed: "+JSON.stringify({item,dew:s.dew}));
                const queue=[
                  {id:"barkshield",lane:2,col:6},
                  {id:"thornlance",lane:0,col:4},
                  {id:"mosskeeper",lane:4,col:5},
                  {id:"embercup",lane:2,col:5},
                  {id:"bloomweaver",lane:2,col:7},
                  {id:"barkshield",lane:0,col:6},
                  {id:"embercup",lane:4,col:6},
                  {id:"thornlance",lane:3,col:6},
                  {id:"mosskeeper",lane:1,col:5}
                ];
                let remaining=queue.map(x=>({...x})),collected=0,collectedValue=0,maxEnemies=0,steps=0;
                let nextCollectionAt=15;
                const collectionInterval=15,dt=1/30,maxSeconds=720,maxSteps=Math.ceil(maxSeconds/dt);
                for(;steps<maxSteps&&s.screen==="game";steps++){
                  const priorDrops=s.drops.slice();
                  const priorLives=s.lives;
                  const priorEnemies=s.enemies.filter(e=>!e.dead&&e.dying<=0).map(e=>({id:e.id,type:e.type,lane:e.lane,x:e.x,hp:e.hp}));
                  q.step(dt);
                  for(const drop of priorDrops)if(drop.dead&&drop.life<=0)expiredIds.add(drop.id);
                  for(const d of s.defenders){
                    if(d.dead&&!seenDead.has(d.id)){
                      seenDead.add(d.id);
                      defenderDeaths.push({id:d.id,type:d.type,lane:d.lane,col:d.col,hp:d.hp,at:Math.round(s.elapsed*100)/100});
                    }
                  }
                  if(s.lives<priorLives){
                    for(let n=0;n<priorLives-s.lives;n++){
                      const likely=priorEnemies.slice().sort((a,b)=>a.x-b.x).slice(0,3);
                      leaks.push({at:Math.round(s.elapsed*100)/100,lives:s.lives,likelyFrontEnemies:likely});
                    }
                  }
                  if(s.elapsed+1e-8>=nextCollectionAt){
                    for(const drop of s.drops.slice()){
                      if(!drop.dead){q.collectDrop(drop);collected++;collectedValue+=drop.value||25;}
                    }
                    while(nextCollectionAt<=s.elapsed+1e-8)nextCollectionAt+=collectionInterval;
                  }
                  for(let i=0;i<remaining.length;){
                    const item=remaining[i],spec=q.DEFENDERS.find(x=>x.id===item.id);
                    const occupied=s.defenders.some(d=>!d.dead&&d.lane===item.lane&&d.col===item.col);
                    if(spec&&s.dew>=spec.cost&&!occupied&&place(item,"earned")){remaining.splice(i,1);continue;}
                    i++;
                  }
                  maxEnemies=Math.max(maxEnemies,s.enemies.filter(e=>!e.dead&&e.dying<=0).length);
                }
                return {
                  scenario:"one producer, three damage/support lanes, no balance modifiers",
                  screen:s.screen,victory:s.screen==="victory",defeat:s.screen==="defeat",timedOut:s.screen==="game",
                  elapsed:Math.round(s.elapsed*100)/100,steps,wave:s.wave+1,waveTime:Math.round(s.waveTime*100)/100,
                  lives:s.lives,leaks:3-s.lives,kills:s.totalKills,bossDefeated:!!s.bossDefeatedThisRun,
                  defendersRemaining:s.defenders.filter(d=>!d.dead).length,destroyedDefenders:s.destroyedDefenders||0,
                  defenderDeaths,leaksTimeline:leaks,exactLeakEvents:(s.qaLeakEvents||[]),maxEnemies,dewRemaining:s.dew,
                  dropsCollected:collected,dewCollected:collectedValue,expiredDrops:expiredIds.size,
                  collectionInterval,purchases,producerCount:purchases.filter(p=>p.id==="dewbell").length,
                  unbuiltOrders:remaining,
                  authoredStage3Waves:q.STAGES[2].waves.map((wave,index)=>({wave:index+1,events:wave.map(e=>({at:e[0],type:e[1],lane:e[2]}))}))
                };
              }finally{Math.random=originalRandom;}
            }""")
            assert one_producer_matrix["producerCount"]==1 and one_producer_matrix["elapsed"]>0 and one_producer_matrix["steps"]>0, f"Alternate single-producer strategy did not run as authored: {one_producer_matrix}"
            assert one_producer_matrix["expiredDrops"]==0 and one_producer_matrix["dropsCollected"]>0, f"15-second alternate-strategy collection window unexpectedly lost Dewlight: {one_producer_matrix}"
            assert len(one_producer_matrix["exactLeakEvents"])==one_producer_matrix["leaks"] and all(e["type"] and 0<=e["lane"]<5 and e["wave"]>=1 for e in one_producer_matrix["exactLeakEvents"]), f"Exact enemy leak instrumentation did not match every lost core life: {one_producer_matrix}"
            results["phase-16-one-producer-alternate-opening-diagnostics"] = one_producer_matrix

            # Phase 18: compare single-Dewbell openers against the actual expanded runtime schedule.
            one_producer_openers = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state,originalRandom=Math.random;
              const definitions=[
                {id:"cover-walker-lanes-1-3",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:1,col:4},{id:"thornlance",lane:3,col:4}],
                  queue:[{id:"barkshield",lane:2,col:6},{id:"mosskeeper",lane:4,col:5},{id:"thornlance",lane:2,col:5},{id:"embercup",lane:1,col:6},{id:"bloomweaver",lane:2,col:7},{id:"barkshield",lane:0,col:6}]},
                {id:"cover-core-and-center",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:2,col:4},{id:"thornlance",lane:3,col:4}],
                  queue:[{id:"barkshield",lane:2,col:6},{id:"mosskeeper",lane:4,col:5},{id:"thornlance",lane:1,col:4},{id:"embercup",lane:2,col:5},{id:"bloomweaver",lane:2,col:7},{id:"barkshield",lane:0,col:6}]},
                {id:"cover-raider-4-and-walker-1",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:4,col:4},{id:"thornlance",lane:1,col:4},{id:"thornlance",lane:2,col:4}],
                  queue:[{id:"barkshield",lane:2,col:6},{id:"mosskeeper",lane:0,col:5},{id:"thornlance",lane:3,col:4},{id:"embercup",lane:4,col:6},{id:"bloomweaver",lane:2,col:7},{id:"barkshield",lane:4,col:6}]},
                {id:"cover-moss-and-two-end-lanes",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:2,col:4},{id:"thornlance",lane:4,col:4}],
                  queue:[{id:"barkshield",lane:2,col:6},{id:"mosskeeper",lane:3,col:5},{id:"thornlance",lane:1,col:4},{id:"embercup",lane:4,col:6},{id:"bloomweaver",lane:2,col:7},{id:"barkshield",lane:0,col:6}]}
              ];
              const waves=q.STAGES[2].waves.map((wave,index)=>({wave:index+1,events:wave.map(e=>({at:e[0],type:e[1],lane:e[2]}))}));
              const outcomes=[];
              q.stopMusic();s.musicOn=false;s.sfxOn=false;s.muted=true;
              try{
                for(let variant=0;variant<definitions.length;variant++){
                  const plan=definitions[variant];
                  let seed=(0x18b00b5+variant*0x9e3779b9)>>>0;
                  Math.random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
                  q.resetStage(2);s.qaLeakEvents=[];q.startStage();s.paused=false;s.speed=1;s.tutorial=false;
                  const purchases=[],openingCost=plan.opening.reduce((sum,item)=>sum+q.DEFENDERS.find(d=>d.id===item.id).cost,0);
                  const place=(item,kind)=>{
                    const count=s.defenders.length,before=s.dew;
                    q.placeDef(item.id,item.lane,item.col);
                    if(s.defenders.length>count){purchases.push({kind,id:item.id,lane:item.lane,col:item.col,at:Math.round(s.elapsed*100)/100,cost:before-s.dew,remainingDew:s.dew});return true;}
                    return false;
                  };
                  for(const item of plan.opening)if(!place(item,"opening"))throw new Error("Phase18 "+plan.id+" opening purchase failed: "+JSON.stringify({item,dew:s.dew,purchases}));
                  let queue=plan.queue.map(x=>({...x})),collected=0,collectedValue=0,maxEnemies=0,steps=0,nextCollectionAt=15;
                  const collectionInterval=15,dt=1/30,maxSeconds=720,maxSteps=Math.ceil(maxSeconds/dt),expiredIds=new Set(),deathIds=new Set();
                  for(;steps<maxSteps&&s.screen==="game";steps++){
                    const priorDrops=s.drops.slice();q.step(dt);
                    for(const drop of priorDrops)if(drop.dead&&drop.life<=0)expiredIds.add(drop.id);
                    if(s.elapsed+1e-8>=nextCollectionAt){
                      for(const drop of s.drops.slice())if(!drop.dead){q.collectDrop(drop);collected++;collectedValue+=drop.value||25;}
                      while(nextCollectionAt<=s.elapsed+1e-8)nextCollectionAt+=collectionInterval;
                    }
                    for(const defender of s.defenders)if(defender.dead&&!deathIds.has(defender.id))deathIds.add(defender.id);
                    for(let i=0;i<queue.length;){
                      const item=queue[i],spec=q.DEFENDERS.find(x=>x.id===item.id),occupied=s.defenders.some(d=>!d.dead&&d.lane===item.lane&&d.col===item.col);
                      if(spec&&s.dew>=spec.cost&&!occupied&&place(item,"earned")){queue.splice(i,1);continue;}
                      i++;
                    }
                    maxEnemies=Math.max(maxEnemies,s.enemies.filter(e=>!e.dead&&e.dying<=0).length);
                  }
                  outcomes.push({
                    strategy:plan.id,openingCost,openingRemaining:350-openingCost,
                    screen:s.screen,victory:s.screen==="victory",defeat:s.screen==="defeat",timedOut:s.screen==="game",
                    elapsed:Math.round(s.elapsed*100)/100,steps,wave:s.wave+1,waveTime:Math.round(s.waveTime*100)/100,
                    lives:s.lives,leaks:3-s.lives,kills:s.totalKills,bossDefeated:!!s.bossDefeatedThisRun,
                    defendersRemaining:s.defenders.filter(d=>!d.dead).length,destroyedDefenders:s.destroyedDefenders||0,
                    defenderDeaths:deathIds.size,maxEnemies,dewRemaining:s.dew,dropsCollected:collected,dewCollected:collectedValue,expiredDrops:expiredIds.size,
                    exactLeakEvents:s.qaLeakEvents||[],purchases,producerCount:purchases.filter(p=>p.id==="dewbell").length,
                    unbuiltOrders:queue,collectionInterval
                  });
                }
              }finally{Math.random=originalRandom;}
              return {runtimeWaves:waves,collectionInterval:15,variants:outcomes};
            }""")
            assert len(one_producer_openers["runtimeWaves"])==4 and all(all(0<=event["lane"]<5 and event["at"]>=0 for event in wave["events"]) for wave in one_producer_openers["runtimeWaves"]), f"Runtime Stage 3 wave schedule was not exported as a valid five-lane schedule: {one_producer_openers}"
            assert len(one_producer_openers["variants"])==4 and all(v["producerCount"]==1 and v["openingCost"]==330 and v["expiredDrops"]==0 and len(v["exactLeakEvents"])==v["leaks"] for v in one_producer_openers["variants"]), f"Phase18 single-producer matrix did not preserve the economy/instrumentation invariants: {one_producer_openers}"
            results["phase-18-one-producer-opening-matrix"] = one_producer_openers

            # Phase 19: build-order optimization after the first real Dewbell payback window.
            one_producer_build_order = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state,originalRandom=Math.random;
              const definitions=[
                {id:"buy-lane3-first-then-air-lane1",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:1,col:4},{id:"thornlance",lane:2,col:4}],
                  queue:[{id:"thornlance",lane:3,col:4},{id:"mosskeeper",lane:1,col:5},{id:"thornlance",lane:4,col:6},{id:"barkshield",lane:2,col:6},{id:"embercup",lane:1,col:6},{id:"bloomweaver",lane:2,col:7}]},
                {id:"buy-lane1-first-then-lane3",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:1,col:4},{id:"thornlance",lane:2,col:4}],
                  queue:[{id:"thornlance",lane:3,col:4},{id:"mosskeeper",lane:4,col:5},{id:"thornlance",lane:4,col:6},{id:"barkshield",lane:2,col:6},{id:"embercup",lane:1,col:6}]},
                {id:"buy-air-lane1-first-after-core-defense",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:2,col:4},{id:"thornlance",lane:4,col:4}],
                  queue:[{id:"thornlance",lane:1,col:4},{id:"mosskeeper",lane:1,col:5},{id:"thornlance",lane:3,col:6},{id:"barkshield",lane:2,col:6},{id:"embercup",lane:4,col:6}]},
                {id:"buy-air-lane1-after-lane3",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:2,col:4},{id:"thornlance",lane:3,col:4}],
                  queue:[{id:"thornlance",lane:1,col:4},{id:"mosskeeper",lane:1,col:5},{id:"thornlance",lane:4,col:6},{id:"barkshield",lane:2,col:6},{id:"embercup",lane:3,col:6}]}
              ];
              const outcomes=[];
              q.stopMusic();s.musicOn=false;s.sfxOn=false;s.muted=true;
              try{
                for(let variant=0;variant<definitions.length;variant++){
                  const plan=definitions[variant];
                  let seed=(0x19b00b5+variant*0x9e3779b9)>>>0;
                  Math.random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
                  q.resetStage(2);s.qaLeakEvents=[];q.startStage();s.paused=false;s.speed=1;s.tutorial=false;
                  const purchases=[],openingCost=plan.opening.reduce((sum,item)=>sum+q.DEFENDERS.find(d=>d.id===item.id).cost,0);
                  const place=(item,kind)=>{
                    const count=s.defenders.length,before=s.dew;
                    q.placeDef(item.id,item.lane,item.col);
                    if(s.defenders.length>count){purchases.push({kind,id:item.id,lane:item.lane,col:item.col,at:Math.round(s.elapsed*100)/100,cost:before-s.dew,remainingDew:s.dew});return true;}
                    return false;
                  };
                  for(const item of plan.opening)if(!place(item,"opening"))throw new Error("Phase19 "+plan.id+" opening purchase failed: "+JSON.stringify({item,dew:s.dew,purchases}));
                  let queue=plan.queue.map(x=>({...x})),collected=0,collectedValue=0,maxEnemies=0,steps=0,nextCollectionAt=15;
                  const collectionInterval=15,dt=1/30,maxSeconds=720,maxSteps=Math.ceil(maxSeconds/dt),expiredIds=new Set(),deathIds=new Set();
                  for(;steps<maxSteps&&s.screen==="game";steps++){
                    const priorDrops=s.drops.slice();q.step(dt);
                    for(const drop of priorDrops)if(drop.dead&&drop.life<=0)expiredIds.add(drop.id);
                    if(s.elapsed+1e-8>=nextCollectionAt){
                      for(const drop of s.drops.slice())if(!drop.dead){q.collectDrop(drop);collected++;collectedValue+=drop.value||25;}
                      while(nextCollectionAt<=s.elapsed+1e-8)nextCollectionAt+=collectionInterval;
                    }
                    for(const defender of s.defenders)if(defender.dead&&!deathIds.has(defender.id))deathIds.add(defender.id);
                    for(let i=0;i<queue.length;){
                      const item=queue[i],spec=q.DEFENDERS.find(x=>x.id===item.id),occupied=s.defenders.some(d=>!d.dead&&d.lane===item.lane&&d.col===item.col);
                      if(spec&&s.dew>=spec.cost&&!occupied&&place(item,"earned")){queue.splice(i,1);continue;}
                      i++;
                    }
                    maxEnemies=Math.max(maxEnemies,s.enemies.filter(e=>!e.dead&&e.dying<=0).length);
                  }
                  outcomes.push({
                    strategy:plan.id,openingCost,openingRemaining:350-openingCost,
                    screen:s.screen,victory:s.screen==="victory",defeat:s.screen==="defeat",timedOut:s.screen==="game",
                    elapsed:Math.round(s.elapsed*100)/100,steps,wave:s.wave+1,waveTime:Math.round(s.waveTime*100)/100,
                    lives:s.lives,leaks:3-s.lives,kills:s.totalKills,bossDefeated:!!s.bossDefeatedThisRun,
                    defendersRemaining:s.defenders.filter(d=>!d.dead).length,destroyedDefenders:s.destroyedDefenders||0,
                    defenderDeaths:deathIds.size,maxEnemies,dewRemaining:s.dew,dropsCollected:collected,dewCollected:collectedValue,expiredDrops:expiredIds.size,
                    exactLeakEvents:s.qaLeakEvents||[],purchases,producerCount:purchases.filter(p=>p.id==="dewbell").length,
                    unbuiltOrders:queue,collectionInterval
                  });
                }
              }finally{Math.random=originalRandom;}
              return {collectionInterval:15,variants:outcomes};
            }""")
            assert len(one_producer_build_order["variants"])==4 and all(v["producerCount"]==1 and v["openingCost"]==330 and v["expiredDrops"]==0 and len(v["exactLeakEvents"])==v["leaks"] for v in one_producer_build_order["variants"]), f"Phase19 build-order variants did not preserve the one-producer, 330-Dewlight and exact-leak invariants: {one_producer_build_order}"
            results["phase-19-one-producer-build-order-matrix"] = one_producer_build_order

            # Phase 20: repeat the proven single-producer winning build across multiple seeds and pickup cadences.
            one_producer_robustness = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state,originalRandom=Math.random;
              const seeds=[0x20b00b5,0x71a5eed,0x4c0ffee];
              const intervals=[15,17];
              const opening=[
                {id:"dewbell",lane:2,col:0},
                {id:"mosskeeper",lane:0,col:4},
                {id:"thornlance",lane:1,col:4},
                {id:"thornlance",lane:2,col:4}
              ];
              const queue=[
                {id:"thornlance",lane:3,col:4},
                {id:"mosskeeper",lane:4,col:5},
                {id:"thornlance",lane:4,col:6},
                {id:"barkshield",lane:2,col:6},
                {id:"embercup",lane:1,col:6},
                {id:"bloomweaver",lane:2,col:7}
              ];
              const outcomes=[];
              q.stopMusic();s.musicOn=false;s.sfxOn=false;s.muted=true;
              try{
                for(let seedIndex=0;seedIndex<seeds.length;seedIndex++){
                  for(const interval of intervals){
                    let seed=seeds[seedIndex]>>>0;
                    Math.random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
                    q.resetStage(2);s.qaLeakEvents=[];q.startStage();s.paused=false;s.speed=1;s.tutorial=false;
                    const purchases=[],openingCost=opening.reduce((sum,item)=>sum+q.DEFENDERS.find(d=>d.id===item.id).cost,0);
                    const place=(item,kind)=>{
                      const count=s.defenders.length,before=s.dew;
                      q.placeDef(item.id,item.lane,item.col);
                      if(s.defenders.length>count){purchases.push({kind,id:item.id,lane:item.lane,col:item.col,at:Math.round(s.elapsed*100)/100,cost:before-s.dew,remainingDew:s.dew});return true;}
                      return false;
                    };
                    for(const item of opening)if(!place(item,"opening"))throw new Error("Phase20 proven opening purchase failed: "+JSON.stringify({item,dew:s.dew,purchases}));
                    let remaining=queue.map(x=>({...x})),collected=0,collectedValue=0,maxEnemies=0,steps=0,nextCollectionAt=interval;
                    const dt=1/30,maxSeconds=720,maxSteps=Math.ceil(maxSeconds/dt),expiredIds=new Set(),deathIds=new Set();
                    for(;steps<maxSteps&&s.screen==="game";steps++){
                      const priorDrops=s.drops.slice();q.step(dt);
                      for(const drop of priorDrops)if(drop.dead&&drop.life<=0)expiredIds.add(drop.id);
                      if(s.elapsed+1e-8>=nextCollectionAt){
                        for(const drop of s.drops.slice())if(!drop.dead){q.collectDrop(drop);collected++;collectedValue+=drop.value||25;}
                        while(nextCollectionAt<=s.elapsed+1e-8)nextCollectionAt+=interval;
                      }
                      for(const defender of s.defenders)if(defender.dead&&!deathIds.has(defender.id))deathIds.add(defender.id);
                      for(let i=0;i<remaining.length;){
                        const item=remaining[i],spec=q.DEFENDERS.find(x=>x.id===item.id),occupied=s.defenders.some(d=>!d.dead&&d.lane===item.lane&&d.col===item.col);
                        if(spec&&s.dew>=spec.cost&&!occupied&&place(item,"earned")){remaining.splice(i,1);continue;}
                        i++;
                      }
                      maxEnemies=Math.max(maxEnemies,s.enemies.filter(e=>!e.dead&&e.dying<=0).length);
                    }
                    outcomes.push({
                      seed:seeds[seedIndex],collectionInterval:interval,openingCost,openingRemaining:350-openingCost,
                      screen:s.screen,victory:s.screen==="victory",defeat:s.screen==="defeat",timedOut:s.screen==="game",
                      elapsed:Math.round(s.elapsed*100)/100,wave:s.wave+1,waveTime:Math.round(s.waveTime*100)/100,
                      lives:s.lives,leaks:3-s.lives,kills:s.totalKills,bossDefeated:!!s.bossDefeatedThisRun,
                      defendersRemaining:s.defenders.filter(d=>!d.dead).length,destroyedDefenders:s.destroyedDefenders||0,defenderDeaths:deathIds.size,
                      maxEnemies,dewRemaining:s.dew,dropsCollected:collected,dewCollected:collectedValue,expiredDrops:expiredIds.size,
                      exactLeakEvents:s.qaLeakEvents||[],purchases,producerCount:purchases.filter(p=>p.id==="dewbell").length,
                      unbuiltOrders:remaining
                    });
                  }
                }
              }finally{Math.random=originalRandom;}
              return {strategy:"Phase19 winning one-Dewbell build order",seeds,intervals,opening,queue,results:outcomes};
            }""")
            assert len(one_producer_robustness["results"])==6 and all(v["producerCount"]==1 and v["openingCost"]==330 and v["dropsCollected"]>0 for v in one_producer_robustness["results"]), f"Phase20 robustness matrix did not retain the single-producer 330-Dewlight economy: {one_producer_robustness}"
            assert all(v["expiredDrops"]==0 and len(v["exactLeakEvents"])==v["leaks"] for v in one_producer_robustness["results"]), f"Phase20 collection cadence or exact leak instrumentation failed: {one_producer_robustness}"
            assert all(v["victory"] and v["bossDefeated"] and v["lives"]>=1 and v["destroyedDefenders"]==0 for v in one_producer_robustness["results"]), f"The proven one-producer build was not robust across deterministic seeds and 15/17-second collection cadences: {one_producer_robustness}"
            results["phase-20-one-producer-winning-build-robustness"] = one_producer_robustness

            # Phase 21: push manual Dewlight pickup to within 0.02s of the authored 18-second lifetime.
            near_expiry_collection = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state,originalRandom=Math.random;
              const seeds=[0x21b00b5,0x71a5eed,0x4c0ffee],interval=17.98;
              const opening=[
                {id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},
                {id:"thornlance",lane:1,col:4},{id:"thornlance",lane:2,col:4}
              ];
              const queue=[
                {id:"thornlance",lane:3,col:4},{id:"mosskeeper",lane:4,col:5},
                {id:"thornlance",lane:4,col:6},{id:"barkshield",lane:2,col:6},
                {id:"embercup",lane:1,col:6},{id:"bloomweaver",lane:2,col:7}
              ];
              const outcomes=[];
              q.stopMusic();s.musicOn=false;s.sfxOn=false;s.muted=true;
              try{
                for(const initialSeed of seeds){
                  let seed=initialSeed>>>0;
                  Math.random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
                  q.resetStage(2);s.qaLeakEvents=[];q.startStage();s.paused=false;s.speed=1;s.tutorial=false;
                  const purchases=[],openingCost=opening.reduce((sum,item)=>sum+q.DEFENDERS.find(d=>d.id===item.id).cost,0);
                  const place=(item,kind)=>{
                    const count=s.defenders.length,before=s.dew;
                    q.placeDef(item.id,item.lane,item.col);
                    if(s.defenders.length>count){purchases.push({kind,id:item.id,lane:item.lane,col:item.col,at:Math.round(s.elapsed*100)/100,cost:before-s.dew,remainingDew:s.dew});return true;}
                    return false;
                  };
                  for(const item of opening)if(!place(item,"opening"))throw new Error("Phase21 winning opening failed: "+JSON.stringify({item,dew:s.dew}));
                  let remaining=queue.map(x=>({...x})),collected=0,collectedValue=0,steps=0,nextCollectionAt=interval;
                  const dt=1/30,maxSteps=Math.ceil(720/dt),expired=[],dropAges=[];
                  let maxObservedDropAge=0;
                  for(;steps<maxSteps&&s.screen==="game";steps++){
                    const priorDrops=s.drops.slice();q.step(dt);
                    for(const drop of priorDrops){
                      if(drop.dead&&drop.life<=0)expired.push(drop.id);
                      if(drop.dead&&drop.value){const age=18-drop.life;maxObservedDropAge=Math.max(maxObservedDropAge,age);}
                    }
                    if(s.elapsed+1e-8>=nextCollectionAt){
                      for(const drop of s.drops.slice()){
                        if(!drop.dead){const age=18-drop.life;dropAges.push({age:Math.round(age*1000)/1000,life:Math.round(drop.life*1000)/1000,at:Math.round(s.elapsed*1000)/1000});q.collectDrop(drop);collected++;collectedValue+=drop.value||25;}
                      }
                      while(nextCollectionAt<=s.elapsed+1e-8)nextCollectionAt+=interval;
                    }
                    for(let i=0;i<remaining.length;){
                      const item=remaining[i],spec=q.DEFENDERS.find(x=>x.id===item.id),occupied=s.defenders.some(d=>!d.dead&&d.lane===item.lane&&d.col===item.col);
                      if(spec&&s.dew>=spec.cost&&!occupied&&place(item,"earned")){remaining.splice(i,1);continue;}
                      i++;
                    }
                  }
                  outcomes.push({
                    seed:initialSeed,collectionInterval:interval,openingCost,screen:s.screen,victory:s.screen==="victory",
                    elapsed:Math.round(s.elapsed*100)/100,lives:s.lives,kills:s.totalKills,bossDefeated:!!s.bossDefeatedThisRun,
                    destroyedDefenders:s.destroyedDefenders||0,dewRemaining:s.dew,dewCollected:collectedValue,dropsCollected:collected,
                    expiredDrops:expired.length,expiredIds:expired,maxObservedDropAge:Math.round(maxObservedDropAge*1000)/1000,
                    collectedDropAges:dropAges,exactLeakEvents:s.qaLeakEvents||[],purchases
                  });
                }
              }finally{Math.random=originalRandom;}
              return {dropLifetimeSeconds:18,collectionIntervalSeconds:interval,slackSeconds:18-interval,seeds,results:outcomes};
            }""")
            assert near_expiry_collection["slackSeconds"]>0 and near_expiry_collection["slackSeconds"]<0.021, f"Phase21 collection cadence was not within 0.02 seconds of the drop lifetime: {near_expiry_collection}"
            assert len(near_expiry_collection["results"])==3 and all(v["openingCost"]==330 and v["victory"] and v["bossDefeated"] and v["lives"]>=1 and v["destroyedDefenders"]==0 and v["expiredDrops"]==0 for v in near_expiry_collection["results"]), f"Winning one-producer build failed under near-expiry collection timing: {near_expiry_collection}"
            assert all(v["collectedDropAges"] and max(x["age"] for x in v["collectedDropAges"])<18 for v in near_expiry_collection["results"]), f"One or more Dewlight drops reached expiry before manual collection: {near_expiry_collection}"
            results["phase-21-near-expiry-manual-collection"] = near_expiry_collection

            # Phase 22: optimize the single-producer defense plan to reduce the known lane-4 armored leak.
            one_producer_defense_matrix = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state,originalRandom=Math.random;
              const definitions=[
                {id:"shield-lane4-before-wave2",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:1,col:4},{id:"thornlance",lane:2,col:4}],
                  queue:[{id:"barkshield",lane:4,col:7},{id:"thornlance",lane:3,col:4},{id:"mosskeeper",lane:4,col:5},{id:"thornlance",lane:4,col:6},{id:"barkshield",lane:2,col:6}]},
                {id:"thorn-lane4-before-lane3",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:1,col:4},{id:"thornlance",lane:2,col:4}],
                  queue:[{id:"thornlance",lane:4,col:6},{id:"thornlance",lane:3,col:4},{id:"mosskeeper",lane:4,col:5},{id:"barkshield",lane:2,col:6}]},
                {id:"moss-lane4-asap",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:1,col:4},{id:"thornlance",lane:2,col:4}],
                  queue:[{id:"mosskeeper",lane:4,col:5},{id:"thornlance",lane:3,col:4},{id:"thornlance",lane:4,col:6},{id:"barkshield",lane:2,col:6}]},
                {id:"open-lane3-buy-lane2",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:1,col:4},{id:"thornlance",lane:3,col:4}],
                  queue:[{id:"thornlance",lane:2,col:4},{id:"mosskeeper",lane:4,col:5},{id:"thornlance",lane:4,col:6},{id:"barkshield",lane:2,col:6}]},
                {id:"open-lanes2-3-buy-lane1",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:2,col:4},{id:"thornlance",lane:3,col:4}],
                  queue:[{id:"thornlance",lane:1,col:4},{id:"mosskeeper",lane:4,col:5},{id:"thornlance",lane:4,col:6},{id:"barkshield",lane:2,col:6}]}
              ];
              const outcomes=[];
              q.stopMusic();s.musicOn=false;s.sfxOn=false;s.muted=true;
              try{
                for(let variant=0;variant<definitions.length;variant++){
                  const plan=definitions[variant];
                  let seed=(0x22b00b5+variant*0x9e3779b9)>>>0;
                  Math.random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
                  q.resetStage(2);s.qaLeakEvents=[];q.startStage();s.paused=false;s.speed=1;s.tutorial=false;
                  const purchases=[],openingCost=plan.opening.reduce((sum,item)=>sum+q.DEFENDERS.find(d=>d.id===item.id).cost,0);
                  const place=(item,kind)=>{
                    const count=s.defenders.length,before=s.dew;
                    q.placeDef(item.id,item.lane,item.col);
                    if(s.defenders.length>count){purchases.push({kind,id:item.id,lane:item.lane,col:item.col,at:Math.round(s.elapsed*100)/100,cost:before-s.dew,remainingDew:s.dew});return true;}
                    return false;
                  };
                  for(const item of plan.opening)if(!place(item,"opening"))throw new Error("Phase22 "+plan.id+" opening purchase failed: "+JSON.stringify({item,dew:s.dew,purchases}));
                  let remaining=plan.queue.map(x=>({...x})),collected=0,collectedValue=0,maxEnemies=0,steps=0,nextCollectionAt=15;
                  const collectionInterval=15,dt=1/30,maxSteps=Math.ceil(720/dt),expiredIds=new Set(),deathIds=new Set();
                  for(;steps<maxSteps&&s.screen==="game";steps++){
                    const priorDrops=s.drops.slice();q.step(dt);
                    for(const drop of priorDrops)if(drop.dead&&drop.life<=0)expiredIds.add(drop.id);
                    if(s.elapsed+1e-8>=nextCollectionAt){
                      for(const drop of s.drops.slice())if(!drop.dead){q.collectDrop(drop);collected++;collectedValue+=drop.value||25;}
                      while(nextCollectionAt<=s.elapsed+1e-8)nextCollectionAt+=collectionInterval;
                    }
                    for(const defender of s.defenders)if(defender.dead&&!deathIds.has(defender.id))deathIds.add(defender.id);
                    for(let i=0;i<remaining.length;){
                      const item=remaining[i],spec=q.DEFENDERS.find(x=>x.id===item.id),occupied=s.defenders.some(d=>!d.dead&&d.lane===item.lane&&d.col===item.col);
                      if(spec&&s.dew>=spec.cost&&!occupied&&place(item,"earned")){remaining.splice(i,1);continue;}
                      i++;
                    }
                    maxEnemies=Math.max(maxEnemies,s.enemies.filter(e=>!e.dead&&e.dying<=0).length);
                  }
                  outcomes.push({
                    strategy:plan.id,openingCost,openingRemaining:350-openingCost,
                    screen:s.screen,victory:s.screen==="victory",defeat:s.screen==="defeat",timedOut:s.screen==="game",
                    elapsed:Math.round(s.elapsed*100)/100,wave:s.wave+1,waveTime:Math.round(s.waveTime*100)/100,
                    lives:s.lives,leaks:3-s.lives,kills:s.totalKills,bossDefeated:!!s.bossDefeatedThisRun,
                    defendersRemaining:s.defenders.filter(d=>!d.dead).length,destroyedDefenders:s.destroyedDefenders||0,defenderDeaths:deathIds.size,
                    maxEnemies,dewRemaining:s.dew,dropsCollected:collected,dewCollected:collectedValue,expiredDrops:expiredIds.size,
                    exactLeakEvents:s.qaLeakEvents||[],purchases,producerCount:purchases.filter(p=>p.id==="dewbell").length,
                    unbuiltOrders:remaining
                  });
                }
              }finally{Math.random=originalRandom;}
              return {collectionInterval:15,variants:outcomes};
            }""")
            assert len(one_producer_defense_matrix["variants"])==5 and all(v["producerCount"]==1 and v["openingCost"]==330 and v["expiredDrops"]==0 and len(v["exactLeakEvents"])==v["leaks"] for v in one_producer_defense_matrix["variants"]), f"Phase22 defense variants violated the single-producer or leak instrumentation invariants: {one_producer_defense_matrix}"
            results["phase-22-one-producer-defense-matrix"] = one_producer_defense_matrix

            # Phase 23: compare forward column placements while keeping the proven single-producer opening/order.
            forward_placement_matrix = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state,originalRandom=Math.random;
              const opening=[
                {id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},
                {id:"thornlance",lane:1,col:4},{id:"thornlance",lane:2,col:4}
              ];
              const variants=[
                {id:"baseline-middle-columns",queue:[
                  {id:"thornlance",lane:3,col:4},{id:"mosskeeper",lane:4,col:5},
                  {id:"thornlance",lane:4,col:6},{id:"barkshield",lane:2,col:6}]},
                {id:"forward-lane4",queue:[
                  {id:"thornlance",lane:3,col:4},{id:"mosskeeper",lane:4,col:7},
                  {id:"thornlance",lane:4,col:8},{id:"barkshield",lane:2,col:7}]},
                {id:"forward-lane3-and-lane4",queue:[
                  {id:"thornlance",lane:3,col:8},{id:"mosskeeper",lane:4,col:7},
                  {id:"thornlance",lane:4,col:8},{id:"barkshield",lane:2,col:8}]},
                {id:"forward-thorn-before-moss",queue:[
                  {id:"thornlance",lane:4,col:8},{id:"thornlance",lane:3,col:8},
                  {id:"mosskeeper",lane:4,col:7},{id:"barkshield",lane:2,col:8}]},
                {id:"forward-moss-and-rear-thorn",queue:[
                  {id:"thornlance",lane:3,col:7},{id:"mosskeeper",lane:4,col:8},
                  {id:"thornlance",lane:4,col:7},{id:"barkshield",lane:2,col:7}]}
              ];
              const outcomes=[];
              q.stopMusic();s.musicOn=false;s.sfxOn=false;s.muted=true;
              try{
                for(let variant=0;variant<variants.length;variant++){
                  const plan=variants[variant];
                  let seed=(0x23b00b5+variant*0x9e3779b9)>>>0;
                  Math.random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
                  q.resetStage(2);s.qaLeakEvents=[];q.startStage();s.paused=false;s.speed=1;s.tutorial=false;
                  const purchases=[],openingCost=opening.reduce((sum,item)=>sum+q.DEFENDERS.find(d=>d.id===item.id).cost,0);
                  const place=(item,kind)=>{
                    const count=s.defenders.length,before=s.dew;
                    q.placeDef(item.id,item.lane,item.col);
                    if(s.defenders.length>count){purchases.push({kind,id:item.id,lane:item.lane,col:item.col,at:Math.round(s.elapsed*100)/100,cost:before-s.dew,remainingDew:s.dew});return true;}
                    return false;
                  };
                  for(const item of opening)if(!place(item,"opening"))throw new Error("Phase23 opening placement failed: "+JSON.stringify({item,dew:s.dew}));
                  let remaining=plan.queue.map(x=>({...x})),collected=0,collectedValue=0,maxEnemies=0,steps=0,nextCollectionAt=15;
                  const interval=15,dt=1/30,maxSteps=Math.ceil(720/dt),expiredIds=new Set(),deathIds=new Set();
                  for(;steps<maxSteps&&s.screen==="game";steps++){
                    const priorDrops=s.drops.slice();q.step(dt);
                    for(const drop of priorDrops)if(drop.dead&&drop.life<=0)expiredIds.add(drop.id);
                    if(s.elapsed+1e-8>=nextCollectionAt){
                      for(const drop of s.drops.slice())if(!drop.dead){q.collectDrop(drop);collected++;collectedValue+=drop.value||25;}
                      while(nextCollectionAt<=s.elapsed+1e-8)nextCollectionAt+=interval;
                    }
                    for(const defender of s.defenders)if(defender.dead&&!deathIds.has(defender.id))deathIds.add(defender.id);
                    for(let i=0;i<remaining.length;){
                      const item=remaining[i],spec=q.DEFENDERS.find(x=>x.id===item.id),occupied=s.defenders.some(d=>!d.dead&&d.lane===item.lane&&d.col===item.col);
                      if(spec&&s.dew>=spec.cost&&!occupied&&place(item,"earned")){remaining.splice(i,1);continue;}
                      i++;
                    }
                    maxEnemies=Math.max(maxEnemies,s.enemies.filter(e=>!e.dead&&e.dying<=0).length);
                  }
                  outcomes.push({
                    strategy:plan.id,openingCost,openingRemaining:350-openingCost,
                    screen:s.screen,victory:s.screen==="victory",elapsed:Math.round(s.elapsed*100)/100,
                    lives:s.lives,leaks:3-s.lives,kills:s.totalKills,bossDefeated:!!s.bossDefeatedThisRun,
                    defendersRemaining:s.defenders.filter(d=>!d.dead).length,destroyedDefenders:s.destroyedDefenders||0,defenderDeaths:deathIds.size,
                    maxEnemies,dewRemaining:s.dew,dropsCollected:collected,dewCollected:collectedValue,expiredDrops:expiredIds.size,
                    exactLeakEvents:s.qaLeakEvents||[],purchases,producerCount:purchases.filter(p=>p.id==="dewbell").length,
                    unbuiltOrders:remaining
                  });
                }
              }finally{Math.random=originalRandom;}
              return {interval:15,variants:outcomes};
            }""")
            assert len(forward_placement_matrix["variants"])==5 and all(v["producerCount"]==1 and v["openingCost"]==330 and v["expiredDrops"]==0 and len(v["exactLeakEvents"])==v["leaks"] for v in forward_placement_matrix["variants"]), f"Phase23 forward-placement matrix violated economy or exact-leak invariants: {forward_placement_matrix}"
            results["phase-23-forward-placement-matrix"] = forward_placement_matrix

            # Phase 24: place anti-armor/holding defenders in lane 4 at the opening, before Wave 1 enters.
            lane4_opening_matrix = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state,originalRandom=Math.random;
              const definitions=[
                {id:"open-thorn-lane4-cover-lane1",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:1,col:4},{id:"thornlance",lane:4,col:8}],
                  queue:[{id:"thornlance",lane:2,col:0},{id:"thornlance",lane:3,col:8},{id:"mosskeeper",lane:4,col:7},{id:"barkshield",lane:2,col:7}]},
                {id:"open-thorn-lane4-cover-core",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:2,col:4},{id:"thornlance",lane:4,col:8}],
                  queue:[{id:"thornlance",lane:1,col:0},{id:"thornlance",lane:3,col:8},{id:"mosskeeper",lane:4,col:7},{id:"barkshield",lane:2,col:7}]},
                {id:"open-thorn-lanes3-4",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:3,col:4},{id:"thornlance",lane:4,col:8}],
                  queue:[{id:"thornlance",lane:2,col:0},{id:"thornlance",lane:1,col:0},{id:"mosskeeper",lane:4,col:7},{id:"barkshield",lane:2,col:7}]},
                {id:"open-shield-lane4-cover-lane1",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:1,col:4},{id:"barkshield",lane:4,col:8}],
                  queue:[{id:"thornlance",lane:2,col:0},{id:"thornlance",lane:3,col:8},{id:"mosskeeper",lane:4,col:7},{id:"thornlance",lane:4,col:6}]},
                {id:"open-shield-lane4-cover-core",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:2,col:4},{id:"barkshield",lane:4,col:8}],
                  queue:[{id:"thornlance",lane:1,col:0},{id:"thornlance",lane:3,col:8},{id:"mosskeeper",lane:4,col:7},{id:"thornlance",lane:4,col:6}]}
              ];
              const outcomes=[];
              q.stopMusic();s.musicOn=false;s.sfxOn=false;s.muted=true;
              try{
                for(let variant=0;variant<definitions.length;variant++){
                  const plan=definitions[variant];
                  let seed=(0x24b00b5+variant*0x9e3779b9)>>>0;
                  Math.random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
                  q.resetStage(2);s.qaLeakEvents=[];q.startStage();s.paused=false;s.speed=1;s.tutorial=false;
                  const purchases=[],openingCost=plan.opening.reduce((sum,item)=>sum+q.DEFENDERS.find(d=>d.id===item.id).cost,0);
                  const place=(item,kind)=>{
                    const count=s.defenders.length,before=s.dew;
                    q.placeDef(item.id,item.lane,item.col);
                    if(s.defenders.length>count){purchases.push({kind,id:item.id,lane:item.lane,col:item.col,at:Math.round(s.elapsed*100)/100,cost:before-s.dew,remainingDew:s.dew});return true;}
                    return false;
                  };
                  for(const item of plan.opening)if(!place(item,"opening"))throw new Error("Phase24 opening purchase failed: "+JSON.stringify({strategy:plan.id,item,dew:s.dew,purchases}));
                  let remaining=plan.queue.map(x=>({...x})),collected=0,collectedValue=0,maxEnemies=0,steps=0,nextCollectionAt=15;
                  const interval=15,dt=1/30,maxSteps=Math.ceil(720/dt),expiredIds=new Set(),deathIds=new Set();
                  for(;steps<maxSteps&&s.screen==="game";steps++){
                    const priorDrops=s.drops.slice();q.step(dt);
                    for(const drop of priorDrops)if(drop.dead&&drop.life<=0)expiredIds.add(drop.id);
                    if(s.elapsed+1e-8>=nextCollectionAt){
                      for(const drop of s.drops.slice())if(!drop.dead){q.collectDrop(drop);collected++;collectedValue+=drop.value||25;}
                      while(nextCollectionAt<=s.elapsed+1e-8)nextCollectionAt+=interval;
                    }
                    for(const defender of s.defenders)if(defender.dead&&!deathIds.has(defender.id))deathIds.add(defender.id);
                    for(let i=0;i<remaining.length;){
                      const item=remaining[i],spec=q.DEFENDERS.find(x=>x.id===item.id),occupied=s.defenders.some(d=>!d.dead&&d.lane===item.lane&&d.col===item.col);
                      if(spec&&s.dew>=spec.cost&&!occupied&&place(item,"earned")){remaining.splice(i,1);continue;}
                      i++;
                    }
                    maxEnemies=Math.max(maxEnemies,s.enemies.filter(e=>!e.dead&&e.dying<=0).length);
                  }
                  outcomes.push({
                    strategy:plan.id,openingCost,openingRemaining:350-openingCost,
                    screen:s.screen,victory:s.screen==="victory",elapsed:Math.round(s.elapsed*100)/100,
                    lives:s.lives,leaks:3-s.lives,kills:s.totalKills,bossDefeated:!!s.bossDefeatedThisRun,
                    defendersRemaining:s.defenders.filter(d=>!d.dead).length,destroyedDefenders:s.destroyedDefenders||0,defenderDeaths:deathIds.size,
                    maxEnemies,dewRemaining:s.dew,dropsCollected:collected,dewCollected:collectedValue,expiredDrops:expiredIds.size,
                    exactLeakEvents:s.qaLeakEvents||[],purchases,producerCount:purchases.filter(p=>p.id==="dewbell").length,
                    unbuiltOrders:remaining
                  });
                }
              }finally{Math.random=originalRandom;}
              return {interval:15,variants:outcomes};
            }""")
            assert len(lane4_opening_matrix["variants"])==5 and all(v["producerCount"]==1 and v["openingCost"] in (330,335) and v["expiredDrops"]==0 and len(v["exactLeakEvents"])==v["leaks"] for v in lane4_opening_matrix["variants"]), f"Phase24 opening matrix violated the single-producer economy or exact-leak invariants: {lane4_opening_matrix}"
            results["phase-24-lane4-opening-matrix"] = lane4_opening_matrix

            # Phase 25: use an opening Barkshield to hold Shardback, then buy a lane-4 Thornlance as soon as income permits.
            shield_then_thorn_matrix = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,s=q.state,originalRandom=Math.random;
              const definitions=[
                {id:"shield8-buy-lane2-then-thorn4",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:1,col:4},{id:"barkshield",lane:4,col:8}],
                  queue:[{id:"thornlance",lane:2,col:0},{id:"thornlance",lane:4,col:7},{id:"mosskeeper",lane:4,col:6},{id:"barkshield",lane:2,col:7}]},
                {id:"shield8-buy-thorn4-then-lane2",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:1,col:4},{id:"barkshield",lane:4,col:8}],
                  queue:[{id:"thornlance",lane:4,col:7},{id:"thornlance",lane:2,col:0},{id:"mosskeeper",lane:4,col:6},{id:"barkshield",lane:2,col:7}]},
                {id:"shield8-open-core-buy-lane1-then-thorn4",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:2,col:4},{id:"barkshield",lane:4,col:8}],
                  queue:[{id:"thornlance",lane:1,col:0},{id:"thornlance",lane:4,col:7},{id:"mosskeeper",lane:4,col:6},{id:"barkshield",lane:2,col:7}]},
                {id:"shield8-open-core-buy-thorn4-then-lane1",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:2,col:4},{id:"barkshield",lane:4,col:8}],
                  queue:[{id:"thornlance",lane:4,col:7},{id:"thornlance",lane:1,col:0},{id:"mosskeeper",lane:4,col:6},{id:"barkshield",lane:2,col:7}]},
                {id:"shield7-buy-lane2-then-thorn4",
                  opening:[{id:"dewbell",lane:2,col:0},{id:"mosskeeper",lane:0,col:4},{id:"thornlance",lane:1,col:4},{id:"barkshield",lane:4,col:7}],
                  queue:[{id:"thornlance",lane:2,col:0},{id:"thornlance",lane:4,col:8},{id:"mosskeeper",lane:4,col:6},{id:"barkshield",lane:2,col:7}]}
              ];
              const outcomes=[];
              q.stopMusic();s.musicOn=false;s.sfxOn=false;s.muted=true;
              try{
                for(let variant=0;variant<definitions.length;variant++){
                  const plan=definitions[variant];
                  let seed=(0x25b00b5+variant*0x9e3779b9)>>>0;
                  Math.random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
                  q.resetStage(2);s.qaLeakEvents=[];q.startStage();s.paused=false;s.speed=1;s.tutorial=false;
                  const purchases=[],openingCost=plan.opening.reduce((sum,item)=>sum+q.DEFENDERS.find(d=>d.id===item.id).cost,0);
                  const place=(item,kind)=>{
                    const count=s.defenders.length,before=s.dew;
                    q.placeDef(item.id,item.lane,item.col);
                    if(s.defenders.length>count){purchases.push({kind,id:item.id,lane:item.lane,col:item.col,at:Math.round(s.elapsed*100)/100,cost:before-s.dew,remainingDew:s.dew});return true;}
                    return false;
                  };
                  for(const item of plan.opening)if(!place(item,"opening"))throw new Error("Phase25 opening purchase failed: "+JSON.stringify({strategy:plan.id,item,dew:s.dew,purchases}));
                  let remaining=plan.queue.map(x=>({...x})),collected=0,collectedValue=0,maxEnemies=0,steps=0,nextCollectionAt=15;
                  const interval=15,dt=1/30,maxSteps=Math.ceil(720/dt),expiredIds=new Set(),deathIds=new Set();
                  for(;steps<maxSteps&&s.screen==="game";steps++){
                    const priorDrops=s.drops.slice();q.step(dt);
                    for(const drop of priorDrops)if(drop.dead&&drop.life<=0)expiredIds.add(drop.id);
                    if(s.elapsed+1e-8>=nextCollectionAt){
                      for(const drop of s.drops.slice())if(!drop.dead){q.collectDrop(drop);collected++;collectedValue+=drop.value||25;}
                      while(nextCollectionAt<=s.elapsed+1e-8)nextCollectionAt+=interval;
                    }
                    for(const defender of s.defenders)if(defender.dead&&!deathIds.has(defender.id))deathIds.add(defender.id);
                    for(let i=0;i<remaining.length;){
                      const item=remaining[i],spec=q.DEFENDERS.find(x=>x.id===item.id),occupied=s.defenders.some(d=>!d.dead&&d.lane===item.lane&&d.col===item.col);
                      if(spec&&s.dew>=spec.cost&&!occupied&&place(item,"earned")){remaining.splice(i,1);continue;}
                      i++;
                    }
                    maxEnemies=Math.max(maxEnemies,s.enemies.filter(e=>!e.dead&&e.dying<=0).length);
                  }
                  outcomes.push({
                    strategy:plan.id,openingCost,openingRemaining:350-openingCost,
                    screen:s.screen,victory:s.screen==="victory",elapsed:Math.round(s.elapsed*100)/100,
                    lives:s.lives,leaks:3-s.lives,kills:s.totalKills,bossDefeated:!!s.bossDefeatedThisRun,
                    defendersRemaining:s.defenders.filter(d=>!d.dead).length,destroyedDefenders:s.destroyedDefenders||0,defenderDeaths:deathIds.size,
                    maxEnemies,dewRemaining:s.dew,dropsCollected:collected,dewCollected:collectedValue,expiredDrops:expiredIds.size,
                    exactLeakEvents:s.qaLeakEvents||[],purchases,producerCount:purchases.filter(p=>p.id==="dewbell").length,
                    unbuiltOrders:remaining
                  });
                }
              }finally{Math.random=originalRandom;}
              return {interval:15,variants:outcomes};
            }""")
            assert len(shield_then_thorn_matrix["variants"])==5 and all(v["producerCount"]==1 and v["openingCost"]==335 and v["expiredDrops"]==0 and len(v["exactLeakEvents"])==v["leaks"] for v in shield_then_thorn_matrix["variants"]), f"Phase25 shield-then-thorn variants violated the single-producer economy or exact-leak contract: {shield_then_thorn_matrix}"
            results["phase-25-shield-then-thorn-matrix"] = shield_then_thorn_matrix

            # Phase 26: the Stage 3 card must show the exact tested one-producer build and keep its entry button distinct.
            page.set_viewport_size({"width":1280,"height":720})
            page.evaluate("window.__GREEN_DEFENSE_QA__.state.screen='stages'")
            page.wait_for_timeout(180)
            stage3_strategy_guide = page.evaluate("""() => {
              const q=window.__GREEN_DEFENSE_QA__,guide=q.getStage3StrategyGuide(),hits=q.hitRegions();
              const stage3Entry=hits.filter(h=>h.x>=830&&h.x<=1015&&h.y>=495&&h.y<=535&&h.w>=160&&h.h>=26);
              return {
                screen:q.state.screen,guide,
                stage3Entry,
                guideCardBounds:{left:789,top:185,right:1059,bottom:535},
                buttonAboveCardBottom:stage3Entry.length===1&&stage3Entry[0].y+stage3Entry[0].h<=535,
                linesAreTwo:guide.lines.length===2
              };
            }""")
            assert stage3_strategy_guide["screen"]=="stages" and stage3_strategy_guide["linesAreTwo"], f"Stage 3 tested strategy guide did not render as the two-line tested briefing: {stage3_strategy_guide}"
            assert stage3_strategy_guide["guide"]["openingCost"]==330 and stage3_strategy_guide["guide"]["openingRemaining"]==20 and stage3_strategy_guide["guide"]["producerCount"]==1, f"Stage 3 card guide contains inaccurate opening economy: {stage3_strategy_guide}"
            assert stage3_strategy_guide["guide"]["collectionIntervalSeconds"]==15 and stage3_strategy_guide["guide"]["followUps"][0]=={"atSeconds":75,"type":"thornlance","lane":3,"col":4}, f"Stage 3 guide's first purchase or pickup cadence disagrees with the verified test: {stage3_strategy_guide}"
            assert stage3_strategy_guide["guide"]["verifiedOutcome"]["finalRootmawDefeated"] and stage3_strategy_guide["guide"]["verifiedOutcome"]["livesRemaining"]==2 and stage3_strategy_guide["guide"]["verifiedOutcome"]["defendersLost"]==0 and len(stage3_strategy_guide["guide"]["verifiedOutcome"]["leaks"])==1, f"Stage 3 guide overstates the verified outcome or omits its caveat: {stage3_strategy_guide}"
            assert len(stage3_strategy_guide["stage3Entry"])==1 and stage3_strategy_guide["buttonAboveCardBottom"], f"Stage 3 strategy text overlaps or displaces its entry button: {stage3_strategy_guide}"
            page.screenshot(path=str(SCREENSHOTS/"stage3-tested-strategy-guide.png"),full_page=True)
            results["phase-26-stage3-tested-strategy-guide"] = stage3_strategy_guide

            if errors:
                raise RuntimeError("Browser errors: "+json.dumps(errors,ensure_ascii=False))
            if failed_requests:
                raise RuntimeError("Failed requests: "+json.dumps(failed_requests,ensure_ascii=False))
            results["browser_errors"] = errors
            results["failed_requests"] = failed_requests
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)
    (ROOT/"dist"/"qa-report.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(results,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
