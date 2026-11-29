# Planet Signal

Inteligência sobre trajetórias territoriais, com embeddings de satélite e dados abertos. Projeto do Hack Brasil 2026, trilha Meio ambiente & economia verde. Time LuxVerso: Vinícius Buri e Jhoel Rands.

Demo ao vivo: https://viniburilux.github.io/planet-signal/

## Ideia
O Planet Signal lê como um território muda ao longo dos anos. Usa os Satellite Embeddings do Google AlphaEarth (conjunto de dados público do Google, não é nosso) para medir mudança entre anos e cruza com dados abertos oficiais. As unidades de conservação (UCs) e terras indígenas (TIs) são a primeira aplicação.

O projeto mostra onde há mudança e o que os dados abertos dizem sobre a área. Drift de embedding é um sinal estatístico de mudança, não prova de ilícito.

## O que a demo mostra
1. **Ranking nacional de alertas**: os 349 territórios federais (TIs, UCs de proteção integral e de uso sustentável) com alertas MapBiomas entre jan/2025 e nov/2026, ordenados por hectares alertados, com filtro por categoria e busca.
2. **Sob a lupa**: 8 territórios com análise aprofundada. A ESEC Uruçuí-Una (PI) é o caso completo: 79 CARs privados sobre 97,3% da unidade, R$ 24,1 mi de crédito rural público vinculado e 147,7 km² de supressão deduplicada (DETER, ago/2024–jul/2026).
3. **Embargo × crédito rural (BA, MA, MG)**: 119 embargos públicos do Ibama por desmatamento com contrato de crédito aberto na janela do embargo (regra por bioma), R$ 580 mi em parcelas vinculadas. Triagem, não prova de infração.
4. **Drift de embeddings**: amostra de 7 áreas com o percentual de células com drift acima de 0,05 (2017–2025). No Jamanxim, o sinal aparece desde 2021; o alerta oficial do ponto só veio em out/2025.

## Como funciona
- Site estático (HTML e JavaScript, mapa Leaflet com tiles abertos). Sem backend, sem login, sem tempo real.
- Dados pré-computados em JSON em `data/`: ranking nacional, cards dos territórios, agregados embargo × crédito.
- Fontes abertas: MapBiomas Alerta, DETER (INPE), limites de UCs e TIs (ICMBio, MMA, Funai), SICAR, SICOR (Banco Central), embargos do Ibama, Google AlphaEarth.

## Estado
Painel funcional publicado em 29/11/2026. A pipeline de dados (privada) gera os JSONs; só saídas agregadas e sanitizadas sobem para este repositório: sem nomes de pessoa física, sem CPF, sem nomes de empresas.

## Limites
O painel mostra áreas e valores agregados. Alertas de desmatamento não cobrem fogo. O módulo embargo × crédito não checou as exceções do MCR, e o valor é parcela de crédito, não desembolso comprovado.

## Licença
MIT (código). Os dados pertencem às fontes citadas.
