from flask import Blueprint, render_template, request, redirect, current_app, jsonify
from app.extensions import db
from app.models import Sale, SaleItem, Part
from app.utils.security import admin_required
from app.utils.file_handling import delete_part_folder, delete_image_file, delete_video_file
from datetime import datetime
from sqlalchemy import or_

sales_bp = Blueprint('sales', __name__)


def parse_int(value, field_name):
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValueError(f"Invalid {field_name}")


def calculate_discount(total, discount_type, discount_value):
    if discount_type == "percent" and discount_value > 0:
        return int(total * (discount_value / 100))
    elif discount_type == "fixed" and discount_value > 0:
        return discount_value
    return 0


def delete_part_completely(part):
    """Удаляет деталь и файлы (без commit!)"""
    for image in part.images:
        delete_image_file(part.id, image.filename)

    for video in part.videos:
        delete_video_file(part.id, video.filename)

    delete_part_folder(part.id)
    db.session.delete(part)


# routes

@sales_bp.route("/sales", methods=["GET"])
@admin_required
def sales_list():
    sales = Sale.query.order_by(Sale.created_at.desc()).all()
    return render_template("sales_list.html", sales=sales)


@sales_bp.route("/sales/new", methods=["GET"])
@admin_required
def new_sale():
    parts = Part.query.filter(Part.quantity > 0).all()
    return render_template("new_sale.html", parts=parts)


@sales_bp.route("/sales/new", methods=["POST"])
@admin_required
def create_sale():
    try:
        discount_type = request.form.get("discount_type")
        discount_value = parse_int(
            request.form.get("discount_value", 0),
            "discount_value"
        )

        transport_company = request.form.get("transport_company")
        tracking_number = request.form.get("tracking_number")

        payment_type = request.form.get("payment_type")
        comment = request.form.get("comment")

        part_ids = request.form.getlist("part_id[]")
        quantities = request.form.getlist("quantity[]")

        if not part_ids:
            return "No items selected", 400

        sale = Sale(
            discount_type=discount_type,
            discount_value=discount_value,
            transport_company=transport_company,
            tracking_number=tracking_number,
            payment_type=payment_type,
            comment=comment,
            total_amount=0,
            final_amount=0
        )

        db.session.add(sale)
        db.session.flush()

        total_amount = 0

        for i, part_id in enumerate(part_ids):
            part = db.session.get(Part, int(part_id))
            quantity = parse_int(quantities[i], "quantity")

            if not part or quantity <= 0:
                continue

            if quantity > part.quantity:
                return f"Not enough stock: {part.name}", 400

            item_total = part.price_out * quantity
            total_amount += item_total

            sale_item = SaleItem(
                sale_id=sale.id,
                part_id=part.id,
                quantity=quantity,
                unit_price=part.price_out,
                total_price=item_total,
                part_name=part.name,
                part_car=part.car,
                part_number=part.part_number
            )

            db.session.add(sale_item)

            # 📦 списание товара
            part.quantity -= quantity

            # ❗ важно: проверка внутри цикла
            if part.quantity == 0:
                part.is_active = False

        # расчёт скидки
        discount_amount = calculate_discount(
            total_amount,
            discount_type,
            discount_value
        )

        sale.total_amount = total_amount
        sale.final_amount = total_amount - discount_amount

        db.session.commit()

        return redirect("/sales")

    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Create sale error: {e}")
        return "Internal server error", 500


@sales_bp.route("/sales/<int:sale_id>", methods=["GET"])
@admin_required
def sale_detail(sale_id):
    sale = db.session.get(Sale, sale_id)

    if not sale:
        return "Sale not found", 404

    return render_template("sale_detail.html", sale=sale)


@sales_bp.route("/api/parts/search", methods=["GET"])
@admin_required
def search_parts():
    query = request.args.get("q", "")

    if not query:
        return jsonify([])

    parts = Part.query.filter(
        or_(
            Part.name.ilike(f"%{query}%"),
            Part.part_number.ilike(f"%{query}%"),
            Part.car.ilike(f"%{query}%")
        ),
        Part.quantity > 0
    ).limit(10).all()

    return jsonify([
        {
            "id": p.id,
            "name": p.name,
            "part_number": p.part_number,
            "car": p.car,
            "price_out": p.price_out,
            "quantity": p.quantity
        }
        for p in parts
    ])