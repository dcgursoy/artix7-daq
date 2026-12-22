// Free places for extra vias of a rail between its L4 shape and its pours on L1 or L6.
//   node tools/pcb/route_slow/spots.mjs net=+1V0 box=47.7,24.7,57.5,50.5 [dir=folder] [step=0.1] [apart=0.8] [out=file.psv]
// A place must be clear by the rules, lie 0.3 mm inside the L4 shape and inside a drawn pour of the net on L6 (lay=L1 for the top side).
import fs from 'fs';
import {LI,args,load,Maps,mkVia,VS,VP,inside,inPlane,cell,r5} from './lib.mjs';
const A=args(),B=load({dir:A.dir}),M=new Maps(B),net=A.net,[x0,y0,x1,y1]=A.box.split(',').map(Number),st=+(A.step??.1),ap=+(A.apart??.8),lay=A.lay??'L6';
const got=B.shapes.filter(s=>s.net==net&&s.kind=='via').map(s=>[s.x,s.y]),out=[];
const Q=B.polys.filter(p=>p.net==net&&(p.l===LI[lay]||p.l==lay));
for(let y=y0;y<=y1+1e-9;y+=st)for(let x=x0;x<=x1+1e-9;x+=st){const X=r5(x),Y=r5(y);if(inPlane(B,net,X,Y)<.3||!Q.some(p=>inside(p.v,X,Y)))continue;
  if(got.some(g=>Math.hypot(g[0]-X,g[1]-Y)<ap))continue;const v=mkVia(net,X,Y,M.room[cell(X,Y)]==1?VS:VP);if(M.clash(v))continue;got.push([X,Y]);out.push(`via|L1-L6|${net}||stitch|${X}|${Y}|||${2*v.r}|||${v.hole}||`)}
console.log(`${out.length} places, ${Q.length} pours on ${lay}`);console.log(out.join('\n'));if(A.out)fs.writeFileSync(A.out,out.join('\n')+'\n');
