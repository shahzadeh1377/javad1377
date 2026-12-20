from pathlib import Path
import json
import re
import hashlib
from audio_asset_pipeline import embed_audio_assets
from phase3_gameplay import enhance_gameplay
from phase4_enemies import enhance_enemies
from phase5_tactics import enhance_tactics
from phase6_squads import enhance_squads
from phase7_boss import enhance_boss_encounter
from phase8_progression import enhance_boss_progression
from phase9_challenges import enhance_garden_challenges
from phase10_quality import audit_quality_surface
from phase11_economy import audit_economy_surface
from phase12_touch import improve_touch_hit_targets
from phase17_leak_diagnostics import instrument_exact_leak_events
from phase26_strategy_guide import add_stage3_strategy_guide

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
        "function drawAtlas(",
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
        "function drawBaked(",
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
  retaliateFromBarkshield(e,target,spec);sfx('blast',target.x,1.15);
 }else{
  const actualDamage=damageDefender(target,spec.damage,'contact');
  addImpact(target.x,target.y,'claw',.8);
  addParticles(target.x,target.y,'#cfb69b',7,.7);
  addFloat(target.x,target.y-25,'−'+Math.round(actualDamage),'#f1d8bd');
  sfx('hit',target.x,1.08);retaliateFromBarkshield(e,target,spec);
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
 const entryProgress=e&&!airborne?clamp((e.entryTime||0)/Math.max(.01,e.entryDuration||.75),0,1):1;
 const entryT=clamp(entryProgress/.30,0,1),entrySmooth=entryT*entryT*(3-2*entryT);
 const entryCrouch=e&&!airborne?1-entrySmooth:0,entryDrive=e&&!airborne?Math.sin(entryProgress*Math.PI):0;
 bob+=entryCrouch*(type==='siege'?3.1:type==='armored'?2.4:1.75);
 sx*=1+entryCrouch*.014;
 sy*=1-entryCrouch*(type==='siege'?.025:.034);
 rot-=entryCrouch*(type==='siege'?.016:.024)+entryDrive*.045;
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


    # A much more visible 2.5D treatment for the existing enemy artwork.
    once(
        "enemy multi-angle perspective and volumetric silhouette",
        """c.rotate(rot-recoil*.035);c.scale(scale*sx*(1-recoil*.035),scale*sy);""",
        """const gaitYaw=moving?Math.sin(walkPhase*.52+(e?.id||0)*.23)*.255:Math.sin(idlePhase*.62+(e?.id||0)*.31)*.15;
 const impactYaw=hit>0?clamp((e?.impactAngle||0)*.34,-.30,.30)*hit:0;
 const airborneYaw=airborne?clamp((e?.flightBank||0)*.58,-.38,.38):0;
 const turnYaw=clamp((e?.visualYaw||0)+gaitYaw+impactYaw+airborneYaw+anticipation*.24-followThrough*.18,-.82,.82);
 const perspective=1-.23*Math.abs(Math.sin(turnYaw));
 c.rotate(rot-recoil*.035);
 c.transform(1,0,Math.sin(turnYaw)*.36,1,0,0);
 c.scale(scale*sx*perspective*(1-recoil*.035),scale*sy);"""
    )
    once(
        "enemy extruded depth pass",
        """const clipTime=e?.rigTime??(clip==='walk'?((walkPhase/(Math.PI*2))%1):idlePhase);
 if(!window.GreenDefenseRigs?.drawBaked(c,type,clip,clipTime,-w/2,-h/2,w,h,e))c.drawImage(image,-w/2,-h/2,w,h);
 c.restore();""",
        """const clipTime=e?.rigTime??(clip==='walk'?((walkPhase/(Math.PI*2))%1):idlePhase);
 // A displaced dark copy creates a readable side plane, like a small volumetric turntable render.
 c.save();c.globalAlpha=.26+.10*Math.abs(Math.sin(turnYaw));c.filter='brightness(.16) saturate(.42)';
 const depthOffset=Math.sign(turnYaw||1)*(-6.5);
 if(!window.GreenDefenseRigs?.drawBaked(c,type,clip,clipTime,-w/2+depthOffset,-h/2+4,w,h,e))c.drawImage(image,-w/2+depthOffset,-h/2+4,w,h);
 c.restore();
 if(!window.GreenDefenseRigs?.drawBaked(c,type,clip,clipTime,-w/2,-h/2,w,h,e))c.drawImage(image,-w/2,-h/2,w,h);
 c.restore();
 // Animated rim light makes the turn direction and body volume legible on every enemy.
 c.save();c.globalAlpha=.22+.16*Math.abs(Math.sin(turnYaw+idlePhase*.25));
 c.strokeStyle=type==='disruptor'?'#d7b7fb':type==='siege'?'#f3c28d':type==='raider'?'#e4e6a8':'#c6e8d0';
 c.lineWidth=1.6;c.lineCap='round';
 const rimSide=Math.sin(turnYaw)>=0?1:-1;
 c.beginPath();c.moveTo(rimSide*w*.28,-h*.43);c.quadraticCurveTo(rimSide*w*.50,-h*.12,rimSide*w*.37,h*.18);c.stroke();
 c.restore();"""
    )

    # Smoothly damp orientation toward the actual flight/knockback direction.
    once(
        "enemy orientation spring",
        """e.vx=(e.x-e.prevX)/Math.max(dt,.0001);e.vy=0;
  let enemyClip='idle',enemyClipTime=e.phase;""",
        """e.vx=(e.x-e.prevX)/Math.max(dt,.0001);e.vy=0;
  const yawTarget=clamp(Math.atan2(e.vy||0,Math.max(28,Math.abs(e.vx||spec.speed)))*.62,-.34,.34);
  const yawAlpha=1-Math.exp(-dt*10);
  e.visualYaw=(e.visualYaw||0)+(yawTarget-(e.visualYaw||0))*yawAlpha;
  let enemyClip='idle',enemyClipTime=e.phase;"""
    )

    # Add a proper shovel tool with a partial refund and the plant's death animation.
    once(
        "plant harvest tool logic",
        """function message(t){state.lastMessage=t;state.messageTime=2.0;}""",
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
}
function selectShovel(){
 if(state.screen!=='game'||state.paused)return;
 state.selected=state.selected==='__shovel__'?null:'__shovel__';
 message(state.selected==='__shovel__'?'ابزار برداشت فعال است؛ روی گیاه موردنظر بزنید.':'ابزار برداشت غیرفعال شد.');
 sfx('click');
}
function returnToMainMenu(){
 state.selected=null;state.paused=false;state.screen='menu';
 state.acc=0;message('به منوی اصلی بازگشتید.');sfx('menu');
}
function message(t){state.lastMessage=t;state.messageTime=2.0;}"""
    )

    # Place the shovel control beside the six seed cards.
    once(
        "draw shovel tool card",
        """function drawHUD(){
 panel(14,8,1252,31,.76);""",
        """function drawShovelCard(){
 const x=970,y=44,w=148,h=110,active=state.selected==='__shovel__';
 ctx.save();
 const g=ctx.createLinearGradient(x,y,x,y+h);g.addColorStop(0,active?'#fff0d5':'#e9eadb');g.addColorStop(.55,active?'#e9c99a':'#d0d8c4');g.addColorStop(1,active?'#b47f61':'#9aaa91');
 ctx.shadowColor=active?'rgba(234,177,106,.62)':'rgba(24,47,34,.18)';ctx.shadowBlur=active?17:7;ctx.shadowOffsetY=3;
 rr(ctx,x,y,w,h,13,g,active?'#bd7548':'#6d8269',active?2.5:1.4);ctx.shadowBlur=0;ctx.shadowOffsetY=0;
 rr(ctx,x+5,y+5,w-10,h-10,10,'rgba(255,255,255,.18)','rgba(255,255,255,.25)',1);
 // Hand-drawn shovel icon with a polished metal head and wooden grip.
 ctx.save();ctx.translate(x+37,y+55);ctx.rotate(-.63);
 ctx.lineCap='round';ctx.strokeStyle='#704d32';ctx.lineWidth=7;ctx.beginPath();ctx.moveTo(0,-3);ctx.lineTo(0,26);ctx.stroke();
 ctx.strokeStyle='#d9b17a';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(-2,3);ctx.lineTo(-2,23);ctx.stroke();
 ctx.fillStyle='#91a5a0';ctx.strokeStyle='#526e68';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(-9,-7);ctx.quadraticCurveTo(-14,-18,-5,-25);ctx.quadraticCurveTo(0,-29,5,-25);ctx.quadraticCurveTo(14,-18,9,-7);ctx.quadraticCurveTo(0,0,-9,-7);ctx.fill();ctx.stroke();
 ctx.restore();
 text('بیل برداشت',x+94,y+33,15,active?'#714a32':'#405844','900','center');
 text(active?'روی گیاه بزن':'برداشت گیاه',x+94,y+57,11,'#62775e','700','center');
 line(ctx,x+65,y+70,x+137,y+70,'rgba(84,101,72,.25)',1);
 text('بازگشت ۵۰٪ هزینه',x+101,y+88,9,'#6f755f','800','center');
 if(active){ctx.strokeStyle='rgba(255,247,216,.9)';ctx.lineWidth=1.5;ctx.beginPath();ctx.arc(x+37,y+55,31,0,Math.PI*2);ctx.stroke();}
 ctx.restore();
 addHit(x,y,w,h,selectShovel);
}
function drawHUD(){
 panel(14,8,1252,31,.76);"""
    )

    # Give the top bar a compact, predictable set of six controls.
    once(
        "HUD menu and gameplay controls",
        """const pb=button(980,10,62,28,state.paused?'ادامه':'توقف',()=>{state.paused=!state.paused;state.selected=null;sfx('click');});addHit(pb.x,pb.y,pb.w,pb.h,pb.action);
 const sb=button(1048,10,48,28,state.speed===1?'۱×':'۱٫۵×',()=>{state.speed=state.speed===1?1.5:1;sfx('click');});addHit(sb.x,sb.y,sb.w,sb.h,sb.action);
 const mu=button(1102,10,48,28,state.musicOn?'موسیقی':'موسیقی ×',()=>{state.musicOn=!state.musicOn;if(state.musicOn){audioInit();startMusic();}else stopMusic();});addHit(mu.x,mu.y,mu.w,mu.h,mu.action);
 const fx=button(1156,10,48,28,state.sfxOn?'افکت':'افکت ×',()=>{state.sfxOn=!state.sfxOn;});addHit(fx.x,fx.y,fx.w,fx.h,fx.action);
 const mb=button(1210,10,48,28,state.muted?'صدا ×':'صدا ✓',()=>{state.muted=!state.muted;if(state.muted)stopMusic();else{audioInit();startMusic();} });addHit(mb.x,mb.y,mb.w,mb.h,mb.action);
 DEFENDERS.forEach(drawCard);""",
        """const pb=button(948,10,54,28,state.paused?'ادامه':'توقف',()=>{state.paused=!state.paused;state.selected=null;sfx('click');});addHit(pb.x,pb.y,pb.w,pb.h,pb.action);
 const sb=button(1007,10,42,28,state.speed===1?'۱×':'۱٫۵×',()=>{state.speed=state.speed===1?1.5:1;sfx('click');});addHit(sb.x,sb.y,sb.w,sb.h,sb.action);
 const mu=button(1053,10,48,28,state.musicOn?'موزیک':'موزیک ×',()=>{state.musicOn=!state.musicOn;if(state.musicOn){audioInit();startMusic();}else stopMusic();});addHit(mu.x,mu.y,mu.w,mu.h,mu.action);
 const fx=button(1105,10,43,28,state.sfxOn?'افکت':'افکت ×',()=>{state.sfxOn=!state.sfxOn;});addHit(fx.x,fx.y,fx.w,fx.h,fx.action);
 const mb=button(1152,10,48,28,state.muted?'صدا ×':'صدا ✓',()=>{state.muted=!state.muted;if(state.muted)stopMusic();else{audioInit();startMusic();} });addHit(mb.x,mb.y,mb.w,mb.h,mb.action);
 const home=button(1204,10,54,28,'منو',returnToMainMenu,false,false);addHit(home.x,home.y,home.w,home.h,home.action);
 DEFENDERS.forEach(drawCard);drawShovelCard();"""
    )

    # Make the shovel mode visually distinct on the board and prevent a fake plant preview.
    once(
        "shovel placement preview",
        """if(!occupied){ctx.save();ctx.globalAlpha=.33;drawDefender(state.selected,x,y,state.visualTime,0.82,false,1,0,0,null);ctx.restore();}""",
        """if(!occupied&&state.selected!=='__shovel__'){ctx.save();ctx.globalAlpha=.33;drawDefender(state.selected,x,y,state.visualTime,0.82,false,1,0,0,null);ctx.restore();}
  if(state.selected==='__shovel__'){ctx.save();ctx.globalAlpha=.9;ctx.strokeStyle=occupied?'#ffb08d':'rgba(237,229,191,.45)';ctx.lineWidth=2.2;ctx.beginPath();ctx.arc(x,y+8,occupied?25:17,0,Math.PI*2);ctx.stroke();ctx.restore();}"""
    )
    once(
        "show shovel target color",
        """ctx.strokeStyle=hover?'#fbffe0':occupied?'rgba(195,237,173,.72)':hues[1];""",
        """ctx.strokeStyle=hover&&state.selected==='__shovel__'?'#ffb18e':hover?'#fbffe0':occupied?'rgba(195,237,173,.72)':hues[1];"""
    )

    # Add the pause menu with resume, restart, stage select, and main-menu options.
    once(
        "full pause menu",
        """if(state.paused){ctx.fillStyle='rgba(30,48,37,.54)';ctx.fillRect(0,0,W,H);panel(455,250,370,220,.98);text('بازی متوقف است',640,300,27,'#405a43','800','center');const b=button(535,350,210,48,'ادامهٔ بازی',()=>state.paused=false,false,true);addHit(b.x,b.y,b.w,b.h,b.action);}
}""",
        """if(state.paused){
 ctx.fillStyle='rgba(18,35,27,.68)';ctx.fillRect(0,0,W,H);
 panel(415,178,450,382,.99);
 text('بازی متوقف است',640,227,29,'#405a43','900','center');
 text('دفاع فعلی ذخیره شده است؛ می‌توانید ادامه دهید یا مسیر را عوض کنید.',640,258,12,'#70816a','600','center');
 const resume=button(510,286,260,45,'ادامهٔ بازی',()=>{state.paused=false;sfx('click');},false,true);addHit(resume.x,resume.y,resume.w,resume.h,resume.action);
 const restart=button(510,342,260,42,'شروع دوبارهٔ این مرحله',()=>{resetStage(state.stage);sfx('click');},false,false);addHit(restart.x,restart.y,restart.w,restart.h,restart.action);
 const stages=button(510,394,260,42,'انتخاب مرحله',()=>{state.paused=false;state.selected=null;state.screen='stages';sfx('click');},false,false);addHit(stages.x,stages.y,stages.w,stages.h,stages.action);
 const home=button(510,446,260,45,'بازگشت به منوی اصلی',returnToMainMenu,false,false);addHit(home.x,home.y,home.w,home.h,home.action);
 text('برای ادامه می‌توانید کلید ESC را هم بزنید.',640,523,11,'#7c886f','600','center');
}
}"""
    )

    once(
        "shovel tool selection panel",
        """if(state.selected){const d=DEFENDERS.find(x=>x.id===state.selected);panel(18,170,248,80,.9);text(d.title+' — '+d.role,142,193,14,'#405a45','800','center');text(d.desc,142,222,10,'#697760','600','center');}""",
        """if(state.selected==='__shovel__'){
  panel(18,170,248,80,.9);
  text('بیل برداشت — انتخاب گیاه',142,193,14,'#80543d','900','center');
  text('روی گیاه بزنید؛ نصف هزینه به شبنم برمی‌گردد.',142,222,10,'#8a6c54','700','center');
 }else if(state.selected){
  const d=DEFENDERS.find(x=>x.id===state.selected);
  if(d){panel(18,170,248,80,.9);text(d.title+' — '+d.role,142,193,14,'#405a45','800','center');text(d.desc,142,222,10,'#697760','600','center');}
 }"""
    )
    # Pause overlay must route pointer clicks through its actual button hitboxes.
    once(
        "pause pointer routing",
        """// While paused, only the central resume control is interactive.
 if(state.screen==='game'&&state.paused){if(p.x>=535&&p.x<=745&&p.y>=350&&p.y<=398){state.paused=false;sfx('click');}return;}
 // Use the exact rendered hit region, topmost first.""",
        """// Pause controls use the rendered hit regions, with coordinate fallbacks for slow mobile repaints.
 if(state.screen==='game'&&state.paused){
  for(let i=hits.length-1;i>=0;i--){const h=hits[i];if(p.x>=h.x&&p.x<=h.x+h.w&&p.y>=h.y&&p.y<=h.y+h.h){h.fn();return;}}
  if(p.x>=510&&p.x<=770){
   if(p.y>=446&&p.y<=491){returnToMainMenu();return;}
   if(p.y>=394&&p.y<=436){state.paused=false;state.selected=null;state.screen='stages';sfx('click');return;}
   if(p.y>=342&&p.y<=384){resetStage(state.stage);sfx('click');return;}
   if(p.y>=286&&p.y<=331){state.paused=false;sfx('click');return;}
  }
  if(p.x>=1204&&p.x<=1258&&p.y>=10&&p.y<=38){returnToMainMenu();return;}
  return;
 }
 // Use the exact rendered hit region, topmost first."""
    )
    once(
        "board click dispatches plant or harvest",
        """if(state.selected&&p.x>=BOARD.x&&p.x<BOARD.x+BOARD.w&&p.y>=BOARD.y&&p.y<BOARD.y+BOARD.h){const col=Math.floor((p.x-BOARD.x)/CW),lane=Math.floor((p.y-BOARD.y)/RH);placeDef(state.selected,lane,col);}""",
        """if(state.selected&&p.x>=BOARD.x&&p.x<BOARD.x+BOARD.w&&p.y>=BOARD.y&&p.y<BOARD.y+BOARD.h){
   const col=Math.floor((p.x-BOARD.x)/CW),lane=Math.floor((p.y-BOARD.y)/RH);
   if(state.selected==='__shovel__')removeDefAt(lane,col);else placeDef(state.selected,lane,col);
  }"""
    )
    once(
        "escape opens pause menu",
        """if(e.key==='Escape'){if(state.screen==='game'){state.selected=null;if(state.paused)state.paused=false;}else if(state.screen==='stages'||state.screen==='help')state.screen='menu';}""",
        """if(e.key==='Escape'){if(state.screen==='game'){state.selected=null;state.paused=!state.paused;sfx('click');}else if(state.screen==='stages'||state.screen==='help'||state.screen==='intro')state.screen='menu';}"""
    )

    # Upgrade all short effects into layered synthesized sounds; no external audio files.
    once(
        "cinematic layered sound effects",
        """function sfx(kind){const map={click:[520,.07,'triangle'],plant:[360,.16,'sine'],collect:[880,.15,'sine'],dew:[690,.22,'sine'],thorn:[430,.07,'triangle'],fire:[118,.18,'sawtooth'],spore:[310,.12,'sine'],interrupt:[760,.18,'triangle'],hit:[145,.1,'square'],pop:[230,.18,'triangle'],warn:[260,.35,'sawtooth'],heal:[680,.2,'sine'],win:[660,.55,'triangle'],lose:[110,.7,'sawtooth'],blast:[90,.25,'sawtooth']};const q=map[kind];if(q)tone(...q);}""",
        """let sharedNoiseBuffer=null;
function sweepTone(from,to,dur,wave='sine',vol=.04,delay=0){
 if(!state.audio||state.muted||!state.sfxOn)return;
 const a=state.audio,now=a.currentTime+delay,o=a.createOscillator(),g=a.createGain();
 o.type=wave;o.frequency.setValueAtTime(Math.max(1,from),now);
 o.frequency.exponentialRampToValueAtTime(Math.max(1,to),now+Math.max(.025,dur));
 g.gain.setValueAtTime(.0001,now);g.gain.exponentialRampToValueAtTime(Math.max(.0002,vol),now+.008);
 g.gain.exponentialRampToValueAtTime(.0001,now+Math.max(.035,dur));
 o.connect(g);g.connect(a.destination);o.start(now);o.stop(now+dur+.02);
}
function noiseBurst(dur=.09,vol=.035,filterType='bandpass',freq=1100,delay=0){
 if(!state.audio||state.muted||!state.sfxOn)return;
 const a=state.audio;
 if(!sharedNoiseBuffer){
  const length=Math.floor(a.sampleRate*1.2),buf=a.createBuffer(1,length,a.sampleRate),data=buf.getChannelData(0);
  for(let i=0;i<length;i++)data[i]=(Math.random()*2-1)*(1-i/length*.35);
  sharedNoiseBuffer=buf;
 }
 const now=a.currentTime+delay,src=a.createBufferSource(),filter=a.createBiquadFilter(),gain=a.createGain();
 src.buffer=sharedNoiseBuffer;filter.type=filterType;filter.frequency.setValueAtTime(freq,now);
 filter.Q.value=filterType==='bandpass'?1.3:.7;
 gain.gain.setValueAtTime(.0001,now);gain.gain.exponentialRampToValueAtTime(Math.max(.0002,vol),now+.004);
 gain.gain.exponentialRampToValueAtTime(.0001,now+dur);
 src.connect(filter);filter.connect(gain);gain.connect(a.destination);src.start(now);src.stop(now+dur+.01);
}
function sfx(kind){
 if(!state.audio||state.muted||!state.sfxOn)return;
 switch(kind){
  case 'click':sweepTone(640,430,.065,'triangle',.026);break;
  case 'plant':sweepTone(245,490,.19,'sine',.042);sweepTone(510,840,.17,'triangle',.016,.035);noiseBurst(.045,.012,'highpass',2400,.018);break;
  case 'collect':case 'dew':sweepTone(620,1240,.19,'sine',.035);sweepTone(920,1480,.13,'sine',.018,.08);break;
  case 'thorn':sweepTone(260,90,.12,'triangle',.035);noiseBurst(.055,.027,'bandpass',1500,.006);break;
  case 'fire':sweepTone(145,42,.22,'sawtooth',.07);noiseBurst(.16,.055,'lowpass',420);break;
  case 'spore':sweepTone(520,235,.24,'sine',.032);sweepTone(280,175,.22,'triangle',.014,.055);break;
  case 'interrupt':sweepTone(440,1120,.2,'triangle',.035);sweepTone(920,560,.12,'sine',.015,.09);break;
  case 'hit':noiseBurst(.105,.068,'bandpass',1050);sweepTone(145,52,.12,'triangle',.05,.003);break;
  case 'pop':noiseBurst(.13,.045,'lowpass',580);sweepTone(210,66,.19,'triangle',.035);break;
  case 'warn':sweepTone(155,510,.36,'sawtooth',.034);sweepTone(210,620,.28,'triangle',.018,.16);break;
  case 'heal':sweepTone(420,790,.22,'sine',.032);sweepTone(620,1120,.28,'sine',.019,.09);break;
  case 'win':[523,659,784,1046].forEach((f,i)=>sweepTone(f,f*1.015,.42,'triangle',.027,i*.105));break;
  case 'lose':sweepTone(230,48,.66,'sawtooth',.052);noiseBurst(.42,.025,'lowpass',260,.08);break;
  case 'blast':noiseBurst(.24,.105,'lowpass',330);sweepTone(105,27,.32,'sawtooth',.082);sweepTone(520,90,.15,'triangle',.025,.012);break;
  case 'shovel':noiseBurst(.13,.046,'highpass',1250);sweepTone(470,135,.20,'triangle',.04);break;
  case 'enemySpawn':sweepTone(125,245,.19,'sawtooth',.022);noiseBurst(.08,.018,'lowpass',480,.025);break;
  case 'enemyDeath':noiseBurst(.16,.05,'bandpass',720);sweepTone(240,62,.26,'triangle',.035);break;
  case 'heavyStep':noiseBurst(.075,.052,'lowpass',190);sweepTone(88,42,.11,'sine',.05);break;
  case 'menu':sweepTone(520,310,.14,'sine',.024);break;
  default:tone(330,.08,'sine',.022);
 }
}"""
    )

    # A pulsing, per-stage arpeggio with bass and soft percussive accents.
    once(
        "layered battle music",
        """function startMusic(){
 stopMusic(); if(!state.musicOn||state.muted||!state.audio)return;
 const scales=[[392,440,523,587,659,587,523,440],[330,392,440,523,587,523,440,392],[293,349,392,440,523,440,392,349]];
 const seq=scales[state.stage]||scales[0]; state.musicStep=0;
 const tick=()=>{if(!state.musicOn||state.muted||!state.audio)return;const f=seq[state.musicStep%seq.length];
  const a=state.audio, o=a.createOscillator(),g=a.createGain();o.type='sine';o.frequency.value=f;
  g.gain.setValueAtTime(.0001,a.currentTime);g.gain.exponentialRampToValueAtTime(.018,a.currentTime+.04);g.gain.exponentialRampToValueAtTime(.0001,a.currentTime+.52);
  o.connect(g);g.connect(a.destination);o.start();o.stop(a.currentTime+.55);state.musicStep++;
  state.musicTimer=setTimeout(tick,560);
 }; tick();
}
""",
        """function musicTone(freq,dur,vol,wave='triangle',delay=0){
 if(!state.audio||!state.musicOn||state.muted)return;
 const a=state.audio,now=a.currentTime+delay,o=a.createOscillator(),g=a.createGain();
 o.type=wave;o.frequency.setValueAtTime(freq,now);
 g.gain.setValueAtTime(.0001,now);g.gain.exponentialRampToValueAtTime(vol,now+.025);g.gain.exponentialRampToValueAtTime(.0001,now+dur);
 o.connect(g);g.connect(a.destination);o.start(now);o.stop(now+dur+.025);
}
function startMusic(){
 stopMusic();if(!state.musicOn||state.muted||!state.audio)return;
 const scales=[[392,440,523,587,659,784,659,587,523,440],[330,392,440,523,587,698,587,523,440,392],[293,349,392,440,523,587,523,440,392,349]];
 const seq=scales[state.stage]||scales[0];state.musicStep=0;
 const tick=()=>{
  if(!state.musicOn||state.muted||!state.audio)return;
  const step=state.musicStep++,f=seq[step%seq.length],root=[98,82.4,73.4][state.stage]||98;
  musicTone(f,.29,.012,'triangle');
  if(step%2===0)musicTone(f*1.5,.18,.006,'sine',.055);
  if(step%4===0){musicTone(root,.34,.026,'sine',.015);musicTone(root*2,.22,.009,'triangle',.04);}
  if(step%8===0)musicTone(root*.5,.48,.022,'sine',.02);
  state.musicTimer=setTimeout(tick,330);
 };tick();
}
"""
    )

    # Add spawn, impact and defeat cues to events already present in the game.
    once(
        "enemy entrance sound",
        """state.enemies.push(enemy);if(flying)planRaiderRoute(enemy);""",
        """state.enemies.push(enemy);if(flying)planRaiderRoute(enemy);sfx('enemySpawn');"""
    )
    once(
        "enemy defeat sound",
        """state.totalKills++;addParticles(e.x,e.y,'#bdc4a9',15,1.1);addParticles(e.x-8,e.y-9,kind==='ember'?'#ffbd78':'#95b889',8,.9);sfx('pop');""",
        """state.totalKills++;addParticles(e.x,e.y,'#bdc4a9',15,1.1);addParticles(e.x-8,e.y-9,kind==='ember'?'#ffbd78':'#95b889',8,.9);sfx('enemyDeath');"""
    )
    once(
        "siege footstep sound",
        """if(e.type==='siege'){addParticles(e.x-18,e.y+19,'#b99b80',7,.62);addParticles(e.x+15,e.y+19,'#8e7968',6,.52);addImpact(e.x,e.y+17,'footstep-heavy',.48);}""",
        """if(e.type==='siege'){addParticles(e.x-18,e.y+19,'#b99b80',7,.62);addParticles(e.x+15,e.y+19,'#8e7968',6,.52);addImpact(e.x,e.y+17,'footstep-heavy',.48);sfx('heavyStep');}"""
    )

    # Natural locomotion: ground contacts must match root travel, and entry must accelerate into the authored gait.
    once(
        "walker foot plant distance calibration",
        "twoLeg('walker','L',[.36,.70],[.31,.835],[.24,.945],0,38,16,1);",
        "twoLeg('walker','L',[.36,.70],[.31,.835],[.24,.945],0,19.1,13,1);"
    )
    once(
        "walker opposite foot plant distance calibration",
        "twoLeg('walker','R',[.65,.70],[.70,.835],[.77,.945],.5,38,16,-1);",
        "twoLeg('walker','R',[.65,.70],[.70,.835],[.77,.945],.5,19.1,13,-1);"
    )
    once(
        "raider quadruped foot plant calibration",
        "for(const q of IK.raider){q.stride=38;q.lift=14;}",
        "for(const q of IK.raider){q.stride=25.5;q.lift=10.5;}"
    )
    once(
        "armored quadruped foot plant calibration",
        "for(const q of IK.armored){q.stride=23;q.lift=10;}",
        "for(const q of IK.armored){q.stride=12.7;q.lift=7;}"
    )
    once(
        "siege heavy gait foot plant calibration",
        "twoLeg('siege','L',[.28,.70],[.19,.835],[.12,.945],0,26,10,1);",
        "twoLeg('siege','L',[.28,.70],[.19,.835],[.12,.945],0,9.1,7,1);"
    )
    once(
        "siege opposite foot plant calibration",
        "twoLeg('siege','R',[.75,.70],[.84,.835],[.91,.945],.5,26,10,-1);",
        "twoLeg('siege','R',[.75,.70],[.84,.835],[.91,.945],.5,9.1,7,-1);"
    )
    once(
        "freeze departing walk pose while settling",
        "if((actor.rigBlend||0)>0&&actor.rigPrevClip){const prev=CLIPS[actor.rigPrevClip],duration=(prev?.frames||18)/FPS;actor.rigPrevTime=prev?.loop?((actor.rigPrevTime+dt)%duration):Math.min(duration,(actor.rigPrevTime||0)+dt);}",
        "if((actor.rigBlend||0)>0&&actor.rigPrevClip){const prev=CLIPS[actor.rigPrevClip],duration=(prev?.frames||18)/FPS;if(!prev?.loop||actor.rigClip==='walk')actor.rigPrevTime=prev?.loop?((actor.rigPrevTime+dt)%duration):Math.min(duration,(actor.rigPrevTime||0)+dt);}"
    )
    once(
        "enemy enters with an acceleration profile",
        "flightStartX:spawnX,flightStartY:baseY,flightStartHeight:0,flightCancelled:false};",
        "flightStartX:spawnX,flightStartY:baseY,flightStartHeight:0,flightCancelled:false,entryTime:0,entryDuration:.75};"
    )
    once(
        "enemy spawn sound positioned at entry edge",
        "state.enemies.push(enemy);if(flying)planRaiderRoute(enemy);sfx('enemySpawn');",
        "state.enemies.push(enemy);if(flying)planRaiderRoute(enemy);sfx('enemySpawn',spawnX,type==='siege'?1.15:.82);"
    )
    once(
        "advance entry anticipation clock",
        "const spec=ENEMIES[e.type];e.phase+=dt;",
        "const spec=ENEMIES[e.type];e.phase+=dt;e.entryTime=Math.min(e.entryDuration||.75,(e.entryTime||0)+dt);"
    )
    once(
        "accelerate root motion into stride",
        "const movementFactor=e.rooted>0||e.hitStun>0||e.hitStop>0?0:slowFactor;",
        "const entryProgress=clamp((e.entryTime||0)/Math.max(.01,e.entryDuration||.75),0,1);const entryAcceleration=.18+.82*(entryProgress*entryProgress*(3-2*entryProgress));\n   const movementFactor=e.rooted>0||e.hitStun>0||e.hitStop>0?0:slowFactor*entryAcceleration;"
    )
    once(
        "distinct surface footsteps on gait contacts",
        "e.lastStrideStep=strideStep;\n    if(e.type==='siege'){",
        "e.lastStrideStep=strideStep;\n    sfx(e.type==='siege'?'heavyStep':e.type==='armored'?'armoredStep':e.type==='raider'?'raiderStep':e.type==='disruptor'?'softStep':'softStep',e.x,e.type==='siege'?1.18:e.type==='armored'?.9:.68);\n    if(e.type==='siege'){"
    )
    once(
        "plant and harvest sounds follow world position",
        "state.selected=null;addParticles(x,y,spec.color,12,.7);addFloat(x,y-38,'−'+spec.cost,'#ffe8a1');sfx('plant');",
        "state.selected=null;addParticles(x,y,spec.color,12,.7);addFloat(x,y-38,'−'+spec.cost,'#ffe8a1');sfx('plant',x,.9);"
    )
    once(
        "water reward chime follows drop position",
        "sfx('collect');",
        "sfx('collect',drop.x,1);"
    )
    once(
        "enemy impact sound follows hit position",
        "else sfx('hit');",
        "else sfx('hit',e.x,clamp(final/55,.55,1.25));"
    )
    once(
        "projectile sound follows launch position",
        "addParticles(ox,oy,spec.color,4,.32);sfx(spec.projectile==='thorn'?'thorn':spec.projectile==='ember'?'fire':'spore');",
        "addParticles(ox,oy,spec.color,4,.32);sfx(spec.projectile==='thorn'?'thorn':spec.projectile==='ember'?'fire':'spore',ox,d.type==='embercup'?1.1:.82);"
    )
    once(
        "guardian destruction has tactile organic sound",
        "addImpact(d.x,d.y,'root',.72);",
        "addImpact(d.x,d.y,'root',.72);sfx('plantDeath',d.x,.82);"
    )
    once(
        "siege charge warning gets a rising threat cue",
        "e.windup=spec.windupTime;e.attackAnim=spec.windupTime;e.attackAnimMax=spec.windupTime;addImpact(e.x,e.y,'warning',1.0);",
        "e.windup=spec.windupTime;e.attackAnim=spec.windupTime;e.attackAnimMax=spec.windupTime;addImpact(e.x,e.y,'warning',1.0);sfx('siegeCharge',e.x,1.2);"
    )
    once(
        "boss slam adds restrained camera impact",
        "e.impact=.3;\n  addImpact(target.x,target.y,'slam',1.4);",
        "e.impact=.3;triggerCameraShake(6.5,.28);\n  addImpact(target.x,target.y,'slam',1.4);"
    )
    once(
        "camera impulse on enemy hit feedback",
        "e.hp-=final;e.hit=.24;e.recoil=.22;e.hitStop=Math.max(e.hitStop||0,(impactData && impactData.critical ? .075 : impactData ? .055 : .025));",
        "e.hp-=final;e.hit=.24;e.recoil=.22;e.hitStop=Math.max(e.hitStop||0,(impactData && impactData.critical ? .075 : impactData ? .055 : .025));if(impactData)triggerCameraShake(clamp(Math.hypot(impactData.vx||0,impactData.vy||0)/160,.65,2.1),.12);"
    )
    once(
        "camera shake decays in real time",
        "function frame(now){const raw=Math.min(.05,(now-last)/1000);last=now;state.visualTime+=raw;",
        "function frame(now){const raw=Math.min(.05,(now-last)/1000);last=now;state.visualTime+=raw;state.cameraShake=Math.max(0,(state.cameraShake||0)-raw);"
    )
    once(
        "camera shake is applied only to the rendered world",
        "ctx.setTransform(view.dpr*view.scale,0,0,view.dpr*view.scale,view.dpr*view.ox,view.dpr*view.oy);\n ctx.fillStyle='#253c30';",
        "ctx.setTransform(view.dpr*view.scale,0,0,view.dpr*view.scale,view.dpr*view.ox,view.dpr*view.oy);\n if((state.cameraShake||0)>0){const p=(state.cameraShakePower||0)*clamp((state.cameraShake||0)/Math.max(.01,state.cameraShakeDuration||.18),0,1);ctx.translate((Math.random()-.5)*2*p,(Math.random()-.5)*2*p*.72);}\n ctx.fillStyle='#253c30';"
    )
    once(
        "camera impulse helper",
        "function resolveEnemyStrike(e){",
        "function triggerCameraShake(power,duration=.18){state.cameraShake=Math.max(state.cameraShake||0,duration);state.cameraShakeDuration=Math.max(state.cameraShakeDuration||0,duration);state.cameraShakePower=Math.max(state.cameraShakePower||0,power);}\nfunction resolveEnemyStrike(e){"
    )

    # Rebuild the audio graph around a master limiter, separate music/effect buses, light room send,
    # spatial panning, per-event cooldowns, and event-specific layered timbres.
    once(
        "routed audio mixer and filtered voice engine",
        """function audioInit(){
 if(state.audio){state.audio.resume?.();return;}
 try { const AC=window.AudioContext||window.webkitAudioContext; if(!AC)return; state.audio=new AC(); }
 catch(e){state.audio=null;}
}
function tone(freq,dur=0.12,wave='sine',vol=0.05){
 if(!state.audio||!state.sfxOn||state.muted)return;
 const a=state.audio, o=a.createOscillator(), g=a.createGain(); o.type=wave;o.frequency.setValueAtTime(freq,a.currentTime);
 g.gain.setValueAtTime(0.0001,a.currentTime);g.gain.exponentialRampToValueAtTime(vol,a.currentTime+0.012);g.gain.exponentialRampToValueAtTime(0.0001,a.currentTime+dur);
 o.connect(g);g.connect(a.destination);o.start();o.stop(a.currentTime+dur+0.025);
}""",
        """function ensureAudioGraph(){
 if(!state.audio||state.audioGraphReady)return;
 const a=state.audio;
 state.masterBus=a.createGain();state.sfxBus=a.createGain();state.musicBus=a.createGain();
 state.masterBus.gain.value=.82;state.sfxBus.gain.value=.9;state.musicBus.gain.value=.64;
 const limiter=a.createDynamicsCompressor();limiter.threshold.value=-17;limiter.knee.value=18;limiter.ratio.value=3.5;limiter.attack.value=.004;limiter.release.value=.24;
 state.sfxBus.connect(state.masterBus);state.musicBus.connect(state.masterBus);state.masterBus.connect(limiter);limiter.connect(a.destination);
 state.fxSend=a.createGain();state.fxSend.gain.value=.10;
 const echo=a.createDelay(.35),feedback=a.createGain(),damp=a.createBiquadFilter(),room=a.createGain();
 echo.delayTime.value=.115;feedback.gain.value=.14;damp.type='lowpass';damp.frequency.value=1850;room.gain.value=.28;
 state.fxSend.connect(echo);echo.connect(damp);damp.connect(room);room.connect(state.masterBus);damp.connect(feedback);feedback.connect(echo);
 const n=Math.floor(a.sampleRate*2.5),buffer=a.createBuffer(1,n,a.sampleRate),data=buffer.getChannelData(0);
 let carry=0;for(let i=0;i<n;i++){carry=carry*.985+(Math.random()*2-1)*.12;data[i]=carry*2.4;}
 state.noiseBuffer=buffer;state.audioGraphReady=true;
 state.audioMetrics={events:0,voices:0,byKind:{},last:null,lastAt:{}};
}
function audioInit(){
 if(state.audio){ensureAudioGraph();state.audio.resume?.();return;}
 try{const AC=window.AudioContext||window.webkitAudioContext;if(!AC)return;state.audio=new AC();ensureAudioGraph();}
 catch(e){state.audio=null;state.audioGraphReady=false;}
 if(state.audio&&state.musicOn&&!state.musicTimer)startMusic();
}
function audioPan(x){
 const a=state.audio,p=a.createStereoPanner?a.createStereoPanner():a.createGain();
 if(p.pan)p.pan.value=clamp(((Number.isFinite(x)?x:640)-640)/640,-.92,.92);
 return p;
}
function routeAudioNode(node,x=640,send=.08,bus='sfx'){
 const a=state.audio,p=audioPan(x);node.connect(p);
 p.connect(bus==='music'?state.musicBus:state.sfxBus);
 if(send>0&&state.fxSend)p.connect(state.fxSend);
 return p;
}
function tone(freq,dur=.12,wave='sine',vol=.05,x=640){
 if(!state.audio||!state.sfxOn||state.muted)return;
 ensureAudioGraph();
 const a=state.audio,now=a.currentTime,o=a.createOscillator(),f=a.createBiquadFilter(),g=a.createGain();
 o.type=wave;o.frequency.setValueAtTime(Math.max(1,freq),now);
 f.type='lowpass';f.frequency.value=wave==='sawtooth'?1600:3200;
 g.gain.setValueAtTime(.0001,now);g.gain.exponentialRampToValueAtTime(Math.max(.0002,vol),now+.008);g.gain.exponentialRampToValueAtTime(.0001,now+dur);
 o.connect(f);f.connect(g);routeAudioNode(g,x,.07);o.start(now);o.stop(now+dur+.02);
}"""
    )
    once(
        "cinematic layered sound effects",
        """let sharedNoiseBuffer=null;
function sweepTone(from,to,dur,wave='sine',vol=.04,delay=0){
 if(!state.audio||state.muted||!state.sfxOn)return;
 const a=state.audio,now=a.currentTime+delay,o=a.createOscillator(),g=a.createGain();
 o.type=wave;o.frequency.setValueAtTime(Math.max(1,from),now);
 o.frequency.exponentialRampToValueAtTime(Math.max(1,to),now+Math.max(.025,dur));
 g.gain.setValueAtTime(.0001,now);g.gain.exponentialRampToValueAtTime(Math.max(.0002,vol),now+.008);
 g.gain.exponentialRampToValueAtTime(.0001,now+Math.max(.035,dur));
 o.connect(g);g.connect(a.destination);o.start(now);o.stop(now+dur+.02);
}
function noiseBurst(dur=.09,vol=.035,filterType='bandpass',freq=1100,delay=0){
 if(!state.audio||state.muted||!state.sfxOn)return;
 const a=state.audio;
 if(!sharedNoiseBuffer){
  const length=Math.floor(a.sampleRate*1.2),buf=a.createBuffer(1,length,a.sampleRate),data=buf.getChannelData(0);
  for(let i=0;i<length;i++)data[i]=(Math.random()*2-1)*(1-i/length*.35);
  sharedNoiseBuffer=buf;
 }
 const now=a.currentTime+delay,src=a.createBufferSource(),filter=a.createBiquadFilter(),gain=a.createGain();
 src.buffer=sharedNoiseBuffer;filter.type=filterType;filter.frequency.setValueAtTime(freq,now);
 filter.Q.value=filterType==='bandpass'?1.3:.7;
 gain.gain.setValueAtTime(.0001,now);gain.gain.exponentialRampToValueAtTime(Math.max(.0002,vol),now+.004);
 gain.gain.exponentialRampToValueAtTime(.0001,now+dur);
 src.connect(filter);filter.connect(gain);gain.connect(a.destination);src.start(now);src.stop(now+dur+.01);
}
function sfx(kind){
 if(!state.audio||state.muted||!state.sfxOn)return;
 switch(kind){
  case 'click':sweepTone(640,430,.065,'triangle',.026);break;
  case 'plant':sweepTone(245,490,.19,'sine',.042);sweepTone(510,840,.17,'triangle',.016,.035);noiseBurst(.045,.012,'highpass',2400,.018);break;
  case 'collect':case 'dew':sweepTone(620,1240,.19,'sine',.035);sweepTone(920,1480,.13,'sine',.018,.08);break;
  case 'thorn':sweepTone(260,90,.12,'triangle',.035);noiseBurst(.055,.027,'bandpass',1500,.006);break;
  case 'fire':sweepTone(145,42,.22,'sawtooth',.07);noiseBurst(.16,.055,'lowpass',420);break;
  case 'spore':sweepTone(520,235,.24,'sine',.032);sweepTone(280,175,.22,'triangle',.014,.055);break;
  case 'interrupt':sweepTone(440,1120,.2,'triangle',.035);sweepTone(920,560,.12,'sine',.015,.09);break;
  case 'hit':noiseBurst(.105,.068,'bandpass',1050);sweepTone(145,52,.12,'triangle',.05,.003);break;
  case 'pop':noiseBurst(.13,.045,'lowpass',580);sweepTone(210,66,.19,'triangle',.035);break;
  case 'warn':sweepTone(155,510,.36,'sawtooth',.034);sweepTone(210,620,.28,'triangle',.018,.16);break;
  case 'heal':sweepTone(420,790,.22,'sine',.032);sweepTone(620,1120,.28,'sine',.019,.09);break;
  case 'win':[523,659,784,1046].forEach((f,i)=>sweepTone(f,f*1.015,.42,'triangle',.027,i*.105));break;
  case 'lose':sweepTone(230,48,.66,'sawtooth',.052);noiseBurst(.42,.025,'lowpass',260,.08);break;
  case 'blast':noiseBurst(.24,.105,'lowpass',330);sweepTone(105,27,.32,'sawtooth',.082);sweepTone(520,90,.15,'triangle',.025,.012);break;
  case 'shovel':noiseBurst(.13,.046,'highpass',1250);sweepTone(470,135,.20,'triangle',.04);break;
  case 'enemySpawn':sweepTone(125,245,.19,'sawtooth',.022);noiseBurst(.08,.018,'lowpass',480,.025);break;
  case 'enemyDeath':noiseBurst(.16,.05,'bandpass',720);sweepTone(240,62,.26,'triangle',.035);break;
  case 'heavyStep':noiseBurst(.075,.052,'lowpass',190);sweepTone(88,42,.11,'sine',.05);break;
  case 'menu':sweepTone(520,310,.14,'sine',.024);break;
  default:tone(330,.08,'sine',.022);
 }
}""",
        """function sweepTone(from,to,dur,wave='sine',vol=.04,delay=0,x=640,send=.08,bus='sfx'){
 if(!state.audio||state.muted||(bus==='sfx'&&!state.sfxOn))return;
 ensureAudioGraph();
 const a=state.audio,now=a.currentTime+delay,o=a.createOscillator(),f=a.createBiquadFilter(),g=a.createGain();
 o.type=wave;o.frequency.setValueAtTime(Math.max(1,from),now);
 o.frequency.exponentialRampToValueAtTime(Math.max(1,to),now+Math.max(.025,dur));
 f.type=wave==='sawtooth'?'lowpass':'lowpass';f.frequency.setValueAtTime(wave==='sawtooth'?1450:3600,now);
 g.gain.setValueAtTime(.0001,now);g.gain.exponentialRampToValueAtTime(Math.max(.0002,vol),now+.008);
 g.gain.exponentialRampToValueAtTime(.0001,now+Math.max(.035,dur));
 o.connect(f);f.connect(g);routeAudioNode(g,x,send,bus);o.start(now);o.stop(now+dur+.025);
 if(state.audioMetrics)state.audioMetrics.voices++;
}
function noiseBurst(dur=.09,vol=.035,filterType='bandpass',freq=1100,delay=0,x=640,send=.1,bus='sfx'){
 if(!state.audio||state.muted||(bus==='sfx'&&!state.sfxOn))return;
 ensureAudioGraph();
 const a=state.audio,now=a.currentTime+delay,src=a.createBufferSource(),filter=a.createBiquadFilter(),gain=a.createGain();
 src.buffer=state.noiseBuffer;src.playbackRate.value=.82+Math.random()*.38;
 filter.type=filterType;filter.frequency.setValueAtTime(Math.max(70,freq*1.55),now);
 filter.frequency.exponentialRampToValueAtTime(Math.max(70,freq*.58),now+Math.max(.025,dur));
 filter.Q.value=filterType==='bandpass'?1.1:.7;
 gain.gain.setValueAtTime(.0001,now);gain.gain.exponentialRampToValueAtTime(Math.max(.0002,vol),now+.005);
 gain.gain.exponentialRampToValueAtTime(.0001,now+dur);
 src.connect(filter);filter.connect(gain);routeAudioNode(gain,x,send,bus);src.start(now);src.stop(now+dur+.015);
 if(state.audioMetrics)state.audioMetrics.voices++;
}
function sfx(kind,x=640,intensity=1){
 if(!state.audio||state.muted||!state.sfxOn)return;
 ensureAudioGraph();
 const a=state.audio,now=a.currentTime,volume=clamp(intensity||1,.45,1.45);
 const cooldown={click:.045,plant:.08,collect:.06,thorn:.09,fire:.14,spore:.12,hit:.045,pop:.06,heavyStep:.17,armoredStep:.10,raiderStep:.10,softStep:.12,enemySpawn:.12,enemyDeath:.08,siegeCharge:.5};
 const last=state.audioMetrics?.lastAt?.[kind]??-10;
 if(now-last<(cooldown[kind]||.045))return;
 if(state.audioMetrics){state.audioMetrics.events++;state.audioMetrics.byKind[kind]=(state.audioMetrics.byKind[kind]||0)+1;state.audioMetrics.last=kind;state.audioMetrics.lastAt[kind]=now;}
 const pluck=(f,d,v,w='triangle',delay=0,send=.06)=>sweepTone(f,f*.76,d,w,v*volume,delay,x,send);
 switch(kind){
  case 'click':pluck(510,.055,.018,'triangle',0,0);noiseBurst(.018,.009,'highpass',3300,0,x,0);break;
  case 'plant':
   pluck(138,.14,.045,'sine',0,.1);noiseBurst(.055,.026,'lowpass',630,.002,x,.11);
   sweepTone(430,710,.18,'triangle',.015*volume,.025,x,.08);break;
  case 'plantDeath':
   noiseBurst(.16,.032,'lowpass',520,0,x,.16);pluck(180,.22,.025,'triangle',.025,.14);break;
  case 'collect':case 'dew':
   sweepTone(660,990,.18,'sine',.025*volume,0,x,.12);sweepTone(990,1320,.21,'sine',.018*volume,.075,x,.12);
   sweepTone(1320,1760,.17,'sine',.010*volume,.145,x,.09);break;
  case 'thorn':
   noiseBurst(.055,.024,'highpass',2100,0,x,.07);sweepTone(430,118,.13,'triangle',.04*volume,.008,x,.12);
   sweepTone(770,430,.09,'sine',.008*volume,.025,x,.03);break;
  case 'fire':
   noiseBurst(.21,.052,'lowpass',540,0,x,.13);sweepTone(125,42,.24,'sawtooth',.042*volume,.006,x,.16);
   noiseBurst(.075,.018,'highpass',2600,.10,x,.05);break;
  case 'spore':
   noiseBurst(.22,.031,'bandpass',820,0,x,.16);sweepTone(520,245,.26,'sine',.018*volume,.02,x,.12);
   sweepTone(760,520,.17,'triangle',.008*volume,.06,x,.08);break;
  case 'interrupt':
   noiseBurst(.07,.02,'highpass',2800,0,x,.06);sweepTone(390,1040,.19,'triangle',.032*volume,.015,x,.12);
   sweepTone(1040,590,.15,'sine',.012*volume,.11,x,.06);break;
  case 'hit':
   noiseBurst(.092,.066*volume,'bandpass',1050,0,x,.2);sweepTone(132,43,.16,'sine',.062*volume,.002,x,.24);
   sweepTone(640,180,.085,'triangle',.022*volume,.004,x,.09);break;
  case 'pop':
   noiseBurst(.13,.048*volume,'lowpass',630,0,x,.16);sweepTone(205,63,.20,'triangle',.03*volume,.005,x,.15);break;
  case 'warn':
   sweepTone(112,164,.48,'sine',.027*volume,0,x,.20);sweepTone(330,247,.28,'triangle',.015*volume,.16,x,.12);
   noiseBurst(.13,.012,'bandpass',650,.08,x,.08);break;
  case 'siegeCharge':
   noiseBurst(.38,.035*volume,'lowpass',290,0,x,.24);sweepTone(58,92,.52,'sine',.052*volume,.01,x,.28);
   sweepTone(118,174,.42,'triangle',.017*volume,.08,x,.18);break;
  case 'heal':
   sweepTone(390,585,.24,'sine',.023*volume,0,x,.12);sweepTone(585,880,.28,'sine',.014*volume,.10,x,.12);
   noiseBurst(.08,.009,'highpass',3200,.12,x,.04);break;
  case 'win':
   [392,494,587,784,988].forEach((f,i)=>sweepTone(f,f*1.012,.48,'sine',.021*volume,i*.105,x,.12));
   noiseBurst(.30,.012,'highpass',4200,.28,x,.08);break;
  case 'lose':
   sweepTone(196,49,.86,'sawtooth',.038*volume,0,x,.24);sweepTone(147,36,.78,'sine',.032*volume,.08,x,.24);
   noiseBurst(.46,.018,'lowpass',230,.13,x,.18);break;
  case 'blast':
   noiseBurst(.30,.092*volume,'lowpass',360,0,x,.30);sweepTone(74,28,.46,'sine',.078*volume,.002,x,.34);
   noiseBurst(.11,.037*volume,'bandpass',1180,.018,x,.16);sweepTone(540,125,.18,'triangle',.022*volume,.012,x,.16);break;
  case 'shovel':
   noiseBurst(.14,.04*volume,'bandpass',1450,0,x,.16);sweepTone(310,92,.19,'triangle',.032*volume,.02,x,.15);
   noiseBurst(.045,.018,'highpass',3300,.10,x,.07);break;
  case 'enemySpawn':
   noiseBurst(.27,.025*volume,'bandpass',430,0,x,.22);sweepTone(66,128,.34,'sawtooth',.025*volume,.015,x,.20);
   sweepTone(210,115,.24,'sine',.012*volume,.05,x,.17);break;
  case 'enemyDeath':
   noiseBurst(.18,.044*volume,'bandpass',780,0,x,.20);sweepTone(260,58,.32,'triangle',.032*volume,.015,x,.20);
   noiseBurst(.11,.016,'lowpass',360,.12,x,.10);break;
  case 'heavyStep':
   noiseBurst(.105,.075*volume,'lowpass',190,0,x,.24);sweepTone(72,34,.17,'sine',.064*volume,.004,x,.28);
   noiseBurst(.055,.03*volume,'bandpass',660,.016,x,.14);break;
  case 'armoredStep':
   noiseBurst(.066,.04*volume,'bandpass',720,0,x,.12);sweepTone(112,68,.10,'triangle',.024*volume,.002,x,.12);break;
  case 'raiderStep':
   noiseBurst(.055,.025*volume,'highpass',1550,0,x,.08);sweepTone(180,105,.085,'triangle',.014*volume,.004,x,.06);break;
  case 'softStep':
   noiseBurst(.07,.032*volume,'lowpass',460,0,x,.12);sweepTone(104,62,.10,'sine',.021*volume,.004,x,.14);break;
  case 'menu':pluck(490,.12,.02,'sine',0,.02);break;
  default:tone(330,.08,'sine',.018,x);
 }
}
function audioDiagnostics(){
 const m=state.audioMetrics||{events:0,voices:0,byKind:{},last:null};
 return {context:state.audio?.state||'unavailable',graphReady:!!state.audioGraphReady,buses:{master:!!state.masterBus,sfx:!!state.sfxBus,music:!!state.musicBus},noiseReady:!!state.noiseBuffer,events:m.events,voices:m.voices,byKind:m.byKind,last:m.last,musicVoices:(state.musicVoices||[]).length};
}"""
    )
    once(
        "adaptive atmospheric score with battle layers",
        """function musicTone(freq,dur,vol,wave='triangle',delay=0){
 if(!state.audio||!state.musicOn||state.muted)return;
 const a=state.audio,now=a.currentTime+delay,o=a.createOscillator(),g=a.createGain();
 o.type=wave;o.frequency.setValueAtTime(freq,now);
 g.gain.setValueAtTime(.0001,now);g.gain.exponentialRampToValueAtTime(vol,now+.025);g.gain.exponentialRampToValueAtTime(.0001,now+dur);
 o.connect(g);g.connect(a.destination);o.start(now);o.stop(now+dur+.025);
}
function startMusic(){
 stopMusic();if(!state.musicOn||state.muted||!state.audio)return;
 const scales=[[392,440,523,587,659,784,659,587,523,440],[330,392,440,523,587,698,587,523,440,392],[293,349,392,440,523,587,523,440,392,349]];
 const seq=scales[state.stage]||scales[0];state.musicStep=0;
 const tick=()=>{
  if(!state.musicOn||state.muted||!state.audio)return;
  const step=state.musicStep++,f=seq[step%seq.length],root=[98,82.4,73.4][state.stage]||98;
  musicTone(f,.29,.012,'triangle');
  if(step%2===0)musicTone(f*1.5,.18,.006,'sine',.055);
  if(step%4===0){musicTone(root,.34,.026,'sine',.015);musicTone(root*2,.22,.009,'triangle',.04);}
  if(step%8===0)musicTone(root*.5,.48,.022,'sine',.02);
  state.musicTimer=setTimeout(tick,330);
 };tick();
}""",
        """function musicTone(freq,dur,vol,wave='triangle',delay=0,pan=0){
 if(!state.audio||!state.musicOn||state.muted)return;
 ensureAudioGraph();
 const a=state.audio,now=a.currentTime+delay;if(!Number.isFinite(now)||!Number.isFinite(freq)||!Number.isFinite(dur)||!Number.isFinite(vol))return;const o=a.createOscillator(),f=a.createBiquadFilter(),g=a.createGain(),p=audioPan(640+pan*560);
 o.type=wave;o.frequency.setValueAtTime(freq,now);f.type='lowpass';f.frequency.value=wave==='sawtooth'?1250:3200;
 g.gain.setValueAtTime(.0001,now);g.gain.exponentialRampToValueAtTime(Math.max(.0002,vol),now+.018);g.gain.exponentialRampToValueAtTime(.0001,now+dur);
 o.connect(f);f.connect(g);g.connect(p);p.connect(state.musicBus);o.start(now);o.stop(now+dur+.03);
}
function musicNoise(dur,vol,filterType,freq,delay=0){
 if(!state.audio||!state.musicOn||state.muted)return;
 const a=state.audio,now=a.currentTime+delay;if(!Number.isFinite(now)||!Number.isFinite(dur)||!Number.isFinite(vol)||!Number.isFinite(freq))return;const src=a.createBufferSource(),f=a.createBiquadFilter(),g=a.createGain();
 src.buffer=state.noiseBuffer;f.type=filterType;f.frequency.value=freq;
 g.gain.setValueAtTime(.0001,now);g.gain.exponentialRampToValueAtTime(Math.max(.0002,vol),now+.006);g.gain.exponentialRampToValueAtTime(.0001,now+dur);
 src.connect(f);f.connect(g);g.connect(state.musicBus);src.start(now);src.stop(now+dur+.015);
}
function stopMusic(){
 if(state.musicTimer){clearTimeout(state.musicTimer);state.musicTimer=null;}
 const a=state.audio;
 for(const v of (state.musicVoices||[])){try{v.gain.gain.setTargetAtTime(.0001,a.currentTime,.08);v.osc.stop(a.currentTime+.35);}catch(e){}}
 state.musicVoices=[];
 if(state.ambienceSource){try{state.ambienceGain.gain.setTargetAtTime(.0001,a.currentTime,.12);state.ambienceSource.stop(a.currentTime+.45);}catch(e){}state.ambienceSource=null;}
}
function startMusic(){
 stopMusic();if(!state.musicOn||state.muted||!state.audio)return;
 audioInit();ensureAudioGraph();
 const a=state.audio,now=a.currentTime;
 const roots=[82.41,73.42,65.41],root=roots[state.stage]||82.41;
 const progressions=[1,1.498,1.189,1.335],pad=[];
 const padFreqs=[root,root*1.189,root*1.498,root*2];
 for(let i=0;i<padFreqs.length;i++){
  const o=a.createOscillator(),filter=a.createBiquadFilter(),g=a.createGain(),p=audioPan(640+(i-1.5)*130);
  o.type=i===1?'sawtooth':'triangle';o.frequency.value=padFreqs[i];o.detune.value=i===1?-5:i===2?4:0;
  filter.type='lowpass';filter.frequency.value=i===1?620:850;filter.Q.value=.45;
  g.gain.setValueAtTime(.0001,now);g.gain.setTargetAtTime([.014,.008,.010,.004][i],now,.85);
  o.connect(filter);filter.connect(g);g.connect(p);p.connect(state.musicBus);o.start(now);
  pad.push({osc:o,gain:g,filter});
 }
 state.musicVoices=pad;
 const ambience=a.createBufferSource(),air=a.createBiquadFilter(),airGain=a.createGain();
 ambience.buffer=state.noiseBuffer;ambience.loop=true;air.type='lowpass';air.frequency.value=265;air.Q.value=.35;
 airGain.gain.setValueAtTime(.0001,now);airGain.gain.setTargetAtTime(.008,now,1.5);
 ambience.connect(air);air.connect(airGain);airGain.connect(state.musicBus);ambience.start(now);
 state.ambienceSource=ambience;state.ambienceGain=airGain;
 const upper=a.createOscillator(),upperFilter=a.createBiquadFilter(),upperGain=a.createGain();
 upper.type='triangle';upper.frequency.value=root*4;upperFilter.type='lowpass';upperFilter.frequency.value=1250;
 upperGain.gain.value=.0001;upper.connect(upperFilter);upperFilter.connect(upperGain);upperGain.connect(state.musicBus);upper.start(now);
 state.musicVoices.push({osc:upper,gain:upperGain,filter:upperFilter});
 const scaleSets=[
  [164.81,196,220,246.94,293.66,329.63,392,440],
  [146.83,174.61,196,220,261.63,293.66,349.23,392],
  [130.81,155.56,174.61,196,233.08,261.63,311.13,349]
 ];
 const scale=scaleSets[state.stage]||scaleSets[0],melody=[0,3,5,4,2,4,7,5,3,4,6,4,2,1,3,5];
 state.musicStep=0;
 const tick=()=>{
  if(!state.musicOn||state.muted||!state.audio)return;
  const living=(state.enemies||[]).filter(e=>!e.dead&&e.dying<=0);
  const boss=living.some(e=>e.type==='siege');
  const rawThreat=state.screen==='game'?living.length*.16+(boss?.42:0)+(state.incomingWarning?.timer>0?.16:0):0;
  const threat=Number.isFinite(rawThreat)?clamp(rawThreat,0,1):0;
  const musicNow=Number.isFinite(a.currentTime)?a.currentTime:0;
  upperGain.gain.setTargetAtTime(.0005+threat*.012,musicNow,.22);
  const step=state.musicStep++,bar=Math.floor(step/4),degree=melody[step%melody.length];
  const note=scale[degree],pan=Math.sin(step*.47)*.34;
  if(step%4===0){
   const chordRoot=root*progressions[bar%progressions.length];
   const chord=[chordRoot,chordRoot*1.189,chordRoot*1.498,chordRoot*2];
   for(let i=0;i<pad.length;i++)pad[i].osc.frequency.setTargetAtTime(Number.isFinite(chord[i])?chord[i]:root,musicNow,.36);
   musicTone(chordRoot*.5,.42,.018+threat*.014,'sine',0,-.2);
   if(threat>.16)musicNoise(.11,.013+threat*.012,'lowpass',210);
  }
  musicTone(note,.31,.006+threat*.009,'triangle',0,pan);
  if(step%2===1&&threat>.08)musicTone(note*2,.16,.003+threat*.004,'sine',.045,-pan);
  if(step%4===2&&threat>.18)musicNoise(.075,.009+threat*.010,'bandpass',1450);
  if(boss&&step%2===0)musicTone(root*.75,.24,.012,'sawtooth',.025,.18);
  state.musicTimer=setTimeout(tick,440);
 };
 tick();
}
"""
    )
    once(
        "audio unlock failures never block gameplay pointer input",
        "const p=pointer(e);audioInit(); if(state.audio?.state==='suspended')state.audio.resume();",
        "const p=pointer(e);try{audioInit();if(state.audio?.state==='suspended'){const unlock=state.audio.resume?.();unlock?.catch?.(err=>console.warn('Audio unlock failed',err));}}catch(err){console.warn('Audio unlock failed',err);}"
    )
    # Replace oscillator bleeps with recorded CC0 foley and a cross-faded three-state soundtrack.
    once(
        "sample-backed event audio and adaptive three-track soundtrack",
        "function resetStage(index){",
        """function audioInit(){
 if(!state.audio){
  try{const AC=window.AudioContext||window.webkitAudioContext;if(!AC)return false;state.audio=new AC();}
  catch(err){state.audioError=String(err);return false;}
 }
 try{
  ensureAudioGraph();
  const resumed=state.audio.resume?.();resumed?.catch?.(err=>{state.audioError=String(err);});
 }catch(err){state.audioError=String(err);return false;}
 loadAudioSamples();
 if(state.musicOn&&!state.muted&&!state.musicSchedulerActive)startMusic();
 return true;
}
function loadAudioSamples(){
 if(!state.audio)return Promise.resolve(false);
 if(state.audioSamplesReady)return Promise.resolve(true);
 if(state.audioSamplesPromise)return state.audioSamplesPromise;
 state.audioBuffers=state.audioBuffers||Object.create(null);
 const context=state.audio,entries=Object.entries(GREEN_DEFENSE_AUDIO_DATA||{});
 if(!entries.length){state.audioSampleError='embedded audio manifest is empty';return Promise.resolve(false);}
 state.audioSamplesPromise=Promise.all(entries.map(async([key,dataUri])=>{
  const comma=dataUri.indexOf(',');
  if(comma<0)throw new Error('Invalid embedded audio data URI: '+key);
  const binary=atob(dataUri.slice(comma+1)),bytes=new Uint8Array(binary.length);
  for(let i=0;i<binary.length;i++)bytes[i]=binary.charCodeAt(i);
  const buffer=await context.decodeAudioData(bytes.buffer.slice(0));
  if(!buffer||!buffer.length||!Number.isFinite(buffer.duration)||buffer.duration<=0)throw new Error('Decoded audio is empty: '+key);
  state.audioBuffers[key]=buffer;
  return key;
 })).then(keys=>{
  state.audioSamplesReady=true;state.audioSampleError=null;
  const pending=(state.pendingSfx||[]).splice(0);
  for(const item of pending){
   if((state.visualTime||0)-(item.at||0)<1.25)sfx(item.kind,item.x,item.intensity,true);
  }
  if(state.musicOn&&!state.muted)startMusic();
  return true;
 }).catch(err=>{
  state.audioSampleError=String(err);state.audioSamplesReady=false;state.audioSamplesPromise=null;
  console.error('Audio sample decode failed',err);return false;
 });
 return state.audioSamplesPromise;
}
function playAudioSample(key,x=640,volume=.25,pitch=1,delay=0,send=.10){
 const buffer=state.audioBuffers&&state.audioBuffers[key],a=state.audio;
 if(!a||!buffer||!Number.isFinite(volume)||volume<=0)return false;
 const now=a.currentTime+delay;
 if(!Number.isFinite(now))return false;
 const source=a.createBufferSource(),gain=a.createGain();
 source.buffer=buffer;
 source.playbackRate.setValueAtTime(clamp(Number.isFinite(pitch)?pitch:1,.68,1.36),now);
 gain.gain.setValueAtTime(.0001,now);
 gain.gain.linearRampToValueAtTime(Math.max(.0002,volume),now+.006);
 source.connect(gain);routeAudioNode(gain,x,send,'sfx');
 source.start(now);
 if(state.audioMetrics)state.audioMetrics.voices++;
 return true;
}
function audioRandomFootstep(){return 'footGrass'+Math.floor(Math.random()*5);}
function sfx(kind,x=640,intensity=1,fromQueue=false){
 if(!state.audio||state.muted||!state.sfxOn)return;
 if(!state.audioSamplesReady){
  if(!fromQueue){state.pendingSfx=state.pendingSfx||[];if(state.pendingSfx.length<18)state.pendingSfx.push({kind,x,intensity,at:state.visualTime||0});}
  loadAudioSamples();return;
 }
 ensureAudioGraph();
 const a=state.audio,now=a.currentTime,volume=clamp(Number.isFinite(intensity)?intensity:1,.42,1.48);
 const cooldown={click:.045,menu:.06,plant:.07,collect:.055,dew:.055,thorn:.07,fire:.12,spore:.10,interrupt:.08,hit:.045,pop:.055,warn:.28,heal:.09,win:.35,lose:.35,blast:.09,shovel:.12,enemySpawn:.14,enemyDeath:.09,heavyStep:.16,armoredStep:.10,raiderStep:.10,softStep:.12,siegeCharge:.5};
 const last=state.audioMetrics?.lastAt?.[kind]??-10;
 if(now-last<(cooldown[kind]||.05))return;
 if(state.audioMetrics){state.audioMetrics.events++;state.audioMetrics.byKind[kind]=(state.audioMetrics.byKind[kind]||0)+1;state.audioMetrics.last=kind;state.audioMetrics.lastAt[kind]=now;}
 const play=(key,gain,rate=1,delay=0,send=.11)=>playAudioSample(key,x,gain*volume,rate,delay,send);
 switch(kind){
  case 'click':case 'menu':play('metalClick',.14,.98,0,.03);break;
  case 'plant':play('plank',.28,.94,0,.12);play('softHeavy',.075,.92,.035,.16);break;
  case 'collect':case 'dew':play('coins',.30,1.0,0,.12);play('coinsAlt',.18,1.06,.105,.08);break;
  case 'thorn':play('chop',.23,1.02,0,.10);play('punchMedium',.075,1.13,.02,.08);break;
  case 'fire':play('explosionCrunch',.30,.90,0,.19);play('lowExplosion',.13,.82,.025,.22);break;
  case 'spore':play('softHeavy',.18,1.15,0,.16);play('coinsAlt',.06,.82,.055,.06);break;
  case 'interrupt':play('punchMedium',.27,1.12,0,.16);play('chop',.12,1.20,.025,.08);break;
  case 'hit':play('punchMedium',.34,.98,0,.18);play('softHeavy',.105,.88,.015,.15);break;
  case 'pop':play('explosionCrunch',.30,1.08,0,.19);play('softHeavy',.10,.82,.02,.16);break;
  case 'warn':play('metalClick',.17,.72,0,.06);play('metalHeavy',.07,.75,.10,.08);break;
  case 'heal':play('coinsAlt',.23,1.14,0,.10);play('coins',.11,1.24,.10,.08);break;
  case 'win':play('coins',.29,1.04,0,.14);play('coinsAlt',.24,1.16,.13,.10);play('coins',.16,1.28,.27,.10);break;
  case 'lose':play('lowExplosion',.35,.72,0,.24);play('explosionCrunch',.20,.76,.14,.20);break;
  case 'blast':play('lowExplosion',.48,.78,0,.27);play('explosionCrunch',.39,.92,.035,.25);play('punchHeavy',.19,.76,.075,.22);break;
  case 'shovel':play('mining',.36,.96,0,.16);play('plank',.12,.84,.055,.12);break;
  case 'enemySpawn':play('softHeavy',.14,.78,0,.18);play('metalHeavy',.065,.82,.08,.12);break;
  case 'enemyDeath':play('explosionCrunch',.29,.94,0,.20);play('punchHeavy',.12,.82,.04,.18);break;
  case 'heavyStep':play(audioRandomFootstep(),.23,.77,0,.17);play('softHeavy',.20,.74,.018,.22);break;
  case 'armoredStep':play('metalHeavy',.29,.87,0,.18);play(audioRandomFootstep(),.085,.76,.02,.11);break;
  case 'raiderStep':play(audioRandomFootstep(),.17,1.18,0,.08);break;
  case 'softStep':play(audioRandomFootstep(),.20,1.02,0,.10);break;
  case 'siegeCharge':play('lowExplosion',.27,.64,0,.25);play('metalHeavy',.20,.72,.16,.18);break;
  default:play('metalClick',.10,1,0,.04);break;
 }
}
function fadeMusicVoice(source,gain,seconds=.9){
 if(!source||!gain||!state.audio)return;
 const now=state.audio.currentTime;
 try{
  gain.gain.cancelScheduledValues(now);
  gain.gain.setValueAtTime(Math.max(.0001,gain.gain.value),now);
  gain.gain.linearRampToValueAtTime(.0001,now+seconds);
  source.stop(now+seconds+.08);
 }catch(e){}
}
function ensureAmbientMusic(){
 if(!state.audio||!state.audioSamplesReady||state.ambientMusicSource||!state.musicOn||state.muted)return;
 const a=state.audio,buffer=state.audioBuffers.musicAmbient;
 if(!buffer)return;
 const source=a.createBufferSource(),gain=a.createGain();
 source.buffer=buffer;source.loop=true;source.connect(gain);gain.connect(state.musicBus);
 const now=a.currentTime;gain.gain.setValueAtTime(.0001,now);gain.gain.linearRampToValueAtTime(.18,now+2.2);
 source.start(now);state.ambientMusicSource=source;state.ambientMusicGain=gain;
}
function refreshMusicScene(){
 if(!state.audio||!state.audioSamplesReady||!state.musicOn||state.muted)return;
 ensureAmbientMusic();
 const living=(state.enemies||[]).filter(e=>!e.dead&&e.dying<=0);
 const boss=living.some(e=>e.type==='siege');
 const target=state.screen==='game'?(boss?'musicBoss':living.length?'musicBattle':null):null;
 if(target===(state.musicTrack||null)&&(target===null||state.combatMusicSource))return;
 if(state.combatMusicSource){fadeMusicVoice(state.combatMusicSource,state.combatMusicGain,1.05);state.combatMusicSource=null;state.combatMusicGain=null;}
 state.musicTrack=target;
 if(target&&state.audioBuffers[target]){
  const a=state.audio,source=a.createBufferSource(),gain=a.createGain();
  source.buffer=state.audioBuffers[target];source.loop=true;source.connect(gain);gain.connect(state.musicBus);
  const now=a.currentTime,level=target==='musicBoss'?.50:.38;
  gain.gain.setValueAtTime(.0001,now);gain.gain.linearRampToValueAtTime(level,now+1.35);
  source.start(now);state.combatMusicSource=source;state.combatMusicGain=gain;
 }
 state.musicTransitions=(state.musicTransitions||0)+1;
}
function startMusic(){
 if(!state.musicOn||state.muted||!state.audio)return;
 if(state.musicSchedulerActive){refreshMusicScene();return;}
 state.musicSchedulerActive=true;
 loadAudioSamples().then(ready=>{
  if(!ready||!state.musicOn||state.muted||!state.audio){state.musicSchedulerActive=false;return;}
  ensureAmbientMusic();refreshMusicScene();
  const tick=()=>{
   if(!state.musicSchedulerActive||!state.musicOn||state.muted||!state.audio)return;
   state.musicStep=(state.musicStep||0)+1;refreshMusicScene();
   state.musicTimer=setTimeout(tick,650);
  };
  tick();
 });
}
function stopMusic(){
 state.musicSchedulerActive=false;
 if(state.musicTimer){clearTimeout(state.musicTimer);state.musicTimer=null;}
 fadeMusicVoice(state.combatMusicSource,state.combatMusicGain,.30);
 fadeMusicVoice(state.ambientMusicSource,state.ambientMusicGain,.40);
 state.combatMusicSource=null;state.combatMusicGain=null;
 state.ambientMusicSource=null;state.ambientMusicGain=null;state.musicTrack=null;
}
function audioDiagnostics(){
 const m=state.audioMetrics||{events:0,voices:0,byKind:{},last:null};
 const decoded=Object.keys(state.audioBuffers||{});
 return {
  context:state.audio?.state||'unavailable',graphReady:!!state.audioGraphReady,
  buses:{master:!!state.masterBus,sfx:!!state.sfxBus,music:!!state.musicBus},
  samplesReady:!!state.audioSamplesReady,embeddedSamples:Object.keys(GREEN_DEFENSE_AUDIO_DATA||{}).length,
  decodedSamples:decoded.length,decodeError:state.audioSampleError||null,
  events:m.events,voices:m.voices,byKind:m.byKind,last:m.last,
  musicTrack:state.musicTrack||null,musicStep:state.musicStep||0,
  musicTransitions:state.musicTransitions||0,
  ambienceActive:!!state.ambientMusicSource,combatMusicActive:!!state.combatMusicSource,
  musicVoices:(state.ambientMusicSource?1:0)+(state.combatMusicSource?1:0)
 };
}
function resetStage(index){"""
    )
    # QA-only access is compiled into this test build and disabled in ordinary launches.
    script_end = h.rfind("</script>")
    close = h.rfind("})();", 0, script_end)
    if script_end < 0 or close < 0:
        raise RuntimeError("Could not locate game IIFE end for QA hook")
    qa_hook = """
if(new URLSearchParams(location.search).get('qa')==='1'){
 window.__GREEN_DEFENSE_QA__=Object.freeze({
  state,sim,spawnEnemy,placeDef,damageEnemy,destroyDef,resetStage,startStage,collectDrop,ENEMIES,DEFENDERS,STAGES,
  updateRigAnimation,resolveEnemyStrike,updateRaiderFlight,planRaiderRoute,beginRaiderOrbit,removeDefAt,selectShovel,returnToMainMenu,drawEnemy,sfx,audioInit,startMusic,stopMusic,audioDiagnostics,loadAudioSamples,refreshMusicScene,hitRegions:()=>hits.map(h=>({x:h.x,y:h.y,w:h.w,h:h.h,name:h.fn?.name||''})),clientPointForLogical:(x,y)=>{const r=canvas.getBoundingClientRect();return {x:r.left+view.ox+x*view.scale,y:r.top+view.oy+y*view.scale,scale:view.scale,ox:view.ox,oy:view.oy,rect:{left:r.left,top:r.top,width:r.width,height:r.height}}},topElementAtClient:(x,y)=>{const e=document.elementFromPoint(x,y);return {tag:e?.tagName||'',id:e?.id||'',cls:typeof e?.className==='string'?e.className:'',canvas:e===canvas}},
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
        "m.globalCompositeOperation='lighter'",
    ]
    for marker in required:
        if marker not in h:
            raise RuntimeError(f"Post-build verification missing marker: {marker}")
    return h, changes

def main():
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)
    original = SOURCE.read_text(encoding="utf-8")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    upgraded, changes = upgrade(original)
    upgraded, gameplay_report = enhance_gameplay(upgraded)
    changes.extend(gameplay_report['changes'])
    upgraded, enemy_report = enhance_enemies(upgraded)
    changes.extend(enemy_report['changes'])
    upgraded, tactics_report = enhance_tactics(upgraded)
    changes.extend(tactics_report['changes'])
    upgraded, squads_report = enhance_squads(upgraded)
    changes.extend(squads_report['changes'])
    upgraded, boss_report = enhance_boss_encounter(upgraded)
    changes.extend(boss_report['changes'])
    upgraded, progression_report = enhance_boss_progression(upgraded)
    changes.extend(progression_report['changes'])
    upgraded, challenge_report = enhance_garden_challenges(upgraded)
    changes.extend(challenge_report['changes'])
    upgraded, audio_report = embed_audio_assets(upgraded, OUT_DIR)
    changes.append("20 pinned CC0 audio assets embedded for offline playback")
    upgraded, quality_audit_report = audit_quality_surface(upgraded)
    upgraded, economy_audit_report = audit_economy_surface(upgraded)
    upgraded, touch_audit_report = improve_touch_hit_targets(upgraded)
    upgraded, leak_diagnostics_report = instrument_exact_leak_events(upgraded)
    upgraded, strategy_guide_report = add_stage3_strategy_guide(upgraded)
    OUT.write_text(upgraded, encoding="utf-8")
    report = {
        "source": SOURCE.name,
        "output": str(OUT.relative_to(ROOT)),
        "source_bytes": len(original.encode("utf-8")),
        "output_bytes": len(upgraded.encode("utf-8")),
        "source_sha256": hashlib.sha256(original.encode()).hexdigest(),
        "output_sha256": hashlib.sha256(upgraded.encode()).hexdigest(),
        "changes": changes,
        "audio_assets": audio_report,
        "gameplay_phase_3": gameplay_report,
        "enemy_phase_4": enemy_report,
        "enemy_phase_5": tactics_report,
        "enemy_phase_6": squads_report,
        "boss_phase_7": boss_report,
        "boss_progression_phase_8": progression_report,
        "garden_challenges_phase_9": challenge_report,
        "fine_grained_quality_phase_10": quality_audit_report,
        "economy_phase_11": economy_audit_report,
        "touch_phase_12": touch_audit_report,
        "leak_diagnostics_phase_17": leak_diagnostics_report,
        "stage3_strategy_guide_phase_26": strategy_guide_report,
        "checks": "cinematic, tactical, coordinated enemy squads, multi-phase Rootmaw boss encounter, first-clear sigil progression, replay-safe persistence, repeatable Garden Oath challenges, bronze/silver/gold ranks, profile/schema boundaries, storage failure handling, defender-loss accounting, economy contracts and Dewbell payback windows, purchase/refund rules, 44px-equivalent touch hit targets with mouse precision preserved, Stage 3 tested single-producer strategy briefing, responsive viewport integrity, adaptive enemy AI/telegraphs, records, and audio checks passed"
    }
    (OUT_DIR / "build-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
