from datetime import UTC, datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def utc_now() -> datetime:
    return datetime.now(UTC)


class CurrencyModel(db.Model):

    __tablename__ = "currencies"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(3), nullable=False, unique=True)
    rate = db.Column(db.Numeric(18, 6), nullable=False)


class UserModel(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    default_currency_id = db.Column(
        db.Integer,
        db.ForeignKey("currencies.id", ondelete="RESTRICT"),
        nullable=False,
    )

    default_currency = db.relationship("CurrencyModel", lazy="joined")
    records = db.relationship(
        "RecordModel",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class CategoryModel(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)

    records = db.relationship(
        "RecordModel",
        back_populates="category",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class RecordModel(db.Model):
    __tablename__ = "records"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("categories.id", ondelete="CASCADE"),
        nullable=False,
    )
    currency_id = db.Column(
        db.Integer,
        db.ForeignKey("currencies.id", ondelete="RESTRICT"),
        nullable=False,
    )
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utc_now
    )

    user = db.relationship("UserModel", back_populates="records")
    category = db.relationship("CategoryModel", back_populates="records")
    currency = db.relationship("CurrencyModel", lazy="joined")
