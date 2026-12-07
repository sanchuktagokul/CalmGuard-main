"""
Database models for the Meltdown Prevention Wearable System.
SQLite via Flask-SQLAlchemy. 5 tables: Guardian, Child, DeviceData, Alert, Location.
"""
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Guardian(db.Model):
    __tablename__ = 'guardians'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    children = db.relationship('Child', backref='guardian', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Child(db.Model):
    __tablename__ = 'children'

    id = db.Column(db.Integer, primary_key=True)
    guardian_id = db.Column(db.Integer, db.ForeignKey('guardians.id'), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    baseline_hr = db.Column(db.Float, default=80.0)
    baseline_hrv = db.Column(db.Float, default=50.0)
    device_id = db.Column(db.String(64), unique=True, nullable=True, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Current state (cached for fast dashboard reads)
    current_stress_state = db.Column(db.String(10), default='GREEN')
    current_hr = db.Column(db.Float, default=0.0)
    current_hrv = db.Column(db.Float, default=0.0)
    current_noise = db.Column(db.Float, default=0.0)
    current_battery = db.Column(db.Float, default=100.0)
    calming_active = db.Column(db.Boolean, default=False)
    calming_started_at = db.Column(db.DateTime, nullable=True)
    last_alert_at = db.Column(db.DateTime, nullable=True)

    device_data = db.relationship('DeviceData', backref='child', lazy=True, cascade='all, delete-orphan')
    alerts = db.relationship('Alert', backref='child', lazy=True, cascade='all, delete-orphan')
    locations = db.relationship('Location', backref='child', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'guardian_id': self.guardian_id,
            'name': self.name,
            'baseline_hr': self.baseline_hr,
            'baseline_hrv': self.baseline_hrv,
            'device_id': self.device_id,
            'current_stress_state': self.current_stress_state,
            'current_hr': self.current_hr,
            'current_hrv': self.current_hrv,
            'current_noise': self.current_noise,
            'current_battery': self.current_battery,
            'calming_active': self.calming_active,
            'last_alert_at': self.last_alert_at.isoformat() if self.last_alert_at else None
        }


class DeviceData(db.Model):
    __tablename__ = 'device_data'

    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False, index=True)
    heart_rate = db.Column(db.Float, nullable=False)
    hrv = db.Column(db.Float, nullable=False)
    noise_level = db.Column(db.Float, nullable=False)
    battery = db.Column(db.Float, default=100.0)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    def to_dict(self):
        return {
            'id': self.id,
            'child_id': self.child_id,
            'heart_rate': self.heart_rate,
            'hrv': self.hrv,
            'noise_level': self.noise_level,
            'battery': self.battery,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None
        }


class Alert(db.Model):
    __tablename__ = 'alerts'

    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False, index=True)
    alert_type = db.Column(db.String(20), nullable=False)  # YELLOW, RED, CRITICAL
    alert_level = db.Column(db.Integer, default=1)          # 1=local, 2=guardian, 3=emergency
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    acknowledged = db.Column(db.Boolean, default=False)
    acknowledged_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'child_id': self.child_id,
            'alert_type': self.alert_type,
            'alert_level': self.alert_level,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'acknowledged': self.acknowledged,
            'acknowledged_at': self.acknowledged_at.isoformat() if self.acknowledged_at else None
        }


class Location(db.Model):
    __tablename__ = 'locations'

    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(db.Integer, db.ForeignKey('children.id'), nullable=False, index=True)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    def to_dict(self):
        return {
            'id': self.id,
            'child_id': self.child_id,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None
        }
