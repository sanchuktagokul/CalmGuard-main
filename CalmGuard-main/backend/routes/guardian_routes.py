"""
Guardian Routes.
POST /api/guardian/register     — create guardian account
POST /api/guardian/login        — authenticate and receive JWT
GET  /api/guardian/dashboard    — get dashboard data for all children
POST /api/alert/acknowledge     — acknowledge an alert
POST /api/guardian/child        — add a child profile
"""
from flask import Blueprint, request, jsonify, g
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, Guardian, Child
from auth import create_token, login_required
from services.alert_service import acknowledge_alert, get_alert_history
from services.location_service import get_live_location

guardian_bp = Blueprint('guardian', __name__)


@guardian_bp.route('/api/guardian/register', methods=['POST'])
def register_guardian():
    """
    Create a new guardian account.
    Body: { "name": string, "email": string, "password": string }
    """
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body required'}), 400

    name = data.get('name', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    if not name or not email or not password:
        return jsonify({'error': 'name, email, and password are required'}), 400
    if len(password) < 8:
        return jsonify({'error': 'Password must be at least 8 characters'}), 400

    # Check duplicate email
    if Guardian.query.filter_by(email=email).first():
        return jsonify({'error': 'Email already registered'}), 409

    guardian = Guardian(
        name=name,
        email=email,
        password_hash=generate_password_hash(password)
    )
    db.session.add(guardian)
    db.session.commit()

    token = create_token(guardian.id)

    return jsonify({
        'message': 'Account created successfully',
        'guardian': guardian.to_dict(),
        'token': token
    }), 201


@guardian_bp.route('/api/guardian/login', methods=['POST'])
def login_guardian():
    """
    Authenticate a guardian and return a JWT token.
    Body: { "email": string, "password": string }
    """
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body required'}), 400

    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    if not email or not password:
        return jsonify({'error': 'email and password are required'}), 400

    guardian = Guardian.query.filter_by(email=email).first()
    if not guardian or not check_password_hash(guardian.password_hash, password):
        return jsonify({'error': 'Invalid email or password'}), 401

    token = create_token(guardian.id)

    return jsonify({
        'message': 'Login successful',
        'guardian': guardian.to_dict(),
        'token': token
    }), 200


@guardian_bp.route('/api/guardian/child', methods=['POST'])
@login_required
def add_child():
    """
    Add a child profile under the authenticated guardian.
    Body: { "name": string, "baseline_hr": float (opt), "baseline_hrv": float (opt), "device_id": string (opt) }
    """
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body required'}), 400

    name = data.get('name', '').strip()
    if not name:
        return jsonify({'error': 'Child name is required'}), 400

    child = Child(
        guardian_id=g.current_guardian.id,
        name=name,
        baseline_hr=float(data.get('baseline_hr', 80.0)),
        baseline_hrv=float(data.get('baseline_hrv', 50.0)),
        device_id=data.get('device_id')
    )
    db.session.add(child)
    db.session.commit()

    return jsonify({
        'message': 'Child profile created',
        'child': child.to_dict()
    }), 201


@guardian_bp.route('/api/guardian/dashboard', methods=['GET'])
@login_required
def get_dashboard():
    """
    Get dashboard data for all children of the authenticated guardian.
    Returns status, location, and recent alerts for each child.
    """
    children = Child.query.filter_by(guardian_id=g.current_guardian.id).all()

    dashboard = []
    for child in children:
        location = get_live_location(child.id)
        alerts = get_alert_history(child.id, limit=5)
        dashboard.append({
            'child': child.to_dict(),
            'location': location,
            'recent_alerts': alerts['alerts'],
            'system_mode': 'calming' if child.calming_active else 'monitoring'
        })

    return jsonify({
        'guardian': g.current_guardian.to_dict(),
        'children': dashboard
    }), 200


@guardian_bp.route('/api/alert/acknowledge', methods=['POST'])
@login_required
def ack_alert():
    """
    Acknowledge an alert.
    Body: { "alert_id": int }
    """
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body required'}), 400

    alert_id = data.get('alert_id')
    if not alert_id:
        return jsonify({'error': 'alert_id is required'}), 400

    result, error = acknowledge_alert(alert_id, g.current_guardian.id)
    if error:
        status = 404 if error == 'Alert not found' else 403
        return jsonify({'error': error}), status

    return jsonify({
        'message': 'Alert acknowledged',
        'alert': result
    }), 200
