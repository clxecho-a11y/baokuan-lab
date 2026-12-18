// Smoke test of the built site in jsdom. Needs jsdom: npm i --prefix /tmp/jt jsdom@24 ; NODE_PATH=/tmp/jt/node_modules node updater/test.js
const {JSDOM,VirtualConsole}=require('jsdom');const fs=require('fs');const path=require('path');
const root=path.join(__dirname,'..')+'/';let errs=[];
const vc=new VirtualConsole();vc.on('jsdomError',e=>errs.push(e.message));
const html=fs.readFileSync(root+'index.html','utf8').replace('<script src="features.js"></script>','<script>'+fs.readFileSync(root+'features.js','utf8')+'</script>');
const dom=new JSDOM(html,{runScripts:'dangerously',virtualConsole:vc,url:'https://x.test/',beforeParse(w){
 w.fetch=async(u)=>{const p=root+u;if(!fs.existsSync(p))return{ok:false,json:async()=>{throw 1}};const b=fs.readFileSync(p);
  return{ok:true,json:async()=>JSON.parse(b.toString()),body:{getReader(){let d=false;return{read:async()=>{if(d)return{done:true};d=true;return{done:false,value:new Uint8Array(b)}}}}}}};
 w.TextDecoder=require('util').TextDecoder;w.matchMedia=()=>({matches:false,addEventListener(){}});}});
setTimeout(async()=>{const d=dom.window.document;const fail=[];
 const info=d.getElementById('mInfo').textContent;console.log('info:',info);
 if(!/個自家頻道/.test(info))fail.push('data did not load');
 const gal=d.querySelectorAll('#gal a').length,rows=d.querySelectorAll('#vt tbody tr').length;console.log('gallery',gal,'table rows',rows);
 if(gal<10)fail.push('gallery has '+gal+' thumbnails');if(rows<20)fail.push('table has '+rows+' rows');
 if(!d.getElementById('liftBars').children.length)fail.push('pattern bars empty');
 d.getElementById('sEx').click();d.getElementById('gEx').click();await new Promise(r=>setTimeout(r,1500));
 const sc=[...'ABC'].map(v=>d.getElementById('v'+v).querySelector('.sc')?.textContent);console.log('scores',sc.join(' '));
 if(sc.some(s=>!/^\d+$/.test(s||'')))fail.push('scorer broken');
 const g=d.querySelectorAll('#gOut .gc').length;console.log('generator suggestions',g);if(!g)fail.push('generator broken');
 if(errs.length)fail.push('script errors: '+errs.slice(0,3).join(' | '));
 if(fail.length){console.log('FAIL: '+fail.join('; '));process.exit(1)}console.log('PASS');process.exit(0)},20000);
