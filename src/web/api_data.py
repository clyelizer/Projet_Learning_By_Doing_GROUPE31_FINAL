#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Data Blueprint — results, enriched, export (CSV/ZIP).
"""

import csv
import io
import json
import os
import smtplib
import sqlite3
import tempfile
import time
import zipfile
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path

from flask import Blueprint, jsonify, Response, request, abort, send_from_directory

bp = Blueprint('data', __name__, url_prefix='/api')

PROJECT_DIR = Path(__file__).resolve().parent.parent.parent


def load_json(rel_path):
    path = PROJECT_DIR / rel_path
    if not path.exists():
        return None
    with open(path) as f:
        return json.load(f)


# ── Results ──

@bp.route('/results')
def results():
    data = load_json('data/results.json')
    return jsonify(data or {})


@bp.route('/results/enriched')
def results_enriched():
    """Fast path: waypoints with sensor data only (no ML/LLM)."""
    data = load_json('data/results.json')
    if not data:
        return jsonify({'waypoints': [], 'mission': {}})

    waypoints = data.get('waypoints', [])
    enriched = []
    for wp in waypoints:
        sensor = wp.get('sensor')
        if not sensor:
            continue
        photos_dir = PROJECT_DIR / 'data' / 'photos'
        existing_photos = []
        for p in (wp.get('photos') or []):
            fname = os.path.basename(p)
            if (photos_dir / fname).exists():
                existing_photos.append(fname)

        enriched.append({
            'waypoint_id': wp.get('waypoint_id'),
            'sensor': sensor,
            'photos': existing_photos,
            'timestamp': wp.get('timestamp') or sensor.get('timestamp'),
        })

    return jsonify({
        'waypoints': enriched,
        'mission': data.get('mission', {}),
    })


# ── Export ──

@bp.route('/data/export/json')
def export_json():
    data = load_json('data/results.json')
    if not data:
        return jsonify({'error': 'Aucune donnée'}), 404
    content = json.dumps(data, indent=2, ensure_ascii=False).encode('utf-8')
    return Response(
        content,
        mimetype='application/json; charset=utf-8',
        headers={'Content-Disposition': 'attachment; filename=agroscan-data.json'},
    )


@bp.route('/data/export/csv')
def export_csv():
    data = load_json('data/results.json')
    if not data:
        return jsonify({'error': 'Aucune donnée'}), 404

    waypoints = data.get('waypoints', [])
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['waypoint_id', 'timestamp', 'humidity_pct', 'temperature_c', 'ec_us_cm', 'ph', 'photos_count'])

    for wp in waypoints:
        s = wp.get('sensor')
        writer.writerow([
            wp.get('waypoint_id'),
            wp.get('timestamp') or (s.get('timestamp') if s else ''),
            s.get('humidity_pct') if s else '',
            s.get('temperature_c') if s else '',
            s.get('ec_us_cm') if s else '',
            s.get('ph') if s else '',
            len(wp.get('photos') or []),
        ])

    csv_bytes = output.getvalue().encode('utf-8-sig')
    return Response(
        csv_bytes,
        mimetype='text/csv; charset=utf-8',
        headers={'Content-Disposition': 'attachment; filename=mesures_agroscan.csv'},
    )


@bp.route('/data/export/zip')
def export_zip():
    """Export results.json + photos + README as ZIP."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        results_path = PROJECT_DIR / 'data' / 'results.json'
        if results_path.exists():
            zf.write(str(results_path), 'results.json')

        photos_dir = PROJECT_DIR / 'data' / 'photos'
        if photos_dir.exists():
            for f in sorted(photos_dir.iterdir()):
                if f.is_file() and f.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp'):
                    zf.write(str(f), f'photos/{f.name}')

        readme = (
            "AgroScan — Export de données\n"
            "=============================\n"
            f"Date d'export : {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            "Contenu :\n"
            "  - results.json : toutes les données de mission\n"
            "  - photos/      : images du sol capturées par le robot\n\n"
            "Utilisation :\n"
            "  Les données peuvent être importées dans un outil d'analyse\n"
            "  ou utilisées pour créer une base de données d'entraînement ML.\n"
        )
        zf.writestr('README.txt', readme)

    zip_bytes = buf.getvalue()
    return Response(
        zip_bytes,
        mimetype='application/zip',
        headers={'Content-Disposition': 'attachment; filename=agroscan_export.zip'},
    )


# ── SQLite export (données + images) ──

@bp.route('/data/export/db')
def export_db():
    """Export mission data + photos as a single SQLite .db file."""
    data = load_json('data/results.json')
    if not data:
        return jsonify({'error': 'Aucune donnée'}), 404

    fd, tmp_path = tempfile.mkstemp(suffix='.db')
    os.close(fd)

    try:
        conn = sqlite3.connect(tmp_path)
        conn.execute("PRAGMA journal_mode=OFF")
        cur = conn.cursor()

        # ── Table mission ──
        cur.execute("""
            CREATE TABLE mission (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)
        mission = data.get('mission', {})
        for k, v in mission.items():
            cur.execute("INSERT INTO mission (key, value) VALUES (?, ?)",
                        (k, json.dumps(v) if not isinstance(v, str) else v))

        # ── Table waypoints ──
        cur.execute("""
            CREATE TABLE waypoints (
                id INTEGER PRIMARY KEY,
                waypoint_id INTEGER,
                timestamp TEXT,
                humidity_pct REAL,
                temperature_c REAL,
                ec_us_cm REAL,
                ph REAL,
                culture TEXT,
                recommandation TEXT,
                npk_estimate TEXT
            )
        """)
        for wp in data.get('waypoints', []):
            s = wp.get('sensor') or {}
            cur.execute("""
                INSERT INTO waypoints
                (waypoint_id, timestamp, humidity_pct, temperature_c, ec_us_cm, ph, culture, recommandation, npk_estimate)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                wp.get('waypoint_id'),
                wp.get('timestamp') or s.get('timestamp'),
                s.get('humidity_pct'),
                s.get('temperature_c'),
                s.get('ec_us_cm'),
                s.get('ph'),
                json.dumps(wp.get('culture') or {}, ensure_ascii=False),
                json.dumps(wp.get('recommandation') or {}, ensure_ascii=False),
                json.dumps(wp.get('npk_estimate') or {}, ensure_ascii=False),
            ))

        # ── Table photos (BLOB) ──
        cur.execute("""
            CREATE TABLE photos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                waypoint_id INTEGER,
                filename TEXT,
                data BLOB,
                mime_type TEXT DEFAULT 'image/jpeg'
            )
        """)
        photos_dir = PROJECT_DIR / 'data' / 'photos'
        for wp in data.get('waypoints', []):
            wp_id = wp.get('waypoint_id')
            for p in (wp.get('photos') or []):
                fname = os.path.basename(p)
                fpath = photos_dir / fname
                if fpath.exists():
                    with open(fpath, 'rb') as f:
                        blob = f.read()
                    cur.execute(
                        "INSERT INTO photos (waypoint_id, filename, data) VALUES (?, ?, ?)",
                        (wp_id, fname, blob),
                    )

        conn.commit()
        conn.close()

        with open(tmp_path, 'rb') as f:
            db_bytes = f.read()
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

    return Response(
        db_bytes,
        mimetype='application/x-sqlite3',
        headers={'Content-Disposition': 'attachment; filename=agroscan_data.db'},
    )


# ── Unified export (format=json|csv|zip|db) ──

@bp.route('/data/export')
def data_export():
    fmt = request.args.get('format', 'json')
    if fmt == 'json':
        return export_json()
    elif fmt == 'csv':
        return export_csv()
    elif fmt == 'zip':
        return export_zip()
    elif fmt == 'db':
        return export_db()
    return jsonify({'error': f'Format inconnu: {fmt}'}), 400


# ── Email export ──

@bp.route('/data/email', methods=['POST'])
def data_email():
    """Send results.json + photos as ZIP attachment via SMTP."""
    data = request.get_json(silent=True) or {}
    email = data.get('email', '').strip()
    if not email or '@' not in email:
        return jsonify({'error': 'Adresse email invalide'}), 400

    smtp_host = os.environ.get('AGROSCAN_SMTP_HOST', '')
    smtp_port = int(os.environ.get('AGROSCAN_SMTP_PORT', '587'))
    smtp_user = os.environ.get('AGROSCAN_SMTP_USER', '')
    smtp_pass = os.environ.get('AGROSCAN_SMTP_PASS', '')
    smtp_from = os.environ.get('AGROSCAN_SMTP_FROM', smtp_user)

    if not smtp_host:
        return jsonify({'error': 'SMTP non configuré (AGROSCAN_SMTP_HOST)'}), 501

    # Build ZIP in memory
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        results_path = PROJECT_DIR / 'data' / 'results.json'
        if results_path.exists():
            zf.write(str(results_path), 'results.json')
        photos_dir = PROJECT_DIR / 'data' / 'photos'
        if photos_dir.exists():
            for f in sorted(photos_dir.iterdir()):
                if f.is_file() and f.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp'):
                    zf.write(str(f), f'photos/{f.name}')
        zf.writestr('README.txt',
            "AgroScan — Export de données\n"
            "=============================\n"
            f"Date d'export : {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        )

    try:
        msg = MIMEMultipart()
        msg['Subject'] = 'AgroScan — Export de vos données'
        msg['From'] = smtp_from
        msg['To'] = email
        msg.attach(MIMEText(
            'Bonjour,\n\n'
            'Veuillez trouver ci-joint l\'export de vos données AgroScan.\n\n'
            'Cordialement,\n'
            'AgroScan — Robot Agricole\n'
        ))

        part = MIMEBase('application', 'zip')
        part.set_payload(buf.getvalue())
        encoders.encode_base64(part)
        part.add_header('Content-Disposition', 'attachment; filename=agroscan_export.zip')
        msg.attach(part)

        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            if smtp_user:
                server.login(smtp_user, smtp_pass)
            server.send_message(msg)

        return jsonify({'success': True, 'email': email})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
