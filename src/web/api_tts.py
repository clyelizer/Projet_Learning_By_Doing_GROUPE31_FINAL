#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TTS Blueprint — speech synthesis, replay, engines list.
"""

import os
from pathlib import Path

from flask import Blueprint, request, jsonify

bp = Blueprint('tts', __name__, url_prefix='/api')

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent

_tts_speak = None
_tts_engines = None
_tts_langs = None


def _get_tts():
    global _tts_speak, _tts_engines, _tts_langs
    if _tts_speak is None:
        import sys
        sys.path.insert(0, str(SCRIPT_DIR.parent))
        from tts_engine import speak, get_available_engines, get_available_languages
        _tts_speak = speak
        _tts_engines = get_available_engines
        _tts_langs = get_available_languages
    return _tts_speak, _tts_engines, _tts_langs


def load_json(rel_path):
    path = PROJECT_DIR / rel_path
    if not path.exists():
        return None
    with open(path) as f:
        import json
        return json.load(f)


@bp.route('/tts', methods=['POST'])
def tts():
    """Synthesize speech from text."""
    data = request.get_json(silent=True) or {}
    text = data.get('text', '').strip()
    lang = data.get('language', 'fr')
    engine = data.get('engine', 'auto')

    if not text:
        return jsonify({'error': 'Texte vide'}), 400

    speak_fn, _, _ = _get_tts()
    result = speak_fn(text, engine=engine, lang=lang)
    return jsonify(result)


@bp.route('/tts/replay/<lang>')
def tts_replay(lang):
    """Replay last recommendation in given language."""
    results = load_json('data/results.json')
    if not results:
        return jsonify({'error': 'Aucune donnée'}), 404

    waypoints = results.get('waypoints', [])
    for wp in reversed(waypoints):
        reco = wp.get('recommendations')
        if reco and reco.get('summary'):
            speak_fn, _, _ = _get_tts()
            result = speak_fn(reco['summary'], engine='auto', lang=lang)
            return jsonify(result)

    return jsonify({'error': 'Aucune recommandation trouvée'}), 404


@bp.route('/engines')
def engines():
    """List available TTS engines and languages."""
    _, get_engines, get_langs = _get_tts()
    return jsonify({
        'engines': get_engines(),
        'languages': get_langs('espeak-ng'),
    })
