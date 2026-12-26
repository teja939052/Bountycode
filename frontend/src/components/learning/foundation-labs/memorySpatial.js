// One WebGL context per mounted viewer. State arrives from the simulation cursor.
// No private animation clock, no continual rendering, no grading.
export async function createMemoryScene(host,isCurrent,onLost){
 const T=await import("three");if(!isCurrent()||!host.isConnected)return null;
 let renderer,observer,disposed=false,lost=false,group,scene,camera,count=1;
 const resources=[];
 const clearState=()=>{if(group)scene.remove(group);for(const r of resources.splice(0))r.dispose();group=undefined};
 const dispose=()=>{if(disposed)return;disposed=true;observer?.disconnect();clearState();if(renderer){const canvas=renderer.domElement;canvas.removeEventListener("webglcontextlost",contextLost);canvas.remove();renderer.dispose();renderer.forceContextLoss()}};
 function contextLost(event){if(disposed)return;event.preventDefault();lost=true;onLost?.();dispose()}
 function draw(){
  if(disposed||lost)return;const w=Math.max(1,host.clientWidth),h=Math.max(170,Math.min(240,w*.68)),aspect=w/h;
  renderer.setSize(w,h,false);camera.aspect=aspect;
  // Fit the complete horizontal row on portrait displays, using the narrower FOV.
  const distance=Math.max(7,(count*1.7+1.6)/(2*Math.tan(37*Math.PI/360)*Math.min(1,aspect)));
  camera.position.set(distance*.32,distance*.44,distance*.9);camera.lookAt(0,0,0);camera.updateProjectionMatrix();renderer.render(scene,camera);
 }
 function update(cells,active){
  if(disposed||lost)return;
  clearState();group=new T.Group();scene.add(group);count=Math.max(1,cells.length);
  const box=new T.BoxGeometry(1.4,.35,1.1),payload=new T.BoxGeometry(.85,.75,.75);resources.push(box,payload);
  for(let i=0;i<cells.length;i++){
   const c=cells[i],x=(i-(count-1)/2)*1.65,mat=new T.MeshStandardMaterial({color:0xd8e6dc,roughness:.6});resources.push(mat);
   const base=new T.Mesh(box,mat);base.position.set(x,-.2,0);group.add(base);
   const canvas=document.createElement("canvas");canvas.width=256;canvas.height=256;const ctx=canvas.getContext("2d");
   if(ctx){ctx.fillStyle=c.label===active?"#146b43":"#eef5ef";ctx.fillRect(0,0,256,256);ctx.fillStyle=c.label===active?"#ffffff":"#173f29";ctx.font="bold 48px sans-serif";ctx.textAlign="center";ctx.fillText(c.label,128,85,230);ctx.font="bold 64px sans-serif";ctx.fillText(c.value,128,165,230)}
   const map=new T.CanvasTexture(canvas),material=new T.MeshStandardMaterial({map,roughness:.45});resources.push(map,material);
   const value=new T.Mesh(payload,material);value.position.set(x,c.label===active ? .65 : .4,0);group.add(value);
  }
  draw();
 }
 try{
  renderer=new T.WebGLRenderer({antialias:true,alpha:true});renderer.setPixelRatio(Math.min(1.5,window.devicePixelRatio||1));host.replaceChildren(renderer.domElement);
  renderer.domElement.addEventListener("webglcontextlost",contextLost);
  scene=new T.Scene();camera=new T.PerspectiveCamera(37,1,.1,100);
  scene.add(new T.HemisphereLight(0xffffff,0xb0caba,2));const lamp=new T.DirectionalLight(0xffffff,2);lamp.position.set(2,6,4);scene.add(lamp);
  if(typeof ResizeObserver!=="undefined"){observer=new ResizeObserver(draw);observer.observe(host)}
  return {update,dispose};
 }catch{dispose();return null}
}
