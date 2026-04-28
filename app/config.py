import os
import datetime


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")

    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Cookies
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_SAMESITE = "Lax"

    PERMANENT_SESSION_LIFETIME = datetime.timedelta(hours=9)

    # Uploads
    UPLOAD_FOLDER = os.path.join("app", "static", "uploads", "parts")

    MAX_FILE_SIZE = 20 * 1024 * 1024
    MAX_FILES = 30
    MAX_VIDEO_SIZE = 100 * 1024 * 1024
    MAX_VIDEOS = 8

    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
    ALLOWED_VIDEO_EXTENSIONS = {"mp4", "mov", "webm"}

    DEBUG = False