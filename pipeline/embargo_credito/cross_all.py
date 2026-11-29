import json,gzip,re,collections,os
UF=os.environ.get('UF','BA')
emb=json.load(open(f'emb_{UF}_all.json')); cache=json.load(open(f'carcache_{UF}.json'))
docs=collections.defaultdict(list); cars=collections.defaultdict(list)
for e in emb:
    if e['doc'] and len(e['doc']) in(11,14): docs[e['doc']].append(e['seq'])
    for c in cache.get(e['seq'],[]): cars[c['cod'].replace('-','')].append(e['seq'])
print('docs',len(docs),'cars',len(cars))
norm=lambda s:re.sub(r'\D','',s)
prop=[]
n=0
for line in gzip.open('SICOR_PROPRIEDADES.gz','rt',encoding='latin1'):
    n+=1
    p=line.rstrip('\n').split(';')
    if len(p)<6: continue
    cpf=norm(p[2]); car=p[5].strip()
    if cpf in docs or car in cars: prop.append((p[0],p[1],cpf,car))
print('prop lines',n,'matched',len(prop))
refs={p[0] for p in prop}
mut=collections.defaultdict(set)
for line in gzip.open('SICOR_MUTUARIOS.gz','rt',encoding='latin1'):
    p=line.rstrip('\n').split(';')
    if len(p)>=5 and p[4] in refs: mut[p[4]].add(norm(p[1]))
ops={}
for y in range(2013,2027):
    for line in gzip.open(f'SICOR_OPERACAO_BASICA_ESTADO_{y}.gz','rt',encoding='latin1'):
        p=line.rstrip('\n').split(';')
        if p[0] in refs and len(p)>43:
            ops.setdefault((p[0],p[1]),dict(ref=p[0],ordem=p[1],cnpj_if=p[2],dt=p[3],uf=p[9],empr=p[12],prog=p[13],valor=p[27],area=p[32],fonte=p[7]))
json.dump(dict(prop=prop,mut={k:sorted(v) for k,v in mut.items()},ops=list(ops.values())),open(f'sicor_hits_{UF}_all.json','w'))
print('refs',len(refs),'ops',len(ops))
