#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Chat Blueprint — IA chat with context + conseil personnalisé.
"""

import json
import os
from pathlib import Path

from flask import Blueprint, request, jsonify

bp = Blueprint('chat', __name__, url_prefix='/api')

PROJECT_DIR = Path(__file__).resolve().parent.parent.parent
SCRIPT_DIR = Path(__file__).resolve().parent


def load_json(rel_path):
    path = PROJECT_DIR / rel_path
    if not path.exists():
        return None
    with open(path) as f:
        return json.load(f)


@bp.route('/chat', methods=['POST'])
def chat():
    """Chat IA with full mission context. Model: Groq Llama 3.1 8B."""
    data = request.get_json(silent=True) or {}
    message = data.get('message', '').strip()
    if not message:
        return jsonify({'error': 'Message vide'}), 400

    language = data.get('language', 'fr')

    results = load_json('data/results.json')
    map_data = load_json('config/map.json')
    system_prompt = _build_chat_prompt(results, map_data, language)

    try:
        import requests
        groq_key = os.environ.get('GROQ_API_KEY')
        if not groq_key:
            return jsonify({'error': 'GROQ_API_KEY non configurée'}), 500

        payload = {
            "model": "llama-3.1-8b-instant",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": message},
            ],
            "temperature": 0.3,
            "max_tokens": 1024,
        }

        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            json=payload,
            headers={
                "Authorization": f"Bearer {groq_key}",
                "Content-Type": "application/json",
            },
            timeout=30,
        )

        if resp.status_code != 200:
            return jsonify({'error': f'Groq: {resp.status_code}'}), 502

        reply = resp.json()['choices'][0]['message']['content']
        return jsonify({'reply': reply, 'model': 'llama-3.1-8b-instant'})

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@bp.route('/chat/conseil', methods=['POST'])
def chat_conseil():
    """Personalized advisory chat. LLM asks questions → collects → ML pipeline → explanation."""
    try:
        import sys
        sys.path.insert(0, str(SCRIPT_DIR.parent))
        from advisor import handle_conversation
    except ImportError as e:
        return jsonify({'error': f'Module advisor manquant: {e}'}), 500

    data = request.get_json(silent=True) or {}
    messages = data.get('messages', [])
    if not messages:
        return jsonify({'error': 'Aucun message'}), 400

    language = data.get('language', 'fr')
    results = load_json('data/results.json')

    result = handle_conversation(messages, context_results=results)
    if 'error' in result:
        return jsonify({'error': result['error']}), 500

    return jsonify({
        'reply': result.get('reply', ''),
        'mode': result.get('mode', 'collect'),
        'collected': result.get('collected', ''),
        'ml_data': result.get('ml_data'),
    })


def _build_chat_prompt(results, map_data, language='fr'):
    """Build system prompt with full mission context."""
    context = ""
    if results:
        waypoints = results.get('waypoints', [])
        for wp in waypoints:
            context += f"\nWaypoint {wp.get('waypoint_id')}:\n"
            s = wp.get('sensor')
            if s:
                context += (
                    f"  Humidité: {s.get('humidity_pct')}%, "
                    f"Temp: {s.get('temperature_c')}°C, "
                    f"EC: {s.get('ec_us_cm')}µS/cm, "
                    f"pH: {s.get('ph')}\n"
                )
            vlm = wp.get('vlm_analysis')
            if vlm and vlm.get('provider'):
                context += (
                    f"  Analyse visuelle: sol {vlm.get('soil_type')}, "
                    f"couleur {vlm.get('color')}, "
                    f"texture {vlm.get('texture')}\n"
                )
            reco = wp.get('recommendations')
            if reco:
                crops = reco.get('crops', [])
                if crops:
                    context += f"  Cultures recommandées: {', '.join(crops[:5])}\n"
                summary = reco.get('summary', '')
                if summary:
                    context += f"  Résumé: {summary}\n"

    prompts = {
        'fr': (
            "Tu es un expert agronome spécialisé en agriculture africaine "
            "(Sahel, zones tropicales). "
            "Tu réponds aux questions d'un agriculteur qui utilise un robot "
            "pour analyser son sol.\n\n"
            "DONNÉES DE LA DERNIÈRE MISSION :\n"
            f"{context}\n"
            "RÈGLES :\n"
            "- Réponds en français, langage simple et clair.\n"
            "- Base-toi UNIQUEMENT sur les données fournies ci-dessus.\n"
            "- Ne jamais inventer de valeurs ou de mesures.\n"
            "- Si une question sort du contexte agricole, réponds poliment "
            "que tu es spécialisé en agriculture.\n"
            "- Suggère des cultures adaptées au type de sol mesuré.\n"
            "- Mentionne les risques (pH extrême, salinité, sécheresse) "
            "si pertinent.\n"
        ),
        'en': (
            "You are an agronomy expert specialized in African agriculture...\n"
            f"{context}\n"
            "Answer in English...\n"
        ),
    }
    return prompts.get(language, prompts['fr'])
