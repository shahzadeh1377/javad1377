from __future__ import annotations


def replace_once(text: str, label: str, old: str, new: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one anchor, found {count}")
    return text.replace(old, new, 1)


def enhance_boss_encounter(html: str) -> tuple[str, dict]:
    h, changes = html, []

    def patch(label: str, old: str, new: str) -> None:
        nonlocal h
        h = replace_once(h, label, old, new)
        changes.append(label)

    # Boss identity is attached only to the final authored event of the final stage.
    # Earlier Rootmaws remain ordinary siege enemies and retain their original stats.
    patch(
        "promote the final authored Rootmaw into the three-phase boss",
        "state.enemies.push(enemy);if(flying)planRaiderRoute(enemy);",
        """state.enemies.push(enemy);if(flying)planRaiderRoute(enemy);
  if(type==='siege'&&state.stage===2&&state.wave===3&&state.waveSpawn>=STAGES[2].waves[3].length){
   Object.assign(enemy,{
    isBoss:true,bossPhase:1,bossExpose:0,bossPulseCooldown:0,bossPulseWindup:0,
    bossPulseTargetId:null,bossPulseX:null,bossPulseY:null,bossPulseRadius:158,
    hp:2400,maxHp:2400
   });
   addImpact(enemy.x,enemy.y-28,'boss-phase',1.7);
   addParticles(enemy.x,enemy.y-20,'#d9b27b',34,1.35);
   addFloat(enemy.x,enemy.y-82,'ریشه‌کوب کهن بیدار شد','#ffe2ae');
   message('ریشه‌کوب کهن بیدار شد؛ پوسته‌اش را بشکنید و پس از هر کوبش به هستهٔ آشکار حمله کنید.');
   sfx('blast',enemy.x,1.2);
  }"""
    )

    boss_phase_helper = """function setRootmawBossPhase(e,next){
 if(!e||!e.isBoss||next<2||next>3||next<=(e.bossPhase||1))return false;
 e.bossPhase=next;e.bossExpose=0;e.bossPulseWindup=0;e.bossPulseTargetId=null;
 e.bossPulseCooldown=next===2?3.8:2.6;
 const title=next===2?'خیزش ریشه‌ها':'قلبِ شکسته';
 const hint=next===2?'موج ریشه‌ای را با پراکندگی و قطع هاگ خنثی کنید.':'ضربان‌ها سریع‌ترند؛ پنجرهٔ هسته پس از کوبش فرصت اصلی آسیب است.';
 addImpact(e.x,e.y-24,'boss-phase',next===2?1.8:2.15);
 addParticles(e.x,e.y-32,next===2?'#b8d5a0':'#f3c58d',next===2?34:46,1.25);
 addFloat(e.x,e.y-84,title,'#ffe0ae');message('ریشه‌کوب کهن: فاز '+next+' — '+hint);
 sfx('blast',e.x,1.15);
 return true;
}
function advanceRootmawBossPhase(e){
 if(!e||!e.isBoss||e.hp<=0)return;
 const ratio=e.hp/Math.max(1,e.maxHp);
 if(ratio<=.30&&e.bossPhase<3)setRootmawBossPhase(e,3);
 else if(ratio<=.66&&e.bossPhase<2)setRootmawBossPhase(e,2);
}
"""
    patch(
        "add deterministic boss phase transition controller",
        "function damageEnemy(e,amount,kind='normal',pierce=0,impactData=null){",
        boss_phase_helper + "function damageEnemy(e,amount,kind='normal',pierce=0,impactData=null){"
    )

    patch(
        "apply phase armor and spore interruption to the boss",
        "if(e.dead||e.dying>0)return;const armor=ENEMIES[e.type].armor;const final=amount*(1-armor*(1-clamp(pierce,0,1)));",
        """if(e.dead||e.dying>0)return;
 if(e.isBoss&&kind==='spore'){
  e.bossExpose=Math.max(e.bossExpose||0,e.bossPhase===3?3.5:2.8);
  if((e.bossPulseWindup||0)>0){
   e.bossPulseWindup=0;e.bossPulseTargetId=null;e.bossPulseCooldown=Math.max(e.bossPulseCooldown||0,3.8);
   addImpact(e.x,e.y-20,'boss-pulse-interrupt',.95);
   addFloat(e.x,e.y-66,'ضربان قطع شد؛ هسته باز شد!','#caffdf');
  }
 }
 const bossArmor=e.isBoss?(e.bossExpose>0?.025:e.bossPhase===1?.34:e.bossPhase===2?.22:.14):ENEMIES[e.type].armor;
 const armor=bossArmor,final=amount*(1-armor*(1-clamp(pierce,0,1)));"""
    )
    patch(
        "advance the boss phase immediately when a health threshold is crossed",
        "e.hp-=final;e.hit=.24;e.recoil=.22;",
        "e.hp-=final;e.hit=.24;e.recoil=.22;advanceRootmawBossPhase(e);"
    )

    # The core opens after the ordinary Rootmaw strike has committed and resolved.
    patch(
        "open the boss core after a committed siege slam",
        "retaliateFromBarkshield(e,target,spec);sfx('blast',target.x,1.15);",
        """retaliateFromBarkshield(e,target,spec);sfx('blast',target.x,1.15);
  if(e.isBoss){
   e.bossExpose=Math.max(e.bossExpose||0,e.bossPhase===3?3.4:2.7);
   addImpact(e.x,e.y-24,'boss-core-open',1.2);
   addFloat(e.x,e.y-82,'هسته آشکار شد!','#d8ffd2');
  }"""
    )

    # Boss pressure is a second, readable attack—not a hidden stat multiplier.
    # Its centre is locked to the selected blocker; removing that plant cancels it.
    boss_pulse = """if(e.isBoss){
   e.bossExpose=Math.max(0,(e.bossExpose||0)-dt);
   if(e.bossPhase>=2){
    if((e.bossPulseWindup||0)>0){
     const marked=state.defenders.find(d=>d.id===e.bossPulseTargetId&&!d.dead);
     if(!marked){
      e.bossPulseWindup=0;e.bossPulseTargetId=null;e.bossPulseCooldown=1.35;
      addImpact(e.x,e.y-15,'warning-cancel',.8);
      addFloat(e.x,e.y-65,'موج لغو شد؛ هدف از بین رفت','#d6e8d1');
     }else{
      e.bossPulseWindup=Math.max(0,e.bossPulseWindup-dt);
      if(e.bossPulseWindup<=0){
       const cx=e.bossPulseX,cy=e.bossPulseY,radius=e.bossPulseRadius||158;
       const targets=state.defenders.filter(d=>!d.dead&&Math.hypot(d.x-cx,d.y-cy)<=radius);
       state.impacts.push({x:cx,y:cy,kind:'boss-pulse-impact',age:0,life:.78,max:.78,radius,targetId:marked.id,targets:targets.map(d=>d.id)});
       const damage=e.bossPhase===3?28:22,disable=e.bossPhase===3?.28:.42;
       for(const d of targets){
        const dealt=damageDefender(d,damage,'siege');
        addFloat(d.x,d.y-28,'−'+Math.round(dealt),'#f1c99a');
        addParticles(d.x,d.y-8,'#d8bd8e',8,.55);
        disableDefender(d,disable);
        if(d.hp<=0)destroyDef(d);
       }
       e.bossExpose=Math.max(e.bossExpose||0,e.bossPhase===3?3.1:2.45);
       e.bossPulseCooldown=e.bossPhase===3?8.2:10.8;
       e.bossPulseTargetId=null;
       addFloat(e.x,e.y-79,'هسته برای حمله باز شد','#d8ffd2');
       addImpact(e.x,e.y-24,'boss-core-open',1.05);
      }
     }
    }else{
     e.bossPulseCooldown=Math.max(0,(e.bossPulseCooldown||0)-dt);
     if(e.bossPulseCooldown<=0&&blocker){
      const radius=e.bossPhase===3?142:158;
      const duration=1.35;
      const targets=state.defenders.filter(d=>!d.dead&&Math.hypot(d.x-blocker.x,d.y-blocker.y)<=radius);
      e.bossPulseWindup=duration;e.bossPulseTargetId=blocker.id;
      e.bossPulseX=blocker.x;e.bossPulseY=blocker.y;e.bossPulseRadius=radius;
      state.impacts.push({x:blocker.x,y:blocker.y,kind:'boss-pulse-warning',age:0,life:duration,max:duration,radius,targetId:blocker.id,targets:targets.map(d=>d.id)});
      addFloat(blocker.x,blocker.y-69,'موج ریشه‌ای در راه است!','#ffe0ae');
      addImpact(e.x,e.y-28,'boss-pulse-charge',.95);
      sfx('warn',e.x,1.05);
     }
    }
   }
  }
  """
    patch(
        "add target-locked Rootmaw boss pulse with cancellation and counterplay",
        """e.stopped=!!blocker;
  if(blocker){""",
        """e.stopped=!!blocker;
  """ + boss_pulse + """if(blocker){"""
    )

    # Dedicated encounter readout: health, current phase and exposed-core timing.
    patch(
        "show the boss health and phase in the tactical HUD",
        "text(phaseLabel,878,24,11,'#536b50','800','center');",
        """text(phaseLabel,878,24,11,'#536b50','800','center');
 const bossHud=state.enemies.find(e=>e.isBoss&&!e.dead&&e.dying<=0);
 if(bossHud){
  panel(376,43,528,36,.94);
  const phaseNames={1:'پوستهٔ سنگی',2:'خیزش ریشه‌ها',3:'قلبِ شکسته'};
  text('ریشه‌کوب کهن',392,57,12,'#765238','900');
  text('فاز '+bossHud.bossPhase+' · '+(phaseNames[bossHud.bossPhase]||''),392,71,10,'#7c715d','700');
  rr(ctx,535,51,248,13,6,'#a9a08c','rgba(74,61,45,.55)',.8);
  rr(ctx,536,52,246*clamp(bossHud.hp/Math.max(1,bossHud.maxHp),0,1),11,5,bossHud.bossExpose>0?'#b7df9d':'#ba8060','none');
  text(Math.ceil(Math.max(0,bossHud.hp))+' / '+bossHud.maxHp,659,61,9,'#fff6df','900','center');
  text(bossHud.bossExpose>0?'هسته آسیب‌پذیر · '+bossHud.bossExpose.toFixed(1)+'s':'پس از کوبش، هسته را هدف بگیرید',792,71,9,bossHud.bossExpose>0?'#54804d':'#7b6955','800','center');
 }"""
    )

    # Root pulse warning/impact rings reuse the game’s world-space effect layer.
    patch(
        "render exact boss pulse zones and the exposed core",
        " }else if(fx.kind==='ward'){",
        """ }else if(fx.kind==='boss-pulse-warning'||fx.kind==='boss-pulse-impact'||fx.kind==='boss-core-open'||fx.kind==='boss-phase'||fx.kind==='boss-pulse-interrupt'){
  const warning=fx.kind==='boss-pulse-warning',impact=fx.kind==='boss-pulse-impact';
  if(warning||impact){
   const radius=fx.radius||158,ring=warning?radius*(.94+.06*Math.sin(fx.age*18)):radius*(.10+.90*p);
   ctx.strokeStyle=warning?'rgba(255,214,143,'+(.82*fade)+')':'rgba(211,244,176,'+(.92*fade)+')';
   ctx.lineWidth=(warning?3:4)*(1-p)+.65;ctx.setLineDash(warning?[7,6]:[]);
   ctx.beginPath();ctx.arc(fx.x,fx.y,ring,0,Math.PI*2);ctx.stroke();ctx.setLineDash([]);
   ctx.strokeStyle=warning?'rgba(255,236,190,'+(.56*fade)+')':'rgba(255,245,206,'+(.5*fade)+')';
   ctx.lineWidth=1.6;ctx.beginPath();ctx.arc(fx.x,fx.y,ring*.72,0,Math.PI*2);ctx.stroke();
   for(const id of (fx.targets||[])){
    const d=state.defenders.find(v=>v.id===id&&!v.dead);
    if(d){ctx.strokeStyle='rgba(255,223,164,'+(.82*fade)+')';ctx.lineWidth=2.2;ctx.beginPath();ctx.ellipse(d.x,d.y-18,22+2*Math.sin(fx.age*18),10+1.5*Math.sin(fx.age*18),0,0,Math.PI*2);ctx.stroke();}
   }
  }else{
   const hue=fx.kind==='boss-pulse-interrupt'?'#d7f0c4':fx.kind==='boss-phase'?'#f0c58c':'#d7f0b3';
   ctx.strokeStyle='rgba(225,245,190,'+(.86*fade)+')';ctx.lineWidth=3.3*(1-p)+.6;
   ctx.beginPath();ctx.arc(fx.x,fx.y,12+(fx.kind==='boss-phase'?68:48)*p,0,Math.PI*2);ctx.stroke();
   for(let i=0;i<8;i++){const a=i*Math.PI/4+fx.age*1.7,r=15+48*p;line(ctx,fx.x+Math.cos(a)*7,fx.y+Math.sin(a)*5,fx.x+Math.cos(a)*r,fx.y+Math.sin(a)*r*.58,hue,2.4*(1-p)+.5);}
  }
 }else if(fx.kind==='ward'){"""
    )

    # A reusable visual crown/ground aura is drawn before the Rootmaw body.
    patch(
        "render the phase-aware boss silhouette",
        "for(const e of state.enemies){if(e.dying>0){ctx.globalAlpha=clamp(e.dying/.75,0,1);drawEnemy(e.type,e.x,e.y,e.phase,1,e);ctx.globalAlpha=1;continue;}drawEnemy(e.type,e.x,e.y,e.phase,1,e);}",
        """for(const e of state.enemies){
  if(e.isBoss&&e.dying<=0){
   const pulse=.5+.5*Math.sin(state.visualTime*3.1+e.phase);
   ctx.save();ctx.globalAlpha=.30+.18*pulse;ctx.strokeStyle=e.bossExpose>0?'#d4f3ad':'#d3a66f';ctx.shadowColor=ctx.strokeStyle;ctx.shadowBlur=e.bossExpose>0?16:9;ctx.lineWidth=2.6;
   ctx.beginPath();ctx.ellipse(e.x,e.y+19,67+5*pulse,16+2*pulse,0,0,Math.PI*2);ctx.stroke();
   ctx.globalAlpha=.52+.22*pulse;ctx.setLineDash([5,7]);ctx.beginPath();ctx.ellipse(e.x,e.y+19,82+6*pulse,22+2*pulse,0,0,Math.PI*2);ctx.stroke();ctx.setLineDash([]);
   ctx.fillStyle=e.bossPhase===3?'#f0c18c':'#d9c18d';ctx.globalAlpha=.82;ctx.shadowBlur=12;
   for(let i=0;i<3;i++){const a=state.visualTime*1.4+i*Math.PI*2/3;const nx=e.x+Math.cos(a)*39,ny=e.y-87+Math.sin(a)*5;ctx.beginPath();ctx.moveTo(nx,ny-7);ctx.lineTo(nx+5,ny);ctx.lineTo(nx,ny+7);ctx.lineTo(nx-5,ny);ctx.closePath();ctx.fill();}
   ctx.restore();
  }
  if(e.dying>0){ctx.globalAlpha=clamp(e.dying/.75,0,1);drawEnemy(e.type,e.x,e.y,e.phase,1,e);ctx.globalAlpha=1;continue;}
  drawEnemy(e.type,e.x,e.y,e.phase,1,e);
 }"""
    )

    # QA gets a deterministic boss factory; the shipped game only exposes it under ?qa=1.
    patch(
        "expose deterministic final boss setup to browser QA",
        "  step(dt){const wasPaused=state.paused;state.paused=false;sim(dt);state.paused=wasPaused;}",
        """  spawnBossForTest(lane=2){
   state.stage=2;state.wave=3;state.waveSpawn=STAGES[2].waves[3].length;
   spawnEnemy('siege',lane);return state.enemies[state.enemies.length-1];
  },
  step(dt){const wasPaused=state.paused;state.paused=false;sim(dt);state.paused=wasPaused;}"""
    )

    required = [
        "isBoss:true,bossPhase:1",
        "function setRootmawBossPhase(e,next)",
        "function advanceRootmawBossPhase(e)",
        "e.bossPhase===1?.34:e.bossPhase===2?.22:.14",
        "bossPulseWindup",
        "kind:'boss-pulse-warning'",
        "kind:'boss-pulse-impact'",
        "kind:'boss-core-open'",
        "function drawHUD()",
        "const bossHud=state.enemies.find",
        "spawnBossForTest(lane=2)",
    ]
    for marker in required:
        if marker not in h:
            raise RuntimeError(f"Boss encounter verification missing marker: {marker}")

    report = {
        "version": 7,
        "changes": changes,
        "boss_scope": "only the final Rootmaw in Stage 3 Wave 4 becomes the Ancient Rootmaw; all earlier siege enemies preserve their original values",
        "phases": {
            "1": "Stone shell with 34% base armor; each committed slam exposes the core for 2.7 seconds",
            "2": "At 66% health, gains a target-locked 1.35-second root pulse warning; the 158px pulse deals 22 damage and briefly disables affected defenders",
            "3": "At 30% health, changes to a 142px pulse with 28 damage, shorter disable and an 8.2-second pulse cooldown; slam exposure lasts 3.4 seconds"
        },
        "counterplay": "remove the marked defender to cancel a pulse; Mosskeeper spore interrupts the pulse and opens the core; use the exposed-core window after a slam to deal efficient damage",
        "balance": "2400 boss HP; phase armor falls from 34% to 22% to 14%, then to 2.5% during exposed windows; ordinary Rootmaws and all authored wave timings stay unchanged"
    }
    return h, report
