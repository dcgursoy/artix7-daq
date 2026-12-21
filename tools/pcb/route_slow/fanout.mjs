// Gives every ground and supply pad that has a plane or an L4 shape its vias.
//
//   node tools/pcb/route_slow/fanout.mjs [out=file.psv] [all=1] [key=value ...]
//
//   out     default tools/pcb/copper/fanout.psv.  add=file.psv,... more copper files.  skip=name,... leaves copper files out
//           (slow and fanout always are). Run it before slow.mjs
//   all=1   also the pads of parts whose block file is not there yet. Without it those pads are only counted
//   two=0   leaves the second vias of the capacitors out and notes them in the file, more=file.psv adds them later (both.mjs does that,
//           so that they take only what the slow nets leave)
//   move=R301@x,y;...   applies moves of slow parts (slow.mjs writes their move rows)
//   site=U301.N14@60,41;...   via place for a ball (the dog bone of a signal ball is only kept free for slow.mjs)
//   share=U301.N15,...   these ground balls take no via of their own and join a ground dog bone within 1 mm
//   gnd=x,y;x,y   ground vias at these places, placed first
//   keep=4  how hard a link keeps off the via places of open signal balls, boost=NET,... six times as hard for these nets
//   dump    board dump, default artix7\board.psv.  dir=folder reads the copper files from another folder
// Order: 1 dog bones of U301 and U401, one via 0.45/0.20 on a diagonal for each ball, chosen together so that they do not take each
// other's place and stay off the places that signal balls need. 2 the 13 capacitors under U301, joined on L6 to the ball vias or to new
// ones. 3 every other pad: a via 0.60/0.30 at most 1 mm away, two for a capacitor pad, a field of vias in a thermal pad. 4 what found no
// place, or lies outside the L4 shape of its rail, gets a link on L1 or L6 (L3 when nothing else fits) to the nearest via or shape of its net.
// A pad that a block file has joined to its plane already is left alone. Whether a via lands in its shape is tested with a 0.15 mm margin.
import path from 'path'; import fs from 'fs';
import {l4Pieces,inside,args,load,toRow,Maps,islands,costMaps,Maze,toShapes,write,mkTrack,mkVia,distPt,distSS,inPlane,hasPlane,VS,VP,COPPER,ROOT,G,N,NX,NY,cx,cy,cell,r5} from './lib.mjs';
const cap=p=>/^C\d/.test(p.ref), A=args(), T0=Date.now(), num=(k,d)=>+(A[k]??d), OUT=A.out??path.join(COPPER,'fanout.psv'), ALL=A.all=='1';
const B=load({dump:A.dump,dir:A.dir,move:A.move,skip:A.more?[...(A.skip??'').split(',')]:['slow','fanout',...(A.skip??'').split(',')].filter(Boolean),files:A.files?.split(',')});
if(A.add){const X=load({dump:A.dump,files:A.add.split(',')});for(const s of X.shapes)if(s.src){s.id=B.shapes.length;B.shapes.push(s)}B.polys.push(...X.polys);B.files.push(...X.files)}
// which block looks after a part, copper/README.md
const owner=r=>/^(U203|U107|D102|FB10[23]|C155|C158|R161|C161|C21[789]|R21[567]|[A-Z]+7\d\d)$/.test(r)?'ethernet':/^(U10[568]|C15[123467]|TP10[789]|J50\d|[A-Z]+5\d\d)$/.test(r)?'analog':/^[A-Z]+4\d\d$/.test(r)&&r!='U401'?'ddr':
  /^[A-Z]+6\d\d$/.test(r)?'lvds':/^[A-Z]+2\d\d$|^J101$|^R10[12]$/.test(r)?'usb':/^[A-Z]+1\d\d$/.test(r)?'power':'fanout';
const THERMAL={'U101.17':5,'U102.17':5,'U103.17':5,'U104.17':5,'U402.11':4,'U501.65':45,'U502.17':4,'U503.17':4,'D101.7':2,'U701.41':9};   // checks/vias.py, as 0.2 mm holes
let M=new Maps(B);const K=costMaps(B), R=new Maze(M,K,{via:2,gapc:8,pour:8}); R.gnd=B.netId.GND; const IN=.149;
let LAT=false;const kept=[],nets=[...B.nets].filter(n=>hasPlane(B,n)), res=[], add=s=>{s.src='fanout';M.add(s);res.push(s);return s}, note=[],open=[],wait={},long=[];
let good=new Set;const  joined=new Set; for(const n of nets)for(const I of islands(B,M,n))if(I.plane)for(const s of I.shapes){if(s.kind=='via')good.add(s);if(s.kind=='pad')joined.add(s)}
const hi=n=>B.is(n,'PWR_HIGH'), roomed=p=>p.ref=='U301'||p.ref=='U401'||B.rooms.some(r=>p.x>=r[0]&&p.y>=r[1]&&p.x<=r[2]&&p.y<=r[3]);
const todo=B.pads.filter(p=>p.smd&&hasPlane(B,p.net)&&!joined.has(p)&&(ALL||B.files.includes(owner(p.ref))||owner(p.ref)=='fanout'||(++(wait[owner(p.ref)]??={n:0}).n,false)));
// signal pads that still need a way out cost a via that stands in front of them
const openSig=new Set;for(const n of B.nets)if(n&&!hasPlane(B,n)&&!B.is(n,'NC')&&!/^Net/.test(n)&&islands(B,M,n).length>1)openSig.add(n);
const prox=new Uint8Array(N);for(const p of B.pads)if(p.smd&&openSig.has(p.net)&&p.l==0&&p.ref!='U301'&&p.ref!='U401'){const m=.8,b=p.b;for(let j=Math.max(0,Math.ceil((b[1]-m)/G));j<=(b[3]+m)/G;j++)for(let i=Math.max(0,Math.ceil((b[0]-m)/G));i<=(b[2]+m)/G;i++){const d=distPt(p,i*G,j*G),c=j*NX+i;if(d<m)prox[c]=Math.max(prox[c],Math.round((m-d)*10))}}

// via places that other blocks count on: the A rows of route_ddr/plan.txt (relative to U301) and the ball dog bones of
// route_lvds/lvds_ground_vias.txt. A ball with such a place gets it when it is free; nobody else takes it
const wish=new Map,stitchWish=[];if(A.wish!='0'){const c=B.comps.U301,rd=f=>{try{return fs.readFileSync(path.join(ROOT,f),'utf8').split(/\r?\n/)}catch{return[]}};
  for(const l of rd('tools/pcb/route_ddr/plan.txt')){const f=l.split(',');if(f[0]!='A')continue;const x=r5(c.x+ +f[2]),y=r5(c.y+ +f[3]);
    const b=B.pads.filter(p=>p.ref=='U301'&&p.net==f[1]&&Math.abs(Math.abs(p.x-x)-.5)<.01&&Math.abs(Math.abs(p.y-y)-.5)<.01).sort((p,q)=>((q.x-x)*(q.x-c.x)>0)-((p.x-x)*(p.x-c.x)>0));if(b.length)wish.set(b[0].pn,[x,y,'ddr'])}
  let T=null;for(const l of rd('tools/pcb/route_lvds/lvds_ground_vias.txt')){const f=l.trim().split(/\s+/);if(f[0]=='T'){T=f;continue}
    if(f[0]=='V'){const x=+f[2],y=+f[3],b=T&&Math.abs(+T[5]-x)<1e-3&&Math.abs(+T[6]-y)<1e-3&&B.pads.find(p=>p.ref=='U301'&&p.net==f[1]&&Math.abs(p.x-T[3])<.01&&Math.abs(p.y-T[4])<.01);
      if(b&&!wish.has(b.pn))wish.set(b.pn,[r5(x),r5(y),'lvds']);else if(!b&&f[1]=='GND')stitchWish.push([x,y]);T=null}}}
for(const s of (A.site??'').split(';').filter(Boolean)){const [pn,p]=s.split('@'),[x,y]=p.split(',').map(Number);wish.set(pn,[r5(x),r5(y),'cmd'])}
const SHARE=new Set((A.share??'').split(',').filter(Boolean));
// ---------------------------------------------------------------- the second vias of the capacitors, after slow.mjs has routed
if(A.more){const old=fs.readFileSync(A.more,'utf8').split('\n'),W=old.filter(l=>l.startsWith('# second ')).map(l=>l.split(' ').slice(2));let n=0;const no=[];
  for(const [pn,x,y,vx,vy] of W){const p=B.pads.find(p=>p.pn==pn&&Math.abs(p.x-x)<.01&&Math.abs(p.y-y)<.01);let q=p&&(roomed(p)?near(p,VS,1,{x:+vx,y:+vy})??near(p,VP,1,{x:+vx,y:+vy}):near(p,VP,1,{x:+vx,y:+vy}));if(q){add(q.v);add(q.t);n++}else no.push(pn)}
  // a ground via within 1.27 mm of every signal via (UG586 page 642, checks/vias.py): first the places route_lvds asks for, then the best
  // free place for each via still without one
  const gnd=B.shapes.filter(s=>s.net=='GND'&&(s.kind=='via'||s.plated)),sig=B.shapes.filter(s=>s.kind=='via'&&s.net&&!hasPlane(B,s.net)&&!B.supply(s.net)&&!B.is(s.net,'NC'));
  const far=v=>!gnd.some(g=>Math.hypot(g.x-v.x,g.y-v.y)<=1.265),need=()=>sig.filter(far);let st=0;const put=g=>{if(M.clash(g))return false;add(g);gnd.push(g);st++;return true};
  for(const [x,y] of stitchWish)if(need().some(v=>Math.hypot(v.x-x,v.y-y)<=1.265))put(mkVia('GND',r5(x),r5(y),M.room[cell(x,y)]==1?VS:VP));
  const ring=[];for(let j=-25;j<=25;j++)for(let i=-25;i<=25;i++){const d=Math.hypot(i,j)*G;if(d<=1.25&&d>=.5)ring.push([i,j])}
  const KO=B.polys.filter(p=>/^PWR_1V[08]_L6$/.test(p.name)),ko=(x,y)=>!(x>46.2&&x<61.8&&y>38.2&&y<53.8)&&KO.some(p=>inside(p.v,x,y)||distPt({v:[...p.v,p.v[0],p.v[1]],r:0},x,y)<.6);
  for(const v of need()){if(!far(v))continue;const N2=need();let b=null;const c=cell(v.x,v.y);for(const [i,j] of ring){const e=c+j*NX+i,x=r5(cx(c)+i*G),y=r5(cy(c)+j*G);if(e<0||e>=N||ko(x,y))continue;
      let k=-K.vc[e]*.1;for(let l=0;l<3;l++)if(K.pn[l][e]&&K.pn[l][e]!=B.netId.GND)k-=.8;for(const o of N2)if(Math.hypot(o.x-x,o.y-y)<=1.25)k+=1;if(b&&k<=b.k)continue;const g=mkVia('GND',x,y,M.room[e]==1?VS:VP);if(!M.clash(g))b={k,g}}
    if(b)put(b.g)}
  const rc=relinkCut();if(rc)console.log(`${rc} pads linked again to the main piece of their L4 shape: `+long.join(", "));if(open.length)console.log("STILL OPEN "+open.join(", "));
  const left=need();console.log(`ground vias beside signal vias: ${st} added, ${left.length} signal vias still without one${left.length?': '+left.map(v=>v.net+' '+v.x+','+v.y+' ['+v.src+']').join(', '):''}`);
  fs.writeFileSync(OUT,old.filter(l=>l&&!l.startsWith('# second ')).join('\n')+'\n'+res.map(s=>toRow(s,'fanout')).join('\n')+'\n');
  console.log(`second vias: ${n} of ${W.length}${no.length?', no room at '+no.join(' '):''}`);process.exit(0)}
// ---------------------------------------------------------------- 1 the capacitors under U301 take their own via first (C303.2 at 51,46 for example)
const under=todo.filter(p=>p.l==2&&p.ref!='U301'&&roomed(p)&&!/^J/.test(p.ref)), own2=new Set; let nu=0;
// they prefer the via lattice of the ball field, and stay off the diagonal places of signal balls that still need a via
const sigSite=new Set;for(const p of B.pads)if(p.ref=='U301'&&openSig.has(p.net))for(const a of [-.5,.5])for(const b of [-.5,.5])sigSite.add(Math.round(p.x+a)+','+Math.round(p.y+b));
LAT=true;for(const p of under){const q=near(p,VS,1)??near(p,VP,1);if(q){good.add(add(q.v));add(q.t);own2.add(p)}}LAT=false;
// ---------------------------------------------------------------- 1 dog bones
function hungarian(C){const n=C.length,m=C[0].length,u=new Float64Array(n+1),v=new Float64Array(m+1),p=new Int32Array(m+1),w=new Int32Array(m+1);
  for(let i=1;i<=n;i++){p[0]=i;let j0=0;const mv=new Float64Array(m+1).fill(1e18),us=new Uint8Array(m+1);do{us[j0]=1;const i0=p[j0];let d=1e18,j1=0;for(let j=1;j<=m;j++)if(!us[j]){const c=C[i0-1][j-1]-u[i0]-v[j];if(c<mv[j]){mv[j]=c;w[j]=j0}if(mv[j]<d){d=mv[j];j1=j}}
      for(let j=0;j<=m;j++)if(us[j]){u[p[j]]+=d;v[j]-=d}else mv[j]-=d;j0=j1}while(p[j0]);do{const j1=w[j0];p[j0]=p[j1];j0=j1}while(j0)}
  const r=new Int32Array(n).fill(-1);for(let j=1;j<=m;j++)if(p[j])r[p[j]-1]=j-1;return r}
const late=[],boost=new Set((A.boost??'').split(',')),line=(a,b,c,d)=>{const n=Math.round(Math.max(Math.abs(c-a),Math.abs(d-b))/G),o=[];for(let i=0;i<=n;i++)o.push(cell(a+(c-a)*i/n,b+(d-b)*i/n));return o};for(const p of [...todo])if(THERMAL[p.pn]&&todo.some(q=>q!=p&&q.pn==p.pn&&q.w*q.h>p.w*p.h))todo.splice(todo.indexOf(p),1);
for(const [ref,h] of [['U301',.5],['U401',.4]]){const P=todo.filter(p=>p.ref==ref&&!SHARE.has(p.pn));late.push(...todo.filter(p=>p.ref==ref&&SHARE.has(p.pn)));if(!P.length)continue;const c=B.comps[ref],sites=new Map,key=(x,y)=>x.toFixed(2)+','+y.toFixed(2);
  const sg=v=>v>=0?1:-1,rim=p=>Math.min(c.hx-Math.abs(p.x-c.x),c.hy-Math.abs(p.y-c.y)),own=B.pads.filter(q=>q.ref==ref);c.hx=Math.max(...own.map(q=>Math.abs(q.x-c.x)));c.hy=Math.max(...own.map(q=>Math.abs(q.y-c.y)));
  // signal balls that are still open take part, so that each finds a place for its via later. Their places are kept free, not written
  const S=own.filter(q=>openSig.has(q.net)),Z=[...P,...S];
  const taken=new Set([...wish.values()].map(w=>key(w[0],w[1])));
  const opt=Z.map((p,i)=>{const o=[],sup=i<P.length,w=wish.get(p.pn),pl=[[1,1],[1,-1],[-1,1],[-1,-1]].map(([a,b])=>[a,b,r5(p.x+a*h),r5(p.y+b*h)]);if(w)pl.unshift([0,0,w[0],w[1]]);for(const [a,b,x,y] of pl){const k=key(x,y);if(sup&&inPlane(B,p.net,x,y)<IN)continue;const v=mkVia(p.net,x,y,VS),t=mkTrack(p.net,0,p.x,p.y,x,y,sup?.2:.1);if(M.clash(v)||M.clash(t))continue;
      if(!sites.has(k))sites.set(k,sites.size);o.push({k,v,t,cost:(a==sg(p.x-c.x)?0:1)+(b==sg(p.y-c.y)?0:1)+(inPlane(B,p.net,x,y)==9||!sup?K.vc[cell(x,y)]*.12:0)+(w&&a==0?-5:0)+(taken.has(k)&&!(w&&a==0)?50:0)})}return o});
  const m=sites.size+Z.length,C=Z.map((p,i)=>{const r=new Float64Array(m).fill(1e4);for(const o of opt[i])r[sites.get(o.k)]=Math.min(r[sites.get(o.k)],o.cost);r[sites.size+i]=i<P.length?200:boost.has(p.net)?1000:rim(p)<1.5*2*h?2:60;return r}),got=hungarian(C);
  Z.forEach((p,i)=>{const o=opt[i].find(o=>sites.get(o.k)==got[i]);if(i<P.length){if(o){good.add(add(o.v));add(o.t)}else late.push(p)}else if(o){kept.push(o.v);R.occupy({tr:[{l:0,cells:line(p.x,p.y,o.v.x,o.v.y)}],vias:[cell(o.v.x,o.v.y)]},boost.has(p.net)?6:1,[.1,.1,.1],.3)}else if(rim(p)>=1.5*2*h)note.push(`${p.pn} ${p.net} has no place for a via`)});
  if(ref=='U301'){const no=[];for(const [pn,w] of wish){const p=B.pads.find(q=>q.pn==pn);if(!p||!P.includes(p)&&!S.includes(p))continue;const k=key(w[0],w[1]);if(res.some(s=>s.kind=='via'&&key(s.x,s.y)==k)||kept.some(v=>key(v.x,v.y)==k))continue;
    const v=mkVia(p.net,w[0],w[1],VS),o=M.clash(v)??M.clash(mkTrack(p.net,0,p.x,p.y,w[0],w[1],.2));no.push(`${p.pin} (${w[0]},${w[1]}) ${o?(o.pn?'pad '+o.pn:o.kind+' '+o.net+' of '+o.src):inPlane(B,p.net,w[0],w[1])<IN?'outside its L4 shape':'other place cheaper'}`)}
    if(no.length)console.log(`U301 via places of route_ddr or route_lvds not used (${no.length}): ${no.join(', ')}`)}
  console.log(`${ref}: ${P.length-late.filter(p=>p.ref==ref).length} of ${P.length} balls have their own via`)}
// ground vias asked for: gnd=x,y;x,y (a place another block needs, RGMII_RXD0 at 57,40 for example)
for(const s of (A.gnd??'').split(';').filter(Boolean)){const [x,y]=s.split(',').map(Number),v=mkVia('GND',r5(x),r5(y),M.room[cell(x,y)]==1?VS:VP);if(M.clash(v))note.push(`no room for the ground via at ${x},${y}: ${M.clash(v).kind} ${M.clash(v).net}`);else good.add(add(v))}
// two ground balls may share a via when there is no other place
for(const p of [...late]){if(p.net!='GND'||!/^U[34]01$/.test(p.ref))continue;const h=p.ref=='U301'?.5:.4,V=[...good].filter(v=>v.net==p.net&&v.kind=='via'&&Math.hypot(v.x-p.x,v.y-p.y)<=1.0+v.r).sort((a,b)=>(Math.abs(Math.abs(a.x-p.x)-h)+Math.abs(Math.abs(a.y-p.y)-h))-(Math.abs(Math.abs(b.x-p.x)-h)+Math.abs(Math.abs(b.y-p.y)-h))||Math.hypot(a.x-p.x,a.y-p.y)-Math.hypot(b.x-p.x,b.y-p.y));
  for(const v of V){const t=mkTrack(p.net,0,p.x,p.y,v.x,v.y,.2);if(!M.clash(t)){add(t);late.splice(late.indexOf(p),1);note.push(`${p.pn} ${p.net} shares the via at ${v.x},${v.y}`);break}}}

// ---------------------------------------------------------------- a straight link of a pad to a point, at 0, 45 or 90 degrees
function link(p,x,y,w){const t=p.rot*Math.PI/180,co=Math.round(Math.cos(t)*1e6)/1e6,si=Math.round(Math.sin(t)*1e6)/1e6;let a=(x-p.x)*co+(y-p.y)*si,b=-(x-p.x)*si+(y-p.y)*co;
  const H=Math.max(0,p.w/2-w/2),V=Math.max(0,p.h/2-w/2);let ca=Math.max(-H,Math.min(H,a)),cb=Math.max(-V,Math.min(V,b)),da=a-ca,db=b-cb;
  if(Math.abs(da)>1e-6&&Math.abs(db)>1e-6&&Math.abs(Math.abs(da)-Math.abs(db))>1e-6){const m=Math.max(Math.abs(da),Math.abs(db));ca=a-Math.sign(da)*m;cb=b-Math.sign(db)*m;if(Math.abs(ca)>H+.05+1e-6||Math.abs(cb)>V+.05+1e-6)return null}
  return mkTrack(p.net,p.l,r5(p.x+ca*co-cb*si),r5(p.y+ca*si+cb*co),x,y,w)}
function widths(p){return [.4,.3,.25,.2,.15].filter(w=>w<=Math.max(.2,Math.min(p.w,p.h))+.01&&!(hi(p.net)&&w<.2))}
// new via near a pad: nearest place that is free, the wide track first
function near(p,type,reach,own){const rx=[];const b=p.b,m=reach;for(let j=Math.ceil((b[1]-m)/G);j<=(b[3]+m)/G;j++)for(let i=Math.ceil((b[0]-m)/G);i<=(b[2]+m)/G;i++){const x=r5(i*G),y=r5(j*G),d=distPt(p,x,y);if(d<type.r+.05||d>reach||i<0||j<0||i>=NX||j>=NY)continue;
      const c=j*NX+i;if(type==VS&&M.room[c]!=1||M.hol[c]*.005<type.h+.2499||inPlane(B,p.net,x,y)<IN)continue;if(kept.some(k=>Math.hypot(k.x-x,k.y-y)<type.r+.325))continue;rx.push([d+(LAT&&(Math.abs(x-Math.round(x))>.01||Math.abs(y-Math.round(y))>.01)?.5:0)+(LAT&&kept.length===0&&sigSite.has(Math.round(x)+','+Math.round(y))?2:0)+prox[c]*.06+(p.net=='GND'?K.vc[c]*.03:0)+(own?.x!==undefined?-.15*Math.min(1.5,Math.hypot(own.x-x,own.y-y)):0),x,y])}
  rx.sort((a,b)=>a[0]-b[0]);for(const w of widths(p))for(const [,x,y] of rx){const t=link(p,x,y,w);if(!t)continue;const v=mkVia(p.net,x,y,type);if(M.clash(v)||M.clash(t))continue;return{v,t}}return null}
// ---------------------------------------------------------------- 2 capacitors under U301
for(const p of under){let n=own2.has(p)?1:0;const V=[...good].filter(v=>v.net==p.net).map(v=>[distPt(p,v.x,v.y),v]).filter(a=>a[0]<1.3).sort((a,b)=>a[0]-b[0]);
  for(const [,v] of V){if(n>=2)break;for(const w of [.4,.3,.25,.2]){const t=link(p,v.x,v.y,w);if(t&&!M.clash(t)){add(t);n++;break}}}
  if(n)nu++;else late.push(p)}
if(under.length)console.log(`bottom capacitors: ${nu} of ${under.length} pads joined`);
// ---------------------------------------------------------------- 3 the other pads
let one=0,two=0,th=0;const rest=todo.filter(p=>p.ref!='U301'&&p.ref!='U401'&&!under.includes(p)).sort((a,b)=>Math.min(a.w,a.h)-Math.min(b.w,b.h));
const EP={};for(const p of B.pads)if(THERMAL[p.pn]&&p.w*p.h>(EP[p.pn]?.w??0)*(EP[p.pn]?.h??0))EP[p.pn]=p;          // a thermal pad can be several pads of one name
for(const p of Object.values(EP)){if(!rest.includes(p))continue;const need=Math.ceil(THERMAL[p.pn]/1.5),W=p.w-.7,H=p.h-.7;let k=Math.max(1,Math.round(Math.sqrt(need*W/H))),q=Math.ceil(need/k),n=0;if(W<=0||H<=0){k=q=1}
  const P2=[];for(let i=0;i<k;i++)for(let j=0;j<q;j++)P2.push([i,j]);
  for(const [i,j] of P2){const a=k>1?(i/(k-1)-.5)*W:0,b=q>1?(j/(q-1)-.5)*H:0,s=Math.abs(p.rot%180)==90,x=r5(Math.round((p.x+(s?b:a))/G)*G),y=r5(Math.round((p.y+(s?a:b))/G)*G),v=mkVia(p.net,x,y,VP);v.thermal=1;if(!M.clash(v)){good.add(add(v));n++}}
  // too few: any free place on the pad, far from the vias already there
  if(n<need){const s=Math.abs(p.rot%180)==90,hw=(s?p.h:p.w)/2-.35,hh=(s?p.w:p.h)/2-.35,cand=[];for(let x=-hw;x<=hw+1e-6;x+=.05)for(let y=-hh;y<=hh+1e-6;y+=.05)cand.push([r5(Math.round((p.x+x)/G)*G),r5(Math.round((p.y+y)/G)*G)]);
    while(n<need){let b=null;for(const [x,y] of cand){const d=Math.min(9,...res.filter(v=>v.thermal&&v.net==p.net&&Math.hypot(v.x-x,v.y-y)<3).map(v=>Math.hypot(v.x-x,v.y-y)));if(b&&d<=b.d)continue;const v=mkVia(p.net,x,y,VP);v.thermal=1;if(!M.clash(v))b={d,v}}if(!b)break;good.add(add(b.v));n++}}
  if(n){th++;if(n*1.5<THERMAL[p.pn])note.push(`${p.pn} has ${n} vias, wanted ${need}`)}else late.push(p)}
// a ground pin beside the thermal pad of its chip is joined to it straight, and still gets its own via when one fits
const inward=new Set;for(const p of rest){if(THERMAL[p.pn]||!/^[UD]/.test(p.ref))continue;const e=Object.values(EP).find(e=>e.ref==p.ref&&e.net==p.net);if(!e)continue;const s=Math.abs(e.rot%180)==90,W=(s?e.h:e.w)/2,H=(s?e.w:e.h)/2,dx=p.x-e.x,dy=p.y-e.y;
  const w=Math.max(.2,Math.min(.3,p.w,p.h)),t=Math.abs(dx)>W&&Math.abs(dy)<H-w/2?mkTrack(p.net,0,p.x,p.y,r5(e.x+Math.sign(dx)*(W-.2)),p.y,w):Math.abs(dy)>H&&Math.abs(dx)<W-w/2?mkTrack(p.net,0,p.x,p.y,p.x,r5(e.y+Math.sign(dy)*(H-.2)),w):null;
  if(t&&!M.clash(t)){add(t);inward.add(p)}}
const second=[],wants=[];
for(const p of rest){if(THERMAL[p.pn])continue;let type=roomed(p)?VS:VP,q=near(p,type,1);if(!q&&type==VS)q=near(p,type=VP,1);if(!q){if(inward.has(p))one++;else late.push(p);continue}good.add(add(q.v));add(q.t);one++;if(cap(p)||Math.min(p.w,p.h)>1)second.push([p,type,q.v])}
if(A.two=='0')for(const [p,type,v] of second)wants.push(`second ${p.pn} ${p.x} ${p.y} ${v.x} ${v.y}`);
else for(const [p,type,v] of second){const q=near(p,type,1,v);if(q){good.add(add(q.v));add(q.t);two++}else note.push(`${p.pn} ${p.net} has one via`)}
console.log(`other pads: ${one} of ${rest.length-Object.keys(THERMAL).filter(k=>rest.some(p=>p.pn==k)).length} with a via, ${two} with two, ${th} thermal pads`);
// ---------------------------------------------------------------- 4 links
let lines=[];const off=p=>{let d=0;while(d<60){for(let a=0;a<16;a++)if(inPlane(B,p.net,p.x+d*Math.cos(a*Math.PI/8),p.y+d*Math.sin(a*Math.PI/8))>=IN)return d;d+=.5}return d};
// links go nearest first. When one finds no way, the links are taken out again and that pad goes first (twice at most)
const mark=res.length,mg=new Set(good),fail0=[...open];let order=late.sort((a,b)=>off(a)-off(b));
for(let k=0;k<3;k++){const failed=[];
for(const p of order){if(/^L/.test(p.ref)){open.push(`${p.pn} ${p.net} (needs a pour, not a link)`);continue}const big=Math.min(p.w,p.h)>=.3&&!/^U[34]01$/.test(p.ref),id=B.netId[p.net],T=[...good].filter(v=>v.net==p.net);let q=null;
  // a link first keeps off the via places of open signal balls entirely, and only then may cross them at a cost
  for(const hk of [true,false])for(const own1 of cap(p)?[true,false]:[false])for(const [m,ls] of [[20,[0,2]],[60,[0,2]],[20,[0,1,2]]])for(const [hw,type,room] of q?[]:[[big?.15:.1,VP,0],[.1,VP,0],[.1,VS,1],...(hi(p.net)?[]:[[.075,VP,0],[.075,VS,1]])]){
    const goal=c=>(!room||M.room[c]==1)&&inPlane(B,p.net,cx(c),cy(c))>=IN?1:0;
    q=R.search({net:p.net,src:[p.l*N+cell(p.x,p.y)],dst:own1?[]:T.flatMap(v=>[0,2].map(l=>l*N+cell(v.x,v.y))).concat(own1?[]:lines.filter(x=>x.net==p.net).flatMap(x=>x.cells)),viaGoal:goal,layers:ls,via:type,hw:[hw,hw,hw],gap:hi(p.net)?[.2,.1,.2]:undefined,win:[p.x-m,p.y-m,p.x+m,p.y+m],pres:num('keep',4),hard:hk});if(q){q.hw=hw;q.type=type;break}}
  if(!q){failed.push(p);continue}
  lines.push({net:p.net,cells:q.tr.flatMap(t=>t.cells.map(c=>t.l*N+c))});let L=0;for(const s of toShapes(M,p.net,q,{hw:[q.hw,q.hw,q.hw],via:q.type})){if(s.kind=='via'){if(inPlane(B,p.net,s.x,s.y)>=IN)good.add(s)}else L+=Math.hypot(s.v[2]-s.v[0],s.v[3]-s.v[1]);add(s)}
  long.push(`${p.pn} ${p.net} ${L.toFixed(1)} mm`)}
if(!failed.length||k==2||failed.every(p=>/^L/.test(p.ref))){open.push(...failed.map(p=>`${p.pn} ${p.net}`));break}
const out=new Set(res.splice(mark));B.shapes=B.shapes.filter(s=>!out.has(s));M=new Maps(B);R.M=M;good=new Set(mg);lines=[];long.length=0;open.length=0;open.push(...fail0);order=[...failed,...order.filter(p=>!failed.includes(p))]}
// ---------------------------------------------------------------- pads whose vias landed in a piece of their L4 shape that other vias cut off
// from the rest. They are linked again, to a via in the main piece
function relinkCut(){let k=0;for(const n of nets){if(n=='GND')continue;const I=islands(B,M,n);if(I.length<2)continue;const P=l4Pieces(B,M,n);
  for(const I1 of I.filter(i=>!i.plane)){const p=I1.shapes.find(s=>s.kind=='pad'&&s.smd&&(todo.includes(s)||A.more));if(!p)continue;let q=null;
    for(const [hw,type,room] of [[.1,VS,1],[.1,VP,0],[.075,VS,1]]){q=R.search({net:n,src:[p.l*N+cell(p.x,p.y)],viaGoal:c=>(!room||M.room[c]==1)&&P.lab[c]==P.main&&inPlane(B,n,cx(c),cy(c))>=IN?1:0,layers:[0,2],via:type,hw:[hw,hw,hw],gap:hi(n)?[.2,.1,.2]:undefined,win:[p.x-8,p.y-8,p.x+8,p.y+8]});if(q){q.hw=hw;q.type=type;break}}
    if(!q){open.push(`${p.pn} ${n} (its via is cut off on L4)`);continue}let L=0;for(const s of toShapes(M,n,q,{hw:[q.hw,q.hw,q.hw],via:q.type})){if(s.kind!='via')L+=Math.hypot(s.v[2]-s.v[0],s.v[3]-s.v[1]);add(s)}k++;long.push(`${p.pn} ${n} ${L.toFixed(1)} mm to the main piece of its L4 shape`)}}return k}
relinkCut();
// ---------------------------------------------------------------- result
write(OUT,res,'fanout',['written by tools/pcb/route_slow/fanout.mjs, do not edit by hand','obstacles: '+B.files.join(' '),...wants]);
let bad=0;for(const n of nets){const I=islands(B,M,n).filter(i=>!i.plane&&i.shapes.some(s=>todo.includes(s)));bad+=I.length}
console.log(`${OUT}: ${todo.length-open.length} of ${todo.length} pads joined, ${res.filter(s=>s.kind=='via').length} vias, ${((Date.now()-T0)/1000).toFixed(0)} s`);
if(long.length)console.log(`links longer than a dog bone or 1 mm (${long.length}): `+long.join(', '));
if(open.length)console.log('STILL OPEN '+open.join(', '));if(bad!=open.length)console.log(`check: ${bad} islands without a plane`);
if(note.length)console.log('notes: '+note.join('; '));
for(const [o,v] of Object.entries(wait))console.log(`left to ${o}.psv, which is not there yet: ${v.n} pads`);
process.exitCode=open.length?1:0;
