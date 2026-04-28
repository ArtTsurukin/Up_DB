from datetime import datetime
from app.extensions import db


from datetime import datetime

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    login = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    is_admin = db.Column(db.Boolean, default=False)

    created_at = db.Column(db.DateTime, default=datetime.now)




class Part(db.Model):
    __tablename__ = "parts"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(255), nullable=False)
    car = db.Column(db.String(255), nullable=False)
    part_number = db.Column(db.String(255), nullable=False, index=True)

    description = db.Column(db.Text)

    price_in = db.Column(db.Integer, nullable=False)
    price_out = db.Column(db.Integer, nullable=False)

    quantity = db.Column(db.Integer, default=1, nullable=False)
    is_active = db.Column(db.Boolean, default=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    images = db.relationship(
        "PartImage",
        back_populates="part",
        cascade="all, delete-orphan"
    )

    videos = db.relationship(
        "PartVideo",
        back_populates="part",
        cascade="all, delete-orphan"
    )


class PartImage(db.Model):
    __tablename__ = "part_images"

    id = db.Column(db.Integer, primary_key=True)

    part_id = db.Column(
        db.Integer,
        db.ForeignKey("parts.id", ondelete="CASCADE"),
        nullable=False
    )

    filename = db.Column(db.String(255), nullable=False)
    is_main = db.Column(db.Boolean, default=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    part = db.relationship("Part", back_populates="images")


class PartVideo(db.Model):
    __tablename__ = "part_videos"

    id = db.Column(db.Integer, primary_key=True)

    part_id = db.Column(
        db.Integer,
        db.ForeignKey("parts.id", ondelete="CASCADE"),
        nullable=False
    )

    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    part = db.relationship("Part", back_populates="videos")


class Sale(db.Model):
    __tablename__ = "sales"

    id = db.Column(db.Integer, primary_key=True)

    created_at = db.Column(db.DateTime, default=datetime.now)

    discount_type = db.Column(db.String(10))  # percent / fixed
    discount_value = db.Column(db.Integer, default=0)

    total_amount = db.Column(db.Integer, nullable=False)
    final_amount = db.Column(db.Integer, nullable=False)

    transport_company = db.Column(db.String(255))
    tracking_number = db.Column(db.String(255))
    payment_type = db.Column(db.String(50))
    comment = db.Column(db.Text)

    items = db.relationship(
        "SaleItem",
        back_populates="sale",
        cascade="all, delete-orphan"
    )


class SaleItem(db.Model):
    __tablename__ = "sale_items"

    id = db.Column(db.Integer, primary_key=True)

    sale_id = db.Column(
        db.Integer,
        db.ForeignKey("sales.id", ondelete="CASCADE"),
        nullable=False
    )

    part_id = db.Column(
        db.Integer,
        db.ForeignKey("parts.id"),
        nullable=True  # может быть удалён
    )

    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Integer, nullable=False)
    total_price = db.Column(db.Integer, nullable=False)

    part_name = db.Column(db.String(255))
    part_car = db.Column(db.String(255))
    part_number = db.Column(db.String(255))

    sale = db.relationship("Sale", back_populates="items")
    part = db.relationship("Part")