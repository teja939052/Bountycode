// Optional enhancement: no WebGL or dependency failure blocks the SVG/table lesson.
export async function enhanceSpatial(host, dimensions, isCurrent) {
 let renderer,geometry,material,edges,lineMaterial,observer;
 let disposed=false;const fallback=[...host.childNodes].map(n=>n.cloneNode(true));
 const dispose=()=>{disposed=true;observer?.disconnect();geometry?.dispose();material?.dispose();edges?.dispose();lineMaterial?.dispose();renderer?.dispose();renderer?.domElement.remove();};
 try {
  const THREE=await import('three');
  if(!isCurrent()||!host.isConnected)return dispose;
  const [w,h,d]=dimensions,scale=2.6/Math.max(w,h,d);
  renderer=new THREE.WebGLRenderer({antialias:true,alpha:true});renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));
  const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(38,1,.1,100);
  camera.position.set(5,4,6);camera.lookAt(0,0,0);
  geometry=new THREE.BoxGeometry(w*scale,h*scale,d*scale);
  material=new THREE.MeshStandardMaterial({color:0x4db8a2,transparent:true,opacity:.78,roughness:.5});
  const group=new THREE.Group();group.add(new THREE.Mesh(geometry,material));
  edges=new THREE.EdgesGeometry(geometry);lineMaterial=new THREE.LineBasicMaterial({color:0xd6fff6});group.add(new THREE.LineSegments(edges,lineMaterial));scene.add(group);
  scene.add(new THREE.HemisphereLight(0xffffff,0x25304a,2));const light=new THREE.DirectionalLight(0xffffff,2);light.position.set(3,6,5);scene.add(light);
  const canvas=renderer.domElement;canvas.setAttribute('aria-label',`Rotatable cuboid ${w} by ${h} by ${d}`);canvas.setAttribute('role','img');
  const draw=()=>{if(disposed)return;const width=Math.max(100,host.clientWidth);renderer.setSize(width,240,false);camera.aspect=width/240;camera.updateProjectionMatrix();renderer.render(scene,camera);};
  const controls=document.createElement('div');controls.className='spatial-controls';
  for(const [label,axis,delta] of [['Rotate left','y',-.35],['Rotate right','y',.35],['Tilt up','x',-.25],['Tilt down','x',.25]]){const b=document.createElement('button');b.type='button';b.textContent=label;b.addEventListener('click',()=>{group.rotation[axis]+=delta;draw();});controls.append(b);}
  host.replaceChildren(canvas,controls);draw();observer=new ResizeObserver(draw);observer.observe(host);
  return ()=>{dispose();controls.remove();};
 }catch(e){dispose();if(isCurrent()&&host.isConnected)host.replaceChildren(...fallback);return ()=>{};}
}
export async function animateLesson(host,isCurrent){
 if(matchMedia('(prefers-reduced-motion: reduce)').matches)return ()=>{};
 try{const {animate,stagger}=await import('animejs');if(!isCurrent())return ()=>{};const nodes=host.querySelectorAll('.domain-table tr, .concept-card');if(!nodes.length)return ()=>{};const animation=animate(nodes,{opacity:[0,1],translateY:[8,0],duration:280,delay:stagger(24),ease:'outQuad'});return ()=>animation.cancel();}catch(e){return ()=>{};}
}
