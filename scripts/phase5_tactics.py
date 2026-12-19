from __future__ import annotations


def replace_once(text: str, label: str, old: str, new: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one anchor, found {count}")
    return text.replace(old, new, 1)


def enhance_tactics(html: str) -> tuple[str, dict]:
    h, changes = html, []

    def patch(label: str, old: str, new: str) -> None:
        nonlocal h
        h = replace_once(h, label, old, new)
        changes.append(label)

    # Re-evaluate the Mirewing's remaining, unvisited lanes after every scouting orbit.
    patch(
        "track visited lanes for adaptive raider scouting",
        "e.flightTourIndex=0;e.flightStage='return';e.flightTimer=0;",
        "e.flightTourIndex=0;e.flightVisitedLanes=[];e.flightVisitedIds=[];e.flightStage='return';e.flightTimer=0;"
    )
    patch(
        "remember the first raider scouting target",
        "if(first)beginRaiderTransit(e,first);\n else{e.flightTargetId=null;beginRaiderReturn(e);}",
        "if(first){e.flightVisitedLanes=[first.lane];e.flightVisitedIds=[first.id];beginRaiderTransit(e,first);}\n else{e.flightTargetId=null;beginRaiderReturn(e);}"
    )
    next_target = """function nextRaiderScoutTarget(e){
 const spec=ENEMIES.raider,visited=new Set(e.flightVisitedLanes||[]);
 if(visited.size>=spec.scanTargets)return null;
 const byLane=new Map();
 for(const d of state.defenders){
  if(d.dead||visited.has(d.lane))continue;
  const old=byLane.get(d.lane);
  if(!old||raiderTargetScore(d)>raiderTargetScore(old))byLane.set(d.lane,d);
 }
 const next=[...byLane.values()].sort((a,b)=>raiderTargetScore(b)-raiderTargetScore(a)||b.x-a.x)[0]||null;
 if(!next)return null;
 e.flightVisitedLanes=[...visited,next.lane];
 e.flightVisitedIds=[...(e.flightVisitedIds||[]),next.id];
 e.flightTourIndex=(e.flightTourIndex||0)+1;
 return next;
}
"""
    patch(
        "add adaptive raider next-target selector",
        "function beginRaiderOrbit(e){",
        next_target + "function beginRaiderOrbit(e){"
    )
    patch(
        "retarget if raider target vanishes before orbit",
        """if(!target){
  e.flightTourIndex++;
  const next=state.defenders.find(d=>d.id===e.flightTour?.[e.flightTourIndex]&&!d.dead);
  if(next)beginRaiderTransit(e,next);else beginRaiderReturn(e);
  return;
 }""",
        """if(!target){
  const next=nextRaiderScoutTarget(e);
  if(next)beginRaiderTransit(e,next);else beginRaiderReturn(e);
  return;
 }"""
    )
    patch(
        "refresh raider target list after each orbit",
        """if(e.flightTimer>=spec.flightOrbit){
   e.flightTourIndex++;const next=state.defenders.find(d=>d.id===e.flightTour?.[e.flightTourIndex]&&!d.dead);
   if(next)beginRaiderTransit(e,next);else beginRaiderReturn(e);
  }""",
        """if(e.flightTimer>=spec.flightOrbit){
   const next=nextRaiderScoutTarget(e);
   if(next)beginRaiderTransit(e,next);else beginRaiderReturn(e);
  }"""
    )

    # Store the intent behind enemy telegraphs so the target cannot silently change.
    patch(
        "initialize target locks for enemy abilities",
        "flightTour:[],flightTourIndex:0,flightOrbitX:null,flightOrbitY:null,",
        "flightTour:[],flightTourIndex:0,flightVisitedLanes:[],flightVisitedIds:[],telegraphTargetId:null,windupTargetId:null,flightOrbitX:null,flightOrbitY:null,"
    )

    hush_old = """if(e.type==='disruptor'&&e.stagger<=0){
   const targetAhead=()=>{
    const value={mosskeeper:6.2,thornlance:5.7,embercup:5.3,bloomweaver:4.7,barkshield:1.8,dewbell:1.2};
    const candidates=state.defenders.filter(d=>!d.dead&&d.lane===e.lane&&d.x<e.x&&e.x-d.x<=spec.abilityRange);
    const score=d=>(value[d.type]||1)-((e.x-d.x)/Math.max(1,spec.abilityRange))*.9+(1-d.hp/Math.max(1,d.maxHp))*.45;
    return candidates.sort((a,b)=>score(b)-score(a))[0];
   };
   if(e.telegraph>0){
    e.telegraph=Math.max(0,e.telegraph-dt);
    if(e.telegraph<=0){
     const target=targetAhead();
     if(target){const disabledFor=disableDefender(target,spec.disableDuration);addParticles(target.x,target.y,'#b38cdb',18,1);addFloat(target.x,target.y-38,'خاموش '+disabledFor.toFixed(1)+'s','#d4b5ff');e.attackAnim=.72;e.attackAnimMax=.72;e.special=spec.specialCooldown;addImpact(target.x,target.y-18,'arcane',1.0);}
     else e.special=2.0;
    }
   }else{
    e.special=Math.max(0,e.special-dt);
    if(e.special<=0&&targetAhead()){e.telegraph=spec.telegraphTime;addParticles(e.x,e.y-24,'#c4a3e8',10,.65);}
   }
  }"""
    hush_new = """if(e.type==='disruptor'&&e.stagger<=0){
   const targetAhead=()=>{
    const value={mosskeeper:6.2,thornlance:5.7,embercup:5.3,bloomweaver:4.7,barkshield:1.8,dewbell:1.2};
    const candidates=state.defenders.filter(d=>!d.dead&&d.dying<=0&&d.lane===e.lane&&d.x<e.x&&e.x-d.x<=spec.abilityRange);
    const score=d=>(value[d.type]||1)-((e.x-d.x)/Math.max(1,spec.abilityRange))*.9+(1-d.hp/Math.max(1,d.maxHp))*.45;
    return candidates.sort((a,b)=>score(b)-score(a))[0]||null;
   };
   if(e.telegraph>0){
    const locked=state.defenders.find(d=>d.id===e.telegraphTargetId&&!d.dead&&d.dying<=0&&d.lane===e.lane);
    if(!locked){
     const replacement=targetAhead();
     if(replacement){
      e.telegraph=spec.telegraphTime;e.telegraphTargetId=replacement.id;
      addFloat(e.x,e.y-48,'هدف تغییر کرد','#e5cff7');
     }else{e.telegraph=0;e.telegraphTargetId=null;}
    }else{
     e.telegraph=Math.max(0,e.telegraph-dt);
     if(e.telegraph<=0){
      const disabledFor=disableDefender(locked,spec.disableDuration);
      addParticles(locked.x,locked.y,'#b38cdb',18,1);
      addFloat(locked.x,locked.y-38,'خاموش '+disabledFor.toFixed(1)+'s','#d4b5ff');
      e.attackAnim=.72;e.attackAnimMax=.72;e.special=spec.specialCooldown;
      addImpact(locked.x,locked.y-18,'arcane',1.0);e.telegraphTargetId=null;
     }
    }
   }else{
    e.special=Math.max(0,e.special-dt);
    if(e.special<=0){
     const chosen=targetAhead();
     if(chosen){
      e.telegraph=spec.telegraphTime;e.telegraphTargetId=chosen.id;
      addParticles(e.x,e.y-24,'#c4a3e8',10,.65);
     }
    }
   }
  }"""
    patch("lock Hushcap target through its full telegraph", hush_old, hush_new)

    patch(
        "clear locked target when Hushcap is interrupted",
        "if(e.type==='disruptor'&&e.telegraph>0){e.telegraph=0;e.stagger=Math.max(e.stagger||0,.24);}",
        "if(e.type==='disruptor'&&e.telegraph>0){e.telegraph=0;e.telegraphTargetId=null;e.stagger=Math.max(e.stagger||0,.24);}"
    )

    # Rootmaw's target is locked when its wind-up begins. Removing that target cancels
    # the current strike and requires a fresh wind-up for the next blocker.
    siege_old = """else if(e.type==='siege'){
    if(e.windup>0){
     e.windup=Math.max(0,e.windup-dt);
     if(e.windup<=0){
      const primaryDamage=damageDefender(blocker,spec.damage,'siege');e.attackAnim=.56;e.attackAnimMax=.56;e.impact=.3;
      addImpact(blocker.x,blocker.y,'slam',1.4);addParticles(blocker.x,blocker.y,'#d1a47c',22,1.4);addFloat(blocker.x,blocker.y-38,'−'+Math.round(primaryDamage),'#ffc08c');
      for(const ally of state.defenders){
       if(ally===blocker||ally.dead)continue;
       const dist=Math.hypot(ally.x-blocker.x,ally.y-blocker.y);
       if(dist<=spec.splashRadius){const splash=damageDefender(ally,spec.splashDamage,'siege');addFloat(ally.x,ally.y-26,'−'+Math.round(splash),'#e2c29f');addParticles(ally.x,ally.y,'#c89d78',8,.6);if(ally.hp<=0)destroyDef(ally);}
      }
      if(blocker.hp<=0)destroyDef(blocker);retaliateFromBarkshield(e,blocker,spec);e.attack=spec.interval;sfx('blast');
     }
    }else{
     e.attack-=dt;
     if(e.attack<=0){e.windup=spec.windupTime;e.attackAnim=spec.windupTime;e.attackAnimMax=spec.windupTime;addImpact(e.x,e.y,'warning',1.0);addFloat(e.x,e.y-58,'کوبش در راه است','#ffd18a');}
    }
   }"""
    siege_new = """else if(e.type==='siege'){
    if(e.windup>0){
     const locked=state.defenders.find(d=>d.id===e.windupTargetId&&!d.dead&&d.dying<=0&&d.lane===e.lane);
     if(!locked){
      e.windup=0;e.windupTargetId=null;e.attack=.24;
      addImpact(e.x,e.y,'warning-cancel',.55);
      addFloat(e.x,e.y-55,'هدف جابه‌جا شد','#e7d0b4');
     }else{
      e.windup=Math.max(0,e.windup-dt);
      if(e.windup<=0){
       const primaryDamage=damageDefender(locked,spec.damage,'siege');e.attackAnim=.56;e.attackAnimMax=.56;e.impact=.3;
       addImpact(locked.x,locked.y,'slam',1.4);addParticles(locked.x,locked.y,'#d1a47c',22,1.4);addFloat(locked.x,locked.y-38,'−'+Math.round(primaryDamage),'#ffc08c');
       const affected=state.defenders.filter(ally=>ally!==locked&&!ally.dead&&!ally.dying&&Math.hypot(ally.x-locked.x,ally.y-locked.y)<=spec.splashRadius);
       state.impacts.push({x:locked.x,y:locked.y,kind:'siege-impact',age:0,life:.72,max:.72,radius:spec.splashRadius,targetId:locked.id,targets:affected.map(ally=>ally.id)});
       for(const ally of affected){
        const dist=Math.hypot(ally.x-locked.x,ally.y-locked.y);
        if(dist<=spec.splashRadius){const splash=damageDefender(ally,spec.splashDamage,'siege');addFloat(ally.x,ally.y-26,'−'+Math.round(splash),'#e2c29f');addParticles(ally.x,ally.y,'#c89d78',8,.6);if(ally.hp<=0)destroyDef(ally);}
       }
       if(locked.hp<=0)destroyDef(locked);retaliateFromBarkshield(e,locked,spec);
       e.windupTargetId=null;e.attack=spec.interval;sfx('blast');
      }
     }
    }else{
     e.attack-=dt;
     if(e.attack<=0){
      e.windup=spec.windupTime;e.windupTargetId=blocker.id;
      const previewTargets=state.defenders.filter(ally=>ally!==blocker&&!ally.dead&&!ally.dying&&Math.hypot(ally.x-blocker.x,ally.y-blocker.y)<=spec.splashRadius).map(ally=>ally.id);
      state.impacts.push({x:blocker.x,y:blocker.y,kind:'siege-warning',age:0,life:spec.windupTime,max:spec.windupTime,radius:spec.splashRadius,targetId:blocker.id,targets:previewTargets});
      e.attackAnim=spec.windupTime;e.attackAnimMax=spec.windupTime;
      addImpact(e.x,e.y,'warning',1.0);addFloat(e.x,e.y-58,'کوبش در راه است','#ffd18a');
     }
    }
   }"""
    patch("lock Rootmaw slam target and compute the real splash preview", siege_old, siege_new)

    patch(
        "cancel Rootmaw wind-up if its locked target is removed",
        "  const blocker=state.defenders.filter(d=>!d.dead&&d.lane===e.lane&&d.x<=e.x+4&&e.x-d.x<=spec.stopRange).sort((a,b)=>b.x-a.x)[0];",
        """  if(e.type==='siege'&&e.windup>0&&!state.defenders.some(d=>d.id===e.windupTargetId&&!d.dead&&d.dying<=0)){
   e.windup=0;e.windupTargetId=null;e.attack=.24;addImpact(e.x,e.y,'warning-cancel',.55);
  }
  const blocker=state.defenders.filter(d=>!d.dead&&d.dying<=0&&d.lane===e.lane&&d.x<=e.x+4&&e.x-d.x<=spec.stopRange).sort((a,b)=>b.x-a.x)[0];"""
    )

    # Show the selected Hushcap/Shardback target instead of a generic ring around the caster.
    patch(
        "draw visible target tethers for Hushcap and Shardback",
        "const flightH=airborne?(e.flightHeight||0):0;\n let bob=0,rot=0,sx=1,sy=1;",
        """const flightH=airborne?(e.flightHeight||0):0;
 if(type==='disruptor'&&tele>0&&e?.telegraphTargetId){
  const target=state.defenders.find(d=>d.id===e.telegraphTargetId&&!d.dead&&d.dying<=0);
  if(target){
   c.save();c.globalAlpha=.42+.42*tele;c.strokeStyle='#c9a7ef';c.lineWidth=2.1;c.setLineDash([6,7]);
   c.beginPath();c.moveTo(x,y-flightH-24);c.quadraticCurveTo((x+target.x)*.5,Math.min(y-flightH,target.y)-48,target.x,target.y-27);c.stroke();c.setLineDash([]);
   c.strokeStyle='#ead8ff';c.lineWidth=2.2;c.beginPath();c.ellipse(target.x,target.y-19,25+3*Math.sin((e.phase||0)*13),11+2*Math.sin((e.phase||0)*13),0,0,Math.PI*2);c.stroke();c.restore();
  }
 }
 if(type==='armored'&&chargeWind>0&&e?.attackTargetId){
  const target=state.defenders.find(d=>d.id===e.attackTargetId&&!d.dead&&d.dying<=0);
  if(target){
   c.save();c.globalAlpha=.38+.52*chargeWind;c.strokeStyle='#d9f0ff';c.lineWidth=2.5;c.setLineDash([8,6]);
   c.beginPath();c.moveTo(x-12,y-flightH-16);c.lineTo(target.x,target.y-23);c.stroke();c.setLineDash([]);
   c.strokeStyle='#edf9ff';c.lineWidth=2;c.beginPath();c.ellipse(target.x,target.y-17,22,9,0,0,Math.PI*2);c.stroke();c.restore();
  }
 }
 let bob=0,rot=0,sx=1,sy=1;"""
    )

    # Draw Rootmaw's actual splash radius and affected defenders during wind-up and impact.
    patch(
        "render Rootmaw splash warning and impact radii",
        " }else if(fx.kind==='ward'){",
        """ }else if(fx.kind==='siege-warning'||fx.kind==='siege-impact'){
  const target=state.defenders.find(d=>d.id===fx.targetId&&!d.dead&&d.dying<=0);
  if(fx.kind==='siege-warning'&&!target){ctx.restore();return;}
  const radius=fx.radius||105,blast=fx.kind==='siege-impact';
  const ring=blast?radius*(.12+.88*p):radius*(.94+.06*Math.sin(fx.age*18));
  ctx.strokeStyle=blast?'rgba(246,195,147,'+(.88*fade)+')':'rgba(255,209,138,'+(.72*fade)+')';
  ctx.lineWidth=(blast?4.2:2.7)*(1-p)+.65;ctx.setLineDash(blast?[]:[7,6]);
  ctx.beginPath();ctx.arc(fx.x,fx.y,ring,0,Math.PI*2);ctx.stroke();ctx.setLineDash([]);
  ctx.strokeStyle=blast?'rgba(255,228,194,'+(.52*fade)+')':'rgba(255,233,194,'+(.48*fade)+')';
  ctx.lineWidth=1.5;ctx.beginPath();ctx.arc(fx.x,fx.y,ring*.72,0,Math.PI*2);ctx.stroke();
  if(target){ctx.strokeStyle='rgba(255,227,176,'+(.9*fade)+')';ctx.lineWidth=3;ctx.beginPath();ctx.ellipse(target.x,target.y-18,27+3*Math.sin(fx.age*20),12,0,0,Math.PI*2);ctx.stroke();}
  for(const id of (fx.targets||[])){
   const d=state.defenders.find(v=>v.id===id&&!v.dead&&v.dying<=0);
   if(d){ctx.strokeStyle='rgba(255,206,149,'+(.72*fade)+')';ctx.lineWidth=2;ctx.beginPath();ctx.arc(d.x,d.y-18,18+2*Math.sin(fx.age*16),0,Math.PI*2);ctx.stroke();}
  }
 }else if(fx.kind==='warning-cancel'){
  ctx.strokeStyle='rgba(224,211,194,'+(.72*fade)+')';ctx.lineWidth=2.4*(1-p)+.5;ctx.setLineDash([4,5]);ctx.beginPath();ctx.arc(fx.x,fx.y,8+27*p,0,Math.PI*2);ctx.stroke();ctx.setLineDash([]);
 }else if(fx.kind==='ward'){"""
    )

    required = [
        "function nextRaiderScoutTarget(e)",
        "e.flightVisitedLanes=[first.lane]",
        "e.telegraphTargetId=replacement.id",
        "e.telegraphTargetId=null",
        "e.windupTargetId=blocker.id",
        "kind:'siege-warning'",
        "kind:'siege-impact'",
        "type==='disruptor'&&tele>0&&e?.telegraphTargetId",
        "type==='armored'&&chargeWind>0&&e?.attackTargetId",
    ]
    for marker in required:
        if marker not in h:
            raise RuntimeError(f"Enemy tactics phase verification missing marker: {marker}")

    report = {
        "version": 5,
        "changes": changes,
        "raider_director": "re-scores unvisited lanes after each scouting orbit; newly planted high-value defenders can enter the remaining route",
        "hushcap_counterplay": "locks a tactical defender during the 1.75s warning; if the target is destroyed, a replacement is selected with a fresh full warning; spore interruption clears the lock",
        "rootmaw_counterplay": "locks the marked blocker, displays the exact 105px splash radius and affected allies, and cancels/re-telegraphs if the marked target disappears",
        "armored_counterplay": "shows a target tether and destination marker during the 0.72s charge warning",
        "balance": "no HP, damage, armor, interval, cost, wave schedule, or enemy speed values changed"
    }
    return h, report
