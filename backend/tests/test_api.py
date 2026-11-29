import json
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app import app
from backend import investigar

client = TestClient(app)
DATA = Path(__file__).resolve().parents[2] / "data"


def test_normaliza():
    assert investigar.normaliza("Estação Ecológica de Uruçuí-Una") == \
        "ESTACAO ECOLOGICA DE URUCUI-UNA"
    assert investigar.normaliza("  parna   jamanxim ") == "PARNA JAMANXIM"


def test_agrega_deter_com_fixture():
    geom = investigar.shape({"type": "Polygon", "coordinates": [[
        [-45, -9], [-44, -9], [-44, -8], [-45, -8], [-45, -9]]]})
    feat_dentro = {"geometry": {"type": "Polygon", "coordinates": [[
        [-44.9, -8.9], [-44.8, -8.9], [-44.8, -8.8], [-44.9, -8.8], [-44.9, -8.9]]]},
        "properties": {"classname": "DESMATAMENTO_CR", "view_date": "2025-03-31",
                       "areamunkm": 0.5}}
    feat_fora = {"geometry": {"type": "Polygon", "coordinates": [[
        [-40, -5], [-39.9, -5], [-39.9, -4.9], [-40, -4.9], [-40, -5]]]},
        "properties": {"classname": "DESMATAMENTO_CR", "view_date": "2025-04-01",
                       "areamunkm": 9.9}}
    respostas = {"deter-amz": {"features": [feat_dentro, feat_fora]},
                 "deter-cerrado-nb": {"features": []}}
    def fake_get(ws, params, tentativas=3):
        return respostas[ws]
    with patch.object(investigar, "_get", fake_get):
        out = investigar.agrega_deter(geom)
    assert out["alertas"] == 1
    assert out["area_ha"] == 50.0
    assert out["ultimo"] == "2025-03-31"
    assert out["classes"] == {"DESMATAMENTO_CR": 1}


def test_saude():
    assert client.get("/api/saude").json()["ok"] is True


def test_ranking():
    r = client.get("/api/ranking")
    assert r.status_code == 200
    assert len(r.json()["rows"]) > 300


def test_embargo():
    r = client.get("/api/embargo-credito")
    assert r.status_code == 200
    assert "BA" in r.json()["por_uf"]


def test_ficha_404():
    assert client.get("/api/ficha/NAO_EXISTE_XYZ").status_code == 404


def test_investigar_sem_parametro():
    assert client.get("/api/investigar").status_code == 400


def test_investigar_nao_encontrado():
    with patch.object(investigar, "achar_territorio", return_value=None):
        investigar._cache.clear()
        assert client.get("/api/investigar?nome=XYZ_NADA").status_code == 404


def test_investigar_ok_mockado():
    geom = investigar.shape({"type": "Polygon", "coordinates": [[
        [-45, -9], [-44, -9], [-44, -8], [-45, -8], [-45, -9]]]})
    terr = {"ws": "prodes-cerrado-nb", "camada": "conservation_units_cerrado_biome",
            "tipo": "UC", "prodes": "yearly_deforestation",
            "props": {"nome": "UC TESTE"}, "geom": geom}
    investigar._cache.clear()
    with patch.object(investigar, "achar_territorio", return_value=terr), \
         patch.object(investigar, "agrega_deter",
                      return_value={"alertas": 3, "area_ha": 12.5, "classes": {},
                                    "ultimo": "2025-05-01", "parcial": False,
                                    "periodo_inicio": "2025-01-01"}), \
         patch.object(investigar, "agrega_prodes",
                      return_value={"poligonos": 1, "area_ha": 5.0,
                                    "por_ano": {"2024": 1}, "desde_ano": 2023}):
        r = client.get("/api/investigar?nome=UC TESTE")
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["ao_vivo"] is True
    assert corpo["deter"]["alertas"] == 3
    assert corpo["prodes"]["area_ha"] == 5.0


def test_site_estatico_servido():
    r = client.get("/")
    assert r.status_code == 200
    assert "Planet Signal" in r.text
