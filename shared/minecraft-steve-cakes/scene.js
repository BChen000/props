const {W,H,DUR,CAKES}=SETTINGS;
const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
renderer.setSize(W,H);renderer.setPixelRatio(1);
renderer.outputColorSpace=THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);
const scene=new THREE.Scene();
scene.background=new THREE.Color(0x78a7ff);
scene.fog=new THREE.Fog(0x9fc3ff,18,40);
const camera=new THREE.PerspectiveCamera(50,W/H,0.1,100);
scene.add(new THREE.HemisphereLight(0xffffff,0x667755,1.6));
const sun=new THREE.DirectionalLight(0xffffff,1.6);sun.position.set(5,10,6);scene.add(sun);

const tex=n=>{const t=new THREE.TextureLoader().load(TEX[n]);t.magFilter=THREE.NearestFilter;t.minFilter=THREE.NearestFilter;t.colorSpace=THREE.SRGBColorSpace;return t};
const rep=(n,x,y)=>{const t=tex(n);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.repeat.set(x,y);return t};
const lam=(o)=>new THREE.MeshLambertMaterial(o);

const plank=lam({map:tex('oak_planks')});
const grassTop=lam({map:tex('grass_block_top'),color:0x7cbd5a});
const dirt=lam({map:tex('dirt')});
const stone=lam({map:tex('stone')});
const cube=new THREE.BoxGeometry(1,1,1);

function blockField(x0,x1,z0,z1,y,mats){
  const n=(x1-x0+1)*(z1-z0+1);const m=new THREE.InstancedMesh(cube,mats,n);let i=0;const o=new THREE.Object3D();
  for(let x=x0;x<=x1;x++)for(let z=z0;z<=z1;z++){o.position.set(x,y,z);o.updateMatrix();m.setMatrixAt(i++,o.matrix)}
  scene.add(m);return m;
}
const grassMats=[dirt,dirt,grassTop,dirt,dirt,dirt];
blockField(-16,-5,-14,8,-0.5,grassMats);blockField(5,16,-14,8,-0.5,grassMats);
blockField(-16,-5,-14,8,-1.5,dirt);blockField(5,16,-14,8,-1.5,dirt);
blockField(-4,4,-14,8,-2.5,stone);
for(let x=-6;x<=6;x++){const b=new THREE.Mesh(cube,plank);b.position.set(x,-0.5,0);scene.add(b)}

const waterTex=tex('water_still');waterTex.wrapS=waterTex.wrapT=THREE.RepeatWrapping;waterTex.repeat.set(9,1/32*23);
const water=new THREE.Mesh(new THREE.PlaneGeometry(9,23),lam({map:waterTex,color:0x3f76e4,transparent:true,opacity:0.85}));
water.rotation.x=-Math.PI/2;water.position.set(0,-0.15,-3);scene.add(water);
const wTex=water.material.map;wTex.repeat.set(9,23/32);

const skin=tex('steve');
function part(w,h,d,u,v,inflate=0){
  const g=new THREE.BoxGeometry((w+inflate)/16,(h+inflate)/16,(d+inflate)/16);
  const r=(x,y,ww,hh)=>{const u0=x/64,u1=(x+ww)/64,vt=1-y/64,vb=1-(y+hh)/64;return[u0,vt,u1,vt,u0,vb,u1,vb]};
  const f=[r(u+d+w,v+d,d,h),r(u,v+d,d,h),r(u+d,v,w,d),r(u+d+w,v,w,d),r(u+d,v+d,w,h),r(u+2*d+w,v+d,w,h)];
  g.setAttribute('uv',new THREE.Float32BufferAttribute(f.flat(),2));
  return new THREE.Mesh(g,lam({map:skin,transparent:inflate>0,alphaTest:0.5}));
}
const steve=new THREE.Group();scene.add(steve);
const head=new THREE.Group();head.position.y=24/16;steve.add(head);
const hm=part(8,8,8,0,0);hm.position.y=4/16;head.add(hm);
const hat=part(8,8,8,32,0,1);hat.position.y=4/16;head.add(hat);
const body=part(8,12,4,16,16);body.position.y=18/16;steve.add(body);
function limb(u,v,x,y){const p=new THREE.Group();p.position.set(x/16,y/16,0);const m=part(4,12,4,u,v);m.position.y=-5/16;p.add(m);steve.add(p);return p}
const rArm=limb(40,16,-6,22),lArm=limb(32,48,6,22),rLeg=limb(0,16,-2,12),lLeg=limb(16,48,2,12);

const cakeMat=[lam({map:tex('cake_side')}),lam({map:tex('cake_side')}),lam({map:tex('cake_top')}),lam({map:tex('cake_bottom')}),lam({map:tex('cake_side')}),lam({map:tex('cake_side')})];
const cakeGeo=new THREE.BoxGeometry(14/16,8/16,14/16);
const uvs=cakeGeo.attributes.uv;for(let f=0;f<6;f++)for(let k=0;k<4;k++){const i=f*4+k,side=f!=2&&f!=3;uvs.setX(i,1/16+uvs.getX(i)*14/16);uvs.setY(i,side?(uvs.getY(i)>0.5?0.5:0):1/16+uvs.getY(i)*14/16)}
const stack=new THREE.Group();stack.position.set(0,22/16,13/16);steve.add(stack);
const cakes=[];for(let i=0;i<CAKES;i++){const c=new THREE.Mesh(cakeGeo,cakeMat);c.position.y=4/16+i*8/16;stack.add(c);cakes.push(c)}

window.renderAt=function(t){
  const p=t/DUR,x=-8+p*15.5;
  const ph=t*Math.PI*2*1.4,s=Math.sin(ph);
  steve.position.set(x,Math.abs(Math.cos(ph))*0.04,0);steve.rotation.y=Math.PI/2;
  rLeg.rotation.x=s*0.55;lLeg.rotation.x=-s*0.55;
  rArm.rotation.x=lArm.rotation.x=-1.25+Math.sin(ph*2)*0.03;
  head.rotation.x=0.12;head.rotation.y=Math.sin(t*1.3)*0.15;
  stack.rotation.z=Math.sin(ph)*0.03;
  cakes.forEach((c,i)=>{c.position.x=Math.sin(ph+i*0.6)*0.012*i;c.rotation.y=Math.sin(t*2+i)*0.03*i});
  wTex.offset.y=-Math.floor(t*10)%32/32;
  camera.position.set(x+1.4,2.1,6.2);camera.lookAt(x+0.6,1.5,0);
  renderer.render(scene,camera);
};
window.ready=new Promise(r=>THREE.DefaultLoadingManager.onLoad=r);
if(!window.CAPTURE){const t0=performance.now();(function loop(){renderAt(((performance.now()-t0)/1000)%DUR);requestAnimationFrame(loop)})()}
