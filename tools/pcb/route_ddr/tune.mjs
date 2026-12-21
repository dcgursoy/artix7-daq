// Runs router.mjs and finish.mjs in up to four chains. Each round measures how much delay every net lacks, sizes its meander envelope and
// raises the price of length for the nets that set the target of their group. Stops a chain when nothing is short any more.
// usage: node tune.mjs workdir rounds [key=value ... passed to the router]
import fs from 'fs'; import path from 'path'; import {spawn} from 'child_process'; import {fileURLToPath} from 'url';
const HERE=path.dirname(fileURLToPath(import.meta.url)), W=process.argv[2], ROUNDS=+process.argv[3], EX=process.argv.slice(4), CH=+(EX.find(e=>e.startsWith('chains='))?.slice(7)??4), OFF=+(EX.find(e=>e.startsWith('first='))?.slice(6)??1), PASS=EX.filter(e=>!/^(chains|first)=/.test(e));
const FIN=PASS.filter(e=>/^f\./.test(e)).map(e=>e.slice(2)), RT=PASS.filter(e=>!/^f\./.test(e));
fs.mkdirSync(W,{recursive:true}); const run=(f,a)=>new Promise(r=>{let o='';const p=spawn('node',[path.join(HERE,f),...a]);p.stdout.on('data',d=>o+=d);p.stderr.on('data',d=>o+=d);p.on('close',()=>r(o))});
const main={};for(const n of['DQ0','DQ1','DQ2','DQ3','DQ4','DQ5','DQ6','DQ7','DM0','DQS0'])main[n]=0;for(const n of['DQ8','DQ9','DQ10','DQ11','DQ12','DQ13','DQ14','DQ15','DM1','DQS1'])main[n]=1;
const VAR=['hi=1 pmax=10','hi=1.5 pmax=8','hi=2 pmax=20','hi=.6 pmax=12'];
async function chain(c){let env={DQ6:1,DQ2:.8,DQ0:.7,DQ1:.5,DQ5:.5,DQ4:.4,DQS0:.4,DQ3:.4,DQ13:.6,DQ11:.6,DQ15:.4,DQ8:.4,DQ9:.4,DQS1:.4,CK:1.4},crit={};const best={cost:1e9};let last=null,fails=0;
 for(let k=1;k<=ROUNDS;k++){const b=path.join(W,`c${c}r${k}`),v=VAR[(c+k)%4];fs.writeFileSync(b+'.env',JSON.stringify(env));fs.writeFileSync(b+'.crit',JSON.stringify(crit));
  const o=await run('router.mjs',[b+'.json','tmax='+(last?60:110),'v=0','env='+b+'.env','crit='+b+'.crit','seed='+(c*100+k),...(last?['warm='+last]:[]),...v.split(' '),...RT]);fs.writeFileSync(b+'.log',o);const un=+(/unresolved (\d+)/.exec(o)?.[1]??99),sec=/ (\d+s) +iter/.exec(o)?.[1],lone=+(/without ground via (\d+)/.exec(o)?.[1]??99);
  if(un){fails++;if(fails>2){last=null;fails=0}console.log(`chain ${c} round ${k}: ${un} unresolved ${sec}`,/unresolved \d+ (.*)/.exec(o)?.[1]?.slice(0,120)??o.slice(-300));for(const n in env)env[n]=Math.round(env[n]*9)/10;continue}
  const q=await run('finish.mjs',[b+'.json',b+'.txt','need='+b+'.need','cap0=232','cap1=226','capck=292',...FIN]);fs.appendFileSync(b+'.log',q);let N;try{N=JSON.parse(fs.readFileSync(b+'.need'))}catch{console.log(q.slice(0,400));return}
  last=b+'.json';fails=0;const sh=N.short.reduce((s,x)=>s+x[1],0),lo=Object.values(N.long).reduce((a,b)=>a+b,0),cost=sh*3+lo*.4+lone*.5;if(cost<best.cost)Object.assign(best,{cost,b});
  console.log(`chain ${c} round ${k}: closed ${sec}, short ${N.short.map(x=>x[0]+':'+x[1]).join(' ')||'none'}, long ${Object.entries(N.long).map(([n,v])=>n+':'+v.toFixed(0)).join(' ')||'none'}, targets ${N.tgt.DQS0.toFixed(0)}/${N.tgt.DQS1.toFixed(0)}/${N.tgt.CK.toFixed(0)}, lone vias ${lone}, cost ${cost.toFixed(1)}`);
  const S=new Set(N.short.map(x=>x[0])); for(const n in N.need){const pair=/DQS|CK$/.test(n),l=n=='CK'||main[n]===0?1:2,ps=pair?(l==1?7:5.76):(l==1?6.99:6.01),mm=N.need[n]/ps,s=pair?(l==1?.875:.825):(l==1?.8:.64),legs=Math.floor(8.2/s);
    let a=N.need[n]<2?0:Math.max(.4,Math.ceil((1.12*mm/legs+.05)*10)/10);const old=env[n]??0;if(S.has(n)&&a<=old)a=Math.min(3,Math.ceil(old*13)/10);if(a>old||old>1.7*a)env[n]=a;if(!env[n])delete env[n]}
  for(const n in N.long)crit[n]=Math.min(4,(crit[n]??1)*1.4);
  if(!sh&&!lo&&lone<2)break}
 return best}
const r=await Promise.all([...Array(CH).keys()].map(i=>chain(i+OFF)));r.sort((a,b)=>a.cost-b.cost);console.log('best',JSON.stringify(r));
