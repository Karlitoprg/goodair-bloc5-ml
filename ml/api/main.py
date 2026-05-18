
from fastapi import FastAPI, HTTPException
import pandas as pd
from pydantic import BaseModel, Field
import joblib
import numpy as np
import json
from datetime import datetime
from typing import List

# ============================================================
# GOODAIR — API de prédiction PM2.5
# Modèle : Random Forest entraîné sur données WAQI + OpenWeather
# ============================================================

# Chargement du modèle au démarrage de l'API
# (une seule fois, pas à chaque requête)
MODEL_PATH = "/app/models_output/modele1_rf_complet.pkl"
RAPPORT_PATH = "/app/models_output/rapport_metriques.json"

try:
    model = joblib.load(MODEL_PATH)
    with open(RAPPORT_PATH, "r") as f:
        rapport = json.load(f)
    print(f"✅ Modèle chargé depuis {MODEL_PATH}")
except Exception as e:
    print(f"❌ Erreur chargement modèle : {e}")
    model = None
    rapport = {}

# Création de l'application FastAPI
app = FastAPI(
    title="GoodAir PM2.5 Prediction API",
    description="API de prédiction de la concentration PM2.5 pour les villes françaises",
    version="1.0.0"
)

# ── Schéma des données d'entrée ──────────────────────────
# Pydantic valide automatiquement que les données reçues
# correspondent bien à ce schéma (types, valeurs min/max)
class PredictionInput(BaseModel):
    city_id: int = Field(..., ge=1, le=20, description="ID de la ville (1-20)")
    month: int = Field(..., ge=1, le=12, description="Mois (1-12)")
    day_of_week: int = Field(..., ge=0, le=6, description="Jour semaine (0=lundi, 6=dimanche)")
    saison: int = Field(..., ge=1, le=4, description="Saison (1=Hiver, 2=Printemps, 3=Eté, 4=Automne)")
    o3: float = Field(..., ge=0, description="Concentration Ozone (µg/m³)")
    pm10: float = Field(..., ge=0, description="Concentration PM10 (µg/m³)")
    uvi: float = Field(0.0, ge=0, description="Indice UV (défaut=0)")

    # Exemple affiché dans la documentation automatique
    class Config:
        json_schema_extra = {
            "example": {
                "city_id": 3,
                "month": 2,
                "day_of_week": 1,
                "saison": 1,
                "o3": 5.0,
                "pm10": 25.0,
                "uvi": 0.0
            }
        }

# ── Schéma de la réponse ──────────────────────────────────
class PredictionOutput(BaseModel):
    pm25_predit: float
    ville_id: int
    interpretation: str
    timestamp: str

# ── Routes de l'API ──────────────────────────────────────

@app.get("/health")
def health_check():
    """Vérifie que l'API fonctionne correctement"""
    return {
        "status": "ok",
        "modele_charge": model is not None,
        "timestamp": datetime.now().isoformat()
    }

@app.get("/model-info")
def model_info():
    """Retourne les informations et métriques du modèle"""
    return {
        "modele": "Random Forest Regressor",
        "cible": "PM2.5 (µg/m³)",
        "features": ["city_id", "month", "day_of_week", "saison", "o3", "pm10", "uvi"],
        "metriques": rapport.get("modele1", {}),
        "date_generation": rapport.get("date_generation", "N/A")
    }

@app.post("/predict", response_model=PredictionOutput)
def predict(data: PredictionInput):
    """
    Prédit la concentration PM2.5 pour une ville et une date donnée.
    
    - **city_id** : identifiant de la ville dans dim_city
    - **month** : mois de la prévision
    - **day_of_week** : jour de la semaine (0=lundi)
    - **saison** : 1=Hiver, 2=Printemps, 3=Eté, 4=Automne
    - **o3** : concentration en ozone mesurée
    - **pm10** : concentration PM10 mesurée
    - **uvi** : indice UV (0 par défaut en hiver)
    """
    if model is None:
        raise HTTPException(status_code=503, detail="Modèle non disponible")

    # Construction du vecteur de features dans le bon ordre
    features = pd.DataFrame([[
        data.city_id,
        data.month,
        data.day_of_week,
        data.saison,
        data.o3,
        data.pm10,
        data.uvi
    ]], columns=["city_id","month","day_of_week","saison","o3","pm10","uvi"])

    # Prédiction
    pm25_predit = float(model.predict(features)[0])
    pm25_predit = round(max(0, pm25_predit), 2)  # pas de valeur négative

    # Interprétation selon seuils OMS
    if pm25_predit <= 15:
        interpretation = "✅ Bon — sous le seuil OMS (15 µg/m³)"
    elif pm25_predit <= 25:
        interpretation = "⚠️ Modéré — entre 15 et 25 µg/m³"
    elif pm25_predit <= 50:
        interpretation = "🟠 Mauvais — entre 25 et 50 µg/m³"
    else:
        interpretation = "🔴 Très mauvais — dépasse 50 µg/m³"

    return PredictionOutput(
        pm25_predit=pm25_predit,
        ville_id=data.city_id,
        interpretation=interpretation,
        timestamp=datetime.now().isoformat()
    )

@app.post("/predict/batch")
def predict_batch(items: List[PredictionInput]):
    """Prédit PM2.5 pour plusieurs villes en une seule requête"""
    if model is None:
        raise HTTPException(status_code=503, detail="Modèle non disponible")

    features = pd.DataFrame([[
        d.city_id, d.month, d.day_of_week,
        d.saison, d.o3, d.pm10, d.uvi
    ] for d in items],
    columns=["city_id","month","day_of_week","saison","o3","pm10","uvi"])

    predictions = model.predict(features)

    return [
        {
            "ville_id": items[i].city_id,
            "pm25_predit": round(float(max(0, predictions[i])), 2)
        }
        for i in range(len(items))
    ]
