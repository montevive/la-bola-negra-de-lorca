import numpy as np, cv2, json
W,H=1920,1080; cx,cy=W/2,H/2
L=np.array([480,597.]); N=np.array([1210,898.]); R=np.array([1590,712.])
def vp(a,b,c,d):
    A=np.cross([*a,1],[*b,1]); B=np.cross([*c,1],[*d,1]); p=np.cross(A,B); return p[:2]/p[2]
best=None
for kx in np.arange(780,960,4):
  for ky in np.arange(420,560,3):
    K=np.array([kx,ky])
    v1=vp(L,N,K,R); v2=vp(L,K,N,R)
    a=np.array([v1[0]-cx,v1[1]-cy]); b=np.array([v2[0]-cx,v2[1]-cy])
    f2=-(a@b)
    if f2<=0: continue
    f=np.sqrt(f2)
    if not 900<f<3500: continue
    img=np.array([L,N,R,K]); 
    Lm=1.8; Wm=0.893
    obj=np.array([[0,0,0],[Lm,0,0],[Lm,Wm,0],[0,Wm,0]],float)
    Km=np.array([[f,0,cx],[0,f,cy],[0,0,1.]])
    ok,rv,tv=cv2.solvePnP(obj,img,Km,None,flags=cv2.SOLVEPNP_IPPE)
    q,_=cv2.projectPoints(obj,rv,tv,Km,None); e=np.abs(q.reshape(-1,2)-img).max()
    Rm,_=cv2.Rodrigues(rv); C=(-Rm.T@tv).ravel()
    # no roll: the camera's x axis is horizontal (world z is vertical)
    roll=abs(Rm[0]@np.array([0,0,1.]))
    cost=e+200*roll+ (0 if C[2]>0.3 else 100)
    if best is None or cost<best[0]: best=(cost,kx,ky,f,e,roll,rv,tv,C)
c,kx,ky,f,e,roll,rv,tv,C=best
print('K',kx,ky,'f',round(f),'err px',round(e,2),'roll',round(roll,3),'cam',C.round(2))
Rm,_=cv2.Rodrigues(rv)
json.dump({'f':f,'L':1.8,'W':0.893,'rvec':rv.ravel().tolist(),'tvec':tv.ravel().tolist(),'R':Rm.tolist(),'K':[float(kx),float(ky)]},open('camara.json','w'))
