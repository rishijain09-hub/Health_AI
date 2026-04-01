from flask import Flask, send_from_directory
from flask_cors import CORS
from config import Config
from db import db
from routes.auth         import auth_bp
from routes.predict      import predict_bp
from routes.dashboard    import dashboard_bp
from routes.appointments import appointments_bp

def create_app():
    app = Flask(__name__, template_folder='templates', static_folder='static')
    app.config.from_object(Config)
    CORS(app, supports_credentials=True)
    db.init_app(app)

    app.register_blueprint(auth_bp,         url_prefix='/api/auth')
    app.register_blueprint(predict_bp,      url_prefix='/api/predict')
    app.register_blueprint(dashboard_bp,    url_prefix='/api/dashboard')
    app.register_blueprint(appointments_bp, url_prefix='/api/appointments')

    @app.route('/')
    def index():
        return send_from_directory('templates', 'index.html')

    @app.route('/static/<path:filename>')
    def static_files(filename):
        return send_from_directory('static', filename)

    with app.app_context():
        db.create_all()

    return app

if __name__ == '__main__':
    app = create_app()
    print("\n  HealthAI running at: http://localhost:5000\n")
    app.run(debug=True, port=5000)
