"""Bottom parts follow floorplan.csv, which gives the rotation as seen from the top without mirroring (C303 pad 2, +1V0, lies at ball J6).
Collect everything the DDR3L router needs into geo.json. All coordinates in mm relative to the centre of U301, y up.
usage: python prep.py [shift_mm]      shift moves U401 and all parts left of it further west (0 = the 12 mm gap of floorplan.csv)
Reads footprints_spec.txt, netlist.txt, components.txt, floorplan.csv and package_delays.csv. placement.json holds the parts that this
router needs somewhere else than floorplan.csv says, or that floorplan.csv does not list."""
import json, re, sys, csv
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2]; MM=.0254; L=ROOT/"docs/layout"
SHIFT=float(sys.argv[1]) if len(sys.argv)>1 else 0.0
fp={}; name=None
for l in (ROOT/"tools/pcb/footprints_spec.txt").read_text(encoding="utf-8").splitlines():
    t=l.split("|")
    if t[0]=="FOOTPRINT": name=t[1]; fp[name]=[]
    elif t[0]=="PAD": fp[name].append((t[1],float(t[2])*MM,float(t[3])*MM,float(t[11])*MM,float(t[12])*MM,int(t[13]) if t[13] else 1))
pin={}
for l in (L/"netlist.txt").read_text(encoding="utf-8").splitlines():
    if ": " in l:
        n,p=l.split(": ",1)
        for q in p.split(): pin[q]=n
pk={r["net"]:(float(r["min_ps"])+float(r["max_ps"]))/2 for r in csv.DictReader((L/"package_delays.csv").open()) if r["net"].startswith("DDR_")}
foot={}
for l in (L/"components.txt").read_text(encoding="utf-8").splitlines():
    t=[a.strip() for a in l.split("|")]
    if len(t)>6: foot[t[0]]=t[6]
rows={}
for l in (L/"floorplan.csv").read_text(encoding="utf-8").splitlines():
    t=l.split(",")
    if len(t)==5 and re.fullmatch(r"[A-Z]+\d+",t[0]): rows[t[0]]=[float(t[1]),float(t[2]),int(float(t[3])),t[4]]
fx,fy=rows["U301"][:2]; rnd=lambda v:round(v,3)
P={r:[rnd(x-fx),rnd(y-fy),a,s] for r,(x,y,a,s) in rows.items()}
others=[l.split("|") for f in sorted((HERE.parent/"copper").glob("*.psv")) if f.name!="ddr.psv" for l in f.read_text(encoding="utf-8").splitlines()]
for t in others:
    if t[0]=="move": P[t[3]]=[rnd(float(t[5])-fx),rnd(float(t[6])-fy),int(float(t[11] or 0)),"top" if "top" in t[1].lower() else "bottom"]
moved=json.loads((HERE/"placement.json").read_text())["parts"]
for r,v in moved.items(): P[r]=v if len(v)==4 else [*v,"top"]
for r in P:
    if P[r][0]<-18: P[r][0]=rnd(P[r][0]-SHIFT)
CX,DY=P["U401"][:2]
def rot(x,y,a): return {0:(x,y),90:(-y,x),180:(-x,-y),270:(y,-x)}[a%360]
pads=[]; used={}
for r,(x,y,a,s) in sorted(P.items()):
    if not(-41-SHIFT<x<1.6 and -14.5<y<14.5) and r!="U301": continue
    f=foot.get(r)
    if f not in fp: print("no footprint",r,f); continue
    used[r]=[f,x,y,a,s]
    for num,px,py,w,h,shape in fp[f]:
        qx,qy=rot(px,py,a); w2,h2=(h,w) if a%180 else (w,h)
        pads.append(dict(ref=r,num=num,x=rnd(x+qx),y=rnd(y+qy),w=rnd(w2),h=rnd(h2),round=shape==1,net=pin.get(f"{r}.{num}","NC_%s_%s"%(r,num)),layer="L6" if s=="bottom" else "L1"))
# copper of the other blocks is fixed for this router
foreign=dict(tracks=[],vias=[])
for t in others:
    if t[0]=="track":
        a=[rnd(float(v)-(fx,fy)[i%2]) for i,v in enumerate(t[5:9])]
        if min(a[0],a[2])<2 and min(a[1],a[3])<13.5: foreign["tracks"].append([t[2],t[1],*a,float(t[9])])
    elif t[0]=="via":
        x,y=rnd(float(t[5])-fx),rnd(float(t[6])-fy)
        if x<2 and y<13.5: foreign["vias"].append([t[2],x,y,float(t[9]),float(t[12])])
print("foreign copper",len(foreign["tracks"]),"tracks",len(foreign["vias"]),"vias")
json.dump(dict(foreign=foreign,board=[fx,fy],gap=rnd(-CX-12.5),cx=CX,dy=DY,place=used,moved=list(moved),pads=pads,pkg=pk),open(HERE/"geo.json","w"),indent=0)
print("gap",rnd(-CX-12.5),"cx",CX,"parts",len(used),"pads",len(pads))
print({p["ref"]+"."+p["num"]:(p["net"],p["x"],p["y"]) for p in pads if p["ref"] in("C342","C343","C344","C303","C304","R425","R426","C418","C409","C410","R427","R428","R602","C411")})
