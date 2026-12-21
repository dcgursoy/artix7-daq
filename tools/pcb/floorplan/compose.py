"""Compose the board floorplan from the blocks. Writes floor.csv for floorplan.py. Everything in mm, board origin lower left."""
import csv, re, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; L=ROOT/"docs/layout"
W,H=100,100
F=(54.0,46.0)                       # U301 centre
D=(F[0]-24.5,F[1]+0.5)              # U401 centre, 12 mm between bodies (study B)
A=(F[0]+6.0,F[1]+23.0)              # U501 centre (studies C and I)
P={}                                # ref -> x, y, rot
def put(r,x,y,a=0): P[r]=(round(x,3),round(y,3),a%360)
for i,(x,y) in enumerate(((4,4),(W-4,4),(4,H-4),(W-4,H-4)),1): put(f"MH{i}",x,y)
put("U301",*F); put("U401",*D,180); put("U501",*A,180)
# analog block, study C, relative to U501
skip={"R541","R542","R543","R544"}
for r in csv.reader((Path(__file__).with_name("analog_block.csv")).open(encoding="utf-8")):
    if len(r)>4 and re.fullmatch(r"[A-Z]+\d+",r[0]) and r[0] not in skip: put(r[0],A[0]+float(r[1]),A[1]+float(r[2]),int(float(r[3])))
# netlist
net,pin={}, {}
for l in (L/"netlist.txt").read_text(encoding="utf-8").splitlines():
    n,ps=l.split(": ",1); net[n]=ps.split()
    for p in ps.split(): pin[p]=n
# memory: VTT resistors in two columns left of U401 (study B: route.mjs, xr=7.4)
geo={}; name=None
for l in (ROOT/"tools/pcb/footprints_spec.txt").read_text(encoding="utf-8").splitlines():
    t=l.split("|")
    if t[0]=="FOOTPRINT": name=t[1]; geo[name]={}
    elif t[0]=="PAD": geo[name].setdefault(t[1],(float(t[2])*.0254,float(t[3])*.0254))
ball={b:(-x,-y) for b,(x,y) in geo["MICRON_TW_FBGA96"].items()}   # turned by 180 degrees
sites=[(c,round(-7.8+k*1.15,2)) for k in range(17) for c in "AB"]
use={c:[y for cc,y in sites if cc==c] for c in "AB"}; caps=[(c,y) for c in "AB" for i,y in enumerate(use[c]) if i%5==2]
use={c:[y for i,y in enumerate(use[c]) if i%5!=2] for c in "AB"}
def rof(n): return next(p[:-2] for p in net[n] if re.match(r"R4\d\d\.",p))
def bof(n): return ball[next(p[5:] for p in net[n] if p.startswith("U401."))]
adr=[n for n in net if n.startswith("DDR_") and any(p.startswith("U401.") for p in net[n]) and any(re.match(r"R4\d\d\.",p) for p in net[n]) and "RESET" not in n and "ZQ" not in n]
ck=sorted((n for n in adr if "_CK_" in n),key=lambda n:bof(n)[1]); oth=[n for n in adr if "_CK_" not in n]
ordA=sorted((n for n in oth if bof(n)[0]<0),key=lambda n:bof(n)[1]); ordB=sorted((n for n in oth if bof(n)[0]>=0),key=lambda n:bof(n)[1])
while len(ordB)>12: ordA.insert(0,ordB.pop(0))
pick=lambda L,n,y0: sorted(sorted(L,key=lambda y:abs(y-y0))[:n])
yc=pick(use["A"],2,1.3); restA=[y for y in use["A"] if y not in yc]
def rput(n,c,y):
    r=rof(n); sig=next(p for p in net[n] if p.startswith(r+"."))[-1]       # pin number on the signal side
    px=geo["R0402"][sig][0]; want=1 if c=="A" else -1                      # column A has its signal pad towards U401
    put(r,D[0]+(-7.9 if c=="A" else -10.3),D[1]+y,0 if px*want>0 else 180)
for n,y in zip(ck,yc): rput(n,"A",y)
for n,y in zip(ordA,pick(restA,len(ordA),4)): rput(n,"A",y)
for n,y in zip(ordB,pick(use["B"],len(ordB),3.5)): rput(n,"B",y)
print("VTT resistors placed",len(adr),"column A",len(ordA)+2,"column B",len(ordB))
val={l.split(" | ")[0]:l.split(" | ")[1] for l in (L/"components.txt").read_text(encoding="utf-8").splitlines()}
vttc=[p[:-2] for p in net["VTT_DDR"] if p.startswith("C") and val[p[:-2]]=="1uF"]
for r,(c,y) in zip(vttc,sorted(caps,key=lambda t:abs(t[1]-2))): put(r,D[0]+(-7.9 if c=="A" else -10.3),D[1]+y,0)
print("VTT 1 uF",vttc,"100 uF",[p for p in net["VTT_DDR"] if p.startswith("C") and p[:-2] not in vttc])
put("U402",D[0]-9,D[1]-12,0)
# digital and power, first from studies E and I, moved with U301
BASE=dict(Y602=(45.5,61.5,270),U107=(80,58,0),U701=(72,32,180),L701=(67.5,24.8,90),Y701=(74.5,24.8,0),J701=(89.1,32,270),U203=(74,48,180),
 J301=(57,7.3,0),J202=(50,17.5,0),J101=(24,3.185,0),U204=(24,10.9,90),U201=(28,20.5,90),Y201=(17.5,20.5,90),U202=(37.5,27.5,0),U100=(12.5,11,0),
 U101=(45.5,28.5,180),U102=(57.3,26,180),U103=(9,45.5,180),U104=(8.5,27.5,180),U109=(9,18.5,0),
 SW201=(94,58,90),SW301=(94,66,90),SW302=(94,74,90),D201=(88,58,0),D301=(88,62,0),D302=(88,65,0),D303=(88,68,0),D304=(88,71,0))
for r,v in BASE.items(): put(r,*v)
for a in sys.argv[1:]:                                                      # overrides REF=x,y,rot
    r,v=a.split("="); put(r,*[float(q) for q in v.split(",")])
keep=[(D[0]+4.4,F[1]-7,F[0]-8.9,F[1]+9,"top"),(F[0]-2,F[1]+8.9,F[0]+11,F[1]+17.6,"top"),(F[0]+8.9,F[1]-12.5,F[0]+14.5,F[1]-4.5,"top"),(F[0]+21.6,F[1]-19,F[0]+26,F[1]-9,"top")]
with open(L/"floorplan.csv","w",encoding="utf-8",newline="\n") as f:
    f.write(f"#board {W} {H}\n"); [f.write("#keepout %.2f %.2f %.2f %.2f %s\n"%k) for k in keep]
    f.write("ref,x_mm,y_mm,rotation_deg,side\n"); [f.write(f"{r},{x},{y},{int(a)},top\n") for r,(x,y,a) in P.items()]
print(len(P),"placed by hand")
