import json,collections,datetime,os,csv
UF=os.environ['UF']; RULE=os.environ.get('RULE','2024-01-02')
src=open('final_uf.py').read().split("print('pares")[0]
src=src.replace("'emb_'+UF+'.json'","'emb_'+UF+'_all.json'").replace("'sicor_hits_'+UF+'.json'","'sicor_hits_'+UF+'_all.json'")
exec(src)
BIO=json.load(open(f'bioma_{UF}_all.json')) if os.path.exists(f'bioma_{UF}_all.json') else {}
def rule(e): return '2021-10-01' if BIO.get(e['seq'],'').startswith('Amaz') else RULE
rank={'CAR':3,'MUT':2,'OWN':1}
def grp(e):
    if e['canc']!='N': return 'C'
    if e['desemb']: return 'B'
    return 'A'
def dd(s):
    return datetime.datetime.strptime(s[:10],'%Y-%m-%d').date().isoformat() if s else ''
def pick(items):
    best={}
    for x in items:
        k=(x['o']['ref'],x['o']['ordem'])
        if k not in best or rank[x['t']]>rank[best[k]['t']] or (rank[x['t']]==rank[best[k]['t']] and x['e']['d']<best[k]['e']['d']): best[k]=x
    return list(best.values())
def summ(xs,name):
    print('\n##',name)
    for g in 'ABC':
        z=[x for x in xs if grp(x['e'])==g]
        if not z: print(g,0);continue
        c=collections.Counter(x['t'] for x in z)
        print(g,'embargos',len({x['e']['seq'] for x in z}),'ops',len(z),f"R$ {sum(x['o']['v'] for x in z):,.0f}",dict(c))
    print('TOT embargos',len({x['e']['seq'] for x in xs}),'ops',len(xs),f"R$ {sum(x['o']['v'] for x in xs):,.0f}")
hist=pick(out)
summ(hist,'LISTA 1 historica (qualquer contrato apos embargo, qualquer tier)')
def inc(x,strict):
    e=x['e'];o=x['o']
    if grp(e)=='C' or x['t']=='OWN' or o['d']<rule(e): return False
    if grp(e)=='B':
        if not e['dat_desemb'] or o['d']>=dd(e['dat_desemb']): return False
    return (e['tipo'].startswith('Desmatamento')) if strict else True
inc1=pick([x for x in out if inc(x,True)])
summ(inc1,'LISTA 2 possivelmente incompativel (A+B janela aberta, contrato>=regra, CAR/MUT, tipo Desmatamento)')
inc2=pick([x for x in out if inc(x,False)])
summ(inc2,'LISTA 2 ampla (mesmo, qualquer tipo)')
json.dump(dict(hist=hist,inc=inc1,inc_ampla=inc2),open(f'listas_{UF}.json','w'))
print('bancos lista2:',sorted(collections.Counter(x['o']['cnpj_if'] for x in inc1).items(),key=lambda t:-t[1])[:5])
top=sorted(inc1,key=lambda x:(-rank[x['t']],-x['o']['v']))[:6]
for x in top: print(x['t'],x['e']['num'],x['e']['d'],grp(x['e']),x['e']['mun'],x['e']['area'],'ref',x['o']['ref'],x['o']['d'],x['o']['v'],x['o']['cnpj_if'],len(x['e']['doc']))
