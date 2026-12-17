import { describe, it, expect, vi } from 'vitest';
import { DURATION, PLAYBACK_DURATION, WHITE_START, eligible, handoff, reelPosition, timelineTime, renderSize, makeRenderer } from './convergence';
describe('Convergence timeline',()=>{
  it('never intercepts deep links, OAuth or assessment routes',()=>{
    expect(eligible('/')).toBe(true);
    expect(eligible('/dashboard')).toBe(false);
    expect(eligible('/login')).toBe(false);
    expect(eligible('/','?utm_source=college','#learning')).toBe(true);
    expect(eligible('/','','#access_token=abc')).toBe(false);
    for(const p of ['/auth/callback','/prepare/assessment/1','/reset-password','/admin','/prepare'])expect(eligible(p)).toBe(false);
    expect(eligible('/','?code=abc')).toBe(false);
    expect(eligible('/login','','#access_token=abc')).toBe(false);
  });
  it('compresses the original choreography into 6.6 seconds with a direct dissolve',()=>{
    expect(PLAYBACK_DURATION).toBe(6.6);
    expect(timelineTime(0)).toBe(0);
    expect(timelineTime(3.3)).toBeCloseTo(DURATION/2);
    expect(timelineTime(6.6)).toBe(DURATION);
  });
  it('caps canvas backing pixels for large displays and high-DPR phones',()=>{
    for(const [w,h,dpr] of [[1920,1080,2],[390,844,3],[3840,2160,2]]){
      const [rw,rh]=renderSize(w,h,dpr);expect(rw*rh).toBeLessThanOrEqual(1050000);expect(rw/rh).toBeCloseTo(w/h,1);
    }
  });
  it('reverses actual reel travel and ends on the final glyph',()=>{
    expect(reelPosition(.29,12,0)).toBeGreaterThan(reelPosition(.47,12,0));
    for(let i=0;i<10;i++){expect(reelPosition(0,14,i)).toBe(0);expect(reelPosition(1,14,i)).toBe(14);}
  });
  it('dissolves directly into the landing without flashing white',()=>{
    expect(handoff(WHITE_START)).toEqual({white:0,opacity:1});
    expect(handoff(DURATION)).toEqual({white:0,opacity:0});
    let prev=1;
    for(let q=WHITE_START;q<=DURATION;q+=.01){const h=handoff(q);expect(h.white).toBe(0);expect(h.opacity).toBeLessThanOrEqual(prev+1e-9);prev=h.opacity;}
  });
});
describe('Restored original renderer',()=>{
 it('renders every phase on a bounded mobile canvas',()=>{
  const ctx=new Proxy({}, {get(t,k){if(k==='measureText')return ()=>({width:75,actualBoundingBoxAscent:90,actualBoundingBoxDescent:12});if(k==='createLinearGradient'||k==='createRadialGradient')return ()=>({addColorStop:vi.fn()});return t[k]||(t[k]=vi.fn());}});
  const spy=vi.spyOn(HTMLCanvasElement.prototype,'getContext').mockReturnValue(ctx);
  const c=document.createElement('canvas');Object.defineProperties(c,{clientWidth:{value:390},clientHeight:{value:844}});
  let r;try{r=makeRenderer(c);for(let f=0;f<=444;f+=3)r.draw(f/60);expect(ctx.drawImage).toHaveBeenCalled();expect(c.width*c.height).toBeLessThanOrEqual(1050000);}finally{r?.dispose();spy.mockRestore();}
 });
});