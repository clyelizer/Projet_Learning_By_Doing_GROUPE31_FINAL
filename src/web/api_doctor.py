#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Doctor Blueprint — diagnostic, heal, report, history.
"""

import json
import time
from pathlib import Path

from flask import Blueprint, jsonify, request, abort, Response

bp = Blueprint('doctor', __name__, url_prefix='/api/doctor')

PROJECT_DIR = Path(__file__).resolve().parent.parent.parent
SCRIPT_DIR = Path(__file__).resolve().parent

_doctor_engine = None


def _get_doctor():
    global _doctor_engine
    if _doctor_engine is None:
        import sys
        sys.path.insert(0, str(SCRIPT_DIR.parent))
        from doctor import run_diagnostic
        _doctor_engine = run_diagnostic
    return _doctor_engine


@bp.route('/check', methods=['GET', 'POST'])
def check():
    """GET: diagnostic only. POST: with_llm / auto_heal options."""
    with_llm = False
    auto_heal = False
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        with_llm = data.get('with_llm', False)
        auto_heal = data.get('auto_heal', False)

    run_diagnostic = _get_doctor()
    result = run_diagnostic(with_llm=with_llm, auto_heal=auto_heal)
    return jsonify(result)


@bp.route('/heal', methods=['POST'])
def heal():
    """Auto-fix for failed checks (without re-running full diagnostic)."""
    run_diagnostic = _get_doctor()
    result = run_diagnostic(with_llm=False, auto_heal=True)
    return jsonify(result)


@bp.route('/report')
def report():
    report_dir = PROJECT_DIR / 'data' / 'doctor'
    latest = report_dir / 'latest.md'
    if latest.exists():
        try:
            content = Path(latest).read_text()
            return jsonify({'report': content, 'path': str(latest)})
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    return jsonify({'report': None, 'path': None})


@bp.route('/history')
def history():
    report_dir = PROJECT_DIR / 'data' / 'doctor'
    if not report_dir.exists():
        return jsonify({'reports': []})
    reports = []
    for f in sorted(report_dir.iterdir(), reverse=True):
        if f.suffix == '.md' and f.name != 'latest.md':
            reports.append({
                'name': f.name,
                'date': time.ctime(f.stat().st_mtime),
                'size': f.stat().st_size,
            })
    return jsonify({'reports': reports})


@bp.route('/report/download')
def report_download():
    report_dir = PROJECT_DIR / 'data' / 'doctor'
    latest = report_dir / 'latest.md'
    if latest.exists():
        content = latest.read_bytes()
        return Response(
            content,
            mimetype='text/markdown',
            headers={'Content-Disposition': 'attachment; filename=diagnostic_agroscan.md'},
        )
    abort(404)
