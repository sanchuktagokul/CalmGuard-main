"""
Location Service.
GPS storage/retrieval, Haversine-based geofencing, and emergency snapshots.
"""
import math
from datetime import datetime
from models import db, Location


def store_location(child_id, lat, lng):
    """Persist a GPS reading."""
    loc = Location(
        child_id=child_id,
        latitude=lat,
        longitude=lng,
        timestamp=datetime.utcnow()
    )
    db.session.add(loc)
    db.session.commit()
    return loc


def get_live_location(child_id):
    """Get the most recent location for a child."""
    loc = Location.query.filter_by(child_id=child_id) \
        .order_by(Location.timestamp.desc()).first()
    if not loc:
        return None
    return loc.to_dict()


def get_location_history(child_id, limit=100):
    """Get recent location history for a child."""
    locations = Location.query.filter_by(child_id=child_id) \
        .order_by(Location.timestamp.desc()) \
        .limit(limit).all()
    return [loc.to_dict() for loc in locations]


def haversine_distance(lat1, lng1, lat2, lng2):
    """
    Calculate the great-circle distance between two points on Earth.
    Returns distance in meters.
    """
    R = 6371000  # Earth's radius in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lng2 - lng1)

    a = (math.sin(delta_phi / 2) ** 2 +
         math.cos(phi1) * math.cos(phi2) *
         math.sin(delta_lambda / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


def check_geofence(lat, lng, safe_zones):
    """
    Check if a location is within any defined safe zone.
    safe_zones: list of dicts with keys 'latitude', 'longitude', 'radius_meters'.
    Returns {'inside': bool, 'nearest_zone': dict or None, 'distance': float}.
    """
    if not safe_zones:
        return {'inside': True, 'nearest_zone': None, 'distance': 0}

    nearest = None
    min_distance = float('inf')

    for zone in safe_zones:
        dist = haversine_distance(lat, lng, zone['latitude'], zone['longitude'])
        if dist < min_distance:
            min_distance = dist
            nearest = zone

        if dist <= zone.get('radius_meters', 100):
            return {'inside': True, 'nearest_zone': zone, 'distance': round(dist, 2)}

    return {'inside': False, 'nearest_zone': nearest, 'distance': round(min_distance, 2)}


def emergency_snapshot(child_id):
    """
    Get the latest location for emergency purposes.
    Returns location dict or None.
    """
    return get_live_location(child_id)
