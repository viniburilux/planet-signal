# Pipeline de dados

Código que gera os JSONs públicos de `data/`. Desenvolvido durante o Hack Brasil 2026 (requisito do regulamento, item 6.1). As entradas brutas (microdados SICOR, listas de embargos, shapefiles) vêm de fontes públicas e **não** sobem para este repositório; aqui sobem só código e saídas agregadas e sanitizadas — sem pessoa física, CPF ou nome de empresa.

## Módulos
- `build_site_data.py` — monta `data/ranking_nacional.json` e `data/embargo_credito.json` a partir das saídas agregadas da pipeline.
- `embargo_credito/` — cruzamento Ibama × SICOR por UF (`listas.py` é o orquestrador com a regra por bioma; `cross_all.py` vincula embargo→CAR/mutuário; `bioma_all.py` aplica a regra de data por bioma; `emb_car_all.py` e `pk.py` são etapas de preparo). Roda com a UF numa variável de ambiente.
- `motor/` — `fetch_wfs.py` (cliente WFS genérico do TerraBrasilis/INPE para DETER e SICAR) e `overlay.py` (sobreposição CAR × UC e chips de imagem do caso ESEC Uruçuí-Una).
- `../teste/` — scripts Earth Engine do teste de drift de embeddings (Jamanxim e ranking de 7 áreas).

## O que NÃO está aqui
O pull nacional da API MapBiomas Alerta (rodado em 25/11, saída documentada em `data/ranking_nacional.json` com fonte e data) e os dados brutos. O drift de embeddings é camada experimental, computada só nas 7 áreas amostradas documentadas em `teste/PLANETSIGNAL_TESTE.md`.
