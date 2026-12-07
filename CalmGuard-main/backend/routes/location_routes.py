"""
Location Routes.
GET /api/location/live — get live location of a child
"""
from flask import Blueprint, request, jsonify, g
from auth import login_required
from models import Child
from services.location_service import get_live_location, get_location_history

location_bp = Blueprint('location', __name__)


@location_bp.route('/api/location/live', methods=['GET'])
@login_required
def live_location():
    """
    Get live location of a child.
    Query param: child_id (int)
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
    history = get_location_history(child.id, limit=20)

    return jsonify({
        'child_id': child.id,
        'current_location': location,
        'recent_history': history
    }), 200
