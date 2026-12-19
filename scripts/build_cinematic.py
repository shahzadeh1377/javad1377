from pathlib import Path
import json
import re
import hashlib

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "standalone(6).html"
OUT_DIR = ROOT / "dist"
OUT = OUT_DIR / "GREEN_DEFENSE_CINEMATIC_TEST.html"

def replace_once(text: str, label: str, old: str, new: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one match, found {count}")
    return text.replace(old, new, 1)

def replace_range(text: str, label: str, start: str, end: str, new: str) -> str:
    a = text.find(start)
    b = text.find(end, a + len(start)) if a >= 0 else -1
    if a < 0 or b <= a:
        raise RuntimeError(f"{label}: source range not found")
    return text[:a] + new + text[b:]

def upgrade(source: str) -> tuple[str, list[str]]:
    h = source
    changes = []

    def once(label, old, new):
        nonlocal h
        h = replace_once(h, label, old, new)
        changes.append(label)

    def span(label, start, end, new):
        nonlocal h
        h = replace_range(h, label, start, end, new)
        changes.append(label)

    # Temporal interpolation between adjacent baked frames.
    span(
        "subframe atlas interpolation in transparent buffer",
        "function drawOne(c,a,clip,time,x,y,w,h,alpha=1){",
        "\\nfunction drawAtlas(",
        """const FRAME_BLEND_BUFFER=document.createElement('canvas');
const POSE_BLEND_BUFFER=document.createElement('canvas');
function sizeBlendBuffer(canvas,w,h){
 const bw=Math.max(1,Math.ceil(Math.abs(w))),bh=Math.max(1,Math.ceil(Math.abs(h)));
 if(canvas.width!==bw)canvas.width=bw;
 if(canvas.height!==bh)canvas.height=bh;
 return {ctx:canvas.getContext('2d',{alpha:true}),width:bw,height:bh};
}
function drawOne(c,a,clip,time,x,y,w,h,alpha=1){
 const row=a.rows[clip]||a.rows.idle;
 const f=row.loop?((((time%row.duration)+row.duration)%row.duration)*FPS):Math.max(0,Math.min(row.frames-1,time*FPS));
 const first=Math.floor(f),mix=f-first,next=row.loop?(first+1)%row.frames:Math.min(row.frames-1,first+1);
 if(mix<=.001||next===first){
  const g=c.globalAlpha;c.globalAlpha=g*alpha;
  c.drawImage(a.canvas,first*a.fw,row.row*a.fh,a.fw,a.fh,x,y,w,h);
  c.globalAlpha=g;
 }else{
  const b=sizeBlendBuffer(FRAME_BLEND_BUFFER,w,h),m=b.ctx;
  m.clearRect(0,0,b.width,b.height);m.globalCompositeOperation='lighter';
  m.globalAlpha=1-mix;
  m.drawImage(a.canvas,first*a.fw,row.row*a.fh,a.fw,a.fh,0,0,w,h);
  m.globalAlpha=mix;
  m.drawImage(a.canvas,next*a.fw,row.row*a.fh,a.fw,a.fh,0,0,w,h);
  m.globalAlpha=1;m.globalCompositeOperation='source-over';
  const g=c.globalAlpha;c.globalAlpha=g*alpha;
  c.drawImage(FRAME_BLEND_BUFFER,0,0,b.width,b.height,x,y,w,h);
  c.globalAlpha=g;
 }
}"""
    )
    span(
        "pose transitions composited offscreen without brightening the background",
        "function drawAtlas(c,a,clip,time,x,y,w,h,actor){",
        "\\nfunction drawBaked(",
        """function drawAtlas(c,a,clip,time,x,y,w,h,actor){
 if(!a)return false;
 const baseAlpha=c.globalAlpha,blend=actor?smooth(Math.max(0,Math.min(1,(actor.rigBlend||0)/.18))):0,prev=actor?.rigPrevClip;
 if(blend>0&&prev&&a.rows[prev]){
  const b=sizeBlendBuffer(POSE_BLEND_BUFFER,w,h),m=b.ctx;
  m.clearRect(0,0,b.width,b.height);m.globalCompositeOperation='lighter';
  m.globalAlpha=blend;drawOne(m,a,prev,actor.rigPrevTime||0,0,0,w,h,1);
  m.globalAlpha=1-blend;drawOne(m,a,clip,time,0,0,w,h,1);
  m.globalAlpha=1;m.globalCompositeOperation='source-over';
  c.globalAlpha=baseAlpha;c.drawImage(POSE_BLEND_BUFFER,0,0,b.width,b.height,x,y,w,h);
  c.globalAlpha=baseAlpha;
 }else drawOne(c,a,clip,time,x,y,w,h,1);
 return true;
}"""
    )
    once("longer pose transition", "actor.rigBlend=.12;actor.rigClip=clip;", "actor.rigBlend=.18;actor.rigClip=clip;")
    once(
        "advance previous clip during blend",
        "function update(actor,clip,time,dt){if(!actor)return;if(!actor.rigClip){actor.rigClip='idle';actor.rigTime=0;actor.rigBlend=0;}if(actor.rigClip!==clip){actor.rigPrevClip=actor.rigClip;actor.rigPrevTime=actor.rigTime||0;actor.rigBlend=.18;actor.rigClip=clip;}else actor.rigBlend=Math.max(0,(actor.rigBlend||0)-dt);actor.rigTime=Math.max(0,time);}",
        "function update(actor,clip,time,dt){if(!actor)return;if(!actor.rigClip){actor.rigClip='idle';actor.rigTime=0;actor.rigBlend=0;}if(actor.rigClip!==clip){actor.rigPrevClip=actor.rigClip;actor.rigPrevTime=actor.rigTime||0;actor.rigBlend=.18;actor.rigClip=clip;}else actor.rigBlend=Math.max(0,(actor.rigBlend||0)-dt);if((actor.rigBlend||0)>0&&actor.rigPrevClip){const prev=CLIPS[actor.rigPrevClip],duration=(prev?.frames||18)/FPS;actor.rigPrevTime=prev?.loop?((actor.rigPrevTime+dt)%duration):Math.min(duration,(actor.rigPrevTime||0)+dt);}actor.rigTime=Math.max(0,time);}"
    )

    # Plants remain visible while their authored death animation plays.
    once(
        "guardian death lifecycle",
        "function destroyDef(d){if(d.dead)return;d.dead=true;addParticles(d.x,d.y,'#a8a27c',18,1);addFloat(d.x,d.y-26,'از بین رفت','#ffc4a8');}",
        """function destroyDef(d){
 if(d.dead||d.dying>0)return;
 d.dead=true;d.dying=.75;d.attackAnim=0;d.attackKind=null;d.muzzleFlash=0;
 addParticles(d.x,d.y,'#a8a27c',18,1);addFloat(d.x,d.y-26,'از بین رفت','#ffc4a8');
 addImpact(d.x,d.y,'root',.72);
}"""
    )
    once(
        "guardian death animation clock",
        """for(const d of state.defenders){
  if(d.dead)continue;
  const disabledAtTickStart=d.disabled>0;
  d.anim+=dt;d.hit=Math.max(0,d.hit-dt);d.impact=Math.max(0,(d.impact||0)-dt);
  d.disabled=Math.max(0,d.disabled-dt);d.buff=1;""",
        """for(const d of state.defenders){
  if(d.dead&&d.dying<=0)continue;
  const disabledAtTickStart=d.disabled>0;
  d.anim+=dt;d.hit=Math.max(0,d.hit-dt);d.impact=Math.max(0,(d.impact||0)-dt);
  if(d.dying>0){
   updateRigAnimation(d,'death',clamp(.75-d.dying,0,.75),dt);
   d.dying=Math.max(0,d.dying-dt);
   continue;
  }
  d.disabled=Math.max(0,d.disabled-dt);d.buff=1;"""
    )
    once("retain dying guardians until clip ends", "state.defenders=state.defenders.filter(d=>!d.dead);", "state.defenders=state.defenders.filter(d=>!d.dead||d.dying>0);")
    once(
        "render guardian death clip",
        """for(const d of state.defenders){if(d.dead)continue;
  drawDefender(d.type,d.x,d.y,d.anim,1,d.disabled>0,d.hp/d.maxHp,d.hit,d.blinking||0,d);
  if((d.muzzleFlash||0)>0&&['thornlance','embercup','mosskeeper'].includes(d.type)){""",
        """for(const d of state.defenders){if(d.dead&&d.dying<=0)continue;
  if(d.dying>0){
   const progress=1-clamp(d.dying/.75,0,1),fade=1-progress*.96,shrink=1-progress*.12;
   ctx.save();ctx.globalAlpha*=fade;ctx.translate(d.x,d.y+progress*12);ctx.scale(shrink,shrink*.86);
   drawDefender(d.type,0,0,d.anim,1,d.disabled>0,d.hp/d.maxHp,d.hit,d.blinking||0,d);
   ctx.restore();
  }else drawDefender(d.type,d.x,d.y,d.anim,1,d.disabled>0,d.hp/d.maxHp,d.hit,d.blinking||0,d);
  if((d.muzzleFlash||0)>0&&['thornlance','embercup','mosskeeper'].includes(d.type)){"""
    )

    # Add a short local hit-stop on projectile impact, while preserving the game clock.
    # A hit interrupts an attack only before its actual contact event.
    once(
        "interrupt uncommitted enemy strike",
        """if(e.dead||e.dying>0)return;const armor=ENEMIES[e.type].armor;const final=amount*(1-armor*(1-clamp(pierce,0,1)));
 e.hp-=final;e.hit=.24;e.recoil=.22;""",
        """if(e.dead||e.dying>0)return;
 if(e.attackKind&&!e.attackHitFired){e.attackAnim=0;e.attackKind=null;e.attackHitFired=true;}
 const armor=ENEMIES[e.type].armor;const final=amount*(1-armor*(1-clamp(pierce,0,1)));
 e.hp-=final;e.hit=.24;e.recoil=.22;e.hitStop=Math.max(e.hitStop||0,(impactData && impactData.critical ? .075 : impactData ? .055 : .025));"""
    )

    # Capture the target once and apply the damage at the animation's strike frame.
    once(
        "enemy strike event resolver",
        """function updateRigAnimation(actor,clip,time,dt){if(window.GreenDefenseRigs)window.GreenDefenseRigs.update(actor,clip,time,dt);}

function sim(dt){""",
        """function updateRigAnimation(actor,clip,time,dt){if(window.GreenDefenseRigs)window.GreenDefenseRigs.update(actor,clip,time,dt);}

function resolveEnemyStrike(e){
 const kind=e.attackKind;
 if(!kind||e.attackHitFired)return;
 const spec=ENEMIES[e.type];
 const target=state.defenders.find(d=>!d.dead&&!(d.dying>0)&&d.id===e.attackTargetId);
 e.attackHitFired=true;e.attackKind=null;
 if(!target)return;
 if(kind==='siege'){
  const primaryDamage=damageDefender(target,spec.damage,'siege');e.impact=.3;
  addImpact(target.x,target.y,'slam',1.4);
  addParticles(target.x,target.y,'#d1a47c',22,1.4);
  addFloat(target.x,target.y-38,'−'+Math.round(primaryDamage),'#ffc08c');
  for(const ally of state.defenders){
   if(ally===target||ally.dead||ally.dying>0)continue;
   const dist=Math.hypot(ally.x-target.x,ally.y-target.y);
   if(dist<=spec.splashRadius){
    const splash=damageDefender(ally,spec.splashDamage,'siege');
    addFloat(ally.x,ally.y-26,'−'+Math.round(splash),'#e2c29f');
    addParticles(ally.x,ally.y,'#c89d78',8,.6);
    if(ally.hp<=0)destroyDef(ally);
   }
  }
  if(target.hp<=0)destroyDef(target);
  retaliateFromBarkshield(e,target,spec);sfx('blast');
 }else{
  const actualDamage=damageDefender(target,spec.damage,'contact');
  addImpact(target.x,target.y,'claw',.8);
  addParticles(target.x,target.y,'#cfb69b',7,.7);
  addFloat(target.x,target.y-25,'−'+Math.round(actualDamage),'#f1d8bd');
  sfx('hit');retaliateFromBarkshield(e,target,spec);
  if(target.hp<=0)destroyDef(target);
 }
}

function sim(dt){"""
    )
    once(
        "enemy impact frame clock",
        "e.hit=Math.max(0,e.hit-dt);e.hitStun=Math.max(0,(e.hitStun||0)-dt);e.knockback=Math.max(0,(e.knockback||0)*Math.exp(-8.5*dt));e.attackAnim=Math.max(0,(e.attackAnim||0)-dt);e.impact=Math.max(0,(e.impact||0)-dt);e.recoil=Math.max(0,(e.recoil||0)-dt);",
        """const attackBefore=e.attackAnim||0;
  e.hit=Math.max(0,e.hit-dt);e.hitStun=Math.max(0,(e.hitStun||0)-dt);e.knockback=Math.max(0,(e.knockback||0)*Math.exp(-8.5*dt));e.attackAnim=Math.max(0,attackBefore-dt);e.impact=Math.max(0,(e.impact||0)-dt);e.recoil=Math.max(0,(e.recoil||0)-dt);
  e.hitStop=Math.max(0,(e.hitStop||0)-dt);
  if(attackBefore>0&&e.attackKind&&!e.attackHitFired){
   const strikeAt=Math.max(.02,(e.attackAnimMax||attackBefore)*.38);
   if(attackBefore>strikeAt&&e.attackAnim<=strikeAt)resolveEnemyStrike(e);
  }"""
    )
    once(
        "heavy enemy strike animation",
        """if(e.windup<=0){
      const primaryDamage=damageDefender(blocker,spec.damage,'siege');e.attackAnim=.56;e.attackAnimMax=.56;e.impact=.3;
      addImpact(blocker.x,blocker.y,'slam',1.4);addParticles(blocker.x,blocker.y,'#d1a47c',22,1.4);addFloat(blocker.x,blocker.y-38,'−'+Math.round(primaryDamage),'#ffc08c');
      for(const ally of state.defenders){
       if(ally===blocker||ally.dead)continue;
       const dist=Math.hypot(ally.x-blocker.x,ally.y-blocker.y);
       if(dist<=spec.splashRadius){const splash=damageDefender(ally,spec.splashDamage,'siege');addFloat(ally.x,ally.y-26,'−'+Math.round(splash),'#e2c29f');addParticles(ally.x,ally.y,'#c89d78',8,.6);if(ally.hp<=0)destroyDef(ally);}
      }
      if(blocker.hp<=0)destroyDef(blocker);retaliateFromBarkshield(e,blocker,spec);e.attack=spec.interval;sfx('blast');
     }""",
        """if(e.windup<=0){
      e.attackAnim=.82;e.attackAnimMax=.82;e.attackHitFired=false;
      e.attackTargetId=blocker.id;e.attackKind='siege';e.attack=spec.interval;
     }"""
    )
    once(
        "normal enemy strike animation",
        """if(e.attack<=0){
     const actualDamage=damageDefender(blocker,spec.damage,'contact');e.attackAnim=.38;e.attackAnimMax=.38;
     addImpact(blocker.x,blocker.y,'claw',.8);addParticles(blocker.x,blocker.y,'#cfb69b',7,.7);addFloat(blocker.x,blocker.y-25,'−'+Math.round(actualDamage),'#f1d8bd');sfx('hit');e.attack=spec.interval;
     retaliateFromBarkshield(e,blocker,spec);if(blocker.hp<=0)destroyDef(blocker);
    }""",
        """if(e.attack<=0){
     const duration=e.type==='armored'?.62:e.type==='raider'?.42:e.type==='disruptor'?.58:.50;
     e.attackAnim=duration;e.attackAnimMax=duration;e.attackHitFired=false;
     e.attackTargetId=blocker.id;e.attackKind='contact';e.attack=spec.interval;
    }"""
    )
    once(
        "hit-stop affects locomotion but not cooldowns",
        "const movementFactor=e.rooted>0||e.hitStun>0?0:slowFactor;",
        "const movementFactor=e.rooted>0||e.hitStun>0||e.hitStop>0?0:slowFactor;"
    )
    once(
        "attack anticipation silhouette",
        """const strike=e&&e.attackAnim>0?Math.sin(clamp(attackProgress,0,1)*Math.PI):0;
 const sizes={walker:[78,78],raider:[86,70],armored:[96,82],disruptor:[76,88],siege:[136,90]};""",
        """const strike=e&&e.attackAnim>0?Math.sin(clamp(attackProgress,0,1)*Math.PI):0;
 const anticipation=e&&e.attackAnim>0?Math.pow(1-clamp(attackProgress/.52,0,1),2):0;
 const followT=e&&e.attackAnim>0?clamp((attackProgress-.58)/.42,0,1):0;
 const followThrough=followT*followT*(3-2*followT);
 const sizes={walker:[78,78],raider:[86,70],armored:[96,82],disruptor:[76,88],siege:[136,90]};"""
    )
    once(
        "attack squash and follow-through",
        """ if(type==='siege'){bob=moving?Math.abs(Math.sin(walkPhase*1.05))*1.55:idle*.7;rot=wind*.06+(moving?gait*.024:idle*.008)+strike*.055;sx=1+wind*.025+strike*.028+hit*.045;sy=1-wind*.035-strike*.022-hit*.06;}
 c.save();""",
        """ if(type==='siege'){bob=moving?Math.abs(Math.sin(walkPhase*1.05))*1.55:idle*.7;rot=wind*.06+(moving?gait*.024:idle*.008)+strike*.055;sx=1+wind*.025+strike*.028+hit*.045;sy=1-wind*.035-strike*.022-hit*.06;}
 sx*=1+anticipation*.045+strike*.028-followThrough*.012;
 sy*=1-anticipation*.055-strike*.025+followThrough*.018;
 rot+= (e?.attackKind==='contact'?1:0)*followThrough*.018*(e?.knockbackDir||-1);
 c.save();"""
    )

    once(
        "distinct guardian idle motion profiles",
        """const breeze=Math.sin(t*.58+phase)*.45+Math.sin(t*.91+phase*1.7)*.18;
 const breathing=1+Math.sin(t*1.20+phase)*.0035;
 const floaty=(type==='mosskeeper'||type==='bloomweaver')?Math.sin(t*.88+phase)*.72:Math.sin(t*.92+phase)*.08;""",
        """const motionProfile={
  dewbell:{tempo:1.04,sway:.38,breath:.0040,hover:.26},
  thornlance:{tempo:.78,sway:.22,breath:.0025,hover:.05},
  embercup:{tempo:1.34,sway:.30,breath:.0046,hover:.10},
  barkshield:{tempo:.62,sway:.16,breath:.0030,hover:.025},
  mosskeeper:{tempo:.86,sway:.55,breath:.0052,hover:.72},
  bloomweaver:{tempo:.94,sway:.48,breath:.0045,hover:.58}
 }[type]||{tempo:1,sway:.3,breath:.0035,hover:.1};
 const breeze=(Math.sin(t*.58*motionProfile.tempo+phase)*.45+Math.sin(t*.91*motionProfile.tempo+phase*1.7)*.18)*motionProfile.sway;
 const breathing=1+Math.sin(t*1.20*motionProfile.tempo+phase)*motionProfile.breath+Math.sin(t*2.1*motionProfile.tempo+phase*.7)*motionProfile.breath*.22;
 const floaty=Math.sin(t*.88*motionProfile.tempo+phase)*motionProfile.hover+Math.sin(t*1.71*motionProfile.tempo+phase*1.4)*motionProfile.hover*.16;"""
    )
    once(
        "guardian impact squash",
        """const sx=scale*breathing*(1+anticipation*.018+strike*.018+impact*.012);
 const sy=scale*(breathing-anticipation*.032+strike*.035-impact*.035);""",
        """const hitEnvelope=hit>0?ease(clamp(hit/.24,0,1)):0;
 const sx=scale*breathing*(1+anticipation*.018+strike*.018+impact*.012+hitEnvelope*.028);
 const sy=scale*(breathing-anticipation*.032+strike*.035-impact*.035-hitEnvelope*.052);"""
    )

    # QA-only access is compiled into this test build and disabled in ordinary launches.
    script_end = h.rfind("</script>")
    close = h.rfind("})();", 0, script_end)
    if script_end < 0 or close < 0:
        raise RuntimeError("Could not locate game IIFE end for QA hook")
    qa_hook = """
if(new URLSearchParams(location.search).get('qa')==='1'){
 window.__GREEN_DEFENSE_QA__=Object.freeze({
  state,sim,spawnEnemy,placeDef,damageEnemy,destroyDef,resetStage,startStage,ENEMIES,DEFENDERS,
  updateRigAnimation,resolveEnemyStrike,
  step(dt){const wasPaused=state.paused;state.paused=false;sim(dt);state.paused=wasPaused;}
 });
}
"""
    h = h[:close] + qa_hook + h[close:]
    changes.append("QA-only deterministic test hook")

    required = [
        "function resolveEnemyStrike(e)",
        "function destroyDef(d){",
        "e.hitStop=Math.max",
        "actor.rigBlend=.18",
        "motionProfile=",
        "actor.rigPrevTime=prev?.loop",
        "window.__GREEN_DEFENSE_QA__",
        "c.globalCompositeOperation='lighter'",
    ]
    for marker in required:
        if marker not in h:
            raise RuntimeError(f"Post-build verification missing marker: {marker}")
    return h, changes

def main():
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)
    original = SOURCE.read_text(encoding="utf-8")
    upgraded, changes = upgrade(original)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(upgraded, encoding="utf-8")
    report = {
        "source": SOURCE.name,
        "output": str(OUT.relative_to(ROOT)),
        "source_bytes": len(original.encode("utf-8")),
        "output_bytes": len(upgraded.encode("utf-8")),
        "source_sha256": hashlib.sha256(original.encode()).hexdigest(),
        "output_sha256": hashlib.sha256(upgraded.encode()).hexdigest(),
        "changes": changes,
        "checks": "static patch markers passed"
    }
    (OUT_DIR / "build-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
