import numpy as np, cv2, json
c=json.load(open('camara.json')); f=c['f']; K=np.array([[f,0,960],[0,f,540],[0,0,1.]]); R=np.array(c['R']); t=np.array(c['tvec']); C=(-R.T@t).ravel()
def ray(u,v,z):
    d=R.T@np.linalg.inv(K)@np.array([u,v,1.]); s=(z-C[2])/d[2]; return (C+s*d).round(3)
P={'C':C.round(3)}
P['manoI']=ray(755,555,0); P['manoD']=ray(1065,578,0)
P['pieI']=ray(805,870,-0.78); P['pieD']=ray(945,870,-0.78)
for i,u in enumerate([808,855,900,955,1000]): P[f'negra{i+1}']=ray(u,573,0)
P['blanca1']=ray(883,630,0); P['blanca2']=ray(915,635,0)
P['urna_centro']=ray(1185,690,0)
P['cuenco_negras']=ray(728,605,0)
P['bola_suelo_P65']=ray(876,855,-0.78)
P['pata_trasera']=ray(855,840,-0.78)
P['pancracio_P55_pies']=ray(1890,1060,-0.78)
for k,v in P.items(): print(k,v)
json.dump({k:v.tolist() for k,v in P.items()},open('puntos.json','w'))
