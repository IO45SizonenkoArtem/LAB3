
from datetime import UTC
from decimal import Decimal

from marshmallow import Schema, ValidationError, fields, post_load, validate

CODE_RE = r"^[A-Za-z]{3}$"
MAX_AMOUNT = Decimal("9999999999.99")
MAX_RATE = Decimal("999999999999.999999")


def _max_places(places: int):
    def check(value: Decimal) -> None:
        if value.as_tuple().exponent < -places:
            raise ValidationError(f"At most {places} decimal places are allowed.")

    return check


def _not_blank(value: str) -> None:
    if not value.strip():
        raise ValidationError("Must not be blank.")


def _id_field(**kwargs):
    return fields.Int(strict=True, validate=validate.Range(min=1), **kwargs)


# --------------------------------------------------------------- вхідні DTO
class CurrencyCreateSchema(Schema):
    code = fields.Str(
        required=True,
        validate=validate.Regexp(CODE_RE, error="Must be 3 latin letters."),
    )
    rate = fields.Decimal(
        required=True,
        validate=[
            validate.Range(min=Decimal("0.000001"), max=MAX_RATE),
            _max_places(6),
        ],
    )

    @post_load
    def normalize(self, data, **kwargs):
        data["code"] = data["code"].upper()
        return data


class NameSchema(Schema):
    name = fields.Str(
        required=True, validate=[validate.Length(min=1, max=100), _not_blank]
    )

    @post_load
    def strip_name(self, data, **kwargs):
        data["name"] = data["name"].strip()
        return data


class UserCreateSchema(NameSchema):
    default_currency_id = _id_field()


class CategoryCreateSchema(NameSchema):
    pass


class RecordCreateSchema(Schema):
    user_id = _id_field(required=True)
    category_id = _id_field(required=True)
    amount = fields.Decimal(
        required=True,
        validate=[
            validate.Range(min=Decimal("0.01"), max=MAX_AMOUNT),
            _max_places(2),
        ],
    )
    currency = fields.Str(
        validate=validate.Regexp(CODE_RE, error="Must be 3 latin letters.")
    )
    created_at = fields.AwareDateTime(format="iso", default_timezone=UTC)

    @post_load
    def normalize(self, data, **kwargs):
        if "currency" in data:
            data["currency"] = data["currency"].upper()
        return data


class RecordQuerySchema(Schema):

    class Meta:
        unknown = "exclude"

    user_id = fields.Int(validate=validate.Range(min=1))
    category_id = fields.Int(validate=validate.Range(min=1))


# ------------------------------------------------------------ вихідні DTO
class CurrencySchema(Schema):
    id = fields.Int()
    code = fields.Str()
    rate = fields.Float()


class UserSchema(Schema):
    id = fields.Int()
    name = fields.Str()
    default_currency_id = fields.Int()


class CategorySchema(Schema):
    id = fields.Int()
    name = fields.Str()


class RecordSchema(Schema):
    id = fields.Int()
    user_id = fields.Int()
    category_id = fields.Int()
    currency = fields.Str(attribute="currency.code")
    created_at = fields.DateTime(format="iso")
    amount = fields.Float()
