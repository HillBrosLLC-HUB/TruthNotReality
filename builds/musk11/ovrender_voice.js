// Renders the transparent overlay frames on the voice timing (beats_voice.json).
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const beats=JSON.parse(fs.readFileSync('beats_voice.json','utf8'));const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.addInitScript(bs=>{window.__BEATS=bs},beats);
await p.goto('file://'+process.cwd()+'/overlay.html');await p.waitForFunction('window.READY');const dur=await p.evaluate('DUR');const N=Math.ceil(dur*30);
fs.mkdirSync('ovframes',{recursive:true});
for(let f=0;f<N;f++){await p.evaluate(t=>render(t),f/30);await p.screenshot({path:`ovframes/o${String(f).padStart(5,'0')}.png`,omitBackground:true});}
console.log('overlay frames',N);await b.close();})();
