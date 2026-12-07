"""
Meltdown Prevention Wearable System — Flask Application Factory.
Registers all blueprints, initializes the database, serves the frontend.
"""
import os
from flask import Flask, send_from_directory, jsonify
from flask_cors import CORS
from config import Config
from models import db


def create_app(config_class=Config):
    app = Flask(
        __name__,
        static_folder=os.path.join(os.path.dirname(os.path.dirname(__file__))),
        static_url_path=''
    )
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)
    CORS(app)

    # Register blueprints
    from routes.device_routes import device_bp
    from routes.child_routes import child_bp
    from routes.guardian_routes import guardian_bp
    from routes.location_routes import location_bp

    app.register_blueprint(device_bp)
    app.register_blueprint(child_bp)
    app.register_blueprint(guardian_bp)
    app.register_blueprint(location_bp)

    # Create database tables
    with app.app_context():
        db.create_all()

    # --- Frontend serving ---
    frontend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    @app.route('/')
    def serve_landing():
        return send_from_directory(frontend_dir, 'index.html')

    @app.route('/login')
    def serve_login():
        return send_from_directory(frontend_dir, 'login.html')

    @app.route('/register')
    def serve_register():
        return send_from_directory(frontend_dir, 'register.html')

    @app.route('/dashboard')
    def serve_dashboard():
        return send_from_directory(frontend_dir, 'dashboard.html')

    @app.route('/child')
    def serve_child():
        return send_from_directory(frontend_dir, 'child.html')

    @app.route('/<path:filename>')
    def serve_static_files(filename):
        return send_from_directory(frontend_dir, filename)

    # --- Error handlers ---
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({'error': 'Not found'}), 404

    @app.errorhandler(500)
    def internal_error(e):
        return jsonify({'error': 'Internal server error'}), 500

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)
