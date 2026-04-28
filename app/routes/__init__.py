from .auth import auth_bp
from .parts import parts_bp
from .sales import sales_bp
from .main import main_bp


def register_blueprints(app):
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(parts_bp)
    app.register_blueprint(sales_bp)