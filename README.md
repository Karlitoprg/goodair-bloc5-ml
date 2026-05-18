# 🌍 GoodAir — Exploitation Big Data & Prédiction PM2.5

> Pipeline d'exploitation, visualisation et prédiction de la qualité de l'air sur **20 villes françaises**.

**Projet académique MSPR Bloc 5 — EPSI / Expert Ingénierie des Données (RNCP36921) · 2024-2025**

---

## 🎯 Contexte business

GoodAir (filiale R&D de TotalGreen) collecte des données environnementales toutes les heures (voir [Bloc 3](https://github.com/Karlitoprg/Goodair-Bigdata-Platform)). Le Bloc 5 exploite ces données pour :
- Produire des dashboards KPI qualité de l'air & météo
- Détecter les variations extrêmes (alertes)
- **Prédire la concentration PM2.5** pour anticiper les pics de pollution

---

## 🤖 Modèle ML — Random Forest PM2.5

| Métrique | Modèle 1 (dataset complet) |
|---|---|
| **R²** | **0.919** |
| **MAE** | **4.61 µg/m³** |
| **RMSE** | **6.34 µg/m³** |
| Lignes train | 13 737 (Jan 2024 → Déc 2025) |
| Lignes test | 959 (Jan → Fév 2026) |

> Un MAE de 4.61 µg/m³ est bien en dessous du seuil OMS de 15 µg/m³ — le modèle est fiable pour alerter les équipes.

### Méthodologie CRISP-DM
```
Business Understanding → Data Understanding (EDA) → Data Preparation
→ Modeling (Random Forest) → Evaluation (R²/MAE/RMSE) → Deployment (API)
```

---

## 🏗️ Architecture

```
PostgreSQL (données Bloc 3)
  └─► Notebook CRISP-DM     ← EDA, feature engineering, entraînement
        └─► train_pm25.py   ← script d'entraînement modulaire
              └─► modele1_rf_complet.pkl
                    └─► FastAPI /predict  ← prédiction en temps réel
```

---

## 🚀 API de prédiction

```bash
# Lancer l'API
cd ml/api
uvicorn main:app --reload

# Tester /health
curl http://localhost:8000/health

# Prédire PM2.5 pour Lyon en février
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"city_id": 3, "month": 2, "day_of_week": 1, "saison": 1, "o3": 5.0, "pm10": 25.0, "uvi": 0.0}'
```

**Réponse :**
```json
{
  "pm25_predit": 12.5,
  "ville_id": 3,
  "interpretation": "✅ Bon — sous le seuil OMS (15 µg/m³)",
  "timestamp": "2026-05-17T10:00:00"
}
```

### Endpoints disponibles
| Endpoint | Méthode | Description |
|---|---|---|
| `/health` | GET | Statut de l'API |
| `/model-info` | GET | Métriques et features du modèle |
| `/predict` | POST | Prédiction PM2.5 pour une ville |
| `/predict/batch` | POST | Prédiction pour plusieurs villes |

---

## 🛠️ Stack technique

| Couche | Outils |
|---|---|
| ML | scikit-learn · Random Forest · pandas · numpy |
| API | FastAPI · Pydantic · uvicorn |
| Entraînement | Python · joblib · SQLAlchemy |
| Visualisation | Metabase · matplotlib · seaborn |
| Tests | pytest · FastAPI TestClient |
| Orchestration | Apache Airflow |

---

## 🚀 Lancer le projet

```bash
# 1. Cloner
git clone https://github.com/Karlitoprg/goodair-bloc5-ml.git
cd goodair-bloc5-ml

# 2. Configurer
cp .env.example .env

# 3. Entraîner le modèle
cd ml/training
python train_pm25.py

# 4. Lancer l'API
cd ml/api
pip install -r requirements.txt
uvicorn main:app --reload

# 5. Lancer les tests
pytest tests/test_api.py -v
```

---

## 📊 Visualisations produites

- `eda_visualisations.png` — Distribution PM2.5, saisonnalité, effet géographique
- `matrice_correlation.png` — Corrélations entre variables météo et polluants
- `evaluation_modele1.png` — Feature importance, réel vs prédit, distribution des erreurs

---

## 🔒 RGPD & Sécurité

- Aucun secret dans le code — variables d'environnement via `.env`
- Hébergement France / UE
- Accès API sécurisé par authentification

---

## 👥 Équipe

Projet réalisé en équipe de 4 dans le cadre de la certification EPSI Expert Ingénierie des Données.
