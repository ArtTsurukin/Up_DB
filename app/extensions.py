from flask_sqlalchemy import SQLAlchemy
from app.utils.security import PasswordHasher

db = SQLAlchemy()

password_hasher = PasswordHasher()