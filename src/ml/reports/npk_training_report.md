# Rapport d'entraînement — Estimateur NPK

**Date** : 2026-06-26  
**Modèle** : MultiOutputRegressor(HistGradientBoostingRegressor)  
**Split** : spatial (blocs GPS 80/20)  

> Note : le dataset soil_data est concentré sur CE ∈ [0.19, 2.07] et pH ∈ [4.79, 7.95]. 
Les performances sont limitées par la faible variabilité des capteurs dans la base d'entraînement. 
L'ajout de données météo (T°, humidité) et de bases complémentaires est requis pour atteindre les cibles agronomiques.

## Métriques (test)

| Nutriment | R² | RMSE | MAPE (%) |
|---|---|---|---|
| N_total | 0.104 | 0.3425 | 35.1 |
| P_extractable | -0.0707 | 5.2425 | 46.85 |
| K_extractable | -0.0127 | 59.9086 | 43.17 |

## Baseline (médiane par pays)

| Nutriment | R² | RMSE |
|---|---|---|
| N_target | -0.0407 | 0.386 |
| P_target | 0.0213 | 4.4678 |
| K_target | -0.0205 | 56.9641 |

## Features utilisées

- `electrical_conductivity`
- `ph`
- `longitude`
- `latitude`
- `year`
- `month`
- `N_sol_mean`
- `P_sol_mean`
- `K_sol_mean`
- `pH_sol_mean`
- `Temperature_mean`
- `Humidity_mean`
- `EC_mean`
- `ec_ph_interaction`
- `salinity_stress`
- `acidity_index`
