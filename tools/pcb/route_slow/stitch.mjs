// stitch.psv: ground vias every 5 mm that tie the ground fills of L1, L3 and L6 to L2 and L5 (layout plan 7.11).
//   node tools/pcb/route_slow/stitch.mjs [pitch=5] [reach=2.2] [apart=2.5] [dir=folder] [out=file.psv]
// planes.psv must hold the fills already (make_planes.py --outer). Every grid point takes the nearest clear place within reach, unless a ground
// via lies within apart. Then every piece of fill without a ground via gets one where a place is free. A place must
//   be clear by the rules on L1, L3 and L6, and stay out of cutouts and of the pours of other nets,
//   lie on L4 either in ground, or in a rail at least 1.3 mm from its border and 1.4 mm from the next hole in it, so that no rail gets a neck.
import fs from 'fs'; import path from 'path';
import {args,load,Maps,mkVia,VS,VP,COPPER,G,NX,N,cell,cx,cy,r5,inside,distPt,scan} from './lib.mjs';
const A=args(),dir=A.dir??COPPER,pitch=+(A.pitch??5),reach=+(A.reach??2.2),apart=+(A.apart??2.5),out=A.out??path.join(COPPER,'stitch.psv');
const B=load({dir,skip:['stitch']}),M=new Maps(B),ring=v=>({v,r:0,closed:true}),edge=v=>({v:[...v,v[0],v[1]],r:0});
const cuts=fs.readdirSync(dir).filter(f=>f.endsWith('.psv')).flatMap(f=>fs.readFileSync(path.join(dir,f),'utf8').split(/\r?\n/)).filter(l=>l.startsWith('cutout|')).map(l=>{const r=l.split('|');return{l:r[1],v:r[14].split(';').filter(Boolean).flatMap(p=>p.split(',').map(Number))}});
const other=B.polys.filter(p=>p.net!='GND'&&p.l!='L4'),rails=B.polys.filter(p=>p.net!='GND'&&p.l=='L4'),holes=B.shapes.filter(s=>s.net!='GND'&&s.hole),gnd=B.shapes.filter(s=>s.net=='GND'&&s.hole).map(s=>[s.x,s.y]),made=[];
const ok=(x,y)=>{const t=M.room[cell(x,y)]==1?VS:VP,v=mkVia('GND',x,y,t,'stitch');if(!inside(B.outline,x,y)||distPt(edge(B.outline),x,y)<t.r+.5)return null;
  for(const c of cuts)if(distPt(ring(c.v),x,y)<t.r+.1)return null;
  for(const p of other)if(distPt(ring(p.v),x,y)<t.r+.2)return null;
  for(const p of rails){if(inside(p.v,x,y)){if(distPt(edge(p.v),x,y)<1.3)return null;for(const h of holes)if(h.net!=p.net&&Math.hypot(h.x-x,h.y-y)<1.4)return null;for(const m of [...gnd])if(Math.hypot(m[0]-x,m[1]-y)<1.4)return null}else if(distPt(edge(p.v),x,y)<t.r+.2)return null}
  return M.clash(v)?null:v};
const near=(x,y)=>gnd.some(g=>Math.hypot(g[0]-x,g[1]-y)<apart),put=v=>{B.shapes.push(v);M.add(v);gnd.push([v.x,v.y]);made.push(v)};
const ringOf=(x,y,R,ok2)=>{const c=[];for(let j=-R;j<=R+1e-9;j+=.1)for(let i=-R;i<=R+1e-9;i+=.1){const d=Math.hypot(i,j);if(d<=R)c.push([d,r5(+(x+i).toFixed(2)),r5(+(y+j).toFixed(2))])}c.sort((a,b)=>a[0]-b[0]);for(const [,a,b] of c){if(ok2&&!ok2(a,b))continue;const v=ok(a,b);if(v)return v}return null};
let left=0;for(let y=pitch/2;y<100;y+=pitch)for(let x=pitch/2;x<100;x+=pitch){if(near(x,y))continue;const v=ringOf(x,y,reach);if(v)put(v);else left++}
const grid=made.length;
// pieces of fill on L1, L3 and L6 as they will pour, to find those without a ground via
const wide=new Set([...B.nets].filter(n=>['IMP_SE50','IMP_P100','USB_90'].some(c=>B.is(n,c)))),lay=['L1','L3','L6'];let bare=0,done=0,area=0;
for(let l=0;l<3;l++){const P=B.polys.find(p=>p.net=='GND'&&p.name==lay[l]+'_GND');if(!P)continue;const lab=new Int32Array(N),id=B.netId.GND;scan(P.v,c=>{if(M.free(l,c,id)>=.2-1e-6)lab[c]=-1});
  for(const s of B.shapes)if(s.kind!='pad'&&wide.has(s.net)&&s.lay>>l&1){const v={...s,r:s.r+.3};const b=[Math.min(...s.v.filter((_,i)=>i%2==0))-v.r,Math.min(...s.v.filter((_,i)=>i%2))-v.r,Math.max(...s.v.filter((_,i)=>i%2==0))+v.r,Math.max(...s.v.filter((_,i)=>i%2))+v.r];for(let j=Math.ceil(b[1]/G);j<=b[3]/G;j++)for(let i=Math.ceil(b[0]/G);i<=b[2]/G;i++)if(distPt(v,i*G,j*G)<=0)lab[j*NX+i]=0}
  for(const p of other)if(p.l==lay[l])scan(p.v,c=>{lab[c]=0});for(const c of cuts)if(c.l==lay[l])scan(c.v,k=>{lab[k]=0});
  let n=0;for(let c0=0;c0<N;c0++){if(lab[c0]!=-1)continue;n++;const st=[c0],cells=[];lab[c0]=n;while(st.length){const e=st.pop();cells.push(e);for(const d of [1,-1,NX,-NX])if(lab[e+d]==-1){lab[e+d]=n;st.push(e+d)}}
    if(cells.length*G*G<.5)continue;area++;const has=gnd.some(g=>{const c=cell(g[0],g[1]);return lab[c]==n});if(has)continue;bare++;
    let got=null;for(let k=0;k<cells.length&&!got;k+=7){const x=r5(cx(cells[k])),y=r5(cy(cells[k]));got=ok(x,y)}if(got){put(got);done++}}}
fs.writeFileSync(out,['# written by tools/pcb/route_slow/stitch.mjs, do not edit by hand',...made.map(v=>`via|L1-L6|GND||stitch|${v.x}|${v.y}|||${r5(2*v.r)}|||${v.hole}||`)].join('\n')+'\n');
console.log(`${out}: ${made.length} vias, ${grid} on the grid, ${left} grid points without a place. ${area} pieces of fill, ${bare} had no ground via, ${done} of them got one`);
