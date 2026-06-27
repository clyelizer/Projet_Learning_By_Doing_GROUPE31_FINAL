#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Recommendations Blueprint — ML reco, analyze, base-reference.
"""

import json
import logging
import os
from pathlib import Path

from flask import Blueprint, request, jsonify, current_app

logger = logging.getLogger(__name__)

bp = Blueprint('reco', __name__, url_prefix='/api')

PROJECT_DIR = Path(__file__).resolve().parent.parent.parent
SCRIPT_DIR = Path(__file__).resolve().parent

# Import modules (lazy to avoid circular imports at blueprint registration)
_reco_engine = None
_tts_engine = None


def _get_reco_engine():
    global _reco_engine
    if _reco_engine is None:
        import sys
        sys.path.insert(0, str(SCRIPT_DIR.parent))
        from reco_engine import recommend, load_base_reference, generer_conseils_mission
        _reco_engine = (recommend, load_base_reference, generer_conseils_mission)
    return _reco_engine


def _get_tts_engine():
    global _tts_engine
    if _tts_engine is None:
        import sys
        sys.path.insert(0, str(SCRIPT_DIR.parent))
        from tts_engine import speak
        _tts_engine = speak
    return _tts_engine


def load_json(rel_path):
    path = PROJECT_DIR / rel_path
    if not path.exists():
        return None
    with open(path) as f:
        return json.load(f)


# ── Recommendations ──

@bp.route('/recommendations')
def recommendations():
    """ML reco + LLM conseils + TTS. ?waypoint_id=N for single zone (ML + LLM explication)."""
    lang = request.args.get('lang', 'fr')
    waypoint_id = request.args.get('waypoint_id', type=int)
    results = load_json('data/results.json')
    if not results:
        return jsonify([])

    waypoints = results.get('waypoints', [])
    recommend_fn, _, generer_conseils = _get_reco_engine()

    # Single waypoint: ML + LLM explication
    if waypoint_id is not None:
        wp = next((w for w in waypoints if w.get('waypoint_id') == waypoint_id), None)
        if not wp:
            return jsonify({'error': 'Waypoint introuvable'}), 404
        sensor = wp.get('sensor')
        if not sensor:
            return jsonify({'error': 'Aucune mesure pour ce waypoint'}), 404
        try:
            reco = recommend_fn(sensor, top_n=3)
        except Exception as e:
            reco = {'error': str(e)}

        # Generate LLM explanation for this waypoint
        explication = None
        if 'error' not in reco:
            try:
                wp_data = [{
                    'waypoint_id': waypoint_id,
                    'sensor': sensor,
                    'ml': reco,
                }]
                logger.info("Calling LLM for waypoint %s...", waypoint_id)
                conseils = generer_conseils(wp_data, language=lang)
                if conseils and 'error' not in conseils:
                    explication = conseils
                elif conseils and 'error' in conseils:
                    logger.warning("LLM error for waypoint %s: %s", waypoint_id, conseils['error'])
            except Exception as e:
                logger.exception("LLM exception for waypoint %s: %s", waypoint_id, e)

        photos_dir = PROJECT_DIR / 'data' / 'photos'
        existing_photos = []
        for p in (wp.get('photos') or []):
            fname = os.path.basename(p)
            if (photos_dir / fname).exists():
                existing_photos.append(fname)
        return jsonify({
            'waypoint_id': waypoint_id,
            'sensor': sensor,
            'ml': reco,
            'photos': existing_photos,
            'explication': explication,
        })

    # Full mission
    output = []
    waypoints_ml = []

    for wp in waypoints:
        sensor = wp.get('sensor')
        if not sensor:
            continue
        try:
            reco = recommend_fn(sensor, top_n=3)
        except Exception as e:
            reco = {'error': str(e)}

        photos_dir = PROJECT_DIR / 'data' / 'photos'
        existing_photos = []
        for p in (wp.get('photos') or []):
            fname = os.path.basename(p)
            if (photos_dir / fname).exists():
                existing_photos.append(fname)

        entry = {
            'waypoint_id': wp.get('waypoint_id'),
            'sensor': sensor,
            'ml': reco,
            'photos': existing_photos[:1],
        }
        output.append(entry)
        waypoints_ml.append(entry)

    conseils = generer_conseils(waypoints_ml, language=lang)

    # TTS
    tts_result = None
    texte_audio = conseils.get('resume_global') or conseils.get('audio_propice')
    if texte_audio:
        try:
            speak_fn = _get_tts_engine()
            speak_result = speak_fn(texte_audio, engine='auto', lang=lang)
            if 'path' in speak_result:
                audio_path = speak_result['path']
                audio_url = '/audio/' + os.path.basename(audio_path)
                tts_result = {
                    'path': audio_path,
                    'url': audio_url,
                    'engine': speak_result.get('engine'),
                }
        except Exception:
            pass

    return jsonify({
        'zones': output,
        'conseils': conseils,
        'tts': tts_result,
    })


# ── Interactive analysis ──

@bp.route('/reco/analyze', methods=['POST'])
def reco_analyze():
    """4 mesures → NPK + classement + impact."""
    data = request.get_json(silent=True) or {}
    sensor_data = {
        'ec_us_cm': data.get('ec_us_cm', 500),
        'ph': data.get('ph', 7.0),
        'humidity_pct': data.get('humidity_pct', 50),
        'temperature_c': data.get('temperature_c', 25),
    }
    top_n = data.get('top_n', 5)
    recommend_fn, _, _ = _get_reco_engine()
    result = recommend_fn(sensor_data, top_n=top_n)
    return jsonify(result)


# ── Base reference ──

@bp.route('/base-reference')
def base_reference():
    _, load_base_ref, _ = _get_reco_engine()
    base = load_base_ref()
    zone = request.args.get('zone')
    search = request.args.get('search', '').lower()

    cultures = base.get('cultures', [])
    if zone:
        cultures = [c for c in cultures if c.get('zone', '') == zone]
    if search:
        cultures = [
            c for c in cultures
            if search in c.get('culture', '').lower()
            or search in c.get('nom_scientifique', '').lower()
        ]

    return jsonify({
        'metadata': base.get('metadata'),
        'cultures': cultures,
        'count': len(cultures),
    })
