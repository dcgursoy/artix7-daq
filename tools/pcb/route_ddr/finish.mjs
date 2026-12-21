// Turns a conflict free result of router.mjs into real copper: coupled pair halves, meanders for the delay targets, real widths,
// ground vias beside the signal vias. Writes the plan (text) and a list of nets whose envelope was too small.
// usage: node finish.mjs route.json plan.txt [key=value ...]
import fs from 'fs'; import path from 'path'; import {fileURLToPath} from 'url';
const HERE=path.dirname(fileURLToPath(import.meta.url)), A=Object.fromEntries(process.argv.slice(4).map(s=>{const i=s.indexOf('=');return[s.slice(0,i),s.slice(i+1)]}));
const Q=JSON.parse(fs.readFileSync(process.argv[2])), G=JSON.parse(fs.readFileSync(A.geo??path.join(HERE,'geo.json')));
const cx=Q.cx, dy=Q.dy, LN=['L1','L3','L6'], W1=[.16,.20,.16], PWID=[.125,.135,.125], VPAD=.45, VHOLE=.2, CLR=.1;
const PS1=[6.01,6.99,6.01], PSN=[5.94,6.99,5.94], PSP=[5.76,7.0,5.76], PV=(a,b)=>{const k=a*10+b;return k==1||k==10?1.9:k==2||k==20?10.4:8.5};   // ps per mm wide, narrow, pair, and per via
const TF=+(Q.args.tf??.6), FX0=cx+5.4+TF, FX1=-9.7-TF;
const narrow=(x,y)=>(Math.abs(x)<=9.501&&Math.abs(y)<=9.501)||(Math.abs(x-cx)<=5.101&&Math.abs(y-dy)<=7.901), fat=(x,y)=>!narrow(x,y)&&x>=FX0-1e-6&&x<=FX1+1e-6;
const nets=Object.fromEntries(Q.nets.map(n=>[n.name,n])), env=Q.env??{}, at=(ref,net)=>G.pads.find(p=>p.ref==ref&&p.net==net);
// the three VREF capacitors under U301 stand where the router put them
G.pads=G.pads.filter(p=>!/^C34[234]$/.test(p.ref));for(const n of Q.nets.filter(n=>n.kind=='cap')){const [dx,dy0]=n.capd,[vx,vy]=n.capv,X=+(vx+dx).toFixed(3),Y=+(vy+dy0).toFixed(3),rot=dx==-1?0:dy0==-1?90:dx==1?180:270;G.place[n.name]=['C0402',X,Y,rot,'bottom'];if(!G.moved.includes(n.name))G.moved.push(n.name);
  for(const [num,net,k] of[['2','VREF_DDR',-1],['1','GND',1]])G.pads.push({ref:n.name,num,x:X+k*.425*dx,y:Y+k*.425*dy0,w:dx?.45:.55,h:dx?.55:.45,round:false,net,layer:'L6'})}
const TIES=JSON.parse(fs.readFileSync(path.join(HERE,'placement.json'))).ties??[], tied=[];
const tracks=[], vias=[], r3=v=>Math.round(v*1e4)/1e4, dst=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
const plen=p=>{let s=0;for(let i=1;i<p.length;i++)s+=dst(p[i-1],p[i]);return s};
// cells -> straight pieces {a,b,w: 0 narrow, 1 wide, 2 envelope zone}
function pieces(pts){const o=[];const z=p=>narrow(...p)?0:fat(...p)?2:1;for(let i=1;i<pts.length;i++){const a=pts[i-1],b=pts[i],w=Math.min(z(a),z(b)),d=[r3(b[0]-a[0]),r3(b[1]-a[1])],l=o.at(-1);
  if(l&&l.w==w&&l.d[0]==d[0]&&l.d[1]==d[1])l.b=b;else o.push({a,b,d,w})}return o}
// folded line between two points of a straight piece: n runs of length s, amplitude a to both sides, corners cut by c
function fold(p0,u,v,x0,n,s,a,c){const P=(x,y)=>[p0[0]+u[0]*x+v[0]*y,p0[1]+u[1]*x+v[1]*y],raw=[[x0,0]];let y=a;for(let k=0;k<n;k++){raw.push([x0+k*s,y],[x0+(k+1)*s,y]);y=-y}raw.push([x0+n*s,0]);
  const o=[];for(let i=0;i<raw.length;i++){const q=raw[i];if(i==0||i==raw.length-1){const e=raw[i==0?1:i-1];const t=Math.min(c,a*.5);o.push(i==0?[q[0]-t,0]:[q[0],Math.sign(e[1])*t]);if(i==0)o.push([q[0],Math.sign(e[1])*t]);else o.push([q[0]+t,0]);continue}
    const p=raw[i-1],e=raw[i+1],lp=Math.hypot(p[0]-q[0],p[1]-q[1]),le=Math.hypot(e[0]-q[0],e[1]-q[1]),t=Math.min(c,a*.5,s*.45);o.push([q[0]+(p[0]-q[0])/lp*t,q[1]+(p[1]-q[1])/lp*t],[q[0]+(e[0]-q[0])/le*t,q[1]+(e[1]-q[1])/le*t])}
  return o.map(q=>P(...q))}
const short=[];
// adds `extra` mm to a chain of pieces inside the envelope zone, returns the new pieces or null
function meander(name,ps,extra,amp,s,c){if(extra<.02)return{ps,got:0};const cand=ps.map((p,i)=>({p,i,L:dst(p.a,p.b)})).filter(q=>q.p.w==2).map(q=>{const prev=ps[q.i-1],next=ps[q.i+1],mg=(o)=>o&&(o.d[0]!=q.p.d[0]||o.d[1]!=q.p.d[1])?amp*.25+s*.5:.15+c*.5;const m0=mg(prev),m1=mg(next);return{...q,m0,run:q.L-m0-m1}}).filter(q=>q.run>=s*.999).sort((a,b)=>b.run-a.run);
  const use=new Map();let best=null;const build=(ns,a)=>{const o=[];ps.forEach((p,i)=>{const n=ns.get(i);if(!n){o.push(p);return}const q=cand.find(e=>e.i==i),L=q.L,u=[(p.b[0]-p.a[0])/L,(p.b[1]-p.a[1])/L],v=[-u[1],u[0]],x0=q.m0+(q.run-n*s)/2,f=[p.a,...fold(p.a,u,v,x0,n,s,a,c),p.b];for(let k=1;k<f.length;k++)if(dst(f[k-1],f[k])>1e-6)o.push({a:f[k-1],b:f[k],d:p.d,w:3})});return o};
  const L0=ps.reduce((t,p)=>t+dst(p.a,p.b),0), tot=o=>o.reduce((t,p)=>t+dst(p.a,p.b),0)-L0;
  let nmax=cand.map(q=>Math.floor(q.run/s+1e-6)); const N=nmax.reduce((a,b)=>a+b,0); const amin=.2;
  for(let n=N;n>=1;n--){let left=n;const ns=new Map();cand.forEach((q,k)=>{const t=Math.min(left,nmax[k]);if(t)ns.set(q.i,t);left-=t});if(tot(build(ns,amp/2))<extra-.001){if(n==N)return{ps:build(ns,amp/2),got:tot(build(ns,amp/2)),short:extra-tot(build(ns,amp/2))};break}
    let lo=.02,hi=amp/2;for(let k=0;k<40;k++){const m=(lo+hi)/2;if(tot(build(ns,m))<extra)lo=m;else hi=m}best={ps:build(ns,hi),got:tot(build(ns,hi)),a:hi,n};if(hi>=amin)break}
  return best??{ps,got:0,short:extra}}
// ---- singles
const chain=(n,from,to)=>n.tr.slice(from,to).map(t=>({l:t.l,ps:pieces(t.pts)})), D={}, viaNet=(p,net,k,b)=>vias.push({net,x:r3(p[0]),y:r3(p[1]),kind:k,d:b?.6:VPAD,h:b?.3:VHOLE});
const cdelay=ch=>ch.reduce((s,c)=>s+c.ps.reduce((t,p)=>t+dst(p.a,p.b)*(p.w?PS1:PSN)[c.l],0),0)+ch.slice(1).reduce((s,c,i)=>s+PV(ch[i].l,c.l),0);
const C={}; for(const n of Q.nets){if(n.kind=='byte'||n.kind=='line'){const k=n.kind=='line'?n.n1:n.tr.length;C[n.name]={in:chain(n,0,k),out:chain(n,k)};D[n.name]=(G.pkg['DDR_'+n.name]??0)+cdelay(C[n.name].in)}}
// ---- pairs
const PR={};
for(const n of Q.nets.filter(n=>n.kind=='pair')){const [a,b,e]=n.pick,leg=(t,h,s,H=.11)=>{const y=t['y'+h],q=t.ax+(y>t.ax?H:-H);return[[t.xv,y],[t.xv+s*Math.abs(y-q),q]]};
  const ax=[[a.gx,a.ax],...n.axis.map(q=>[q[1],q[2]]),[b.gx,b.ax]]; const o={n,l:n.main,ax:pieces(ax),a,b,e,leg};
  if(n.axis2){o.l2=n.axis2[0][0];const gx=r3(b.xv-(b.gx-b.xv));o.g2=gx;o.ax2=pieces([[gx,b.ax],...n.axis2.map(q=>[q[1],q[2]]),[e.gx,e.ax]])}
  o.end=h=>{const f=at('U301',`DDR_${n.name}_${h}`),d=at('U401',`DDR_${n.name}_${h}`),L=t=>{const p=leg(t,h,-1);return dst(...p)+Math.max(0,Math.abs(t.gx-t.xv)-Math.abs(p[1][0]-p[0][0]))};return G.pkg[`DDR_${n.name}_${h}`]+(dst([f.x,f.y],[a.xv,a['y'+h]])+dst([d.x,d.y],[b.xv,b['y'+h]]))*PSN[0]+(L(a)+L(b))*PSP[n.main]+2*PV(0,n.main)};
  o.base=o.ax.reduce((s,p)=>s+dst(p.a,p.b),0); PR[n.name]=o; for(const h of['P','N'])D[n.name+'_'+h]=o.end(h)+o.base*PSP[o.l]}
// ---- targets: DQ to the middle of their DQS, CK a fixed time after the later DQS, address inside its window
const mid=n=>(D[n+'_P']+D[n+'_N'])/2, byte0=['DQ0','DQ1','DQ2','DQ3','DQ4','DQ5','DQ6','DQ7','DM0'],byte1=['DQ8','DQ9','DQ10','DQ11','DQ12','DQ13','DQ14','DQ15','DM1'];
const over=+(A.over??4), tgt={}, need={};
for(const [b,q] of[[byte0,'DQS0'],[byte1,'DQS1']]){const m=Math.max(...b.map(n=>D[n]));tgt[q]=Math.max(mid(q),Q.targets?Q.targets['T'+q.at(-1)]:Math.min(m-over,+(A['cap'+q.at(-1)]??999)));for(const n of b)tgt[n]=Math.max(D[n],tgt[q]-(+(A.under??2.5)))}
const dq=Math.max(tgt.DQS0+Math.abs(D.DQS0_P-D.DQS0_N)/2,tgt.DQS1+Math.abs(D.DQS1_P-D.DQS1_N)/2), addr=Q.nets.filter(n=>n.grp=='addr').map(n=>n.name);
tgt.CK=Q.targets?Math.max(dq+53,Q.targets.TCK,mid('CK')):Math.max(dq+(+(A.ckmin??56)),mid('CK'),Math.min(+(A.capck??999),Math.max(...addr.map(n=>D[n]))-(+(A.late??42)))); for(const n of addr)tgt[n]=Math.max(D[n],tgt.CK-(+(A.early??92)));
const SP=+(A.sp??.6), report=[], long={};for(const n of byte0)if(D[n]>tgt.DQS0+over+1)long[n]=D[n]-tgt.DQS0-over;for(const n of byte1)if(D[n]>tgt.DQS1+over+1)long[n]=D[n]-tgt.DQS1-over;for(const n of addr)if(D[n]>tgt.CK+44)long[n]=D[n]-tgt.CK-44;for(const [q,b] of[['DQS0','cap0'],['DQS1','cap1'],['CK','capck']])if(A[b]&&mid(q)>+A[b]+3)long[q]=mid(q)-A[b];const D0={...D};
for(const n of[...byte0,...byte1,...addr]){const ex=tgt[n]-D[n];need[n]=ex;if(ex<+(A.skip??1))continue;const ch=C[n].in;let k=-1,best=0;ch.forEach((c,i)=>{const L=c.ps.filter(p=>p.w==2).reduce((s,p)=>s+dst(p.a,p.b),0);if(L>best){best=L;k=i}});
  const l=k<0?0:ch[k].l,mm=ex/PS1[l],w=W1[l],s=w+Math.max(3*w,0)*(SP/.6);const m=k<0?{short:mm,got:0}:meander(n,ch[k].ps,mm,env[n]??0,s,.12);if(m.ps&&k>=0)ch[k].ps=m.ps;D[n]+=m.got*PS1[l];if(m.short)short.push([n,+m.short.toFixed(2),l]);report.push(`${n}+${mm.toFixed(1)}${m.a?` a${m.a.toFixed(2)}n${m.n}`:''}${m.short?' SHORT '+m.short.toFixed(1):''}`)}
for(const [b,q] of[[byte0,'DQS0'],[byte1,'DQS1']]){const hi=Math.max(...b.map(n=>D[n]))-tgt[q],lo=tgt[q]-Math.min(...b.map(n=>D[n])),up=Math.min(Math.max(0,hi-+(A.centre??5)),Math.max(0,(hi-lo)/2),+(A.upmax??4.5));if(up>.2){console.log(q,'moved',up.toFixed(1),'ps to the middle of its byte');tgt[q]+=up}}
tgt.CK=Math.max(tgt.CK,Math.max(tgt.DQS0+Math.abs(D.DQS0_P-D.DQS0_N)/2,tgt.DQS1+Math.abs(D.DQS1_P-D.DQS1_N)/2)+53);
for(const q of['DQS0','DQS1','CK']){const o=PR[q],ex=tgt[q]-mid(q);need[q]=ex;if(ex<.05)continue;const mm=ex/PSP[o.l],w=PWID[o.l]*2+.2,m=meander(q,o.ax,mm,env[q]??0,w+3*PWID[o.l]*(SP/.6),.25);o.ax=m.ps;D[q+'_P']+=m.got*PSP[o.l];D[q+'_N']+=m.got*PSP[o.l];if(m.short)short.push([q,+m.short.toFixed(2),o.l]);report.push(`${q}+${mm.toFixed(1)}${m.a?` a${m.a.toFixed(2)}n${m.n}`:''}${m.short?' SHORT '+m.short.toFixed(1):''}`)}
// ---- copper
const T=(net,l,a,b,w,g,fixed)=>{if(dst(a,b)>1e-6)tracks.push({net,l,a:[r3(a[0]),r3(a[1])],b:[r3(b[0]),r3(b[1])],w,g,fixed})};
for(const [n,c] of Object.entries(C)){const net='DDR_'+n;for(const ch of[c.in,c.out]){for(const t of ch)for(const p of t.ps)T(net,t.l,p.a,p.b,p.w?W1[t.l]:.1,nets[n].grp,!!p.w);}
  const q=nets[n];for(const v of q.vias)viaNet(v,net,'signal')}
function offset(ps,side,l){ // one half of a pair from the centre line pieces; the distance grows from 0.11 to its wide value outside the breakout
  const d=p=>side*(p.w?(PWID[l]+.2)/2:.11), pts=[], dir=p=>{const L=dst(p.a,p.b);return[(p.b[0]-p.a[0])/L,(p.b[1]-p.a[1])/L]};const q=ps.filter(p=>dst(p.a,p.b)>1e-6),o=[];
  for(let i=0;i<q.length;i++){const p=q[i],u=dir(p),n=[-u[1],u[0]],e=d(p),pr=q[i-1];
    if(!i)o.push([p.a[0]+n[0]*e,p.a[1]+n[1]*e,p.w]);else{const v=dir(pr),m=[-v[1],v[0]],f=d(pr),cr=v[0]*u[1]-v[1]*u[0];
      if(Math.abs(cr)<1e-6){if(Math.abs(f-e)<1e-6)o.push([p.a[0]+m[0]*f,p.a[1]+m[1]*f,pr.w]);else if(!pr.w)o.push([p.a[0]+m[0]*f-u[0]*.12,p.a[1]+m[1]*f-u[1]*.12,0],[p.a[0]+n[0]*e,p.a[1]+n[1]*e,0]);else o.push([p.a[0]+m[0]*f,p.a[1]+m[1]*f,pr.w],[p.a[0]+n[0]*e+u[0]*.12,p.a[1]+n[1]*e+u[1]*.12,0])}
      else{const A0=[p.a[0]+m[0]*f,p.a[1]+m[1]*f],B0=[p.a[0]+n[0]*e,p.a[1]+n[1]*e],t=((B0[0]-A0[0])*u[1]-(B0[1]-A0[1])*u[0])/cr;if(t>0){o.push([A0[0],A0[1],pr.w],[B0[0],B0[1],pr.w&&p.w?1:0])}else o.push([A0[0]+v[0]*t,A0[1]+v[1]*t,pr.w])}}
    if(i==q.length-1)o.push([p.b[0]+n[0]*e,p.b[1]+n[1]*e,p.w])}
  return o}
for(const [q,o] of Object.entries(PR)){const go=(ax,l,g)=>{for(const h of['P','N']){const y=(o.a.yP<o.a.yN)==(h=='P')?1:-1; /* running west, the lower half is on the left */ const net=`DDR_${q}_${h}`,pt=offset(ax,y,l);for(let i=1;i<pt.length;i++)T(net,l,pt[i-1],pt[i],pt[i][2]?PWID[l]:.1,g,true);o['pt'+h+g]=pt}};
  go(o.ax,o.l,q); if(o.ax2)go(o.ax2,o.l2,q+'t');
  for(const h of['P','N']){const net=`DDR_${q}_${h}`,f=at('U301',net),d=at('U401',net),L=(t,l,s,end,w=.1)=>{const p=o.leg(t,h,s,w>.1?(w+.2)/2:.11);T(net,l,p[0],p[1],w,q,true);T(net,l,p[1],end,w,q,true)};
    T(net,0,[f.x,f.y],[o.a.xv,o.a['y'+h]],.1,q);T(net,0,[d.x,d.y],[o.b.xv,o.b['y'+h]],.1,q);viaNet([o.a.xv,o.a['y'+h]],net,'signal');viaNet([o.b.xv,o.b['y'+h]],net,'signal');
    L(o.a,o.l,-1,o['pt'+h+q][0]);L(o.b,o.l,1,o['pt'+h+q].at(-1));
    if(o.ax2){L(o.b,o.l2,-1,o['pt'+h+q+'t'][0]);L(o.e,o.l2,1,o['pt'+h+q+'t'].at(-1),PWID[o.l2]);const r=G.pads.find(p=>/^R4/.test(p.ref)&&p.net==net);viaNet([o.e.xv,o.e['y'+h]],net,'signal');T(net,0,[o.e.xv,o.e['y'+h]],[r.x,r.y],PWID[0],q,true)}}}
{const t=G.pads.filter(p=>p.net=='DDR_CK_TT').sort((a,b)=>a.y-b.y);for(let i=1;i<t.length;i++){T('DDR_CK_TT',0,[t[i-1].x,t[i-1].y],[t[i].x,t[i-1].y],.2,'aux',true);T('DDR_CK_TT',0,[t[i].x,t[i-1].y],[t[i].x,t[i].y],.2,'aux',true)}}
const padNet=id=>{const[a,b]=id.split('.');return G.pads.find(p=>p.ref==a&&p.num==b)};
for(const n of Q.nets){if(n.kind=='gv'){n.vias.forEach((v,i)=>viaNet(v,'GND','stitch',n.big[i]))}
  if(n.kind=='plane'){const p=padNet(n.pad);for(const t of n.tr)for(const s of pieces(t.pts))T(p.net,t.l,s.a,s.b,p.net[0]=='+'?.2:.15,'plane');T(p.net,0,[p.x,p.y],n.tr[0].pts[0],p.net[0]=='+'?.2:.15,'plane');viaNet(n.vias[0],p.net,'ball',n.big[0])}
  if(n.kind=='cap'){const a=padNet(n.own[0].slice(1)),b=padNet(n.own[1].slice(1)),[dx,dy0]=n.capd,[vx,vy]=n.capv,Cx=vx+dx,Cy=vy+dy0,tie=TIES.find(t=>t.pad==n.own[1].slice(1)),drop=v=>tie&&Math.hypot(v[0]-tie.drop[0],v[1]-tie.drop[1])<.01;
    for(const t of n.tr){const own=t.pts[0][0]==a.x&&t.pts[0][1]==a.y;if(!own&&tie&&drop(t.pts.at(-1)))continue;T(own?a.net:b.net,0,t.pts[0],t.pts.at(-1),.15,'plane')}
    viaNet(n.vias[0],a.net,'ball');for(const v of n.vias.slice(1))if(!drop(v))viaNet(v,'GND','ball');if(tie){T(b.net,0,[b.x,b.y],tie.to,tie.width,'plane',true);tied.push(tie)}T(a.net,2,[vx,vy],[Cx-.425*dx,Cy-.425*dy0],.2,'plane',true);T('GND',2,[vx+2*dx,vy+2*dy0],[Cx+.425*dx,Cy+.425*dy0],.2,'plane',true)}
  if(n.kind=='aux'){const net=n.name=='ZQ'?'DDR_ZQ':'VREF_DDR';for(const t of n.tr)for(const s of pieces(t.pts))T(net,t.l,s.a,s.b,.1,'aux',t.l>0);for(const v of n.vias)viaNet(v,net,'ball')}}
// same net tracks: grid ends to true pad centres are inside the pads already. Drop doubles
{const s=new Set();for(let i=tracks.length-1;i>=0;i--){const t=tracks[i],k=[t.net,t.l,...(t.a[0]<t.b[0]||(t.a[0]==t.b[0]&&t.a[1]<t.b[1])?[...t.a,...t.b]:[...t.b,...t.a])].join();if(s.has(k))tracks.splice(i,1);else s.add(k)}
 const v=new Set();for(let i=vias.length-1;i>=0;i--){const k=vias[i].net+vias[i].x+','+vias[i].y;if(v.has(k))vias.splice(i,1);else v.add(k)}}
// ---- widths inside the breakout: as wide as pads, vias and neighbours allow, up to the real width
const cross=(o,a,b)=>(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0]);
const pseg=(p,a,b)=>{const dx=b[0]-a[0],dy=b[1]-a[1],L=dx*dx+dy*dy,t=L?Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/L)):0;return Math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)};
const sseg=(a,b,c,d)=>{const p=cross(a,b,c),q=cross(a,b,d),r=cross(c,d,a),s=cross(c,d,b);if(p*q<0&&r*s<0)return 0;return Math.min(pseg(a,c,d),pseg(b,c,d),pseg(c,a,b),pseg(d,a,b))};
const srect=(a,b,p)=>{const x0=p.x-p.w/2,x1=p.x+p.w/2,y0=p.y-p.h/2,y1=p.y+p.h/2,ins=q=>q[0]>=x0&&q[0]<=x1&&q[1]>=y0&&q[1]<=y1;if(ins(a)||ins(b))return 0;const c=[[x0,y0],[x1,y0],[x1,y1],[x0,y1]];let m=9;for(let i=0;i<4;i++)m=Math.min(m,sseg(a,b,c[i],c[(i+1)%4]));return m};
const fx=Q.fixed.map(f=>({net:f.net,x:f.x,y:f.y,kind:'assumed',ball:f.ball,d:f.d})), foreign=G.foreign.tracks.map(([n,l,x1,y1,x2,y2,w])=>({net:n,l:LN.indexOf(l),a:[x1,y1],b:[x2,y2],w})), room=(t,a,b,want)=>{let m=want/2;const pw=n=>n[0]=='+'&&!(narrow(...a)&&narrow(...b))?.2:0;for(const o of[...tracks,...foreign]){if(o.net==t.net||o.l!=t.l)continue;if(Math.min(o.a[0],o.b[0])>Math.max(a[0],b[0])+.6||Math.max(o.a[0],o.b[0])<Math.min(a[0],b[0])-.6||Math.min(o.a[1],o.b[1])>Math.max(a[1],b[1])+.6||Math.max(o.a[1],o.b[1])<Math.min(a[1],b[1])-.6)continue;m=Math.min(m,sseg(a,b,o.a,o.b)-o.w/2-Math.max(+(A.wg??.13),pw(o.net),pw(t.net)))}
  for(const v of[...vias,...fx])if(v.net!=t.net)m=Math.min(m,pseg([v.x,v.y],a,b)-(v.d??VPAD)/2-Math.max(CLR,pw(v.net),pw(t.net))-.0005);
  for(const p of G.pads)if(p.net!=t.net&&(p.layer=='L6'?2:0)==t.l&&Math.abs(p.x-(a[0]+b[0])/2)<4+p.w&&Math.abs(p.y-(a[1]+b[1])/2)<4+p.h)m=Math.min(m,(p.round?pseg([p.x,p.y],a,b)-p.w/2:srect(a,b,p))-CLR-.0005);return m*2};
{const add=[];for(let i=0;i<tracks.length;i++){const t=tracks[i];if(t.fixed)continue;const want=t.g=='plane'?.25:t.g=='aux'?.2:t.l==1?.2:.16,L=dst(t.a,t.b),n=Math.max(1,Math.round(L/.4)),P=k=>[r3(t.a[0]+(t.b[0]-t.a[0])*k/n),r3(t.a[1]+(t.b[1]-t.a[1])*k/n)];
   let ws=[];for(let k=0;k<n;k++)ws.push(Math.max(t.w,Math.floor(room(t,P(k),P(k+1),want)*100+1e-6)/100));for(let k=1;k<n-1;k++)if(ws[k]>ws[k-1]&&ws[k]>ws[k+1])ws[k]=Math.max(ws[k-1],ws[k+1]);
   const parts=[];for(let k=0;k<n;k++){const l=parts.at(-1);if(l&&l.w==ws[k])l.b=P(k+1);else parts.push({...t,a:P(k),b:P(k+1),w:ws[k]})}tracks.splice(i,1,...parts);i+=parts.length-1}}
// ---- a ground via within 1.27 mm of every signal via
const gnd=()=>[...vias,...fx].filter(v=>v.net=='GND');let far=0,placed=0;const noG=[];
const inRoom=(x,y)=>(Math.abs(x)<=9.47&&Math.abs(y)<=9.47)||(Math.abs(x-cx)<=5.14&&Math.abs(y-dy)<=7.94);
const okVia=(x,y)=>{const R=inRoom(x,y)?VPAD/2:.3,H=inRoom(x,y)?.1:.15;for(const o of[...tracks,...foreign])if(o.net!='GND'&&pseg([x,y],o.a,o.b)<o.w/2+R+CLR+.001)return false;for(const v of[...vias,...fx]){const d=Math.hypot(v.x-x,v.y-y);if(d<(v.net=='GND'?0:(v.d??VPAD)/2+R+CLR+.001)||d<(v.h??.2)/2+H+.26)return false}for(const p of G.pads){const d=p.round?Math.hypot(p.x-x,p.y-y)-p.w/2:Math.hypot(Math.max(0,Math.abs(x-p.x)-p.w/2),Math.max(0,Math.abs(y-p.y)-p.h/2));if(d<R+(p.net=='GND'?.04:CLR+.001))return false}return y<9&&y>-8.8};
for(const v of vias.filter(v=>v.kind=='signal')){if(gnd().some(g=>Math.hypot(g.x-v.x,g.y-v.y)<=1.27))continue;let b=null;for(let i=-24;i<=24;i++)for(let j=-24;j<=24;j++){const x=r3(v.x+i*.05),y=r3(v.y+j*.05),d=Math.hypot(i,j)*.05;if(d>1.25||d<.55)continue;if(!okVia(x,y))continue;const gain=vias.filter(q=>q.kind=='signal'&&Math.hypot(q.x-x,q.y-y)<=1.25&&!gnd().some(g=>Math.hypot(g.x-q.x,g.y-q.y)<=1.27)).length;if(!b||gain>b.g||(gain==b.g&&d<b.d))b={x,y,d,g:gain}}
  if(b){viaNet([b.x,b.y],'GND','stitch',!inRoom(b.x,b.y));placed++}else{far++;noG.push(`${v.net}(${v.x},${v.y})`)}}
// a tie needs its ground via
for(const t of tied)if(!vias.some(v=>v.net=='GND'&&Math.hypot(v.x-t.to[0],v.y-t.to[1])<.01))throw new Error('tie of '+t.pad+': no ground via at '+t.to);
// ---- output
const head=`# DDR3L routing plan of Artix7_DAQ, written by tools/pcb/route_ddr/finish.mjs
# All values in mm relative to the centre of U301, x to the right and y up as seen from the top. Board = value + (54, 46) with floorplan.csv.
# T,net,layer,x1,y1,x2,y2,width,group      straight track, layer L1, L3 or L6 as in docs/layout_plan.md section 2
# V,net,x,y,pad,hole,kind                 through via L1 to L6. kind signal = on a routed line, ball = dog bone of a supply ball or
#                                         capacitor pad, stitch = ground via beside a signal via
# P,ref,footprint,x,y,rotation,side       position used for a part. moved = differs from floorplan.csv or was not in it
# G,net,layer,priority,x1,y1,x2,y2,...    outline of a pour, poured by Altium with its clearance rules
# A,net,x,y                               via assumed for other balls of U301, not part of the plan, kept clear
# group = byte0, byte1, DQS0, DQS1, CK, CK_tail (memory to termination), addr, reset, aux (ZQ, VREF at the memory, CK_TT), vref (rest of VREF_DDR, vref.mjs), plane (dog bones)`;
const out=[head];for(const [r,p] of Object.entries(G.place))if(/^(U301|U401|U402|R4\d\d|C4\d\d|C34[234])$/.test(r))out.push(['P',r,...p,(G.moved.includes(r)?'moved':'floorplan')].join());
// VTT island on L1: between the two resistor columns, C417 at its head, the output capacitors and pin 3 of U402 at its foot
out.push('G,VTT_DDR,L1,2,'+[[-34.55,13.9],[-32.55,13.9],[-32.55,-10.6],[-33.3,-10.6],[-33.3,-11.7],[-33.9,-11.7],[-33.9,-10.6],[-35.5,-10.6],[-35.5,-6.2],[-34.55,-6.2]].flat().join());
const key=t=>[t.net,t.l].join();tracks.sort((a,b)=>key(a)<key(b)?-1:key(a)>key(b)?1:0);for(const t of tracks)out.push(['T',t.net,LN[t.l],...t.a,...t.b,t.w,t.g=='CKt'?'CK_tail':t.g].join());for(const v of vias)out.push(['V',v.net,v.x,v.y,v.d,v.h,v.kind].join());for(const f of fx)if(f.ball!='other')out.push(['A',f.net,f.x,f.y].join());
fs.writeFileSync(process.argv[3],out.join('\n')+'\n');
const f0=v=>v.toFixed(0);console.log('targets DQS0',f0(tgt.DQS0),'DQS1',f0(tgt.DQS1),'CK',f0(tgt.CK),'| meanders',report.join(', '));
console.log('tracks',tracks.length,'vias',vias.length,'ground vias added',placed,'signal vias without one',far,noG.join(' '));console.log(Object.keys(long).length?'TOO LONG, ps: '+Object.entries(long).map(([n,v])=>n+':'+v.toFixed(0)).join(' '):'none too long');console.log(short.length?'SHORT '+short.map(s=>s.join(':')).join(' '):'all targets met');
if(A.need)fs.writeFileSync(A.need,JSON.stringify({need,short,D,D0,tgt,long}));
