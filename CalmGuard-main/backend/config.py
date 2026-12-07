"""
Configuration for the Meltdown Prevention Wearable System.
"""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', f'sqlite:///{os.path.join(BASE_DIR, "meltdown.db")}')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # JWT settings
    JWT_EXPIRY_HOURS = 24

    # Stress engine defaults
    STRESS_HR_YELLOW_THRESHOLD = 1.15   # 15% above baseline
    STRESS_HR_RED_THRESHOLD = 1.30      # 30% above baseline
    STRESS_HRV_YELLOW_THRESHOLD = 0.80  # 20% below baseline
    STRESS_HRV_RED_THRESHOLD = 0.60     # 40% below baseline
    STRESS_NOISE_YELLOW_DB = 75         # dB
    STRESS_NOISE_RED_DB = 90            # dB

    # Smoothing
    EMA_ALPHA = 0.3                     # Exponential moving average weight
    FALSE_POSITIVE_WINDOW = 3           # Consecutive readings before escalation

    # Alert cooldown
    ALERT_COOLDOWN_SECONDS = 120        # 2 minutes between same-type alerts

    # Escalation timer
    ESCALATION_TIMER_SECONDS = 60       # Seconds before calming escalates
