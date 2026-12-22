#!/bin/zsh
# corre2.sh <ymin> <dir> [render 0/1]  (walk v2: claves2.py)
cd ${0:a:h}
python3 claves2.py $1 $2.json >/dev/null
python3 - $2 $3 <<'PY'
import json,sys; p=json.load(open(sys.argv[1]+'.json')); p['render']=sys.argv[2]=='1'; json.dump(p,open(sys.argv[1]+'.json','w'))
PY
rm -rf $2 && mkdir -p $2 && timeout 1500 /Applications/Blender.app/Contents/MacOS/Blender -b -P escena.py -- $2.json $2 2>&1 | grep -E "Error" | tail -3
python3 - $2 <<'PY'
import json,sys;r=json.load(open(sys.argv[1]+'/registro.json'))
m=r['mesa'];print(sys.argv[1],'mesa desplazada (cm)',[round((m[-1][i]-m[0][i])*100,1) for i in range(2)])
for k,v in r['bolas'].items():
    z=[p[2] for p in v]; cae=next((i+1 for i,q in enumerate(z) if q<-0.1),None)
    if cae: print(' ',k,'final',[round(x,3) for x in v[-1]],'cae en fotograma',cae)
PY
