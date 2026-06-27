#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ML Blueprint — models list, figures, metrics, predict.
"""

import json
import os
from pathlib import Path

from flask import Blueprint, jsonify, request, send_from_directory

bp = Blueprint('ml', __name__, url_prefix='/api/ml')

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent


@bp.route('/models')
def models():
    model_dir = SCRIPT_DIR.parent / 'ml' / '02_models'
    models = {}
    for f in sorted(os.listdir(str(model_dir))) if model_dir.exists() else []:
        if f.endswith('.pkl'):
            fpath = model_dir / f
            size_kb = round(fpath.stat().st_size / 1024, 1)
            models[f] = {'size_kb': size_kb}
    return jsonify({'models': models, 'count': len(models)})


@bp.route('/figures')
def figures():
    fig_dir = SCRIPT_DIR.parent / 'ml' / '04_figures'
    figures = []
    if fig_dir.exists():
        for f in sorted(fig_dir.iterdir()):
            if f.is_file() and f.suffix == '.png':
                figures.append({'name': f.name, 'size_kb': round(f.stat().st_size / 1024, 1)})
        dep_dir = fig_dir / 'shap_dependence'
        if dep_dir.exists():
            for f in sorted(dep_dir.iterdir()):
                if f.suffix == '.png':
                    figures.append({'name': f'shap_dependence/{f.name}',
                                    'size_kb': round(f.stat().st_size / 1024, 1)})
    return jsonify({'figures': figures, 'count': len(figures)})


@bp.route('/figures/<path:filename>')
def figure(filename):
    fig_dir = str(SCRIPT_DIR.parent / 'ml' / '04_figures')
    return send_from_directory(fig_dir, filename)


@bp.route('/metrics')
def metrics():
    path = SCRIPT_DIR.parent / 'ml' / '03_training' / 'metriques.txt'
    if path.exists():
        return jsonify({'content': path.read_text()})
    return jsonify({'content': None})


@bp.route('/predict', methods=['POST'])
def predict():
    """Classement with custom N/P/K (explicability mode)."""
    data = request.get_json(silent=True) or {}
    import sys
    sys.path.insert(0, str(SCRIPT_DIR.parent))
    from reco_engine import _get_recommendations, generer_impact_culture

    mesures = {
        "pH": data.get('pH', 7.0),
        "humidite": data.get('humidite', 50),
        "temperature": data.get('temperature', 25),
        "N": data.get('N', 50),
        "P2O5": data.get('P2O5', 30),
        "K2O": data.get('K2O', 20),
    }
    reco = _get_recommendations(mesures)
    ranking = reco.get("ranking", [])
    classement = []
    for i, c in enumerate(ranking[:5]):
        entry = dict(c)
        if i < 3:
            chart = generer_impact_culture(
                c["culture"], c["score"],
                c.get("scores_details", {}),
                c.get("parametres_match", []),
                c.get("parametres_limites", []),
                c.get("parametres_hors_plage", []),
            )
            entry["impact_chart_b64"] = chart
        classement.append(entry)
    return jsonify({
        "classement": classement,
        "top_culture": reco.get("top_culture"),
        "top_score": reco.get("top_score"),
    })
