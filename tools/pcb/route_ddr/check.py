"""Independent check of a DDR3L routing plan. Shares no code and no data file with the router: pads, nets and package delays are read
again from the project files, the copper only from the plan.
usage: python check.py plan.txt [report.csv]       exit code 0 when every hard rule holds
Hard rules: clearance 0.10 mm between all copper of different nets on L1, L3 and L6; every pin of every DDR3L net connected; one layer per
byte; two vias per line of a byte; real widths outside the ball fields plus 2 mm; delay windows of docs/layout_plan.md section 5 with CK at
least 50 ps after both DQS. Ground vias, pair coupling, stubs and the distance to the edge of the +1V35 area are reported."""
import sys, re, json, csv, math, heapq
from pathlib import Path
from collections import defaultdict
import numpy as np
ROOT=Path(__file__).resolve().parents[3]; DOC=ROOT/"docs/layout"; IN=.0254; CLEAR=.10; EPS=2e-4
# ps per mm. JLCPCB calculator for 3313F: 6.99 single and 7.00 pair on L3, 6.01 single and 5.76 pair on L1 and L6. 0.10 mm lines on L1 and L6 5.94 (field solution)
SINGLE={"L1":6.01,"L3":6.99,"L6":6.01}; THIN={"L1":5.94,"L3":6.99,"L6":5.94}; PAIR={"L1":5.76,"L3":7.00,"L6":5.76}
DEPTH={"L1":0.0,"L3":.0994+.0152+.15,"L6":.0994+.0152+.15+.0152+.9208+.0152+.15+.0152+.0994}; BARREL=7.0
WIDE={"L1":.16,"L3":.20,"L6":.16}; WIDEP={"L1":.125,"L3":.135,"L6":.125}
fails=[]; notes=[]
def bad(m): fails.append(m)
# ---------------------------------------------------------------- project data
shapes=defaultdict(list); cur=None
for line in open(ROOT/"tools/pcb/footprints_spec.txt",encoding="utf-8"):
    f=line.rstrip("\n").split("|")
    if f[0]=="FOOTPRINT": cur=f[1]
    elif f[0]=="PAD": shapes[cur].append((f[1],float(f[2])*IN,float(f[3])*IN,float(f[11])*IN,float(f[12])*IN,f[13]=="1"))
pinnet={}; netpins={}
for line in open(DOC/"netlist.txt",encoding="utf-8"):
    if ": " in line:
        n,p=line.strip().split(": ",1); netpins[n]=p.split()
        for q in netpins[n]: pinnet[q]=n
part={}
for line in open(DOC/"components.txt",encoding="utf-8"):
    f=[x.strip() for x in line.split("|")]
    if len(f)>6: part[f[0]]=f[6]
place={}
for line in open(DOC/"floorplan.csv",encoding="utf-8"):
    f=line.strip().split(",")
    if len(f)==5 and re.fullmatch(r"[A-Z]+\d+",f[0]): place[f[0]]=(float(f[1]),float(f[2]),int(float(f[3])),f[4])
ox,oy=place["U301"][:2]; place={r:(x-ox,y-oy,a,s) for r,(x,y,a,s) in place.items()}
others=[line.rstrip("\n").split("|") for f in sorted((ROOT/"tools/pcb/copper").glob("*.psv")) if f.name!="ddr.psv" for line in open(f,encoding="utf-8")]
for t in others:
    if t[0]=="move": place[t[3]]=(float(t[5])-ox,float(t[6])-oy,int(float(t[11] or 0)),"top" if "top" in t[1].lower() else "bottom")
pkg={r["net"]:(float(r["min_ps"])+float(r["max_ps"]))/2 for r in csv.DictReader(open(DOC/"package_delays.csv")) if r["min_ps"]}
# ---------------------------------------------------------------- plan
T=[]; V=[]; assumed=[]; moved=[]
for line in open(sys.argv[1],encoding="utf-8"):
    f=line.strip().split(",")
    if f[0]=="T": T.append((f[1],f[2],*map(float,f[3:8]),f[8]))
    elif f[0]=="V": V.append((f[1],*map(float,f[2:6]),f[6]))
    elif f[0]=="A": assumed.append((f[1],float(f[2]),float(f[3])))
    elif f[0]=="P":
        r,x,y,a,s=f[1],float(f[3]),float(f[4]),int(f[5]),f[6]
        if r in place and (abs(place[r][0]-x)>1e-3 or abs(place[r][1]-y)>1e-3 or place[r][2]%360!=a%360):
            moved.append(f"{r} to {x:.2f} {y:.2f}, board {x+ox:.2f} {y+oy:.2f}, rotation {a}"); 
            if f[7]!="moved": bad(f"{r} differs from floorplan.csv without being marked")
        elif r not in place: moved.append(f"{r} placed at {x:.2f} {y:.2f}, board {x+ox:.2f} {y+oy:.2f}, rotation {a} (not in floorplan.csv)")
        place[r]=(x,y,a,s)
# ---------------------------------------------------------------- copper objects: capsules (x1 y1 x2 y2 radius) and rectangles
ROT={0:(1,0,0,1),90:(0,-1,1,0),180:(-1,0,0,-1),270:(0,1,-1,0)}
caps={l:[] for l in("L1","L3","L6")}; rect={l:[] for l in("L1","L3","L6")}; padat={}
for r,(x,y,a,s) in place.items():
    if not(-42<x<9 and -16<y<16): continue
    m=ROT[a%360]
    for num,px,py,w,h,rnd in shapes[part[r]]:
        X=x+m[0]*px+m[1]*py; Y=y+m[2]*px+m[3]*py; W,H=(h,w) if a%180 else (w,h); n=pinnet.get(f"{r}.{num}",f"open {r}.{num}"); l="L6" if s=="bottom" else "L1"
        name=f"{r}.{num}"
        if (r,num) in padat: name+="+"
        padat.setdefault((r,num),(X,Y,W,H,rnd,l))
        (caps[l].append((X,Y,X,Y,W/2,n,name)) if rnd else rect[l].append((X-W/2,Y-H/2,X+W/2,Y+H/2,n,name)))
for n,l,x1,y1,x2,y2,w,g in T: caps[l].append((x1,y1,x2,y2,w/2,n,f"track {l} {x1} {y1} {x2} {y2}"))
for n,x,y,d,h,k in V:
    for l in caps: caps[l].append((x,y,x,y,d/2,n,f"via {x} {y}"))
for n,x,y in assumed:
    for l in caps: caps[l].append((x,y,x,y,.225,n,f"assumed via {x} {y}"))
for t in others:      # copper of the other blocks
    if t[0]=="track" and t[1] in caps: caps[t[1]].append((float(t[5])-ox,float(t[6])-oy,float(t[7])-ox,float(t[8])-oy,float(t[9])/2,t[2],"other track "+" ".join(t[5:9])))
    elif t[0]=="via":
        for l in caps: caps[l].append((float(t[5])-ox,float(t[6])-oy,float(t[5])-ox,float(t[6])-oy,float(t[9])/2,t[2],"other via "+" ".join(t[5:7])))
def seg2(P,Q): # distance between segments, arrays of x1 y1 x2 y2
    def pt(px,py,S):
        dx,dy=S[:,2]-S[:,0],S[:,3]-S[:,1]; L=dx*dx+dy*dy; t=np.where(L>0,((px-S[:,0])*dx+(py-S[:,1])*dy)/np.where(L>0,L,1),0).clip(0,1); return np.hypot(px-S[:,0]-t*dx,py-S[:,1]-t*dy)
    d=np.minimum.reduce([pt(P[:,0],P[:,1],Q),pt(P[:,2],P[:,3],Q),pt(Q[:,0],Q[:,1],P),pt(Q[:,2],Q[:,3],P)])
    o=lambda ax,ay,bx,by,cx,cy:(bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
    a=o(P[:,0],P[:,1],P[:,2],P[:,3],Q[:,0],Q[:,1]);b=o(P[:,0],P[:,1],P[:,2],P[:,3],Q[:,2],Q[:,3]);c=o(Q[:,0],Q[:,1],Q[:,2],Q[:,3],P[:,0],P[:,1]);e=o(Q[:,0],Q[:,1],Q[:,2],Q[:,3],P[:,2],P[:,3])
    d[(a*b<0)&(c*e<0)]=0; return d
def pairs(A,B,reach):
    out=[]; bx0=np.minimum(B[:,0],B[:,2]);bx1=np.maximum(B[:,0],B[:,2]);by0=np.minimum(B[:,1],B[:,3]);by1=np.maximum(B[:,1],B[:,3])
    for i,a in enumerate(A):
        k=np.nonzero((bx0<max(a[0],a[2])+reach)&(bx1>min(a[0],a[2])-reach)&(by0<max(a[1],a[3])+reach)&(by1>min(a[1],a[3])-reach))[0]; out.append(np.stack([np.full(len(k),i),k],1))
    return np.concatenate(out) if out else np.zeros((0,2),int)
mine=lambda name:name.startswith(("track","via"))     # copper of this plan
hits=[]; minimum={}; touch=defaultdict(list); count=0
def judge(kind,l,d,na,nb,a,b):
    global count
    count+=1; k=(kind,l)
    if d<minimum.get(k,(9,))[0]: minimum[k]=(d,na,a,nb,b)
    if d<CLEAR-EPS: hits.append((round(d,4),l,na,a,nb,b))
for l in caps:
    C=np.array([c[:4] for c in caps[l]]); R=np.array([c[4] for c in caps[l]]); N=[c[5] for c in caps[l]]; M=[c[6] for c in caps[l]]
    I=pairs(C,C,1.2); I=I[I[:,0]<I[:,1]]; d=seg2(C[I[:,0]],C[I[:,1]])-R[I[:,0]]-R[I[:,1]]
    for (i,j),q in zip(I,d):
        if N[i]!=N[j]:
            if q<.8 and (mine(M[i]) or mine(M[j])): judge("-".join(sorted((M[i].split()[0] if mine(M[i]) else "pad",M[j].split()[0] if mine(M[j]) else "pad"))),l,q,N[i],N[j],M[i],M[j])
        elif q<-1e-3: touch[N[i]].append(((l,M[i]),(l,M[j])))
    if rect[l]:
        E=np.array([q[:4] for q in rect[l]]); I=pairs(C,E,1.2)
        for i,j in I:
            x0,y0,x1,y1=E[j]; c=C[i:i+1]; inside=any(x0<=c[0][k]<=x1 and y0<=c[0][k+1]<=y1 for k in(0,2))
            q=0 if inside else min(seg2(c,np.array([e]))[0] for e in((x0,y0,x1,y0),(x1,y0,x1,y1),(x1,y1,x0,y1),(x0,y1,x0,y0))); q-=R[i]; n=rect[l][j][4]
            if n!=N[i]:
                if q<.8 and mine(M[i]): judge("pad-"+M[i].split()[0],l,q,N[i],n,M[i],rect[l][j][5])
            elif q<-1e-3: touch[n].append(((l,M[i]),(l,rect[l][j][5])))
if hits: bad(f"{len(hits)} clearance errors below {CLEAR} mm")
holes=[]
for i,a in enumerate(V):
    for b in V[i+1:]:
        d=math.hypot(a[1]-b[1],a[2]-b[2])
        if d<.9: holes.append((round(d-(a[4]+b[4])/2,3),a[0],b[0],a[1],a[2]))
for n,x,y in assumed:
    for b in V:
        d=math.hypot(x-b[1],y-b[2])
        if d<.9: holes.append((round(d-.1-b[4]/2,3),n,b[0],x,y))
if [h for h in holes if h[0]<.2495]: bad(f"{sum(h[0]<.2495 for h in holes)} hole pairs closer than 0.25 mm")
# ---------------------------------------------------------------- connection of every pin
def groups(net):
    par={}
    def find(a):
        par.setdefault(a,a)
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    for (la,a),(lb,b) in touch[net]:
        ka=a if a.startswith("via") else (la,a); kb=b if b.startswith("via") else (lb,b); par[find(ka)]=find(kb)
    return find
ddr=sorted(n for n in netpins if n.startswith("DDR_"))+["VREF_DDR"]; openpins=[]
for n in ddr:
    find=groups(n); roots={}
    for q in netpins[n]:
        r,num=q.split(".")
        if (r,num) not in padat: notes.append(f"{q} of {n} has no position yet"); continue
        l=padat[(r,num)][5] if (r,num) in padat else "L1"; roots[q]=find((l,q))
    if len(set(roots.values()))>1: openpins.append((n,roots.keys()))
if openpins: bad("open nets "+", ".join(n for n,_ in openpins))
# ---------------------------------------------------------------- graph per net: delay, length, layers, vias, stubs
byte={0:["DQ%d"%i for i in range(8)]+["DM0"],1:["DQ%d"%i for i in range(8,16)]+["DM1"]}
def graph(net):
    P=defaultdict(set); tr=[t for t in T if t[0]==net]; vi=[v for v in V if v[0]==net]; K=lambda x,y:(round(x,3),round(y,3))
    pd={q:padat[tuple(q.split("."))] for q in netpins[net] if tuple(q.split(".")) in padat}
    for t in tr: P[t[1]]|={K(t[2],t[3]),K(t[4],t[5])}
    for v in vi:
        for l in P: P[l].add(K(v[1],v[2]))
    G=defaultdict(list); isp=re.search(r"DQS|CK_",net)
    for n,l,x1,y1,x2,y2,w,g in tr:
        L=math.hypot(x2-x1,y2-y1); on=[]
        for p in P[l]:
            t=((p[0]-x1)*(x2-x1)+(p[1]-y1)*(y2-y1))/L/L
            if -2e-3/L<=t<=1+2e-3/L and math.hypot(p[0]-x1-t*(x2-x1),p[1]-y1-t*(y2-y1))<2e-3: on.append((t,p))
        on.sort()
        for (_,a),(_,b) in zip(on,on[1:]):
            d=math.dist(a,b); ps=d*(PAIR[l] if isp and l!="L1" else THIN[l] if w<.13 else SINGLE[l]); G[(l,a)].append(((l,b),d,ps,0)); G[(l,b)].append(((l,a),d,ps,0))
    for v in vi:
        for a in list(P):
            for b in list(P):
                if a<b and (a,K(v[1],v[2])) in G and (b,K(v[1],v[2])) in G:
                    ps=abs(DEPTH[a]-DEPTH[b])*BARREL; ka,kb=(a,K(v[1],v[2])),(b,K(v[1],v[2])); G[ka].append((kb,0,ps,1)); G[kb].append((ka,0,ps,1))
    for q,(x,y,w,h,rnd,l) in pd.items():
        for k in list(G):
            if k[0]==l and (math.hypot(k[1][0]-x,k[1][1]-y)<=w/2 if rnd else abs(k[1][0]-x)<=w/2 and abs(k[1][1]-y)<=h/2):
                d=math.hypot(k[1][0]-x,k[1][1]-y); G[("pin",q)].append((k,d,d*THIN[l],0)); G[k].append((("pin",q),d,d*THIN[l],0))
    return G
def walk(G,a,b):
    D={a:0}; prev={}; H=[(0,0,a)]; c=0
    while H:
        d,_,u=heapq.heappop(H)
        if u==b: break
        if d>D[u]: continue
        for v,L,ps,via in G[u]:
            if v[0]=="pin" and v!=b: continue
            if d+ps<D.get(v,1e18): D[v]=d+ps; prev[v]=(u,L,ps,via); c+=1; heapq.heappush(H,(D[v],c,v))
    if b not in D: return None
    p=[b]; L=0; n=0; per=defaultdict(float); u=b
    while u!=a: q,l,ps,via=prev[u]; L+=l; n+=via; per[u[0] if u[0]!="pin" else q[0]]+=l; u=q; p.append(u)
    return D[b],L,n,dict(per),p[::-1]
info={}
for n in ddr:
    f=[q for q in netpins[n] if q.startswith("U301.")]; d=[q for q in netpins[n] if q.startswith("U401.")]
    if not f or not d or n=="VREF_DDR": continue
    G=graph(n); w=walk(G,("pin",f[0]),("pin",d[0]))
    if not w: bad(f"{n} has no way from U301 to U401"); continue
    s=n[4:]; o=dict(net=n,delay=w[0]+pkg[n],mm=w[1],vias=w[2],per=w[3],pkg=pkg[n],stub=0,tail=0); info[s]=o
    r=[q for q in netpins[n] if q[0]=="R"]
    if r:
        z=walk(G,("pin",d[0]),("pin",r[0]))
        if z:
            o["tail"]=z[1]; on=set(w[4]); common=0; last=("pin",d[0])   # stub: how far the way on runs back along the way in
            for a,b in zip(z[4],z[4][1:]):
                if b in on: common=sum(math.dist(p[1],q[1]) if p[0]!="pin" and q[0]!="pin" and p[0]==q[0] else 0 for p,q in zip(z[4],z[4][1:z[4].index(b)+1]))
                else: break
            o["stub"]=common
    total=sum(math.hypot(t[4]-t[2],t[5]-t[3]) for t in T if t[0]==n); o["loose"]=total-w[1]-o["tail"]+o["stub"]
for b,l in((0,"L3"),(1,"L6")):
    for s in byte[b]+[f"DQS{b}_P",f"DQS{b}_N"]:
        if s not in info: continue
        o=info[s]; main=max(o["per"],key=o["per"].get); nv=sum(1 for v in V if v[0]==o["net"])
        used={t[1] for t in T if t[0]==o["net"]}
        if main!=l or used-{"L1",l}: bad(f"{s} runs on {sorted(used)}")
        if nv!=2 or o["vias"]!=2: bad(f"{s} has {nv} vias")
# ---------------------------------------------------------------- widths outside the ball fields plus 2 mm
u4=place["U401"]; free=lambda x,y:(abs(x)<=9.7 and abs(y)<=9.7) or (abs(x-u4[0])<=5.37 and abs(y-u4[1])<=8.17)   # rooms of tools/pcb/rules/rooms.txt
thin=0; thinL=defaultdict(float)
for n,l,x1,y1,x2,y2,w,g in T:
    if not re.match(r"DDR_(DQ|DM|A\d|BA|RAS|CAS|WE|CS|CKE|ODT|CK_[PN])",n) or g=="reserve": continue
    need=WIDEP[l] if re.search(r"DQS|CK_[PN]",n) else WIDE[l]
    if w<.1-1e-9: bad(f"{n} width {w}")
    if w<need-1e-6:
        x1,y1,x2,y2=(v for v in(x1,y1,x2,y2))
        L=math.hypot(x2-x1,y2-y1); k=max(2,int(L/.05)); out=sum(not free(x1+(x2-x1)*i/k,y1+(y2-y1)*i/k) for i in range(k+1))/(k+1)*L
        if out>.02: thinL[n]+=out
if sum(thinL.values())>0: 
    (bad if max(thinL.values())>.15 else notes.append)(f"{sum(thinL.values()):.2f} mm of narrow track outside the breakout: "+", ".join(f"{k[4:]} {v:.2f}" for k,v in sorted(thinL.items(),key=lambda a:-a[1])[:8]))
for n,x,y,d,h,k in V:
    ins=(abs(x)<=9.7-d/2+1e-6 and abs(y)<=9.7-d/2+1e-6) or (abs(x-u4[0])<=5.37-d/2+1e-6 and abs(y-u4[1])<=8.17-d/2+1e-6)
    if (n=="GND" or n[0]=="+") and not ins and (d<.6 or h<.3): bad(f"{n} via {x} {y} outside the rooms is only {d}/{h}")
for n,l,x1,y1,x2,y2,w,g in T:
    if (n=="GND" and w<.15-1e-9) or (n=="+1V35" and w<.2-1e-9): bad(f"{n} track {x1} {y1} only {w} wide")
near=[]      # VREF_DDR keeps 0.5 mm to other tracks and vias outside the rooms
for l in caps:
    A=[c for c in caps[l] if c[5]=="VREF_DDR" and mine(c[6])]; B=[c for c in caps[l] if c[5]!="VREF_DDR" and not re.fullmatch(r"U301\..*|U401\..*",c[6])]
    if not A or not B: continue
    Bn=np.array([c[:4] for c in B]); Br=np.array([c[4] for c in B])
    for a in A:
        L=math.hypot(a[2]-a[0],a[3]-a[1]); k=max(1,int(L/.1))
        for i in range(k+1):
            x,y=a[0]+(a[2]-a[0])*i/k,a[1]+(a[3]-a[1])*i/k
            if free(x,y): continue
            d=(seg2(np.repeat([[x,y,x,y]],len(B),0),Bn)-Br).min()-a[4]; near.append((d,l,round(x,2),round(y,2)))
if near and min(near)[0]<.5-EPS: bad(f"VREF_DDR only {min(near)[0]:.3f} mm from other copper outside the rooms at {min(near)[1:]}")
# ---------------------------------------------------------------- pairs
prs={}
for q in("DQS0","DQS1","CK"):
    for tag in(q,q+"t"):
        P=[t for t in T if t[0]==f"DDR_{q}_P" and t[1]!="L1" and t[7] in(tag,"CK_tail" if tag=="CKt" else tag)]; N=[t for t in T if t[0]==f"DDR_{q}_N" and t[1]!="L1" and t[7] in(tag,"CK_tail" if tag=="CKt" else tag)]
        if not P or not N: continue
        gaps=[];un=0;tot=0; S=np.array([t[2:6] for t in N]); W=np.array([t[6] for t in N])
        for t in P:
            L=math.hypot(t[4]-t[2],t[5]-t[3]); k=max(1,int(L/.05))
            for i in range(k):
                x,y=t[2]+(t[4]-t[2])*(i+.5)/k,t[3]+(t[5]-t[3])*(i+.5)/k; g=(seg2(np.repeat([[x,y,x,y]],len(S),0),S)-W/2).min()-t[6]/2; tot+=L/k
                if g>.25: un+=L/k
                gaps.append(g)
        prs[tag]=(tot,un,min(gaps))
# ---------------------------------------------------------------- windows
rowsout=[]; worst={}
def row(s,group,ref,lo,hi):
    o=info.get(s)
    if not o: return
    d=o["delay"]-ref; ok=lo-1e-6<=d<=hi+1e-6; rowsout.append([s,group,round(o["pkg"],1),round(o["mm"],2),o["vias"],"+".join(f"{l} {v:.1f}" for l,v in sorted(o["per"].items()) if v>.005),round(o["delay"],1),round(d,1),lo,hi,"ok" if ok else "MISS",round(o["stub"],2),round(o["tail"],1)])
    if group not in worst or max(d-hi,lo-d)>worst[group][0]: worst[group]=(max(d-hi,lo-d),s,d)
    if not ok: bad(f"{s} {d:+.1f} ps, window {lo} to {hi}")
have=lambda *a:all(x in info for x in a)
for q in('DQS0','DQS1','CK'):
    if not have(q+'_P',q+'_N'): bad(f'{q} incomplete, its group was not judged')
mid={q:(info[q+"_P"]["delay"]+info[q+"_N"]["delay"])/2 for q in("DQS0","DQS1","CK") if have(q+"_P",q+"_N")}
for b in(0,1):
    if f"DQS{b}" in mid:
        for s in byte[b]: row(s,f"byte {b} to DQS{b}",mid[f"DQS{b}"],-10,10)
for q in mid: row(q+"_P",f"halves of {q}",info[q+"_N"]["delay"],-5,5)
if "CK" in mid:
    for b in(0,1):
        if f"DQS{b}" in mid:
            for h in "PN": row("CK_"+h,f"CK after DQS{b}",max(info[f"DQS{b}_P"]["delay"],info[f"DQS{b}_N"]["delay"]),50,1600)
    for s in[f"A{i}" for i in range(15)]+["BA0","BA1","BA2","RAS_N","CAS_N","WE_N","CS_N","CKE","ODT"]: row(s,"address to CK",mid["CK"],-100,50)
# ---------------------------------------------------------------- ground vias, reference area
g=[(v[1],v[2]) for v in V if v[0]=="GND"]+[(x,y) for n,x,y in assumed if n=="GND"]; sig=[v for v in V if v[5]=="signal"]; lone=[]
for v in sig:
    d=min(math.hypot(v[1]-x,v[2]-y) for x,y in g)
    if d>1.27: lone.append(f"{v[0][4:]} {v[1]} {v[2]} ({d:.2f})")
poly=[(x-ox,y-oy) for x,y in json.load(open(DOC/"l4_regions.json"))["regions"]["+1V35"]]
def inside(x,y):
    c=False
    for (x1,y1),(x2,y2) in zip(poly,poly[1:]+poly[:1]):
        if (y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1)+x1: c=not c
    return c
E=np.array([[*a,*b] for a,b in zip(poly,poly[1:]+poly[:1])]); out3=0; near3=defaultdict(float)
for n,l,x1,y1,x2,y2,w,gg in T:
    if l!="L3": continue
    L=math.hypot(x2-x1,y2-y1);k=max(1,int(L/.1))
    for i in range(k):
        x,y=x1+(x2-x1)*(i+.5)/k,y1+(y2-y1)*(i+.5)/k
        if not inside(x,y): out3+=L/k
        elif seg2(np.repeat([[x,y,x,y]],len(E),0),E).min()-w/2<.76: near3[n]+=L/k
# ---------------------------------------------------------------- report
if len(sys.argv)>2:
    with open(sys.argv[2],"w",newline="",encoding="utf-8") as f: c=csv.writer(f); c.writerow("net,group,package_ps,mm_U301_to_U401,vias,mm_per_layer,delay_ps,difference_ps,limit_low_ps,limit_high_ps,result,stub_mm,tail_mm".split(",")); c.writerows(rowsout)
print(f"{len(T)} tracks, {len(V)} vias, {len(assumed)} assumed vias, {count} neighbouring pairs of copper measured"); print("smallest gaps, mm:"); 
for (k,l),m in sorted(minimum.items()): print(f"   {k:11} {l}  {m[0]:.4f}  {m[1]} {m[2]} | {m[3]} {m[4]}")
for h in sorted(hits)[:int(sys.argv[3]) if len(sys.argv)>3 else 12]: print("   ERROR",*h)
print("smallest wall between holes, mm:",sorted(holes)[:2]); print("open nets:",", ".join(n for n,_ in openpins) or "none","of",len(ddr))
print("worst per group:"); 
for k,(m,s,d) in worst.items(): print(f"   {k:18} {s:6} {d:+7.1f} ps, {-m:.1f} ps inside the limit" if m<=0 else f"   {k:18} {s:6} {d:+7.1f} ps, OUTSIDE by {m:.1f} ps")
print("arrival at U401, ps:",{q:round(v,1) for q,v in mid.items()})
for q,(t,u,m) in prs.items(): print(f"   pair {q:5} {t:.1f} mm, {u:.1f} mm of it wider than 0.25 mm apart, smallest gap {m:.3f}")
print("signal vias",len(sig),"without a ground via within 1.27 mm:",len(lone),"; ".join(lone[:60])); print(f"L3 outside the +1V35 area {out3:.2f} mm, closer than 0.76 mm to its edge {sum(near3.values()):.1f} mm",{k[4:]:round(v,1) for k,v in near3.items()})
st=sorted(((o['stub'],s) for s,o in info.items()),reverse=True)[:4]; print("longest stubs at U401, mm:",[(s,round(v,2)) for v,s in st],"loose track, mm:",[(s,round(o['loose'],2)) for s,o in info.items() if abs(o['loose'])>.05])
print("moved parts:",*moved,sep="\n   "); [print("note:",n) for n in notes]
print("RESULT:","PASS" if not fails else f"{len(fails)} FAILED"); [print("  -",m) for m in fails[:40]]; sys.exit(bool(fails))
