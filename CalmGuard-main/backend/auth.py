"""
JWT authentication utilities.
- Token creation and verification
- login_required decorator for protected routes
"""
import jwt
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, current_app, g
from models import Guardian


def create_token(guardian_id):
    """Create a JWT token for a guardian."""
    payload = {
        'guardian_id': guardian_id,
        'exp': datetime.utcnow() + timedelta(hours=current_app.config['JWT_EXPIRY_HOURS']),
        'iat': datetime.utcnow()
    }
    return jwt.encode(payload, current_app.config['SECRET_KEY'], algorithm='HS256')


def decode_token(token):
    """Decode and validate a JWT token. Returns guardian_id or None."""
    try:
        payload = jwt.decode(token, current_app.config['SECRET_KEY'], algorithms=['HS256'])
        return payload.get('guardian_id')
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def login_required(f):
    """Decorator to protect routes with JWT authentication."""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Missing or invalid authorization header'}), 401

        token = auth_header.split(' ', 1)[1]
        guardian_id = decode_token(token)
        if guardian_id is None:
            return jsonify({'error': 'Invalid or expired token'}), 401

        guardian = Guardian.query.get(guardian_id)
        if guardian is None:
            return jsonify({'error': 'Guardian not found'}), 401

        g.current_guardian = guardian
        return f(*args, **kwargs)
    return decorated
