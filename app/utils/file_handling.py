import os
import uuid
import shutil
from flask import current_app
from werkzeug.utils import secure_filename


def allowed_file(filename):
    return (
        '.' in filename and
        filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']
    )


def allowed_video(filename):
    return (
        '.' in filename and
        filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_VIDEO_EXTENSIONS']
    )


def get_part_folder(part_id):
    return os.path.join(
        current_app.root_path,
        "static",
        "uploads",
        "parts",
        str(part_id)
    )


def get_images_folder(part_id):
    return get_part_folder(part_id)


def get_videos_folder(part_id):
    return os.path.join(get_part_folder(part_id), "video")


def ensure_part_directories(part_id):
    os.makedirs(get_images_folder(part_id), exist_ok=True)
    os.makedirs(get_videos_folder(part_id), exist_ok=True)


def save_images(files, part_id):
    from app.models import PartImage
    from app.extensions import db

    saved_images = []
    folder = get_images_folder(part_id)

    for i, image_file in enumerate(files):
        if image_file and allowed_file(image_file.filename):
            filename = generate_unique_filename(image_file.filename)
            path = os.path.join(folder, filename)

            image_file.save(path)

            image = PartImage(
                part_id=part_id,
                filename=filename,
                is_main=(i == 0)
            )

            db.session.add(image)
            saved_images.append(image)

    return saved_images


def save_videos(files, part_id):
    from app.models import PartVideo
    from app.extensions import db

    saved_videos = []
    folder = get_videos_folder(part_id)

    for video_file in files:
        if video_file and allowed_video(video_file.filename):
            filename = generate_unique_filename(video_file.filename)
            path = os.path.join(folder, filename)

            video_file.save(path)

            video = PartVideo(
                part_id=part_id,
                filename=filename,
                original_filename=video_file.filename
            )

            db.session.add(video)
            saved_videos.append(video)

    return saved_videos


def delete_part_folder(part_id):
    try:
        folder = get_part_folder(part_id)
        if os.path.exists(folder):
            shutil.rmtree(folder)
    except Exception as e:
        current_app.logger.error(f"Delete folder error: {e}")


def delete_image_file(part_id, filename):
    try:
        path = os.path.join(get_images_folder(part_id), filename)
        if os.path.exists(path):
            os.remove(path)
    except Exception as e:
        current_app.logger.error(f"Delete image error: {e}")


def delete_video_file(part_id, filename):
    try:
        path = os.path.join(get_videos_folder(part_id), filename)
        if os.path.exists(path):
            os.remove(path)
    except Exception as e:
        current_app.logger.error(f"Delete video error: {e}")


def generate_unique_filename(original_filename):
    ext = original_filename.rsplit('.', 1)[1].lower()
    return f"{uuid.uuid4().hex}.{ext}"