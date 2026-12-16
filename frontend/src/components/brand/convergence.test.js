import { describe, it, expect } from 'vitest';
import { DURATION, WHITE_START, eligible, handoff, reelPosition } from './convergence';
describe('Convergence timeline',()=>{
  it('never intercepts deep links, OAuth or assessment routes',()=>{
    expect(eligible('/')).toBe(true);
    expect(eligible('/dashboard')).toBe(true);
    expect(eligible('/login')).toBe(true);
    for(const p of ['/auth/callback','/prepare/assessment/1','/reset-password','/admin','/prepare'])expect(eligible(p)).toBe(false);
    expect(eligible('/','?code=abc')).toBe(false);
    expect(eligible('/login','','#access_token=abc')).toBe(false);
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
