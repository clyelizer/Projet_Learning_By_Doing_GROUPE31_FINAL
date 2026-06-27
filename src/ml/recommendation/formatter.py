"""
Formatage des recommandations — AgroScan ML Pipeline.
Styles de communication : Alerte Rouge, Conseil Vert, Comparaison Référence.
"""

from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass
class SensorReading:
    electrical_conductivity: float
    ph: float
    temperature_c: float
    humidity_pct: float
    longitude: float
    latitude: float
    date: str = ""


@dataclass
class NPKEstimate:
    nitrogen_g_kg: float
    phosphorus_mg_kg: float
    potassium_mg_kg: float


def format_alert(alert: Dict) -> str:
    return alert["message"]


def format_crop_message(culture: Dict, doses: Dict[str, float], reading: SensorReading) -> str:
    lines = [
        f"🌱 {culture['culture'].upper()} — Score d'adéquation : {culture['score']:.1f}",
        (
            f"   Doses recommandées : N={doses['n_kg_ha']} kg/ha, "
            f"P₂O₅={doses['p2o5_kg_ha']} kg/ha, K₂O={doses['k2o_kg_ha']} kg/ha"
        ),
    ]
    if culture.get("nom_scientifique"):
        lines.append(f"   Nom scientifique : {culture['nom_scientifique']}")
    return "\n".join(lines)


def format_npk_summary(npk: NPKEstimate) -> str:
    return (
        f"N total : {npk.nitrogen_g_kg:.3f} g/kg\n"
        f"P extractable : {npk.phosphorus_mg_kg:.3f} mg/kg\n"
        f"K extractable : {npk.potassium_mg_kg:.3f} mg/kg"
    )


def format_full_report(
    reading: SensorReading,
    npk: NPKEstimate,
    alerts: List[Dict],
    crop_recs: List[Dict],
    doses: Dict[str, float],
    fert_type: str,
) -> str:
    messages = []
    if alerts:
        messages.append("=== ALERTES ===")
        for a in alerts:
            messages.append(format_alert(a))
        messages.append("")

    messages.append("=== ESTIMATION NPK ===")
    messages.append(format_npk_summary(npk))
    messages.append("")

    if crop_recs:
        messages.append("=== CULTURES RECOMMANDÉES ===")
        for i, crop in enumerate(crop_recs, 1):
            messages.append(format_crop_message(crop, doses, reading))
            messages.append("")
        messages.append(f"Type d'engrais de référence : {fert_type}")

    return "\n".join(messages)
