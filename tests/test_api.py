"""
Tests unitaires — GoodAir PM2.5 Prediction API
===============================================
Usage : pytest tests/test_api.py -v
"""

import pytest
import json
from unittest.mock import patch, MagicMock
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../ml/api'))


# ── FIXTURE : client FastAPI de test ────────────────────────
@pytest.fixture
def client():
    """
    Crée un client de test FastAPI avec un modèle mocké.
    On mock joblib.load pour ne pas avoir besoin du vrai .pkl
    """
    mock_model = MagicMock()
    mock_model.predict.return_value = [12.5]  # PM2.5 prédit = 12.5 µg/m³

    mock_rapport = {
        "date_generation": "2026-02-21 15:25",
        "modele1": {
            "nom": "Random Forest — Dataset complet",
            "MAE": 4.61,
            "RMSE": 6.34,
            "R2": 0.919
        }
    }

    with patch("joblib.load", return_value=mock_model), \
         patch("builtins.open", MagicMock(
             return_value=MagicMock(
                 __enter__=MagicMock(return_value=MagicMock(
                     read=MagicMock(return_value=json.dumps(mock_rapport))
                 )),
                 __exit__=MagicMock(return_value=False)
             )
         )), \
         patch("json.load", return_value=mock_rapport):

        from fastapi.testclient import TestClient
        import importlib
        import main
        importlib.reload(main)
        yield TestClient(main.app)


# ── TEST 1 : /health ────────────────────────────────────────
def test_health_check(client):
    """
    L'endpoint /health doit retourner status=ok
    et confirmer que le modèle est chargé.
    """
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "timestamp" in data
    print(f"✅ /health OK — {data}")


# ── TEST 2 : /predict valeurs normales ──────────────────────
def test_predict_bon_niveau(client):
    """
    PM2.5 prédit = 12.5 µg/m³ → doit être interprété
    comme 'Bon — sous le seuil OMS (15 µg/m³)'
    """
    payload = {
        "city_id": 3,
        "month": 2,
        "day_of_week": 1,
        "saison": 1,
        "o3": 5.0,
        "pm10": 25.0,
        "uvi": 0.0
    }
    response = client.post("/predict", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "pm25_predit" in data
    assert data["pm25_predit"] == 12.5
    assert "Bon" in data["interpretation"]
    assert data["ville_id"] == 3
    print(f"✅ /predict OK — PM2.5={data['pm25_predit']} → {data['interpretation']}")


# ── TEST 3 : /predict niveau mauvais ────────────────────────
def test_predict_mauvais_niveau(client):
    """
    Si le modèle prédit 35 µg/m³, l'interprétation
    doit indiquer un niveau 'Mauvais' (25-50 µg/m³)
    """
    with patch("main.model") as mock_model:
        mock_model.predict.return_value = [35.0]

        payload = {
            "city_id": 1,
            "month": 12,
            "day_of_week": 0,
            "saison": 1,
            "o3": 2.0,
            "pm10": 60.0,
            "uvi": 0.0
        }
        response = client.post("/predict", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert "Mauvais" in data["interpretation"]
        print(f"✅ /predict niveau mauvais OK → {data['interpretation']}")


# ── TEST 4 : /predict valeurs invalides ─────────────────────
def test_predict_city_id_invalide(client):
    """
    city_id=99 est hors de la plage autorisée (1-20)
    → doit retourner une erreur 422 (validation Pydantic)
    """
    payload = {
        "city_id": 99,  # invalide : max=20
        "month": 1,
        "day_of_week": 0,
        "saison": 1,
        "o3": 5.0,
        "pm10": 20.0,
        "uvi": 0.0
    }
    response = client.post("/predict", json=payload)
    assert response.status_code == 422
    print(f"✅ /predict validation invalide OK → 422")


# ── TEST 5 : /predict valeur négative bloquée ───────────────
def test_predict_pas_de_valeur_negative(client):
    """
    Le modèle ne doit jamais retourner une valeur négative
    de PM2.5 — le code fait max(0, prediction)
    """
    with patch("main.model") as mock_model:
        mock_model.predict.return_value = [-5.0]  # modèle retourne négatif

        payload = {
            "city_id": 1,
            "month": 6,
            "day_of_week": 3,
            "saison": 3,
            "o3": 50.0,
            "pm10": 5.0,
            "uvi": 8.0
        }
        response = client.post("/predict", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["pm25_predit"] >= 0
        print(f"✅ /predict valeur négative bloquée → {data['pm25_predit']}")


# ── TEST 6 : /model-info ────────────────────────────────────
def test_model_info(client):
    """
    /model-info doit retourner les métriques du modèle
    incluant R², MAE, RMSE
    """
    response = client.get("/model-info")
    assert response.status_code == 200
    data = response.json()
    assert "modele" in data
    assert "features" in data
    print(f"✅ /model-info OK — {data['modele']}")
