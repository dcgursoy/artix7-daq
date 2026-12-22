// Routes the slow nets on L1, L3 and L6 round everything that is on the board dump and in tools/pcb/copper, with rip-up and retry.
//
//   node tools/pcb/route_slow/slow.mjs [nets=A,B,HDR_*] [out=file.psv] [key=value ...]
//
//   nets    names or patterns with *. Default: every signal net that is still open, except nets of a block whose file is not there yet.
//           nets=all takes these as well. Ground and supplies with a plane belong to fanout.mjs
//   out     default tools/pcb/copper/slow.psv.  add=file.psv,... more copper files.  skip=name,... leaves copper files out (slow always is)
//   dump    board dump, default artix7\board.psv.  dir=folder reads the copper files from another folder
//   via=3 gapc=8 pour=20    cost of a via in mm, of an L3 track that enters or leaves a gap of L4, of 1 mm through the pour of a rail
//   move=R301@x,y[,rot];...   moves own parts (centre in mm, rotation kept unless given) and writes the move rows into the output
//   offplane=+1V0   no new via inside the L4 area of this net, for a sense line that must not touch its rail on the way
//   keep=PWR_1V0_L6,PWR_1V8_L6   pours whose area (plus 0.3 mm) is a keep out for tracks and vias of this tool
//   iters=60 seed=1 l3=1 l6=1   rounds, order, cost factor of L3 and L6.  gv=0 leaves out the ground vias beside signal vias
// Method: 0.05 mm grid, exact distances. All nets may overlap at first, every round makes overlaps dearer and routes the nets again that
// have one (negotiated congestion). What still overlaps at the end is taken out and listed as open. A last pass straightens each net.
import path from 'path'; import fs from 'fs';
import {args,load,Maps,islands,costMaps,Maze,toShapes,write,COPPER,LI,SL,G,N,NX,NY,cx,cy,cell,hasPlane,distPt,r5,mkVia,VS,VP,inside} from './lib.mjs';
const A=args(), T0=Date.now(), num=(k,d)=>+(A[k]??d), OUT=A.out??path.join(COPPER,'slow.psv');
const B=load({dump:A.dump,dir:A.dir,move:A.move,skip:['slow',...(A.skip??'').split(',')].filter(Boolean),files:A.files?.split(',')});
if(A.add){const X=load({dump:A.dump,files:A.add.split(',')});for(const s of X.shapes)if(s.src){s.id=B.shapes.length;B.shapes.push(s)}B.polys.push(...X.polys);B.polys.sort((a,b)=>a.prio-b.prio);B.files.push(...X.files)}
// ---- moves of own parts (move=R301@x,y;..., lib.mjs applies them): written into the output as move rows
const MOVES=(A.move??'').split(';').filter(Boolean).map(s=>{const r=s.split('@')[0],c=B.comps[r];return`move|${c.lay=='L6'?'bottom':'top'}||${r}||${c.x}|${c.y}|||||${c.rot}|||`});
// ---- which block routes a net, copper/README.md. A net whose block file exists and is still open falls to this tool
const OWN=[['lvds',/^(ADC_(D[AB]|CLK|SCLK|SDATA|SDOUT|SEN|RESET)|SYSCLK|(RESET|SCLK|SDATA|SDOUT|SEN)_ADC$)/],['ddr',/^(DDR_|VREF_DDR|VTT_)/],['power',/^(SW_[13]V|FB_|SS_|PG_|EN_|DVDT|ILM|ITIMER|OVLO|PGTH|CT_3V3)/],
  ['ethernet',/^(ETH_|RGMII_|PHY_|LED_(GRN|YEL)_K|QSPI_|CCLK|XTAL_OUT_Y701|VCCADC_DAMP)/],['usb',/^(CC[12]$|EE_|FT_|JTAG_|FTDI_|USB_)/],['analog',/^(CH[12]_|ADC_(IN|VCM))/]];
export const ownerOf=n=>OWN.find(([,r])=>r.test(n))?.[0]??'slow';
const M=new Maps(B), K=costMaps(B);
// the parallel areas of +1V0 and +1V8 on L6 (power.psv) are keep outs for tracks and vias of this tool, 0.3 mm round them. A via may still
// stand in the ball field of U301, where the dog bones perforate the area anyway, and an L6 track in the room of U301 (ball escapes,
// agreed with the coordinator; the pour cost still keeps them short there). l6room=0 closes the room as well
{const ko=(A.keep??'PWR_1V0_L6,PWR_1V8_L6').split(',').filter(Boolean),F=[46.2,38.2,61.8,53.8],RM=A.l6room=='0'?[0,0,0,0]:[44.3,36.3,63.7,55.7];K.ban=[null,null,new Uint8Array(N)];K.banV=new Uint8Array(N);
  for(const p of B.polys.filter(p=>ko.includes(p.name))){const e={v:[...p.v,p.v[0],p.v[1]],r:0};let a=1e9,b=1e9,c=-1e9,d=-1e9;for(let i=0;i<p.v.length;i+=2){a=Math.min(a,p.v[i]);c=Math.max(c,p.v[i]);b=Math.min(b,p.v[i+1]);d=Math.max(d,p.v[i+1])}
    for(let j=Math.ceil((b-.6)/G);j<=(d+.6)/G;j++)for(let i=Math.ceil((a-.6)/G);i<=(c+.6)/G;i++){const x=i*G,y=j*G,k=j*NX+i,s=inside(p.v,x,y)?0:distPt(e,x,y);if(s<.3+.075+1e-6&&!(x>RM[0]&&x<RM[2]&&y>RM[1]&&y<RM[3]))K.ban[2][k]=1;if(s<.3+VS.r+1e-6&&!(x>F[0]&&x<F[2]&&y>F[1]&&y<F[3]))K.banV[k]=1}}
  // no via of this tool in the narrow parts of the L4 shapes, nor within 0.35 mm of them: the +1V8 column under U301, the top strip of +1V0
  // under U301 and the +5V0 strip and tongue that feed U102 and U104 (a via there cut C121, C122 and R113 off on Dec 21), and the +5V0 column north of U103 whose channels carry U102 and U104
  for(const [n,bx] of [['+1V8',[55.3,44.4,57.65,48.8]],['+1V0',[52.2,48.2,57.9,50.9]],['+5V0',[46.9,21.5,56.5,27.8]],['+5V0',[41.4,20,47.6,27.8]],...(A.offplane?[[A.offplane,[0,0,100,100]]]:[])])for(const v of B.l4[n]??[]){const e={v:[...v,v[0],v[1]],r:0};let a=1e9,b=1e9,c=-1e9,d=-1e9;for(let i=0;i<v.length;i+=2){a=Math.min(a,v[i]);c=Math.max(c,v[i]);b=Math.min(b,v[i+1]);d=Math.max(d,v[i+1])}
    for(let j=Math.ceil((b-.4)/G);j<=(d+.4)/G;j++)for(let i=Math.ceil((a-.4)/G);i<=(c+.4)/G;i++){const x=i*G,y=j*G;if(x>bx[0]&&x<bx[2]&&y>bx[1]&&y<bx[3]&&(inside(v,x,y)||distPt(e,x,y)<.35))K.banV[j*NX+i]=1}}}
// the +5V0 strip on L1 beside that column takes no foreign track (EXP_IO2 crossed it on Dec 21 and left U104 one 1.39 mm channel)
{const v=B.polys.find(p=>p.name=='PWR_5V0_L1')?.v;if(v){K.ban??=[null,null,null];const b=K.ban[0]=new Uint8Array(N),e={v:[...v,v[0],v[1]],r:0};
  for(let j=Math.ceil(16.7/G);j<=30.8/G;j++)for(let i=Math.ceil(39.2/G);i<=45.7/G;i++){const x=i*G,y=j*G;if(inside(v,x,y)||distPt(e,x,y)<.375)b[j*NX+i]=1}}}
const  R=new Maze(M,K,{via:num('via',3),gapc:num('gapc',8),pour:num('pour',20),bend:num('bend',.12)}); R.gnd=B.netId.GND;
const pat=A.nets&&A.nets!='all'?A.nets.split(',').map(p=>new RegExp('^'+p.replace(/[+.]/g,'\\$&').replace(/\*/g,'.*')+'$')):null;
const L=[],wait={},left=[];
const say=[],isl={};
for(const n of [...B.nets].sort()){if(B.is(n,'NC')||/^Net/.test(n))continue;const I=islands(B,M,n);isl[n]=I;if(I.length<2)continue;
  if(pat){if(!pat.some(p=>p.test(n)))continue}
  else if(hasPlane(B,n))continue;
  else if(A.nets!='all'){if(/^(ADC_LVDS|CLK_DIFF|DDR_|ETH_MDI|USB_90)/.test([...(B.cls[n]??['?'])].join('/'))||B.is(n,'IMP_P100')||n=='PHY_REG_OUT'||n=='VBUS'){left.push(n);continue}const o=ownerOf(n);if(o!='slow'&&!B.files.includes(o)){(wait[o]??=[]).push(n);continue}}
  L.push({net:n,I})}
// pads of other open nets still need a way out, so the cells round them cost more
{const mine=new Set(L.map(r=>r.net));for(const p of B.pads)if(p.net&&!mine.has(p.net)&&!B.is(p.net,'NC')&&isl[p.net]?.length>1&&p.smd){const m=.45,b=p.b;
  for(let j=Math.ceil((b[1]-m)/G);j<=(b[3]+m)/G;j++)for(let i=Math.ceil((b[0]-m)/G);i<=(b[2]+m)/G;i++){if(i<0||j<0||i>=NX||j>=NY)continue;if(distPt(p,i*G,j*G)<m){const c=j*NX+i;K.cm[p.l][c]=Math.min(255,K.cm[p.l][c]+8)}}}}
for(const [l,k] of [[1,num('l3',1)],[2,num('l6',1)]])if(k!=1)for(let c=0;c<N;c++)K.cm[l][c]=Math.min(255,K.cm[l][c]+Math.round((k-1)*10));
// ---- ends of a net as cells
function nodes(I){const o=new Set;for(const s of I.shapes)for(let l=0;l<3;l++){if(!(s.lay>>l&1))continue;
    if(s.kind=='track'){for(let i=0;i+3<s.v.length;i+=2){const[a,b,c,d]=s.v.slice(i,i+4),n=Math.max(1,Math.ceil(Math.hypot(c-a,d-b)/G));for(let k=0;k<=n;k++)o.add(l*N+cell(a+(c-a)*k/n,b+(d-b)*k/n))}}
    else o.add(l*N+cell(s.x,s.y))}
  return[...o]}
function edgeCells(p){return p.cells.filter(c=>!(p.set.has(c+1)&&p.set.has(c-1)&&p.set.has(c+NX)&&p.set.has(c-NX))).map(c=>p.l*N+c)}
const bbOf=(ns)=>{let a=1e9,b=1e9,c=-1e9,d=-1e9;for(const n of ns){const x=cx(n%N),y=cy(n%N);a=Math.min(a,x);b=Math.min(b,y);c=Math.max(c,x);d=Math.max(d,y)}return[a,b,c,d]};
for(const r of L){r.T=r.I.map(I=>{I.pours=I.pours.map(p=>{const k=3,s=new Set(p.cells.filter(c=>p.set.has(c+k)&&p.set.has(c-k)&&p.set.has(c+k*NX)&&p.set.has(c-k*NX)));return{l:p.l,set:s,cells:[...s]}});    // 0.15 mm inside the pour
  const n=nodes(I),at=I.shapes.find(s=>s.pn),pe=I.pours.flatMap(edgeCells),pa=I.pours.flatMap(p=>p.cells.map(c=>p.l*N+c));const src=n.concat(pe),dst=n.concat(pa);return{src,dst,bb:bbOf(src),at}});
  r.T.sort((a,b)=>a.src.length-b.src.length);const b=bbOf(r.T.flatMap(t=>[t.bb]).flatMap(b=>[cell(b[0],b[1]),cell(b[2],b[3])]));r.bb=b;r.len=b[2]-b[0]+b[3]-b[1];r.tr=[];r.vias=[];
  // supplies 0.3 mm wide, 50 ohm lines 0.16 mm on L1 and L6 and 0.20 on L3 as rules.txt asks
  r.layers=B.layers(r.net);  if(B.supply(r.net))Object.assign(r,{hw:[.15,.1,.1],gap:[.2,.1,.2],via:VP,wide:1});else if(r.net=='VREF_DDR')Object.assign(r,{gap:[.5,.1,.5],wide:1});else if(B.is(r.net,'QUIET')||B.is(r.net,'ANALOG'))Object.assign(r,{wide:1,quiet:1});if(/^(PG_1V35|VTT_SNS)$/.test(r.net))Object.assign(r,{wide:1,vref:1});if(r.net=='VTT_PG')Object.assign(r,{wide:1,first:1});/* ADQ_Clr_VREF_U402: 0.2 mm to VREF_DDR */else if(B.is(r.net,'IMP_SE50'))Object.assign(r,{hw:[[.08,.05,.08],[.1,.05,.1],[.08,.05,.08]]});else if(B.is(r.net,'SW_NODE'))Object.assign(r,{hw:[.1,.1,.1],gap:[.2,.2,.2]})}
const shut=(r,hard)=>r.T.filter(t=>{R.search({net:r.net,src:t.src,hard,layers:r.layers,hw:r.hw,gap:r.gap,max:150000});return R.pops<150000});       // ends that cannot get out
// two vias of one net need 0.25 mm between their holes as well. The later one is refused there and the net is routed again
const tight=r=>{for(let i=0;i<r.vias.length;i++)for(let j=0;j<i;j++){const a=r.vias[i],b=r.vias[j];if(a!=b&&Math.hypot(cx(a)-cx(b),cy(a)-cy(b))<2*(r.via??VS).h+.25-1e-6)return a}return -1};
function route(r,hard,pres){r.ban=[];for(let k=0;k<4;k++){if(!route1(r,hard,pres))return false;const v=tight(r);if(v<0)return true;r.ban.push(v)}return false}
function route1(r,hard,pres){r.tr=[];r.vias=[];r.fail=0;r.cost=0;let tree=[...r.T[0].src],rest=r.T.slice(1);
  while(rest.length){let p=null;const dst=rest.flatMap(t=>t.dst),bb=rest.map(t=>t.bb);
    for(const m of [7,25,200]){const all=[bbOf(tree),...bb],win=[Math.min(...all.map(b=>b[0]))-m,Math.min(...all.map(b=>b[1]))-m,Math.max(...all.map(b=>b[2]))+m,Math.max(...all.map(b=>b[3]))+m];
      p=R.search({net:r.net,src:tree,dst,bb,win,hard,pres,ban:r.ban,xc:r.xc,via:r.via,hw:r.hw,gap:r.gap,layers:r.layers});if(A.v=='2')console.log(r.net,m,R.pops,p?.cost.toFixed(1),p?.vias.length);if(p||m==7&&shut(r,hard).length)break}
    if(!p){r.fail++;return false}
    r.cost+=p.cost;r.tr.push(...p.tr);r.vias.push(...p.vias);for(const t of p.tr)for(const c of t.cells)tree.push(t.l*N+c);for(const c of p.vias)for(let l=0;l<3;l++)tree.push(l*N+c);
    const k=rest.findIndex(t=>(t.set??=new Set(t.dst)).has(p.end));tree.push(...rest[k].src);rest.splice(k,1)}
  return true}
const put=(r,s)=>R.occupy(r,s,r.hw);
const clashes=r=>{let n=0;for(const t of r.tr)for(const c of t.cells)if(R.occ[t.l][c]>1)n++;for(const c of r.vias)if(R.occV[c]>1)n+=5;return n};
// ---- supplies first, alone and fixed
// supplies without a plane, VREF_DDR, the quiet nets and the three nets at the pins of U402 (VTT_PG first) go first, alone, and stay. Quiet nets keep 0.5 mm from fast and switching copper
// (ADQ_Clr_Quiet), so they search in a map of their own
// supplies search in a map that keeps the full 0.5 mm from the VREF_DDR pin of U402, which only PG_1V35 and VTT_SNS may not
const MX={},say2=[];const done=[];for(const r of L.filter(r=>r.wide).sort((a,b)=>(b.first??0)-(a.first??0))){const o=r.quiet?{quiet:true}:B.supply(r.net)?{strict:true}:{};if(r.vref)o.vref=true;let xc=null;
  // VTT_SNS may come to 0.25 mm of DDR lines over at most 5 mm (coordinator, Dec 21); every mm nearer than 0.5 costs 6 mm
  if(r.net=='VTT_SNS'){const S5=MX['quiet+vref']??=new Maps(B,{quiet:true,vref:true});MX.near??=new Maps(B,{quiet:true,vref:true,qx:.1});o.near=1;xc=[0,1,2].map(l=>{const a=new Uint8Array(N),id=B.netId[r.net];for(let c=0;c<N;c++)if(S5.free(l,c,id)<.2249&&MX.near.free(l,c,id)>=.2249)a[c]=60;return a});r.xc=xc}
  const k=Object.keys(o).sort().join('+');if(o.near)R.M=MX.near;else if(k){MX[k]??=new Maps(B,o);R.M=MX[k]}
  const ok=route(r,true,0);R.M=M;if(ok&&r.xc){let n=0;for(const t of r.tr)for(const c of t.cells)if(r.xc[t.l][c])n++;say2.push(`${r.net} runs ${(n*G).toFixed(1)} mm nearer than 0.5 mm to fast lines (5 allowed)`)}if(ok){for(const s of toShapes(M,r.net,r,{hw:r.hw,via:r.via})){M.add(s);for(const m of Object.values(MX))m.stamp(s);done.push(s)}}else say.push(r.net+why(r))}
const S=L.filter(r=>!r.wide).sort((a,b)=>a.len-b.len);
console.log(`${B.files.join(' ')} | ${B.shapes.length} objects, ${L.length} nets to route, set up in ${((Date.now()-T0)/1000).toFixed(1)} s`);
let rs=num('seed',1)*7919+13;const rnd=()=>{rs=(rs*1103515245+12345)%2147483648;return rs/2147483648};
const CAP=num('cap',60),HI=num('hi',2);let stuck=0,pres=num('pres',2),bad=S,it=0;const IT=num('iters',60),TM=num('tmax',600)*1000,no=new Set;
for(;it<IT&&bad.length&&Date.now()-T0<TM;it++){
  if(it)bad.sort((a,b)=>rnd()-.5);
  for(const r of bad){if(it)put(r,-1);if(!route(r,false,pres)){r.tr=[];r.vias=[];no.add(r)}put(r,1)}
  bad=[];for(const r of S){const n=clashes(r);if(n){bad.push(r);for(const t of r.tr)for(const c of t.cells)if(R.occ[t.l][c]>1)R.hist[t.l][c]+=HI;for(const c of r.vias)if(R.occV[c]>1)R.histV[c]+=.5}}
  if(A.v||it%5==0||!bad.length)console.log(`round ${it+1}: ${bad.length} nets overlap, ${((Date.now()-T0)/1000).toFixed(0)} s`);
  pres=Math.min(pres*num('grow',1.35),CAP);if(pres>=CAP&&++stuck>=(bad.length<4?12:25))break}
// ---- what still overlaps comes out, worst first, then one try each through what is free
let out=[];while(true){const w=S.map(r=>[clashes(r),r]).filter(x=>x[0]).sort((a,b)=>b[0]-a[0]);if(!w.length)break;const r=w[0][1];put(r,-1);r.tr=[];r.vias=[];put(r,1);out.push(r)}
for(let l=0;l<3;l++)R.hist[l].fill(0);R.histV.fill(0);
const hardTry=(r)=>{put(r,-1);const old={tr:r.tr,vias:r.vias,cost:r.cost};const ok=route(r,true,0);if(!ok)Object.assign(r,old);put(r,1);return ok};
for(const r of out)if(hardTry(r))r.back=1;
for(const r of [...no])if(!r.tr.length&&hardTry(r))no.delete(r);
// a net that is still out pushes up to five others aside, which then have to find another way. Else everything goes back
const keep=r=>({tr:r.tr,vias:r.vias,cost:r.cost}), set=(r,o)=>{put(r,-1);Object.assign(r,o);put(r,1)};
function push(r,p){put(r,-1);const ok=route(r,false,p);put(r,1);if(!ok){set(r,{tr:[],vias:[]});return false}
  const C=S.filter(q=>q!=r&&q.tr.length&&clashes(q));if(C.length>5){set(r,{tr:[],vias:[]});return false}
  for(const q of C)set(q,{tr:[],vias:[]});for(const q of C.sort((a,b)=>rnd()-.5)){put(q,-1);const k=route(q,true,0);put(q,1);if(!k){for(const x of C)set(x,back.get(x));set(r,{tr:[],vias:[]});return false}}return true}
const dead=new Set(S.filter(r=>!r.tr.length&&shut(r,false).length));let back=null;for(let k=0;k<num('push',6);k++){const O=S.filter(r=>!r.tr.length&&!dead.has(r));if(!O.length||Date.now()-T0>TM)break;for(const r of O){if(r.tr.length)continue;back=new Map(S.map(q=>[q,keep(q)]));push(r,[4,15,2,40,8,1][k%6])}}
R.bend=num('bend2',.3);for(let k=0;k<2;k++)for(const r of [...S].sort((a,b)=>b.len-a.len))if(r.tr.length)hardTry(r);
// ---- which end of an open net cannot get out
function why(r){for(const hard of [false,true]){const o=shut(r,hard);if(o.length)return ` (shut in by ${hard?'other slow nets':'other blocks'}: ${o.map(t=>`${t.at?.pn??'copper'} at ${cx(t.src[0]%N).toFixed(1)},${cy(t.src[0]%N).toFixed(1)}`).join(' and ')})`}return ' (no way through)'}
// ---- result
const res=[...done],K3=[],cut={};
for(const r of S){if(!r.tr.length){say.push(r.net+why(r));continue}const sh=toShapes(M,r.net,r,{hw:r.hw});res.push(...sh);
  for(const t of r.tr){let g=0;for(let i=1;i<t.cells.length;i++){const p=K.pn[t.l][t.cells[i]];if(p&&p!=B.netId[r.net]&&p!=R.gnd)(cut[p+'|'+t.l]??={}) [r.net]=((cut[p+'|'+t.l]??{})[r.net]??0)+G;if(t.l==1&&K.rl[t.cells[i]]!=K.rl[t.cells[i-1]]&&K.rl[t.cells[i]]==255)g++}if(g)K3.push(`${r.net} ${g}`)}}
// ---- a ground via within 1.27 mm of every via of these nets, where one fits (checks/vias.py asks for it, UG586 page 642)
let gv=0;const noG=[];if(num('gv',1)){for(const s of res)M.add(s);const gnd=B.shapes.filter(s=>s.net=='GND'&&(s.kind=='via'||s.plated));
  const ring=[];for(let j=-24;j<=24;j++)for(let i=-24;i<=24;i++){const d=Math.hypot(i,j)*G;if(d<=1.2)ring.push([d,i,j])}ring.sort((a,b)=>b[0]-a[0]);
  const V=res.filter(s=>s.kind=='via'),far=v=>!gnd.some(g=>Math.hypot(g.x-v.x,g.y-v.y)<=1.265);
  for(const v of V){if(!far(v))continue;let b=null;const c=cell(v.x,v.y),need=V.filter(o=>far(o));for(const [d,i,j] of ring){const e=c+j*NX+i,x=v.x+i*G,y=v.y+j*G;if(e<0||e>=N)continue;let k=-K.vc[e]*.1;for(let l=0;l<3;l++)if(K.pn[l][e]&&K.pn[l][e]!=R.gnd)k-=.8;for(const o of need)if(Math.hypot(o.x-x,o.y-y)<=1.25)k+=1;if(b&&k<=b.k)continue;
      if(K.banV[e])continue;const g=mkVia('GND',r5(x),r5(y),M.room[e]==1?VS:VP);if(!M.clash(g))b={k,g}}
    if(b){b.g.src='slow';gnd.push(M.add(b.g));res.push(b.g);gv++}else noG.push(`${v.net} ${v.x},${v.y}`)}}
write(OUT,res,'slow',['written by tools/pcb/route_slow/slow.mjs, do not edit by hand','obstacles: '+B.files.join(' ')]);if(MOVES.length)fs.appendFileSync(OUT,MOVES.join('\n')+'\n');
const len=[0,0,0];for(const s of res)if(s.kind=='track')len[s.l]+=Math.hypot(s.v[2]-s.v[0],s.v[3]-s.v[1]);
console.log(`${OUT}: ${S.length+done.length?L.length-say.length:0} of ${L.length} nets closed, ${res.filter(s=>s.kind=='via').length-gv} vias and ${gv} ground vias beside them, L1 ${len[0].toFixed(0)} L3 ${len[1].toFixed(0)} L6 ${len[2].toFixed(0)} mm, ${it} rounds, ${((Date.now()-T0)/1000).toFixed(0)} s`);
if(say.length)console.log('STILL OPEN '+say.join(' '));
for(const x of say2)console.log(x);
if(noG.length)console.log('no ground via within 1.27 mm of: '+noG.join(', '));
{let s=0,g=0;for(const v of Object.values(cut))for(const x of Object.values(v))s+=x;for(const x of K3)g+=+x.split(' ')[1];console.log(`damage ${s.toFixed(1)} mm of track through rail pours, ${g} gaps of L4 crossed on L3`)}
if(K3.length)console.log('L3 over a gap of L4: '+K3.join(', '));
const nm=Object.fromEntries(Object.entries(B.netId).map(([a,b])=>[b,a]));for(const [k,v] of Object.entries(cut)){const[p,l]=k.split('|');console.log(`cuts the ${nm[p]} pour on ${SL[l]}: `+Object.entries(v).map(([n,x])=>n+' '+x.toFixed(1)+' mm').join(', '))}
for(const [o,n] of Object.entries(wait))console.log(`left to ${o}.psv, which is not there yet: ${n.length} nets`);
if(left.length)console.log('pairs, VBUS and PHY_REG_OUT, not for this tool: '+left.join(' '));
process.exitCode=say.length?1:0;
