"""מדידת מראה מתמונה: python3 measure.py img thickness_mm [focal35]"""
import cv2, sys, numpy as np
from PIL import Image
from scipy.optimize import least_squares
from make_sheet import POS,S,D
def measure(path,T,f35=None,dbg=None,verbose=True):
    im=cv2.imread(path); h,w=im.shape[:2]; g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    if f35 is None: f35=Image.open(path).getexif().get_ifd(0x8769).get(41989)
    P=cv2.aruco.DetectorParameters(); P.cornerRefinementMethod=cv2.aruco.CORNER_REFINE_SUBPIX; P.cornerRefinementWinSize=3
    c,i,_=cv2.aruco.ArucoDetector(D,P).detectMarkers(g)
    ip=np.array(c,float).reshape(-1,2); op=np.array([[(x,y,0),(x+S,y,0),(x+S,y+S,0),(x,y+S,0)] for x,y in (POS[k] for k in i.ravel())],float).reshape(-1,3)
    f=(f35 or 26)*np.hypot(w,h)/43.27; K=np.array([[f,0,w/2],[0,f,h/2],[0,0,1]])
    _,rv,tv=cv2.solvePnP(op,ip,K,None); r=cv2.projectPoints(op,rv,tv,K,None)[0][:,0]-ip
    Rm=cv2.Rodrigues(rv)[0]; cam=(-Rm.T@tv).ravel()
    H,_=cv2.findHomography(op[:,:2],ip)
    res=(cv2.perspectiveTransform(op[None,:,:2],H)[0]-ip); mmpx=S/np.linalg.norm(ip[1]-ip[0])
    # מפת בהירות ביישור לדף
    k=10; W=cv2.warpPerspective(g,np.array(H)@np.diag([1/k,1/k,1]),(210*k,297*k),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP).astype(float)
    mask=(W<170).astype('uint8'); 
    for x,y in POS: mask[int((y-3)*k):int((y+S+3)*k),int((x-3)*k):int((x+S+3)*k)]=0
    mask=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((9,9)))
    ct=max(cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea)
    hull=cv2.convexHull(ct); q=None
    for e in np.linspace(5,80,60):
        a=cv2.approxPolyDP(hull,e,True)
        if len(a)==6: q=a[:,0].astype(float); break
    if q is None: raise SystemExit('לא זוהה משושה')
    if cv2.contourArea(q.astype(np.float32),True)<0: q=q[::-1]
    q=np.roll(q,-int(np.argmin(q[:,1])),0); ctr=q.mean(0); L=[];fit=[]
    for a,b in zip(q,np.roll(q,-1,0)):
        d=(b-a)/np.linalg.norm(b-a); n=np.array([-d[1],d[0]]); n*=np.sign(n@((a+b)/2-ctr)); pts=[]
        for u in np.linspace(.08,.92,120):
            p=a+u*(b-a); s=np.arange(-35,36,1.); prof=cv2.remap(W.astype(np.float32),(p[0]+s*n[0]).astype(np.float32)[None],(p[1]+s*n[1]).astype(np.float32)[None],1)[0]
            hi=np.median(prof[-12:]); lo=prof[25:45].min(); th=(hi+lo)/2; up=prof>th
            # מתחילים מהפס הכהה של שפת הזכוכית והחוצה, כדי להתעלם מהקו המקווקו המודפס ומברק
            z=[j for j in range(15+int(prof[15:55].argmin()),69) if not up[j] and up[j+1]]
            if z: j=z[0]; pts.append(p+n*(s[j]+(th-prof[j])/(prof[j+1]-prof[j])))
        pts=np.array(pts); 
        for _ in range(3):
            m=pts.mean(0); vv=np.linalg.svd(pts-m)[2]; e=(pts-m)@vv[1]; pts=pts[abs(e)<max(2.5*e.std(),.3)]
        m=pts.mean(0)/k; n=vv[1]*np.sign(vv[1]@n); fit.append(e.std()/k)
        # צללית: צד שפונה למצלמה נראה בגובה הדף, צד נגדי בגובה הגב
        if n@(cam[:2]-m)<0: m=m+(cam[:2]-m)*T/abs(cam[2]); z='גב'
        else: z='דף'
        L.append((n,n@m,z))
    V=np.array([np.linalg.solve([L[j-1][0],L[j][0]],[L[j-1][1],L[j][1]]) for j in range(6)])
    edge=np.linalg.norm(np.roll(V,-1,0)-V,axis=1); v1=V-np.roll(V,-1,0)
    ang=[np.degrees(np.arccos(np.clip(np.dot(V[j-1]-V[j],V[(j+1)%6]-V[j])/np.linalg.norm(V[j-1]-V[j])/np.linalg.norm(V[(j+1)%6]-V[j]),-1,1))) for j in range(6)]
    width=[abs((L[j][0]-L[j+3][0])/2@((V[j]+V[(j+1)%6])/2-(V[j+3]+V[(j+4)%6])/2)) for j in range(3)]
    diag=[np.linalg.norm(V[j]-V[j+3]) for j in range(3)]
    if verbose:
        print('px',w,h,'f35',f35,'markers',len(i),'mm/px %.3f'%mmpx,'cam',cam.round(0),'homog rms mm %.3f'%(np.sqrt((res**2).sum(1).mean())*mmpx),'pnp rms %.3f'%(np.sqrt((r**2).sum(1).mean())*mmpx))
        print('T',T,'edges',edge.round(2),'angles',np.round(ang,2),'\n widths',np.round(width,2),'diag',np.round(diag,2),'line rms',np.round(fit,3),[l[2] for l in L])
    if dbg:
        o=cv2.cvtColor(W.clip(0,255).astype('uint8'),cv2.COLOR_GRAY2BGR); cv2.polylines(o,[np.round(V*k).astype(int)],True,(0,0,255),1); cv2.imwrite(dbg,o)
    return V,edge,ang,width,diag
if __name__=='__main__': measure(sys.argv[1],float(sys.argv[2]),float(sys.argv[3]) if len(sys.argv)>3 else None,sys.argv[4] if len(sys.argv)>4 else None)
