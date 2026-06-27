#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Auth Blueprint — login, logout, register, change-password, session check.
"""

import json
import os
import secrets
from pathlib import Path

from flask import Blueprint, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash

bp = Blueprint('auth', __name__, url_prefix='/api/auth')

# ── Paths ──
PROJECT_DIR = Path(__file__).resolve().parent.parent.parent
USERS_FILE = PROJECT_DIR / 'config' / 'users.json'
SECRET_KEY_PATH = PROJECT_DIR / 'config' / '.secret_key'


def load_users():
    if USERS_FILE.exists():
        return json.loads(USERS_FILE.read_text())
    return {}


def save_users(users):
    USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    USERS_FILE.write_text(json.dumps(users, indent=2, ensure_ascii=False))


def init_default_admin():
    users = load_users()
    if not users:
        pwd = os.environ.get('AGROSCAN_ADMIN_PASSWORD', 'admin')
        users['admin'] = {
            'password_hash': generate_password_hash(pwd),
            'name': 'Administrateur',
            'role': 'admin',
        }
        save_users(users)
        if 'AGROSCAN_ADMIN_PASSWORD' not in os.environ:
            print("⚠️  Admin password not set via AGROSCAN_ADMIN_PASSWORD.")
            print("   Default password: admin  —  CHANGE IT AFTER FIRST LOGIN.")


def get_secret_key():
    if SECRET_KEY_PATH.exists():
        return SECRET_KEY_PATH.read_text().strip()
    key = secrets.token_hex(32)
    SECRET_KEY_PATH.parent.mkdir(parents=True, exist_ok=True)
    SECRET_KEY_PATH.write_text(key)
    return key


# ── Routes ──

@bp.route('/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    username = data.get('username', '').strip().lower()
    password = data.get('password', '')

    if not username or not password:
        return jsonify({'error': 'Identifiant et mot de passe requis'}), 400

    users = load_users()
    user = users.get(username)
    if not user or not check_password_hash(user['password_hash'], password):
        return jsonify({'error': 'Identifiant ou mot de passe incorrect'}), 401

    session['user'] = username
    session['user_name'] = user.get('name', username)
    session['user_role'] = user.get('role', 'operator')
    session.permanent = True

    return jsonify({
        'user': username,
        'name': user.get('name', username),
        'role': user.get('role', 'operator'),
    })


@bp.route('/register', methods=['POST'])
def register():
    data = request.get_json(silent=True) or {}
    username = data.get('username', '').strip().lower()
    password = data.get('password', '')
    name = data.get('name', '').strip() or username

    if not username or not password:
        return jsonify({'error': 'Identifiant et mot de passe requis'}), 400
    if len(username) < 3:
        return jsonify({'error': 'Identifiant trop court (min 3 caracteres)'}), 400
    if len(password) < 4:
        return jsonify({'error': 'Mot de passe trop court (min 4 caracteres)'}), 400

    users = load_users()
    if username in users:
        return jsonify({'error': 'Cet identifiant existe deja'}), 409

    users[username] = {
        'password_hash': generate_password_hash(password),
        'name': name,
        'role': 'operator',
    }
    save_users(users)

    session['user'] = username
    session['user_name'] = name
    session['user_role'] = 'operator'
    session.permanent = True

    return jsonify({'user': username, 'name': name, 'role': 'operator'}), 201


@bp.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True})


@bp.route('/me')
def me():
    if 'user' not in session:
        return jsonify({'error': 'Non authentifié'}), 401
    return jsonify({
        'user': session['user'],
        'name': session.get('user_name', session['user']),
        'role': session.get('user_role', 'operator'),
    })


@bp.route('/change-password', methods=['POST'])
def change_password():
    if 'user' not in session:
        return jsonify({'error': 'Non authentifié'}), 401
    data = request.get_json(silent=True) or {}
    password = data.get('password', '')
    if not password:
        return jsonify({'error': 'Nouveau mot de passe requis'}), 400
    if len(password) < 4:
        return jsonify({'error': 'Mot de passe trop court (min 4)'}), 400

    users = load_users()
    username = session['user']
    user = users.get(username)
    if not user:
        return jsonify({'error': 'Utilisateur introuvable'}), 404

    user['password_hash'] = generate_password_hash(password)
    save_users(users)
    return jsonify({'success': True, 'message': 'Mot de passe changé'})
