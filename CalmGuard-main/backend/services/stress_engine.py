"""
Stress Evaluation Engine.
Classifies stress state (GREEN/YELLOW/RED) using per-child baselines,
rolling smoothed data, cooldown logic, and false-positive filtering.
"""
from datetime import datetime, timedelta
from flask import current_app
from models import db, Child, DeviceData


# In-memory consecutive elevated reading counters (per child_id)
_consecutive_elevated = {}


def classify_stress(child, smoothed_hr, smoothed_hrv, noise_level):
    """
    Determine stress state based on deviation from child's baseline.
    Returns 'GREEN', 'YELLOW', or 'RED'.
    """
    cfg = current_app.config
    baseline_hr = child.baseline_hr or 80.0
    baseline_hrv = child.baseline_hrv or 50.0

    hr_ratio = smoothed_hr / baseline_hr if baseline_hr > 0 else 1.0
    hrv_ratio = smoothed_hrv / baseline_hrv if baseline_hrv > 0 else 1.0

    # RED: any single metric at critical level
    if (hr_ratio >= cfg['STRESS_HR_RED_THRESHOLD'] or
            hrv_ratio <= cfg['STRESS_HRV_RED_THRESHOLD'] or
            noise_level >= cfg['STRESS_NOISE_RED_DB']):
        return 'RED'

    # YELLOW: any single metric at elevated level
    if (hr_ratio >= cfg['STRESS_HR_YELLOW_THRESHOLD'] or
            hrv_ratio <= cfg['STRESS_HRV_YELLOW_THRESHOLD'] or
            noise_level >= cfg['STRESS_NOISE_YELLOW_DB']):
        return 'YELLOW'

    return 'GREEN'


def filter_false_positive(child_id, raw_state):
    """
    Require N consecutive elevated readings before reporting non-GREEN state.
    Prevents single-reading spikes from triggering alerts.
    Returns the filtered state.
    """
    window = current_app.config.get('FALSE_POSITIVE_WINDOW', 3)

    if raw_state == 'GREEN':
        _consecutive_elevated[child_id] = 0
        return 'GREEN'

    count = _consecutive_elevated.get(child_id, 0) + 1
    _consecutive_elevated[child_id] = count

    if count >= window:
        return raw_state
    else:
        # Not enough consecutive readings — suppress to previous level
        return 'YELLOW' if raw_state == 'RED' and count >= (window - 1) else 'GREEN'


def check_cooldown(child_id):
    """
    Check if an alert cooldown is active for this child.
    Returns True if cooldown is active (should suppress alert), False otherwise.
    """
    child = Child.query.get(child_id)
    if not child or not child.last_alert_at:
        return False

    cooldown = current_app.config.get('ALERT_COOLDOWN_SECONDS', 120)
    elapsed = (datetime.utcnow() - child.last_alert_at).total_seconds()
    return elapsed < cooldown


def evaluate_and_update(child, smoothed_hr, smoothed_hrv, noise_level):
    """
    Full stress evaluation pipeline:
    1. Classify raw state
    2. Filter false positives
    3. Update child's current stress state
    Returns the final filtered stress state.
    """
    raw_state = classify_stress(child, smoothed_hr, smoothed_hrv, noise_level)
    filtered_state = filter_false_positive(child.id, raw_state)

    child.current_stress_state = filtered_state
    db.session.commit()

    return filtered_state
