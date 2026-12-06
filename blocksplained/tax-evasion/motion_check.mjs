// node motion_check.mjs [limb_m] [root_m]   -> every frame where a part of a rig jumps more than limb_m (0.3) relative to its
// root, or the root moves more than root_m (0.25), in one frame. Poses every frame without drawing (about 2 min).
// "cut": the camera cut on that frame, so a jump there is hidden; anything else listed is a pop to fix or a move meant to be fast.
import path from 'path';
import { fileURLToPath } from 'url';
const HERE = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.dirname(HERE);
const LIMB = +(process.argv[2] || 0.3), ROOTM = +(process.argv[3] || 0.25);
const { serve } = await import('./serve.mjs');
const { chromium } = await import(process.env.PLAYWRIGHT || '/opt/npm-tools/node_modules/playwright/index.mjs');
const srv = await serve(ROOT);
const browser = await chromium.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome', args: ['--use-angle=swiftshader','--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 270, height: 480 } });
page.on('pageerror', e => console.log('ERR', e.message));
await page.goto(srv.url + 'tax-evasion/index.html');
await page.waitForFunction(() => window.setup); await page.evaluate(() => window.setup());
const res = await page.evaluate(([LIMB, ROOTM]) => {
  const {THREE,camera,steve,blk,vil,farmer,golem,bb,D,poseSteve,poseVil,poseBlk,poseGolemAt,poseBB,updPistons,camAt}=window.DBG();
  const RIGS={steve:()=>steve.root,dancer:()=>D.root||D,blk:()=>blk.root,vil:()=>vil.root,farmer:()=>farmer.root,golem:()=>golem.root,bb:()=>bb.root};
  const v=new THREE.Vector3(),out=[];let prev=null,pc=null;
  const n=Math.round(window.info.frames);
  for(let f=0;f<n;f++){const t=f/30;
    poseSteve(t);poseVil(t);poseBlk(t);poseGolemAt(t);poseBB(t);updPistons(t);camAt(t);
    camera.updateMatrixWorld();const cp=camera.position.clone(),cd=new THREE.Vector3();camera.getWorldDirection(cd);
    const cur={};for(const[k,g]of Object.entries(RIGS)){const r=g();if(!r||!r.visible){cur[k]=null;continue;}r.updateMatrixWorld(true);
      const ps=[];r.traverse(o=>{if(o.isMesh){o.getWorldPosition(v);ps.push(v.toArray());}});
      const rp=new THREE.Vector3();r.getWorldPosition(rp);cur[k]={ps,rp:rp.toArray()};}
    const cut=pc?(cp.distanceTo(pc[0])>0.25||cd.angleTo(pc[1])>0.12):false;
    if(prev){for(const k in cur){const a=prev[k],b=cur[k];if(!a||!b||a.ps.length!==b.ps.length)continue;
      const rd=Math.hypot(...b.rp.map((x,i)=>x-a.rp[i]));let mx=0;
      for(let i=0;i<b.ps.length;i++){const d=Math.hypot(...b.ps[i].map((x,j)=>x-a.ps[i][j]-(b.rp[j]-a.rp[j])));if(d>mx)mx=d;}
      if((mx>LIMB||rd>ROOTM)&&!(cut&&rd>0.5))out.push({f,t:+t.toFixed(2),k,limb:+mx.toFixed(2),root:+rd.toFixed(2),cut});}}
    prev=cur;pc=[cp,cd];}
  return out;}, [LIMB, ROOTM]);
for (const r of res) console.log(JSON.stringify(r));
await browser.close(); process.exit(0);
