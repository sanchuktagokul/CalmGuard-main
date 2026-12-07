"""
Database initialization script.
Run this to create all tables in a fresh SQLite database.
Usage: python init_db.py
"""
from app import create_app
from models import db

app = create_app()

with app.app_context():
    db.create_all()
    print("Database initialized successfully.")
    print(f"Database location: {app.config['SQLALCHEMY_DATABASE_URI']}")
