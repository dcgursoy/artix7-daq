"""Plan (plan.txt) to tools/pcb/copper/ddr.psv, format of tools/pcb/copper/README.md, board coordinates, name field ddr.
usage: python export.py plan.txt [out.psv]        only straight tracks and vias, `move` rows for the parts that this block places itself"""
import csv, json, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2]; out=Path(sys.argv[2]) if len(sys.argv)>2 else HERE.parent/"copper/ddr.psv"
G=json.load(open(HERE/"geo.json")); ox,oy=G["board"]; f=lambda v:f"{v:.4f}".rstrip("0").rstrip(".")
rows=[]; mv=[]
for l in open(sys.argv[1],encoding="utf-8"):
    t=l.strip().split(",")
    if t[0]=="T": x1,y1,x2,y2=(float(v) for v in t[3:7]); rows.append(f"track|{t[2]}|{t[1]}||ddr|{f(x1+ox)}|{f(y1+oy)}|{f(x2+ox)}|{f(y2+oy)}|{t[7]}|||||")
    elif t[0]=="V": rows.append(f"via|L1-L6|{t[1]}||ddr|{f(float(t[2])+ox)}|{f(float(t[3])+oy)}|||{f(float(t[4]))}|||{f(float(t[5]))}||")
    elif t[0]=="P" and t[7]=="moved": mv.append(f"move|{t[6]}||{t[1]}||{f(float(t[3])+ox)}|{f(float(t[4])+oy)}|||||{t[5]}|||")
pol=[]
for l in open(sys.argv[1],encoding="utf-8"):
    t=l.strip().split(",")
    if t[0]=="G": v=[float(a) for a in t[4:]]; pol.append(f"poly|{t[2]}|{t[1]}||DDR_{t[1][:3]}|||||{t[3]}||||0|"+";".join(f"{f(v[i]+ox)},{f(v[i+1]+oy)}" for i in range(0,len(v),2)))
rows.sort(); assert all(r.count("|")==14 for r in rows+mv+pol)
out.write_text("\n".join(mv+rows+pol)+"\n",encoding="utf-8"); print(out,len(mv),"moves",sum(r[0]=="t" for r in rows),"tracks",sum(r[0]=="v" for r in rows),"vias")
