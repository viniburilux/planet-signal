"""Consulta viva: dado um território (UC/TI) ou um ponto, busca AO VIVO nos WFS
públicos do INPE (TerraBrasilis) a geometria oficial, os alertas DETER e o
desmatamento PRODES que cruzam o território, e calcula os agregados na hora.

Fontes (todas públicas, sem autenticação):
  - Geometria UC/TI: camadas prodes-*-nb (base oficial ICMBio/Funai)
  - Alertas: deter-amz:deter_amz e deter-cerrado-nb:deter_cerrado (DETER cobre
    Amazônia e Cerrado; outros biomas não têm DETER)
  - Desmate anual: prodes-*-nb:yearly_deforestation*

CAR (SICAR) não tem WFS público: quando o território é um dos 8 casos "sob a
lupa", o endpoint devolve o contexto de CAR/crédito PRÉ-COMPUTADO pelo pipeline
(snapshot), rotulado como tal. Nunca inclui pessoa física, CPF ou empresa.
"""
from __future__ import annotations
import json, re, time, unicodedata, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
from shapely.geometry import shape, mapping, Point

BASE = "https://terrabrasilis.dpi.inpe.br/geoserver/{ws}/wfs"
DETER = [("deter-amz", "deter_amz"), ("deter-cerrado-nb", "deter_cerrado")]
# (workspace, sufixo das camadas de UC/TI, camada prodes anual)
BIOMAS = [
    ("prodes-amazon-nb", "amazon_biome", "yearly_deforestation_biome"),
    ("prodes-caatinga-nb", "caatinga_biome", "yearly_deforestation"),
    ("prodes-cerrado-nb", "cerrado_biome", "yearly_deforestation"),
    ("prodes-legal-amz", "legal_amazon", "yearly_deforestation"),
    ("prodes-mata-atlantica-nb", "mata_atlantica_biome", "yearly_deforestation_biome"),
    ("prodes-pampa-nb", "pampa_biome", "yearly_deforestation_biome"),
    ("prodes-pantanal-nb", "pantanal_biome", "yearly_deforestation_biome"),
]
CAMADAS = []
for ws, suf, prodes in BIOMAS:
    CAMADAS.append((ws, f"conservation_units_{suf}", "UC", "nome", prodes))
    CAMADAS.append((ws, f"indigenous_area_{suf}", "TI", "terrai_nom", prodes))

DATA = Path(__file__).resolve().parent.parent / "data"
_cache: dict = {}
TTL = 3600
MAX_ALERTAS = 20000


def normaliza(s: str) -> str:
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s).strip().upper()


_geom_cache: dict = {}

def geom_attr(ws: str, layer: str) -> str:
    """Descobre o nome do atributo de geometria da camada (varia: geom, st_multi...)."""
    if (ws, layer) in _geom_cache:
        return _geom_cache[(ws, layer)]
    url = BASE.format(ws=ws)
    r = httpx.get(url, params={"service": "WFS", "version": "2.0.0",
                               "request": "DescribeFeatureType",
                               "typeName": layer}, timeout=60)
    r.raise_for_status()
    m = re.findall(r'name="([^"]+)"[^>]*type="gml:[^"]+"', r.text)
    attr = m[0] if m else "geom"
    _geom_cache[(ws, layer)] = attr
    return attr


def _get(ws: str, params: dict, tentativas: int = 3) -> dict:
    url = BASE.format(ws=ws)
    ultimo = None
    for t in range(tentativas):
        try:
            r = httpx.get(url, params=params, timeout=60)
            r.raise_for_status()
            return r.json()
        except Exception as e:  # rede oscila; tenta de novo
            ultimo = e
            time.sleep(2 * (t + 1))
    raise RuntimeError(f"WFS {ws} falhou: {ultimo}")


def _wfs_params(layer: str, **kw) -> dict:
    p = {"service": "WFS", "version": "2.0.0", "request": "GetFeature",
         "typeName": layer, "outputFormat": "application/json"}
    p.update(kw)
    return p


def _lista_nomes(ws: str, layer: str, attr: str):
    """Lista só os nomes da camada (leve, sem geometria) para casar no cliente."""
    try:
        d = _get(ws, _wfs_params(layer, propertyName=attr, count="10000"))
        return [(f["properties"].get(attr, ""), f) for f in d.get("features", [])]
    except Exception:
        return []


def _feature_por_nome(ws: str, layer: str, attr: str, valor: str):
    valor_esc = valor.replace("'", "''")
    d = _get(ws, _wfs_params(layer, CQL_FILTER=f"{attr} = '{valor_esc}'", count="5"))
    for f in d.get("features", []):
        if f.get("geometry"):
            return f
    return None


def achar_territorio(nome: str):
    """Procura a geometria oficial do território nas camadas UC/TI de todos os
    biomas, em paralelo. O nome é casado no cliente (normalizado, sem acento),
    porque ILIKE do WFS é sensível a acento. Prefere casamento exato."""
    alvo = normaliza(nome)
    # aceita nomes do painel com sigla ("ESEC Uruçuí-Una"): o nome oficial é "ESTAÇÃO ECOLÓGICA DE ..."
    alvo_sem = re.sub(r"^(ESEC|PARNA|REBIO|FLONA|RESEX|APA|REVIS|MONA|ARIE) ", "", alvo)
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = [(ex.submit(_lista_nomes, ws, layer, attr), ws, layer, tipo, attr, prodes)
                for ws, layer, tipo, attr, prodes in CAMADAS]
        exato, parcial = None, None
        for fut, ws, layer, tipo, attr, prodes in futs:
            for valor, _f in fut.result():
                n = normaliza(valor)
                if n == alvo:
                    exato = (ws, layer, tipo, attr, prodes, valor)
                elif (alvo_sem in n or n in alvo) and len(alvo_sem) >= 8 and parcial is None:
                    parcial = (ws, layer, tipo, attr, prodes, valor)
    achado = exato or parcial
    if not achado:
        return None
    ws, layer, tipo, attr, prodes, valor = achado
    f = _feature_por_nome(ws, layer, attr, valor)
    if not f:
        return None
    return {"ws": ws, "camada": layer, "tipo": tipo, "prodes": prodes,
            "props": f["properties"], "geom": shape(f["geometry"])}


def agrega_deter(geom, desde: str = "2025-01-01"):
    """Alertas DETER (Amazônia + Cerrado) que cruzam a geometria, calculado ao vivo."""
    minx, miny, maxx, maxy = geom.bounds
    out = {"alertas": 0, "area_ha": 0.0, "classes": {}, "ultimo": None,
           "parcial": False, "periodo_inicio": desde}
    for ws, layer in DETER:
        start = 0
        while True:
            ga = geom_attr(ws, layer)
            # WFS 2.0.0: EPSG:4326 eixos lat/lon neste servidor
            cql = (f"view_date >= '{desde}' AND "
                   f"BBOX({ga}, {miny}, {minx}, {maxy}, {maxx})")
            d = _get(ws, _wfs_params(
                f"{ws}:{layer}", CQL_FILTER=cql,
                count="5000", startIndex=str(start)))
            feats = d.get("features", [])
            for f in feats:
                if not f.get("geometry"):
                    continue
                if not geom.intersects(shape(f["geometry"])):
                    continue
                p = f["properties"]
                out["alertas"] += 1
                out["area_ha"] += (p.get("areamunkm") or 0) * 100
                cls = p.get("classname") or "SEM_CLASSE"
                out["classes"][cls] = out["classes"].get(cls, 0) + 1
                dt = p.get("view_date")
                if dt and (out["ultimo"] is None or dt > out["ultimo"]):
                    out["ultimo"] = dt
            if len(feats) < 5000:
                break
            start += 5000
            if start >= MAX_ALERTAS:
                out["parcial"] = True
                break
    out["area_ha"] = round(out["area_ha"], 1)
    return out


def agrega_prodes(ws: str, layer: str, geom, desde_ano: int = 2023):
    minx, miny, maxx, maxy = geom.bounds
    out = {"poligonos": 0, "area_ha": 0.0, "por_ano": {}, "desde_ano": desde_ano}
    start = 0
    while True:
        ga = geom_attr(ws, layer)
        cql = (f"year >= {desde_ano} AND "
               f"BBOX({ga}, {miny}, {minx}, {maxy}, {maxx})")
        d = _get(ws, _wfs_params(
            f"{ws}:{layer}", CQL_FILTER=cql,
            count="5000", startIndex=str(start)))
        feats = d.get("features", [])
        for f in feats:
            if not f.get("geometry"):
                continue
            if not geom.intersects(shape(f["geometry"])):
                continue
            p = f["properties"]
            out["poligonos"] += 1
            out["area_ha"] += (p.get("area_km") or 0) * 100
            ano = str(p.get("year"))
            out["por_ano"][ano] = out["por_ano"].get(ano, 0) + 1
        if len(feats) < 5000:
            break
        start += 5000
        if start >= MAX_ALERTAS:
            break
    out["area_ha"] = round(out["area_ha"], 1)
    return out


def car_precomputado(nome: str):
    alvo = normaliza(nome)
    try:
        ucs = json.loads((DATA / "ucs.json").read_text())["ucs"]
    except Exception:
        return None
    melhor, melhor_score = None, 0
    ta = set(alvo.split())
    for u in ucs:
        n = normaliza(u.get("nome", ""))
        tn = set(n.split())
        if n == alvo or ta <= tn or tn <= ta:
            score = 99
        else:
            comuns = {t for t in ta & tn if len(t) >= 6}
            score = len(comuns)
        if score > melhor_score:
            melhor, melhor_score = u, score
    if melhor:
        return {"car_pct": melhor.get("car_pct"), "cars_n": melhor.get("cars_n"),
                "credito_rural": melhor.get("credito_rural"),
                "ficha": melhor.get("nome"),
                "rotulo": "Pré-computado pelo pipeline (SICAR/SICOR, snapshot 2026); o SICAR não tem serviço público de consulta viva."}
    return None


def investigar(nome: str = None, lat: float = None, lon: float = None,
               raio_km: float = 25.0):
    if nome:
        chave = ("n", normaliza(nome))
    elif lat is not None and lon is not None:
        chave = ("p", round(lat, 3), round(lon, 3), raio_km)
    else:
        raise ValueError("informe nome ou lat/lon")
    hit = _cache.get(chave)
    if hit and time.time() - hit[0] < TTL:
        return hit[1]

    notas = []
    if nome:
        terr = achar_territorio(nome)
        if not terr:
            raise KeyError(f"território '{nome}' não encontrado nas camadas oficiais de UC/TI")
        geom = terr["geom"]
        titulo = terr["props"].get("nome") or terr["props"].get("terrai_nom") or nome
        fonte_geom = f"TerraBrasilis/INPE, camada {terr['ws']}:{terr['camada']}"
        prodes_ws, prodes_layer = terr["ws"], terr["prodes"]
        tipo = terr["tipo"]
        car = car_precomputado(nome)
    else:
        geom = Point(lon, lat).buffer(raio_km / 111.0)
        titulo = f"ponto {lat}, {lon} (raio {raio_km:g} km)"
        fonte_geom = "círculo gerado a partir do ponto informado"
        prodes_ws, prodes_layer = "prodes-cerrado-nb", "yearly_deforestation"
        tipo = "ponto"
        car = None
        notas.append("Ponto livre: sem geometria oficial de território; PRODES calculado na camada do Cerrado.")

    deter = agrega_deter(geom)
    if deter["alertas"] == 0:
        notas.append("DETER cobre Amazônia e Cerrado; fora desses biomas, zero não significa ausência de desmate.")
    prodes = agrega_prodes(prodes_ws, prodes_layer, geom)

    res = {"consulta": titulo, "tipo": tipo, "fonte_geometria": fonte_geom,
           "deter": deter, "prodes": prodes, "car": car, "notas": notas,
           "gerado_em": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "ao_vivo": True}
    _cache[chave] = (time.time(), res)
    return res

