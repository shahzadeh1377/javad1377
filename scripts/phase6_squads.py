from __future__ import annotations


def replace_once(text: str, label: str, old: str, new: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one anchor, found {count}")
    return text.replace(old, new, 1)


def enhance_squads(html: str) -> tuple[str, dict]:
    h, changes = html, []

    def patch(label: str, old: str, new: str) -> None:
        nonlocal h
        h = replace_once(h, label, old, new)
        changes.append(label)

    # Recon hand-off: Hushcap prefers the defender currently being scouted by a
    # living Mirewing in the same lane. The normal threat score remains the fallback.
    patch(
        "relay Mirewing live reconnaissance to Hushcap target selection",
        """return candidates.sort((a,b)=>score(b)-score(a))[0]||null;""",
        """const scouted=candidates.filter(d=>state.enemies.some(s=>!s.dead&&s.type==='raider'&&s.airborne&&(s.flightStage==='transit'||s.flightStage==='orbit')&&s.flightTargetId===d.id));
    if(scouted.length)return scouted.sort((a,b)=>score(b)-score(a))[0];
    return candidates.sort((a,b)=>score(b)-score(a))[0]||null;"""
    )
    patch(
        "show visible reconnaissance hand-off on the selected defender",
        """e.telegraph=spec.telegraphTime;e.telegraphTargetId=chosen.id;
      addParticles(e.x,e.y-24,'#c4a3e8',10,.65);""",
        """e.telegraph=spec.telegraphTime;e.telegraphTargetId=chosen.id;
      const reconLinked=state.enemies.some(s=>!s.dead&&s.type==='raider'&&s.airborne&&(s.flightStage==='transit'||s.flightStage==='orbit')&&s.flightTargetId===chosen.id);
      if(reconLinked){
       state.impacts.push({x:chosen.x,y:chosen.y-24,kind:'recon-mark',age:0,life:.72,max:.72,size:1});
       addFloat(chosen.x,chosen.y-58,'هدفِ پیشاهنگ','#caffdf');
      }
      addParticles(e.x,e.y-24,'#c4a3e8',10,.65);"""
    )

    # A successful Shardback charge creates a brief follow-through order for
    # Greyling followers behind it. The order is issued only at the strike frame.
    breach_helper = """function triggerSquadBreachSurge(breaker,target){
 const followers=state.enemies.filter(ally=>ally!==breaker&&!ally.dead&&(ally.dying||0)<=0&&!ally.airborne&&ally.type==='walker'&&ally.lane===breaker.lane&&ally.x>breaker.x&&ally.x-breaker.x<=210);
 for(const ally of followers){
  ally.squadSurgeTimer=Math.max(ally.squadSurgeTimer||0,1.35);
  ally.squadSurgeFactor=1.08;
  addImpact(ally.x,ally.y,'squad-surge',.9);
  addParticles(ally.x,ally.y+7,'#c5e7a9',5,.42);
 }
 if(followers.length){
  addFloat(breaker.x,breaker.y-61,'یورشِ پیرو','#d8efbd');
  addParticles(breaker.x,breaker.y-8,'#c5e7a9',9,.58);
 }
 return followers.length;
}
"""
    patch(
        "add deterministic breach follow-through helper",
        "function resolveEnemyStrike(e){",
        breach_helper + "function resolveEnemyStrike(e){"
    )

    patch(
        "issue breach order only after a charged strike successfully resolves",
        """if(charged){e.chargeBurst=0;e.chargeCooldown=spec.chargeCooldown||8.2;addImpact(target.x,target.y,'charge-burst',.72);""",
        """if(charged){triggerSquadBreachSurge(e,target);e.chargeBurst=0;e.chargeCooldown=spec.chargeCooldown||8.2;addImpact(target.x,target.y,'charge-burst',.72);"""
    )

    patch(
        "initialize squad surge state for every enemy",
        "hp:d.hp,maxHp:d.hp,moveSpeed:0,packCount:0,packBoost:1,chargeCooldown:",
        "hp:d.hp,maxHp:d.hp,moveSpeed:0,packCount:0,packBoost:1,squadSurgeTimer:0,squadSurgeFactor:1,coordinatedBoost:1,chargeCooldown:"
    )

    patch(
        "expire breach orders on the simulation clock",
        "e.slow=Math.max(0,e.slow-dt);if(e.slow<=0)e.slowFactor=1;e.rooted=Math.max(0,(e.rooted||0)-dt);e.stagger=Math.max(0,(e.stagger||0)-dt);",
        "e.slow=Math.max(0,e.slow-dt);if(e.slow<=0)e.slowFactor=1;e.rooted=Math.max(0,(e.rooted||0)-dt);e.stagger=Math.max(0,(e.stagger||0)-dt);e.squadSurgeTimer=Math.max(0,(e.squadSurgeTimer||0)-dt);if(e.squadSurgeTimer<=0)e.squadSurgeFactor=1;"
    )

    patch(
        "cap combined pack momentum and breach surge",
        "let desiredSpeed=spec.speed*slowFactor*(e.packBoost||1)*entryAcceleration;",
        "const surgeFactor=e.type==='walker'&&(e.squadSurgeTimer||0)>0?clamp(e.squadSurgeFactor||1.08,1,1.08):1;e.coordinatedBoost=e.type==='walker'?Math.min(1.22,(e.packBoost||1)*surgeFactor):1;\n    let desiredSpeed=spec.speed*slowFactor*e.coordinatedBoost*entryAcceleration;"
    )

    patch(
        "render coordinated breach streaks on advancing Greyling followers",
        """if(type==='walker'&&(e?.packBoost||1)>1.04){c.save();c.globalAlpha=Math.min(.48,(e.packBoost-1)*2.1);c.strokeStyle='#b9d99a';c.lineWidth=2;for(let i=0;i<3;i++){c.beginPath();c.moveTo(-w*.38-i*5,8+i*5);c.lineTo(-w*.62-i*6,7+i*5);c.stroke();}c.restore();}""",
        """if(type==='walker'&&(e?.packBoost||1)>1.04){c.save();c.globalAlpha=Math.min(.48,(e.packBoost-1)*2.1);c.strokeStyle='#b9d99a';c.lineWidth=2;for(let i=0;i<3;i++){c.beginPath();c.moveTo(-w*.38-i*5,8+i*5);c.lineTo(-w*.62-i*6,7+i*5);c.stroke();}c.restore();}
 if(type==='walker'&&(e?.squadSurgeTimer||0)>0){const surge=clamp(e.squadSurgeTimer/1.35,0,1);c.save();c.globalAlpha=.22+.48*surge;c.strokeStyle='#d9efb6';c.shadowColor='#b9e5a1';c.shadowBlur=8;c.lineWidth=2.1;for(let i=0;i<3;i++){const yy=-8+i*9;c.beginPath();c.moveTo(-w*.46,yy);c.lineTo(-w*(.72+surge*.08),yy-2);c.stroke();}c.restore();}"""
    )

    patch(
        "render the Mirewing reconnaissance confirmation marker",
        " }else if(fx.kind==='ward'){",
        """ }else if(fx.kind==='recon-mark'){
  const r=10+25*p;
  ctx.strokeStyle='rgba(185,255,219,'+(.88*fade)+')';ctx.lineWidth=2.4*(1-p)+.55;
  ctx.beginPath();ctx.arc(fx.x,fx.y,r,0,Math.PI*2);ctx.stroke();
  ctx.beginPath();ctx.moveTo(fx.x-r-5,fx.y);ctx.lineTo(fx.x-r*.36,fx.y);ctx.moveTo(fx.x+r*.36,fx.y);ctx.lineTo(fx.x+r+5,fx.y);ctx.moveTo(fx.x,fx.y-r-5);ctx.lineTo(fx.x,fx.y-r*.36);ctx.moveTo(fx.x,fx.y+r*.36);ctx.lineTo(fx.x,fx.y+r+5);ctx.stroke();
 }else if(fx.kind==='ward'){"""
    )

    required = [
        "const scouted=candidates.filter",
        "kind:'recon-mark'",
        "function triggerSquadBreachSurge(breaker,target)",
        "triggerSquadBreachSurge(e,target)",
        "squadSurgeTimer:0",
        "e.coordinatedBoost=e.type==='walker'?Math.min(1.22",
        "if(type==='walker'&&(e?.squadSurgeTimer||0)>0)",
    ]
    for marker in required:
        if marker not in h:
            raise RuntimeError(f"Enemy squad phase verification missing marker: {marker}")

    report = {
        "version": 6,
        "changes": changes,
        "recon_relay": "Hushcap selects an actively scouted defender in the same lane; its existing full telegraph and target lock remain intact, with a visible recon confirmation marker",
        "breach_follow_through": "only a resolved Shardback charge strike grants nearby same-lane Greyling followers behind it an 8% movement surge for 1.35s",
        "counterplay": "interrupting the charge before its committed strike prevents the order; rooted/slowed followers lose movement; dead or distant followers are excluded",
        "balance": "combined walker pack/surge movement multiplier is capped at 1.22; no HP, damage, armor, costs, core lives, enemy base speeds, or wave schedules changed"
    }
    return h, report
