// Convergence: original BountyCode cinematic identity. No remote assets or audio.
// All positions are functions of elapsed time, including the white handoff.
export const DURATION = 7.4;
export const WHITE_START = 6.65;
export const PLAYBACK_DURATION = 6.0;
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
// Original cinematic identity: illustrated panels, typographic depth and forged metal.
// Rendered from cached local artwork; no video, remote fonts, WebGL or soundtrack.
const W=1440,H=704,PI=Math.PI,word='BOUNTYCODE';
const cell=112;
const glyph={
 B:[[[0,104],[0,0],[47,0],[64,17],[64,37],[48,51],[0,51]],[[48,51],[69,70],[69,87],[52,104],[0,104]]],
 O:[[[17,0],[53,0],[70,17],[70,87],[53,104],[17,104],[0,87],[0,17],[17,0]]],
 U:[[[0,0],[0,85],[19,104],[51,104],[70,85],[70,0]]],
 N:[[[0,104],[0,0],[70,104],[70,0]]],
 T:[[[0,0],[70,0]],[[35,0],[35,104]]],
 Y:[[[0,0],[35,49],[70,0]],[[35,49],[35,104]]],
 C:[[[70,0],[18,0],[0,18],[0,86],[18,104],[70,104]]],
 D:[[[0,104],[0,0],[41,0],[70,29],[70,75],[41,104],[0,104]]],
 E:[[[70,0],[0,0],[0,104],[70,104]],[[0,51],[54,51]]]
};
const fonts=['Georgia','Impact','Courier New','Arial Black','Trebuchet MS','Times New Roman'];
const order=[9,7,5,3,1,0,2,4,6,8];
const ramp=(q,a,b)=>smooth((q-a)/(b-a));
const easeOut=v=>1-Math.pow(1-clamp(v),3);
export function lockTime(i){return 4.62+order[i]*.067;}
export function motionPose(q,i){
  const lock=lockTime(i),p=clamp((q-2.3-i*.025)/(lock-2.3-i*.025)),d=i%2?-1:1;
  // Velocity smoothly changes sign twice, before the final spatial alignment.
  const wave=Math.sin(p*PI*2.8)*Math.pow(1-p,1.25);
  const approach=1-easeOut(p);
  const strike=q>=lock?Math.sin((q-lock)*32)*Math.exp(-(q-lock)*19)*3:0;
  return {x:(i-4.5)*32*approach+d*wave*105+strike,
    y:d*(approach*190+wave*65),angle:d*(.32*approach+.16*wave),
    scale:1+approach*.92,alpha:ramp(q,2.25+i*.018,2.95+i*.018),locked:q>=lock};
}
export function sceneWeights(q){
  return {panels:1-ramp(q,1.8,2.9),macro:ramp(q,.55,1.2)*(1-ramp(q,2.8,3.7)),
    letters:ramp(q,2.3,3.5),metal:ramp(q,3.3,4.9),seal:ramp(q,5.25,5.9)};
}
function layer(w,h){const c=document.createElement('canvas');c.width=w;c.height=h;return c;}
function stroke(g,points,color,width=1){
  g.beginPath();points.forEach(([a,b],i)=>i?g.lineTo(a,b):g.moveTo(a,b));g.strokeStyle=color;g.lineWidth=width;g.stroke();
}
function label(g,s,a,b,size,color,font='monospace'){
  g.fillStyle=color;g.font=size+'px '+font;g.textAlign='left';g.textBaseline='middle';g.fillText(s,a,b);
}
function box(g,a,b,w,h,fill,border){g.fillStyle=fill;g.fillRect(a,b,w,h);if(border){g.strokeStyle=border;g.lineWidth=1;g.strokeRect(a,b,w,h);}}
function ring(g,a,b,r,color,width=1){g.beginPath();g.arc(a,b,r,0,2*PI);g.strokeStyle=color;g.lineWidth=width;g.stroke();}
function grad(g,a,b,c,d,stops){const m=g.createLinearGradient(a,b,c,d);for(const [p,color] of stops)m.addColorStop(p,color);return m;}
function makePanel(i){
  const c=layer(320,464),g=c.getContext('2d');
  const colors=[['#3c1013','#d37b62','#f5c6a3'],['#142333','#497a9a','#bdd8db'],['#38291c','#c39c62','#ead7ad'],['#192b24','#658674','#c7d4ba'],['#271926','#a76d94','#e6c8b3'],['#342324','#d49b72','#f6dfc4']];
  const [dark,mid,light]=colors[i];box(g,0,0,320,464,dark);
  // Engraved halftone and angled ink hatching, cached once.
  g.globalAlpha=.36;
  for(let y=0;y<464;y+=8)for(let x=0;x<320;x+=8){const r=1+hash(x*31+y+i)*1.8;g.fillStyle=mid;g.fillRect(x,y,r,r);}
  g.globalAlpha=1;
  g.save();g.translate(160,232);g.rotate(-.24);
  for(let n=-10;n<18;n++)stroke(g,[[n*29,-380],[n*29+190,380]],mid,.75);
  g.restore();box(g,15,17,290,430,'#00000028',light);
  g.globalAlpha=.8;label(g,'BC / FIELD NOTES',24,34,10,light);label(g,'PLATE '+String(i+1).padStart(2,'0'),24,428,10,light);g.globalAlpha=1;
  if(i===0||i===3){
    // Exploded memory blocks and an architect's isometric instruction drawing.
    for(let k=0;k<6;k++){const x=44+(k%3)*77,y=143+Math.floor(k/3)*112;
      g.beginPath();g.moveTo(x,y);g.lineTo(x+40,y-25);g.lineTo(x+95,y-5);g.lineTo(x+55,y+20);g.closePath();g.fillStyle=mid;g.fill();
      box(g,x,y,55,66,dark,light);stroke(g,[[x+55,y+66],[x+95,y+41],[x+95,y-5],[x+55,y+20]],light,1.5);
      label(g,['00','01','10','11','A','B'][k],x+9,y+36,24,light,'Arial Black');
    }
    label(g,i===0?'MEMORY':'STATE',23,87,42,light,'Arial Black');
  }else if(i===1||i===4){
    // Circuit and algorithm graph, with dramatic orbital paths.
    for(let k=0;k<8;k++)ring(g,160,232,30+k*19,k%2?mid:light,k%3===0?2.2:.7);
    const pts=Array.from({length:7},(_,k)=>[160+Math.cos(k*2*PI/7)*112,232+Math.sin(k*2*PI/7)*112]);
    pts.forEach(([a,b],k)=>{stroke(g,[[160,232],[a,b],pts[(k+2)%7]],light,1.4);box(g,a-9,b-9,18,18,dark,light);});
    box(g,131,202,58,58,light);label(g,'01',137,232,33,dark,'Arial Black');
    label(g,i===1?'PATTERN':'RECURSE',21,87,38,light,'Arial Black');
  }else{
    // Algorithm manuscript with a large cutaway decision symbol.
    g.save();g.translate(160,240);g.rotate(PI/4);box(g,-79,-79,158,158,mid,light);box(g,-62,-62,124,124,dark,light);g.restore();
    label(g,i===2?'if':'{ }',109,239,64,light,'Georgia');
    for(let k=0;k<6;k++){const y=112+k*19;box(g,28,y,9,5,light);box(g,45,y,60+hash(k+i)*67,3,mid);}
    for(let k=0;k<5;k++){box(g,31,344+k*10,258-hash(k+8)*120,2,light);}
    label(g,i===2?'DECIDE':'BUILD',23,78,45,light,'Arial Black');
  }
  return c;
}
function maskGlyph(ch){
  const c=layer(112,150),g=c.getContext('2d');
  g.translate(21,23);g.lineCap='square';g.lineJoin='bevel';
  for(const pts of glyph[ch])stroke(g,pts,'#fff',13);
  // A diagonal etched incision on the terminal is an original identity detail.
  if(ch==='B'||ch==='C'||ch==='E'||ch==='T'){
    g.globalCompositeOperation='destination-out';
    stroke(g,[[59,-10],[76,5]],'#fff',2.4);
    g.globalCompositeOperation='source-over';
  }
  return c;
}
function variantMask(ch,index){
  const c=layer(112,150),g=c.getContext('2d');g.font=(index%2?'bold ':'')+' 124px "'+fonts[index%fonts.length]+'"';
  const m=g.measureText(ch),h=(m.actualBoundingBoxAscent||90)+(m.actualBoundingBoxDescent||0);
  g.translate(56,75);g.scale(Math.min(1,87/Math.max(1,m.width)),104/Math.max(1,h));
  g.fillStyle='#fff';g.textAlign='center';g.textBaseline='alphabetic';g.fillText(ch,0,((m.actualBoundingBoxAscent||90)-(m.actualBoundingBoxDescent||0))/2);
  return c;
}
function finishMetal(mask){
  const c=layer(112,150),g=c.getContext('2d');
  g.fillStyle=grad(g,0,12,74,150,[[0,'#f9e2b3'],[.2,'#98704c'],[.39,'#e1c195'],[.52,'#ad825b'],[.68,'#f2d5a5'],[.82,'#8c5a37'],[1,'#d1a67a']]);
  g.fillRect(0,0,112,150);
  // Brushed metal: rasterized into the glyph only once.
  for(let j=0;j<100;j++){const y=hash(j+13)*150;g.fillStyle=j%4?'#1c0e061e':'#fff2d24d';g.fillRect(hash(j+42)*45,y,60+hash(j+33)*50,.7);}
  g.globalCompositeOperation='destination-in';g.drawImage(mask,0,0);g.globalCompositeOperation='source-over';
  const face=layer(112,150),f=face.getContext('2d');
  for(let k=6;k>=1;k--){f.drawImage(mask,k*.7,k*.65);f.globalCompositeOperation='source-in';f.fillStyle=k===1?'#d4b184':'#563820';f.fillRect(0,0,112,150);f.globalCompositeOperation='source-over';}
  // Preserve a clean dark extrusion and high-contrast fine metal edges.
  f.drawImage(c,0,0);
  f.globalCompositeOperation='source-over';
  return face;
}
function inkGlyph(mask,panel){
  const c=layer(112,150),g=c.getContext('2d');g.drawImage(panel,42,35,216,330,0,0,112,150);
  g.globalCompositeOperation='source-atop';g.fillStyle='#f2c38d35';g.fillRect(0,0,112,150);
  g.globalCompositeOperation='destination-in';g.drawImage(mask,0,0);g.globalCompositeOperation='source-over';return c;
}
export function makeRenderer(canvas){
  const x=canvas.getContext('2d',{alpha:false});if(!x)throw new Error('Canvas unavailable');
  const panels=Array.from({length:6},(_,i)=>makePanel(i));
  const letters=[...word].map((ch,i)=>{
    const mask=maskGlyph(ch),metal=finishMetal(mask);
    return {metal,ink:inkGlyph(mask,panels[i%6]),types:fonts.map((_,j)=>inkGlyph(variantMask(ch,j),panels[(i+j)%6]))};
  });
  const title=layer(1120,150),tg=title.getContext('2d');
  letters.forEach((a,i)=>tg.drawImage(a.ink,i*cell,0));
  const sealed=layer(1120,150),sg=sealed.getContext('2d');
  letters.forEach((a,i)=>sg.drawImage(a.metal,i*cell,0));
  const light=layer(1120,150),lg=light.getContext('2d');
  const backdrop=layer(720,352),bg=backdrop.getContext('2d');
  bg.fillStyle='#090706';bg.fillRect(0,0,720,352);
  const glow=bg.createRadialGradient(360,174,20,360,174,350);glow.addColorStop(0,'#54331f');glow.addColorStop(.55,'#1b1410');glow.addColorStop(1,'#070605');bg.fillStyle=glow;bg.fillRect(0,0,720,352);
  for(let k=0;k<1100;k++){bg.fillStyle=k%3?'#c29d6a12':'#00000030';bg.fillRect(hash(k+2)*720,hash(k+56)*352,1.5,.6);}
  let dirty=true,scale=1,ox=0,oy=0,cover=1,cx=0,cy=0;
  const onResize=()=>{dirty=true;};window.addEventListener('resize',onResize,{passive:true});
  function size(){
    if(!dirty)return;dirty=false;
    const [w,h]=renderSize(canvas.clientWidth,canvas.clientHeight,window.devicePixelRatio||1);
    canvas.width=w;canvas.height=h;
    scale=Math.min(w/W,h/H);ox=(w-W*scale)/2;oy=(h-H*scale)/2;
    cover=Math.max(w/W,h/H);cx=(w-W*cover)/2;cy=(h-H*cover)/2;
  }
  function moviePanels(q,a){
    if(a<=.001)return;
    x.save();x.setTransform(cover,0,0,cover,cx,cy);x.globalAlpha=a;
    // A single tracking camera glides past physical illustrated pages.
    const v= q<1.36? q*2.7 : 1.36*2.7+(q-1.36)*2.7-1.35*ramp(q,1.36,2.12);
    const offset=v*376;
    x.translate(720,352);x.rotate(-.12+.035*Math.sin(q*2));x.scale(1.19,1.19);
    for(let j=-2;j<7;j++){
      const k=Math.floor(offset/376)+j,p=(((k%6)+6)%6);
      const dx=k*376-offset-720;
      x.save();x.translate(dx,Math.sin(k*.9)*40);x.transform(1,0,-.17,1,0,0);
      x.fillStyle='#090706';x.fillRect(-6,-410,356,820);
      x.drawImage(panels[p],0,-394,344,788);
      // Foreground page edges give a strong depth cue without motion blur filters.
      x.fillStyle='#f1c39988';x.fillRect(0,-394,2,788);
      x.restore();
    }
    x.restore();
  }
  function macro(q,a){
    if(a<=.001)return;
    x.save();x.setTransform(scale,0,0,scale,ox,oy);
    x.globalAlpha=a;
    const p=ramp(q,.72,3.2),zoom=1+5.1*Math.pow(1-p,1.5);
    const pan=(1-p)*(Math.sin(q*.9)*255-210);
    x.translate(720+pan,345+(1-p)*60);x.rotate((1-p)*-.12);x.scale(zoom,zoom);
    x.drawImage(title,-560,-75);x.restore();
  }
  function evolving(q,weights){
    if(weights.letters<=.001)return;
    x.save();x.setTransform(scale,0,0,scale,ox,oy);
    const camera=1+.27*(1-ramp(q,3.0,5.24));
    x.translate(720,352);x.scale(camera,camera);x.translate(-720,-352);
    for(let i=0;i<word.length;i++){
      const a=letters[i],p=motionPose(q,i),lock=lockTime(i),mx=216+i*cell;
      // Continuous crossfades through alternate fonts, rather than slot-machine reels.
      const elapsed=Math.max(0,(q-2.15)/Math.max(.1,lock-2.15)),v=reelPosition(elapsed,10+i%3,i);
      const j=Math.floor(v),f=smooth(v-j),metal=ramp(q,lock-.67,lock+.025);
      x.save();x.translate(mx+p.x,345+p.y);x.rotate(p.angle);x.scale(p.scale,p.scale);
      const alpha=p.alpha*weights.letters;
      if(metal<.999){
        x.globalAlpha=alpha*(1-metal);
        x.drawImage(a.types[j%fonts.length],-56,-75);
        x.globalAlpha=alpha*(1-metal)*f;
        x.drawImage(a.types[(j+1)%fonts.length],-56,-75);
        // The actual original glyph emerges from the alternate typography.
        x.globalAlpha=alpha*ramp(q,lock-1.12,lock-.35)*(1-metal);
        x.drawImage(a.ink,-56,-75);
      }
      x.globalAlpha=alpha*metal;
      x.drawImage(a.metal,-56,-75);x.restore();
    }
    x.restore();
  }
  function finalSeal(q,weight){
    if(weight<=.001)return;
    x.save();x.setTransform(scale,0,0,scale,ox,oy);
    // The entire word settles into one plate. The light cannot move its letters.
    x.globalAlpha=weight;x.drawImage(sealed,160,270);
    const sweep=ramp(q,5.28,6.36),px=-200+sweep*1520;
    lg.clearRect(0,0,1120,150);lg.drawImage(sealed,0,0);
    lg.globalCompositeOperation='source-in';
    lg.fillStyle=grad(lg,px-120,0,px+120,150,[[0,'#fff0c000'],[.38,'#efbd7330'],[.5,'#fff1c8b8'],[.62,'#efbd7330'],[1,'#fff0c000']]);lg.fillRect(0,0,1120,150);lg.globalCompositeOperation='source-over';
    x.drawImage(light,160,270);
    // Central alignment seam separates into two restrained, engraved flourishes.
    const p=ramp(q,5.33,6.04);
    x.globalAlpha=weight*p;
    stroke(x,[[720-520*p,437],[720-184*p,437]],'#b38b60',1);
    stroke(x,[[720+184*p,437],[720+520*p,437]],'#b38b60',1);
    x.fillStyle='#d4af7d';
    for(let sign of [-1,1]){const a=720+sign*520*p;x.beginPath();x.moveTo(a,434);x.lineTo(a+sign*9,437);x.lineTo(a,440);x.closePath();x.fill();}
    x.font='500 12px Arial';x.fillStyle='#e1c6a3';x.textAlign='center';x.textBaseline='middle';
    [...'MASTER THE UNKNOWN'].forEach((c,i)=>x.fillText(c,720+(i-8.5)*16,437));
    x.restore();
  }
  function draw(q){
    size();x.setTransform(1,0,0,1,0,0);x.globalAlpha=1;
    x.fillStyle='#090706';x.fillRect(0,0,canvas.width,canvas.height);
    x.drawImage(backdrop,0,0,canvas.width,canvas.height);
    const w=sceneWeights(q);
    moviePanels(q,w.panels);
    // A broad, gradual darkening unifies the panel and typography transitions.
    x.globalAlpha=ramp(q,1.05,2.55)*(1-ramp(q,2.6,3.4))*.65;
    x.fillStyle='#0a0705';x.fillRect(0,0,canvas.width,canvas.height);x.globalAlpha=1;
    macro(q,w.macro);
    evolving(q,{...w,letters:w.letters*(1-w.seal)});
    finalSeal(q,w.seal);
    x.globalAlpha=1;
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
            else if(!white.dataset.final){renderer.draw(WHITE_START);white.dataset.final='1';}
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
