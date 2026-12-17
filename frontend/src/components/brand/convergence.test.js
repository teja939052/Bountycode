import { describe, it, expect, vi } from 'vitest';
import { DURATION, PLAYBACK_DURATION, WHITE_START, eligible, handoff, reelPosition, timelineTime, renderSize, motionPose, lockTime, sceneWeights, makeRenderer } from './convergence';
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
  it('compresses the original choreography into 6 seconds without skipping the white phase',()=>{
    expect(PLAYBACK_DURATION).toBe(6);
    expect(timelineTime(0)).toBe(0);
    expect(timelineTime(3)).toBeCloseTo(DURATION/2);
    expect(timelineTime(6)).toBe(DURATION);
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
  it('washes to white before fading into the real app',()=>{
    expect(handoff(WHITE_START)).toEqual({white:0,opacity:1});
    expect(handoff(7.07).white).toBeCloseTo(1);
    expect(handoff(7.07).opacity).toBe(1);
    expect(handoff(DURATION).opacity).toBeCloseTo(0);
    expect(handoff(DURATION).white).toBe(1);
  });
});

describe('Cinematic depth and final wordmark',()=>{
  it('locks all letters center-out with no non-finite transforms or negative scales',()=>{
    expect(lockTime(5)).toBeLessThan(lockTime(0));
    expect(lockTime(4)).toBeLessThan(lockTime(9));
    for(let i=0;i<10;i++){
      for(let q=0;q<=DURATION;q+=.017){
        const p=motionPose(q,i);
        for(const k of ['x','y','angle','scale','alpha'])expect(Number.isFinite(p[k])).toBe(true);
        expect(p.scale).toBeGreaterThan(0);
      }
      const p=motionPose(6.5,i);expect(p.locked).toBe(true);expect(p.x).toBeCloseTo(0,3);expect(p.y).toBeCloseTo(0);expect(p.scale).toBe(1);
    }
  });
  it('crossfades illustrated panels into a static identity before the white handoff',()=>{
    expect(sceneWeights(0).panels).toBe(1);
    expect(sceneWeights(1.5).macro).toBe(1);
    expect(sceneWeights(WHITE_START)).toEqual({panels:0,macro:0,letters:1,metal:1,seal:1});
  });
  it('exercises all rendering phases with a Canvas API test double',()=>{
    const gradient={addColorStop:vi.fn()};
    const context=new Proxy({}, {get(target,key){
      if(key==='measureText')return ()=>({width:75,actualBoundingBoxAscent:90,actualBoundingBoxDescent:0});
      if(key==='createLinearGradient'||key==='createRadialGradient')return ()=>gradient;
      return target[key]||(target[key]=vi.fn());
    }});
    const spy=vi.spyOn(HTMLCanvasElement.prototype,'getContext').mockReturnValue(context);
    const canvas=document.createElement('canvas');
    Object.defineProperties(canvas,{clientWidth:{value:390},clientHeight:{value:844}});
    let r;
    try{r=makeRenderer(canvas);for(const q of [0,.3,1.2,1.8,2.35,3.1,4.62,5.1,5.6,6.65])r.draw(q);
      expect(context.drawImage).toHaveBeenCalled();expect(canvas.width*canvas.height).toBeLessThanOrEqual(1050000);
    }finally{r?.dispose();spy.mockRestore();}
  });
});
