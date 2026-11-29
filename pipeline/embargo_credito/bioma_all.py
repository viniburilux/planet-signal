# uso: python3 bioma_all.py  (gera bioma_{UF}_all.json: seq do termo -> bioma IBGE 1:250 mil)
import shapefile,json
from shapely.geometry import shape,Point
r=shapefile.Reader('bioma/lm_bioma_250.shp',encoding='latin1')
B=[(shape(s.shape.__geo_interface__),s.record) for s in r.shapeRecords()]
for UF in('BA','MA','MG'):
    E=json.load(open(f'emb_{UF}_all.json')); out={}
    for e in E:
        if not e['pt']: out[e['seq']]='';continue
        p=Point(e['pt']);out[e['seq']]=next((str(rec[0]) for g,rec in B if g.contains(p)),'')
    json.dump(out,open(f'bioma_{UF}_all.json','w'))
