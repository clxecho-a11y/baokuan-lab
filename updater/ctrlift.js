// Reads {dec, chMed} on stdin, prints the click-rate lift of each title feature (same as the first build).
require('../features.js');const TF=globalThis.TF;
let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{const {dec,chMed}=JSON.parse(s);
 const med=a=>{a=a.slice().sort((x,y)=>x-y);return a[Math.floor(a.length/2)]};const out=[];
 for(const fk of Object.keys(TF.FEATURE_LABELS).concat(TF.TOPICS.map(t=>'T:'+t[0]))){const w=[],wo=[];
  for(const d of dec){if(!chMed[d.ch])continue;const f=TF.features(d.title);const has=fk.startsWith('T:')?f.topics.includes(fk.slice(2)):!!f[fk];(has?w:wo).push(d.ctr/chMed[d.ch])}
  if(w.length<8||!wo.length)continue;out.push({k:fk,n:w.length,rel:+(med(w)/med(wo)).toFixed(3)})}
 out.sort((a,b)=>b.rel-a.rel);process.stdout.write(JSON.stringify(out))});
