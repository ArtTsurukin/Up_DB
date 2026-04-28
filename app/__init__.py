import os
from flask import Flask
from app.config import Config
from app.extensions import db
from app.routes import register_blueprints
from app.utils.security import create_admin_user


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    register_blueprints(app)

    with app.app_context():
        db.create_all()
        create_admin_user()

    return app