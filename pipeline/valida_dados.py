#!/usr/bin/env python3
"""Valida o esquema dos JSONs públicos de data/ (roda no CI a cada push)."""
import json, sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
erros = []

rank = json.loads((DATA / "ranking_nacional.json").read_text())
if len(rank["rows"]) < 300:
    erros.append("ranking com menos de 300 territórios")
for r in rank["rows"][:5]:
    if not {"cat", "nome", "alertas", "area_ha"} <= set(r):
        erros.append(f"linha do ranking sem campos: {r}")

emb = json.loads((DATA / "embargo_credito.json").read_text())
for uf in ("BA", "MA", "MG"):
    if uf not in emb["por_uf"]:
        erros.append(f"UF {uf} ausente do embargo_credito")
if not emb.get("top_municipios"):
    erros.append("top_municipios vazio")

ucs = json.loads((DATA / "ucs.json").read_text())["ucs"]
if len(ucs) != 8:
    erros.append(f"ucs.json com {len(ucs)} fichas, esperado 8")

# higiene: nada de CPF/CNPJ nos agregados públicos
bruto = json.dumps([rank, emb, ucs], ensure_ascii=False)
import re
if re.search(r"\b\d{11}\b|\b\d{14}\b", bruto):
    erros.append("possível CPF/CNPJ nos dados públicos")

if erros:
    print("FALHOU:", *erros, sep="\n - ")
    sys.exit(1)
print("dados ok:", len(rank["rows"]), "territórios,", len(ucs), "fichas")
