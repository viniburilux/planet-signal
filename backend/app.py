"""Planet Signal API — backend do painel.

Serve o site estático e os endpoints:
  GET /api/saude                     status
  GET /api/ranking                   ranking nacional (agregado MapBiomas)
  GET /api/ficha/{nome}              ficha "sob a lupa" de um território
  GET /api/embargo-credito           agregado embargo × crédito (BA, MA, MG)
  GET /api/investigar?nome=...       consulta viva: DETER + PRODES calculados
                                     na hora nos WFS públicos do INPE
  GET /api/investigar?lat&lon&raio   idem para um ponto livre
"""
from __future__ import annotations
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import investigar

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

app = FastAPI(title="Planet Signal API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"],
                   allow_headers=["*"])


def _json(nome: str):
    p = DATA / nome
    if not p.exists():
        raise HTTPException(404, f"{nome} não encontrado")
    return JSONResponse(json.loads(p.read_text()))


@app.get("/api/saude")
def saude():
    return {"ok": True, "servico": "planet-signal"}


@app.get("/api/ranking")
def ranking():
    return _json("ranking_nacional.json")


@app.get("/api/embargo-credito")
def embargo_credito():
    return _json("embargo_credito.json")


@app.get("/api/ficha/{nome}")
def ficha(nome: str):
    alvo = investigar.normaliza(nome)
    ucs = json.loads((DATA / "ucs.json").read_text())["ucs"]
    for u in ucs:
        if investigar.normaliza(u.get("nome", "")) == alvo:
            return u
    raise HTTPException(404, f"território '{nome}' sem ficha pré-computada")


@app.get("/api/investigar")
def api_investigar(nome: str = Query(None), lat: float = Query(None),
                   lon: float = Query(None), raio_km: float = Query(25.0)):
    try:
        return investigar.investigar(nome=nome, lat=lat, lon=lon, raio_km=raio_km)
    except KeyError as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(502, f"falha na consulta viva: {e}")


# site estático por último, para não engolir /api/*
app.mount("/", StaticFiles(directory=ROOT, html=True), name="site")
