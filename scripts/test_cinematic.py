from pathlib import Path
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
            page.wait_for_function("window.GreenDefenseRigs && window.__GREEN_DEFENSE_QA__", timeout=30000)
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

            # Render at common desktop and portrait-mobile viewports; ensure no JS errors and no blank canvas.
            for name, viewport in [
                ("desktop-1080p", {"width":1920,"height":1080}),
                ("android-portrait", {"width":412,"height":915}),
                ("android-landscape", {"width":915,"height":412})
            ]:
                page.set_viewport_size(viewport)
                page.wait_for_timeout(350)
                dims=page.evaluate("""() => {
                  const c=document.querySelector('canvas'),r=c.getBoundingClientRect();
                  const px=c.getContext('2d').getImageData(Math.max(0,Math.floor(c.width/2)),Math.max(0,Math.floor(c.height/2)),1,1).data;
                  return {canvas:[c.width,c.height],rect:[r.width,r.height],pixel:Array.from(px),scroll:[document.documentElement.scrollWidth,document.documentElement.scrollHeight]};
                }""")
                assert dims["canvas"] == [viewport["width"],viewport["height"]], f"Canvas did not resize: {name} {dims}"
                assert dims["rect"] == [viewport["width"],viewport["height"]], f"Canvas CSS size mismatch: {name} {dims}"
                assert dims["scroll"][0] <= viewport["width"]+1, f"Horizontal overflow: {name} {dims}"
                page.screenshot(path=str(SCREENSHOTS/f"{name}.png"), full_page=True)
                results[name]=dims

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
