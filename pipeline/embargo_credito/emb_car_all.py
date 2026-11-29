import csv,json,re,os,subprocess,urllib.parse,time,sys
from concurrent.futures import ThreadPoolExecutor
from shapely import wkt
csv.field_size_limit(10**9)
UF=os.environ.get('UF','BA'); DESDE=os.environ.get('DESDE','1900-01-01')
rows=[]
for r in csv.DictReader(open('/downloads/radar/ib/te_new.csv',encoding='utf-8-sig',errors='replace'),delimiter=';'):
    if r['UF']!=UF: continue
    d=r['DAT_EMBARGO'][:10]
    if d.startswith('2925'): d='2025'+d[4:]
    if d<DESDE: continue
    pt=None
    try:
        if r['GEOM_AREA_EMBARGADA']:
            g=wkt.loads(r['GEOM_AREA_EMBARGADA']); c=g.representative_point(); pt=(c.x,c.y)
        elif r['NUM_LONGITUDE_TAD']: pt=(float(r['NUM_LONGITUDE_TAD']),float(r['NUM_LATITUDE_TAD']))
    except Exception: pass
    rows.append(dict(seq=r['SEQ_TAD'],num=r['NUM_TAD'],d=d,doc=re.sub(r'\D','',r['CPF_CNPJ_EMBARGADO']),mun=r['MUNICIPIO'],area=r['QTD_AREA_EMBARGADA'],tipo=r['TIPO_AREA'],desemb=r['SIT_DESEMBARGO'],dat_desemb=r['DAT_DESEMBARGO'][:10],canc=r['SIT_CANCELADO'],alt=r['DAT_ULT_ALTERACAO'][:10],tdes=r['TIPO_DESEMBARGO'],status=r['DES_STATUS_FORMULARIO'],ai=r['NUM_AUTO_INFRACAO'],pt=pt,geom=bool(r['GEOM_AREA_EMBARGADA'])))
cache=json.load(open(f'carcache_{UF}.json')) if os.path.exists(f'carcache_{UF}.json') else {}
def q(r):
    k=r['seq']
    if k in cache or not r['pt']: return
    cql=f"INTERSECTS(geo_area_imovel,SRID=4326;POINT({r['pt'][0]} {r['pt'][1]}))"
    url="https://geoserver.car.gov.br/geoserver/sicar/ows?"+urllib.parse.urlencode(dict(service="WFS",version="2.0.0",request="GetFeature",typeNames=f"sicar:sicar_imoveis_{UF.lower()}",outputFormat="application/json",propertyName="cod_imovel,area,status_imovel,dat_criacao,tipo_imovel",cql_filter=cql))
    try:
        o=subprocess.run(["curl","-s","-m","40",url],capture_output=True,text=True).stdout
        fs=json.loads(o)['features']
        cache[k]=[dict(cod=f['properties']['cod_imovel'],area=f['properties']['area'],st=f['properties']['status_imovel'],cri=f['properties']['dat_criacao'][:10],tipo=f['properties']['tipo_imovel']) for f in fs]
    except Exception as e: pass
t=time.time()
todo=[r for r in rows if r['seq'] not in cache and r['pt']]
with ThreadPoolExecutor(8) as ex:
    for i,_ in enumerate(ex.map(q,todo)):
        if time.time()-t>100: break
json.dump(cache,open(f'carcache_{UF}.json','w'))
json.dump(rows,open(f'emb_{UF}_all.json','w'))
print(len(rows),'embargos | com ponto',sum(1 for r in rows if r['pt']),'| cache',len(cache),'| faltam',sum(1 for r in rows if r['pt'] and r['seq'] not in cache))
