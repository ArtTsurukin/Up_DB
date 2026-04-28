import os
from functools import wraps
from flask import session, redirect, request, current_app
import argon2


# Хеширование паролей
class PasswordHasher:
    def __init__(self):
        self.hasher = argon2.PasswordHasher(
            time_cost=3,
            memory_cost=65536,
            parallelism=1,
            hash_len=32,
            salt_len=16
        )

    def hash_password(self, password: str) -> str:
        return self.hasher.hash(password)

    def verify_password(self, hashed_password: str, password: str) -> bool:
        try:
            return self.hasher.verify(hashed_password, password)
        except (
            argon2.exceptions.VerifyMismatchError,
            argon2.exceptions.VerificationError,
            argon2.exceptions.InvalidHashError
        ):
            return False


# Декоратор проверки авторизации
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        from app.models import User

        user_id = session.get('user_id')

        if not user_id:
            return redirect('/login')

        user = User.query.get(user_id)
        if not user:
            session.clear()
            return redirect('/login')

        return f(*args, **kwargs)

    return decorated_function


# Декоратор проверки админа
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        from app.models import User

        user_id = session.get('user_id')

        if not user_id:
            return redirect('/login')

        user = User.query.get(user_id)

        if not user:
            session.clear()
            return redirect('/login')

        if not getattr(user, "is_admin", False):
            return "Access denied", 403

        return f(*args, **kwargs)

    return decorated_function


# Создание admin пользователя при первом запуске
def create_admin_user():
    from app.extensions import db, password_hasher
    from app.models import User

    admin_login = os.getenv("ADMIN_LOGIN")
    admin_password = os.getenv("ADMIN_PASSWORD")

    if not admin_login or not admin_password:
        raise ValueError("ADMIN_LOGIN and ADMIN_PASSWORD must be set")

    existing_admin = User.query.filter_by(login=admin_login).first()

    if existing_admin:
        return

    password_hash = password_hasher.hash_password(admin_password)

    admin = User(
        login=admin_login,
        password_hash=password_hash,
        is_admin=True
    )

    db.session.add(admin)
    db.session.commit()

    current_app.logger.info("Admin user created successfully")