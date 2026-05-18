"""
GoodAir — Entraînement du modèle de prédiction PM2.5
======================================================
Modèle : Random Forest Regressor
Cible  : PM2.5 (µg/m³)
Stack  : scikit-learn · pandas · PostgreSQL · joblib

Métriques obtenues (Modèle 1 — dataset complet) :
  R²   = 0.919
  MAE  = 4.61 µg/m³
  RMSE = 6.34 µg/m³

Usage :
  python train_pm25.py
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
from datetime import datetime
from sqlalchemy import create_engine
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# ── CONFIG ───────────────────────────────────────────────────
DB_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://airflow:airflow@postgres:5432/airflow"
)
MODEL_OUTPUT = os.environ.get("MODEL_OUTPUT", "models_output")
os.makedirs(MODEL_OUTPUT, exist_ok=True)

FEATURES_FULL = ["city_id", "month", "day_of_week", "saison", "o3", "pm10", "uvi"]
TARGET = "pm25"

# ── CHARGEMENT DES DONNÉES ───────────────────────────────────
def load_data(engine):
    print(">>> Chargement des données depuis PostgreSQL...")
    df = pd.read_sql("""
        SELECT city_id, nom_ville, date_prevision,
               year, month, day, day_of_week, saison,
               pm25, o3, pm10, uvi
        FROM goodair.ml_pm25_v1
        ORDER BY city_id, date_prevision
    """, engine)
    print(f">>> {len(df):,} lignes chargées")
    return df

# ── PRÉPARATION DES DONNÉES ──────────────────────────────────
def prepare_data(df):
    print(">>> Préparation des données...")
    df = df.copy()

    # Imputation UVI : nul la nuit et en hiver → 0
    df["uvi"] = df["uvi"].fillna(0)

    # Clipping PM2.5 : on plafonne les anomalies à 100 µg/m³
    df["pm25"] = df["pm25"].clip(upper=100)

    # Split temporel : train < 2026 / test = 2026
    df["date_prevision"] = pd.to_datetime(df["date_prevision"])
    train = df[df["year"] < 2026]
    test  = df[df["year"] == 2026]

    X_train = train[FEATURES_FULL]
    y_train = train[TARGET]
    X_test  = test[FEATURES_FULL]
    y_test  = test[TARGET]

    print(f">>> Train : {len(X_train):,} lignes "
          f"({train['date_prevision'].min().date()} → "
          f"{train['date_prevision'].max().date()})")
    print(f">>> Test  : {len(X_test):,} lignes "
          f"({test['date_prevision'].min().date()} → "
          f"{test['date_prevision'].max().date()})")

    return X_train, y_train, X_test, y_test

# ── ÉVALUATION ───────────────────────────────────────────────
def evaluer_modele(nom, y_true, y_pred):
    mae  = mean_absolute_error(y_true, y_pred)
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    r2   = r2_score(y_true, y_pred)
    print(f"\n{'='*45}")
    print(f"  {nom}")
    print(f"{'='*45}")
    print(f"  MAE  : {mae:.2f} µg/m³")
    print(f"  RMSE : {rmse:.2f} µg/m³")
    print(f"  R²   : {r2:.3f}")
    return {"nom": nom, "MAE": round(mae, 2),
            "RMSE": round(rmse, 2), "R2": round(r2, 3)}

# ── ENTRAÎNEMENT ─────────────────────────────────────────────
def train(X_train, y_train, X_test, y_test):
    print("\n>>> Entraînement des modèles...")

    # Baseline
    baseline_pred = np.full(len(y_test), y_train.median())
    evaluer_modele("Baseline (médiane)", y_test, baseline_pred)

    # Régression Linéaire
    lr = LinearRegression()
    lr.fit(X_train, y_train)
    evaluer_modele("Régression Linéaire", y_test, lr.predict(X_test))

    # Random Forest — modèle retenu
    rf = RandomForestRegressor(
        n_estimators=200,
        max_depth=10,
        random_state=42,
        n_jobs=-1
    )
    rf.fit(X_train, y_train)
    metriques = evaluer_modele("Random Forest", y_test, rf.predict(X_test))

    return rf, metriques

# ── SAUVEGARDE ───────────────────────────────────────────────
def save(model, metriques, X_train, X_test):
    model_path = os.path.join(MODEL_OUTPUT, "modele1_rf_complet.pkl")
    joblib.dump(model, model_path)
    print(f"\n>>> Modèle sauvegardé → {model_path}")

    rapport = {
        "date_generation": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "modele1": {
            **metriques,
            "features": FEATURES_FULL,
            "train_lignes": len(X_train),
            "test_lignes":  len(X_test),
        }
    }
    rapport_path = os.path.join(MODEL_OUTPUT, "rapport_metriques.json")
    with open(rapport_path, "w") as f:
        json.dump(rapport, f, indent=2, ensure_ascii=False)
    print(f">>> Rapport métriques → {rapport_path}")

# ── MAIN ─────────────────────────────────────────────────────
def main():
    print("=" * 50)
    print("  GoodAir — Entraînement PM2.5")
    print("=" * 50)

    engine = create_engine(DB_URL)
    df = load_data(engine)
    X_train, y_train, X_test, y_test = prepare_data(df)
    model, metriques = train(X_train, y_train, X_test, y_test)
    save(model, metriques, X_train, X_test)

    print("\n✅ Entraînement terminé")
    print(f"   R²  = {metriques['R2']}")
    print(f"   MAE = {metriques['MAE']} µg/m³")

if __name__ == "__main__":
    main()
