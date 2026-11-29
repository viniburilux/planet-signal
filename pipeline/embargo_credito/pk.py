import json,csv,os,sys
UF=sys.argv[1]
L=json.load(open(f'listas_{UF}.json'))
G=lambda e:'C' if e['canc']!='N' else 'B' if e['desemb'] else 'A'
def w(name,xs):
    with open(f'pkg/{UF}_{name}.csv','w',newline='') as f:
        c=csv.writer(f,delimiter=';');c.writerow('grupo termo data_embargo data_desembargo tipo_desemb tipo_area municipio area_ha car_embargo nivel ref_bacen data_op valor_parcela cnpj_if'.split())
        for x in sorted(xs,key=lambda x:-x['o']['v']):
            e,o=x['e'],x['o'];c.writerow([G(e),e['num'],e['d'],e['dat_desemb'],e['tdes'],e['tipo'],e['mun'],e['area'],x['car'],x['t'],o['ref'],o['d'],o['v'],o['cnpj_if']])
w('lista1_exposicao_historica',L['hist']);w('lista2_possivelmente_incompativel',L['inc']);w('lista2_ampla_qualquer_tipo',L['inc_ampla'])
