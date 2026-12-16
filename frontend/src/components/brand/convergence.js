// Convergence: original BountyCode cinematic identity. No remote assets or audio.
// All positions are functions of elapsed time, including the white handoff.
export const DURATION = 7.4;
export const WHITE_START = 6.65;
export const PLAYBACK_DURATION = 4.8;
export const INTRO_END_EVENT = 'bountycode:convergence-end';
let started = false;
export function timelineTime(elapsed) { return clamp(elapsed/PLAYBACK_DURATION)*DURATION; }
export function renderSize(width,height,dpr=1) {
  const w=Math.max(1,width), h=Math.max(1,height);
  const scale=Math.min(Math.max(1,dpr),1.5,Math.sqrt(1050000/(w*h)));
  return [Math.max(1,Math.floor(w*scale)),Math.max(1,Math.floor(h*scale))];
}
export const clamp = v => Math.max(0, Math.min(1, v));
export const smooth = v => { v=clamp(v); return v*v*(3-2*v); };
const out = v => 1-Math.pow(1-clamp(v),3);
const mix = (a,b,p) => a+(b-a)*p;
const hash = n => { const z=Math.sin(n*127.1+311.7)*43758.5453; return z-Math.floor(z); };
export function eligible(path, search='', hashValue='') {
  // Replay on every new landing document, including reloads and ordinary anchors.
  // Never interrupt auth callbacks or protected routes.
  const blocked=['code','access_token','refresh_token','error','error_code','token_hash','type'];
  const query=new URLSearchParams(search), fragment=new URLSearchParams(hashValue.replace(/^#/,''));
  return path==='/' && !blocked.some(key=>query.has(key)||fragment.has(key));
}
export function reelPosition(p,total,i) {
  const points = i%3===0?[[0,0],[.29,total*.68],[.47,total*.35],[.74,total*.88],[1,total]]:
    i%3===1?[[0,0],[.38,total*.72],[.56,total*.49],[1,total]]:
    [[0,0],[.5,total*.83],[.68,total*.65],[1,total]];
  p=clamp(p);
  for(let j=1;j<points.length;j++) if(p<=points[j][0]) {
    const a=points[j-1], b=points[j];
    return mix(a[1],b[1],smooth((p-a[0])/(b[0]-a[0])));
  }
  return total;
}
export function handoff(q) {
  // White is part of the actual animation timeline, not a route or theme change.
  return {white:smooth((q-WHITE_START)/.42), opacity:1-smooth((q-7.07)/.33)};
}
const W=1440,H=704,PI=Math.PI,word='BOUNTYCODE';
const glyph={
 B:[[[0,0],[0,104]],[[0,0],[39,0],[58,19],[58,35],[39,52],[0,52]],[[39,52],[63,70],[63,86],[44,104],[0,104]]],
 O:[[[15,0],[49,0],[64,15],[64,89],[49,104],[15,104],[0,89],[0,15],[15,0]]],
 U:[[[0,0],[0,87],[17,104],[47,104],[64,87],[64,0]]],
 N:[[[0,104],[0,0]],[[0,0],[64,104]],[[64,104],[64,0]]],
 T:[[[0,0],[64,0]],[[32,0],[32,104]]],
 Y:[[[0,0],[32,48]],[[64,0],[32,48],[32,104]]],
 C:[[[64,0],[16,0],[0,16],[0,88],[16,104],[64,104]]],
 D:[[[0,0],[0,104]],[[0,0],[38,0],[64,26],[64,78],[38,104],[0,104]]],
 E:[[[64,0],[0,0],[0,104],[64,104]],[[0,52],[46,52]]],
 A:[[[0,104],[32,0],[64,104]]], X:[[[0,0],[64,104]],[[64,0],[0,104]]],
 I:[[[32,0],[32,104]]], L:[[[0,0],[0,104],[64,104]]],
 V:[[[0,0],[32,104],[64,0]]],
 'Δ':[[[0,104],[32,0],[64,104],[0,104]]],
 'Ξ':[[[0,0],[64,0]],[[10,52],[54,52]],[[0,104],[64,104]]],
 'Σ':[[[64,0],[0,0],[38,52],[0,104],[64,104]]]
};
const pool=Object.keys(glyph);
const fonts=['Georgia','Impact','Courier New','Times New Roman','Arial Black','Trebuchet MS','Palatino Linotype','Arial'];
const locks=[4.24,4.68,4.46,4.83,4.35,4.9,4.56,4.98,4.72,5.05];
const starts=[.46,.62,.55,.78,.49,.7,.84,.58,.75,.92];
function layer(w,h) { const a=document.createElement('canvas');a.width=w;a.height=h;return a; }
function metal(g,bright=false) {
  const m=g.createLinearGradient(0,0,65,104);
  m.addColorStop(0,bright?'#fff1cb':'#e7cba6');m.addColorStop(.18,'#96704c');
  m.addColorStop(.42,bright?'#ffe3ae':'#d6b189');m.addColorStop(.68,'#90623e');
  m.addColorStop(.85,'#c7a278');m.addColorStop(1,'#735034');return m;
}
function texture(a,key,count=40) {
  const g=a.getContext('2d');g.setTransform(1,0,0,1,0,0);g.globalCompositeOperation='source-atop';
  for(let j=0;j<count;j++){g.fillStyle=j%3?'#24110535':'#ffe2b32c';g.fillRect(hash(j+key)*a.width,hash(j+19)*a.height,.4+hash(j+17)*2,.5+hash(j+23));}
  g.globalCompositeOperation='source-over';
}
function geometric(ch,bright=false) {
  const a=layer(120,164),g=a.getContext('2d');g.translate(28,30);g.lineCap='butt';g.lineJoin='miter';
  for(const pts of glyph[ch]){
    g.beginPath();pts.forEach(([u,v],i)=>i?g.lineTo(u,v):g.moveTo(u,v));
    g.save();g.translate(2,3);g.strokeStyle='#382218';g.lineWidth=10;g.stroke();g.restore();
    g.strokeStyle='#795235';g.lineWidth=8;g.stroke();g.strokeStyle=metal(g,bright);g.lineWidth=5.8;g.stroke();
    g.save();g.translate(-1.5,-1);g.strokeStyle=bright?'#fff0c8':'#e2c299';g.lineWidth=.9;g.stroke();g.restore();
  }
  texture(a,ch.charCodeAt(0));return a;
}
function variant(ch,i) {
  const a=layer(120,164),g=a.getContext('2d');g.translate(60,84);
  g.font=(i%3===0?'bold':'normal')+' 130px "'+fonts[i%fonts.length]+'"';
  g.textAlign='center';g.textBaseline='alphabetic';
  const m=g.measureText(ch),sx=Math.min(1.2,83/Math.max(1,m.width)),height=m.actualBoundingBoxAscent+m.actualBoundingBoxDescent||104;
  g.scale(sx,104/height);g.fillStyle=metal(g);g.strokeStyle='#3a2518';g.lineWidth=3;
  const y=(m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)/2||38;
  g.strokeText(ch,0,y);g.fillText(ch,0,y);texture(a,ch.charCodeAt(0)+i*19,12);return a;
}
function makeRenderer(canvas) {
  const x=canvas.getContext('2d',{alpha:false});if(!x)throw new Error('Canvas unavailable');
  const final={},bright={},alternate={};
  pool.forEach(ch=>{final[ch]=geometric(ch);});
  [...new Set(word)].forEach(ch=>{bright[ch]=geometric(ch,true);});
  function alt(ch,i){const key=ch+':'+i;return alternate[key]||(alternate[key]=variant(ch,i));}
  const atmos=layer(720,352),ag=atmos.getContext('2d');
  ag.scale(.5,.5);ag.fillStyle='#030302';ag.fillRect(0,0,W,H);
  for(let i=0;i<8;i++){
    const a=hash(i+3)*W,b=260+hash(i+11)*180,r=100+hash(i+27)*340;
    ag.save();ag.translate(a,b);ag.scale(1,.2+hash(i+39)*.4);
    const f=ag.createRadialGradient(0,0,0,0,0,r);f.addColorStop(0,'rgba(105,46,15,'+(.014+hash(i+8)*.035)+')');f.addColorStop(1,'transparent');ag.fillStyle=f;ag.fillRect(-r,-r,r*2,r*2);ag.restore();
  }
  const dust=Array.from({length:48},(_,i)=>[hash(i+7)*W,hash(i+141)*H,.3+hash(i+13)*1.2,hash(i+83)*6.28]);
  function clip(a,b,w,h){x.beginPath();x.rect(a,b,w,h);x.clip();}
  function line(a,b,d,e,col,w=1){x.beginPath();x.moveTo(a,b);x.lineTo(d,e);x.strokeStyle=col;x.lineWidth=w;x.stroke();}
  function asset(a,dx=0,dy=0,alpha=1){x.save();x.globalAlpha*=alpha;x.drawImage(a,dx-60,dy-82);x.restore();}
  function sequence(ch,i,n,total){
    if(n===total)return final[ch];
    const r=hash(n*5+i*17),f=Math.floor(hash(n*31+i*7)*fonts.length);
    if(r<.19)return alt('ΛΞΣΔXVI0'[Math.floor(hash(n+3*i)*8)],f);
    if(r<.32)return final[pool[Math.floor(hash(n*11+i)*pool.length)]];
    return alt(ch,f);
  }
  function letter(ch,i,q){
    const start=starts[i],end=locks[i];if(q<start)return;
    const p=clamp((q-start)/(end-start)),px=180+i*120,dir=i%2?-1:1;
    const light=Math.exp(-Math.pow((px-(-150+(q-5.05)*1120))/115,2));
    x.save();x.translate(px,325);x.globalAlpha=smooth((q-start)/.26);
    if(p>=1){asset(final[ch]);if(q>=5.05&&q<6.6)asset(bright[ch],0,0,light*.85);x.restore();return;}
    if(p<.72){
      const rp=p/.72,total=12+i%4,v=reelPosition(rp,total,i),k=Math.floor(v),f=v-k,vertical=i%3!==1;
      clip(-59,-69,118,138);
      const vel=(v-reelPosition(Math.max(0,rp-.006),total,i))/.006;
      const strength=Math.min(1,Math.abs(vel)/25);
      for(let j=-1;j<=1;j++){
        const a=reels[i][k+j+1],pos=(j-f)*dir*(vertical?138:120);
        if(strength>.25)asset(a,vertical?0:pos-dir*7*strength,vertical?pos-dir*7*strength:0,.13*strength);
        asset(a,vertical?0:pos,vertical?pos:0);
      }
    }else{
      const s=(p-.72)/.28,energy=Math.pow(Math.sin(PI*s),1.15),reconstruct=smooth(s);
      for(let j=0;j<3;j++){
        x.save();clip(-60,-58+j*39,120,39.4);
        x.translate((j===1?-dir:dir)*energy*(i%3===0?105:62),0);
        if(i%4===1||i%4===3)x.scale(Math.cos(energy*PI*.82),1);
        asset(alt(ch,(i+j+2)%fonts.length),0,0,energy*.5*(1-reconstruct));
        asset(final[ch],0,0,1-energy*.2);x.restore();
      }
    }
    x.restore();
  }
  // Cache the deterministic reel assets once; avoid font rasterization during frames.
  const reels=[...word].map((ch,i)=>{const total=12+i%4;return Array.from({length:total+3},(_,k)=>sequence(ch,i,k-1,total));});
  [...word].forEach((ch,i)=>{for(let j=0;j<3;j++)alt(ch,(i+j+2)%fonts.length);});
  let resized=true,scale=1,ox=0,oy=0;
  const onResize=()=>{resized=true;};
  window.addEventListener('resize',onResize,{passive:true});
  function resize(){
    if(!resized)return;resized=false;
    const [w,h]=renderSize(canvas.clientWidth,canvas.clientHeight,window.devicePixelRatio||1);
    if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
    scale=Math.min(w/W,h/H);ox=(w-W*scale)/2;oy=(h-H*scale)/2;
  }
  function draw(q){
    resize();x.setTransform(1,0,0,1,0,0);x.globalAlpha=1;x.fillStyle='#030302';x.fillRect(0,0,canvas.width,canvas.height);
    x.setTransform(scale,0,0,scale,ox,oy);
    x.drawImage(atmos,0,0,W,H);
    x.globalAlpha=smooth(q)*.12;x.fillStyle='#c9a16d';
    for(const [a,b,r,p] of dust)x.fillRect(a+Math.sin(q*.24+p)*15,(b-q*(7+r*3)+H)%H,r,r);
    x.globalAlpha=1;
    const z=1+.15*(1-smooth(q/5.05));x.save();x.translate(720,352);x.scale(z,z);x.translate(-720,-352);
    if(q<.95){
      x.globalAlpha=smooth(q/.4)*(1-smooth((q-.55)/.4))*.65;
      line(530+90*smooth(q),325,690,325,'#99714c');line(750,325,910-90*smooth(q),325,'#99714c');
      line(708,313,720,301,'#d7b88d',1.5);line(720,301,732,313,'#d7b88d',1.5);x.globalAlpha=1;
    }
    for(let i=0;i<word.length;i++){
      letter(word[i],i,q);
      const a=Math.exp(-Math.pow((q-locks[i])/.095,2))*.5;
      if(a>.008){x.globalAlpha=a;const px=180+i*120;line(px-15,400,px+15,400,'#ebc697',.8);x.globalAlpha=1;}
    }
    x.save();x.globalAlpha=smooth((q-4.98)/.7);const l=out((q-5.02)/.65);
    line(495-210*l,432,495,432,'#9b724b',.65);line(945,432,945+210*l,432,'#9b724b',.65);
    x.font='500 12px Arial';x.fillStyle='#c9ac88';x.textAlign='center';x.textBaseline='middle';
    const tag=[...'MASTER THE UNKNOWN'];tag.forEach((s,i)=>x.fillText(s,720+(i-(tag.length-1)/2)*17,432));
    x.restore();x.restore();
  }
  return {draw,dispose:()=>window.removeEventListener('resize',onResize)};
}
export function startConvergence(){
  if(started||!eligible(location.pathname,location.search,location.hash)||document.hidden||
     window.matchMedia?.('(prefers-reduced-motion: reduce)').matches)return;
  const root=document.getElementById('root');if(!root||document.getElementById('bc-convergence'))return;
  const overlay=document.createElement('div'),canvas=document.createElement('canvas'),white=document.createElement('div'),skip=document.createElement('button');
  overlay.id='bc-convergence';overlay.setAttribute('role','dialog');overlay.setAttribute('aria-label','BountyCode opening');overlay.setAttribute('aria-modal','true');
  overlay.style.cssText='position:fixed;inset:0;z-index:2147483647;background:#030302;overflow:hidden;isolation:isolate;';
  canvas.style.cssText='display:block;width:100%;height:100%;';canvas.setAttribute('aria-hidden','true');
  skip.type='button';skip.textContent='Skip intro';skip.style.cssText='position:absolute;right:max(18px,env(safe-area-inset-right));bottom:max(18px,env(safe-area-inset-bottom));padding:12px 18px;border:1px solid #bda17f80;border-radius:6px;background:#080604;color:#e7d6be;font:500 12px system-ui;cursor:pointer;min-height:44px;';
  white.style.cssText='position:absolute;inset:0;background:#fff;opacity:0;pointer-events:none;';
  white.setAttribute('aria-hidden','true');
  overlay.append(canvas,white,skip);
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
        const start=performance.now();
        function tick(now){
          if(finished)return;
          const q=timelineTime((now-start)/1000);
          if(q>=DURATION){finish();return;}
          try{
            // Hold the final logo after the light sweep; white is composited by CSS.
            if(q<WHITE_START)renderer.draw(q);
            const h=handoff(q);white.style.opacity=String(h.white);overlay.style.opacity=String(h.opacity);
            if(h.white>.6){skip.style.opacity='0';skip.style.pointerEvents='none';}
            raf=requestAnimationFrame(tick);
          }catch{finish();}
        }
        raf=requestAnimationFrame(tick);
      }catch{finish();}
    });});
  }catch{finish();}
}
