from flask import Blueprint, render_template, session, redirect

main_bp = Blueprint('main', __name__)


@main_bp.route("/")
def index():
    # если не залогинен redirect на логин
    if "user_id" not in session:
        return redirect("/login")

    return redirect("/parts")


@main_bp.route("/health")
def health_check():
    return {"status": "ok"}, 200