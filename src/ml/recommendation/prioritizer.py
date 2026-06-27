"""
Priorisation multicritère des recommandations — AgroScan ML Pipeline.
"""

from typing import Any, Dict, List


def prioritize_recommendations(
    crop_recs: List[Dict],
    alerts: List[Dict],
    weights: Dict[str, float] = None,
) -> List[Dict]:
    """
    Re-classe et filtre les recommandations selon :
    - Sévérité des alertes (priorité aux alertes critiques)
    - Score d'adéquation culture
    - Coût d'action estimé
    """
    if weights is None:
        weights = {"alert": 0.4, "score": 0.35, "cost": 0.25}

    has_critical = any(a.get("level") == "critical" for a in alerts)

    prioritized = []
    for rec in crop_recs:
        score = rec.get("score", 999)
        cost_penalty = 0.0
        if has_critical:
            cost_penalty = 50.0
        final_score = (
            weights["alert"] * (50.0 if has_critical else 0.0)
            + weights["score"] * score
            + weights["cost"] * cost_penalty
        )
        prioritized.append({**rec, "final_score": final_score})

    prioritized.sort(key=lambda x: x["final_score"])
    return prioritized
