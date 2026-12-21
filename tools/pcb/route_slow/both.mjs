// Runs fanout.mjs with one via for each pad, then slow.mjs, then fanout.mjs again for the second vias of the capacitors, which so take only
// what the slow nets leave. This is the usual way to run the two tools.
//
//   node tools/pcb/route_slow/both.mjs [fanout=file.psv] [slow=file.psv] [tries=4] [par=3] [key=value for both tools, all=1 for example]
//
//   Default files are the two in tools/pcb/copper. They are written only at the end, with the best try: fewest open pads and nets first, then
//   the least track through rail pours and over gaps of L4. Each try starts par slow.mjs runs at the same time, with other costs and seeds
//   (about 0.45 GB of memory each). Balls of U301 that were shut in get more room from the fanout in the next try.
import {spawn} from 'child_process'; import path from 'path'; import fs from 'fs'; import os from 'os';
import {args,HERE,COPPER} from './lib.mjs';
const A=args(), F=A.fanout??path.join(COPPER,'fanout.psv'), S=A.slow??path.join(COPPER,'slow.psv'), T=fs.mkdtempSync(path.join(os.tmpdir(),'slow-')), PAR=+(A.par??3);
const rest=Object.entries(A).filter(([k])=>!/^(fanout|slow|tries|par|boost|out|add|skip)$/.test(k)).map(([k,v])=>k+'='+v), join=(...a)=>a.filter(Boolean).join(',');
const run=(f,a)=>new Promise((ok,no)=>{const p=spawn(process.execPath,[path.join(HERE,f),...a,...rest]);let o='',e='';p.stdout.on('data',d=>o+=d);p.stderr.on('data',d=>e+=d);p.on('close',c=>c===null||c>1||/^\s+at /m.test(e)?no(Error(f+' failed\n'+e)):ok(o))});
const opens=t=>t.match(/^STILL OPEN (.*)$/m)?.[1]??'', SET=[[],['via=2'],['via=2','gapc=3','pour=8'],['gapc=3'],['cap=40','hi=3','grow=1.2','iters=100']];
let boost=new Set((A.boost??'').split(',').filter(Boolean)),best=null,seed=+(A.seed??1);
for(let k=0;k<+(A.tries??4);k++){const f=path.join(T,`f${k}.psv`);
  const a=await run('fanout.mjs',['two=0','out='+f,'boost='+[...boost].join(','),'skip='+(A.skip??''),...(A.add?['add='+A.add]:[]),...(k>2?['keep=8']:[])]), na=opens(a)?opens(a).split(', ').length:0;
  const V=await Promise.all(Array.from({length:PAR},async(_,i)=>{const s=path.join(T,`s${k}_${i}.psv`),b=await run('slow.mjs',['out='+s,'add='+join(A.add,f),'skip='+join(A.skip,'fanout'),'seed='+(seed+k*PAR+i),...SET[i%SET.length]]);
    const [x,y]=b.match(/(\d+) of (\d+) nets closed/).slice(1),d=b.match(/^damage ([\d.]+) mm.*?(\d+) gaps/m);return{n:na+(y-x),dmg:+d[1]+3*d[2],f,s,a,b}}));
  V.sort((p,q)=>p.n-q.n||p.dmg-q.dmg);const v=V[0];
  console.log(`try ${k+1}: fanout ${a.match(/\d+ of \d+ pads joined, \d+ vias/)}, slow ${V.map(v=>v.b.match(/\d+ of \d+ nets closed/)[0].replace(' nets closed','')).join(' / ')} nets closed${opens(v.b)?', open: '+opens(v.b):''}`);
  if(!best||v.n<best.n||v.n==best.n&&v.dmg<best.dmg)best=v;if(!v.n||k>0&&!opens(best.a)&&!/other slow nets|no way through/.test(opens(best.b)))break;          // what other blocks shut in does not open by trying again
  for(const v of V)for(const m of opens(v.b).matchAll(/(\S+) \(shut in/g))boost.add(m[1])}
let more='';try{more=await run('fanout.mjs',['more='+best.f,'out='+best.f,'add='+join(A.add,best.f,best.s),'skip='+join(A.skip,'fanout','slow')])}catch(e){more='second vias and stitching failed, files kept without them\n'+e.message}
fs.copyFileSync(best.f,F);fs.copyFileSync(best.s,S);console.log(best.a.replaceAll(best.f,F)+more);console.log(best.b.replaceAll(best.s,S));fs.rmSync(T,{recursive:true,force:true});
process.exitCode=best.n?1:0;
