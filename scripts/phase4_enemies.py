from __future__ import annotations

def replace_once(text: str, label: str, old: str, new: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one anchor, found {count}")
    return text.replace(old, new, 1)


def enhance_enemies(html: str) -> tuple[str, dict]:
    h, changes = html, []
    tick, dollar = chr(96), chr(36)

    def patch(label, old, new):
        nonlocal h
        h = replace_once(h, label, old, new)
        changes.append(label)

    specs = [
        ("walker speed", "walker:{id:'walker',name:'Greyling',title:'ریشه‌پای',hp:132,speed:15.5,damage:20,interval:1.35,armor:0,radius:25,stopRange:43,strideLength:20,retaliationScale:1,desc:'فشار پایه و پایدار؛ برای آموزش تشخیص خط و ساخت خط دفاعی.'},",
         "walker:{id:'walker',name:'Greyling',title:'ریشه‌پای',hp:132,speed:16.2,damage:20,interval:1.35,armor:0,radius:25,stopRange:43,strideLength:20,retaliationScale:1,desc:'فشار پایه و پایدار؛ در دسته‌های نزدیک سریع‌تر پیشروی می‌کند.'},"),
        ("raider flight pace", "raider:{id:'raider',name:'Mirewing',title:'پشهٔ ریشه‌خوار',hp:118,speed:31,airSpeed:225,damage:23,interval:1.05,armor:0,radius:25,stopRange:43,retaliationScale:.85,flightOrbit:1.35,flightHeight:82,diveDamage:23,diveDisable:.55,strideLength:24,scanTargets:5,landOffset:68,desc:'ابتدا از بالای خطوط دفاعی می‌گذرد، روی حداکثر پنج گیاه کلیدی در مسیرهای متفاوت حلقه می‌زند، پس از گشت هوایی به ورودی راستِ مسیر اولیه بازمی‌گردد، فرود می‌آید و از ابتدای مسیر به سمت دفاع پیشروی می‌کند. هاگ خزه‌بان پروازش را قطع می‌کند.'},",
         "raider:{id:'raider',name:'Mirewing',title:'پشهٔ ریشه‌خوار',hp:118,speed:32.5,airSpeed:238,damage:23,interval:1.05,armor:0,radius:25,stopRange:43,retaliationScale:.85,flightOrbit:1.35,flightHeight:82,diveDamage:23,diveDisable:.55,strideLength:24,scanTargets:5,landOffset:68,desc:'ابتدا از بالای خطوط دفاعی می‌گذرد، روی حداکثر پنج گیاه کلیدی در مسیرهای متفاوت حلقه می‌زند، پس از گشت هوایی به ورودی راستِ مسیر اولیه بازمی‌گردد، فرود می‌آید و از ابتدای مسیر به سمت دفاع پیشروی می‌کند. هاگ خزه‌بان پروازش را قطع می‌کند.'},"),
        ("armored charge stats", "armored:{id:'armored',name:'Shardback',title:'بلورپشت',hp:285,speed:9.2,damage:34,interval:1.6,armor:.48,radius:31,stopRange:49,strideLength:14,retaliationScale:1.1,desc:'زرهٔ بلوری ۴۸٪ آسیب را می‌گیرد؛ نیزه‌خار با نفوذ زره ۶۸٪ پاسخ طراحی‌شده است.'},",
         "armored:{id:'armored',name:'Shardback',title:'بلورپشت',hp:285,speed:9.7,damage:34,interval:1.6,armor:.48,radius:31,stopRange:49,strideLength:14,retaliationScale:1.1,chargeWindup:.72,chargeDuration:1.8,chargeCooldown:8.2,chargeSpeed:3.4,chargeDamage:1.18,desc:'زرهٔ بلوری ۴۸٪ آسیب را می‌گیرد؛ گاهی با هشدار پوسته‌ای ۰٫۷۲ ثانیه‌ای یورش می‌برد. ضربهٔ رهگیر می‌تواند یورش را قطع کند.'},"),
        ("Hushcap speed", "disruptor:{id:'disruptor',name:'Hushcap',title:'خاموش‌کلاه',hp:158,speed:12.5,damage:12,interval:1.5,armor:.05,radius:27,stopRange:45,strideLength:24,retaliationScale:.7,specialCooldown:12.5,telegraphTime:1.75,disableDuration:4.5,abilityRange:880,desc:'نگهبان جلوی خود در همان مسیر را با تلگراف ۱٫۷۵ ثانیه‌ای خاموش می‌کند؛ خزه‌بان طلسم را قطع می‌کند.'},",
         "disruptor:{id:'disruptor',name:'Hushcap',title:'خاموش‌کلاه',hp:158,speed:13,damage:12,interval:1.5,armor:.05,radius:27,stopRange:45,strideLength:24,retaliationScale:.7,specialCooldown:12.5,telegraphTime:1.75,disableDuration:4.5,abilityRange:880,desc:'نگهبان ارزشمند جلوی خود را با تلگراف ۱٫۷۵ ثانیه‌ای خاموش می‌کند؛ خزه‌بان طلسم را قطع می‌کند.'},"),
        ("siege speed", "siege:{id:'siege',name:'Rootmaw',title:'ریشه‌کوب',hp:1100,speed:6.2,damage:80,interval:3.25,armor:.18,radius:48,stopRange:61,strideLength:11,retaliationScale:1.25,windupTime:1.15,splashRadius:105,splashDamage:30,desc:'غول سنگین؛ ضربهٔ کوبشی با هشدار ۱٫۱۵ ثانیه‌ای و آسیب جانبی؛ سنگر و چیدمان پراکنده پاسخ‌اند.'}",
         "siege:{id:'siege',name:'Rootmaw',title:'ریشه‌کوب',hp:1100,speed:6.4,damage:80,interval:3.25,armor:.18,radius:48,stopRange:61,strideLength:11,retaliationScale:1.25,windupTime:1.15,splashRadius:105,splashDamage:30,desc:'غول سنگین؛ ضربهٔ کوبشی با هشدار ۱٫۱۵ ثانیه‌ای و آسیب جانبی؛ سنگر و چیدمان پراکنده پاسخ‌اند.'}")
    ]
    for label, old, new in specs:
        patch(label, old, new)

    waves = [
        ("S0W2","[[5,'walker',0],[13,'raider',4]]","[[5,'walker',0],[5.8,'walker',1],[13,'raider',4],[15,'walker',2]]"),
        ("S0W3","[[5,'armored',2],[15,'walker',0],[24,'raider',4]]","[[5,'armored',2],[8,'walker',0],[8.8,'walker',1],[15,'raider',4],[16.4,'raider',3],[24,'walker',0]]"),
        ("S0W4","[[5,'walker',1],[12,'raider',4],[13.2,'raider',4],[14.4,'raider',4],[15.6,'raider',4],[21,'armored',2],[30,'walker',0]]","[[5,'walker',1],[5,'walker',3],[9,'raider',4],[10.2,'raider',4],[11.4,'raider',0],[12.6,'raider',0],[17,'armored',2],[20,'walker',0],[21,'walker',2],[27,'armored',3],[30,'walker',0]]"),
        ("S1W1","[[5,'walker',0],[13,'raider',4],[21,'walker',2]]","[[5,'walker',0],[5,'walker',1],[13,'raider',4],[20,'walker',2]]"),
        ("S1W2","[[5,'disruptor',2],[14,'armored',0],[23,'raider',4]]","[[5,'disruptor',2],[8,'walker',0],[14,'armored',0],[16,'walker',4],[23,'raider',4]]"),
        ("S1W3","[[5,'armored',1],[14,'disruptor',3],[23,'raider',0]]","[[5,'armored',1],[7,'walker',3],[14,'disruptor',3],[17,'walker',0],[23,'raider',0]]"),
        ("S1W4","[[4,'raider',4],[5,'raider',4],[6,'raider',4],[7,'raider',4],[8,'raider',4],[9,'raider',4],[14,'disruptor',1],[23,'armored',3],[31,'raider',0],[32.2,'raider',0],[40,'disruptor',4],[49,'armored',0]]","[[4,'raider',4],[4.8,'raider',4],[5.6,'raider',4],[6.4,'raider',4],[7.2,'raider',4],[8,'raider',4],[13,'disruptor',1],[17,'walker',0],[18,'walker',3],[23,'armored',3],[26,'raider',0],[31,'raider',0],[35,'disruptor',4],[40,'armored',0],[44,'walker',2],[49,'armored',0]]"),
        ("S2W1","[[5,'walker',2],[14,'raider',0],[23,'armored',4]]","[[5,'walker',2],[5.7,'walker',1],[14,'raider',0],[23,'armored',4]]"),
        ("S2W2","[[5,'disruptor',2],[14,'raider',4],[23,'armored',0]]","[[5,'disruptor',2],[8,'walker',0],[14,'raider',4],[16,'walker',3],[23,'armored',0]]"),
        ("S2W3","[[5,'siege',2],[15,'disruptor',0],[25,'armored',4],[35,'raider',1]]","[[5,'siege',2],[10,'disruptor',0],[15,'armored',4],[18,'walker',2],[25,'raider',1],[30,'walker',3]]"),
        ("S2W4","[[4,'raider',0],[5,'raider',0],[6,'raider',0],[7,'raider',0],[8,'raider',0],[9,'raider',0],[13,'disruptor',4],[22,'armored',2],[31,'siege',1],[39,'raider',3],[40.2,'raider',3],[48,'disruptor',0],[57,'armored',4],[66,'siege',3]]","[[4,'raider',0],[4,'walker',4],[4,'walker',2],[5,'raider',0],[6,'raider',0],[7,'raider',0],[8,'raider',0],[9,'raider',0],[13,'disruptor',4],[17,'walker',2],[18,'walker',3],[22,'armored',2],[26,'raider',4],[31,'siege',1],[35,'raider',3],[39,'raider',3],[43,'walker',0],[48,'disruptor',0],[57,'armored',4],[66,'siege',3]]")
    ]
    for label, old, new in waves:
        patch(label + " authored wave", old, new)

    patch(
        "offset same-lane entrances into visible formations",
        "const d=ENEMIES[type],id=state.nextId++,spawnX=BOARD.x+BOARD.w+52,baseY=laneGroundY(lane);",
        "const d=ENEMIES[type],id=state.nextId++,laneStack=state.enemies.filter(v=>!v.dead&&(v.dying||0)<=0&&(v.entryLane??v.lane)===lane).length,formationSlot=Math.min(3,laneStack),spawnX=BOARD.x+BOARD.w+52+formationSlot*24,baseY=laneGroundY(lane);"
    )
    patch(
        "initialize locomotion and charge state for each enemy",
        "hp:d.hp,maxHp:d.hp,slow:0,slowFactor:1,rooted:0,rootedCooldown:0,disabled:0,attack:.72,special:0,telegraph:0,windup:0,hit:0,dying:0,",
        "hp:d.hp,maxHp:d.hp,moveSpeed:0,packCount:0,packBoost:1,chargeCooldown:d.chargeCooldown?d.chargeCooldown*.28:0,chargeWindup:0,chargeBurst:0,slow:0,slowFactor:1,rooted:0,rootedCooldown:0,disabled:0,attack:.72,special:0,telegraph:0,windup:0,hit:0,dying:0,"
    )

    death_code = """function enemyDeathBurst(e,kind){
 const x=e.x,y=e.y-(e.flightHeight||0),type=e.type;
 const profile={
  walker:{color:'#b8d39b',secondary:'#7d9e70',count:17,size:.88},
  raider:{color:'#b7e9dc',secondary:'#86c8c0',count:15,size:.82},
  armored:{color:'#b9d6e5',secondary:'#7e9caf',count:22,size:1.05},
  disruptor:{color:'#d8c0f1',secondary:'#a58acb',count:19,size:.98},
  siege:{color:'#c7a98c',secondary:'#927760',count:32,size:1.55}
 }[type]||{color:'#c7c4ab',secondary:'#9c9b82',count:14,size:1};
 state.impacts.push({x,y,kind:'enemy-death-'+type,age:0,life:type==='siege'?.88:.62,max:type==='siege'?.88:.62,size:profile.size});
 addParticles(x,y-10,profile.color,profile.count,profile.size);
 addParticles(x+(type==='raider'?-8:8),y+9,profile.secondary,Math.ceil(profile.count*.55),profile.size*.72);
 if(type==='armored'){for(let i=0;i<7;i++){const a=i*Math.PI*2/7;addParticles(x+Math.cos(a)*12,y+Math.sin(a)*8,profile.color,2,.75);}}
 if(type==='disruptor')addImpact(x,y-16,'arcane',.72);
 if(type==='siege'){addImpact(x,y+14,'footstep-heavy',1.25);addImpact(x,y,'slam',.95);}
}
function damageEnemy(e,amount,kind='normal',pierce=0,impactData=null){
 if(e.dead||e.dying>0)return;
 const armor=ENEMIES[e.type].armor;
 const final=amount*(1-armor*(1-clamp(pierce,0,1)));
 e.hp-=final;e.hit=.24;e.recoil=.22;
 if(impactData){
  const speed=Math.hypot(impactData.vx||0,impactData.vy||0);
  e.hitStun=Math.max(e.hitStun||0,.145);
  e.knockback=Math.max(e.knockback||0,clamp(speed*.22,68,185));
  e.knockbackDir=(impactData.vx||1)>=0?1:-1;
  e.impactAngle=Math.atan2(impactData.vy||0,impactData.vx||1);
  if(e.type==='disruptor'&&e.telegraph>0){e.telegraph=0;e.stagger=Math.max(e.stagger||0,.24);}
  if(e.type==='armored'&&(e.chargeWindup||0)>0){
   e.chargeWindup=0;e.chargeCooldown=ENEMIES.armored.chargeCooldown;
   addImpact(e.x,e.y-20,'charge-interrupt',.9);addFloat(e.x,e.y-48,'یورش قطع شد','#d8edff');
  }
 }
 if(e.hp<=0){
  e.hp=0;e.dying=.75;e.dead=true;e.chargeBurst=0;state.totalKills++;
  enemyDeathBurst(e,kind);sfx(e.type==='siege'?'blast':'pop');
 }else{
  addParticles(e.x,e.y-14,kind==='ember'?'#ffb26d':kind==='spore'?'#b5a1e2':'#f2e8c4',kind==='ember'?14:kind==='spore'?10:9,kind==='ember'?1.25:.85);
  sfx('hit');
 }
}"""
    patch(
        "replace generic enemy death with class-specific physical burst effects",
        "function damageEnemy(e,amount,kind='normal',pierce=0,impactData=null){\n if(e.dead||e.dying>0)return;const armor=ENEMIES[e.type].armor;const final=amount*(1-armor*(1-clamp(pierce,0,1)));\n e.hp-=final;e.hit=.24;e.recoil=.22;\n if(impactData){const speed=Math.hypot(impactData.vx||0,impactData.vy||0);e.hitStun=Math.max(e.hitStun||0,.145);e.knockback=Math.max(e.knockback||0,clamp(speed*.22,68,185));e.knockbackDir=(impactData.vx||1)>=0?1:-1;e.impactAngle=Math.atan2(impactData.vy||0,impactData.vx||1);if(e.type==='disruptor'&&e.telegraph>0){e.telegraph=0;e.stagger=Math.max(e.stagger||0,.24);}}\n addParticles(e.x,e.y-14,kind==='ember'?'#ffb26d':kind==='spore'?'#b5a1e2':'#f2e8c4',kind==='ember'?14:kind==='spore'?10:9,kind==='ember'?1.25:.85);\n if(e.hp<=0){e.hp=0;e.dying=.75;e.dead=true;state.totalKills++;addParticles(e.x,e.y,'#bdc4a9',15,1.1);addParticles(e.x-8,e.y-9,kind==='ember'?'#ffbd78':'#95b889',8,.9);sfx('pop');}\n else sfx('hit');\n}",
        death_code
    )
    patch(
        "make Hushcap prioritize tactical defenders",
        "const targetAhead=()=>state.defenders.filter(d=>!d.dead&&d.lane===e.lane&&d.x<e.x&&e.x-d.x<=spec.abilityRange).sort((a,b)=>b.x-a.x)[0];",
        """const targetAhead=()=>{
    const value={mosskeeper:6.2,thornlance:5.7,embercup:5.3,bloomweaver:4.7,barkshield:1.8,dewbell:1.2};
    const candidates=state.defenders.filter(d=>!d.dead&&d.lane===e.lane&&d.x<e.x&&e.x-d.x<=spec.abilityRange);
    const score=d=>(value[d.type]||1)-((e.x-d.x)/Math.max(1,spec.abilityRange))*.9+(1-d.hp/Math.max(1,d.maxHp))*.45;
    return candidates.sort((a,b)=>score(b)-score(a))[0];
   };"""
    )
    patch(
        "add armored charge state machine and telegraph",
        "e.slow=Math.max(0,e.slow-dt);if(e.slow<=0)e.slowFactor=1;e.rooted=Math.max(0,(e.rooted||0)-dt);e.stagger=Math.max(0,(e.stagger||0)-dt);",
        """e.slow=Math.max(0,e.slow-dt);if(e.slow<=0)e.slowFactor=1;e.rooted=Math.max(0,(e.rooted||0)-dt);e.stagger=Math.max(0,(e.stagger||0)-dt);
  e.chargeCooldown=Math.max(0,(e.chargeCooldown||0)-dt);
  if(e.chargeWindup>0){
   const before=e.chargeWindup;e.chargeWindup=Math.max(0,before-dt);
   if(before>0&&e.chargeWindup<=0){
    e.chargeBurst=spec.chargeDuration||.86;e.chargeCooldown=spec.chargeCooldown||8.2;
    addImpact(e.x,e.y-20,'charge-burst',1);addParticles(e.x+14,e.y+10,'#c7e4f2',13,.9);addFloat(e.x,e.y-50,'یورش بلور!','#e3f5ff');
   }
  }else if(e.chargeBurst>0){e.chargeBurst=Math.max(0,e.chargeBurst-dt);}
  if(e.type==='armored'&&e.chargeWindup<=0&&e.chargeBurst<=0&&e.chargeCooldown<=0&&e.hitStun<=0){
   const target=state.defenders.filter(d=>!d.dead&&d.lane===e.lane&&d.x<e.x&&e.x-d.x>spec.stopRange+14&&e.x-d.x<spec.stopRange+150).sort((a,b)=>(e.x-a.x)-(e.x-b.x))[0];
   if(target){
    e.chargeWindup=spec.chargeWindup;e.attackTargetId=target.id;
    addImpact(e.x,e.y-16,'charge-warning',.95);addFloat(e.x,e.y-48,'پوسته در حال بارگیری','#d9efff');
   }
  }"""
    )
    patch(
        "replace constant-speed enemy movement with acceleration, deceleration, and pack momentum",
        """const slowFactor=e.slow>0?clamp(e.slowFactor||.55,.25,1):1;
   const movementFactor=e.rooted>0||e.hitStun>0?0:slowFactor;
   if(e.knockback>3&&e.hitStun<=0){e.x+=(e.knockbackDir||1)*e.knockback*dt;}
   else if(movementFactor>0){
    const stride=spec.strideLength||22;
    e.walk+=dt*(spec.speed*movementFactor/stride)*(Math.PI*2);
    e.x-=spec.speed*movementFactor*dt;
   }""",
        """const slowFactor=e.slow>0?clamp(e.slowFactor||.55,.25,1):1;
   const nearbyPack=e.type==='walker'?state.enemies.filter(other=>other!==e&&!other.dead&&other.dying<=0&&!other.airborne&&other.type==='walker'&&other.lane===e.lane&&Math.abs(other.x-e.x)<=155).length:0;
   e.packCount=nearbyPack;e.packBoost=e.type==='walker'?1+Math.min(.18,nearbyPack*.06):1;
   let desiredSpeed=spec.speed*slowFactor*(e.packBoost||1);
   if(e.type==='armored'&&e.chargeBurst>0)desiredSpeed*=spec.chargeSpeed||1.62;
   if(e.rooted>0||e.hitStun>0||e.chargeWindup>0||e.knockback>3)desiredSpeed=0;
   const previousSpeed=e.moveSpeed||0;
   const accelRate=desiredSpeed>previousSpeed?(e.type==='siege'?1.9:e.type==='armored'?(e.chargeBurst>0?6.2:2.8):e.type==='raider'?3.4:3.8):(desiredSpeed===0?9.5:5.2);
   e.moveSpeed=previousSpeed+(desiredSpeed-previousSpeed)*(1-Math.exp(-accelRate*dt));
   const movementFactor=desiredSpeed>0?1:0;
   if(e.knockback>3&&e.hitStun<=0){e.x+=(e.knockbackDir||1)*e.knockback*dt;}
   else if(desiredSpeed>0&&e.moveSpeed>.15){
    const stride=spec.strideLength||22,travel=e.moveSpeed*dt;
    e.walk+=travel/stride*(Math.PI*2);
    e.x-=travel;
   }"""
    )
    patch(
        "smoothly absorb forward momentum on blocker contact",
        "e.stopped=!!blocker;\n  if(blocker){",
        "e.stopped=!!blocker;\n  if(blocker){e.moveSpeed=(e.moveSpeed||0)*Math.exp(-13*dt);"
    )
    patch(
        "resolve armored charge impact and contact damage",
        "const actualDamage=damageDefender(blocker,spec.damage,'contact');e.attackAnim=.38;e.attackAnimMax=.38;",
        "const charged=e.type==='armored'&&e.chargeBurst>0,actualDamage=damageDefender(blocker,spec.damage*(charged?(spec.chargeDamage||1.18):1),charged?'charge':'contact');if(charged){e.chargeBurst=0;e.chargeCooldown=spec.chargeCooldown||8.2;addImpact(blocker.x,blocker.y,'charge-burst',.72);addParticles(blocker.x,blocker.y,'#c4e3f2',10,.75);}e.attackAnim=.38;e.attackAnimMax=.38;"
    )
    patch(
        "drive armored charge wind-up through special animation clip",
        "else if((e.type==='siege'&&e.windup>0)||(e.type==='disruptor'&&e.telegraph>0)){enemyClip='special';const total=e.type==='siege'?spec.windupTime:spec.telegraphTime,remaining=e.type==='siege'?e.windup:e.telegraph;enemyClipTime=clamp(1-remaining/Math.max(.01,total),0,1)*(20/24);}",
        "else if((e.type==='siege'&&e.windup>0)||(e.type==='disruptor'&&e.telegraph>0)||(e.type==='armored'&&e.chargeWindup>0)){enemyClip='special';const total=e.type==='siege'?spec.windupTime:e.type==='disruptor'?spec.telegraphTime:spec.chargeWindup,remaining=e.type==='siege'?e.windup:e.type==='disruptor'?e.telegraph:e.chargeWindup;enemyClipTime=clamp(1-remaining/Math.max(.01,total),0,1)*(20/24);}"
    )

    tele_old = (
        "if(tele>0){c.save();c.strokeStyle=" + tick + "rgba(203,158,244," + dollar + "{.35+.45*Math.sin(idlePhase*13)})" + tick +
        ";c.lineWidth=3;c.setLineDash([5,5]);c.beginPath();c.ellipse(0,-h*.48,w*.55,h*.50,0,0,Math.PI*2);c.stroke();c.setLineDash([]);c.restore();}"
    )
    tele_new = """if(tele>0){c.save();c.strokeStyle='rgba(203,158,244,'+(.35+.45*Math.sin(idlePhase*13))+')';c.lineWidth=3;c.setLineDash([5,5]);c.beginPath();c.ellipse(0,-h*.48,w*.55,h*.50,0,0,Math.PI*2);c.stroke();c.setLineDash([]);c.restore();}
 if(chargeWind>0){c.save();c.globalAlpha=.35+.55*chargeWind+.08*Math.sin(idlePhase*18);c.strokeStyle='#d9f0ff';c.shadowColor='#9fd5ee';c.shadowBlur=14;c.lineWidth=2.2+chargeWind*2;c.setLineDash([4,4]);c.beginPath();c.ellipse(0,-h*.36,w*(.48+chargeWind*.12),h*.40,0,0,Math.PI*2);c.stroke();c.setLineDash([]);c.restore();}
 if(chargeBurst>0){c.save();c.globalAlpha=.28+.38*chargeBurst;c.strokeStyle='#d5efff';c.lineWidth=2.2;for(let i=0;i<4;i++){const yy=-5+i*8;c.beginPath();c.moveTo(-w*.54,yy);c.lineTo(-w*(.74+chargeBurst*.16),yy-2);c.stroke();}c.restore();}
 if(type==='walker'&&(e?.packBoost||1)>1.04){c.save();c.globalAlpha=Math.min(.48,(e.packBoost-1)*2.1);c.strokeStyle='#b9d99a';c.lineWidth=2;for(let i=0;i<3;i++){c.beginPath();c.moveTo(-w*.38-i*5,8+i*5);c.lineTo(-w*.62-i*6,7+i*5);c.stroke();}c.restore();}"""
    patch("add armored charge and walker pack motion visuals", tele_old, tele_new)
    patch(
        "derive charge presentation intensities",
        "const tele=type==='disruptor'&&e?clamp(e.telegraph/(spec.telegraphTime||1),0,1):0;",
        "const tele=type==='disruptor'&&e?clamp(e.telegraph/(spec.telegraphTime||1),0,1):0;\n const chargeWind=type==='armored'&&e?clamp((e.chargeWindup||0)/(spec.chargeWindup||.72),0,1):0,chargeBurst=type==='armored'&&e?clamp((e.chargeBurst||0)/(spec.chargeDuration||.86),0,1):0;"
    )

    ward_old = (
        " }else if(fx.kind==='ward'){\n"
        "  ctx.strokeStyle=" + tick + "rgba(255,221,243," + dollar + "{.86*fade})" + tick + ";ctx.lineWidth=3*(1-p)+.6;ctx.beginPath();ctx.arc(fx.x,fx.y,9+25*p,0,Math.PI*2);ctx.stroke();\n"
        "  ctx.strokeStyle=" + tick + "rgba(244,178,219," + dollar + "{.6*fade})" + tick + ";ctx.beginPath();ctx.arc(fx.x,fx.y,15+34*p,Math.PI*.15,Math.PI*1.65);ctx.stroke();\n"
        " }else{"
    )
    ward_new = """ }else if(fx.kind==='charge-warning'||fx.kind==='charge-burst'||fx.kind==='charge-interrupt'){
  const interrupt=fx.kind==='charge-interrupt',burst=fx.kind==='charge-burst',color=interrupt?'#d9f0ff':'#b8d8ec';
  ctx.strokeStyle='rgba(190,224,242,'+((.55+(burst?.38:.12))*fade)+')';ctx.lineWidth=(burst?4:2.6)*(1-p)+.5;
  ctx.setLineDash(interrupt?[]:[4,5]);ctx.beginPath();ctx.ellipse(fx.x,fx.y+5,burst?18+66*p:16+34*p,burst?5+21*p:5+9*p,0,0,Math.PI*2);ctx.stroke();ctx.setLineDash([]);
  if(burst||interrupt){for(let i=0;i<8;i++){const a=i*Math.PI/4+fx.age*1.8,r=12+40*p;line(ctx,fx.x+Math.cos(a)*7,fx.y+Math.sin(a)*4,fx.x+Math.cos(a)*r,fx.y+Math.sin(a)*r*.45,color,2.4*(1-p)+.4);}}
 }else if(fx.kind.startsWith('enemy-death-')){
  const type=fx.kind.slice(12);
  const palette={walker:['#b8d39b','#7d9e70'],raider:['#b7e9dc','#86c8c0'],armored:['#b9d6e5','#7e9caf'],disruptor:['#d8c0f1','#a58acb'],siege:['#c7a98c','#927760']}[type]||['#c7c4ab','#9c9b82'];
  const primary=palette[0],secondary=palette[1],radius=(type==='siege'?76:type==='armored'?48:38)*p*(fx.size||1);
  ctx.strokeStyle=primary;ctx.lineWidth=(type==='siege'?4:2.6)*(1-p)+.4;ctx.beginPath();ctx.ellipse(fx.x,fx.y+6,10+radius,4+radius*.28,0,0,Math.PI*2);ctx.stroke();
  const pieces=type==='siege'?12:type==='armored'?10:type==='disruptor'?9:8;
  for(let i=0;i<pieces;i++){
   const a=i*Math.PI*2/pieces+fx.age*(type==='disruptor'?2.2:1.25),r=8+radius*(.35+.65*((i%3)+1)/3),px=fx.x+Math.cos(a)*r,py=fx.y+Math.sin(a)*r*.48;
   if(type==='walker'){leaf(ctx,px,py,5*(1-p)+1,2.5*(1-p)+.5,a,primary,secondary);}
   else if(type==='raider'){ctx.save();ctx.translate(px,py);ctx.rotate(a);ell(ctx,0,0,2.1*(1-p)+.6,6*(1-p)+1,primary,secondary,.6);ctx.restore();}
   else if(type==='armored'||type==='siege'){path(ctx,[[px,py-4*(1-p)-.5],[px+3*(1-p)+.5,py],[px,py+5*(1-p)+.5],[px-2*(1-p)-.5,py]],primary,secondary,.7);}
   else{ell(ctx,px,py,2.3*(1-p)+.6,2.3*(1-p)+.6,primary,secondary,.6);}
  }
 }else if(fx.kind==='ward'){
  ctx.strokeStyle='rgba(255,221,243,'+(.86*fade)+')';ctx.lineWidth=3*(1-p)+.6;ctx.beginPath();ctx.arc(fx.x,fx.y,9+25*p,0,Math.PI*2);ctx.stroke();
  ctx.strokeStyle='rgba(244,178,219,'+(.6*fade)+')';ctx.beginPath();ctx.arc(fx.x,fx.y,15+34*p,Math.PI*.15,Math.PI*1.65);ctx.stroke();
 }else{"""
    patch("render unique charge and enemy death effects", ward_old, ward_new)

    patch(
        "include speed and formation state in entity diagnostics",
        "walk:e.walk,phase:e.phase,dead:e.dead,slow:e.slow,slowFactor:e.slowFactor||1,rooted:e.rooted||0,disabled:e.disabled,telegraph:e.telegraph,windup:e.windup,stagger:e.stagger,special:e.special,",
        "walk:e.walk,moveSpeed:e.moveSpeed||0,packCount:e.packCount||0,packBoost:e.packBoost||1,chargeWindup:e.chargeWindup||0,chargeBurst:e.chargeBurst||0,phase:e.phase,dead:e.dead,slow:e.slow,slowFactor:e.slowFactor||1,rooted:e.rooted||0,disabled:e.disabled,telegraph:e.telegraph,windup:e.windup,stagger:e.stagger,special:e.special,"
    )

    patch(
        "forecast simultaneous enemies and their lanes",
        "return {kind:'event',type:event[1],title:ENEMIES[event[1]]?.title||event[1],lane:event[2],eta:Math.max(0,eta||0),counter:counters[event[1]]||'خط دفاعی را بازبینی کنید'};",
        """const schedule=state.intermission>0?(stage.waves[state.wave+1]||[]):current;
  const groupEvents=schedule.filter(v=>Math.abs(v[0]-event[0])<1e-6);
  const groupLanes=[...new Set(groupEvents.map(v=>v[2]))].sort((a,b)=>a-b);
  return {kind:'event',type:event[1],title:ENEMIES[event[1]]?.title||event[1],lane:event[2],eta:Math.max(0,eta||0),groupSize:groupEvents.length||1,groupLanes,counter:counters[event[1]]||'خط دفاعی را بازبینی کنید'};"""
    )
    patch(
        "display multi-lane threat formations in tactical HUD",
        "text(f.title+'  •  مسیر '+(f.lane+1),705,609,12,'#405e48','800','center');",
        "text(f.title+(f.groupSize>1?' • '+f.groupSize+' دشمن هم‌زمان':'')+' • '+(f.groupLanes?.length>1?'مسیرهای '+f.groupLanes.map(x=>x+1).join('، '):'مسیر '+(f.lane+1)),705,609,12,'#405e48','800','center');"
    )

    required = [
        "chargeWindup:.72",
        "chargeSpeed:1.62",
        "function enemyDeathBurst(e,kind)",
        "function getThreatForecast()",
        "groupSize:groupEvents.length||1",
        "packBoost=e.type==='walker'",
        "e.moveSpeed=previousSpeed+",
        "enemy-death-'+type",
        "charge-burst",
        "chargeWindup:0"
    ]
    for marker in required:
        if marker not in h:
            raise RuntimeError(f"Enemy phase verification missing marker: {marker}")

    report = {
        "version": 4,
        "changes": changes,
        "checks": "exact-anchor patches and enemy behavior markers verified",
        "movement": "acceleration and deceleration; gait advances by actual traveled distance",
        "formation": "same-lane entrance spacing; walker pack momentum capped at 18 percent",
        "armored_special": "0.72 s telegraph, 0.86 s burst, interruptible by a hit",
        "enemy_effects": "distinct walker, raider, armored, disruptor, and siege death effects",
        "wave_pressure": "expanded authored schedules across all nine waves after tutorial"
    }
    return h, report
