from flask import Flask, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS

db = SQLAlchemy()

def create_app():
    app = Flask(__name__, template_folder='templates', static_folder='static')
    app.config.from_object('app.config.Config')

    db.init_app(app)
    CORS(app)

    from app.routes.servers import servers_bp
    from app.routes.logs import logs_bp
    from app.routes.dashboard import dashboard_bp

    app.register_blueprint(servers_bp, url_prefix='/api/servers')
    app.register_blueprint(logs_bp, url_prefix='/api/logs')
    app.register_blueprint(dashboard_bp, url_prefix='/api/dashboard')

    @app.route('/')
    def index():
        from flask import render_template
        return render_template('index.html')

    with app.app_context():
        db.create_all()

    return app