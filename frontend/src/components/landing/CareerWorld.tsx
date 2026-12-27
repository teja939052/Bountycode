import {useEffect,useRef,useState,type MutableRefObject} from "react";
import {gsap} from "gsap";
import {clampProgress,sampleCamera,sampleTraveller} from "./careerFilmModel";

export type FilmDriver={progress:number;intro?:number;draw?:()=>void};
const centers=[-10,0,10];
export default function CareerWorld({driver}:{driver:MutableRefObject<FilmDriver>}){
 const host=useRef<HTMLDivElement>(null);
 const [ready,setReady]=useState(false);
 useEffect(()=>{
  const el=host.current;if(!el||!window.matchMedia)return;
  const desktop=window.matchMedia("(min-width: 900px) and (min-height: 660px) and (prefers-reduced-motion: no-preference)");
  let stop=()=>{},generation=0;
  async function start(){
   const id=++generation;
   stop();stop=()=>{};setReady(false);
   if(!desktop.matches||document.hidden)return;
   const connection=(navigator as Navigator&{connection?:{saveData?:boolean;effectiveType?:string}}).connection;
   if(connection?.saveData||/2g/.test(connection?.effectiveType||""))return;
   try{
    const T=await import("three");if(id!==generation||!desktop.matches)return;
    const resources:{dispose:()=>void}[]=[];
    let renderer:InstanceType<typeof T.WebGLRenderer>|undefined;
    let introTween:ReturnType<typeof gsap.to>|undefined;
    let resizeObserver:ResizeObserver|undefined;
    let intersection:IntersectionObserver|undefined;
    let visible=true,lost=false;
    let render=()=>{};
    const onLost=(e:Event)=>{e.preventDefault();lost=true;setReady(false)};
    const onVisibility=()=>{if(!document.hidden)render()};
    const onResize=()=>resize();
    function resize(){
     if(!renderer||lost||!el!.clientWidth||!el!.clientHeight)return;
     camera.aspect=el!.clientWidth/el!.clientHeight;camera.updateProjectionMatrix();
     renderer.setSize(el!.clientWidth,el!.clientHeight,false);render();
    }
    const scene=new T.Scene();
    const camera=new T.PerspectiveCamera(40,1,.1,110);
    stop=()=>{
     introTween?.kill();driver.current.intro=1;
     resizeObserver?.disconnect();intersection?.disconnect();
     document.removeEventListener("visibilitychange",onVisibility);window.removeEventListener("resize",onResize);
     if(driver.current.draw===render)delete driver.current.draw;
     renderer?.domElement.removeEventListener("webglcontextlost",onLost);
     resources.forEach(x=>x.dispose());renderer?.dispose();renderer?.domElement.remove();
    };
    try{
     renderer=new T.WebGLRenderer({alpha:true,antialias:true,powerPreference:"low-power"});
     renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.5));
     renderer.setClearColor(0x000000,0);
     renderer.outputColorSpace=T.SRGBColorSpace;
     renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.35;
     scene.add(new T.HemisphereLight(0xfff1e2,0x687aab,2.7));
     const key=new T.DirectionalLight(0xffead6,3.6);key.position.set(-5,12,8);scene.add(key);
     const rim=new T.DirectionalLight(0xb3dcff,2.2);rim.position.set(8,4,-9);scene.add(rim);
     const palette={navy:0x222f4b,ink:0x1a2135,cream:0xffe6bc,teal:0x32c7b5,rose:0xf36eaa,gold:0xffbc50,lavender:0xb9a8ff,white:0xfff8ef};
     const mats=new Map<number,InstanceType<typeof T.MeshStandardMaterial>>();
     function mat(color:number){
      if(!mats.has(color)){const m=new T.MeshStandardMaterial({color,roughness:.56,metalness:.05});mats.set(color,m);resources.push(m)}
      return mats.get(color)!;
     }
     const cube=new T.BoxGeometry(1,1,1),cylinder=new T.CylinderGeometry(1,1,1,28),sphere=new T.SphereGeometry(1,20,14),ring=new T.TorusGeometry(1,.14,10,64);resources.push(cube,cylinder,sphere,ring);
     function mesh(parent:InstanceType<typeof T.Object3D>,geo:InstanceType<typeof T.BufferGeometry>,c:number,x:number,y:number,z:number,sx=1,sy=1,sz=1){
      const m=new T.Mesh(geo,mat(c));m.position.set(x,y,z);m.scale.set(sx,sy,sz);parent.add(m);return m;
     }
     function box(parent:InstanceType<typeof T.Object3D>,c:number,x:number,y:number,z:number,w:number,h:number,d:number){return mesh(parent,cube,c,x,y,z,w,h,d)}
     function pole(parent:InstanceType<typeof T.Object3D>,c:number,x:number,y:number,z:number,r:number,h:number){return mesh(parent,cylinder,c,x,y,z,r,h,r)}
     const world=new T.Group();scene.add(world);
     const zones=centers.map((x,i)=>{
      const g=new T.Group();g.position.x=x;world.add(g);
      box(g,palette.ink,0,-.6,0,7.2,1,6.1);
      box(g,[palette.teal,palette.rose,palette.gold][i],0,-.04,0,7.1,.18,6);
      box(g,palette.navy,0,.12,0,6.8,.16,5.7);
      for(let j=0;j<7;j++)box(g,0x3c4a66,-3+j,.22,2.58,.37,.03,.1);
      return g;
     });
     // Campus: a physical entrance, broad steps, columns and a graduation cap.
     const campus=zones[0];
     for(let i=0;i<4;i++)box(campus,palette.cream,0,.26+i*.18,1.25-i*.36,4.8-i*.3,.34,1.3);
     box(campus,palette.cream,0,.75,-.6,4.6,.4,2.9);
     for(const x of [-1.7,-.57,.57,1.7])pole(campus,palette.white,x,1.95,-.15,.16,2.25);
     box(campus,palette.teal,0,3.23,-.45,5,.45,3.25);
     box(campus,palette.navy,0,1.85,-1.7,4.3,2.4,.22);
     const cap=new T.Group();cap.position.set(0,3.95,-.4);campus.add(cap);
     pole(cap,palette.ink,0,0,0,.52,.32);const capTop=box(cap,palette.ink,0,.29,0,1.5,.13,1.5);capTop.rotation.y=Math.PI/4;
     box(cap,palette.gold,.73,-.04,.1,.065,.65,.065);
     for(const x of [-2.65,2.65]){pole(campus,palette.cream,x,.55,-1.9,.09,.8);mesh(campus,sphere,palette.teal,x,1.22,-1.9,.5,.75,.5)}
     // Workshop: oversized monitor, terminal lines, tactile keyboard and layered books.
     const lab=zones[1];
     box(lab,palette.cream,0,.7,-.1,5.4,.9,2.6);
     box(lab,palette.ink,0,2.65,-.62,4.6,2.8,.42);
     box(lab,0x263955,0,2.65,-.38,4.23,2.38,.065);
     const lineColors=[palette.teal,palette.gold,palette.rose,palette.lavender,palette.teal];
     for(let i=0;i<5;i++){const w=[1.5,2.3,1.15,2.7,1.8][i];box(lab,lineColors[i],-1.73+w/2+(i%2)*.25,3.36-i*.34,-.33,w,.105,.07)}
     box(lab,palette.navy,0,1.32,-.6,.36,.7,.4);
     box(lab,palette.lavender,0,1.2,1.07,3.9,.16,1.3);
     for(let i=0;i<10;i++)for(let j=0;j<3;j++)box(lab,(i+j)%7===0?palette.gold:palette.white,-1.62+i*.36,1.32,.72+j*.3,.28,.09,.22);
     box(lab,palette.rose,2.57,.39,-1.9,.7,.25,1.1);box(lab,palette.teal,2.57,.62,-1.9,.68,.19,1.05);
     // Destination: rising stairway, bright gateway and two upright interlocking arches.
     const goal=zones[2];
     for(let i=0;i<8;i++)box(goal,i%2?palette.gold:palette.cream,0,.3+i*.2,2.15-i*.51,3.65,.48+i*.4,.58);
     box(goal,palette.cream,0,1.83,-1.86,4.4,.35,1.3);
     for(const x of [-1.7,1.7])box(goal,palette.teal,x,3,-1.8,.45,2.45,.52);
     box(goal,palette.teal,0,4.23,-1.8,3.85,.48,.65);
     const gateA=mesh(goal,ring,palette.rose,-.47,3.17,-1.4,.8,.8,.8);gateA.rotation.y=.18;
     const gateB=mesh(goal,ring,palette.gold,.47,3.17,-1.2,.8,.8,.8);gateB.rotation.y=-.18;
     // Bridges give the camera an actual continuous world instead of isolated cards.
     for(const x of [-5,5]){
      box(world,palette.navy,x,-.24,0,3.05,.55,1.45);
      for(let j=0;j<7;j++)box(world,palette.cream,x-1.33+j*.44,.11,0,.35,.12,1.1);
      for(const z of [-.76,.76])box(world,palette.teal,x,.43,z,3.1,.075,.08);
     }
     // A small traveller moves with scroll, not a separate physics loop.
     const traveller=new T.Group();world.add(traveller);
     pole(traveller,palette.ink,0,.39,0,.15,.55);
     mesh(traveller,sphere,palette.cream,0,.84,0,.18,.18,.18);
     box(traveller,palette.rose,0,.42,-.16,.34,.43,.17);
     for(const x of [-.09,.09])box(traveller,palette.gold,x,.08,0,.13,.16,.25);
     renderer.domElement.className="cf-webgl";renderer.domElement.setAttribute("aria-hidden","true");el!.appendChild(renderer.domElement);
     render=()=>{
      if(id!==generation||lost||!visible||document.hidden||!renderer)return;
      const p=clampProgress(driver.current.progress);
      const pose=sampleCamera(p,camera.aspect,driver.current.intro??1);
      camera.position.set(pose.x,pose.y,pose.z);camera.lookAt(pose.tx,pose.ty,pose.tz);
      const position=sampleTraveller(p);
      traveller.position.set(position.x,position.y,position.z);traveller.rotation.y=position.rotation;
      cap.rotation.y=p*.65;gateA.rotation.z=p*.25;gateB.rotation.z=-p*.25;
      renderer.render(scene,camera);
     };
     driver.current.draw=render;
     renderer.domElement.addEventListener("webglcontextlost",onLost);
     if(typeof ResizeObserver!=="undefined"){resizeObserver=new ResizeObserver(resize);resizeObserver.observe(el!)}
     if(typeof IntersectionObserver!=="undefined"){intersection=new IntersectionObserver(entries=>{visible=entries[0]?.isIntersecting??true;if(visible)render()});intersection.observe(el!)}
     window.addEventListener("resize",onResize);document.addEventListener("visibilitychange",onVisibility);
     driver.current.intro=driver.current.progress<.04?0:1;
     resize();setReady(true);
     if(driver.current.intro===0)introTween=gsap.to(driver.current,{intro:1,duration:1.65,ease:"power3.out",onUpdate:render});
    }catch{stop();stop=()=>{};setReady(false)}
   }catch{if(id===generation)setReady(false)}
  }
  const change=()=>{void start()};desktop.addEventListener("change",change);void start();
  return()=>{generation++;desktop.removeEventListener("change",change);stop()};
 },[driver]);
 return <div ref={host} className="cf-world" data-world={ready?"ready":"fallback"} aria-hidden="true"/>;
}
