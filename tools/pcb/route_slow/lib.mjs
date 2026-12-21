// Shared part of slow.mjs and fanout.mjs: reads the board dump and the copper files, keeps every object as an exact shape and as a
// 0.05 mm distance map per layer, finds what is joined, and holds the maze search.
// Distances: a cell stores how far the nearest and the second nearest net are, so one map serves every width and every net.
import fs from 'fs'; import path from 'path'; import {fileURLToPath} from 'url';
export const HERE=path.dirname(fileURLToPath(import.meta.url)), ROOT=path.resolve(HERE,'../../..'), COPPER=path.join(ROOT,'tools/pcb/copper'), RULES=path.join(ROOT,'tools/pcb/rules');
export const DUMP='C:\\Users\\Public\\altium_mcp\\artix7\\board.psv', SL=['L1','L3','L6'], LI={L1:0,L3:1,L6:2};
export const G=.05, NX=2001, NY=2001, N=NX*NY, Q=.005, FAR=150;             // grid, cells, step of the stored distance, 0.75 mm = far
// zones: 0 open board, 1 the rooms of U301 and U401, 2 round the 0.4 mm pins of U701, where 45 degree tracks have only 0.13 mm between them
export const HW=[.075,.05,.075], GP=[.15,.10,.11];                           // half width of a track and smallest gap in each zone
export const VS={r:.225,h:.1}, VP={r:.3,h:.15};                              // signal via and power via, radius of pad and hole
export const H2H=.25, MASK=.05, EDGE=.3;
export const cx=c=>(c%NX)*G, cy=c=>((c/NX)|0)*G, cell=(x,y)=>Math.round(y/G)*NX+Math.round(x/G), r5=v=>+v.toFixed(5);
export const args=()=>Object.fromEntries(process.argv.slice(2).map(s=>{s=s.replace(/^--?/,'');const i=s.indexOf('=');return i<0?[s,'1']:[s.slice(0,i),s.slice(i+1)]}));

// ---------------------------------------------------------------- shapes: points with a radius, closed when it is an area
const ptSeg=(x,y,a,b,c,d)=>{const u=c-a,v=d-b,L=u*u+v*v;let t=L?((x-a)*u+(y-b)*v)/L:0;t=t<0?0:t>1?1:t;return Math.hypot(x-a-t*u,y-b-t*v)};
const inside=(v,x,y)=>{let r=false;for(let i=0,j=v.length-2;i<v.length;j=i,i+=2)if((v[i+1]>y)!=(v[j+1]>y)&&x<(v[j]-v[i])*(y-v[i+1])/(v[j+1]-v[i+1])+v[i])r=!r;return r};
export {inside};
export function distPt(s,x,y){const v=s.v;if(v.length==2)return Math.hypot(x-v[0],y-v[1])-s.r;if(s.closed&&inside(v,x,y))return 0;
  let d=1e9;for(let i=0;i<(s.closed?v.length:v.length-2);i+=2){const j=(i+2)%v.length;const e=ptSeg(x,y,v[i],v[i+1],v[j],v[j+1]);if(e<d)d=e}return d-s.r}
const segX=(a,b,c,d,e,f,g,h)=>{const o=(p,q,r,s,t,u)=>Math.sign((r-p)*(u-q)-(s-q)*(t-p));return o(a,b,c,d,e,f)!=o(a,b,c,d,g,h)&&o(e,f,g,h,a,b)!=o(e,f,g,h,c,d)};
const edges=s=>{const v=s.v;if(v.length==2)return[[v[0],v[1],v[0],v[1]]];const o=[];for(let i=0;i<(s.closed?v.length:v.length-2);i+=2){const j=(i+2)%v.length;o.push([v[i],v[i+1],v[j],v[j+1]])}return o};
export function distSS(a,b){if(a.closed&&inside(a.v,b.v[0],b.v[1])||b.closed&&inside(b.v,a.v[0],a.v[1]))return -1;let d=1e9;
  for(const p of edges(a))for(const q of edges(b)){if(segX(...p,...q))return -a.r-b.r;d=Math.min(d,ptSeg(p[0],p[1],...q),ptSeg(p[2],p[3],...q),ptSeg(q[0],q[1],...p),ptSeg(q[2],q[3],...p))}return d-a.r-b.r}
const bbox=s=>{let a=1e9,b=1e9,c=-1e9,d=-1e9;for(let i=0;i<s.v.length;i+=2){a=Math.min(a,s.v[i]);c=Math.max(c,s.v[i]);b=Math.min(b,s.v[i+1]);d=Math.max(d,s.v[i+1])}return[a-s.r,b-s.r,c+s.r,d+s.r]};
export const mkTrack=(net,l,x1,y1,x2,y2,w,src='')=>({kind:'track',net,lay:1<<l,l,v:[x1,y1,x2,y2],r:w/2,w,src});
export const mkVia=(net,x,y,t=VS,src='')=>({kind:'via',net,lay:7,v:[x,y],r:t.r,x,y,hole:t.h*2,src});

// ---------------------------------------------------------------- reading
const pts=s=>s.split(';').filter(p=>p.includes(',')).map(p=>p.split(',').slice(0,2).map(Number));
const rowsOf=f=>fs.readFileSync(f,'utf8').replace(/^\uFEFF/,'').split(/\r?\n/).filter(l=>l&&!l.startsWith('#')).map(l=>{const r=l.split('|');while(r.length<15)r.push('');return r});
const arcV=(x,y,r,a,b)=>{if(b<=a)b+=360;const n=Math.max(2,Math.ceil((b-a)/6)),o=[];for(let i=0;i<=n;i++){const t=(a+(b-a)*i/n)*Math.PI/180;o.push(x+r*Math.cos(t),y+r*Math.sin(t))}return o};
export function load({dump=DUMP,files,skip=[],dir=COPPER,move=''}={}){
  const B={shapes:[],pads:[],polys:[],cutouts:[],nets:new Set(),comps:{},cls:{},files:[],rooms:[],clkRooms:[],l4:{},outline:[]};
  for(const l of fs.readFileSync(path.join(RULES,'classes.txt'),'utf8').split(/\r?\n/)){const f=l.split('|');if(f[0]=='N')for(const n of f[2].split(/\s+/).filter(Boolean))(B.cls[n]??=new Set).add(f[1])}
  for(const l of fs.readFileSync(path.join(RULES,'rooms.txt'),'utf8').split(/\r?\n/)){const f=l.split('|');if(/U301|U401/.test(f[1]??''))B.rooms.push(f.slice(2,6).map(Number));else if(f.length>5)B.clkRooms.push(f.slice(2,6).map(Number))}
  // the layers a net may use, from the layer rules in rules.txt, last rule wins
  const lay=fs.readFileSync(path.join(RULES,'rules.txt'),'utf8').split(/\r?\n/).map(l=>l.split('|')).filter(f=>f[2]=='layers'&&!/Is[A-Z]|InComponent|WithinRoom|HasFootprint|OnLayer/.test(f[3])).map(f=>[new Function('InNetClass','InNet','All','return '+f[3].replace(/\bAnd\b/gi,'&&').replace(/\bOr\b/gi,'||').replace(/\bNot\b/gi,'!')),f.slice(6,12).map(Number)]);
  B.layers=n=>{let o=[1,0,1,0,0,1];for(const [q,v] of lay)if(q(c=>B.cls[n]?.has(c)??false,m=>m==n,true))o=v;return[0,2,5].map((k,i)=>o[k]?i:-1).filter(i=>i>=0)};
  const D=rowsOf(dump); if(D.at(-1)[0]!='end')throw Error(dump+' is not complete, run dump_board.pas again');
  files??=fs.readdirSync(dir).filter(f=>f.endsWith('.psv')).map(f=>path.join(dir,f)); files=files.filter(f=>!skip.includes(path.basename(f,'.psv'))); B.files=files.map(f=>path.basename(f,'.psv'));
  const C=files.flatMap(f=>rowsOf(f).map(r=>[path.basename(f,'.psv'),r])), mv={};
  for(const r of D)if(r[0]=='comp')B.comps[r[3]]={x:+r[5],y:+r[6],rot:+r[11],lay:r[1],fp:r[4]};
  // move=R301@x,y[,rot];... from the command line, as if a copper file had these move rows (new centre, rotation kept unless given)
  for(const s of move.split(';').filter(Boolean)){const [r,p]=s.split('@'),[x,y,a]=p.split(',').map(Number),c=B.comps[r];if(!c)throw Error('no part '+r);C.push(['cmd',['move',c.lay=='L6'?'bottom':'top','',r,'',String(x),String(y),'','','','',String(a??c.rot),'','','']])}
  for(const [,r] of C)if(r[0]=='move'&&B.comps[r[3]]){const c=B.comps[r[3]];mv[r[3]]={ox:c.x,oy:c.y,x:+r[5],y:+r[6],d:(+r[11]||0)-c.rot};Object.assign(c,{x:+r[5],y:+r[6],rot:+r[11]||0})}
  const add=s=>{s.id=B.shapes.length;s.b=bbox(s);B.shapes.push(s);return s}; const keep={};
  for(const r of D){
    if(r[0]=='net')B.nets.add(r[2]);
    else if(r[0]=='outline'){for(const p of r[14].split(';').filter(Boolean).map(p=>p.split(',').map(Number)))B.outline.push(p[0],p[1])}
    else if(r[0]=='region'&&r[12]=='1')keep[r[4]]=1;
    else if(r[0]=='contour'&&keep[r[4]])add({kind:'keepout',net:'',lay:7,v:pts(r[14]).flat(),r:0,closed:true});
    else if(r[0]=='pad'&&(r[1]=='ALL'||r[1] in LI)){let x=+r[5],y=+r[6],rot=+r[11];const w=+r[9],h=+r[10],m=mv[r[3]],e=r[14].split(';');
      if(m){const t=m.d*Math.PI/180,a=x-m.ox,b=y-m.oy;x=r5(m.x+a*Math.cos(t)-b*Math.sin(t));y=r5(m.y+a*Math.sin(t)+b*Math.cos(t));rot+=m.d}
      if(!(w>0&&h>0))continue; const t=rot*Math.PI/180,co=Math.cos(t),si=Math.sin(t),at=(a,b)=>[x+a*co-b*si,y+a*si+b*co],all=r[1]=='ALL';
      const s={kind:'pad',net:r[2],ref:r[3],pin:r[4],lay:all?7:1<<LI[r[1]],l:all?0:LI[r[1]],x,y,w,h,rot,hole:+r[12]||0,smd:!all,plated:+r[12]>0&&e[4]!='0'};
      if(+r[13]==1){const R=Math.min(w,h)/2,k=Math.abs(w-h)/2;s.r=R;s.v=k<1e-6?[x,y]:w>h?[...at(-k,0),...at(k,0)]:[...at(0,-k),...at(0,k)]}
      else{s.r=0;s.closed=true;s.v=[at(-w/2,-h/2),at(w/2,-h/2),at(w/2,h/2),at(-w/2,h/2)].flat()}
      if(s.hole&&+e[6]>+r[12]){const k=(+e[6]-r[12])/2,q=t+(+e[7]||0)*Math.PI/180;s.slot=[x-k*Math.cos(q),y-k*Math.sin(q),x+k*Math.cos(q),y+k*Math.sin(q)]}
      s.pn=s.ref+'.'+s.pin; add(s); B.pads.push(s)}}
  for(const [src,r] of C){const [k,l,net]=r,v=r.slice(5).map(Number);
    if(k=='track'&&l in LI)add(mkTrack(net,LI[l],v[0],v[1],v[2],v[3],v[4],src));
    else if(k=='arc'&&l in LI)add({kind:'track',net,lay:1<<LI[l],l:LI[l],v:arcV(v[0],v[1],v[5],v[2],v[3]),r:v[4]/2,w:v[4],src});
    else if(k=='via')add({kind:'via',net,lay:7,v:[v[0],v[1]],r:v[4]/2,x:v[0],y:v[1],hole:v[7],src});
    else if(k=='poly')B.polys.push({l,net,name:r[4],prio:+r[9]||1,v:pts(r[14]).flat(),src});
    else if(k=='cutout')B.cutouts.push({l,name:r[4],v:pts(r[14]).flat(),src})}
  B.polys.sort((a,b)=>a.prio-b.prio);
  if(!B.outline.length||B.outline.length<8)B.outline=[0,0,100,0,100,100,0,100];
  // arcs of the outline are left out: the corners are cut by a chord there, which only keeps copper a little further away
  add({kind:'edge',net:'',lay:7,v:[...B.outline,B.outline[0],B.outline[1]],r:EDGE-GP[0]});
  for(const c of B.cutouts)if(/^FID/.test(c.name)&&(c.l in LI||c.l=='ALL'))add({kind:'keepout',net:'',lay:c.l=='ALL'?7:1<<LI[c.l],v:c.v,r:-.1,closed:true});
  const l4=B.polys.filter(p=>p.l=='L4'&&p.net!='GND'); if(l4.length)for(const p of l4)(B.l4[p.net]??=[]).push(p.v);
  else for(const [n,p] of Object.entries(JSON.parse(fs.readFileSync(path.join(ROOT,'docs/layout/l4_regions.json'))).regions))B.l4[n]=[p.flat()];
  B.is=(n,c)=>B.cls[n]?.has(c)??false; B.supply=n=>B.is(n,'PWR_HIGH')||B.is(n,'PWR_LOW')||n=='GND';
  B.netId={'':-1}; let i=1; for(const n of [...B.nets].sort())B.netId[n]=i++; for(const s of B.shapes)if(!(s.net in B.netId))B.netId[s.net]=i++;
  return B}

// how far a via centre lies inside the L4 shape of its own rail. Ground is on L2 and L5 everywhere
export function inPlane(B,net,x,y){if(net=='GND')return 9;let best=-9;for(const v of B.l4[net]??[])if(inside(v,x,y))best=Math.max(best,distPt({v:[...v,v[0],v[1]],r:0},x,y));return best}
export const hasPlane=(B,net)=>net=='GND'||!!B.l4[net];
// the L4 shape of a rail as it pours: the outline less the clearance round every via and hole of another net (0.10 mm in the rooms of
// U301 and U401, 0.20 elsewhere). Returns the piece number of each cell (0 = no copper) and the number of the largest piece
export function l4Pieces(B,M,net){const lab=new Int32Array(N),out=new Uint8Array(N);let cells=[];for(const v of B.l4[net]??[])scan(v,c=>{lab[c]=-1;cells.push(c)});
  for(const s of B.shapes){if(s.net==net||!(s.kind=='via'||s.plated))continue;const x=s.x??s.v[0],y=s.y??s.v[1],r=(s.kind=='via'?s.r:Math.max(s.w,s.h)/2)+(M.room[cell(x,y)]==1?.1:.2),m=Math.ceil(r/G);
    for(let j=-m;j<=m;j++)for(let i=-m;i<=m;i++)if(Math.hypot(i,j)*G<r){const c=cell(x,y)+j*NX+i;if(c>=0&&c<N&&lab[c]==-1)lab[c]=0}}
  let n=0,best=0,bn=0;for(const c0 of cells){if(lab[c0]!=-1)continue;n++;let k=0;const st=[c0];lab[c0]=n;while(st.length){const e=st.pop();k++;for(const d of [1,-1,NX,-NX])if(lab[e+d]==-1){lab[e+d]=n;st.push(e+d)}}if(k>bn){bn=k;best=n}}
  return{lab,main:best}}

// ---------------------------------------------------------------- distance maps
const scan=(v,f)=>{let y0=1e9,y1=-1e9;for(let i=1;i<v.length;i+=2){y0=Math.min(y0,v[i]);y1=Math.max(y1,v[i])}
  for(let j=Math.max(0,Math.ceil(y0/G-1e-6));j<=Math.min(NY-1,Math.floor(y1/G+1e-6));j++){const y=j*G+1e-7,X=[];for(let i=0,k=v.length-2;i<v.length;k=i,i+=2)if((v[i+1]>y)!=(v[k+1]>y))X.push((v[k]-v[i])*(y-v[i+1])/(v[k+1]-v[i+1])+v[i]);X.sort((a,b)=>a-b);
    for(let q=0;q+1<X.length;q+=2)for(let a=Math.max(0,Math.ceil(X[q]/G-1e-6)),e=Math.min(NX-1,Math.floor(X[q+1]/G+1e-6));a<=e;a++)f(j*NX+a)}};
export {scan};
export class Maps{
  constructor(B,{noisy=false,quiet=false,strict=false,vref=false,qx=.35,fine=['U701']}={}){this.B=B;this.noisy=noisy;this.quiet=quiet;this.strict=strict;this.vref=vref;this.qx=qx;this.room=new Uint8Array(N);
    for(const [a,b,c,d] of B.rooms)for(let j=Math.ceil((b+.25)/G);j<=(d-.25)/G;j++)for(let i=Math.ceil((a+.25)/G);i<=(c-.25)/G;i++)this.room[j*NX+i]=1;
    for(const r of fine)for(const p of B.pads)if(p.ref==r&&Math.min(p.w,p.h)<.3){const b=p.b;for(let j=Math.ceil((b[1]-.8)/G);j<=(b[3]+.8)/G;j++)for(let i=Math.ceil((b[0]-.8)/G);i<=(b[2]+.8)/G;i++)if(!this.room[j*NX+i])this.room[j*NX+i]=2}
    this.d1=SL.map(()=>new Uint8Array(N).fill(FAR));this.d2=SL.map(()=>new Uint8Array(N).fill(FAR));this.n1=SL.map(()=>new Int16Array(N));
    this.hol=new Uint8Array(N).fill(FAR);this.smd=new Uint8Array(N).fill(FAR);
    this.grid=Array.from({length:101*101},()=>[]);
    for(const s of B.shapes)this.stamp(s)}
  // clearance beyond the 0.15 mm of the open area that the rules ask of this object, for a plain net
  extra(s){const B=this.B,n=s.net,cu=s.kind!='pad';if(s.kind=='edge'||s.kind=='keepout')return 0;
    if(B.is(n,'GRP_ADC_CLK'))return .85;if(n=='VREF_DDR')/* pins of U402 are 0.5 mm apart, and ADQ_Clr_VREF_U402 */return this.vref||s.ref=='U402'&&!this.strict?.05:.35;
    if(cu&&this.quiet&&B.is(n,'NOISY'))return this.qx;
    if(cu&&this.noisy&&B.is(n,'ANALOG'))return .85;if(cu&&this.noisy&&B.is(n,'QUIET'))return .35;
    return cu&&(B.is(n,'PWR_HIGH')||B.is(n,'SW_NODE'))?.05:0}
  stamp(s){const id=this.B.netId[s.net]??-1,x=this.extra(s),ex=Math.round(x/Q),R=FAR*Q,b=s.b??bbox(s),{room}=this;s.b=b;
    for(let j=Math.max(0,Math.floor(b[1]));j<=Math.min(100,b[3]);j++)for(let i=Math.max(0,Math.floor(b[0]));i<=Math.min(100,b[2]);i++)this.grid[j*101+i].push(s);
    const m=R+x,i0=Math.max(0,Math.ceil((b[0]-m)/G)),i1=Math.min(NX-1,Math.floor((b[2]+m)/G)),j0=Math.max(0,Math.ceil((b[1]-m)/G)),j1=Math.min(NY-1,Math.floor((b[3]+m)/G));
    const v=s.v,cap=v.length<=4&&!s.closed,ax=v[0],ay=v[1],bx=v[2]??v[0],by=v[3]??v[1],sr=s.r; const L=SL.map((_,l)=>l).filter(l=>s.lay>>l&1);
    // a long outline is stamped edge by edge, or its box would be the whole board
    if(v.length>12&&!s.closed){for(let i=0;i+3<v.length;i+=2){const t={...s,v:v.slice(i,i+4)};t.b=null;const g=this.grid;this.grid=null;this.grid=Array.from({length:0});this._cells(t,id,ex,x,L);this.grid=g}return}
    this._cells(s,id,ex,x,L);
    if(s.hole){const h=s.slot?{v:s.slot,r:s.hole/2}:{v:[s.x,s.y],r:s.hole/2};this._min(this.hol,h)}
    if(s.smd)this._min(this.smd,s)}
  _box(s,m){const b=bbox(s);return[Math.max(0,Math.ceil((b[0]-m)/G)),Math.min(NX-1,Math.floor((b[2]+m)/G)),Math.max(0,Math.ceil((b[1]-m)/G)),Math.min(NY-1,Math.floor((b[3]+m)/G))]}
  _min(M,s){const[i0,i1,j0,j1]=this._box(s,FAR*Q);for(let j=j0;j<=j1;j++)for(let i=i0;i<=i1;i++){let q=distPt(s,i*G,j*G)/Q+1e-3;q=q<0?0:q>FAR?FAR:q|0;const c=j*NX+i;if(q<M[c])M[c]=q}}
  _cells(s,id,ex,x,L){const[i0,i1,j0,j1]=this._box(s,FAR*Q+x),{room}=this,v=s.v,cap=v.length<=4&&!s.closed,ax=v[0],ay=v[1],ux=(v[2]??v[0])-ax,uy=(v[3]??v[1])-ay,LL=ux*ux+uy*uy;
    for(let j=j0;j<=j1;j++){const y=j*G;for(let i=i0;i<=i1;i++){const px=i*G;let d;
      if(cap){let t=LL?((px-ax)*ux+(y-ay)*uy)/LL:0;t=t<0?0:t>1?1:t;const a=px-ax-t*ux,b=y-ay-t*uy;d=Math.sqrt(a*a+b*b)-s.r}else d=distPt(s,px,y);
      const c=j*NX+i;let q=(d/Q+1e-3)|0;if(d<0)q=0;if(ex&&room[c]!=1)q-=ex+(room[c]?10:0);if(q>=FAR)continue;if(q<0)q=0;
      for(const l of L){const A=this.d1[l],n=this.n1[l];if(n[c]==id&&id>0){if(q<A[c])A[c]=q}else if(q<A[c]){this.d2[l][c]=A[c];A[c]=q;n[c]=id}else if(q<this.d2[l][c])this.d2[l][c]=q}}}}
  // free distance round a cell for this net
  free(l,c,id){return(this.n1[l][c]==id?this.d2[l][c]:this.d1[l][c])*Q}
  add(s){s.id=this.B.shapes.length;this.B.shapes.push(s);if(!(s.net in this.B.netId))throw Error('net '+s.net);this.stamp(s);return s}
  near(b,m){const o=new Set;for(let j=Math.max(0,Math.floor(b[1]-m));j<=Math.min(100,b[3]+m);j++)for(let i=Math.max(0,Math.floor(b[0]-m));i<=Math.min(100,b[2]+m);i++)for(const s of this.grid[j*101+i])o.add(s);return o}
  // exact test of a new object against everything on the board, with the gap of the zone and the extra of the rules
  clash(s,own=0){const b=s.b??(s.b=bbox(s)),wh=this.B.rooms.some(r=>b[0]>=r[0]&&b[1]>=r[1]&&b[2]<=r[2]&&b[3]<=r[3]);const me=!wh&&(this.B.is(s.net,'PWR_HIGH')||this.B.is(s.net,'SW_NODE'))?.05:0;
    for(const o of this.near(b,1.1)){
      if(s.hole&&o.hole){const d=distSS({v:[s.x,s.y],r:s.hole/2},o.slot?{v:o.slot,r:o.hole/2}:{v:[o.x,o.y],r:o.hole/2});if(d<H2H-1e-6)return o}
      if(s.kind=='via'&&o.smd&&distSS({v:[s.x,s.y],r:s.hole/2},o)<MASK-1e-6&&!s.thermal)return o;
      if(o.kind=='via'&&s.smd&&distSS({v:[o.x,o.y],r:o.hole/2},s)<MASK-1e-6)return o;
      if(o.net==s.net&&s.net||!(o.lay&s.lay))continue;
      const rm=wh||this.B.rooms.some(r=>o.b[0]>=r[0]&&o.b[1]>=r[1]&&o.b[2]<=r[2]&&o.b[3]<=r[3]);
      const g=/^(GND|\+1V8_AVDD|ADC_VCM|\+3V3_ANA)$/.test(s.net)&&this.B.is(o.net,'GRP_ADC_CLK')&&this.B.clkRooms.some(r=>o.b[0]>=r[0]&&o.b[1]>=r[1]&&o.b[2]<=r[2]&&o.b[3]<=r[3])?.25:o.kind=='keepout'?.1:o.kind=='edge'?GP[0]:rm?GP[1]:Math.max(GP[0]+(o.ref=='U402'&&o.net=='VREF_DDR'&&!/^(PG_1V35|VTT_SNS)$/.test(s.net)?.35:this.extra(o)),o.kind=='pad'?0:GP[0]+me);if(distSS(s,o)<g-1e-6)return o}
    return null}
}

// ---------------------------------------------------------------- what is joined
class UF{constructor(n){this.p=Int32Array.from({length:n},(_,i)=>i)}f(i){while(this.p[i]!=i)i=this.p[i]=this.p[this.p[i]];return i}u(a,b){this.p[this.f(a)]=this.f(b)}}
// poured copper of one net as numbered pieces: cells that lie in its outline and keep the clearance to other nets
export function pourPieces(B,M,net){const id=B.netId[net],out=[];
  for(let l=0;l<3;l++){const P=B.polys.filter(p=>p.l==SL[l]&&p.net==net);if(!P.length)continue;const lab=new Map,first=new Map;
    for(const p of P){const q=new Set;scan(p.v,c=>{if(M.free(l,c,id)>=.2-1e-6)q.add(c)});
      for(const o of B.polys)if(o!=p&&o.l==p.l&&o.net!=net&&(o.prio<p.prio||(o.prio==p.prio&&B.polys.indexOf(o)<B.polys.indexOf(p))))scan(o.v,c=>q.delete(c));
      for(const c of q)lab.set(c,0)}
    let n=0;for(const c of lab.keys())if(!lab.get(c)){n++;const st=[c],cells=[];lab.set(c,n);while(st.length){const e=st.pop();cells.push(e);for(const d of [1,-1,NX,-NX]){if(lab.get(e+d)===0){lab.set(e+d,n);st.push(e+d)}}}
      if(cells.length>60)out.push({l,cells,set:new Set(cells)})}}
  return out}
// islands of a net: [{shapes, pours, plane}]. A via or a plated hole that lands in the plane of the net joins the plane
export function islands(B,M,net,list){const S=list??B.shapes.filter(s=>s.net==net),P=pourPieces(B,M,net),n=S.length+P.length+1,u=new UF(n),pl=n-1,L4=net!='GND'&&B.l4[net]?l4Pieces(B,M,net):null;
  S.sort((a,b)=>a.b[0]-b.b[0]);
  for(let i=0;i<S.length;i++){const a=S[i];for(let j=i+1;j<S.length&&S[j].b[0]<=a.b[2]+.001;j++){const b=S[j];if(b.b[1]>a.b[3]+.001||a.b[1]>b.b[3]+.001||!(a.lay&b.lay))continue;if(distSS(a,b)<=1e-4)u.u(i,j)}
    if((a.kind=='via'||a.plated)&&hasPlane(B,net)&&inPlane(B,net,a.x,a.y)>=Math.min(.149,a.r??.15)&&(!L4||L4.lab[cell(a.x,a.y)]==L4.main))u.u(i,pl);    /* only the main piece of an L4 shape counts */
    P.forEach((p,k)=>{if(!(a.lay>>p.l&1))return;const v=a.v,t=[[a.x??v[0],a.y??v[1]]];for(let q=0;q<v.length;q+=2)t.push([v[q],v[q+1]]);if(a.kind=='pad')for(let y=Math.ceil(a.b[1]/G)*G;y<=a.b[3];y+=G)for(let x=Math.ceil(a.b[0]/G)*G;x<=a.b[2];x+=G)if(distPt(a,x,y)<=0)t.push([x,y]);/* any part of a pad joins a pour */if(t.some(([x,y])=>p.set.has(cell(x,y))))u.u(i,S.length+k)})}
  const m=new Map;const g=i=>{const r=u.f(i);if(!m.has(r))m.set(r,{shapes:[],pours:[],plane:false});return m.get(r)};
  S.forEach((s,i)=>g(i).shapes.push(s));P.forEach((p,k)=>g(S.length+k).pours.push(p));if(m.has(u.f(pl)))g(pl).plane=true;
  return[...m.values()].filter(i=>i.shapes.length)}

// ---------------------------------------------------------------- soft costs, the same for every net
export function costMaps(B){const cm=SL.map(()=>new Uint8Array(N)),pn=SL.map(()=>new Int16Array(N)),rl=new Uint8Array(N).fill(255);
  const rect=(ls,x0,y0,x1,y1,k)=>{for(let j=Math.max(0,Math.ceil(y0/G));j<=Math.min(NY-1,y1/G);j++)for(let i=Math.max(0,Math.ceil(x0/G));i<=Math.min(NX-1,x1/G);i++)for(const l of ls){const c=j*NX+i;if(cm[l][c]<k)cm[l][c]=k}};
  const box=(ref,m=0)=>{const p=B.pads.filter(p=>p.ref==ref);if(!p.length)return null;const q=p.map(bbox);return[Math.min(...q.map(b=>b[0]))-m,Math.min(...q.map(b=>b[1]))-m,Math.max(...q.map(b=>b[2]))+m,Math.max(...q.map(b=>b[3]))+m]};
  // tenths of the normal cost per mm that are added
  rect([0,1,2],43,76.5,81,100,80);                                              // nothing digital above U501
  for(const r of ['Y201','Y601','Y602','Y701']){const b=box(r,.1);if(b){rect([0],...b,200);rect([1,2],...b,80)}}
  for(const r of ['L101','L102','L103','L104','L701']){const b=box(r);if(b)rect([0],...b,100)}
  {const b=box('J701');if(b)rect([0],87,b[1],b[2],b[3],100)}                    // L1 and L2 stay empty behind the pin rows
  for(const c of B.cutouts)if(c.l=='L2')scan(c.v,k=>{cm[0][k]=Math.max(cm[0][k],60);cm[1][k]=Math.max(cm[1][k],60)});
  for(const p of [...B.polys].reverse())if(p.l in LI)scan(p.v,c=>{pn[LI[p.l]][c]=B.netId[p.net]});
  // L4: number of the shape under a cell, 0 for the ground that fills the rest, 255 for the gap round each shape
  rl.fill(0);let k=0;const near=(v)=>{for(let i=0,j=v.length-2;i<v.length;j=i,i+=2){const s={v:[v[j],v[j+1],v[i],v[i+1]],r:0},b=bbox(s);for(let q=Math.max(0,Math.ceil((b[1]-.25)/G));q<=Math.min(NY-1,(b[3]+.25)/G);q++)for(let a=Math.max(0,Math.ceil((b[0]-.25)/G));a<=Math.min(NX-1,(b[2]+.25)/G);a++)if(distPt(s,a*G,q*G)<.25)rl[q*NX+a]=255}};
  const all=Object.values(B.l4).flat();for(const v of all)near(v);for(const v of all){k++;scan(v,c=>{rl[c]=k})}
  for(const v of all)for(let i=0,j=v.length-2;i<v.length;j=i,i+=2){const s={v:[v[j],v[j+1],v[i],v[i+1]],r:0},b=bbox(s);for(let q=Math.ceil((b[1]-.1)/G);q<=(b[3]+.1)/G;q++)for(let a=Math.ceil((b[0]-.1)/G);a<=(b[2]+.1)/G;a++)if(distPt(s,a*G,q*G)<.1)rl[q*NX+a]=255}
  // a foreign via punches a hole into the narrow shapes of +1V0 and +1V8, so it costs twice as much there
  const vc=new Uint8Array(N);for(const [n,e] of [['+1V0',10],['+1V8',10],['+2V5',4]])for(const v of B.l4[n]??[])scan(v,c=>{vc[c]=e});
  return{cm,pn,rl,vc}}

// ---------------------------------------------------------------- maze search on L1, L3 and L6
export const DX=[1,1,0,-1,-1,-1,0,1], DY=[0,1,1,1,0,-1,-1,-1], DL=DX.map((x,i)=>G*Math.hypot(x,DY[i])), DO=DX.map((x,i)=>DY[i]*NX+x);
// hw: half width in each zone, or one such list for each of L1, L3 and L6
const hwOf=(hw,l)=>Array.isArray(hw[0])?hw[l]:hw;
export class Maze{
  constructor(M,cost,o={}){this.M=M;this.K=cost;Object.assign(this,{via:3,gapc:8,pour:1.5,bend:.12,room:0,...o});
    this.dist=new Float32Array(3*N);this.seen=new Int32Array(3*N);this.done=new Int32Array(3*N);this.from=new Uint8Array(3*N);this.goal=new Int32Array(3*N);this.sid=0;
    this.occ=SL.map(()=>new Uint8Array(N));this.occV=new Uint8Array(N);this.hist=SL.map(()=>new Float32Array(N));this.histV=new Float32Array(N);
    this.hk=new Float64Array(8e6);this.hn=new Int32Array(8e6)}
  // src and dst: arrays of nodes (layer*N+cell). viaOK: cell is a goal when a via fits there. win: [x0,y0,x1,y1] in mm
  search({net,src,dst=[],bb,viaGoal=null,layers=[0,1,2],win=null,hard=false,pres=0,hw=HW,gap=GP,via=VS,ban=null,xc=null,max=3e7}){
    const {M,K,dist,seen,done,from,goal,occ,occV,hist,histV,hk,hn}=this,id=M.B.netId[net],sid=++this.sid,{room}=M,rl=K.rl,bend=this.bend;let n=0,pops=0;
    const eTL=[0,1,2].map(l=>hwOf(hw,l).map((h,z)=>Math.round((h+gap[z])/Q))),eV=gap.map(g=>Math.round((via.r+g)/Q)),eH=Math.round((via.h+H2H)/Q),eS=Math.round((via.r+MASK)/Q);
    const push=(k,v)=>{if(n>=hk.length)throw Error('heap');let i=n++;while(i>0){const p=(i-1)>>1;if(hk[p]<=k)break;hk[i]=hk[p];hn[i]=hn[p];i=p}hk[i]=k;hn[i]=v};
    const pop=()=>{const r=hn[0];n--;const k=hk[n],v=hn[n];let i=0;for(;;){let c=2*i+1;if(c>=n)break;if(c+1<n&&hk[c+1]<hk[c])c++;if(hk[c]>=k)break;hk[i]=hk[c];hn[i]=hn[c];i=c}hk[i]=k;hn[i]=v;return r};
    const W=win?win.map(v=>Math.round(v/G)):[0,0,NX-1,NY-1];W[0]=Math.max(1,W[0]);W[1]=Math.max(1,W[1]);W[2]=Math.min(NX-2,W[2]);W[3]=Math.min(NY-2,W[3]);
    const nb=bb?.length??0,b0=new Float64Array(nb*4);bb?.forEach((b,i)=>{for(let k=0;k<4;k++)b0[i*4+k]=b[k]/G});
    const h=(i,j)=>{let m=1e9;for(let k=0;k<nb*4;k+=4){let a=i<b0[k]?b0[k]-i:i>b0[k+2]?i-b0[k+2]:0,b=j<b0[k+1]?b0[k+1]-j:j>b0[k+3]?j-b0[k+3]:0;const d=a>b?a+.41421356*b:b+.41421356*a;if(d<m)m=d}return m==1e9?0:m*G*.999};
    const viaFits=c=>{const z=room[c],e=eV[z];if(M.hol[c]<eH||M.smd[c]<eS||K.banV&&K.banV[c])return false;for(let l=0;l<3;l++)if((M.n1[l][c]==id?M.d2[l][c]:M.d1[l][c])<e)return false;if(ban)for(const b of ban)if(b!=c&&Math.hypot((b%NX)-(c%NX),((b/NX)|0)-((c/NX)|0))*G<2*via.h+H2H-1e-6)return false;return!(hard&&occV[c])};
    const useL=[0,0,0];for(const l of layers)useL[l]=1; const VC=this.via,GC=this.gapc,PC=this.pour*10;
    for(const d of dst)goal[d]=sid;
    for(const s of src){if(!useL[(s/N)|0])continue;dist[s]=0;seen[s]=sid;from[s]=255;const c=s%N;push(h(c%NX,(c/NX)|0),s)}
    const srcSet=sid;let end=-1,endVia=false;
    while(n){const u=pop();if(done[u]==sid)continue;done[u]=sid;const f=from[u],d=dist[u];if(f==254){end=u;endVia=true;break}if(goal[u]==sid){end=u;break}if(++pops>max)break;
      const l=(u/N)|0,c=u-l*N,i=c%NX,j=(c/NX)|0,cm=K.cm[l],pn=K.pn[l],n1=M.n1[l],d1=M.d1[l],d2=M.d2[l],oc=occ[l],hi=hist[l],base=l*N,xl=xc?.[l],kb=K.ban?.[l],eT=eTL[l],dc=n1[c]==id?d2[c]:d1[c];
      for(let q=0;q<8;q++){let tc=0;if(f<8){let t=q>f?q-f:f-q;if(t>4)t=8-t;if(t>2)continue;tc=t==0?0:t==1?bend:1.5}
        const x=i+DX[q],y=j+DY[q];if(x<W[0]||y<W[1]||x>W[2]||y>W[3])continue;const e=c+DO[q],m=base+e;if(done[m]==sid||kb&&kb[e])continue;
        const de=n1[e]==id?d2[e]:d1[e],te=eT[room[e]];if(de<te)continue;if(q&1&&de+dc<te+Math.min(te,eT[room[c]])+1)continue;const o=oc[e];if(hard&&o)continue;
        let w=1+cm[e]*.1+hi[e]+pres*o;if(xl)w+=xl[e]*.1;const p=pn[e];if(p&&p!=id)w+=p==this.gnd?.3:PC*.1;
        if(l==1){const a=rl[c],b=rl[e];if(a!=b)tc+=GC;if(b==255)w+=2}
        const nd=d+DL[q]*w+tc;if(seen[m]!=sid||nd<dist[m]-1e-6){seen[m]=sid;dist[m]=nd;from[m]=q;push(nd+h(x,y),m)}}
      if(f<8||f==255)if(viaFits(c)){const cv=VC*(1+K.vc[c]*.1+histV[c]+pres*.2*occV[c]);
        if(viaGoal){const g=viaGoal(c);if(g>0){// a via that lands in the plane ends the search
          const nd=d+cv;if(end<0&&(this.best===undefined||nd<this.best)){this.best=nd;this.bestU=u}}}
        for(let L=0;L<3;L++){if(L==l||!useL[L]||K.ban?.[L]?.[c])continue;const m=L*N+c;if(done[m]==sid)continue;if((M.n1[L][c]==id?M.d2[L][c]:M.d1[L][c])<eTL[L][room[c]])continue;if(hard&&occ[L][c])continue;
          const nd=d+cv+(L==1&&rl[c]==255?GC:0);if(seen[m]!=sid||nd<dist[m]-1e-6){seen[m]=sid;dist[m]=nd;from[m]=8+l;push(nd+h(i,j),m)}}}
      if(this.best!==undefined&&n&&hk[0]>=this.best){end=this.bestU;endVia=true;break}}
    if(end<0&&this.best!==undefined){end=this.bestU;endVia=true}
    const best=this.best;this.best=undefined;this.pops=pops;if(end<0)return null;
    const tr=[],vias=endVia?[end%N]:[];let u=end,cur={l:(u/N)|0,cells:[]};
    for(;;){const l=(u/N)|0,c=u-l*N,f=from[u];cur.cells.push(c);if(f==255)break;if(f>=8){vias.push(c);tr.push(cur);cur={l:f-8,cells:[]};u=(f-8)*N+c}else u=l*N+c-DO[f]}
    tr.push(cur);for(const t of tr)t.cells.reverse();tr.reverse();return{tr,vias,cost:endVia?best:dist[end],end}}
  // counts for every cell how many other routes are too near for a track or a via there
  occupy(rt,s,hw=HW,vr=VS.r){const {room}=this.M;this.mk??=[0,1,2,3].map(()=>new Int32Array(N));const st=this.st=(this.st??0)+1,mk=this.mk;
    this.off??={};const off=r=>{const k=Math.ceil(r/G*100);if(this.off[k])return this.off[k];const o=[],m=Math.ceil(r/G);for(let j=-m;j<=m;j++)for(let i=-m;i<=m;i++){const d=Math.hypot(i,j)*G;if(d<r-1e-6)o.push([i,j,d])}return this.off[k]={i:Int16Array.from(o,p=>p[0]),j:Int16Array.from(o,p=>p[1]),d:Float32Array.from(o,p=>p[2])}};
    // L[zone here][zone of the other cell] = distance of two centre lines that need it
    // 5 um more for a via and across the edge of a zone, because a 50 ohm line is that much wider than the usual track
    const tab=(a,b,m=0)=>GP.map((g,z)=>GP.map((k,y)=>a[z]+b[y]+Math.min(g,k)+(m||z!=y?.005:0)-1e-6)),V=[VS.r,VS.r,VS.r],W=[vr,vr,vr],TT=[0,1,2].map(l=>tab(hwOf(hw,l),HW)),TV=[0,1,2].map(l=>tab(hwOf(hw,l),V)),VT=tab(W,HW,1),VV=tab(W,V);
    const put=(A,m,c,T)=>{const D=T[room[c]],O=off(Math.max(...D)),ci=c%NX,cj=(c/NX)|0,n=O.d.length;
      for(let q=0;q<n;q++){const x=ci+O.i[q],y=cj+O.j[q];if(x<0||y<0||x>=NX||y>=NY)continue;const e=y*NX+x;if(m[e]!=st&&O.d[q]<D[room[e]]){m[e]=st;A[e]+=s}}};
    for(const p of rt.tr)for(const c of p.cells){put(this.occ[p.l],mk[p.l],c,TT[p.l]);put(this.occV,mk[3],c,TV[p.l])}
    for(const c of rt.vias){for(let l=0;l<3;l++)put(this.occ[l],mk[l],c,VT);put(this.occV,mk[3],c,VV)}}
}
// tracks and vias of a route. Straight runs become one track, and a track that enters a room narrows there
export function toShapes(M,net,rt,{hw=HW,via=VS,src='slow'}={}){const o=[],{room}=M;
  for(const t of rt.tr){const C=t.cells,H=hwOf(hw,t.l);let a=0;const w=i=>Math.min(H[room[C[i]]],H[room[C[i+1]]]);
    for(let i=1;i<C.length;i++)if(i==C.length-1||C[i+1]-C[i]!=C[i]-C[i-1]||w(i)!=w(i-1)){o.push(mkTrack(net,t.l,r5(cx(C[a])),r5(cy(C[a])),r5(cx(C[i])),r5(cy(C[i])),r5(2*w(i-1)),src));a=i}}
  for(const c of rt.vias)o.push(mkVia(net,r5(cx(c)),r5(cy(c)),via,src));return o}
const f=v=>String(+(+v).toFixed(4));
export const toRow=(s,name)=>s.kind=='via'?`via|L1-L6|${s.net}||${name}|${f(s.x)}|${f(s.y)}|||${f(2*s.r)}|||${f(s.hole)}||`:`track|${SL[s.l]}|${s.net}||${name}|${s.v.map(f).join('|')}|${f(s.w)}|||||`;
export function write(file,shapes,name,head=[]){fs.mkdirSync(path.dirname(file),{recursive:true});fs.writeFileSync(file,[...head.map(h=>'# '+h),...shapes.map(s=>toRow(s,name))].join('\n')+'\n')}
