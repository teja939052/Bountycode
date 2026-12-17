// Convergence: original BountyCode cinematic identity. No remote assets or audio.
// All positions are functions of elapsed time, including the white handoff.
export const DURATION = 6.6;
export const WHITE_START = 5.4;
export const PLAYBACK_DURATION = 6.6;
export const INTRO_END_EVENT = 'bountycode:convergence-end';
let started = false;
export function timelineTime(elapsed) { return clamp(elapsed/PLAYBACK_DURATION)*DURATION; }
export function renderSize(width,height,dpr=1) {
  const w=Math.max(1,width), h=Math.max(1,height);
  const scale=Math.min(Math.max(1,dpr),1.5,Math.sqrt(1050000/(w*h)));
  return [Math.max(1,Math.floor(w*scale)),Math.max(1,Math.floor(h*scale))];
}
export const clamp = v => Math.max(0, Math.min(1, v));
export const smooth = v => { v=clamp(v); return v*v*v*(v*(v*6-15)+10); };
const mix = (a,b,p) => a+(b-a)*p;
const hash = n => { const z=Math.sin(n*127.1+311.7)*43758.5453; return z-Math.floor(z); };
export function eligible(path, search='', hashValue='') {
  // Replay on every new landing document, including reloads and ordinary anchors.
  // Never interrupt auth callbacks or protected routes.
  const blocked=['code','access_token','refresh_token','error','error_code','token_hash','type'];
  const query=new URLSearchParams(search), fragment=new URLSearchParams(hashValue.replace(/^#/,''));
  return path==='/' && !blocked.some(key=>query.has(key)||fragment.has(key));
}

const W=1440,H=704,CELL=124,word='BOUNTYCODE',TX=100,TY=252;
const ramp=(q,a,b)=>smooth((q-a)/(b-a));
export function handoff(q){return {white:0,opacity:1-ramp(q,WHITE_START,DURATION)};}
export function reelPosition(p,total,i){
  const a=[[0,0],[.43,.64],[.62,.53],[1,1]];p=clamp(p);
  for(let j=1;j<a.length;j++)if(p<=a[j][0]){const [t0,v0]=a[j-1],[t1,v1]=a[j];return total*mix(v0,v1,smooth((p-t0)/(t1-t0)));}
  return total;
}
export function lockTime(i){return 3.40+Math.abs(i-4.5)*.14+(i<5?0:.025);}
export function motionPose(q,i){
  const begin=.24+Math.abs(i-4.5)*.06,end=lockTime(i);
  const p=clamp((q-begin)/(end-begin)),rest=1-reelPosition(p,1,i),side=i<5?-1:1;
  return {x:side*rest*(18+Math.abs(i-4.5)*8),y:(i%2?1:-1)*rest*(42+i%3*12),
    angle:side*rest*.075,scale:1+rest*.025,alpha:ramp(q,begin,begin+.68),locked:q>=end};
}
const glyph={
 B:[[[0,0],[43,0],[61,17],[61,36],[45,51],[0,51]],[[45,51],[69,71],[69,87],[51,104],[0,104],[0,0]]],
 O:[[[18,0],[52,0],[70,18],[70,86],[52,104],[18,104],[0,86],[0,18],[18,0]]],
 U:[[[0,0],[0,85],[19,104],[51,104],[70,85],[70,0]]],
 N:[[[0,104],[0,0],[70,104],[70,0]]],
 T:[[[0,0],[70,0]],[[35,0],[35,104]]],
 Y:[[[0,0],[35,49],[70,0]],[[35,49],[35,104]]],
 C:[[[70,0],[18,0],[0,18],[0,86],[18,104],[70,104]]],
 D:[[[0,0],[42,0],[70,28],[70,76],[42,104],[0,104],[0,0]]],
 E:[[[70,0],[0,0],[0,104],[70,104]],[[0,52],[52,52]]]
};
function layer(w,h){const c=document.createElement('canvas');c.width=w;c.height=h;return c;}
function stroke(g,pts,color,width=1){g.beginPath();pts.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.lineWidth=width;g.strokeStyle=color;g.stroke();}
function gradient(g,x0,y0,x1,y1,stops){const a=g.createLinearGradient(x0,y0,x1,y1);for(const [p,c] of stops)a.addColorStop(p,c);return a;}
function metalGlyph(ch){
  const c=layer(CELL,164),g=c.getContext('2d');g.translate(27,29);g.lineJoin='bevel';g.lineCap='square';
  const face=gradient(g,0,0,60,104,[[0,'#b39673'],[.24,'#d5bd99'],[.47,'#876447'],[.72,'#c9a87f'],[1,'#e0c8a2']]);
  for(const pts of glyph[ch]){
    g.save();g.translate(2,2);stroke(g,pts,'#2a1a12',11.5);g.restore();
    stroke(g,pts,'#6a4c33',10.3);stroke(g,pts,face,7.7);
    g.save();g.translate(-1.6,-1.15);stroke(g,pts,'#eed6b3',.95);g.restore();
    g.save();g.translate(1.9,1.3);stroke(g,pts,'#805939',.9);g.restore();
  }
  g.globalCompositeOperation='destination-out';
  if(ch==='B'||ch==='T'||ch==='C'||ch==='E')stroke(g,[[58,-6],[69,6]],'#fff',2);
  g.globalCompositeOperation='source-over';return c;
}
function oldGlyph(ch,i){
  const c=layer(CELL,164),g=c.getContext('2d');
  g.font='96px '+(i%2?'Georgia':'"Times New Roman"');g.textAlign='center';g.textBaseline='middle';
  const m=g.measureText(ch);g.translate(CELL/2,80);g.scale(Math.min(1,80/Math.max(1,m.width)),1.04);
  g.fillStyle='#927655';g.fillText(ch,0,0);return c;
}
export function makeRenderer(canvas){
  const x=canvas.getContext('2d',{alpha:false});if(!x)throw Error('Canvas unavailable');
  const glyphs=[...word].map((ch,i)=>({metal:metalGlyph(ch),old:oldGlyph(ch,i)}));
  const final=layer(CELL*word.length,164),fg=final.getContext('2d');
  glyphs.forEach((a,i)=>fg.drawImage(a.metal,i*CELL,0));
  const sweep=layer(final.width,164),sg=sweep.getContext('2d');
  const atmosphere=layer(720,352),ag=atmosphere.getContext('2d');
  ag.fillStyle='#0b0908';ag.fillRect(0,0,720,352);
  const glow=ag.createRadialGradient(360,176,12,360,176,345);
  glow.addColorStop(0,'#2c2118');glow.addColorStop(.6,'#17120f');glow.addColorStop(1,'#090807');
  ag.fillStyle=glow;ag.fillRect(0,0,720,352);
  for(let i=0;i<360;i++){ag.fillStyle=i%3?'#d0b18a0c':'#0000001c';ag.fillRect(hash(i+9)*720,hash(i+93)*352,1,.5);}
  let dirty=true,scale=1,ox=0,oy=0;const resize=()=>{dirty=true;};
  window.addEventListener('resize',resize,{passive:true});
  function size(){if(!dirty)return;dirty=false;
    const [w,h]=renderSize(canvas.clientWidth,canvas.clientHeight,window.devicePixelRatio||1);
    canvas.width=w;canvas.height=h;scale=Math.min(w/W,h/H);ox=(w-W*scale)/2;oy=(h-H*scale)/2;}
  function crop(a,x0,y0,w,h,dx,dy){if(w>.001&&h>.001)x.drawImage(a,x0,y0,w,h,dx,dy,w,h);}
  function assemble(q,i){
    const a=glyphs[i],p=motionPose(q,i),end=lockTime(i);if(p.alpha<=.001)return;
    const phase=ramp(q,end-1.9,end-.22),cut=CELL*phase;
    x.save();x.translate(TX+i*CELL+CELL/2+p.x,TY+82+p.y);x.rotate(p.angle);x.scale(p.scale,p.scale);x.globalAlpha=p.alpha;
    // A single controlled spatial replacement, rather than rapid font switching.
    if(phase<1)crop(a.old,cut,0,CELL-cut,164,cut-CELL/2,-82+(i%2?1:-1)*12*phase);
    if(phase>0){
      const gap=(1-ramp(q,end-1.05,end))*15;
      for(const [y,h,d] of [[0,54,-1],[54,56,1],[110,54,-1]])crop(a.metal,0,y,cut,h,-CELL/2+d*gap,-82+y);
    }
    x.restore();
  }
  function finish(q){
    x.drawImage(final,TX,TY);
    const p=ramp(q,4.12,4.85),pos=-170+(final.width+340)*p;
    if(p>0&&p<1){
      sg.clearRect(0,0,final.width,164);sg.drawImage(final,0,0);sg.globalCompositeOperation='source-in';
      sg.fillStyle=gradient(sg,pos-170,0,pos+170,164,[[0,'#fff1cf00'],[.5,'#fff1cf32'],[1,'#fff1cf00']]);
      sg.fillRect(0,0,final.width,164);sg.globalCompositeOperation='source-over';x.drawImage(sweep,TX,TY);
    }
  }
  function signature(q){
    const p=ramp(q,4.1,4.65),a=ramp(q,4.3,4.85);if(p<=0)return;
    x.save();x.globalAlpha=p*.82;
    stroke(x,[[720-456*p,430],[720-190*p,430]],'#92724e',.95);
    stroke(x,[[720+190*p,430],[720+456*p,430]],'#92724e',.95);
    for(const d of [-1,1]){const u=720+d*456*p;stroke(x,[[u,426],[u+d*5,430],[u,434]],'#c5a781',1);}
    x.globalAlpha=a;x.font='500 13px Arial';x.textAlign='center';x.textBaseline='middle';x.fillStyle='#cfb697';
    const motto=[...'MASTER THE UNKNOWN'];motto.forEach((c,i)=>x.fillText(c,720+(i-(motto.length-1)/2)*16,430));x.restore();
  }
  function draw(q){
    size();x.setTransform(1,0,0,1,0,0);x.globalAlpha=1;x.fillStyle='#0b0908';x.fillRect(0,0,canvas.width,canvas.height);
    x.drawImage(atmosphere,0,0,canvas.width,canvas.height);x.setTransform(scale,0,0,scale,ox,oy);
    const guide=ramp(q,0,.45)*(1-ramp(q,1.15,2.6));
    if(guide>.001){x.save();x.globalAlpha=guide*.52;stroke(x,[[720-380*guide,334],[720-260*guide,334]],'#947757',.8);stroke(x,[[720+260*guide,334],[720+380*guide,334]],'#947757',.8);x.restore();}
    if(q<4.1){for(let i=0;i<word.length;i++)assemble(q,i);}else finish(q);
    signature(q);x.globalAlpha=1;
  }
  return {draw,dispose:()=>window.removeEventListener('resize',resize)};
}
export function startConvergence(){
  if(started||!eligible(location.pathname,location.search,location.hash)||document.hidden||
     window.matchMedia?.('(prefers-reduced-motion: reduce)').matches)return;
  const root=document.getElementById('root');if(!root||document.getElementById('bc-convergence'))return;
  const overlay=document.createElement('div'),canvas=document.createElement('canvas'),skip=document.createElement('button');
  overlay.id='bc-convergence';overlay.setAttribute('role','dialog');overlay.setAttribute('aria-label','BountyCode opening');overlay.setAttribute('aria-modal','true');
  overlay.style.cssText='position:fixed;inset:0;z-index:2147483647;background:#030302;overflow:hidden;isolation:isolate;';
  canvas.style.cssText='display:block;width:100%;height:100%;';canvas.setAttribute('aria-hidden','true');
  skip.type='button';skip.textContent='Skip intro';skip.style.cssText='position:absolute;right:max(18px,env(safe-area-inset-right));bottom:max(18px,env(safe-area-inset-bottom));padding:12px 18px;border:1px solid #bda17f80;border-radius:6px;background:#080604;color:#e7d6be;font:500 12px system-ui;cursor:pointer;min-height:44px;';
  overlay.append(canvas,skip);
  let raf=0,timer=0,finished=false,renderer;const wasInert=root.inert;
  const previous=document.activeElement;
  function finish(){
    if(finished)return;finished=true;cancelAnimationFrame(raf);clearTimeout(timer);
    document.removeEventListener('keydown',onKey,true);document.removeEventListener('visibilitychange',onVisibility);
    window.removeEventListener('pagehide',finish);window.removeEventListener('popstate',finish);
    renderer?.dispose();root.inert=wasInert;overlay.remove();
    document.dispatchEvent(new Event(INTRO_END_EVENT));
    if(previous instanceof HTMLElement&&previous.isConnected&&previous!==document.body)previous.focus({preventScroll:true});
  }
  function onKey(e){if(e.key==='Escape'){e.preventDefault();finish();}else if(e.key==='Tab'){e.preventDefault();skip.focus({preventScroll:true});}}
  function onVisibility(){if(document.hidden)finish();}
  try{
    // Fail open: a renderer error must never prevent app startup or navigation.
    started=true;document.body.append(overlay);root.inert=true;
    skip.addEventListener('click',finish);document.addEventListener('keydown',onKey,true);
    document.addEventListener('visibilitychange',onVisibility);window.addEventListener('pagehide',finish);window.addEventListener('popstate',finish);
    skip.focus({preventScroll:true});
    // Give the overlay its first paint, then prepare the small cached renderer.
    // The separate application import is already in flight during these frames.
    timer=window.setTimeout(finish,(PLAYBACK_DURATION+1)*1000);
    raf=requestAnimationFrame(()=>{raf=requestAnimationFrame(()=>{
      if(finished)return;
      try{
        renderer=makeRenderer(canvas);renderer.draw(0);
        const start=performance.now();let held=false;
        function tick(now){
          if(finished)return;
          const q=timelineTime((now-start)/1000);
          if(q>=DURATION){finish();return;}
          try{
            // Hold the final logo; dissolve directly into the live page.
            if(q<WHITE_START)renderer.draw(q);
            else if(!held){renderer.draw(WHITE_START);held=true;}
            const h=handoff(q);overlay.style.opacity=String(h.opacity);
            if(h.opacity<.45){skip.style.opacity='0';skip.style.pointerEvents='none';}
            raf=requestAnimationFrame(tick);
          }catch{finish();}
        }
        raf=requestAnimationFrame(tick);
      }catch{finish();}
    });});
  }catch{finish();}
}
