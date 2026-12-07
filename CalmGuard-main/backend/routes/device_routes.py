"""
Device Routes.
POST /api/device/register — register a device to a child
POST /api/device/data     — receive realtime sensor data from device
"""
from flask import Blueprint, request, jsonify
from models import db, Child
from auth import login_required
from flask import g
from services.signal_processing import validate_device_data, smooth_readings, store_reading, update_child_current_state
from services.stress_engine import evaluate_and_update, check_cooldown
from services.calming_controller import trigger_calming, check_escalation
from services.alert_service import escalate

device_bp = Blueprint('device', __name__)


@device_bp.route('/api/device/register', methods=['POST'])
@login_required
def register_device():
    """
    Register a device to a child owned by the authenticated guardian.
    Body: { "child_id": int, "device_id": string }
    """
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body required'}), 400

    child_id = data.get('child_id')
    device_id = data.get('device_id')

    if not child_id or not device_id:
        return jsonify({'error': 'child_id and device_id are required'}), 400

    child = Child.query.get(child_id)
    if not child:
        return jsonify({'error': 'Child not found'}), 404

    if child.guardian_id != g.current_guardian.id:
        return jsonify({'error': 'Unauthorized'}), 403

    # Check if device_id already assigned
    existing = Child.query.filter_by(device_id=device_id).first()
    if existing and existing.id != child_id:
        return jsonify({'error': 'Device already registered to another child'}), 409

    child.device_id = device_id
    db.session.commit()

    return jsonify({
        'message': 'Device registered successfully',
        'child': child.to_dict()
    }), 200


@device_bp.route('/api/device/data', methods=['POST'])
def receive_device_data():
    """
    Receive real-time sensor data from a device.
    Body: { "device_id": string, "heart_rate": float, "hrv": float,
            "noise_level": float, "battery": float,
            "latitude": float (optional), "longitude": float (optional) }

    This endpoint is authenticated by device_id (API key equivalent).
    Full processing pipeline:
      validate → smooth → store → classify stress → calming → escalate alerts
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

    # 1. Validate
    validated, error = validate_device_data(data)
    if error:
        return jsonify({'error': error}), 400

    # 2. Smooth
    smoothed = smooth_readings(child, validated)

    # 3. Store raw reading
    store_reading(child.id, validated)

    # 4. Update cached state
    update_child_current_state(child, smoothed, validated['battery'])

    # 5. Store location if provided
    lat = data.get('latitude')
    lng = data.get('longitude')
    if lat is not None and lng is not None:
        from services.location_service import store_location
        store_location(child.id, float(lat), float(lng))

    # 6. Evaluate stress
    stress_state = evaluate_and_update(child, smoothed['heart_rate'], smoothed['hrv'], smoothed['noise_level'])

    # 7. Trigger calming protocol
    calming_result = trigger_calming(child, stress_state)

    # 8. Check escalation & create alerts
    alert_created = None
    if stress_state != 'GREEN' and not check_cooldown(child.id):
        needs_escalation = check_escalation(child)
        if needs_escalation or stress_state == 'RED':
            alert = escalate(child.id, stress_state)
            if alert:
                alert_created = alert.to_dict()

    return jsonify({
        'status': 'ok',
        'stress_state': stress_state,
        'calming': calming_result,
        'alert': alert_created,
        'smoothed': smoothed
    }), 200
