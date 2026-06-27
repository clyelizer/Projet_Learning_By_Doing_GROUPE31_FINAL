"""
Moteur de règles agronomiques — AgroScan ML Pipeline.
"""

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-8s | %(message)s")
log = logging.getLogger("rule_engine")

BASE_DIR = Path(__file__).resolve().parent.parent.parent
REF_JSON = BASE_DIR / "01_databases" / "base_reference_agricole.json"
CROPS_CSV = BASE_DIR / "01_databases" / "Base_Cultures_Filtree.csv"


@dataclass
class SensorReading:
    electrical_conductivity: float
    ph: float
    temperature_c: float
    humidity_pct: float
    longitude: float
    latitude: float
    date: Optional[str] = None


@dataclass
class NPKEstimate:
    nitrogen_g_kg: float
    phosphorus_mg_kg: float
    potassium_mg_kg: float


class RuleEngine:
    """Seuils FAO/ECOCROP, alertes critiques et scoring de cultures."""

    EC_CRITICAL = 4.0
    EC_HIGH = 2.0
    PH_CRITICAL_LOW = 4.5
    PH_CRITICAL_HIGH = 9.0
    HUMIDITY_LOW = 12.0
    HUMIDITY_HIGH = 35.0
    TEMP_HIGH = 35.0
    TEMP_LOW = 10.0

    def __init__(self, ref_db: Optional[Dict] = None, crops_db: Optional[pd.DataFrame] = None):
        if ref_db is None:
            with open(REF_JSON, encoding="utf-8") as f:
                ref_db = json.load(f)
        if crops_db is None:
            crops_db = pd.read_csv(CROPS_CSV, encoding="utf-8-sig")
        self.ref = ref_db
        self.crops_db = crops_db
        self.cultures = {c["culture"]: c for c in ref_db.get("cultures", [])}

    def check_alerts(self, reading: SensorReading) -> List[Dict]:
        alerts = []
        if reading.electrical_conductivity > self.EC_CRITICAL:
            alerts.append({
                "level": "critical",
                "type": "salinity",
                "message": (
                    f"⚠️ ALERTE SALINITÉ CRITIQUE — EC {reading.electrical_conductivity:.1f} dS/m "
                    f"(seuil {self.EC_CRITICAL}). Risque de toxicité Na⁺/Cl⁻. "
                    "Lessez 15cm d'eau ou installez un drainage."
                ),
            })
        elif reading.electrical_conductivity > self.EC_HIGH:
            alerts.append({
                "level": "warning",
                "type": "salinity",
                "message": (
                    f"⚠️ Salinité élevée — EC {reading.electrical_conductivity:.1f} dS/m. "
                    "Surveillez les cultures sensibles, privilégiez des espèces halotolérantes."
                ),
            })

        if reading.ph < self.PH_CRITICAL_LOW:
            alerts.append({
                "level": "critical",
                "type": "ph",
                "message": (
                    f"⚠️ pH trop acide — {reading.ph:.1f} (seuil {self.PH_CRITICAL_LOW}). "
                    "Risque de carence P/Mo et toxicité Al/Mn. Appliquez de la chaux agricole."
                ),
            })
        elif reading.ph > self.PH_CRITICAL_HIGH:
            alerts.append({
                "level": "critical",
                "type": "ph",
                "message": (
                    f"⚠️ pH trop alcalin — {reading.ph:.1f} (seuil {self.PH_CRITICAL_HIGH}). "
                    "Risque de carence Fe/Zn. Appliquez du soufre ou compost acide."
                ),
            })

        if reading.humidity_pct < self.HUMIDITY_LOW and reading.temperature_c > 30:
            alerts.append({
                "level": "critical",
                "type": "drought",
                "message": (
                    f"🚨 Stress hydrique sévère — Humidité {reading.humidity_pct:.0f}%, "
                    f"T° {reading.temperature_c:.0f}°C. Irriguez d'urgence (20-30mm), privilégiez l'aube."
                ),
            })
        elif reading.humidity_pct < self.HUMIDITY_LOW:
            alerts.append({
                "level": "warning",
                "type": "drought",
                "message": f"💡 Sol sec — Humidité {reading.humidity_pct:.0f}%. Programmez une irrigation prochaine.",
            })
        elif reading.humidity_pct > self.HUMIDITY_HIGH:
            alerts.append({
                "level": "warning",
                "type": "waterlogging",
                "message": (
                    f"💡 Sol saturé — Humidité {reading.humidity_pct:.0f}%. "
                    "Risque de lessivage et d'asphyxie racinaire. Réduisez l'irrigation et vérifiez le drainage."
                ),
            })

        if reading.temperature_c > self.TEMP_HIGH:
            alerts.append({
                "level": "warning",
                "type": "heat",
                "message": (
                    f"🌡️ Chaleur extrême — {reading.temperature_c:.0f}°C. "
                    "Reportez les traitements phytosanitaires, mettez en place du paillis."
                ),
            })
        elif reading.temperature_c < self.TEMP_LOW:
            alerts.append({
                "level": "warning",
                "type": "cold",
                "message": (
                    f"❄️ Risque de froid — {reading.temperature_c:.0f}°C. "
                    "Protégez les cultures sensibles (bâche, paillis)."
                ),
            })

        return alerts

    def score_culture(self, culture_name: str, reading: SensorReading, npk: NPKEstimate) -> float:
        if culture_name not in self.cultures:
            return 999.0
        c = self.cultures[culture_name]["sol"]
        score = 0.0
        ph_opt = c.get("pH", {}).get("optimal", 6.5)
        score += 0.3 * abs(reading.ph - ph_opt)
        t_mid = (c.get("temperature", {}).get("min", 20) + c.get("temperature", {}).get("max", 30)) / 2
        score += 0.2 * abs(reading.temperature_c - t_mid)
        h_mid = (c.get("humidite", {}).get("min", 40) + c.get("humidite", {}).get("max", 80)) / 2
        score += 0.2 * abs(reading.humidity_pct - h_mid)
        n_opt = c.get("N", {}).get("optimal", 50)
        p_opt = c.get("P2O5", {}).get("optimal", 40)
        k_opt = c.get("K2O", {}).get("optimal", 50)
        p_est = npk.phosphorus_mg_kg * 2.29
        k_est = npk.potassium_mg_kg * 1.205
        score += 0.15 * abs(npk.nitrogen_g_kg - n_opt) / max(n_opt, 1)
        score += 0.10 * abs(p_est - p_opt) / max(p_opt, 1)
        score += 0.05 * abs(k_est - k_opt) / max(k_opt, 1)
        return float(score)

    def recommend_crops(self, reading: SensorReading, npk: NPKEstimate, top_k: int = 3) -> List[Dict]:
        scored = [{"culture": name, "score": self.score_culture(name, reading, npk)} for name in self.cultures]
        scored.sort(key=lambda x: x["score"])
        return scored[:top_k]

    def compute_fertilizer_doses(self, culture_name: str, npk: NPKEstimate) -> Dict[str, float]:
        if culture_name not in self.cultures:
            return {"n_kg_ha": 0, "p2o5_kg_ha": 0, "k2o_kg_ha": 0}
        c = self.cultures[culture_name]["sol"]
        n_opt = c.get("N", {}).get("optimal", 0)
        n_min = c.get("N", {}).get("min", 0)
        n_max = c.get("N", {}).get("max", 200)
        p_opt = c.get("P2O5", {}).get("optimal", 0)
        p_min = c.get("P2O5", {}).get("min", 0)
        p_max = c.get("P2O5", {}).get("max", 200)
        k_opt = c.get("K2O", {}).get("optimal", 0)
        k_min = c.get("K2O", {}).get("min", 0)
        k_max = c.get("K2O", {}).get("max", 200)
        dose_n = float(np.clip(n_opt - npk.nitrogen_g_kg, n_min, n_max))
        p2o5_from_soil = npk.phosphorus_mg_kg * 2.29
        dose_p2o5 = float(np.clip(p_opt - p2o5_from_soil, p_min, p_max))
        k2o_from_soil = npk.potassium_mg_kg * 1.205
        dose_k2o = float(np.clip(k_opt - k2o_from_soil, k_min, k_max))
        return {
            "n_kg_ha": round(dose_n, 1),
            "p2o5_kg_ha": round(dose_p2o5, 1),
            "k2o_kg_ha": round(dose_k2o, 1),
        }

    def get_fertilizer_type(self, culture_name: str) -> str:
        mask = self.crops_db["Culture"] == culture_name
        if mask.any():
            return self.crops_db.loc[mask, "Type_Engrais"].iloc[0]
        return "NPK 15-15-15"
