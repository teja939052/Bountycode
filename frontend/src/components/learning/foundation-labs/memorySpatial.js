// Optional Three.js teaching scene. No perpetual render loop, no grading.
export async function renderMemory(host,cells,active,isCurrent){
 let renderer,observer,raf=0,disposed=false;const resources=[];
 const dispose=()=>{disposed=true;cancelAnimationFrame(raf);observer?.disconnect();resources.forEach(r=>r.dispose());renderer?.dispose();renderer?.domElement.remove()};
 try{
  const T=await import("three");if(!isCurrent()||!host.isConnected)return null;
  renderer=new T.WebGLRenderer({antialias:true,alpha:true});renderer.setPixelRatio(Math.min(1.5,window.devicePixelRatio||1));host.replaceChildren(renderer.domElement);
  const scene=new T.Scene(),camera=new T.PerspectiveCamera(37,1,.1,60);camera.position.set(4,5,9);camera.lookAt(0,0,0);
  scene.add(new T.HemisphereLight(0xffffff,0xb0caba,2));const lamp=new T.DirectionalLight(0xffffff,2);lamp.position.set(2,6,4);scene.add(lamp);
  const box=new T.BoxGeometry(1.4,.35,1.1),payload=new T.BoxGeometry(.85,.75,.75);resources.push(box,payload);
  const count=Math.max(1,cells.length),space=1.65;let moving;
  for(let i=0;i<cells.length;i++){
   const c=cells[i],x=(i-(count-1)/2)*space,mat=new T.MeshStandardMaterial({color:0xd8e6dc,roughness:.6});resources.push(mat);
   const base=new T.Mesh(box,mat);base.position.set(x,-.2,0);scene.add(base);
   if(c.value==="empty")continue;
   const canvas=document.createElement("canvas");canvas.width=256;canvas.height=256;const ctx=canvas.getContext("2d");
   if(ctx){ctx.fillStyle=c.label===active?"#146b43":"#eef5ef";ctx.fillRect(0,0,256,256);ctx.fillStyle=c.label===active?"#ffffff":"#173f29";ctx.font="bold 48px sans-serif";ctx.textAlign="center";ctx.fillText(c.label,128,85,230);ctx.font="bold 64px sans-serif";ctx.fillText(c.value,128,165,230)}
   const map=new T.CanvasTexture(canvas),material=new T.MeshStandardMaterial({map,roughness:.45});resources.push(map,material);
   const value=new T.Mesh(payload,material);value.position.set(x,.4,0);scene.add(value);if(c.label===active)moving=value;
  }
  function draw(){if(disposed)return;const w=Math.max(1,host.clientWidth);renderer.setSize(w,200,false);camera.aspect=w/200;camera.position.z=Math.max(9,count*2.6);camera.updateProjectionMatrix();renderer.render(scene,camera)}
  draw();if(typeof ResizeObserver!=="undefined"){observer=new ResizeObserver(draw);observer.observe(host)}
  if(moving&&!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches){const start=performance.now();const tick=now=>{if(disposed)return;const t=Math.min(1,(now-start)/700);moving.position.y=.4+Math.sin(Math.PI*t)*1.15;renderer.render(scene,camera);if(t<1)raf=requestAnimationFrame(tick)};raf=requestAnimationFrame(tick)}
  return dispose;
 }catch{dispose();return null}
}
