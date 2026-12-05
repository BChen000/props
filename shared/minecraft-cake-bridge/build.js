const fs=require('fs'),path=require('path'),{execFileSync}=require('child_process');
const HERE=__dirname;
const JAR=process.argv[2]||process.env.MC_JAR;
const OUT=process.argv[3]||path.join(HERE,'out','steve_cake_bridge.html');
const NAMES={steve:'entity/player/wide/steve',cake_top:'block/cake_top',cake_side:'block/cake_side',cake_bottom:'block/cake_bottom',oak_planks:'block/oak_planks',grass_block_top:'block/grass_block_top',grass_block_side:'block/grass_block_side',dirt:'block/dirt',stone:'block/stone',gravel:'block/gravel',water_still:'block/water_still',oak_log:'block/oak_log',oak_log_top:'block/oak_log_top',oak_leaves:'block/oak_leaves',poppy:'block/poppy',dandelion:'block/dandelion',short_grass:'block/short_grass'};
if(!JAR){console.error('usage: node build.js <minecraft.jar> [out.html]');process.exit(1);}
const T={};for(const [k,p] of Object.entries(NAMES))T[k]='data:image/png;base64,'+execFileSync('unzip',['-p',JAR,`assets/minecraft/textures/${p}.png`],{maxBuffer:1<<24}).toString('base64');
fs.mkdirSync(path.dirname(OUT),{recursive:true});
fs.writeFileSync(OUT,fs.readFileSync(path.join(HERE,'template.html'),'utf8').replace('__TEX__',JSON.stringify(T)));
console.log('wrote',OUT);
