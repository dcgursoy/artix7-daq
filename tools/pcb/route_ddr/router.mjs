// DDR3L router for U301 and U401. Negotiated congestion (PathFinder) on a 0.1 mm grid over L1, L3 and L6.
// Every object has a class with a half width, and two centre lines keep half width + half width + gap. Pairs are routed as one centre line
// that starts and ends at a template of two vias, so both halves are coupled from via to via. A net that needs extra delay gets a wide
// envelope between the two packages, and finish.mjs folds the meander inside that envelope.
// usage: node router.mjs out.json key=value ...
import fs from 'fs'; import path from 'path'; import {fileURLToPath} from 'url';
const HERE=path.dirname(fileURLToPath(import.meta.url));
const A=Object.fromEntries(process.argv.slice(3).map(s=>{const i=s.indexOf('=');return [s.slice(0,i),s.slice(i+1)]}));
const num=(k,d)=>+(A[k]??d), TMAX=num('tmax',150)*1000, ITER=num('iters',400), SEED=num('seed',1), VIAC=num('viac',10), GW=num('gw',.2), GF=num('gf',.2);
let rs=SEED*7919+13; const rnd=()=>{rs=(rs*1103515245+12345)%2147483648;return rs/2147483648};
const G=JSON.parse(fs.readFileSync(A.geo??path.join(HERE,'geo.json'))), cx=G.cx, dy=G.dy;
const VR=.225, GAP=.1, HN=.05, PN=.16;                      // via radius, smallest gap, narrow single, narrow pair
const HW=[.08,.10,.08], PW=[.225,.235,.225];                // wide single and pair per layer L1, L3, L6
const LW=[1,1.163,1];                                       // delay per mm relative to L1
const X0=+(cx-12.6).toFixed(1), X1=1.2, Y0=num('y0',-9.6), Y1=num('y1',13.4), NX=Math.round((X1-X0)*10)+1, NY=Math.round((Y1-Y0)*10)+1, N=NX*NY;
const gi=x=>Math.round((x-X0)*10), gj=y=>Math.round((y-Y0)*10), ix=(x,y)=>gj(y)*NX+gi(x), px=c=>+(X0+(c%NX)/10).toFixed(2), py=c=>+(Y0+((c/NX)|0)/10).toFixed(2);
// ---- zones: 0 = ball field and 2 mm around it (0.10 mm allowed), 1 = real widths, 2 = envelope zone for meanders
const TF=num('tf',.6), FX0=cx+5.4+TF, FX1=-9.7-TF, zone=new Uint8Array(N);
for(let c=0;c<N;c++){const x=px(c),y=py(c);const n=(Math.abs(x)<=9.501&&Math.abs(y)<=9.501)||(Math.abs(x-cx)<=5.101&&Math.abs(y-dy)<=7.901);zone[c]=n?0:(x>=FX0&&x<=FX1)?2:1}
// a pair crosses the edge of a ball field straight, there its gap grows from 0.12 to 0.20 mm
const edge=new Uint8Array(N);for(let c=0;c<N;c++){const m=zone[c]==0?4:2;for(let d=-m;d<=m;d++){const i=c%NX+d;if(i>=0&&i<NX&&(zone[c+d]==0)!=(zone[c]==0))edge[c]=1}}
// ---- nets
const pads=G.pads.filter(p=>!/^C34[234]$/.test(p.ref)), byNet={}; for(const p of pads)(byNet[p.net]??=[]).push(p);
const pad=(ref,n)=>pads.find(p=>p.ref==ref&&p.num==n), at=(ref,net)=>pads.find(p=>p.ref==ref&&p.net==net);
const R=[], id={}; const add=r=>{r.id=R.length;R.push(r);for(const n of r.own)id[n]=r.id;return r};
const WARM=A.warm&&fs.existsSync(A.warm)?JSON.parse(fs.readFileSync(A.warm)):null;
const env=A.env?JSON.parse(fs.readFileSync(A.env)):WARM?.env??{};        // net -> envelope amplitude in mm
const STEP={byte:[0,.4,.5,.6,.8,1,1.3,1.7],line:[0,.4,.6,.9],DQS0:[0,.4,.7,1,1.4],DQS1:[0,.4,.7,1,1.4],CK:[0,1,1.2,1.4,1.7,2,2.4]};
const snapA=(r,a)=>{const S=STEP[r.kind=='pair'?r.name:r.kind];if(!S||!a)return 0;return S.find(q=>q>=a-1e-9)??S.at(-1)};
const crit=A.crit?JSON.parse(fs.readFileSync(A.crit)):{};
const b0=['DQ0','DQ1','DQ2','DQ3','DQ4','DQ5','DQ6','DQ7','DM0'], b1=['DQ8','DQ9','DQ10','DQ11','DQ12','DQ13','DQ14','DQ15','DM1'];
const ca=[...Array(15).keys()].map(i=>'A'+i).concat(['BA0','BA1','BA2','RAS_N','CAS_N','WE_N','CS_N','CKE','ODT']);
const resPad=n=>pads.find(p=>/^R4/.test(p.ref)&&p.net==n);
for(const [q,g,l] of [['DQS0','byte0',1],['DQS1','byte1',2],['CK','ck',1]])add({name:q,own:[`DDR_${q}_P`,`DDR_${q}_N`],grp:g,kind:'pair',main:l});
for(const n of b0)add({name:n,own:['DDR_'+n],grp:'byte0',kind:'byte',main:1,F:at('U301','DDR_'+n),D:at('U401','DDR_'+n)});
for(const n of b1)add({name:n,own:['DDR_'+n],grp:'byte1',kind:'byte',main:2,F:at('U301','DDR_'+n),D:at('U401','DDR_'+n)});
for(const n of ca)add({name:n,own:['DDR_'+n],grp:'addr',kind:'line',F:at('U301','DDR_'+n),D:at('U401','DDR_'+n),R:resPad('DDR_'+n)});
add({name:'RESET_N',own:['DDR_RESET_N'],grp:'reset',kind:'line',F:at('U301','DDR_RESET_N'),D:at('U401','DDR_RESET_N'),R:at('R427','DDR_RESET_N')});
add({name:'ZQ',own:['DDR_ZQ'],grp:'aux',kind:'aux',F:at('U401','DDR_ZQ'),D:at('R428','DDR_ZQ')});
add({name:'VREFCA',own:['@U401.M8','@'+at('C409','VREF_DDR').ref+'.'+at('C409','VREF_DDR').num],grp:'aux',kind:'aux',F:pad('U401','M8'),D:at('C409','VREF_DDR'),via:1});
add({name:'VREFDQ',own:['@U401.H1','@C410.'+at('C410','VREF_DDR').num],grp:'aux',kind:'aux',F:pad('U401','H1'),D:at('C410','VREF_DDR'),via:1});
// supply and ground balls: one via each. C342 to C344 on L6 take two vias 1 mm apart with their pads between them
const capT=[['C342','N4','N5'],['C343','D5','C5'],['C344','J4','K4']], inCap=new Set(capT.flatMap(t=>[t[1],t[2]]));
for(const [r,a,b] of capT)add({name:r,own:['@U301.'+a,'@U301.'+b],grp:'plane',kind:'cap',pa:pad('U301',a),pb:pad('U301',b)});
const supply=n=>/^(GND|GNDADC|\+|VREF_DDR|VTT_DDR$)/.test(n), fixed=[];
const og=v=>v>0?1:-1;
for(const p of pads){ if(p.ref=='U301'){ if(p.x>1.2||inCap.has(p.num))continue; if(/^(DDR_|SYSCLK|NetU301|NC_|FTDI|VTT_PG)/.test(p.net))continue; if(p.x>-.6&&/^[A-J]/.test(p.num)){if(!G.foreign.vias.some(v=>v[0]==p.net&&Math.hypot(v[1]-p.x,v[2]-p.y)<1))fixed.push({x:p.x+.5*og(p.x),y:p.y+.5*og(p.y),net:p.net,ball:p.num});continue}
    if(p.x>=-2.6&&p.y<4||p.x>=-.6){if(/^N[678]$/.test(p.num)){fixed.push({x:p.x+.5,y:p.y-.5,net:p.net,ball:p.num});continue} /* row N one step to the right: C342 needs the place at -3, -5 */ fixed.push({x:p.x+.5*og(p.x),y:p.y+.5*og(p.y),net:p.net,ball:p.num});continue}
    add({name:p.net+'@'+p.ref+'.'+p.num,own:['@'+p.ref+'.'+p.num],grp:'plane',kind:'plane',p})}
  else if(p.net=='VTT_DDR')continue;                         // surface island
  else if(p.net=='VREF_DDR')continue;
  else if(supply(p.net)&&p.layer=='L1'&&p.x<-17.5&&p.y>-8.8&&!/^(C40[1-8]|C419|U402|U202|C214)$/.test(p.ref))add({name:p.net+'@'+p.ref+'.'+p.num,own:['@'+p.ref+'.'+p.num],grp:'plane',kind:'plane',p})}
// a ground via within 1.27 mm of every signal via. Slot k of a net looks after its k-th via and stays empty when another ground via is near
if(num('gv',1))for(const r of R.filter(r=>/pair|byte|line/.test(r.kind)))for(let k=0;k<(r.kind=='pair'?(r.name=='CK'?6:4):r.kind=='byte'?2:6);k++)add({name:'gv'+k+'@'+r.name,own:['gv'+k+'@'+r.name],grp:'gv',kind:'gv',of:r,k});
const owner=p=>id[p.net]??id['@'+p.ref+'.'+p.num]??-5;
for(const v of JSON.parse(fs.readFileSync(path.join(HERE,'placement.json'))).reserve??[])fixed.push({x:v.x,y:v.y,net:v.net,ball:'other',d:.45});
for(const v of G.foreign.vias)fixed.push({x:v[1],y:v[2],net:v[0],ball:'other',d:v[3]});
// ---- classes
let grown=null,busy=null; const C=[], ck={}; const cls=(l,hw,z)=>{const k=l+'|'+hw+'|'+z;if(ck[k]===undefined){ck[k]=C.length;C.push({l,hw,z,occ:new Int16Array(N),mk:new Int32Array(N),blk:null});if(grown)grown(C.at(-1),C.length-1)}return ck[k]};
const setAmp=(r,a)=>{busy=r;r.amp=a;const p=r.kind=='pair';r.c=[0,1,2].map(l=>{const w=p?PW[l]:HW[l],own=r.main===undefined||r.main==l;return[cls(l,p?PN:HN,0),cls(l,w,1),own?cls(l,+(w+a/2).toFixed(3),a?2:1):cls(l,w,1)]})};
for(const r of R){setAmp(r,snapA(r,env[r.name]??0));if(r.kind=='plane'){const h=r.p.net[0]=='+'?.1:.075;r.c=[0,1,2].map(l=>[cls(l,h,0),cls(l,h,0),cls(l,h,0)])}if(/^VREF/.test(r.name))r.c=[0,1,2].map(l=>[cls(l,.1,0),cls(l,.1,0),cls(l,.1,0)])}
const TN=[0,1,2].map(l=>cls(l,HN,0)), HL=[0,1,2].map(l=>cls(l,.4,0)), CAPC=cls(2,.275,0);
const inRoom=(x,y)=>(Math.abs(x)<=9.47&&Math.abs(y)<=9.47)||(Math.abs(x-cx)<=5.14&&Math.abs(y-dy)<=7.94), room=new Uint8Array(N);for(let c=0;c<N;c++)room[c]=inRoom(px(c),py(c))?1:0;
const VB=.32, occB=new Int16Array(N), mkB=new Int32Array(N), blkB=new Int16Array(N).fill(-1), noB=new Uint8Array(N);  // 0.60 mm vias of ground and supply
const occV=new Int16Array(N), mkV=new Int32Array(N), blkV=new Int16Array(N).fill(-1), noVia=new Uint8Array(N), hist=[0,1,2].map(()=>new Float32Array(N)), histV=new Float32Array(N);
const gapOf=(a,b)=>(a.z>0&&b.z>0)?((a.z>1||b.z>1)?GF:GW):GAP;
const pdist=(p,x,y)=>p.round?Math.hypot(x-p.x,y-p.y)-p.w/2:Math.hypot(Math.max(0,Math.abs(x-p.x)-p.w/2),Math.max(0,Math.abs(y-p.y)-p.h/2))-(p.ref?.012:0);
const around=(p,r,f)=>{const m=Math.max(p.w,p.h)/2+r,i0=Math.max(0,gi(p.x-m)-1),i1=Math.min(NX-1,gi(p.x+m)+1),j0=Math.max(0,gj(p.y-m)-1),j1=Math.min(NY-1,gj(p.y+m)+1);for(let j=j0;j<=j1;j++)for(let i=i0;i<=i1;i++){const c=j*NX+i;if(pdist(p,X0+i/10,Y0+j/10)<r-1e-6)f(c)}};
const setB=(M,c,o)=>{M[c]=M[c]==-1||M[c]==o?o:-2};
function statics(KS){ // everything that never moves, as forbidden cells per class
for(const k of KS){k.blk=new Int16Array(N).fill(-1);for(const p of pads)if((p.layer=='L6'?2:0)==k.l)around(p,k.hw+GAP,c=>setB(k.blk,c,owner(p)))}
for(const p of pads){around(p,VR+GAP,c=>setB(blkV,c,owner(p)));around(p,VR+.04,c=>{noVia[c]=1});around(p,VB+GAP,c=>setB(blkB,c,owner(p)));around(p,.3+.04,c=>{noB[c]=1})}
for(const v of fixed){const o={x:v.x,y:v.y,w:v.d??.45,h:v.d??.45,round:1};for(const k of KS)around(o,k.hw+GAP+.01,c=>setB(k.blk,c,-3));around(o,VR+GAP+.01,c=>setB(blkV,c,-3));around(o,VB+GAP+.01,c=>setB(blkB,c,-3))}
for(const [n,L,x1,y1,x2,y2,w] of G.foreign.tracks){const l={L1:0,L3:1,L6:2}[L],D=Math.hypot(x2-x1,y2-y1),mark=(M,r)=>{for(let j=Math.max(0,gj(Math.min(y1,y2)-r)-1);j<=Math.min(NY-1,gj(Math.max(y1,y2)+r)+1);j++)for(let i=Math.max(0,gi(Math.min(x1,x2)-r)-1);i<=Math.min(NX-1,gi(Math.max(x1,x2)+r)+1);i++){const x=X0+i/10,y=Y0+j/10,t=D?Math.max(0,Math.min(1,((x-x1)*(x2-x1)+(y-y1)*(y2-y1))/D/D)):0;if(Math.hypot(x-x1-t*(x2-x1),y-y1-t*(y2-y1))<r-1e-6)setB(M,j*NX+i,-3)}};
 for(const k of KS)if(k.l==l)mark(k.blk,k.hw+w/2+GAP+.01);mark(blkV,VR+w/2+GAP+.01);mark(blkB,VB+w/2+GAP+.01)}
{const v=pads.filter(p=>p.net=='VTT_DDR'&&/^(R4[01]|R42[0-4]|C41[1-6])/.test(p.ref)),x0=Math.min(...v.map(p=>p.x)),x1=Math.max(...v.map(p=>p.x)),y0=Math.min(...v.map(p=>p.y))-.3,y1=14,r={x:(x0+x1)/2,y:(y0+y1)/2,w:x1-x0,h:y1-y0};
 for(const k of KS)if(k.l==0)around(r,k.hw+GAP,c=>setB(k.blk,c,-3));
 const t=pads.filter(p=>p.net=='DDR_CK_TT'),q={x:t[0].x,y:(Math.min(...t.map(p=>p.y))+Math.max(...t.map(p=>p.y)))/2,w:.5,h:Math.max(...t.map(p=>p.y))-Math.min(...t.map(p=>p.y))};
 for(const k of KS)if(k.l==0)around(q,k.hw+GAP,c=>setB(k.blk,c,-3));around(q,VR+GAP,c=>setB(blkV,c,-3));around(q,VB+GAP,c=>setB(blkB,c,-3))}
// L3 stays over the +1V35 area of L4 (docs/layout/l4_regions.json), and everything stays clear of the capacitors above and below the corridor
const l3max=y=>y<-9.3?-6.9:y<-3.6?-3.1:y<-2.6?-3.1-(y+3.6)*.8:y<2.7?-3.9:y<4.8?-3.9+(y-2.7)*.45:1.2;
for(let c=0;c<N;c++){const x=px(c),y=py(c),lim=x>-19?(y>9||y<-8.9):(y<-8.8);for(const k of KS)if(lim||(k.l==1&&x>l3max(y)))setB(k.blk,c,-3);if(lim){setB(blkV,c,-3);setB(blkB,c,-3)}}
}
statics(C);
// ---- stamping
const shapes={}; const DIR=[[1,0],[-1,0],[0,1],[0,-1],[1,1],[1,-1],[-1,1],[-1,-1]], DLEN=[1,1,1,1,1.41421356,1.41421356,1.41421356,1.41421356];
function shape(R){const k=R.toFixed(3);if(shapes[k])return shapes[k];const m=Math.ceil(R*10)+1,inr=(i,j)=>i*i+j*j<R*R*100-1e-6,full=[];for(let j=-m;j<=m;j++)for(let i=-m;i<=m;i++)if(inr(i,j))full.push([i,j]);
  return shapes[k]={full,cres:DIR.map(([a,b])=>full.filter(([i,j])=>!inr(i+a,j+b)))}}
let TT=[],TV=[],TVs=[],TB=[],TBs=[]; const VV=shape(2*VR+GAP), VBV=shape(VB+VR+GAP), VBB=shape(2*VB+GAP);
function tables(){TT=[];TV=[];for(const a of C){const o=[];if(!a.soft)for(let k=0;k<C.length;k++)if(C[k].l==a.l)o.push([C[k],shape(a.hw+C[k].hw+gapOf(a,C[k])+(C[k].soft??0))]);TT.push(o)}
 for(let l=0;l<3;l++)TV.push(C.filter(k=>k.l==l).map(k=>[k,shape(k.hw+VR+GAP+(k.soft??0))]));TVs=C.map(k=>shape(k.hw+VR+GAP));TB=[];for(let l=0;l<3;l++)TB.push(C.filter(k=>k.l==l).map(k=>[k,shape(k.hw+VB+GAP+(k.soft??0))]));TBs=C.map(k=>shape(k.hw+VB+GAP))}
tables();
let st=0; const put=(occ,mk,off,c,s)=>{const i0=c%NX,j0=(c/NX)|0;for(let q=0;q<off.length;q++){const a=i0+off[q][0],b=j0+off[q][1];if(a<0||b<0||a>=NX||b>=NY)continue;const e=b*NX+a;if(mk[e]!=st){mk[e]=st;occ[e]+=s}}};
const clsAt=(r,l,c)=>r.c[l][zone[c]];
function putTrack(r,l,cells,s,fc){let pc=-1,pk=-1;for(const c of cells){const k=fc??clsAt(r,l,c);let d=-1;if(pc>=0&&pk==k){const a=c%NX-pc%NX,b=((c/NX)|0)-((pc/NX)|0);d=DIR.findIndex(e=>e[0]==a&&e[1]==b)}
  for(const [o,sh] of TT[k])put(o.occ,o.mk,d>=0?sh.cres[d]:sh.full,c,s);put(occV,mkV,d>=0?TVs[k].cres[d]:TVs[k].full,c,s);put(occB,mkB,d>=0?TBs[k].cres[d]:TBs[k].full,c,s);pc=c;pk=k}}
const putVia=(c,s,b)=>{for(let l=0;l<3;l++)for(const [o,sh] of (b?TB:TV)[l])put(o.occ,o.mk,sh.full,c,s);put(occV,mkV,(b?VBV:VV).full,c,s);put(occB,mkB,(b?VBB:VBV).full,c,s)};
const big=(r,c)=>(r.kind=='plane'||r.kind=='gv')&&!room[c], ovV=(r,c)=>big(r,c)?occB[c]:occV[c];
function apply(r,s){st++;for(const t of r.tr??[])putTrack(r,t.l,t.cells,s,t.cls);for(const v of r.vias??[])putVia(v,s,big(r,v))}
// ---- line rasters for templates
const ras=(x0,y0,x1,y1)=>{const a=gi(x0),b=gj(y0),c=gi(x1),d=gj(y1),n=Math.max(Math.abs(c-a),Math.abs(d-b)),o=[];for(let i=0;i<=n;i++)o.push((b+Math.round((d-b)*i/n))*NX+a+Math.round((c-a)*i/n));return n?o:[b*NX+a]};
let pres=num('pres0',.5); const HI=num('hi',.6);
const cellCost=(r,l,c,k)=>{const K=C[k];if(K.blk[c]!=-1&&K.blk[c]!=r.id)return Infinity;return LW[l]*r.crit+hist[l][c]+pres*3*K.occ[c]};
const viaCost=(r,c)=>{if((blkV[c]!=-1&&blkV[c]!=r.id)||noVia[c])return Infinity;return VIAC*(1+histV[c]+pres*3*occV[c])};
const trCost=(r,t)=>{let s=0;for(const c of t.cells){s+=cellCost(r,t.l,c,t.cls??clsAt(r,t.l,c));if(s==Infinity)break}return s};
const tplCost=(r,t)=>{let s=(t.pen??0);for(const x of t.tr){s+=trCost(r,x);if(s==Infinity)return s}for(const v of t.vias)s+=viaCost(r,v);return s};
// pair end: vias of P and N on one vertical line, pair axis between them, leaving to one side
function pairEnds(pP,pN,vx,vyP,vyN,l,sides){const o=[];for(const x of vx)for(const a of vyP)for(const b of vyN){const yP=+(pP.y+a).toFixed(2),yN=+(pN.y+b).toFixed(2),sep=Math.abs(yP-yN);if(sep<.75||sep>2.05||Math.sign(yN-yP)!=Math.sign(pN.y-pP.y||r0(pN,pP)))continue;const ax=(yP+yN)/2;if(Math.abs(ax*10-Math.round(ax*10))>1e-6)continue;
    const run=Math.ceil((sep/2-.11)*10-1e-9)/10;
    for(const xP of [+(x).toFixed(2)]){const L1=[{l:0,cells:ras(pP.x,pP.y,xP,yP),cls:TN[0],leg:'P'},{l:0,cells:ras(pN.x,pN.y,xP,yN),cls:TN[0],leg:'N'}];
      const legs=sides.map(s=>{const gx=+(xP+s*run).toFixed(2);return{s,gate:ix(gx,ax),gx,tr:[{l,cells:ras(xP,yP,gx-s*.0,ax+(yP>ax?.1:-.1)),cls:TN[l],leg:'P'},{l,cells:ras(xP,yN,gx,ax+(yN>ax?.1:-.1)),cls:TN[l],leg:'N'},{l,cells:ras(gx,ax,+(gx+s*.2).toFixed(2),ax),axis:1}]}});
      const len=Math.hypot(xP-pP.x,yP-pP.y)+Math.hypot(xP-pN.x,yN-pN.y);
      if(Math.max(Math.hypot(xP-pP.x,yP-pP.y),Math.hypot(xP-pN.x,yN-pN.y))>1.2)continue;
      o.push({xv:xP,yP,yN,ax,vias:[ix(xP,yP),ix(xP,yN)],L1,legs,pen:len*3+(sep-.8)*4+30*Math.abs(Math.hypot(xP-pP.x,yP-pP.y)-Math.hypot(xP-pN.x,yN-pN.y))})}}return o}
const r0=(a,b)=>1;
const pr=n=>R.find(r=>r.name==n), P=n=>'DDR_'+n;
{const f=.5,d=.4; let r=pr('DQS0'); let p=at('U301',P('DQS0_P')),n=at('U301',P('DQS0_N')); r.ends=[pairEnds(p,n,[p.x-f,p.x+f],[-f,f],[-f,f],1,[-1])];
 p=at('U401',P('DQS0_P'));n=at('U401',P('DQS0_N')); r.ends.push(pairEnds(p,n,[p.x+d,p.x-d],[-d,d],[-d,d],1,[1]));
 r=pr('DQS1'); p=at('U301',P('DQS1_P'));n=at('U301',P('DQS1_N')); // N3 above, N2 below on x=-6
 r.ends=[pairEnds({...p,y:p.y+.001},n,[-6],[f-.001],[-f],2,[-1]).concat(pairEnds({...p,y:p.y+.001},n,[-7],[f-.001],[-f],2,[-1]))]; p=at('U401',P('DQS1_P'));n=at('U401',P('DQS1_N')); r.ends.push(pairEnds(p,n,[p.x+d,p.x-d],[-d,d],[-d,d],2,[1]));
 r=pr('CK'); p=at('U301',P('CK_P'));n=at('U301',P('CK_N')); r.ends=[pairEnds(p,{...n,y:n.y+.001},[-7],[-f],[f-.001],1,[-1])];
 p=at('U401',P('CK_P'));n=at('U401',P('CK_N')); r.ends.push(pairEnds(p,n,[p.x+d,p.x-d],[-d,d],[-d,d],1,[1,-1]));
 p=resPad(P('CK_P'));n=resPad(P('CK_N')); const yc=Math.round((p.y+n.y)*5)/10; r.tail=[]; for(const l of [1])for(const q of [.8,.9,1.1,1.3])r.tail.push(...pairEnds({...p,y:yc-.5},{...n,y:yc+.5},[p.x+q],[0],[0],l,[1]).map(t=>({...t,l})));
 for(const r of R)if(r.kind=='pair')console.log(r.name,'end templates',r.ends.map(e=>e.length).join('/'),r.tail?.length??'')}
// ---- A*
let HWT=1; const EP=num('ep',4); const dist=new Float32Array(3*N), seen=new Int32Array(3*N), prev=new Int32Array(3*N), closed=new Int32Array(3*N); let sid=0;
let Hk=new Float64Array(6e6),Hn=new Int32Array(6e6),hn=0;
const push=(k,v)=>{let i=hn++;while(i>0){const p=(i-1)>>1;if(Hk[p]<=k)break;Hk[i]=Hk[p];Hn[i]=Hn[p];i=p}Hk[i]=k;Hn[i]=v};
const pop=()=>{const r=Hn[0];hn--;const k=Hk[hn],v=Hn[hn];let i=0;for(;;){let c=2*i+1;if(c>=hn)break;if(c+1<hn&&Hk[c+1]<Hk[c])c++;if(Hk[c]>=k)break;Hk[i]=Hk[c];Hn[i]=Hn[c];i=c}Hk[i]=k;Hn[i]=v;return r};
// srcs: [[node,cost,tag]], goals: Map node->extra cost, tgt: heuristic point; opt.layers, opt.viaOK(l,L,c), opt.l1(c)
function astar(r,srcs,goals,tgt,opt){const av=opt.av?.map(v=>[v%NX,(v/NX)|0]),clash=c=>av&&av.some(v=>{const a=v[0]-c%NX,b=v[1]-((c/NX)|0);return(a||b)&&a*a+b*b<25});sid++;hn=0;const ti=tgt?tgt%NX:0,tj=tgt?(tgt/NX)|0:0,sl=opt.slack??0,HW1=HWT>1?(r.main!==undefined?LW[r.main]:1)*HWT:1;
  const h=tgt==null?()=>0:c=>{const a=Math.abs(c%NX-ti),b=Math.abs(((c/NX)|0)-tj);return Math.max(0,(Math.max(a,b)+.4142*Math.min(a,b)-sl)*r.crit*HW1)};
  for(const [n,d] of srcs)if(seen[n]!=sid||d<dist[n]){dist[n]=d;seen[n]=sid;prev[n]=-1;push(d+h(n%N),n)}
  let best=null; const back=n=>{const p=[];while(n>=0){p.push(n);n=prev[n]}return p.reverse()};
  const layers=opt.layers, multi=layers.length>1, isP=r.kind=='pair';
  while(hn){const top=Hk[0],n=pop();if(best&&top>=best.d-1e-6)break;if(closed[n]==sid)continue;closed[n]=sid;const l=(n/N)|0,c=n%N,d=dist[n],i=c%NX,j=(c/NX)|0;
    if(goals){const e=goals.get(n);if(e!==undefined&&(!best||d+e<best.d))best={d:d+e,n}}
    for(let q=0;q<8;q++){const x=i+DIR[q][0],y=j+DIR[q][1];if(x<0||y<0||x>=NX||y>=NY)continue;const e=y*NX+x,m=l*N+e;if(closed[m]==sid)continue;
      const K=C[r.c[l][zone[e]]];if(K.blk[e]!=-1&&K.blk[e]!=r.id)continue;if(l==0&&opt.l1&&!opt.l1(e))continue;if(opt.lim&&!opt.lim(e))continue;
      const nd=d+DLEN[q]*(LW[l]*r.crit+hist[l][e]+pres*3*K.occ[e])+(opt.ov?.has(m)?2:0)+(isP&&q>1&&(edge[c]||edge[e])?EP:0);if(seen[m]!=sid||nd<dist[m]-1e-6){seen[m]=sid;dist[m]=nd;prev[m]=n;push(nd+h(e),m)}}
    const B=opt.anyVia&&big(r,c);if((multi||opt.anyVia)&&!(B?noB:noVia)[c]&&((B?blkB:blkV)[c]==-1||(B?blkB:blkV)[c]==r.id)){let cv=VIAC*(1+histV[c]+pres*3*(B?occB:occV)[c]);if(B&&r.p?.net[0]=='+')for(const h of HL){const K=C[h];cv+=VIAC*(pres*3*K.occ[c]+hist[K.l][c]);if(K.blk[c]!=-1&&K.blk[c]!=r.id)cv=Infinity}if(cv==Infinity)continue;
      if(opt.anyVia){if(!best||d+cv<best.d)best={d:d+cv,n,via:c}}
      else{let near2=clash(c);for(let a=n,q=0;q<5&&a>=0;q++){const b=prev[a];if(b>=0&&b%N==a%N){near2=true;break}a=b}if(!near2)for(const L of layers){if(L==l||(opt.viaOK&&!opt.viaOK(l,L,c)))continue;const m=L*N+c;if(closed[m]==sid)continue;const K=C[r.c[L][zone[c]]];if(K.blk[c]!=-1&&K.blk[c]!=r.id)continue;const nd=d+cv;if(seen[m]!=sid||nd<dist[m]-1e-6){seen[m]=sid;dist[m]=nd;prev[m]=n;push(nd+h(c),m)}}}}
  }
  return best?{path:back(best.n),via:best.via,d:best.d}:null}
const split=p=>{const tr=[],vias=[];let cur=null;for(let i=0;i<p.length;i++){const l=(p[i]/N)|0,c=p[i]%N;if(!cur||cur.l!=l){if(cur)vias.push(c);cur={l,cells:[c]};tr.push(cur)}else cur.cells.push(c)}return{tr,vias}};
const gfix=fixed.filter(f=>f.net=='GND').map(f=>[f.x,f.y]), isG=r=>(r.kind=='plane'&&r.p.net=='GND')||r.kind=='gv', GR=1.26;
const gdisc=(()=>{const o=[];for(let j=-12;j<=12;j++)for(let i=-12;i<=12;i++){const d=Math.hypot(i,j)/10;if(d<=1.25&&d>=.55)o.push([i,j,d])}return o})();
function routeG(r){r.tr=[];r.vias=[];r.fail=0;const v=r.of.vias?.[r.k];if(v===undefined)return;const x=px(v),y=py(v);const hit=(a,b)=>Math.hypot(a-x,b-y)<=GR;
  if(gfix.some(g=>hit(...g)))return;for(const q of R)if(q!=r&&isG(q)&&q.vias)for(const w of q.vias)if(hit(px(w),py(w)))return;for(const q of R)if(q.kind=='cap'&&q.vias)for(const w of q.vias.slice(1))if(hit(px(w),py(w)))return;
  let b=null;const i0=v%NX,j0=(v/NX)|0;for(const [i,j,d] of gdisc){const a=i0+i,e=j0+j;if(a<0||e<0||a>=NX||e>=NY)continue;const c=e*NX+a;const B=big(r,c),M=B?blkB:blkV;if((B?noB:noVia)[c]||(M[c]!=-1&&M[c]!=r.id))continue;const w=VIAC*(histV[c]+pres*3*(B?occB:occV)[c])+d*.5;if(!b||w<b.w)b={w,c}}if(b)r.vias=[b.c]}
const near=(p,r)=>c=>Math.hypot(px(c)-p.x,py(c)-p.y)<r, ZR=num('zr',2.4);
function route(r){r.tr=[];r.vias=[];r.fail=0;
  if(r.kind=='plane'){const t=astar(r,[[ix(r.p.x,r.p.y),0]],null,null,{layers:[0],anyVia:1,lim:near(r.p,r.p.ref=='U301'?1.3:1.5)});if(!t){r.fail=1;return}r.tr=[{l:0,cells:t.path.map(n=>n%N)}];r.vias=[t.via];if(r.p.net[0]=='+'&&!room[t.via])for(const l of[0,1,2])r.tr.push({l,cells:[t.via],cls:HL[l],halo:1});return}
  if(r.kind=='cap'){ // VREF via, capacitor on L6 and ground via in one line of 2 mm. The ground ball uses that via when it is beside it
    let b=null;const Q4=[[.5,.5],[.5,-.5],[-.5,.5],[-.5,-.5]],stub=(p,x,y)=>({l:0,cells:ras(p.x,p.y,x,y),cls:TN[0]});
    for(const [a,e] of Q4){const vx=r.pa.x+a,vy=r.pa.y+e;for(const [dx,dy0] of [[1,0],[-1,0],[0,1],[0,-1]]){const gx=vx+2*dx,gy=vy+2*dy0;if(gx>.9||Math.abs(gy)>8.5)continue;
      const base={vias:[ix(vx,vy),ix(gx,gy)],tr:[stub(r.pa,vx,vy),{l:2,cells:ras(+(vx+.6*dx).toFixed(1),+(vy+.6*dy0).toFixed(1),+(vx+1.4*dx).toFixed(1),+(vy+1.4*dy0).toFixed(1)),cls:CAPC,capb:1}],d:[dx,dy0],v:[vx,vy]};
      const shared=Math.abs(Math.abs(gx-r.pb.x)-.5)<.01&&Math.abs(Math.abs(gy-r.pb.y)-.5)<.01;const opts=shared?[{...base,tr:[...base.tr,stub(r.pb,gx,gy)]}]:Q4.map(([p,q])=>({...base,vias:[...base.vias,ix(r.pb.x+p,r.pb.y+q)],tr:[...base.tr,stub(r.pb,r.pb.x+p,r.pb.y+q)]}));
      for(const t of opts){if(new Set(t.vias).size<t.vias.length||t.vias.some((p,i)=>t.vias.some((q,k)=>k>i&&Math.hypot(p%NX-q%NX,((p/NX)|0)-((q/NX)|0))<5.5)))continue;const c=tplCost(r,t);if(c<Infinity&&(!b||c<b.c))b={c,t}}}}
    if(!b){r.fail=1;return}r.tr=b.t.tr;r.vias=b.t.vias;r.capd=b.t.d;r.capv=b.t.v;return}
  if(r.kind=='pair'){const goalsOf=(T,s)=>{const m=new Map(),w=new Map();for(const t of T)for(const g of t.legs.filter(g=>g.s==s)){const c=tplCost(r,{tr:[...t.L1,...g.tr],vias:t.vias,pen:t.pen});if(c==Infinity)continue;const n=((t.l??r.main)*N)+ix(+(g.gx+s*.2).toFixed(2),t.ax);if(!m.has(n)||m.get(n)>c){m.set(n,c);w.set(n,[t,g])}}return[m,w]};
    const [s0,w0]=goalsOf(r.ends[0],-1),[g1,w1]=goalsOf(r.ends[1],1); if(!g1.size||!s0.size){r.fail=1;return}
    // best pair of end templates: cheapest combinations first, the path stays between its two gates in x
    const direct=(S,Gm,l)=>{const cb=[];for(const [a,ca] of S)for(const [b,cb1] of Gm){const xa=px(a%N),xb=px(b%N);if(xa<=xb)continue;const dx=Math.round((xa-xb)*10),dy=Math.abs(((a%N/NX)|0)-((b%N/NX)|0));cb.push([ca+cb1+(Math.max(dx,dy)+.4142*Math.min(dx,dy))*LW[l]*r.crit,a,b,ca,cb1,xa,xb])}
      cb.sort((a,b)=>a[0]-b[0]);let best=null;for(const [lb,a,b,ca,cb1,xa,xb] of cb.slice(0,num('combos',3))){if(best&&lb>=best.d)break;const i0=gi(xb),i1=gi(xa),t=astar(r,[[a,ca]],new Map([[b,cb1]]),b%N,{layers:[l],lim:c=>{const i=c%NX;return i>=i0&&i<=i1}});if(t&&(!best||t.d<best.d))best=t}return best};
    const t=direct(s0,g1,r.main); if(!t){r.fail=1;return}
    const a=w0.get(t.path[0]),b=w1.get(t.path.at(-1)); r.pick=[a,b]; r.axis=t.path; r.tr=[...a[0].L1,...a[1].tr,{l:r.main,cells:t.path.map(n=>n%N),axis:1},...b[0].L1,...b[1].tr]; r.vias=[...a[0].vias,...b[0].vias];
    if(r.tail){const g=b[0].legs.find(g=>g.s==-1); let best=null; const [g2,w2]=goalsOf(r.tail,1); for(const l of [1]){const sub=new Map([...g2].filter(([n])=>((n/N)|0)==l)); if(!sub.size)continue; const s=[[l*N+ix(+(g.gx-.2).toFixed(2),b[0].ax),0]]; const u=direct(s,sub,l); if(u&&(!best||u.d<best.u.d))best={u,l}}
      if(!best){r.fail=2;return} const e=w2.get(best.u.path.at(-1)); r.pick.push(e); r.axis2=best.u.path; r.tailL=best.l; r.tr.push(...g.tr.map(x=>({...x,l:best.l,cls:x.cls!=null?TN[best.l]:undefined})),{l:best.l,cells:best.u.path.map(n=>n%N),axis:1},...e[0].L1,...e[1].tr); r.vias.push(...e[0].vias)}
    return}
  if(r.kind=='sys'){ // out on L1 between ball columns 2 and 3 and up to R602: P is the left half, so no crossing
    r.tr=[{l:0,cells:ras(-5.5,4.5,-5.9,4.9),cls:TN[0],leg:'N'},{l:0,cells:ras(-5.5,3.5,-6.1,4.1),cls:TN[0],leg:'P'},{l:0,cells:ras(-6.1,4.1,-6.1,4.9),cls:TN[0],leg:'P'},{l:0,cells:ras(-6,5,-6,5.2),axis:1}];
    const e=ix(-5.6,8.7),t=astar(r,[[ix(-6,5.2),0]],new Map([[e,0]]),e,{layers:[0]});if(!t){r.fail=1;return}r.axis=t.path;r.xc=-6;
    r.tr.push({l:0,cells:t.path,axis:1},{l:0,cells:ras(-5.7,8.8,-6.1,9.2),cls:TN[0],leg:'P'},{l:0,cells:ras(-5.5,8.8,-5.1,9.2),cls:TN[0],leg:'N'});return}
  const f=ix(r.F.x,r.F.y),d=ix(r.D.x,r.D.y);
  if(r.kind=='byte'){const nF=near(r.F,ZR),nD=near(r.D,ZR);const t=astar(r,[[f,0]],new Map([[d,0]]),d,{layers:[0,r.main],l1:c=>nF(c)||nD(c),viaOK:(l,L,c)=>l==0?nF(c):nD(c)});if(!t){r.fail=1;return}const s=split(t.path);r.tr=s.tr;r.vias=s.vias;return}
  if(r.kind=='aux'){const t=astar(r,[[f,0]],new Map([[d,0]]),d,{layers:[0]});if(!t){r.fail=1;return}r.tr=[{l:0,cells:t.path.map(n=>n%N)}];
    if(r.via){const u=astar(r,t.path.map(n=>[n,0]),null,null,{layers:[0],anyVia:1,lim:near(r.D,2)});if(!u){r.fail=2;return}r.tr.push({l:0,cells:u.path.map(n=>n%N)});r.vias=[u.via];r.ext=0;
      // way on for VREF_DDR: from the via beside the capacitor to the south edge of the room, vref.mjs goes on from there
      if(num('vref',0)){const goals=new Map();for(let x=-28.4;x<=-20;x+=.1)for(const l of[0,1,2])goals.set(l*N+ix(+x.toFixed(1),-7.2),0);const k=r.crit;r.crit=.6;const w=astar(r,[0,1,2].map(l=>[l*N+u.via,0]),goals,null,{layers:[0,1,2],av:[u.via],lim:c=>zone[c]==0&&room[c]==1});r.crit=k;if(!w){r.fail=3;return}const q=split(w.path);r.tr.push(...q.tr);r.vias.push(...q.vias);r.ext=1}}return}
  // address, control and reset: leg to the memory, then on to the termination from the ball or from a via beside it
  const t=astar(r,[[f,0]],new Map([[d,0]]),d,{layers:[0,1,2]});if(!t){r.fail=1;return}const s=split(t.path);r.tr=s.tr;r.vias=s.vias;r.leg1=s;
  if(r.R){const src=[[d,0]];const last=s.tr.at(-1);if(last.l==0&&s.vias.length){const v=s.vias.at(-1);if(Math.hypot(px(v)-r.D.x,py(v)-r.D.y)<1.8)for(const l of[0,1,2])src.push([l*N+v,0])}
    const e=ix(r.R.x,r.R.y),keep=r.crit;r.crit=Math.min(1,keep)*num('tailw',.7);const u=astar(r,src,new Map([[e,0]]),e,{layers:[0,1,2],av:s.vias,ov:new Set(s.tr.flatMap(t=>t.cells.map(c=>t.l*N+c)))});r.crit=keep;if(!u){r.fail=2;return}const q=split(u.path);r.leg2=q;r.tr=[...r.tr,...q.tr];r.vias=[...r.vias,...q.vias]}}
for(const r of R)r.crit=crit[r.name]??1;
const over=r=>{let n=0;for(const t of r.tr)for(const c of t.cells)if(C[t.cls??clsAt(r,t.l,c)].occ[c]>1)n++;for(const v of r.vias)if(ovV(r,v)>1)n++;return n};
const rank={gv:9,pair:0,cap:1,byte:2,sys:3,plane:4,aux:4,line:5}; const order=[...R].sort((a,b)=>rank[a.kind]-rank[b.kind]);
function takeOut(){const holes=[],out=r=>{apply(r,-1);r.tr=[];r.vias=[];r.leg1=r.leg2=r.axis=r.axis2=r.pick=undefined;r.fail=r.kind=='gv'?0:1;apply(r,1);holes.push(r.name)};for(const r of R)if(r.fail)out(r);for(let k=0;k<20;k++){const q=R.map(r=>[r,over(r),r.kind=='gv'?2:r.kind=='line'?1:0]).filter(a=>a[1]).sort((a,b)=>b[2]-a[2]||b[1]-a[1])[0];if(!q)break;out(q[0])}
  if(holes.length)console.log('taken out:',holes.join(' '));salvage=true}
// warm start: continue from an earlier result, first with the nets whose envelope or price changed
const force=new Set();let warm=false,salvage=false;
if(WARM){const w=WARM;if(w.NX==NX&&w.NY==NY&&w.state){warm=true;for(const r of R){const q=w.state[r.name];r.tr=[];r.vias=[];r.fail=0;if(!q){force.add(r.name);continue}Object.assign(r,q);if(!r.tr.length&&r.kind!='gv')r.fail=1;for(const t of r.tr){if(t.halo)t.cls=HL[t.l];else if(t.capb)t.cls=CAPC;else if(t.n)t.cls=TN[t.l]}
   if(r.leg1){const a=r.leg1.a,b=r.leg1.b;r.leg1={tr:r.tr.slice(0,a),vias:r.vias.slice(0,b)};r.leg2={tr:r.tr.slice(a),vias:r.vias.slice(b)}}
   if(r.pick)for(const p of r.pick)for(const t of [...p[0].L1,...p[0].legs.flatMap(g=>g.tr)])if(t.n)t.cls=TN[t.l];
   if((w.env?.[r.name]??0)<r.amp-1e-9||r.crit>(w.critv?.[r.name]??1)+1e-9)force.add(r.name)}
  for(const r of R){if(r.kind=='cap'&&(!r.capd||r.tr.some(t=>t.capb===undefined&&t.l==2)))r.fail=9;if(r.name=='CK'&&r.tailL==2)r.fail=9;if(num('vref',0)&&/^VREF/.test(r.name)&&!r.ext)r.fail=9;if(r.kind=='plane'&&r.tr.length&&r.tr[0].cells[0]!=ix(r.p.x,r.p.y))r.fail=9;if(r.R&&r.leg2?.tr.length&&r.leg2.tr.at(-1).cells.at(-1)!=ix(r.R.x,r.R.y))r.fail=9;if(r.kind=='plane'&&r.p.net[0]=='+'&&r.vias.length&&!room[r.vias[0]]&&!r.tr.some(t=>t.halo))for(const l of[0,1,2])r.tr.push({l,cells:[r.vias[0]],cls:HL[l],halo:1})}
  const hit=[];for(const r of R){let h=false;for(const t of r.tr)for(const c of t.cells){const K=C[t.cls??clsAt(r,t.l,c)];if(K.blk[c]!=-1&&K.blk[c]!=r.id)h=true}for(const v of r.vias){const M=big(r,v)?blkB:blkV;if(M[v]!=-1&&M[v]!=r.id)h=true}if(h){if(r.kind=='gv')r.vias=[];else{r.fail=9;force.add(r.name)}hit.push(r.name)}}if(hit.length)console.log('now blocked:',hit.join(' '));
  for(const r of R)apply(r,1);pres=num('stir',0)?.3:num('presw',1.5);
  if(num('improve',0)>0&&!num('stir',0)){takeOut();force.clear()}console.log('warm start, rerouting first',[...force].join(' '))}}
let out_t,lastErr;const t0=Date.now();let bad=[],it=0,bestN=1e9;
const clean0=salvage||(warm&&!force.size&&!R.some(r=>r.fail||over(r)));if(clean0)for(const r of R){r.tr??=[];r.vias??=[]}
for(;it<ITER&&!clean0;it++){const later=it>=(num('stir',0)||5)||(warm&&!num('stir',0));for(const r of order){if(r.kind=='gv')continue;if(later&&!r.fail&&!over(r)&&!(warm&&it<2&&force.has(r.name))&&rnd()>.06)continue;if(r.tr)apply(r,-1);route(r);apply(r,1)}
  if(num('gv',1)&&it>=num('gvit',4)){const gs=R.filter(r=>r.kind=='gv');for(const r of gs){if(r.tr)apply(r,-1);r.tr=[];r.vias=[]}for(const r of gs){routeG(r);apply(r,1)}}else for(const r of R)if(r.kind=='gv'){r.tr??=[];r.vias??=[]}
  bad=R.filter(r=>r.fail||over(r)).map(r=>[r.name,r.fail?'FAIL'+r.fail:over(r)]);
  for(let l=0;l<3;l++){const H=hist[l];for(const k of C)if(k.l==l){for(const r of R)for(const t of r.tr)if(t.l==l)for(const c of t.cells)if((t.cls??clsAt(r,l,c))==ck[k.l+'|'+k.hw+'|'+k.z]&&k.occ[c]>1)H[c]+=HI*(k.occ[c]-1)}}
  for(const r of R)for(const v of r.vias)if(ovV(r,v)>1)histV[v]+=HI*.4;
  if(num('v',1))if(it%10==0||!bad.length)console.log(it,bad.length,((Date.now()-t0)/1000).toFixed(0)+'s',bad.slice(0,8).map(b=>b.join(':')).join(' '));
  if(it>=num('gvit',4)&&!bad.length)break;pres=Math.min(pres*num('pg',1.25),num('pmax',12));if(Date.now()-t0>TMAX)break}
// ---- delay from ball to ball, ps: package + track + vias
const PS=[6.0,6.99,6.0],PSP=[5.76,7.0,5.76],PV={1:2.0,2:10.4};
const delay=r=>{const pk=G.pkg['DDR_'+r.name]??0;if(r.kind=='pair'){const [a,b]=r.pick,ax=len({cells:r.axis.map(n=>n%N)});const o={};for(const h of['P','N']){const p=at('U301',`DDR_${r.name}_${h}`),d=at('U401',`DDR_${r.name}_${h}`),ya=a[0]['y'+h],yb=b[0]['y'+h];
    const e=(q,t)=>Math.hypot(q.x-t.xv,q.y-t['y'+h]),lg=t=>{const m=Math.abs(t['y'+h]-t.ax)-.11;return m*1.4142+(Math.abs(.0)+Math.max(0,Math.ceil(m*10-1e-9)/10-m))+.2};
    o[h]=G.pkg[`DDR_${r.name}_${h}`]+(e(p,a[0])+e(d,b[0]))*6+(lg(a[0])+lg(b[0])+ax)*PSP[r.main]+2*PV[r.main]}return o}
  const L1=r.leg1??{tr:r.tr,vias:r.vias};let s=pk;for(const t of L1.tr)s+=len(t)*PS[t.l];let pl=0;L1.vias.forEach((v,i)=>{s+=PV[Math.abs(({0:0,1:1,2:2})[L1.tr[i].l]-({0:0,1:1,2:2})[L1.tr[i+1].l])==2?2:(L1.tr[i].l==0||L1.tr[i+1].l==0)?1:2]});return s};
const len=t=>{let s=0;for(let i=1;i<t.cells.length;i++)s+=Math.hypot(px(t.cells[i])-px(t.cells[i-1]),py(t.cells[i])-py(t.cells[i-1]));return s};
// ground vias are the last wish: if nothing but them collides, the colliding ones go
if(bad.length){const g=R.filter(r=>r.kind=='gv'&&over(r));for(const r of g){apply(r,-1);r.vias=[]}bad=R.filter(r=>r.fail||over(r)).map(r=>[r.name,r.fail?'FAIL'+r.fail:over(r)]);if(num('v',1))console.log('dropped ground vias',g.length,'left',bad.length)}
if(bad.length&&bad.length<=num('salv',9)&&num('improve',0)>0){takeOut();bad=[]}
// ---- clean up: every net once more against fixed neighbours, with a price on bends and on running closer than needed
if(!bad.length&&num('polish',3)>0){const t1=Date.now(),SP=num('soft',.35),BP=[0,num('b45',.25),num('b90',1.2)],nd0=C.length;
 const softOf={};for(let k=0;k<nd0;k++){if(C[k].z>1){softOf[k]=k;continue}const c={...C[k],soft:num('softd',.1),occ:new Int16Array(N),mk:new Int32Array(N)};softOf[k]=C.length;C.push(c)}
 tables();for(const k of C){k.occ.fill(0);k.mk.fill(0)}occV.fill(0);occB.fill(0);for(const r of R)apply(r,1);
 const M=3*N*9,D=new Float32Array(M),S2=new Int32Array(M),Pv=new Int32Array(M),Cl=new Int32Array(M);let q2=0;
 const ang=(a,b)=>{const u=DIR[a],v=DIR[b],d=u[0]*v[0]+u[1]*v[1],n=Math.hypot(...u)*Math.hypot(...v),c=d/n;return c>.9?0:c>.6?1:c>-.1?2:3};const AN=DIR.map((_,a)=>DIR.map((_,b)=>ang(a,b)));
 // srcs [[node,dir]], goal node; opt.end: allowed last directions
 const run=(r,srcs,goal,opt)=>{const av=opt.av?.map(v=>[v%NX,(v/NX)|0]),clash=c=>av&&av.some(v=>{const a=v[0]-c%NX,b=v[1]-((c/NX)|0);return(a||b)&&a*a+b*b<25});q2++;hn=0;const g=goal%N,ti=g%NX,tj=(g/NX)|0,h=c=>{const a=Math.abs(c%NX-ti),b=Math.abs(((c/NX)|0)-tj);return Math.max(a,b)+.4142*Math.min(a,b)};
  for(const [n,d] of srcs){const m=n*9+d;D[m]=0;S2[m]=q2;Pv[m]=-1;push(h(n%N),m)}
  while(hn){const m=pop();if(Cl[m]==q2)continue;Cl[m]=q2;const dir=m%9,n=(m/9)|0,l=(n/N)|0,c=n%N,d=D[m],i=c%NX,j=(c/NX)|0;
   if(n==goal&&(!opt.end||opt.end.includes(dir))){const p=[];let a=m;while(a>=0){p.push((a/9)|0);a=Pv[a]}return{path:p.reverse(),d}}
   for(let q=0;q<8;q++){let bend=0;if(dir<8){const a=AN[dir][q];if(a==3||(a==2&&opt.no90))continue;bend=BP[a]}const x=i+DIR[q][0],y=j+DIR[q][1];if(x<0||y<0||x>=NX||y>=NY)continue;const e=y*NX+x,k=r.c[l][zone[e]],K=C[k];
     if(K.occ[e]>0||(K.blk[e]!=-1&&K.blk[e]!=r.id))continue;if(l==0&&opt.l1&&!opt.l1(e))continue;const w=(l*N+e)*9+q;if(Cl[w]==q2)continue;
     if(opt.x0!==undefined&&(X0+x/10>opt.x0+.001||X0+x/10<opt.x1-.001))continue;
     const nd=d+DLEN[q]*LW[l]*(1+(C[softOf[k]].occ[e]>0?SP:0))+bend+(opt.ov?.has(l*N+e)?2:0)+(q>1&&opt.x0!==undefined&&(edge[c]||edge[e])?EP:0);if(S2[w]!=q2||nd<D[w]-1e-6){S2[w]=q2;D[w]=nd;Pv[w]=m;push(nd+h(e),w)}}
   let near2=opt.layers.length>1&&clash(c);if(opt.layers.length>1)for(let a=m,q=0;q<5&&a>=0;q++){const b=Pv[a];if(b>=0&&((b/9)|0)%N==((a/9)|0)%N){near2=true;break}a=b}
   if(!near2&&opt.layers.length>1&&!noVia[c]&&(blkV[c]==-1||blkV[c]==r.id)&&occV[c]==0)for(const L of opt.layers){if(L==l||(opt.viaOK&&!opt.viaOK(l,L,c)))continue;const K=C[r.c[L][zone[c]]];if(K.occ[c]>0||(K.blk[c]!=-1&&K.blk[c]!=r.id))continue;const w=(L*N+c)*9+8;if(Cl[w]==q2)continue;const nd=d+num('viap',14);if(S2[w]!=q2||nd<D[w]-1e-6){S2[w]=q2;D[w]=nd;Pv[w]=m;push(nd+h(c),w)}}
  }return null};
 const total=()=>R.reduce((s,r)=>s+r.tr.reduce((a,t)=>a+t.cells.length,0),0);
 const cleanNet=r=>{if(r.fail)return true;apply(r,-1);const keep={tr:r.tr,vias:r.vias,axis:r.axis,axis2:r.axis2,leg1:r.leg1,leg2:r.leg2};let ok=true;
   if(r.kind=='pair'){const t=run(r,[[r.axis[0],1]],r.axis.at(-1),{layers:[r.main],x0:px(r.axis[0]%N),x1:px(r.axis.at(-1)%N),end:[1,5,7].filter(d=>DIR[d][0]<0).concat([DIR.findIndex(d=>d[0]==-1&&d[1]==1)]),no90:1});if(t){r.tr=r.tr.map(x=>x.axis&&x.cells.length==r.axis.length&&x.l==r.main&&x.cells[0]==r.axis[0]%N?{...x,cells:t.path.map(n=>n%N)}:x);r.axis=t.path}
     if(r.axis2){const u=run(r,[[r.axis2[0],1]],r.axis2.at(-1),{layers:[r.tailL],x0:px(r.axis2[0]%N),x1:px(r.axis2.at(-1)%N),end:[0,1,4,5,6,7].filter(d=>DIR[d][0]<0),no90:1});if(u){r.tr=r.tr.map(x=>x.axis&&x.cells.length==r.axis2.length&&x.l==r.tailL&&x.cells[0]==r.axis2[0]%N?{...x,cells:u.path.map(n=>n%N)}:x);r.axis2=u.path}}}
   else if(r.kind=='sys'){const t=run(r,[[r.axis[0],2]],r.axis.at(-1),{layers:[0],no90:1,end:[2]});if(t){r.tr=r.tr.map(x=>x.axis&&x.cells.length==r.axis.length&&x.cells[0]==r.axis[0]?{...x,cells:t.path}:x);r.axis=t.path}}
   else{const f=ix(r.F.x,r.F.y),d=ix(r.D.x,r.D.y);
    if(r.kind=='byte'){const nF=near(r.F,ZR),nD=near(r.D,ZR),t=run(r,[[f,8]],d,{layers:[0,r.main],l1:c=>nF(c)||nD(c),viaOK:(l,L,c)=>l==0?nF(c):nD(c)});if(t){const s=split(t.path);r.tr=s.tr;r.vias=s.vias}else ok=false}
    else{const t=run(r,[[f,8]],d,{layers:[0,1,2]});if(t){const s=split(t.path);r.tr=s.tr;r.vias=s.vias;r.leg1=s;
      if(r.R){const src=[[d,8]],last=s.tr.at(-1);if(last.l==0&&s.vias.length){const v=s.vias.at(-1);if(Math.hypot(px(v)-r.D.x,py(v)-r.D.y)<1.8)for(const l of[0,1,2])src.push([l*N+v,8])}
       const u=run(r,src,ix(r.R.x,r.R.y),{layers:[0,1,2],av:s.vias,ov:new Set(s.tr.flatMap(t=>t.cells.map(c=>t.l*N+c)))});if(u){const q=split(u.path);r.leg2=q;r.tr=[...r.tr,...q.tr];r.vias=[...r.vias,...q.vias]}else ok=false}}else ok=false}}
   if(!ok)Object.assign(r,keep);apply(r,1);return ok};
 for(let pass=0;pass<num('polish',3);pass++){const L=R.filter(r=>r.kind!='cap'&&r.kind!='plane'&&r.kind!='aux'&&r.kind!='gv').map(r=>[r,r.kind=='pair'?-1e3:rnd()]).sort((a,b)=>a[1]-b[1]).map(a=>a[0]);let fails=0;
  for(const r of L)if(!cleanNet(r))fails++;
  if(num('gv',1)){const pk=pres;pres=1e4;const gs=R.filter(r=>r.kind=='gv');for(const r of gs){apply(r,-1);r.tr=[];r.vias=[]}for(const r of gs){routeG(r);if(r.vias.length&&ovV(r,r.vias[0])>0)r.vias=[];apply(r,1)}pres=pk}
  bad=R.filter(r=>(r.fail&&!salvage)||over(r)).map(r=>[r.name,over(r)]);if(num('v',1))console.log('clean up pass',pass+1,'cells',total(),'kept old',fails,'conflicts',bad.length,((Date.now()-t1)/1000).toFixed(0)+'s')}
 // ---- local search: force one bad net to a better way or a larger envelope, repair what it hits, keep the change when the sum of errors falls
 if(!bad.length&&num('improve',0)>0){let T0=num('t0',WARM?.targets?.T0??232),T1=num('t1',WARM?.targets?.T1??226),TCK=Math.max(T0+1.5,T1+1)+56;const HI2=num('hi2',1.5),tEnd=Date.now()+num('improve',0)*1000,tBeg=Date.now();
  const run1=(cells,A,s,c)=>{let cap=0,i=0;const Z=k=>Math.min(zone[cells[k]],zone[cells[k+1]])==2,d=k=>cells[k+1]-cells[k];while(i<cells.length-1){if(!Z(i)){i++;continue}let j=i;while(j+1<cells.length-1&&Z(j+1)&&d(j+1)==d(i))j++;const L=(j-i+1)*Math.hypot(...[d(i)].map(q=>{const a=Math.abs(q)%NX==1||Math.abs(q)==NX-1||Math.abs(q)==NX+1?1:0,b=Math.abs(q)>1?1:0;return[a,b]})[0])/10;
     const bend=k=>k>=0&&k<cells.length-1&&d(k)!=d(i),m=k=>bend(k)?A*.25+s*.5:.15+c*.5,n=Math.floor((L-m(i-1)-m(j+1))/s+1e-6);if(n>0)cap+=n*A-(2*n+2)*c*.586;i=j+1}return Math.max(0,cap)};
  const capa=r=>{if(!r.amp)return 0;if(r.kind=='pair')return run1(r.axis.map(n=>n%N),r.amp,r.main==1?.875:.825,.25);let b=0;for(const t of(r.leg1?.tr??r.tr))b=Math.max(b,run1(t.cells,r.amp,t.l==1?.8:.64,.12));return b};
  const memo=new Map(),dly=r=>{let m=memo.get(r);if(!m||m.tr!==r.tr||m.a!==r.amp||m.ax!==r.axis){m={tr:r.tr,a:r.amp,ax:r.axis,d:delay(r),c:capa(r),x:-1};memo.set(r,m)}return m};
  const val=r=>{if(r.fail)return 1e3;if(r.kind!="pair"&&r.kind!="byte"&&r.kind!="line")return 0;const M=dly(r);if(r.kind=='pair'){if(M.x<0)M.x=[r.axis,r.axis2].reduce((s,a)=>s+(a?a.reduce((q,n,i)=>q+(i&&(edge[n%N]||edge[a[i-1]%N])&&Math.abs(n-a[i-1])!=1?1:0),0):0),0);const d=M.d,m=(d.P+d.N)/2,T=r.name=='DQS0'?T0:r.name=='DQS1'?T1:TCK,ps=PSP[r.main],e=T-m;return Math.min(6,M.x*2)+(e<-.5?-e:Math.max(0,e-M.c*ps)*1.0+Math.max(0,Math.abs(d.P-d.N)-3)*5)}
    if(r.kind=='byte'){const d=M.d,T=r.grp=='byte0'?T0:T1;if(M.x<0){M.x=0;for(const t of r.tr)if(t.l==0){const q=len(t);if(q>2.9)M.x+=2+(q-2.9)*6}}const off=x=>M.x+(x<=4.5?0:.35*(x-4.5)+(x>9?1.5+.8*(x-9):0));if(d>T)return off(d-T);const e=T-2.5-d;return e<=1?M.x:off(2.5+Math.max(0,e-M.c*PS[r.main]))}
    if(r.kind=='line'){let v=0;const d=M.d;if(r.grp=='addr'){if(d>TCK+42)v+=d-TCK-42;v+=Math.max(0,d-TCK-5)*.05;const e=TCK-92-d;if(e>1)v+=Math.max(0,e-M.c*6)}
      if(r.leg2){if(M.x<0){const on=new Set(r.leg1.tr.flatMap(t=>t.cells.map(c=>t.l*N+c)));let ov=0;for(const t of r.leg2.tr)for(const c of t.cells)if(on.has(t.l*N+c))ov++;M.x=Math.max(0,ov-9)*.4+.3*Math.max(0,r.vias.length-4)+Math.max(0,r.leg2.tr.reduce((s,t)=>s+len(t),0)-18)*.2}v+=M.x}return v}return 0};
  const gvs=R.filter(r=>r.kind=='gv'),live=order.filter(r=>r.kind!='gv'),gpos=()=>{const o=[...gfix];for(const q of R)if(q.vias)if(isG(q))for(const w of q.vias)o.push([px(w),py(w)]);else if(q.kind=='cap')for(const w of q.vias.slice(1))o.push([px(w),py(w)]);return o};
  const lones=()=>{const P=gpos();const o=[];for(const r of R)if(/pair|byte|line/.test(r.kind))for(const v of r.vias){const x=px(v),y=py(v);let k=false;for(const p of P)if(Math.hypot(p[0]-x,p[1]-y)<=1.265){k=true;break}if(!k)o.push(r)}return o};
  // the group targets move to where the sum of errors is smallest
  const G0=R.filter(r=>r.grp=='byte0'),G1=R.filter(r=>r.grp=='byte1'),G2=R.filter(r=>r.grp=='addr'||r.name=='CK');
  const target=()=>{const f=(L,set,lo,hi)=>{const o=[];for(let t=lo;t<=hi;t+=1){set(t);let s=0;for(const r of L)s+=val(r);o.push([t,s])}return o};if(R.some(r=>r.fail))return;const a=f(G0,t=>T0=t,num('t0lo',224),num('t0hi',246)),b=f(G1,t=>T1=t,num('t1lo',216),num('t1hi',240)),c=f(G2,t=>TCK=t,276,306);let m=null;
    for(const [x,p] of a)for(const [y,q] of b){const k=Math.max(x+1.5,y+1)+56,w=c.find(z=>z[0]>=k-.01)??c.at(-1),e=p+q+w[1]+.02*(x+y);if(!m||e<m[0])m=[e,x,y,Math.max(k,276)]}[,T0,T1,TCK]=m};
  const cost=()=>{target();let s=0;for(const r of R)s+=val(r);return s+lones().length*3+R.reduce((a,r)=>a+(r.kind=='line'||r.kind=='byte'?r.tr.reduce((q,t)=>q+t.cells.length,0):0),0)*.002};
  let dirty=new Map();const touch=r=>{if(!dirty.has(r))dirty.set(r,{tr:r.tr,vias:r.vias,axis:r.axis,axis2:r.axis2,leg1:r.leg1,leg2:r.leg2,pick:r.pick,tailL:r.tailL,fail:r.fail,ext:r.ext,amp:r.amp,capd:r.capd,capv:r.capv})};
  const redo=r=>{touch(r);apply(r,-1);route(r);apply(r,1)};
  const fixG=hard=>{const pk=pres;if(hard)pres=1e4;for(const g of gvs){const v=g.of.vias?.[g.k],own=g.vias[0];if(v===undefined&&own===undefined)continue;let ok=v!==undefined&&!(own!==undefined&&over(g));if(ok){const x=px(v),y=py(v);const h=(a,b)=>Math.hypot(a-x,b-y)<=GR;ok=own!==undefined?h(px(own),py(own)):false;if(!ok&&own===undefined){for(const p of gpos())if(h(...p)){ok=true;break}}}
     if(ok)continue;touch(g);apply(g,-1);routeG(g);if(hard&&g.vias.length&&ovV(g,g.vias[0])>0)g.vias=[];apply(g,1)}pres=pk};
  const back=()=>{for(const [r,q] of dirty)apply(r,-1);for(const [r,q] of dirty){if(r.amp!=q.amp)setAmp(r,q.amp);Object.assign(r,q)}for(const [r] of dirty)apply(r,1)};
  // a new envelope size appears during the search: block and stamp it like the others
  grown=(K,ki)=>{K.blk=new Int16Array(N);statics([K]);softOf[ki]=ki;tables();for(const q of R){if(q==busy)continue;st++;for(const t of q.tr)if(t.l==K.l)for(const c of t.cells){const a=C[t.cls??clsAt(q,t.l,c)];put(K.occ,K.mk,shape(a.hw+K.hw+gapOf(a,K)).full,c,1)}for(const v of q.vias)put(K.occ,K.mk,shape(K.hw+(big(q,v)?VB:VR)+GAP).full,v,1)}};
  HWT=num('hw',1.3);for(const g of gvs){touch(g)}fixG(true);let cur=cost(),n=0,acc=0,best=cur,rep=Date.now();const start=cur;const why={};console.log('local search from',cur.toFixed(1),R.map(r=>[r.name,val(r)]).filter(a=>a[1]>.3).map(a=>a[0]+':'+a[1].toFixed(0)).join(' '),'lone',lones().map(r=>r.name).join(' '));
  while(Date.now()<tEnd&&cur>num('goal',3)){n++;dirty=new Map();for(let l=0;l<3;l++)hist[l].fill(0);histV.fill(0);
   const w=live.map(r=>[r,r.fail?1e3:/pair|byte|line/.test(r.kind)?val(r)+.12:0]);for(const r of lones())w.find(a=>a[0]==r)[1]+=3;let u=rnd()*w.reduce((s,a)=>s+a[1],0),r=w[0][0];for(const a of w){u-=a[1];if(u<=0&&a[1]>0){r=a[0];break}}
   touch(r);const v=r.fail?0:val(r),d0=r.fail||/plane|aux|cap/.test(r.kind)?999:delay(r),d=typeof d0=='number'?d0:(d0.P+d0.N)/2,S=STEP[r.kind=='pair'?r.name:r.kind]??[0],T=r.grp=='byte0'?T0:r.grp=='byte1'?T1:r.name=='CK'?TCK:TCK-92,short=T-d>1&&capa(r)*(r.kind=='pair'?PSP[r.main]:6.5)<T-2.5-d;let a=r.amp;
   if(short)a=S[Math.min(S.length-1,S.indexOf(r.amp)+1+(rnd()<.3?1:0))];else if(rnd()<.25&&r.amp){a=S[S.indexOf(r.amp)-1]}
   apply(r,-1);if(a!=r.amp)setAmp(r,a);r.crit=v>.3&&!short?[1.3,2,3,5][rnd()*4|0]:1;pres=[.15,.4,.8,1.5][rnd()*4|0];route(r);apply(r,1);const mv=rnd(),kick=mv<.2?live[rnd()*live.length|0]:null;if(kick&&kick!=r)redo(kick);
   const wasOut=dirty.get(r).fail;if(mv>1-(wasOut?.6:num('lns',.18))){ // the whole group around the bad net again, in a new order
     const pa=rnd()<.5?rnd()*.5:0,grp=live.filter(q=>q!=r&&(q.grp==r.grp?(r.grp!='addr'||rnd()<.35):(q.grp=='addr'&&/byte|ck/.test(r.grp)||r.grp=='ck'&&q.grp=='byte0'||q.kind=='plane'&&r.fail)&&rnd()<pa)).map(q=>[q,rnd()]).sort((a,b)=>a[1]-b[1]).map(a=>a[0]);for(const q of grp){touch(q);apply(q,-1);q.tr=[];q.vias=[];apply(q,1)}pres=.3;for(const q of grp){q.crit=1.5;redo(q);q.crit=1;pres=Math.min(2,pres*1.15)}}
   pres=Math.max(pres,num('pr0',2.5));const lost=new Set(live.filter(q=>q.fail&&q!=r&&!q.tr.length&&!dirty.has(q)));let ok=false;for(let k=0;k<num('rep',28);k++){fixG(false);const B=live.filter(q=>(q.fail&&!lost.has(q))||over(q));if((k>9&&B.length>9)||B.length>25)break;if(!B.length&&!gvs.some(g=>over(g))){ok=true;break}
     if(dirty.size>90)break;for(const q of B)for(const t of q.tr)for(const c of t.cells)if(C[t.cls??clsAt(q,t.l,c)].occ[c]>1)hist[t.l][c]+=HI2*.5;for(const q of B)for(const x of q.vias)if(ovV(q,x)>1)histV[x]+=HI2*.3;
     for(const q of B){if(q==r&&k<4&&!r.fail)continue;if(!q.fail&&!over(q))continue;redo(q)}pres=Math.min(pres*num('prg',1.2),num('prm',20))}
   r.crit=1;
   if(!ok){const g=gvs.filter(g=>over(g));for(const x of g){touch(x);apply(x,-1);x.vias=[];apply(x,1)}ok=!live.some(q=>(q.fail&&!lost.has(q))||over(q))}
   if(ok){for(const [q] of [...dirty])if(/pair|byte|line/.test(q.kind))cleanNet(q);fixG(true);const c=cost(),tmp=num('temp',1.5)*(1-(Date.now()-tBeg)/(tEnd-tBeg));if(c<=cur-Math.log(1-rnd())*tmp*.5){cur=c;acc++;if(c<best)best=c}else back()}else back();
   if(num('v',1)&&Date.now()-rep>15000){rep=Date.now();console.log('  trial',n,'kept',acc,'error',cur.toFixed(1),R.map(r=>[r.name,val(r)]).filter(a=>a[1]>.3).map(a=>a[0]+':'+a[1].toFixed(0)).join(' '),'lone',lones().length)}}
  bad=R.filter(r=>r.fail||over(r)).map(r=>[r.name,over(r)]);cost();out_t={T0,T1,TCK};lastErr=cur;console.log('local search',n,'trials, kept',acc,', targets',T0,T1,TCK,', error',start.toFixed(1),'to',cur.toFixed(1),R.map(r=>[r.name,val(r)]).filter(a=>a[1]>.3).map(a=>a[0]+':'+a[1].toFixed(1)).join(' '),'lone',lones().map(r=>r.name).join(' '),'conflicts',bad.length)}
 for(const r of R)if(r.amp)env[r.name]=r.amp;else delete env[r.name]}
// who meets whom: for every conflict the place and the other net
if(bad.length)for(const [n] of bad){const r=R.find(r=>r.name==n),o={};if(r.fail)continue;const hit=(l,c,R0)=>{for(const q of R)if(q!=r){for(const t of q.tr)if(t.l==l)for(const e of t.cells)if(Math.hypot(px(e)-px(c),py(e)-py(c))<R0){(o[q.name]??=[]).push(`L${[1,3,6][l]}(${px(c)},${py(c)})`);break}for(const e of q.vias)if(Math.hypot(px(e)-px(c),py(e)-py(c))<R0+.17){(o[q.name]??=[]).push(`via(${px(e)},${py(e)}) L${[1,3,6][l]}(${px(c)},${py(c)})`);break}}};
 for(const t of r.tr)for(const c of t.cells){const k=C[t.cls??clsAt(r,t.l,c)];if(k.occ[c]>1)hit(t.l,c,k.hw+.15+.03)}for(const v of r.vias)if(ovV(r,v)>1)for(const l of[0,1,2])hit(l,v,.4);
 if(A.dbg)console.log('  meets',n,Object.entries(o).map(([k,v])=>k+' '+v.length+'x '+v[0]).join('; '))}
const segs=cells=>{const o=[];let i=0;const P=c=>[px(c),py(c)];while(i<cells.length-1){const d=cells[i+1]-cells[i];let j=i+1;while(j<cells.length-1&&cells[j+1]-cells[j]==d)j++;o.push([...P(cells[i]),...P(cells[j])]);i=j}return o};
if(!bad.some(b=>/FAIL/.test(b[1])))for(const g of['byte0','byte1','ck','addr'])console.log('ps',g,R.filter(r=>r.grp==g&&!r.fail).map(r=>{const d=delay(r);return[r.name,typeof d=='number'?d:Math.max(d.P,d.N),d]}).sort((a,b)=>a[1]-b[1]).map(([n,v,d])=>n+':'+(typeof d=='number'?d.toFixed(0):d.P.toFixed(0)+'/'+d.N.toFixed(0))).join(' '));
{const gs=[...gfix,...R.filter(r=>isG(r)).flatMap(r=>r.vias.map(v=>[px(v),py(v)])),...R.filter(r=>r.kind=='cap').flatMap(r=>r.vias.slice(1).map(v=>[px(v),py(v)]))],sg=R.filter(r=>/pair|byte|line/.test(r.kind)).flatMap(r=>r.vias.map(v=>[r.name,px(v),py(v)])),lone=sg.filter(v=>!gs.some(g=>Math.hypot(g[0]-v[1],g[1]-v[2])<=1.27));console.log('signal vias',sg.length,'without ground via',lone.length)}
const st1=t=>({l:t.l,cells:t.cells,leg:t.leg,axis:t.axis,capb:t.capb,halo:t.halo,n:t.cls!==undefined?1:undefined}),st2=p=>[{...p[0],L1:p[0].L1.map(st1),legs:p[0].legs.map(g=>({...g,tr:g.tr.map(st1)}))},{...p[1],tr:p[1].tr.map(st1)}];
const state=R.some(r=>over(r))?undefined:Object.fromEntries(R.map(r=>[r.name,{tr:r.tr.map(st1),capd:r.capd,capv:r.capv,ext:r.ext,vias:r.vias,axis:r.axis,axis2:r.axis2,tailL:r.tailL,pick:r.pick?.map(st2),leg1:r.leg1?{a:r.leg1.tr.length,b:r.leg1.vias.length}:undefined}]));
const out={targets:out_t,err:lastErr,state,critv:crit,args:A,delays:Object.fromEntries(R.filter(r=>/byte|ck|addr/.test(r.grp)&&!r.fail).map(r=>[r.name,delay(r)])),X0,Y0,NX,NY,cx,dy,unresolved:bad,env,fixed,
 nets:R.map(r=>({name:r.name,big:r.vias.map(v=>big(r,v)),own:r.own,grp:r.grp,kind:r.kind,main:r.main,fail:r.fail,capd:r.capd,capv:r.capv,tr:r.tr.filter(t=>!t.halo&&!t.capb).map(t=>({l:t.l,leg:t.leg,axis:t.axis,pts:t.cells.map(c=>[px(c),py(c)])})),vias:r.vias.map(c=>[px(c),py(c)]),
  n1:r.leg1?r.leg1.tr.length:undefined,nv1:r.leg1?r.leg1.vias.length:undefined,axis:r.axis?.map(n=>[(n/N)|0,px(n%N),py(n%N)]),axis2:r.axis2?.map(n=>[(n/N)|0,px(n%N),py(n%N)]),
  pick:r.pick?.map(p=>({xv:p[0].xv,yP:p[0].yP,yN:p[0].yN,ax:p[0].ax,gx:p[1].gx})),xc:r.xc,pad:r.p?`${r.p.ref}.${r.p.num}`:undefined}))};
fs.writeFileSync(process.argv[2],JSON.stringify(out));
console.log(JSON.stringify(A),'unresolved',bad.length,bad.map(b=>b.join(':')).join(' '),((Date.now()-t0)/1000).toFixed(0)+'s','iterations',it+1);
for(const g of['byte0','byte1','ck','addr']){const q=R.filter(r=>r.grp==g);console.log(g,q.map(r=>{const T=r.leg1?r.leg1.tr:r.tr;return `${r.name}:${T.reduce((s,t)=>s+(r.kind=='pair'?(t.axis&&t.l==r.main&&!(r.axis2&&t.cells==0)?len(t):0):len(t)),0).toFixed(1)}/${r.leg1?r.leg1.vias.length:r.vias.length}${r.kind=='line'?'L'+[1,3,6][T.reduce((a,b)=>len(b)>len(a)?b:a).l]:''}`}).join(' '))}
