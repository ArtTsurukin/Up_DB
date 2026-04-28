from flask import Blueprint, render_template, request, redirect, session, current_app, flash, url_for
from app.extensions import db, password_hasher
from app.models import User
from app.utils.security import admin_required



auth_bp = Blueprint('auth', __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    try:
        login = request.form.get("username")
        password = request.form.get("password")

        if not login or not password:
            return render_template("login.html", error="Введите логин и пароль")

        user = User.query.filter_by(login=login).first()

        if not user:
            return render_template("login.html", error="Неверный логин или пароль")

        if not password_hasher.verify_password(user.password_hash, password):
            return render_template("login.html", error="Неверный логин или пароль")

        # создаём сессию
        session.clear()
        session["user_id"] = user.id
        session["username"] = user.login
        session.permanent = True

        return redirect("/")

    except Exception as e:
        current_app.logger.error(f"Login error: {e}")
        return render_template("login.html", error="Ошибка авторизации")


@auth_bp.route("/change-password", methods=["GET", "POST"])
def change_password():
    if "user_id" not in session:
        return redirect("/login")

    user = db.session.get(User, session["user_id"])

    if request.method == "POST":
        old_password = request.form.get("old_password")
        new_password = request.form.get("new_password")
        confirm_password = request.form.get("confirm_password")

        # Проверка старого пароля
        if not password_hasher.verify_password(user.password_hash, old_password):
            return "Wrong old password", 400

        # Проверка совпадения паролей
        if new_password != confirm_password:
            return "Passwords do not match", 400

        # Минимальная валидация
        if len(new_password) < 6:
            return "Password must be at least 6 characters", 400

        # Обновление пароля
        user.password_hash = password_hasher.hash_password(new_password)
        db.session.commit()

        return redirect("/")

    return render_template("change_password.html")


@auth_bp.route("/users/new", methods=["GET", "POST"])
@admin_required
def create_user():
    if request.method == "POST":
        login = request.form.get("login")
        password = request.form.get("password")
        is_admin = bool(request.form.get("is_admin"))

        if not login or not password:
            return "Login and password required", 400

        if User.query.filter_by(login=login).first():
            return "User already exists", 400

        user = User(
            login=login,
            password_hash=password_hasher.hash_password(password),
            is_admin=is_admin
        )

        db.session.add(user)
        db.session.commit()

        return redirect("/users")

    return render_template("create_user.html")


@auth_bp.route("/users")
@admin_required
def users_list():
    users = User.query.all()
    return render_template("users.html", users=users)


@auth_bp.route("/users/<int:user_id>/delete", methods=["POST"])
@admin_required
def delete_user(user_id):
    current_user_id = session.get("user_id")

    user = db.session.get(User, user_id)

    if not user:
        return "User not found", 404

    if user.id == current_user_id:
        flash("Нельзя удалить самого себя", "error")
        return redirect(url_for("auth.users_list"))

    # ❗ нельзя удалить последнего админа
    if user.is_admin:
        admin_count = User.query.filter_by(is_admin=True).count()
        if admin_count <= 1:
            return "Cannot delete the last admin", 400

    db.session.delete(user)
    db.session.commit()

    return redirect("/users")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect("/login")
