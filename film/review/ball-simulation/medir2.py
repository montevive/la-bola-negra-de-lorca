import json,math,sys
for d in sys.argv[1:]:
    r=json.load(open(d+'/registro.json')); m=r['mesa']
    caen=[];mov=[]
    for k,v in r['bolas'].items():
        if v[-1][2]<-0.1: caen.append((k,[round(v[-1][0],2),round(v[-1][1],2)]))
        else: mov.append(math.dist([v[0][i]-m[0][i] for i in range(2)],[v[-1][i]-m[-1][i] for i in range(2)])*100)
    print(d,'mesa %.1f cm'%(math.dist(m[0][:2],m[-1][:2])*100),'caen',caen,'otras se mueven máx %.1f cm'%max(mov))
