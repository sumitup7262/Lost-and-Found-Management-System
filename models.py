from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


# USER MODEL
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), default="user")

    # Relationships
    items = db.relationship(
        "Item",
        back_populates="owner",
        foreign_keys="Item.user_id"
    )

    sent_requests = db.relationship(
        "ReturnRequest",
        back_populates="requester",
        foreign_keys="ReturnRequest.requester_id"
    )

    received_requests = db.relationship(
        "ReturnRequest",
        back_populates="owner",
        foreign_keys="ReturnRequest.owner_id"
    )

    notifications = db.relationship(
        "Notification",
        back_populates="user",
        cascade="all, delete-orphan"
    )


# ITEM MODEL
class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(200), nullable=False)

    item_type = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(30), default="active")

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    # Relationships
    owner = db.relationship(
        "User",
        back_populates="items",
        foreign_keys=[user_id]
    )

    return_requests = db.relationship(
        "ReturnRequest",
        back_populates="item",
        cascade="all, delete-orphan"
    )


# RETURN REQUEST MODEL
class ReturnRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    message = db.Column(db.Text, nullable=False)

    status = db.Column(
        db.String(30),
        default="pending"
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    item_id = db.Column(
        db.Integer,
        db.ForeignKey("item.id"),
        nullable=False
    )

    requester_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    owner_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    # Relationships
    item = db.relationship(
        "Item",
        back_populates="return_requests"
    )

    requester = db.relationship(
        "User",
        back_populates="sent_requests",
        foreign_keys=[requester_id]
    )

    owner = db.relationship(
        "User",
        back_populates="received_requests",
        foreign_keys=[owner_id]
    )

    notifications = db.relationship(
        "Notification",
        back_populates="return_request",
        cascade="all, delete-orphan"
    )


# NOTIFICATION MODEL
class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    message = db.Column(db.String(500), nullable=False)

    is_read = db.Column(
        db.Boolean,
        default=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    request_id = db.Column(
        db.Integer,
        db.ForeignKey("return_request.id"),
        nullable=True
    )

    # Relationships
    user = db.relationship(
        "User",
        back_populates="notifications"
    )

    return_request = db.relationship(
        "ReturnRequest",
        back_populates="notifications"
    )