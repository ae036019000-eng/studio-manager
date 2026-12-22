"""שלב 1: סימולציה עם מראות מלאכותיות. שום מספר כאן אינו מדידה של המראות האמיתיות."""
import json, time, numpy as np
from concurrent.futures import ProcessPoolExecutor
from numba import njit
from shapely.geometry import Polygon

R = {0:[0],1:[0,1,2,5],2:range(6),3:range(7),4:range(6),5:range(6),6:range(5),7:range(6),
     8:range(6),9:range(1,7),10:range(5),11:[1,3,4,5],12:[4]}
L = {1:[0],2:[0],3:[0,1],4:[0],5:[0,1],6:[0,1],7:[0]}
SLOTS = [('R',r,c) for r in R for c in R[r]] + [('L',r,c) for r in L for c in L[r]]
N = len(SLOTS); assert N == 73 and sum(s[0]=='R' for s in SLOTS) == 63
W = 180.0; RAD = W/np.sqrt(3)                       # הנחה: נומינלי = משושה משוכלל ברוחב 180
ANG = np.radians(30+60*np.arange(6)); U = np.c_[np.cos(ANG),np.sin(ANG)]; NOM = RAD*U
WT, REG = 0.25, 0.05                                # משקל החלקה לאורך התפר, עיגון לרשת
GLUE_XY, GLUE_ROT = 0.5, np.radians(0.2)            # הנחה: טעות הדבקה ידנית (סטיית תקן)
S_LIST, GAPS = [1,2,4,7], [2,3,4,5,6]

def centers(g):
    P = W+g; out=[]
    for w,r,c in SLOTS:
        x = (c+.5+(0 if r%2 else .5))*P
        out.append((x if w=='R' else -x, r*P*np.sqrt(3)/2))
    return np.array(out)

def topology():
    C = centers(0); seams=[]; corner=[]
    for i in range(N):
        for k in range(3):
            n = np.array([np.cos(np.pi/3*k),np.sin(np.pi/3*k)])
            for j in np.where(np.hypot(*(C-C[i]-W*n).T)<1)[0]:
                if SLOTS[i][0]==SLOTS[j][0]: seams.append((i,j,k))
        w,r,c = SLOTS[i]
        if r%2 and c==0: corner.append((i,3 if w=='R' else 0))
    return seams, corner
SEAMS, CORNER = topology()

def ends(k): return [((k-1)%6,(k+3)%6), (k%6,(k+2)%6)]  # (קודקוד ב-A, קודקוד מולו ב-B)

def build():
    A=[]; B=[]; kind=[]
    def row(terms, u, w, kd):
        a=np.zeros(12*N); b=np.zeros(3*N)
        for s,v,sg in terms:
            a[12*s+2*v:12*s+2*v+2]=sg*w*u
            J=np.array([[1,0,-NOM[v,1]/100],[0,1,NOM[v,0]/100]])
            b[3*s:3*s+3]=sg*w*(u@J)
        A.append(a);B.append(b);kind.append(kd)
    for i,j,k in SEAMS:
        n=np.array([np.cos(np.pi/3*k),np.sin(np.pi/3*k)]); t=np.array([-n[1],n[0]])
        for va,vb in ends(k):
            row([(j,vb,1),(i,va,-1)],n,1,0); row([(j,vb,1),(i,va,-1)],t,np.sqrt(WT),1)
    for i,k in CORNER:
        n=np.array([np.cos(np.pi/3*k),0.])
        for v in ((k-1)%6,k%6): row([(i,v,-1)],n,1,0)
    return np.array(A),np.array(B),np.array(kind)
A,B,KIND = build()
M = A.T@A - A.T@B@np.linalg.solve(B.T@B+REG*np.eye(3*N), B.T@A)
M = np.ascontiguousarray((M+M.T)/2)

@njit(cache=True)
def anneal(M, D, asg, rot, swap, iters, seed):
    np.random.seed(seed); n=len(asg); d=np.zeros(12*n)
    for s in range(n): d[12*s:12*s+12]=D[asg[s],rot[s]]
    h=M@d; cost=d@h; T0=cost/n*.5; idx=np.zeros(24,np.int64); dl=np.zeros(24)
    best=cost; ba=asg.copy(); br=rot.copy()
    for it in range(iters):
        T=T0*(1e-4)**(it/iters); i=np.random.randint(n); j=i; m=12
        ri=np.random.randint(6); rj=ri
        if swap and np.random.random()<.7:
            j=np.random.randint(n)
            if j==i: continue
            m=24; rj=np.random.randint(6)
        ai,aj=asg[j],asg[i]
        for q in range(12):
            idx[q]=12*i+q; dl[q]=D[ai,ri,q]-d[12*i+q]
            if m==24: idx[12+q]=12*j+q; dl[12+q]=D[aj,rj,q]-d[12*j+q]
        dc=0.
        for p in range(m):
            z=2*h[idx[p]]
            for q in range(m): z+=M[idx[p],idx[q]]*dl[q]
            dc+=dl[p]*z
        if dc<0 or np.random.random()<np.exp(-dc/T):
            for p in range(m):
                d[idx[p]]+=dl[p]; h+=M[idx[p]]*dl[p]
            asg[i]=ai; rot[i]=ri
            if m==24: asg[j]=aj; rot[j]=rj
            cost+=dc
            if cost<best-1e-9: best=cost; ba[:]=asg; br[:]=rot
    return best,ba,br

def rotations(dev):
    D=np.zeros((N,6,12))
    for r in range(6):
        c,s=np.cos(r*np.pi/3),np.sin(r*np.pi/3); Q=np.array([[c,-s],[s,c]])
        D[:,r]=np.roll(dev@Q.T,r,axis=1).reshape(N,12)
    return D

def poses(d):                                       # הזזה וסיבוב קטנים, עם דגש על התפר הגרוע
    w=np.ones(len(A)); 
    for _ in range(25):
        p=-np.linalg.solve((B*w[:,None]).T@B+REG*np.eye(3*N),(B*w[:,None]).T@(A@d))
        e=np.where(KIND==0,A@d+B@p,0); s=np.sqrt((e[KIND==0]**2).mean())
        w=.5*w+.5*(1+(np.abs(e)/(2*s))**4)
    return p.reshape(N,3)

def polys(d,p,g,S,noise):
    C=centers(g); th=p[:,2]*S/100+noise[:,2]
    c,s=np.cos(th),np.sin(th); V=NOM+S*d.reshape(N,6,2)
    X=c[:,None]*V[...,0]-s[:,None]*V[...,1]; Y=s[:,None]*V[...,0]+c[:,None]*V[...,1]
    return np.stack([X,Y],-1)+(C+S*p[:,:2]+noise[:,:2])[:,None]

def gaps_of(V):
    out=[]
    for i,j,k in SEAMS:
        n=np.array([np.cos(np.pi/3*k),np.sin(np.pi/3*k)])
        out.append([n@(V[j,vb]-V[i,va]) for va,vb in ends(k)])
    return np.array(out)

METHODS=['grid','random','rotate','full']
def one(seed):
    rng=np.random.default_rng(seed)
    # S=1: ל-95% מהפאות סטייה עד ±1 מ"מ => סטיית תקן פאה 0.5 => קודקוד 0.5/sqrt2
    dev=rng.normal(0,.5/np.sqrt(2),(N,6,2)); D=rotations(dev)
    edge=np.linalg.norm(np.roll(NOM+dev,-1,1)-(NOM+dev),axis=2)-RAD
    asg=rng.permutation(N); rot=rng.integers(0,6,N); sol={}
    def runs(swap,it): return [anneal(M,D,asg.copy(),rot.copy(),swap,it,1000*seed+q) for q in range(2)]
    r1=runs(False,300_000); r2=runs(True,3_000_000)
    pick={'grid':(asg,rot),'random':(asg,rot),'rotate':min(r1,key=lambda r:r[0])[1:],'full':min(r2,key=lambda r:r[0])[1:]}
    nz=rng.normal(size=(N,3))*[GLUE_XY,GLUE_XY,GLUE_ROT]
    res=[];draw={}
    for m,(a,r) in pick.items():
        d=D[a,r].ravel(); p=np.zeros((N,3)) if m=='grid' else poses(d)
        for S in S_LIST:
            for g in GAPS:
                for glue in (0,1):
                    V=polys(d,p,g,S,nz*glue); G=gaps_of(V); e=G-g
                    PG=[Polygon(v) for v in V]
                    ov=sum(PG[i].intersection(PG[j]).area>.01 for i,j,_ in SEAMS)  # בדיקה עצמאית
                    res.append(dict(seed=seed,m=m,S=S,g=g,glue=glue,sd=e.std(),p95=np.percentile(abs(e),95),
                      worst=abs(e).max(),taper=np.abs(G[:,0]-G[:,1]).mean(),mn=G.min(),lt=(G.min(1)<1.5).mean(),
                      vis=(abs(e).max(1)>1.5).mean(),ov=ov))
                    if seed==0 and glue: draw[f'{m}|{S}|{g}']=np.round(V,1).tolist()
    return res,draw,edge.std(),[r[0] for r in r2],abs(edge).max()

if __name__=='__main__':
    t=time.time(); one(99)
    with ProcessPoolExecutor(4) as ex: out=list(ex.map(one,range(12)))
    res=[r for o in out for r in o[0]]
    print('seams',len(SEAMS),'edge sd @S=1',np.mean([o[2] for o in out]),'max',max(o[4] for o in out),
          'SA seeds agree',[np.round(o[3],2).tolist() for o in out[:4]])
    def q(k,**f): return np.array([r[k] for r in res if all(r[a]==b for a,b in f.items())])
    for glue in (0,1):
        print('glue',glue,'(g=4)  sd / p95 / worst / taper / %seams off>1.5')
        for S in S_LIST:
            print(S,*[f"{m}: "+' '.join(f"{q(k,m=m,S=S,g=4,glue=glue).mean():.2f}" for k in('sd','p95','worst','taper','vis')) for m in METHODS],sep=' | ')
    print('glued: %seams<1.5mm , mean overlaps, walls with overlap/12')
    for S in S_LIST:
        for m in METHODS: print(S,m,*[f"g{g}: {100*q('lt',m=m,S=S,g=g,glue=1).mean():.0f}% {q('ov',m=m,S=S,g=g,glue=1).mean():.1f} {(q('ov',m=m,S=S,g=g,glue=1)>0).sum()}" for g in GAPS],sep=' | ')
    json.dump(res,open('sim_results.json','w'))
    json.dump(dict(slots=SLOTS,walls=out[0][1]),open('sim_draw.json','w'),separators=(',',':'))
    V=np.array(out[0][1]['full|7|6']); print('extent R x,y',V[:63].reshape(-1,2).max(0),V[:63].reshape(-1,2).min(0),'time',time.time()-t)
