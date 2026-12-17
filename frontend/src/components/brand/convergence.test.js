import {describe,it,expect,vi} from 'vitest';
import {DURATION,PLAYBACK_DURATION,WHITE_START,eligible,handoff,reelPosition,timelineTime,renderSize,motionPose,lockTime,makeRenderer} from './convergence';
describe('Quiet Forge',()=>{
 it('replays only on eligible landing documents',()=>{
  expect(eligible('/')).toBe(true);expect(eligible('/','?utm_source=college','#learning')).toBe(true);
  for(const p of ['/dashboard','/login','/auth/callback','/prepare/assessment/1','/reset-password','/admin','/prepare'])expect(eligible(p)).toBe(false);
  expect(eligible('/','?code=abc')).toBe(false);expect(eligible('/','','#access_token=abc')).toBe(false);
 });
 it('dissolves gradually directly to the page without a flash',()=>{
  expect(PLAYBACK_DURATION).toBe(6.6);expect(timelineTime(0)).toBe(0);expect(timelineTime(3.3)).toBeCloseTo(DURATION/2);expect(timelineTime(6.6)).toBe(DURATION);
  expect(handoff(WHITE_START)).toEqual({white:0,opacity:1});expect(handoff(DURATION)).toEqual({white:0,opacity:0});
  let prev=1;for(let q=WHITE_START;q<=DURATION;q+=.01){const h=handoff(q);expect(h.white).toBe(0);expect(h.opacity).toBeLessThanOrEqual(prev+1e-10);expect(prev-h.opacity).toBeLessThan(.025);prev=h.opacity;}
 });
 it('bounds backing pixels',()=>{
  for(const [w,h,dpr] of [[1920,1080,2],[390,844,3],[3840,2160,2]]){const [a,b]=renderSize(w,h,dpr);expect(a*b).toBeLessThanOrEqual(1050000);expect(a/b).toBeCloseTo(w/h,1);}
 });
 it('reverses gently and settles before the cached title appears',()=>{
  expect(reelPosition(.43,1,0)).toBeGreaterThan(reelPosition(.62,1,0));expect(lockTime(4)).toBeLessThan(lockTime(0));expect(lockTime(5)).toBeLessThan(lockTime(9));
  for(let i=0;i<10;i++){let prev=motionPose(0,i);for(let q=0;q<=DURATION;q+=1/60){const p=motionPose(q,i);for(const k of ['x','y','angle','scale','alpha'])expect(Number.isFinite(p[k])).toBe(true);expect(Math.abs(p.x-prev.x)).toBeLessThan(3);expect(Math.abs(p.y-prev.y)).toBeLessThan(3);expect(Math.abs(p.angle-prev.angle)).toBeLessThan(.01);prev=p;}
   const p=motionPose(4.1,i);expect(p.x).toBeCloseTo(0);expect(p.y).toBeCloseTo(0);expect(p.angle).toBeCloseTo(0);expect(p.scale).toBe(1);expect(p.alpha).toBe(1);expect(p.locked).toBe(true);
  }
 });
 it('exercises all rendering phases with a canvas test double',()=>{
  const ctx=new Proxy({}, {get(t,k){if(k==='measureText')return ()=>({width:75});if(k==='createLinearGradient'||k==='createRadialGradient')return ()=>({addColorStop:vi.fn()});return t[k]||(t[k]=vi.fn());}});
  const spy=vi.spyOn(HTMLCanvasElement.prototype,'getContext').mockReturnValue(ctx);
  const canvas=document.createElement('canvas');Object.defineProperties(canvas,{clientWidth:{value:390},clientHeight:{value:844}});
  let r;try{r=makeRenderer(canvas);for(let q=0;q<=DURATION;q+=.1)r.draw(q);expect(ctx.drawImage).toHaveBeenCalled();expect(canvas.width*canvas.height).toBeLessThanOrEqual(1050000);}finally{r?.dispose();spy.mockRestore();}
 });
});