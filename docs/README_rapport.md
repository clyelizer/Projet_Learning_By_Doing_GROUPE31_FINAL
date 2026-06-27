# Robot Agricole Intelligent — Projet

## Description

Robot agricole autonome 2WD avec bras articulé, capteur sol, caméra et IA embarquée. Pipeline complet : déplacement → prélèvement sol → photo → analyse VLM → estimation NPK (ML) → classement 41 cultures → synthèse vocale → dashboard web.

---

## Architecture

```
src/
├── main.py              ← Orchestrateur (plan → mission → VLM → reco → TTS)
├── planner.py           ← Plan de déplacement (map.json + calibration.json)
├── executor.py          ← Mouvement 2WD + servo direction (PCA9685 CH0, CH12–15)
├── arm.py               ← Bras robotique 4 servos (PCA9685 CH1–CH4) + sonde sol
├── sensor_arduino.py    ← Capteur sol via Arduino série (pH, EC, T°, humidité)
├── camera.py            ← Capture photo (Picamera2)
├── camera_video.py      ← Enregistrement vidéo H264 (V4L2)
├── image_processor.py   ← Traitement asynchrone images (file d'attente)
├── vlm_analyzer.py      ← Analyse IA des photos (Gemini → Groq fallback)
├── reco_engine.py       ← Pipeline ML : NPK → classement 41 cultures → impact
├── tts_engine.py        ← Synthèse vocale (gTTS + espeak-ng, 22 langues)
├── data_logger.py       ← Agrégation données mission → JSON
├── config_loader.py     ← Configuration partagée
├── advisor.py           ← Chat conseil personnalisé (Groq Llama 3.1 8B)
├── web/                 ← Dashboard SPA Flask
│   ├── app.py           ← Application Flask (893 lignes, 8 blueprints)
│   ├── auth.py          ← Authentification (session, users.json)
│   ├── api_chat.py      ← Chat IA + conseil personnalisé
│   ├── api_data.py      ← Export JSON/CSV/ZIP/SQLite/Email
│   ├── api_doctor.py    ← Diagnostic + auto-healing
│   ├── api_mission.py   ← Configuration, lancement, statut mission
│   ├── api_ml.py        ← Modèles ML, métriques, figures, prédiction
│   ├── api_reco.py      ← Recommandations complètes + analyse interactive
│   ├── api_tts.py       ← Synthèse vocale
│   └── static/          ← SPA client-side (index.html, app.js, style.css, chat.js)
├── doctor/              ← Robot Doctor (diagnostic + auto-healing)
│   ├── engine.py        ← 12 checks → Qwen → heal → rapport
│   ├── checks.py        ← 12 tests hardware/software
│   ├── healer.py        ← Correctifs automatiques
│   ├── prompts.py       ← Prompts LLM
│   └── state.py         ← Capture état système
└── ml/                  ← Pipeline ML
    ├── 01_databases/    ← base_reference_agricole.json (41 cultures)
    ├── 02_models/best/  ← 11 modèles .pkl (RF regresseurs N/P/K + classifieur)
    ├── 03_training/     ← Scripts d'entraînement + métriques
    ├── 04_figures/      ← Visualisations (pairplot, heatmap, boxplots)
    └── 05_recommendation/ ← Algorithme de classement

config/         ← map.json, calibration.json, users.json, email_config.json
data/           ← photos, results.json, audio/, doctor/
tests/          ← 18 fichiers de test (unitaire + intégration hardware)
docs/           ← Documentation
```

---

## État actuel (2026-06-27)

### ✓ Fait

- **Robot** : mouvement 2WD (arc-turn), servo direction, bras 4 axes, sonde sol, caméra
- **Capteur sol** : pH, EC, température, humidité via Arduino + RS485/Modbus
- **Pipeline ML** : Random Forest regresseurs N/P/K (pH, T°, humidité → NPK) + classifieur culture
- **Base référence** : 41 cultures (16 africaines + 25 mondiales) avec plages optimales
- **Analyse VLM** : photos sol → type, texture, humidité, anomalies (Gemini → Groq)
- **Synthèse vocale** : 22 langues (gTTS + espeak-ng + piper)
- **Dashboard web** : SPA Flask avec 8 pages (Dashboard, Reco, Données, Analyse, Base Ref., ML, Doctor, Mission)
- **Chat IA** : Groq Llama 3.1 8B avec contexte mission + conseil personnalisé
- **Export** : JSON, CSV, ZIP, SQLite, Email (SMTP)
- **Doctor** : 12 checks hardware/software, auto-healing, rapports Markdown
- **Authentification** : sessions Flask, users.json, scrypt
- **Tests** : 18 fichiers (reco, caméra, capteur, TTS, VLM, calibration, etc.)

### 🔄 En cours

- Déploiement ngrok pour accès mobile
- Capteur NPK direct (RS485 Modbus) pour validation croisée
- Intégration temps réel Bluetooth/ESP32

### 📅 À faire

- Calibration terrain : comparer estimations ML avec analyses labo réelles
- Schéma électronique ESP32 + capteurs 7-en-1
- Code embarqué pour le robot
- Export PDF des recommandations

---

## Pipeline mission

```
1. Planner    → Génère plan (rotate → forward → action)
2. Executor   → Exécute mouvement (arc-turn, marche avant)
3. Arm        → Descend sonde → lit capteur → remonte sonde
4. Camera     → Prend 3 photos
5. VLM        → Analyse photo sol (Gemini/Groq)
6. Reco       → RF regresseurs NPK → classement 41 cultures → impact
7. TTS        → Synthèse vocale résumé
8. Logger     → Sauvegarde results.json
```

---

## Mesures → Estimation NPK

| Entrée ML | Unité | Modèle | Sortie |
|-----------|-------|--------|--------|
| pH | — | Random Forest Regressor | N (kg/ha) |
| Température | °C | Random Forest Regressor | P (mg/kg) |
| Humidité | % | Random Forest Regressor | K (mg/kg) |

Conversion : P₂O₅ = P × 2.29, K₂O = K × 1.205 (formes engrais standard)

---

## Utilisation

```bash
# Lancer le dashboard web
python src/web/app.py

# Lancer une mission complète (avec robot)
python src/main.py

# Lancer les tests
pytest tests/ -v

# Test spécifique
pytest tests/test_reco_engine.py -v
```

---

## Hardware

| Composant | Référence | Interface |
|-----------|-----------|-----------|
| Contrôleur moteurs | PCA9685 (adr. 0x5f) | I2C |
| Moteurs arrière | 2WD pont en H (CH12–CH15) | PWM 50 Hz |
| Servo direction | CH0 | PWM 50 Hz |
| Bras (base/épaule/coude/sonde) | CH1–CH4 | PWM 50 Hz |
| Capteur sol | Arduino Uno + MAX485 | USB série (/dev/ttyACM0) |
| Caméra | Picamera2 / V4L2 | CSI / USB |
| Plateforme | Raspberry Pi | — |

---

## Références clés

1. Dattatreya et al. 2025 — Embedded ML NPK — Microsys Tech, DOI: 10.1007/s00542-025-05947-5
2. Hengl et al. 2021 — African soil properties at 30m — Sci Rep 11:6130
