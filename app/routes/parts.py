from flask import Blueprint, render_template, request, redirect, current_app
from app.extensions import db
from app.models import Part, PartImage, PartVideo
from app.utils.security import admin_required
from app.utils.file_handling import (
    save_images,
    save_videos,
    ensure_part_directories,
    delete_part_folder,
    delete_image_file,
    delete_video_file
)
from sqlalchemy import or_
import os

parts_bp = Blueprint('parts', __name__)


def parse_int(value, field_name):
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValueError(f"Invalid {field_name}")


def create_part_from_request(form):
    return Part(
        name=form.get("name"),
        car=form.get("car"),
        part_number=form.get("part_number"),
        description=form.get("description"),
        price_in=parse_int(form.get("price_in"), "price_in"),
        price_out=parse_int(form.get("price_out"), "price_out"),
        quantity=parse_int(form.get("quantity"), "quantity")
    )


@parts_bp.route("/parts", methods=["GET"])
@admin_required
def all_parts():
    parts = Part.query.all()
    return render_template("all_parts.html", parts=parts)


@parts_bp.route("/parts/new_part", methods=["GET"])
@admin_required
def new_part_form():
    return render_template("new_part.html")


@parts_bp.route("/parts/<int:pid>", methods=["GET"])
@admin_required
def get_one_part(pid):
    part = db.session.get(Part, pid)
    if not part:
        return "Part not found", 404
    return render_template("part.html", part=part)


@parts_bp.route("/parts/<int:pid>", methods=["DELETE"])
@admin_required
def delete_one_part(pid):
    part = db.session.get(Part, pid)

    if not part:
        return "Part not found", 404

    try:
        from app.utils.file_handling import delete_part_folder

        # 🧹 удаляем все файлы одной операцией
        delete_part_folder(part.id)

        db.session.delete(part)
        db.session.commit()

        return "deleted", 200

    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Delete error: {e}")
        return "Internal server error", 500

@parts_bp.route("/parts/new_part/added", methods=["POST"])
@admin_required
def add_part():
    try:
        #  получаем файлы заранее
        image_files = request.files.getlist("images")
        video_files = request.files.getlist("videos")

        #  ВАЛИДАЦИЯ ДО ВСЕГО
        if len(image_files) > current_app.config["MAX_FILES"]:
            return "Too many images", 400

        if len(video_files) > current_app.config["MAX_VIDEOS"]:
            return "Too many videos", 400

        #  создаём деталь
        part = create_part_from_request(request.form)

        db.session.add(part)
        db.session.flush()  # получаем part.id

        #  создаём папки
        from app.utils.file_handling import ensure_part_directories
        ensure_part_directories(part.id)

        #  сохраняем файлы
        from app.utils.file_handling import save_images, save_videos

        save_images(image_files, part.id)
        save_videos(video_files, part.id)

        db.session.commit()

        return redirect(f"/parts/{part.id}")

    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Create part error: {e}")

        #  cleanup
        if 'part' in locals():
            from app.utils.file_handling import delete_part_folder
            delete_part_folder(part.id)

        return "Internal server error", 500

@parts_bp.route("/parts/<int:pid>/edit", methods=["GET", "POST"])
@admin_required
def edit_part(pid):
    part = db.session.get(Part, pid)

    if not part:
        return "Part not found", 404

    if request.method == "POST":
        try:
            # 🔧 обновление данных
            part.name = request.form.get("name")
            part.car = request.form.get("car")
            part.part_number = request.form.get("part_number")
            part.description = request.form.get("description")

            part.price_in = parse_int(request.form.get("price_in"), "price_in")
            part.price_out = parse_int(request.form.get("price_out"), "price_out")
            part.quantity = parse_int(request.form.get("quantity"), "quantity")

            # 📷 удаление изображений
            delete_image_ids = request.form.getlist("delete_images")
            for image_id in delete_image_ids:
                image = db.session.get(PartImage, int(image_id))
                if image and image.part_id == part.id:
                    delete_image_file(part.id, image.filename)
                    db.session.delete(image)

            # 🎥 удаление видео
            delete_video_ids = request.form.getlist("delete_videos")
            for video_id in delete_video_ids:
                video = db.session.get(PartVideo, int(video_id))
                if video and video.part_id == part.id:
                    delete_video_file(part.id, video.filename)
                    db.session.delete(video)

            # ⭐ главное изображение
            main_image_id = request.form.get("main_image")
            if main_image_id:
                for img in part.images:
                    img.is_main = False

                main_img = db.session.get(PartImage, int(main_image_id))
                if main_img and main_img.part_id == part.id:
                    main_img.is_main = True

            # 📥 ДОБАВЛЕНИЕ новых файлов
            image_files = request.files.getlist("images")
            video_files = request.files.getlist("videos")

            from app.utils.file_handling import (
                ensure_part_directories,
                save_images,
                save_videos
            )

            if image_files:
                if len(image_files) > current_app.config["MAX_FILES"]:
                    return "Too many images", 400

                ensure_part_directories(part.id)
                save_images(image_files, part.id)

            if video_files:
                if len(video_files) > current_app.config["MAX_VIDEOS"]:
                    return "Too many videos", 400

                ensure_part_directories(part.id)
                save_videos(video_files, part.id)

            db.session.commit()
            return redirect(f"/parts/{pid}")

        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Edit error: {e}")
            return "Internal server error", 500

    return render_template("edit_part.html", part=part)


@parts_bp.route("/search", methods=["GET"])
@admin_required
def search():
    query = request.args.get("q")

    if not query:
        return render_template("index.html")

    try:
        pattern = f"%{query}%"

        conditions = [
            Part.name.ilike(pattern),
            Part.car.ilike(pattern),
            Part.part_number.ilike(pattern),
            Part.description.ilike(pattern)
        ]

        if query.isdigit():
            conditions.append(Part.id == int(query))

        parts = Part.query.filter(or_(*conditions)).all()

        return render_template("all_parts.html", parts=parts)

    except Exception as e:
        current_app.logger.error(f"Search error: {e}")
        return "Internal server error", 500