"""
Alert & Escalation Service.
3-tier alerting (L1 local → L2 guardian notify → L3 emergency+GPS),
rate limiting, alert history, and acknowledgment.
"""
from datetime import datetime
from flask import current_app
from models import db, Alert, Child
from services.location_service import get_live_location


def create_alert(child_id, alert_type, alert_level=1, lat=None, lng=None):
    """
    Create and persist a new alert.
    If no location provided, attempts to fetch the child's last known location.
    """
    if lat is None or lng is None:
        loc = get_live_location(child_id)
        if loc:
            lat = loc.get('latitude')
            lng = loc.get('longitude')

    alert = Alert(
        child_id=child_id,
        alert_type=alert_type,
        alert_level=alert_level,
        latitude=lat,
        longitude=lng,
        timestamp=datetime.utcnow()
    )
    db.session.add(alert)

    # Update child's last alert timestamp
    child = Child.query.get(child_id)
    if child:
        child.last_alert_at = datetime.utcnow()

    db.session.commit()
    return alert


def should_rate_limit(child_id, alert_type):
    """
    Check if a new alert of this type should be suppressed due to rate limiting.
    Returns True if should suppress, False if alert is allowed.
    """
    cooldown = current_app.config.get('ALERT_COOLDOWN_SECONDS', 120)
    latest = Alert.query.filter_by(
        child_id=child_id,
        alert_type=alert_type
    ).order_by(Alert.timestamp.desc()).first()

    if not latest:
        return False

    elapsed = (datetime.utcnow() - latest.timestamp).total_seconds()
    return elapsed < cooldown


def escalate(child_id, current_stress):
    """
    Handle alert escalation: GREEN→nothing, YELLOW→L1/L2, RED→L2/L3.
    Respects rate limiting.
    Returns the created alert or None if suppressed.
    """
    if current_stress == 'GREEN':
        return None

    if current_stress == 'YELLOW':
        alert_type = 'YELLOW'
        alert_level = 2  # Guardian notification
    else:
        alert_type = 'RED'
        alert_level = 3  # Emergency with GPS

    if should_rate_limit(child_id, alert_type):
        return None

    return create_alert(child_id, alert_type, alert_level)


def acknowledge_alert(alert_id, guardian_id):
    """
    Mark an alert as acknowledged by the guardian.
    Returns (alert_dict, error_string).
    """
    alert = Alert.query.get(alert_id)
    if not alert:
        return None, 'Alert not found'

    # Verify guardian owns this child
    child = Child.query.get(alert.child_id)
    if not child or child.guardian_id != guardian_id:
        return None, 'Unauthorized'

    alert.acknowledged = True
    alert.acknowledged_at = datetime.utcnow()
    db.session.commit()

    return alert.to_dict(), None


def get_alert_history(child_id, limit=50, offset=0):
    """Get paginated alert history for a child."""
    alerts = Alert.query.filter_by(child_id=child_id) \
        .order_by(Alert.timestamp.desc()) \
        .limit(limit).offset(offset).all()
    total = Alert.query.filter_by(child_id=child_id).count()
    return {
        'alerts': [a.to_dict() for a in alerts],
        'total': total,
        'limit': limit,
        'offset': offset
    }
