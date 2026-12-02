import os
from datetime import UTC, datetime

from flask import Flask, jsonify, request
from flask_migrate import Migrate
from marshmallow import ValidationError
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.exceptions import HTTPException

from app.config import Config
from app.models import CategoryModel, CurrencyModel, RecordModel, UserModel, db
from app.schemas import (
    CategoryCreateSchema,
    CategorySchema,
    CurrencyCreateSchema,
    CurrencySchema,
    RecordCreateSchema,
    RecordQuerySchema,
    RecordSchema,
    UserCreateSchema,
    UserSchema,
)

BASE_CURRENCY_CODE = "UAH"

app = Flask(__name__)
app.config.from_object(Config)
app.json.sort_keys = False

db.init_app(app)
migrate = Migrate(app, db)


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


# ---------------------------------------------------------------- помилки
class ApiError(Exception):
    def __init__(self, status: int, error: str, message: str):
        super().__init__(message)
        self.status, self.error, self.message = status, error, message


def error_response(status: int, error: str, message: str, **extra):
    return jsonify({"error": error, "message": message, **extra}), status


@app.errorhandler(ApiError)
def handle_api_error(exc: ApiError):
    return error_response(exc.status, exc.error, exc.message)


@app.errorhandler(ValidationError)
def handle_validation_error(exc: ValidationError):
    return error_response(
        400, "validation_error", "Request validation failed", details=exc.messages
    )


@app.errorhandler(IntegrityError)
def handle_integrity_error(exc: IntegrityError):
    db.session.rollback()
    return error_response(
        409, "conflict", "The operation violates a database constraint"
    )


@app.errorhandler(HTTPException)
def handle_http_error(exc: HTTPException):
    code = {404: "not_found", 405: "method_not_allowed"}.get(exc.code, "http_error")
    return error_response(exc.code, code, exc.description)


@app.errorhandler(Exception)
def handle_unexpected(exc: Exception):
    db.session.rollback()
    app.logger.exception(exc)
    return error_response(500, "internal_error", "Unexpected server error")


# ---------------------------------------------------------------- helpers
def json_body() -> dict:
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError(400, "invalid_request", "Request body must be a JSON object")
    return data


def get_or_404(model, pk: int, label: str):
    obj = db.session.get(model, pk)
    if obj is None:
        raise ApiError(404, "not_found", f"{label} {pk} not found")
    return obj


def created(payload: dict, path: str):
    resp = jsonify(payload)
    resp.status_code = 201
    resp.headers["Location"] = f"/{path}/{payload['id']}"
    return resp


# ---------------------------------------------------------------- health
@app.get("/healthz/live")
def liveness_check():
    """Перевірка життєздатності процесу застосунку (Liveness)."""
    return jsonify({"status": "alive", "timestamp": utc_now()}), 200


@app.get("/healthz/ready")
def readiness_check():
    """Перевірка готовності: чи доступна база даних (Readiness)."""
    try:
        db.session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(
            {"status": "not_ready", "database": "unavailable", "timestamp": utc_now()}
        ), 503
    return jsonify(
        {"status": "ready", "database": "connected", "timestamp": utc_now()}
    ), 200


# ---------------------------------------------------------------- currency
@app.get("/currency")
def list_currencies():
    items = db.session.scalars(select(CurrencyModel).order_by(CurrencyModel.id)).all()
    return jsonify(CurrencySchema(many=True).dump(items)), 200


@app.get("/currency/<int:currency_id>")
def get_currency(currency_id: int):
    currency = get_or_404(CurrencyModel, currency_id, "Currency")
    return jsonify(CurrencySchema().dump(currency)), 200


@app.post("/currency")
def create_currency():
    data = CurrencyCreateSchema().load(json_body())
    exists = db.session.scalar(select(CurrencyModel).filter_by(code=data["code"]))
    if exists:
        raise ApiError(409, "conflict", f"Currency {data['code']} already exists")
    currency = CurrencyModel(**data)
    db.session.add(currency)
    db.session.commit()
    return created(CurrencySchema().dump(currency), "currency")


@app.delete("/currency/<int:currency_id>")
def delete_currency(currency_id: int):
    currency = get_or_404(CurrencyModel, currency_id, "Currency")
    in_use = db.session.scalar(
        select(UserModel.id).filter_by(default_currency_id=currency_id).limit(1)
    ) or db.session.scalar(
        select(RecordModel.id).filter_by(currency_id=currency_id).limit(1)
    )
    if in_use:
        raise ApiError(
            409, "conflict", f"Currency {currency.code} is in use and cannot be deleted"
        )
    db.session.delete(currency)
    db.session.commit()
    return "", 204


# ---------------------------------------------------------------- users
@app.get("/users")
def list_users():
    items = db.session.scalars(select(UserModel).order_by(UserModel.id)).all()
    return jsonify(UserSchema(many=True).dump(items)), 200


@app.get("/user/<int:user_id>")
def get_user(user_id: int):
    user = get_or_404(UserModel, user_id, "User")
    return jsonify(UserSchema().dump(user)), 200


@app.post("/user")
def create_user():
    data = UserCreateSchema().load(json_body())
    currency_id = data.get("default_currency_id")
    if currency_id is not None:
        currency = get_or_404(CurrencyModel, currency_id, "Currency")
    else:
        currency = db.session.scalar(
            select(CurrencyModel).filter_by(code=BASE_CURRENCY_CODE)
        )
        if currency is None:
            raise ApiError(
                400,
                "validation_error",
                "'default_currency_id' is required: "
                f"base currency {BASE_CURRENCY_CODE} not found",
            )
    user = UserModel(name=data["name"], default_currency_id=currency.id)
    db.session.add(user)
    db.session.commit()
    return created(UserSchema().dump(user), "user")


@app.delete("/user/<int:user_id>")
def delete_user(user_id: int):
    user = get_or_404(UserModel, user_id, "User")
    db.session.delete(user)  # записи видаляються каскадом (ON DELETE CASCADE)
    db.session.commit()
    return "", 204


# ---------------------------------------------------------------- category
@app.get("/category")
def list_categories():
    items = db.session.scalars(select(CategoryModel).order_by(CategoryModel.id)).all()
    return jsonify(CategorySchema(many=True).dump(items)), 200


@app.post("/category")
def create_category():
    data = CategoryCreateSchema().load(json_body())
    category = CategoryModel(**data)
    db.session.add(category)
    db.session.commit()
    return created(CategorySchema().dump(category), "category")


@app.delete("/category/<int:category_id>")
def delete_category(category_id: int):
    category = get_or_404(CategoryModel, category_id, "Category")
    db.session.delete(category)
    db.session.commit()
    return "", 204


# ---------------------------------------------------------------- record
@app.post("/record")
def create_record():
    data = RecordCreateSchema().load(json_body())

    user = get_or_404(UserModel, data["user_id"], "User")
    get_or_404(CategoryModel, data["category_id"], "Category")

    # Варіант 1: валюта з запиту, інакше - валюта користувача за замовчуванням
    code = data.get("currency")
    if code:
        currency = db.session.scalar(select(CurrencyModel).filter_by(code=code))
        if currency is None:
            raise ApiError(404, "not_found", f"Currency {code} not found")
    else:
        currency = user.default_currency

    record = RecordModel(
        user_id=user.id,
        category_id=data["category_id"],
        currency_id=currency.id,
        amount=data["amount"],
    )
    if "created_at" in data:
        record.created_at = data["created_at"]
    db.session.add(record)
    db.session.commit()
    return created(RecordSchema().dump(record), "record")


@app.get("/record/<int:record_id>")
def get_record(record_id: int):
    record = get_or_404(RecordModel, record_id, "Record")
    return jsonify(RecordSchema().dump(record)), 200


@app.delete("/record/<int:record_id>")
def delete_record(record_id: int):
    record = get_or_404(RecordModel, record_id, "Record")
    db.session.delete(record)
    db.session.commit()
    return "", 204


@app.get("/record")
def list_records():
    if "user_id" not in request.args and "category_id" not in request.args:
        raise ApiError(
            400,
            "invalid_request",
            "At least one query parameter ('user_id' or 'category_id') "
            "is required for filtration",
        )
    params = RecordQuerySchema().load(request.args.to_dict())

    stmt = select(RecordModel).order_by(RecordModel.id)
    if "user_id" in params:
        stmt = stmt.filter_by(user_id=params["user_id"])
    if "category_id" in params:
        stmt = stmt.filter_by(category_id=params["category_id"])
    items = db.session.scalars(stmt).all()
    return jsonify(RecordSchema(many=True).dump(items)), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8080")))
