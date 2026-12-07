"""
Calming Protocol Controller.
Manages ANC/audio activation, escalation timers, and reset conditions.
"""
from datetime import datetime
from flask import current_app
from models import db, Child


def trigger_calming(child, stress_level):
    """
    Activate calming protocol for a child.
    - GREEN: deactivate calming if active
    - YELLOW: activate ANC mode
    - RED: activate ANC + soothing audio
    Returns a dict describing the calming action taken.
    """
    if stress_level == 'GREEN':
        if child.calming_active:
            return reset_calming(child)
        return {'action': 'none', 'reason': 'stress_green'}

    if not child.calming_active:
        child.calming_active = True
        child.calming_started_at = datetime.utcnow()
        db.session.commit()

    if stress_level == 'YELLOW':
        return {
            'action': 'activate_anc',
            'stress_level': 'YELLOW',
            'calming_started_at': child.calming_started_at.isoformat()
        }
    else:  # RED
        return {
            'action': 'activate_anc_and_audio',
            'stress_level': 'RED',
            'calming_started_at': child.calming_started_at.isoformat()
        }


def check_escalation(child):
    """
    Check if calming has been active beyond the escalation timer.
    Returns True if escalation is needed, False otherwise.
    """
    if not child.calming_active or not child.calming_started_at:
        return False

    timer = current_app.config.get('ESCALATION_TIMER_SECONDS', 60)
    elapsed = (datetime.utcnow() - child.calming_started_at).total_seconds()
    return elapsed >= timer


def reset_calming(child):
    """Reset calming protocol to inactive state."""
    child.calming_active = False
    child.calming_started_at = None
    db.session.commit()
    return {'action': 'reset', 'reason': 'calming_deactivated'}


def get_calming_status(child):
    """Return current calming protocol status for a child."""
    return {
        'calming_active': child.calming_active,
        'calming_started_at': child.calming_started_at.isoformat() if child.calming_started_at else None,
        'stress_state': child.current_stress_state
    }
