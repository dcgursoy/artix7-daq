"""Picture of each routed layer of a plan. usage: python plot.py plan.txt outdir [prefix]"""
import sys, re, json
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection, LineCollection
from matplotlib.patches import Circle, Rectangle
HERE=Path(__file__).resolve().parent; G=json.load(open(HERE/"geo.json")); out=Path(sys.argv[2]); pre=sys.argv[3] if len(sys.argv)>3 else "ddr"
COL={"byte0":"#c62828","DQS0":"#ff7043","byte1":"#1565c0","DQS1":"#26a69a","CK":"#ef9a00","CK_tail":"#ef9a00","addr":"#2e7d32","reset":"#7b1fa2","aux":"#6d4c41","vref":"#6d4c41","plane":"#9e9e9e"}
T=[];V=[];VR={"C342","C343","C344"}; G["pads"]=[p for p in G["pads"] if p["ref"] not in VR]
for l in open(sys.argv[1],encoding="utf-8"):
    f=l.strip().split(",")
    if f[0]=="T": T.append((f[1],f[2],*map(float,f[3:8]),f[8]))
    elif f[0]=="P" and f[1] in VR:
        dx,dy={"0":(1,0),"90":(0,1),"180":(-1,0),"270":(0,-1)}[f[5]]
        for k in(-1,1): G["pads"].append(dict(ref=f[1],x=float(f[3])+k*.425*dx,y=float(f[4])+k*.425*dy,w=.45 if dx else .55,h=.55 if dx else .45,round=False,layer="L6"))
    elif f[0]=="V": V.append((f[1],float(f[2]),float(f[3]),float(f[4]),f[6]))
grp={t[0]:t[7] for t in T if t[7] not in("plane",)}
x0,x1,y0,y1=min(t[2] for t in T)-1,1.5,-10,13
for lay,name in(("L1","L1 top"),("L3","L3 inner signal"),("L6","L6 bottom, seen from the top")):
    fig,ax=plt.subplots(figsize=(22,22*(y1-y0)/(x1-x0)),dpi=90); ax.set_aspect("equal"); ax.set_xlim(x0,x1); ax.set_ylim(y0,y1)
    for p in G["pads"]:
        if lay==p["layer"] or p["ref"] in("U301","U401"):
            c="#e2c98a" if lay==p["layer"] else "#f0f0f0"; ax.add_patch(Circle((p["x"],p["y"]),p["w"]/2,fc=c,lw=0) if p["round"] else Rectangle((p["x"]-p["w"]/2,p["y"]-p["h"]/2),p["w"],p["h"],fc=c,lw=0))
    s=72/90*fig.get_size_inches()[0]*90*(ax.get_position().width)/(x1-x0)   # points per mm
    for g in["plane","aux","vref","reset","addr","byte0","byte1","DQS0","DQS1","CK","CK_tail"]:
        q=[t for t in T if t[1]==lay and t[7]==g]
        if q: ax.add_collection(LineCollection([[(t[2],t[3]),(t[4],t[5])] for t in q],linewidths=[t[6]*s for t in q],colors=COL[g],capstyle="round",zorder=3))
    for n,l,a,b,c,d,w in G["foreign"]["tracks"]:
        if l==lay: ax.plot([a,c],[b,d],color="k",lw=w*s,alpha=.35)
    for n,x,y,d,k in V: ax.add_patch(Circle((x,y),d/2,fc="none",ec=COL.get(grp.get(n),"#777") if k=="signal" else "#777",lw=1.2,zorder=4))
    seen=set()
    for t in T:
        if t[1]==lay and t[7] in("byte0","byte1","addr") and abs(t[2]-t[4])>.8 and t[0] not in seen and -17<(t[2]+t[4])/2<-10: seen.add(t[0]); ax.text((t[2]+t[4])/2,t[3]+.08,t[0][4:],fontsize=7,zorder=6)
    ax.set_title(f"{name}. red byte 0, blue byte 1, orange CK, green address and control, brown VREF, grey supply dog bones"); ax.grid(alpha=.2); fig.tight_layout(); fig.savefig(out/f"{pre}_{lay}.png"); plt.close(fig)
