"""
Signal Processing Service.
Validates, smooths, and stores device data (HR, HRV, noise, battery).
"""
from datetime import datetime
from flask import current_app
from models import db, DeviceData, Child


def validate_device_data(payload):
    """
    Validate incoming device data payload.
    Returns (validated_dict, error_string). Error is None on success.
    """
    required_fields = ['heart_rate', 'hrv', 'noise_level']
    missing = [f for f in required_fields if f not in payload]
    if missing:
        return None, f"Missing required fields: {', '.join(missing)}"

    try:
        hr = float(payload['heart_rate'])
        hrv = float(payload['hrv'])
        noise = float(payload['noise_level'])
        battery = float(payload.get('battery', 100.0))
    except (ValueError, TypeError):
        return None, "Fields must be numeric"

    # Sanity bounds
    if not (20 <= hr <= 250):
        return None, f"Heart rate {hr} out of plausible range (20-250)"
    if not (0 <= hrv <= 300):
        return None, f"HRV {hrv} out of plausible range (0-300)"
    if not (0 <= noise <= 150):
        return None, f"Noise level {noise} out of plausible range (0-150 dB)"
    if not (0 <= battery <= 100):
        return None, f"Battery {battery} out of range (0-100)"

    return {
        'heart_rate': hr,
        'hrv': hrv,
        'noise_level': noise,
        'battery': battery
    }, None


def smooth_readings(child, new_data):
    """
    Apply exponential moving average (EMA) smoothing.
    Uses the child's current cached values as the previous reading.
    Returns smoothed dict with hr, hrv, noise.
    """
    alpha = current_app.config.get('EMA_ALPHA', 0.3)

    prev_hr = child.current_hr if child.current_hr > 0 else new_data['heart_rate']
    prev_hrv = child.current_hrv if child.current_hrv > 0 else new_data['hrv']
    prev_noise = child.current_noise if child.current_noise > 0 else new_data['noise_level']

    smoothed_hr = alpha * new_data['heart_rate'] + (1 - alpha) * prev_hr
    smoothed_hrv = alpha * new_data['hrv'] + (1 - alpha) * prev_hrv
    smoothed_noise = alpha * new_data['noise_level'] + (1 - alpha) * prev_noise

    return {
        'heart_rate': round(smoothed_hr, 2),
        'hrv': round(smoothed_hrv, 2),
        'noise_level': round(smoothed_noise, 2)
    }


def store_reading(child_id, data):
    """Persist a device data reading to the database."""
    reading = DeviceData(
        child_id=child_id,
        heart_rate=data['heart_rate'],
        hrv=data['hrv'],
        noise_level=data['noise_level'],
        battery=data.get('battery', 100.0),
        timestamp=datetime.utcnow()
    )
    db.session.add(reading)
    db.session.commit()
    return reading


def update_child_current_state(child, smoothed, battery):
    """Update the child's cached current readings for fast dashboard access."""
    child.current_hr = smoothed['heart_rate']
    child.current_hrv = smoothed['hrv']
    child.current_noise = smoothed['noise_level']
    child.current_battery = battery
    db.session.commit()
