"""
Child Routes.
GET  /api/child/status          — get current status of a child
POST /api/help/manual-trigger   — child presses "I need help" button
"""
from flask import Blueprint, request, jsonify, g
from models import db, Child
from auth import login_required
from services.alert_service import create_alert
from services.location_service import get_live_location

child_bp = Blueprint('child', __name__)


@child_bp.route('/api/child/status', methods=['GET'])
@login_required
def get_child_status():
    """
    Get current status of a child.
    Query param: child_id (int)
    Returns live HR, HRV, noise, stress state, battery, calming status.
    """
    child_id = request.args.get('child_id', type=int)
    if not child_id:
        return jsonify({'error': 'child_id query parameter required'}), 400

    child = Child.query.get(child_id)
    if not child:
        return jsonify({'error': 'Child not found'}), 404

    if child.guardian_id != g.current_guardian.id:
        return jsonify({'error': 'Unauthorized'}), 403

    location = get_live_location(child.id)

    return jsonify({
        'child': child.to_dict(),
        'location': location,
        'system_mode': 'calming' if child.calming_active else 'monitoring'
    }), 200


@child_bp.route('/api/help/manual-trigger', methods=['POST'])
def manual_help_trigger():
    """
    Manual "I need help" button press from the child's device.
    Body: { "device_id": string }
    Creates a CRITICAL alert at level 3 (emergency with GPS).
    """
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body required'}), 400

    device_id = data.get('device_id')
    if not device_id:
        return jsonify({'error': 'device_id is required'}), 400

    child = Child.query.filter_by(device_id=device_id).first()
    if not child:
        return jsonify({'error': 'Unknown device'}), 404

    # Get current location for emergency
    location = get_live_location(child.id)
    lat = location.get('latitude') if location else None
    lng = location.get('longitude') if location else None

    # Create critical alert — bypasses cooldown for manual triggers
    alert = create_alert(
        child_id=child.id,
        alert_type='CRITICAL',
        alert_level=3,
        lat=lat,
        lng=lng
    )

    return jsonify({
        'status': 'ok',
        'message': 'Help signal sent',
        'alert': alert.to_dict()
    }), 200


@child_bp.route('/api/child/update', methods=['POST'])
@login_required
def update_child():
    """
    Update child profile (baselines, name, etc).
    Body: { "child_id": int, "baseline_hr": float (opt), "baseline_hrv": float (opt), "name": string (opt) }
    """
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body required'}), 400

    child_id = data.get('child_id')
    if not child_id:
        return jsonify({'error': 'child_id is required'}), 400

    child = Child.query.get(child_id)
    if not child:
        return jsonify({'error': 'Child not found'}), 404

    if child.guardian_id != g.current_guardian.id:
        return jsonify({'error': 'Unauthorized'}), 403

    if 'baseline_hr' in data:
        child.baseline_hr = float(data['baseline_hr'])
    if 'baseline_hrv' in data:
        child.baseline_hrv = float(data['baseline_hrv'])
    if 'name' in data and data['name'].strip():
        child.name = data['name'].strip()

    db.session.commit()

    return jsonify({
        'message': 'Child profile updated',
        'child': child.to_dict()
    }), 200


@child_bp.route('/api/child/alerts', methods=['GET'])
@login_required
def get_child_alerts():
    """
    Get alert history for a child.
    Query params: child_id (int), limit (int, default 50), offset (int, default 0)
    """
    child_id = request.args.get('child_id', type=int)
    if not child_id:
        return jsonify({'error': 'child_id query parameter required'}), 400

    child = Child.query.get(child_id)
    if not child:
        return jsonify({'error': 'Child not found'}), 404

    if child.guardian_id != g.current_guardian.id:
        return jsonify({'error': 'Unauthorized'}), 403

    limit = request.args.get('limit', 50, type=int)
    offset = request.args.get('offset', 0, type=int)

    from services.alert_service import get_alert_history
    result = get_alert_history(child.id, limit=limit, offset=offset)
    return jsonify(result), 200
