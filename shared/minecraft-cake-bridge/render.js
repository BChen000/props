const CHROME=process.env.CHROME||'/usr/bin/google-chrome';const {chromium}=require('playwright-core');const fs=require('fs');const {spawn}=require('child_process');
const [htmlArg,mode,arg]=process.argv.slice(2);const html=require('path').resolve(htmlArg);
(async()=>{
const b=await chromium.launch({executablePath:CHROME,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const p=await b.newPage({viewport:{width:540,height:960}});
p.on('console',m=>console.log('PAGE',m.text()));p.on('pageerror',e=>console.log('ERR',e.message));
await p.addInitScript(()=>{window.__RENDER__=true;});
await p.route('https://unpkg.com/three@0.170.0/build/**',r=>r.fulfill({path:__dirname+'/node_modules/three/build/'+r.request().url().split('/').pop(),contentType:'text/javascript'}));
await p.goto('file://'+html);await p.waitForFunction(()=>window.SCENE_READY,null,{timeout:120000});
const grab=t=>p.evaluate(t=>{renderAt(t);return document.querySelector('canvas').toDataURL('image/jpeg',0.92).split(',')[1];},t);
if(mode==='stills'){for(const t of arg.split(',').map(Number)){fs.mkdirSync('out',{recursive:true});fs.writeFileSync(`out/still_${t}.jpg`,Buffer.from(await grab(t),'base64'));}}
else{const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate','30','-c:v','mjpeg','-i','-','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',arg],{stdio:['pipe','inherit','inherit']});
 const t0=Date.now();const N=Math.round(30*Number(process.env.DUR||5));for(let i=0;i<N;i++){const buf=Buffer.from(await grab(i/30),'base64');if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r));}
 ff.stdin.end();await new Promise(r=>ff.on('close',c=>{console.log('ffmpeg exit',c,'secs',(Date.now()-t0)/1000);r();}));}
await b.close();})();
