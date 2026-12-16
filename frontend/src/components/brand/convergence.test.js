import { describe, it, expect } from 'vitest';
import { DURATION, PLAYBACK_DURATION, WHITE_START, eligible, handoff, reelPosition, timelineTime, renderSize } from './convergence';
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
  it('compresses the original choreography into 4.8 seconds without skipping the white phase',()=>{
    expect(PLAYBACK_DURATION).toBe(4.8);
    expect(timelineTime(0)).toBe(0);
    expect(timelineTime(2.4)).toBeCloseTo(DURATION/2);
    expect(timelineTime(4.8)).toBe(DURATION);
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
