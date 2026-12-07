import {useEffect,useRef,useState} from "react";
type Props={mode:number;paused:boolean};
export default function LearningOrbit({mode,paused}:Props){
 const host=useRef<HTMLDivElement>(null),selected=useRef(mode),freeze=useRef(paused);
 const [ready,setReady]=useState(false);
 useEffect(()=>{selected.current=mode},[mode]);useEffect(()=>{freeze.current=paused},[paused]);
 useEffect(()=>{
  const el=host.current;if(!el||window.matchMedia("(prefers-reduced-motion: reduce)").matches)return;
  let disposed=false,cleanup=()=>{};let observer:IntersectionObserver|undefined;
  async function start(){
   try{
    const T=await import("three");if(disposed)return;
    const renderer=new T.WebGLRenderer({alpha:true,antialias:true,powerPreference:"low-power"});
    const scene=new T.Scene(),camera=new T.PerspectiveCamera(36,1,.1,80);
    camera.position.set(0,0,11);renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,1.5));
    renderer.setClearColor(0x000000,0);el!.appendChild(renderer.domElement);
    const group=new T.Group();scene.add(group);
    const geometries:any[]=[],materials:any[]=[],rings:any[]=[];
    const colors=[0x597a6c,0xca9850,0x4c6c91];
    const coreGeo=new T.IcosahedronGeometry(.76,2),coreMat=new T.MeshStandardMaterial({color:0xece9dc,roughness:.32,metalness:.15});
    geometries.push(coreGeo);materials.push(coreMat);group.add(new T.Mesh(coreGeo,coreMat));
    const ringGeo=new T.TorusGeometry(1.75,.073,16,100);geometries.push(ringGeo);
    const beadGeo=new T.SphereGeometry(.18,20,16);geometries.push(beadGeo);
    for(let i=0;i<3;i++){
     const mat=new T.MeshStandardMaterial({color:colors[i],roughness:.35,metalness:.18});materials.push(mat);
     const orbit=new T.Group();orbit.rotation.set(.67+i*.54,.25+i*.93,i*2.1);
     orbit.add(new T.Mesh(ringGeo,mat));const bead=new T.Mesh(beadGeo,mat);orbit.add(bead);group.add(orbit);rings.push({orbit,bead,mat});
    }
    const wireGeo=new T.SphereGeometry(2.24,26,18),wireMat=new T.MeshBasicMaterial({color:0xa2b3ab,wireframe:true,transparent:true,opacity:.07});geometries.push(wireGeo);materials.push(wireMat);group.add(new T.Mesh(wireGeo,wireMat));
    scene.add(new T.HemisphereLight(0xffffff,0xa9ad99,2.8));const light=new T.DirectionalLight(0xffffff,2.8);light.position.set(4,5,7);scene.add(light);
    let visible=true,raf=0,last=0,elapsed=0,px=0,py=0,lost=false;
    const resize=()=>{const w=el!.clientWidth,h=el!.clientHeight;if(!w||!h)return;camera.aspect=w/h;camera.updateProjectionMatrix();renderer.setSize(w,h,false);renderer.render(scene,camera)};
    const ro=new ResizeObserver(resize);ro.observe(el!);resize();
    const pointer=(e:PointerEvent)=>{const r=el!.getBoundingClientRect();px=(e.clientX-r.left)/Math.max(1,r.width)-.5;py=(e.clientY-r.top)/Math.max(1,r.height)-.5};
    const reset=()=>{px=0;py=0};el!.addEventListener("pointermove",pointer);el!.addEventListener("pointerleave",reset);
    const contextLost=(e:Event)=>{e.preventDefault();lost=true;setReady(false);cancelAnimationFrame(raf)};
    renderer.domElement.addEventListener("webglcontextlost",contextLost);
    const tick=(now:number)=>{if(disposed||lost)return;raf=requestAnimationFrame(tick);const dt=Math.min(.05,(now-(last||now))/1000);last=now;if(!visible||document.hidden||freeze.current)return;elapsed+=dt;group.rotation.y=.22+elapsed*.15+px*.35;group.rotation.x=.12+py*.28;
     rings.forEach(({orbit,bead,mat},i)=>{const a=elapsed*(.55+i*.13)+i*2.1;bead.position.set(Math.cos(a)*1.75,Math.sin(a)*1.75,0);const active=i===selected.current;mat.emissive.setHex(active?colors[i]:0);mat.emissiveIntensity=active?.18:0;orbit.scale.setScalar(active?1.045:1)});
     renderer.render(scene,camera)};
    const io=new IntersectionObserver(entries=>{visible=entries[0]?.isIntersecting??false});io.observe(el!);
    cleanup=()=>{cancelAnimationFrame(raf);ro.disconnect();io.disconnect();el!.removeEventListener("pointermove",pointer);el!.removeEventListener("pointerleave",reset);renderer.domElement.removeEventListener("webglcontextlost",contextLost);geometries.forEach(g=>g.dispose());materials.forEach(m=>m.dispose());renderer.dispose();renderer.domElement.remove()};
    if(disposed){cleanup();return}setReady(true);raf=requestAnimationFrame(tick);
   }catch{if(!disposed)setReady(false)}
  }
  observer=new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting)){observer?.disconnect();void start()}},{rootMargin:"120px"});observer.observe(el);
  return()=>{disposed=true;observer?.disconnect();cleanup()};
 },[]);
 return <div className="lp-orbit-host" ref={host} data-webgl={ready?"ready":"fallback"} aria-hidden="true"><svg className="lp-orbit-fallback" viewBox="0 0 420 360"><circle cx="210" cy="180" r="128" fill="none" stroke="#d3dcd3" strokeDasharray="3 7"/><ellipse cx="210" cy="180" rx="130" ry="50" transform="rotate(30 210 180)" fill="none" stroke="#597a6c" strokeWidth="9"/><ellipse cx="210" cy="180" rx="130" ry="50" transform="rotate(150 210 180)" fill="none" stroke="#ca9850" strokeWidth="9"/><ellipse cx="210" cy="180" rx="130" ry="50" transform="rotate(90 210 180)" fill="none" stroke="#4c6c91" strokeWidth="9"/><circle cx="210" cy="180" r="42" fill="#eee9da" stroke="#bfc9bb"/><circle cx="306" cy="110" r="10" fill="#597a6c"/><circle cx="132" cy="249" r="10" fill="#ca9850"/></svg></div>
}
