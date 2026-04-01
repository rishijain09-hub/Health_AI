from flask import Blueprint, request, jsonify, session
from db import db, User

auth_bp = Blueprint('auth', __name__)


# ── POST /api/auth/register ───────────────────────────────
@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()

    # Validate required fields
    required = ['name', 'email', 'password']
    missing  = [f for f in required if not data.get(f)]
    if missing:
        return jsonify({'error': f'Missing fields: {", ".join(missing)}'}), 400

    # Check duplicate email
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': 'Email already registered'}), 409

    user = User(
        name  = data['name'].strip(),
        email = data['email'].strip().lower(),
        role  = data.get('role', 'patient')
    )
    user.set_password(data['password'])

    db.session.add(user)
    db.session.commit()

    session['user_id'] = user.id
    session['role']    = user.role

    return jsonify({
        'message': 'Registration successful',
        'user':    user.to_dict()
    }), 201


# ── POST /api/auth/login ──────────────────────────────────
@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()

    if not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email and password are required'}), 400

    user = User.query.filter_by(email=data['email'].lower()).first()

    if not user or not user.check_password(data['password']):
        return jsonify({'error': 'Invalid email or password'}), 401

    session['user_id'] = user.id
    session['role']    = user.role

    return jsonify({
        'message': 'Login successful',
        'user':    user.to_dict()
    }), 200


# ── POST /api/auth/logout ─────────────────────────────────
@auth_bp.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'message': 'Logged out successfully'}), 200


# ── GET /api/auth/me ──────────────────────────────────────
@auth_bp.route('/me', methods=['GET'])
def me():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not authenticated'}), 401

    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404

    return jsonify({'user': user.to_dict()}), 200
