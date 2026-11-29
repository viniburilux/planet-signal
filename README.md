# Planet Signal — UCs e TIs sob pressão

Painel público que aponta quais unidades de conservação e terras indígenas do Brasil estão sob pressão agora, com dados abertos: ranking nacional de alertas, trajetória de embeddings de satélite e cruzamento de cadastro ambiental (CAR), crédito rural (SICOR) e embargos (Ibama).

**Demo:** https://viniburilux.github.io/planet-signal/ · **Trilha:** Meio ambiente & economia verde (Hack Brasil 2026) · **Licença:** MIT

## O problema
Existem dados públicos de desmatamento, cadastro, crédito e embargo, mas ninguém os cruza por território. Quem investiga (imprensa, MP, ONGs, gestores) precisa saber **onde olhar primeiro** e **por quê**.

## A proposta
Um painel de triagem em três passos:

1. **Detectar** — ranking dos 349 territórios federais (UCs federais, TIs homologadas, quilombos) por área de alerta (MapBiomas Alerta).
2. **Investigar** — fichas dos territórios com cruzamento CAR × DETER × SICOR × trajetória de embeddings (Google AlphaEarth, experimental).
3. **Priorizar** — cruzamento embargo × crédito rural: onde há contratos abertos na janela do embargo (triagem, não prova de infração).

## Software: API + consulta viva

O painel é servido por uma API FastAPI (`backend/`) que também faz a **consulta viva**: dado um território, ela busca na hora a geometria oficial e os cruzamentos nos WFS públicos do INPE e calcula os agregados no momento da consulta.

| Endpoint | O que devolve |
|---|---|
| `GET /api/ranking` | ranking nacional (agregado MapBiomas) |
| `GET /api/ficha/{nome}` | ficha aprofundada de um dos 8 territórios |
| `GET /api/embargo-credito` | agregado embargo × crédito (BA, MA, MG) |
| `GET /api/investigar?nome=...` | **vivo**: geometria oficial (camada ICMBio/Funai) + alertas DETER + PRODES calculados na hora; CAR/crédito pré-computado quando o território é um dos 8 casos |
| `GET /api/investigar?lat&lon&raio` | idem para um ponto livre |

O frontend (`index.html`/`app.js`) chama a API quando ela está no ar e cai para os JSONs de `data/` quando não está — o site estático no GitHub Pages continua funcionando sozinho como versão de demonstração.

## Arquitetura

```mermaid
flowchart LR
    A[MapBiomas Alerta<br>API pública] --> P
    B[DETER / INPE<br>TerraBrasilis WFS] --> P
    C[SICAR<br>cadastro CAR] --> P
    D[SICOR / Banco Central<br>crédito rural] --> P
    E[Ibama<br>embargos públicos] --> P
    F[Google Earth Engine<br>AlphaEarth embeddings] --> T[teste/<br>scripts EE]
    P[pipeline/<br>agregação Python] --> J[data/*.json<br>agregados sanitizados]
    T --> J
    J --> S[backend/ FastAPI<br>serve site + API]
    W[WFS INPE ao vivo<br>geometria + DETER + PRODES] --> S
    S --> G[deploy gratuito<br>API + painel]
    J --> H[GitHub Pages<br>demo estática de fallback]
```

Dados brutos (microdados SICOR, listas de embargos, shapefiles) ficam fora do repositório; aqui sobem só código e saídas agregadas, sem pessoa física, CPF ou empresa.

## Fontes
| Camada | Fonte | Período |
|---|---|---|
| Alertas por território | MapBiomas Alerta (API pública) | jan/2025–nov/2026 |
| Supressão de vegetação | DETER / INPE | ago/2024–jul/2026 |
| Cadastro ambiental | SICAR (CAR) | snapshot 2026 |
| Crédito rural | SICOR / Banco Central | contratos em aberto |
| Embargos | Ibama | 2021–2026 |
| Embeddings (experimental) | GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL | 2017–2025 |

## Como rodar (um comando)

```bash
make docker   # build + run: http://localhost:8000 (site + API)
# ou sem Docker: pip install -r backend/requirements.txt && make run
make test     # testes (pytest)
```

Cada push roda o GitHub Actions: valida os dados públicos, roda os testes e builda a imagem Docker.

## Como reproduzir os dados
1. `pip install pandas` (mais `geopandas`, `rasterio`, `owslib` para o módulo `motor/`).
2. Baixe as fontes brutas das fontes oficiais acima (não incluídas neste repo).
3. Rode `pipeline/build_site_data.py` para gerar `data/ranking_nacional.json` e `data/embargo_credito.json`.
4. O cruzamento embargo × crédito por UF está em `pipeline/embargo_credito/` (`listas.py` orquestra).
5. Os testes de drift de embeddings rodam no Earth Engine Code Editor: scripts em `teste/`.
6. Sirva a pasta com qualquer servidor estático (`python -m http.server`) e abra `index.html`.

## Dicionário dos JSONs
- **`data/ranking_nacional.json`** — `rows[]`: `cat` (categoria), `nome`, `alertas` (nº de alertas), `area_ha` (área somada dos alertas, hectares). Fonte e data no campo `fonte`.
- **`data/embargo_credito.json`** — `por_uf{UF}`: `embargos` (termos distintos), `contratos`, `valor` (R$, soma de parcelas, não desembolso), `embargos_vigentes`, `valor_vigentes`; `top_municipios[]`: `uf`, `municipio`, `embargos`, `valor`.
- **`data/ucs.json`** — fichas dos 8 territórios "sob a lupa": campos de CAR, supressão, crédito e drift conforme a camada disponível.

## Limites
- Alerta não é prova de ilícito; drift de embeddings é sinal estatístico, experimental, medido só em 7 áreas amostradas.
- O cruzamento embargo × crédito é triagem: não prova irregularidade de banco ou tomador; exceções do MCR não foram checadas; não some listas sem deduplicar por termo de embargo.
- Sem imagens de satélite lado a lado nem polígonos dos alertas no painel (dados existem, não entraram no corte do hackathon).

## Aplicações
Triagem para reportagem investigativa, priorização de fiscalização e verificação de campo, monitoramento de risco ESG territorial e pesquisa (TAAI 2026, NeurIPS GlobalSouthAI).
