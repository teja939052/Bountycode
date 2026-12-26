import * as T from "three";
import {RoomEnvironment} from "three/addons/environments/RoomEnvironment.js";
import {sampleFilm,clamp} from "./cinematicModel";

export type SculptureState={progress:number;arrival:number;pointerX:number;pointerY:number};
type Resource={dispose:()=>void};
const TAU=Math.PI*2;
const COLORS=[0x16a89b,0xd75291,0xf0b45d];

/** A rounded rectangular sweep, not a collection of primitive toruses.
 * The toroidal knot has three phase-offset paths and a consistent local frame. */
function ribbonGeometry(phase:number){
 const segments=240,sides=8,positions:number[]=[],indices:number[]=[];
 const path=(u:number)=>{
  const a=3*u+phase,r=1.72+.64*Math.cos(a);
  return new T.Vector3(r*Math.cos(2*u),r*Math.sin(2*u),.64*Math.sin(a));
 };
 const profile=[[-.22,-.045],[-.16,-.10],[.16,-.10],[.22,-.045],[.22,.045],[.16,.10],[-.16,.10],[-.22,.045]];
 for(let i=0;i<segments;i++){
  const u=i/segments*TAU,p=path(u);
  const tangent=path(u+.001).sub(path(u-.001)).normalize();
  const radial=new T.Vector3(Math.cos(2*u),Math.sin(2*u),0);
  const normal=new T.Vector3().crossVectors(tangent,radial).normalize();
  const side=new T.Vector3().crossVectors(normal,tangent).normalize();
  for(const [a,b] of profile){const v=p.clone().addScaledVector(normal,a).addScaledVector(side,b);positions.push(v.x,v.y,v.z)}
 }
 for(let i=0;i<segments;i++)for(let j=0;j<sides;j++){
  const a=i*sides+j,b=i*sides+(j+1)%sides,c=((i+1)%segments)*sides+(j+1)%sides,d=((i+1)%segments)*sides+j;
  indices.push(a,c,b,a,d,c);
 }
 const g=new T.BufferGeometry();
 g.setAttribute("position",new T.Float32BufferAttribute(positions,3));g.setIndex(indices);g.computeVertexNormals();g.computeBoundingSphere();
 return g;
}
function seeded(i:number){const n=Math.sin(i*127.1+311.7)*43758.5453123;return n-Math.floor(n)}

export function createSculpture(host:HTMLElement,state:SculptureState,onFailure:()=>void,onReady:()=>void){
 const resources:Resource[]=[];
 const own=<U extends Resource>(v:U)=>{resources.push(v);return v};
 let renderer:InstanceType<typeof T.WebGLRenderer>|undefined;
 let ro:ResizeObserver|undefined,io:IntersectionObserver|undefined,raf=0,disposed=false,visible=true,dirty=true;
 let dpr=Math.min(window.devicePixelRatio||1,1.5),lastFrame=0,slowFrames=0,lowered=false,contextLost=false,firstFrame=true;
 let resize=()=>{},request=()=>{};
 const lost=(e:Event)=>{e.preventDefault();contextLost=true;cancelAnimationFrame(raf);raf=0;onFailure()};
 const onVisibility=()=>{if(!document.hidden)request();else{cancelAnimationFrame(raf);raf=0;lastFrame=0}};
 const dispose=()=>{
  if(disposed)return;disposed=true;cancelAnimationFrame(raf);ro?.disconnect();io?.disconnect();
  window.removeEventListener("resize",resize);document.removeEventListener("visibilitychange",onVisibility);
  renderer?.domElement.removeEventListener("webglcontextlost",lost);
  for(const resource of resources.reverse())resource.dispose();
  renderer?.dispose();renderer?.domElement.remove();
 };
 try{
  renderer=new T.WebGLRenderer({alpha:true,antialias:true,powerPreference:"high-performance"});
  renderer.setPixelRatio(dpr);renderer.setClearColor(0x000000,0);
  renderer.outputColorSpace=T.SRGBColorSpace;renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.2;
  renderer.domElement.className="bcx-canvas";renderer.domElement.setAttribute("aria-hidden","true");
  const scene=new T.Scene(),camera=new T.PerspectiveCamera(37,1,.1,100);
  const pmrem=own(new T.PMREMGenerator(renderer));const room=new RoomEnvironment();
  try{const env=own(pmrem.fromScene(room,.04));scene.environment=env.texture}finally{room.dispose()}
  const ambient=new T.HemisphereLight(0xd9f5ff,0x4a294c,1.5);scene.add(ambient);
  const key=new T.DirectionalLight(0xffeee0,3.3);key.position.set(-4,5,7);scene.add(key);
  const rim=new T.PointLight(0x28f4d1,55,25,2);rim.position.set(3,0,-3);scene.add(rim);
  const rose=new T.PointLight(0xff78ba,38,23,2);rose.position.set(-4,1,2);scene.add(rose);
  const sculpture=new T.Group();scene.add(sculpture);
  const ribbons=COLORS.map((c,i)=>{
   const group=new T.Group();sculpture.add(group);
   const geometry=own(ribbonGeometry(i*TAU/3));
   const material=own(new T.MeshPhysicalMaterial({color:c,metalness:.63,roughness:.24,clearcoat:1,clearcoatRoughness:.18,envMapIntensity:1.2}));
   group.add(new T.Mesh(geometry,material));return group;
  });
  // Instrument rings and a radial dial anchor the artwork in a designed spatial environment.
  const dial=new T.Group();scene.add(dial);
  const ringMat=own(new T.MeshStandardMaterial({color:0x8399a9,metalness:.7,roughness:.3,transparent:true,opacity:.55}));
  const ringGeo=own(new T.TorusGeometry(3.33,.018,6,160));
  const rail=new T.Mesh(ringGeo,ringMat);dial.add(rail);
  const second=new T.Mesh(ringGeo,ringMat);second.rotation.x=.58;second.rotation.y=.32;second.scale.setScalar(1.13);dial.add(second);
  const tickGeo=own(new T.BoxGeometry(.025,.14,.025)),tickMat=own(new T.MeshBasicMaterial({color:0xb6c7d3,transparent:true,opacity:.6}));
  const ticks=own(new T.InstancedMesh(tickGeo,tickMat,96));const dummy=new T.Object3D();
  for(let i=0;i<96;i++){const a=i/96*TAU;dummy.position.set(Math.cos(a)*3.55,Math.sin(a)*3.55,-.22);dummy.rotation.set(0,0,a-Math.PI/2);dummy.scale.set(1,i%8===0?2:1,1);dummy.updateMatrix();ticks.setMatrixAt(i,dummy.matrix)}
  ticks.instanceMatrix.needsUpdate=true;dial.add(ticks);
  // Three signal pulses travel on the same spatial system; no random animation loop.
  const orbGeometry=own(new T.SphereGeometry(.075,16,12));
  const orbs=COLORS.map(c=>{const m=new T.Mesh(orbGeometry,own(new T.MeshBasicMaterial({color:c})));scene.add(m);return m});
  const dustPositions=new Float32Array(120*3);
  for(let i=0;i<120;i++){const a=seeded(i+1)*TAU,r=3.8+seeded(i+140)*2.8;dustPositions[i*3]=Math.cos(a)*r;dustPositions[i*3+1]=Math.sin(a)*r;dustPositions[i*3+2]=(seeded(i+290)-.5)*5}
  const dustGeometry=own(new T.BufferGeometry());dustGeometry.setAttribute("position",new T.BufferAttribute(dustPositions,3));
  const dust=new T.Points(dustGeometry,own(new T.PointsMaterial({color:0xc0d4e3,size:.024,transparent:true,opacity:.55,depthWrite:false})));scene.add(dust);
  const target=new T.Vector3(0,0,0);
  function frame(now:number){
   raf=0;if(disposed||contextLost||!visible||document.hidden||!dirty||!renderer)return;dirty=false;
   const p=clamp(state.progress,0,3),pose=sampleFilm(p,camera.aspect,state.arrival);
   camera.position.set(pose.x+state.pointerX*.45,pose.y+state.pointerY*.30,pose.z);
   camera.lookAt(target);camera.rotateZ(pose.roll);
   sculpture.rotation.set(.16+p*.09,pose.rotation,.12+p*.18);sculpture.scale.setScalar(pose.scale);
   ribbons.forEach((g,i)=>{const a=i*TAU/3+.6;g.position.set(Math.cos(a)*pose.spread*.65,Math.sin(a)*pose.spread*.65,(i-1)*pose.spread*.75);g.rotation.set((i-1)*pose.spread*.17,pose.spread*.23*Math.cos(a),pose.spread*.23*Math.sin(a))});
   dial.rotation.set(.13+p*.13,-.24+p*.24,p*.22);dust.rotation.y=p*.18;
   orbs.forEach((orb,i)=>{const a=p*2.6+i*TAU/3;orb.position.set(Math.cos(a)*3.33,Math.sin(a)*3.33,.12*Math.sin(a*2))});
   rim.position.set(3*Math.cos(p),1,3*Math.sin(p)-2);rose.intensity=32+pose.light*9;
   try{renderer.render(scene,camera);if(firstFrame){firstFrame=false;onReady()}}catch{onFailure();dispose();return}
   // Only use consecutive active frames for adaptive resolution, not idle gaps.
   const dt=now-lastFrame;lastFrame=now;
   if(dt>26&&dt<100)slowFrames++;else slowFrames=Math.max(0,slowFrames-1);
   if(slowFrames>=12&&!lowered){lowered=true;dpr=Math.min(dpr,1);renderer.setPixelRatio(dpr);resize()}
   else if(lowered&&slowFrames>=35){onFailure();dispose()}
  }
  request=()=>{dirty=true;if(!disposed&&!contextLost&&visible&&!document.hidden&&!raf)raf=requestAnimationFrame(frame)};
  resize=()=>{
   if(disposed||contextLost||!renderer||!host.clientWidth||!host.clientHeight)return;
   camera.aspect=host.clientWidth/host.clientHeight;camera.updateProjectionMatrix();renderer.setSize(host.clientWidth,host.clientHeight,false);request();
  };
  host.appendChild(renderer.domElement);
  renderer.domElement.addEventListener("webglcontextlost",lost);
  if(typeof ResizeObserver!=="undefined"){ro=new ResizeObserver(resize);ro.observe(host)}
  if(typeof IntersectionObserver!=="undefined"){io=new IntersectionObserver(entries=>{visible=entries[0]?.isIntersecting??true;if(visible)request();else{cancelAnimationFrame(raf);raf=0;lastFrame=0}});io.observe(host)}
  window.addEventListener("resize",resize);document.addEventListener("visibilitychange",onVisibility);
  resize();
  return {request,dispose};
 }catch(error){dispose();throw error}
}
