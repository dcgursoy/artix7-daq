// Adds VREF_DDR to a finished plan: joins U402.6, C408, both memory VREF balls and the three VREF vias under U301.
// Everything already in the plan stays where it is. 0.5 mm to all other copper outside the rooms of U301 and U401, 0.10 mm inside them.
// usage: node vref.mjs plan_in.txt plan_out.txt
import fs from 'fs'; import path from 'path'; import {fileURLToPath} from 'url';
const HERE=path.dirname(fileURLToPath(import.meta.url)),G=JSON.parse(fs.readFileSync(path.join(HERE,'geo.json'))),lines=fs.readFileSync(process.argv[2],'utf8').trimEnd().split('\n').filter(l=>!/,vref$|,vrefvia$/.test(l));
const NET='VREF_DDR',cx=G.cx,dy=G.dy,LN=['L1','L3','L6'],X0=-40,X1=1,Y0=-16,Y1=9,S=10,NX=(X1-X0)*S+1,NY=(Y1-Y0)*S+1,N=NX*NY,px=c=>X0+(c%NX)/S,py=c=>Y0+((c/NX)|0)/S,ix=(x,y)=>Math.round((y-Y0)*S)*NX+Math.round((x-X0)*S);
const inR=(x,y,m)=>(Math.abs(x)<=9.7-m&&Math.abs(y)<=9.7-m)||(Math.abs(x-cx)<=5.37-m&&Math.abs(y-dy)<=8.17-m);
const T=[],V=[],place={}; for(const l of lines){const f=l.split(',');if(f[0]=='T')T.push({n:f[1],l:LN.indexOf(f[2]),a:[+f[3],+f[4]],b:[+f[5],+f[6]],w:+f[7]});else if(f[0]=='V')V.push({n:f[1],x:+f[2],y:+f[3],d:+f[4]});else if(f[0]=='A')V.push({n:f[1],x:+f[2],y:+f[3],d:.45});else if(f[0]=='P')place[f[1]]=f}
// places other blocks need near VREF_DDR: the via of C303.2 (+1V0) on its outer side at the dog bone of ball J6, with its L6 stub
const RESERVE={vias:JSON.parse(fs.readFileSync(path.join(HERE,'placement.json'))).reserve.map(r=>[r.net,r.x,r.y,.45]),tracks:[['+1V0','L6',-3,0,-3,-0.8,.25]]};for(const [n,x,y,d] of RESERVE.vias)V.push({n,x,y,d});for(const [n,l,x1,y1,x2,y2,w] of RESERVE.tracks)T.push({n,l:LN.indexOf(l),a:[x1,y1],b:[x2,y2],w});
for(const [n,l,x1,y1,x2,y2,w] of G.foreign.tracks)T.push({n,l:LN.indexOf(l),a:[x1,y1],b:[x2,y2],w});for(const [n,x,y,d] of G.foreign.vias)V.push({n,x,y,d});
const pads=G.pads.filter(p=>!/^C34[234]$/.test(p.ref));for(const r of['C342','C343','C344']){const f=place[r],X=+f[3],Y=+f[4],[dx,d]={0:[1,0],90:[0,1],180:[-1,0],270:[0,-1]}[+f[5]];for(const [n,k] of[[NET,1],['GND',-1]])pads.push({ref:r,x:X+k*.425*dx,y:Y+k*.425*d,w:dx?.45:.55,h:dx?.55:.45,round:false,net:n,layer:'L6'})}
// free distance to foreign copper per cell and layer
const free=[0,1,2].map(()=>new Float32Array(N).fill(9)),R=1.3;const seg=(x,y,a,b)=>{const ex=b[0]-a[0],ey=b[1]-a[1],L=ex*ex+ey*ey,t=L?Math.max(0,Math.min(1,((x-a[0])*ex+(y-a[1])*ey)/L)):0;return Math.hypot(x-a[0]-t*ex,y-a[1]-t*ey)};
const paint=(l,x0,y0,x1,y1,f)=>{for(let j=Math.max(0,Math.floor((y0-R-Y0)*S));j<=Math.min(NY-1,Math.ceil((y1+R-Y0)*S));j++)for(let i=Math.max(0,Math.floor((x0-R-X0)*S));i<=Math.min(NX-1,Math.ceil((x1+R-X0)*S));i++){const c=j*NX+i,d=f(px(c),py(c));if(d<free[l][c])free[l][c]=d}};
for(const t of T)if(t.n!=NET)paint(t.l,Math.min(t.a[0],t.b[0]),Math.min(t.a[1],t.b[1]),Math.max(t.a[0],t.b[0]),Math.max(t.a[1],t.b[1]),(x,y)=>seg(x,y,t.a,t.b)-t.w/2);
for(const v of V)if(v.n!=NET)for(const l of[0,1,2])paint(l,v.x,v.y,v.x,v.y,(x,y)=>Math.hypot(x-v.x,y-v.y)-v.d/2);
const OWN=/^(C342|C343|C344|C408|C409|C410|TP402|U301|U401|U402)$/,padD=p=>(x,y)=>p.round?Math.hypot(x-p.x,y-p.y)-p.w/2:Math.hypot(Math.max(0,Math.abs(x-p.x)-p.w/2),Math.max(0,Math.abs(y-p.y)-p.h/2));
const noPad=new Uint8Array(N);for(const p of pads){const l=p.layer=='L6'?2:0,D=padD(p),own=OWN.test(p.ref);if(p.net!=NET)paint(l,p.x-p.w/2,p.y-p.h/2,p.x+p.w/2,p.y+p.h/2,(x,y)=>D(x,y)+(own&&!inR(x,y,.1)?.3:0));/* 0.2 mm to pads of its own parts */
  for(let j=-12;j<=12;j++)for(let i=-12;i<=12;i++){const x=p.x+i/10,y=p.y+j/10;if(x>X0&&x<X1&&y>Y0&&y<Y1){const c=ix(x,y);if(D(px(c),py(c))<.27)noPad[c]=1}}}
const HW=(x,y)=>inR(x,y,.1)?.05:.075,okT=(l,c)=>{const x=px(c),y=py(c),r=inR(x,y,.1),lim=r?.1:.5;if(l==1&&x>(y<-9.3?-6.9:y<-2.6?-3.2:y<2.7?-3.9:y<4.8?-3.4:1.2))return false;return free[l][c]>=lim+HW(x,y)+.002},okV=c=>{if(noPad[c])return false;const r=inR(px(c),py(c),.23),lim=(r?.1:.5)+.227;return[0,1,2].every(l=>free[l][c]>=lim)};
// what belongs together already
const comp=[];const add=(name,cells)=>comp.push({name,cells:new Set(cells)});const pc=(p,l)=>l*N+ix(p.x,p.y);const tr=T.filter(t=>t.n==NET),vi=V.filter(v=>v.n==NET),pd=pads.filter(p=>p.net==NET);
const items=[...pd.map(p=>({k:`${p.ref}.${p.num??2}`,l:[p.layer=='L6'?2:0],at:(x,y)=>padD(p)(x,y)<=0,pts:[[p.x,p.y]]})),...vi.map(v=>({k:`via ${v.x} ${v.y}`,l:[0,1,2],at:(x,y)=>Math.hypot(x-v.x,y-v.y)<=.225,pts:[[v.x,v.y]]})),...tr.map(t=>({k:'track',l:[t.l],at:(x,y)=>seg(x,y,t.a,t.b)<=t.w/2,pts:[t.a,t.b]}))];
const par=items.map((_,i)=>i),find=i=>par[i]==i?i:par[i]=find(par[i]);for(let i=0;i<items.length;i++)for(let j=0;j<items.length;j++)if(i!=j&&items[i].l.some(l=>items[j].l.includes(l))&&items[i].pts.some(p=>items[j].at(...p)))par[find(i)]=find(j);
const gr={};items.forEach((it,i)=>{(gr[find(i)]??=[]).push(it)});for(const g of Object.values(gr))add(g.map(i=>i.k).filter(k=>k!='track').join('+'),g.flatMap(i=>i.pts.flatMap(p=>i.l.map(l=>l*N+ix(...p)))));
console.log(comp.length,'pieces:',comp.map(c=>c.name).join(' | '));
const DIR=[[1,0],[1,1],[0,1],[-1,1],[-1,0],[-1,-1],[0,-1],[1,-1]],out=[];
function join(src,others){const D=new Float32Array(3*N).fill(1e9),P=new Int32Array(3*N).fill(-1),goal=new Map();others.forEach((c,k)=>c.cells.forEach(n=>goal.set(n,k)));const B=[];const put=(d,n)=>{const k=Math.round(d*10);(B[k]??=[]).push(n)};for(const n of src.cells){D[n]=0;put(0,n)}
  for(let k=0;k<B.length;k++)for(let q=0;q<(B[k]?.length??0);q++){const n=B[k][q],l=(n/N)|0,c=n%N,d=D[n];if(Math.round(d*10)<k)continue;if(goal.has(n)){const p=[];let a=n;while(a>=0){p.push(a);a=P[a]}return{p:p.reverse(),k:goal.get(n)}}
    const go=(m,w)=>{if(d+w<D[m]-1e-4){D[m]=d+w;P[m]=n;put(d+w,m)}};
    for(const [a,b] of DIR){const i=c%NX+a,j=((c/NX)|0)+b;if(i<0||j<0||i>=NX||j>=NY)continue;const e=j*NX+i;if(!okT(l,e)&&!goal.has(l*N+e))continue;const pv=P[n],turn=pv>=0&&((pv/N)|0)==l&&(c-pv%N)!=e-c?.3:0;go(l*N+e,Math.hypot(a,b)+turn)}
    if(okV(c)&&(okT(l,c)))for(let L=0;L<3;L++)if(L!=l&&okT(L,c))go(L*N+c,15)}return null}
let left=comp.slice(),cur=left.splice(left.findIndex(c=>/U402/.test(c.name)),1)[0],fails=[];const layersUsed={};
while(left.length){const r=join(cur,left);if(!r){fails=left.map(c=>c.name);break}const c=left.splice(r.k,1)[0];const seg1=[];let i=0;const p=r.p;while(i<p.length-1){const l=(p[i]/N)|0,L=(p[i+1]/N)|0;if(l!=L){out.push(['V',NET,+px(p[i]%N).toFixed(3),+py(p[i]%N).toFixed(3),.45,.2,'vrefvia'].join());i++;continue}const d=p[i+1]-p[i];const w=HW(px(p[i]%N),py(p[i]%N))==.075&&HW(px(p[i+1]%N),py(p[i+1]%N))==.075?.15:.1;let j=i+1;while(j<p.length-1&&((p[j+1]/N)|0)==l&&p[j+1]-p[j]==d&&(HW(px(p[j]%N),py(p[j]%N))==.075&&HW(px(p[j+1]%N),py(p[j+1]%N))==.075?.15:.1)==w)j++;out.push(['T',NET,LN[l],...[px(p[i]%N),py(p[i]%N),px(p[j]%N),py(p[j]%N)].map(v=>+v.toFixed(3)),w,'vref'].join());i=j}
  for(const n of p)cur.cells.add(n);for(const n of c.cells)cur.cells.add(n);console.log('joined',c.name,(p.length/10).toFixed(1)+' mm')}
fs.writeFileSync(process.argv[3],[...lines,...out].join('\n')+'\n');console.log(fails.length?'NOT JOINED '+fails.join(' | '):'VREF_DDR complete',out.length,'objects');
