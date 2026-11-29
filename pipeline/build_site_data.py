#!/usr/bin/env python3
"""Gera os JSONs do site (data/) a partir das saidas agregadas da pipeline privada.

Entradas (nao sobem para o repo publico; vem de bases abertas processadas):
  - RANKING_NACIONAL_MAPBIOMAS_2025.json  (pull da API publica MapBiomas Alerta)
  - embargo_credito/listas/UF_lista2_possivelmente_incompativel.csv (BA, MA, MG)

Saidas (agregados sanitizados, sem pessoa fisica, CPF ou empresa):
  - data/ranking_nacional.json  - ranking dos 349 territorios federais
  - data/embargo_credito.json   - totais por UF e top municipios
  - data/ucs.json               - cards "sob a lupa" (montados a partir dos estudos)
"""
import json, csv, collections

def build_ranking(src, out):
    d = json.load(open(src))
    rows = [{'cat': r['cat'],
             'nome': r['name'].title() if r['name'].isupper() else r['name'],
             'alertas': r['n'], 'area_ha': round(r['area'], 1)} for r in d['rows']]
    rows.sort(key=lambda r: -r['area_ha'])
    json.dump({'fonte': 'MapBiomas Alerta (API pública), alertas jan/2025 a nov/2026, área somada por território (hectares)',
               'gerado_em': d['gerado_em'], 'rows': rows}, open(out, 'w'), ensure_ascii=False)

def build_embargo(listas_dir, ufs, out):
    agg, mun = {}, collections.defaultdict(lambda: {'termos': set(), 'valor': 0.0})
    for uf in ufs:
        termos, termosA, tot, totA, contr = set(), set(), 0.0, 0.0, 0
        with open(f'{listas_dir}/{uf}_lista2_possivelmente_incompativel.csv') as f:
            for row in csv.DictReader(f, delimiter=';'):
                v = float(row['valor_parcela'] or 0)
                termos.add(row['termo']); tot += v; contr += 1
                m = mun[(uf, row['municipio'])]; m['termos'].add(row['termo']); m['valor'] += v
                if row['grupo'] == 'A': termosA.add(row['termo']); totA += v
        agg[uf] = {'embargos': len(termos), 'contratos': contr, 'valor': round(tot),
                   'embargos_vigentes': len(termosA), 'valor_vigentes': round(totA)}
    top = sorted(mun.items(), key=lambda kv: -kv[1]['valor'])[:10]
    topm = [{'uf': k[0], 'municipio': k[1].title(), 'embargos': len(v['termos']),
             'valor': round(v['valor'])} for k, v in top]
    json.dump({'fonte': 'Ibama (embargos públicos) x SICOR/Banco Central (crédito rural). '
               'Contratos com a janela do embargo aberta, regra por bioma, tipo desmatamento. '
               'Triagem, não prova de infração. Sem nomes de pessoa física nem CPF.',
               'gerado_em': '2026-11-28', 'por_uf': agg, 'top_municipios': topm},
              open(out, 'w'), ensure_ascii=False)

# data/ucs.json e montado a mao a partir dos estudos documentados (teste/PLANETSIGNAL_TESTE.md
# e relatorios da pipeline), porque cada card mistura fontes e janelas diferentes.
