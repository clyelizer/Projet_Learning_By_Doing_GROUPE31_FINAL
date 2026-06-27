#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mission Blueprint — launch, stop, status, config, backup, email, map, network.
"""

import json
import os
import signal
import shutil
import subprocess
import sys
import time
from pathlib import Path

from flask import Blueprint, request, jsonify

bp = Blueprint('mission', __name__, url_prefix='/api/mission')

PROJECT_DIR = Path(__file__).resolve().parent.parent.parent
SCRIPT_DIR = Path(__file__).resolve().parent
MISSION_DIR = PROJECT_DIR / 'src'
BACKUP_DIR = PROJECT_DIR / 'config' / 'backups'
MAP_PATH = PROJECT_DIR / 'config' / 'map.json'
EMAIL_CONFIG_PATH = PROJECT_DIR / 'config' / 'email_config.json'


# ── Config ──

@bp.route('/config')
def config():
    config_dir = PROJECT_DIR / 'config'
    files = {}
    for fname in ['map.json', 'calibration.json', 'config.json']:
        fpath = config_dir / fname
        if fpath.exists():
            files[fname] = {
                'size': fpath.stat().st_size,
                'modified': time.ctime(fpath.stat().st_mtime),
                'content': json.loads(fpath.read_text()) if fname != 'calibration.json' else None,
            }
    return jsonify(files)


@bp.route('/config/upload', methods=['POST'])
def config_upload():
    if 'file' not in request.files:
        return jsonify({'error': 'Aucun fichier'}), 400
    file = request.files['file']
    if file.filename not in ('map.json', 'calibration.json', 'config.json'):
        return jsonify({'error': f'Nom invalide: {file.filename}. Utilisez map.json, calibration.json ou config.json'}), 400

    config_dir = PROJECT_DIR / 'config'
    dest = config_dir / file.filename

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        ts = time.strftime('%Y%m%d_%H%M%S')
        shutil.copy2(str(dest), str(BACKUP_DIR / f'{file.filename}.{ts}.backup'))

    file.save(str(dest))
    return jsonify({'success': True, 'filename': file.filename, 'size': dest.stat().st_size})


# ── Backup ──

@bp.route('/backup', methods=['POST'])
def backup():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    ts = time.strftime('%Y%m%d_%H%M%S')
    created = []
    for fname in ['map.json', 'calibration.json', 'config.json']:
        src = PROJECT_DIR / 'config' / fname
        if src.exists():
            backup_name = f'{fname}.{ts}.backup'
            shutil.copy2(str(src), str(BACKUP_DIR / backup_name))
            created.append(backup_name)
    return jsonify({'success': True, 'backups': created, 'timestamp': ts})


@bp.route('/backups')
def backups():
    if not BACKUP_DIR.exists():
        return jsonify({'backups': []})
    backups = []
    for f in sorted(BACKUP_DIR.iterdir(), reverse=True):
        if f.suffix == '.backup':
            parts = f.name.split('.')
            original = parts[0] + '.json' if len(parts) >= 2 else f.name
            ts = parts[1] if len(parts) >= 3 else ''
            backups.append({
                'name': f.name,
                'original': original,
                'timestamp': ts,
                'size': f.stat().st_size,
                'modified': time.ctime(f.stat().st_mtime),
            })
    return jsonify({'backups': backups})


@bp.route('/restore', methods=['POST'])
def restore():
    data = request.get_json(silent=True) or {}
    backup_name = data.get('backup')
    if not backup_name:
        return jsonify({'error': 'Nom de backup requis'}), 400
    backup_path = BACKUP_DIR / backup_name
    if not backup_path.exists():
        return jsonify({'error': f'Backup introuvable: {backup_name}'}), 404

    original_name = backup_name.split('.')[0] + '.json'
    dest = PROJECT_DIR / 'config' / original_name

    if dest.exists():
        ts = time.strftime('%Y%m%d_%H%M%S')
        shutil.copy2(str(dest), str(BACKUP_DIR / f'{original_name}.{ts}.pre-restore.backup'))

    shutil.copy2(str(backup_path), str(dest))
    return jsonify({'success': True, 'restored': original_name, 'from': backup_name})


# ── Launch / Stop / Status ──

@bp.route('/launch', methods=['POST'])
def launch():
    data = request.get_json(silent=True) or {}
    dry_run = data.get('dry_run', False)

    if _is_mission_running():
        return jsonify({'error': 'Une mission est déjà en cours'}), 409

    cmd = [sys.executable, 'main.py']
    if dry_run:
        cmd.append('--dry-run')

    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(MISSION_DIR),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        pid_file = PROJECT_DIR / 'data' / 'mission.pid'
        pid_file.write_text(str(proc.pid))
        return jsonify({'success': True, 'pid': proc.pid, 'dry_run': dry_run})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@bp.route('/status')
def status():
    pid_file = PROJECT_DIR / 'data' / 'mission.pid'
    running = False
    pid = None
    if pid_file.exists():
        pid = int(pid_file.read_text().strip())
        try:
            os.kill(pid, 0)
            running = True
        except OSError:
            pid_file.unlink(missing_ok=True)

    results = None
    results_path = PROJECT_DIR / 'data' / 'results.json'
    if results_path.exists():
        try:
            results = json.loads(results_path.read_text())
        except Exception:
            pass

    return jsonify({'running': running, 'pid': pid, 'results': results})


@bp.route('/stop', methods=['POST'])
def stop():
    pid_file = PROJECT_DIR / 'data' / 'mission.pid'
    if not pid_file.exists():
        return jsonify({'error': 'Aucune mission en cours'}), 404
    pid = int(pid_file.read_text().strip())
    try:
        os.kill(pid, signal.SIGTERM)
        time.sleep(1)
        pid_file.unlink(missing_ok=True)
        return jsonify({'success': True, 'pid': pid})
    except ProcessLookupError:
        pid_file.unlink(missing_ok=True)
        return jsonify({'success': True, 'pid': pid, 'note': 'Déjà terminée'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


def _is_mission_running():
    pid_file = PROJECT_DIR / 'data' / 'mission.pid'
    if not pid_file.exists():
        return False
    try:
        pid = int(pid_file.read_text().strip())
        os.kill(pid, 0)
        return True
    except Exception:
        pid_file.unlink(missing_ok=True)
        return False


# ── Map ──

@bp.route('/map', methods=['GET', 'POST'])
def map_route():
    if request.method == 'GET':
        if MAP_PATH.exists():
            try:
                return jsonify(json.loads(MAP_PATH.read_text()))
            except Exception:
                pass
        return jsonify({
            'table': {'width_cm': 150, 'height_cm': 100},
            'waypoints': [],
            'start': {'x': 10, 'y': 10, 'heading_deg': 0},
        })
    data = request.get_json(silent=True) or {}
    MAP_PATH.write_text(json.dumps(data, indent=2))
    return jsonify({'success': True})


# ── Email config ──

def _load_email_config():
    if not EMAIL_CONFIG_PATH.exists():
        return {}
    try:
        return json.loads(EMAIL_CONFIG_PATH.read_text())
    except Exception:
        return {}


@bp.route('/email-config', methods=['GET', 'POST'])
def email_config():
    if request.method == 'GET':
        cfg = _load_email_config()
        cfg.pop('smtp_password', None)
        cfg['_comment'] = 'Sauvegarder pour activer l\'envoi IP au boot'
        return jsonify(cfg)

    data = request.get_json(silent=True) or {}
    cfg = {
        'smtp_server': data.get('smtp_server', 'smtp.gmail.com'),
        'smtp_port': int(data.get('smtp_port', 587)),
        'smtp_user': data.get('smtp_user', ''),
        'smtp_password': data.get('smtp_password', ''),
        'recipient_email': data.get('recipient_email', ''),
    }
    EMAIL_CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    EMAIL_CONFIG_PATH.write_text(json.dumps(cfg, indent=2))
    return jsonify({'success': True, 'message': 'Configuration email sauvegardée'})


@bp.route('/test-email', methods=['POST'])
def test_email():
    script = PROJECT_DIR / 'tools' / 'send_ip_email.py'
    if not script.exists():
        return jsonify({'error': 'Script introuvable'}), 500
    try:
        result = subprocess.run(
            [sys.executable, str(script), '--test'],
            capture_output=True, text=True, timeout=30,
        )
        if result.returncode == 0:
            return jsonify({'success': True, 'output': result.stdout})
        else:
            return jsonify({'error': result.stderr.strip() or 'Échec silencieux'}), 500
    except subprocess.TimeoutExpired:
        return jsonify({'error': 'Timeout (30s) — Vérifie SMTP'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500
