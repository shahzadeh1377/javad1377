from __future__ import annotations


def replace_once(text: str, label: str, old: str, new: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one pointer-handler anchor, found {count}")
    return text.replace(old, new, 1)


def improve_touch_hit_targets(html: str) -> tuple[str, dict]:
    """Add touch-only edge tolerance while preserving exact mouse hit geometry."""
    old = """// Use the exact rendered hit region, topmost first.
 for(let i=hits.length-1;i>=0;i--){const h=hits[i];if(p.x>=h.x&&p.x<=h.x+h.w&&p.y>=h.y&&p.y<=h.y+h.h){h.fn();return;}}"""
    new = """// Exact rendered hit regions always win; mouse geometry remains unchanged.
 let exactHit=null;
 for(let i=hits.length-1;i>=0;i--){
  const h=hits[i];
  if(p.x>=h.x&&p.x<=h.x+h.w&&p.y>=h.y&&p.y<=h.y+h.h){exactHit=h;break;}
 }
 if(exactHit){exactHit.fn();return;}
 // Touch and pen get a bounded, nearest-target extension to a 44 CSS-pixel minimum.
 // The expansion is evaluated in CSS pixels after logical-to-device scaling, so it
 // remains consistent on portrait, landscape, high-DPI, and compact viewports.
 if(e.pointerType==='touch'||e.pointerType==='pen'){
  let nearestHit=null,nearestDistance=Infinity;
  for(let i=hits.length-1;i>=0;i--){
   const h=hits[i],scale=Math.max(.0001,view.scale);
   const minDimensionCss=Math.min(h.w,h.h)*scale;
   const slopCss=Math.min(22,Math.max(0,(44-minDimensionCss)*.5));
   const dx=Math.max(0,Math.abs(p.x-(h.x+h.w*.5))-h.w*.5);
   const dy=Math.max(0,Math.abs(p.y-(h.y+h.h*.5))-h.h*.5);
   const distanceCss=Math.hypot(dx*scale,dy*scale);
   if(distanceCss<=slopCss+.001&&distanceCss<nearestDistance){
    nearestHit=h;nearestDistance=distanceCss;
   }
  }
  if(nearestHit){nearestHit.fn();return;}
 }"""
    upgraded = replace_once(html, "touch-only hit target expansion", old, new)
    report = {
        "version": 12,
        "change": "touch/pen-only nearest-region fallback; exact hit regions remain first priority",
        "minimumTargetCssPixels": 44,
        "maximumExpansionPerEdgeCssPixels": 22,
        "mouseBehavior": "unchanged; no expanded hit fallback for mouse pointers",
        "overlapResolution": "nearest hit-region edge, with topmost draw order as deterministic tie-breaker",
        "coordinateSpace": "CSS pixels derived from the existing logical canvas scale",
        "checks": [
            {"check": "exact hit geometry still has first priority", "passed": "if(exactHit){exactHit.fn();return;}" in upgraded},
            {"check": "expansion is touch/pen only", "passed": "if(e.pointerType==='touch'||e.pointerType==='pen')" in upgraded},
            {"check": "bounded nearest-region resolution", "passed": "distanceCss<=slopCss+.001&&distanceCss<nearestDistance" in upgraded},
        ],
        "productionBalanceChanged": False,
    }
    if not all(item["passed"] for item in report["checks"]):
        raise RuntimeError("Phase 12 touch-input contract did not survive assembly")
    return upgraded, report
