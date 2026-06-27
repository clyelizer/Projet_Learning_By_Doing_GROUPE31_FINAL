# Synthèse Recherche : Estimation N, P, K à partir de EC, pH, Humidité, Température
## Projet Robot Agricole — Juin 2026

> **⚠️ Document historique — approche remplacée**
>
> Les formules pédotransfert (Koumanov, Mirzakhaninafchi, Mazur, etc.) ont été abandonnées car
> elles s'appliquent très mal en pratique (R² médiocre, dépendance au type de sol, validité
> géographique restreinte). Le projet utilise désormais des **Random Forest regresseurs**
> entraînés sur pH, température, humidité → N, P, K. Ce document est conservé à titre de
> référence bibliographique uniquement.

---

## 1. Modèles ML pour estimation NPK

### 1.1 Random Forest Regressor + 4 modèles (Embedded Microsystem)

**Source** : Dattatreya et al. (2025) — Microsystem Technologies
- URL : https://link.springer.com/article/10.1007/s00542-025-05947-5
- **Entrées : EC, Température, pH, Humidité**
- **Sorties : N, P, K prédits**
- **Dataset : 6 765 échantillons** (collecte terrain multi-sites)
- **Résultats** :
  - RFR (Random Forest Regressor) : **R² > 0.995**
  - GBR (Gradient Boosting Regressor) : **R² > 0.995**
  - SVM : **R² > 0.995**
  - KNN : **R² > 0.995**
  - Linear Regression : **R² > 0.995**
- Matériel : Raspberry Pi 5 + capteur multi-paramètres
- Déploiement : FastAPI inference engine (edge, sans cloud)
- Dashboard : Node-RED pour visualisation temps réel
- Limites : Données non publiques (disponibles sur demande raisonnable)

### 1.2 Random Forest et Neural Network (solutions synthétiques)

**Source** : Kumar et al. (2025) — arXiv
- URL : https://arxiv.org/abs/2504.04138
- Dataset : solutions synthétiques avec conductivité et pH
- **Résultats** :
  - Random Forest : erreur P = **23.6 %**, erreur K = **16 %**
  - Neural Network : erreur P = **26.3 %**, erreur K = **21.8 %**
- Limites : solutions synthétiques, pas de sol réel, pas de N

### 1.3 XGBoost pour recommandation culture (NPK + pH + climat)

**Source** : Dey et al. (2024) — Heliyon
- URL : https://www.sciencedirect.com/science/article/pii/S2405844024011435
- Dataset : Kaggle, cultures agricoles + horticoles
- **Précision XGBoost** :
  - Cultures agricoles : **99.09 %** (AUC 1.0)
  - Cultures horticoles : **99.3 %** (AUC 1.0)
  - Combinaison : **98.51 %** (AUC 0.99)
- Entrées : N, P, K, pH, température, humidité, rainfall
- Comparaison avec : SVM, Random Forest, KNN, Decision Tree

### 1.4 CatBoost et Random Forest pour NPK IoT

**Source** : Islam et al. (2023) — Journal of Agriculture and Food Research
- URL : https://www.sciencedirect.com/science/article/pii/S2666154323003873
- **Crop Recommendation (CatBoost)** : Précision **97.5 %**, F1 **97.5 %**
- **Fertilizer Prediction (RF + GridSearch)** : Précision **99.56 %**, F1 **100 %**
- Dataset : 2 299 enregistrements, 22 cultures, 7 features
- Capteurs : JXBS-3001 (NPK), FC-28 (humidité), DHT11 (temp/humidité air)
- Protocole : MQTT vers cloud, app mobile Flutter
- Limites : pH éliminé par test Chi-2 (score 74.88 vs autres > 1 000)

---

## 2. Corrélations connues

### 2.1 Humidité — Effet sur disponibilité nutriments

- **Azote** : Minéralisation nette N suit modèle Q10 (double par +10 °C)
  - Sensibilité maximale à 25 °C
  - Humidité optimale : 80–100 % de la capacité au champ
  - **Source** : Guntinas et al. (2012) — https://www.sciencedirect.com/science/article/abs/pii/S1164556311000732
  - Cité 518 fois

- **Effet général** :
  - Humidité adéquate = distribution uniforme des nutriments
  - Sécheresse = imbalances localisés
  - Excès d'eau = lessivage (N surtout) et conditions anaérobiques
  - **Source** : https://www.internationalscholarsjournals.com/articles/soil-moisture-influence-on-nutrient-availability-in-the-soil.pdf

### 2.2 Température — Effet sur disponibilité N

- Minéralisation N : taux double par +10 °C (Q10 model, Stanford & Smith 1972)
- Optimum : ~25–35 °C pour activité microbienne
- Température > 35 °C : activité microbienne décline
- Source : Guntinas et al. 2012

---

## 3. Guides FAO / IITA / CIRAD

### 3.1 FAO
- Guide FAO "Fertilizer and Plant Nutrition Bulletin" : https://www.fao.org/4/a0443e/a0443e.pdf
  - Approche Integrated Plant Nutrition System (IPNS)
  - Pas de formule directe EC → NPK

- FAO SoilFER Programme (MIR spectroscopy) : https://www.fao.org/americas/news/news-detail/new-technology-to-monitor-soil-fertility/en
  - Technologie MIR spectroscopie pour analyse rapide
  - Formations Ghana, Guatemala, Honduras, Kenya, Zambia en 2026

### 3.2 IITA
- **Open Soil Data** : Dataset 49 225 échantillons (iSDA Africa)
  - URL données : https://isdasoil.s3.us-west-2.amazonaws.com/soil_analysis_data/latest/iSDA_soil_data.csv
  - DOI : 10.17605/OSF.IO/A69R5
  - Propriétés : N.tot (g/kg), P (mg/kg), K (mg/kg), pH.H2O, etc.
  - Résolution spatiale : 30 m pour toute l'Afrique
  - Référence : Hengl et al. (2021) Scientific Reports 11:6130
  - https://doi.org/10.1038/s41598-021-85639-y

- **Soil Information System for Africa (Soils4Africa)** : https://www.iita.org/iita-project/soil-information-system-for-africa-soils4africa/

- **IITA Soil analyses dataset** : https://data.iita.org/dataset/soil-analyses (Cameroun)

### 3.3 CIRAD / Autres
- Pas de guide spécifique CIRAD trouvé pour estimation NPK par capteurs
- Méthodes conventionnelles recommandées : analyse chimique (Kjeldahl pour N, Olsen pour P)
- Approche conventionnelle toujours référence pour calibration

---

## 4. Approches capteurs (hardware)

### 4.1 Capteurs 7-en-1 disponibles commercialement

| Capteur | Mesures | Prix | Interface |
|---------|---------|------|-----------|
| ComWinTop CWT-Soil | T, humidité, EC, pH, N, P, K | ~49–110 $ | RS485, USB |
| DFRobot SEN0605 | N, P, K (0–199 mg/kg) | ~40–60 $ | RS485 Modbus |
| Renkeer 7-in-1 | T, humidité, pH, EC, N, P, K | ~80–120 $ | RS485 |
| Faranux COM12 | T, humidité, EC, pH, N, P, K | ~30–50 $ | RS485 |

- **IMPORTANT** : Tous les fabricants précisent : "data is reference only, not professional-grade accurate"
  et "The existing electronic measuring method cannot accurately measure NPK, the error is big"
- **Précision** : ±2 %, résolution 1 mg/kg (selon fabricants)
- **Protocole** : MODBUS-RTU sur RS485

### 4.2 Carte Kaggle "Crop Recommendation Dataset"
- URL : https://www.kaggle.com/datasets/atharvaingle/crop-recommendation-dataset
- **2 200 enregistrements**, 22 cultures
- **Features** : N, P, K, température, humidité, pH, rainfall
- **Source** : https://github.com/nileshiq/Crop-Recommendation
- Également : https://www.kaggle.com/datasets/manikantasanjayv/crop-recommender-dataset-with-soil-nutrients
  avec EC en dS/m, S, Cu, Fe, Mn, Zn, B en plus

### 4.3 Carte Kaggle "crops-npk data set"
- URL : https://www.kaggle.com/datasets/javakhan/crops-npk-data-set
- **20 000 enregistrements** (simulation/sensor)
- Features : N, P, K, température, humidité, pH, rainfall, soil_type, variety
- License MIT

### 4.4 Systèmes IoT existants
- **Terrafarms** (ESP32 + pH + humidité + TDS + NPK) : https://github.com/Terrafarms/bangkit-internet-of-things
- **MoniCrop** (RPi4 + NPK 7-en-1 + ultrason) : https://github.com/topics/npk-sensor
- **Real-Time Crop Prediction** (Arduino + NPK + DHT11) : https://link.springer.com/article/10.1007/s40009-025-01857-2

### 4.5 Schéma d'architecture recommandé pour le robot
```
Capteurs (EC, pH, T, humidité)
       |
   [ESP32 / Arduino / RPi5]
       |
   Modèle ML entraîné (RFR/GBR)  <-- iSDA + Kaggle datasets
       |
   Prédiction N, P, K (mg/kg ou kg/ha)
       |
   Application / Dashboard
```

---

## 5. Recommandations pratiques pour le projet

### 5.1 Approche recommandée
1. **Collecte données** : Capteur 7-en-1 (EC, pH, T, humidité) pour features d'entrée
2. **Dataset entraînement** : Combiner iSDA Africa (~49K échantillons avec pH, K, N.tot, P)
   + Kaggle CropRec (2 200 enreg avec N, P, K, T, humidité, pH, rainfall)
   + Kaggle crops-npk (20 000 enreg)
3. **Modèle ML** : Random Forest Regressor ou Gradient Boosting — R² > 0.995 démontré
4. **Conversion kg/ha** : 1 ppm = 2 kg/ha (pour couche 0–15 cm, densité 1.33 g/cm³)

### 5.2 Points critiques
- Les capteurs NPK directs (sonde 5 broches) ont une **erreur importante** — les fabricants le disent
- L'approche ML avec EC+pH+T+humidité comme features et NPK comme target est **mieux validée scientifiquement**
- R² > 0.995 démontré dans la littérature récente (Dattatreya 2025)
- Nécessite **calibration locale** : les relations varient selon type de sol

### 5.3 Jeux de données disponibles
| Dataset | Taille | Features | URL |
|---------|--------|----------|-----|
| iSDA Africa | 49 225 | N.tot, P, K, pH, EC?, texture | https://isdasoil.s3.us-west-2.amazonaws.com/ (via DOI) |
| Kaggle CropRec | 2 200 | N, P, K, T, hum, pH, rain | https://www.kaggle.com/datasets/atharvaingle/crop-recommendation-dataset |
| Kaggle crops-npk | 20 000 | N, P, K, T, hum, pH, rain, soil | https://www.kaggle.com/datasets/javakhan/crops-npk-data-set |
| Kaggle SoilNutrients | ~620 | N, P, K, pH, EC, S, Cu, Fe, Mn, Zn, B | https://www.kaggle.com/datasets/manikantasanjayv/crop-recommender-dataset-with-soil-nutrients |
| LUCAS Europe | ~20 000 | EC, pH, texture, OC, N | LUCAS 2018 survey |

---

## 6. Références clés (avec DOI)

1. Hengl et al. (2021) — African soil properties at 30 m — Sci Rep 11:6130
   DOI: 10.1038/s41598-021-85639-y

2. Dattatreya et al. (2025) — Embedded ML NPK prediction — Microsys Tech 31:3903
   DOI: 10.1007/s00542-025-05947-5

3. Kumar et al. (2025) — ML from synthetic solutions — arXiv:2504.04138

4. Dey et al. (2024) — XGBoost crop recommendation — Heliyon 10:e25112
   DOI: 10.1016/j.heliyon.2024.e25112

5. Islam et al. (2023) — ML IoT NPK system — J Agric Food Res 14:100880
   DOI: 10.1016/j.jafr.2023.100880

6. Guntinas et al. (2012) — Moisture/Temp on N mineralization — EJSoilBiol 48:73
   DOI: 10.1016/j.ejsobi.2011.07.007

7. Cheema & Pires (2025) — AIoT soil nutrient analysis — SmartAgriTech 11:100924
   DOI: 10.1016/j.atech.2025.100924
