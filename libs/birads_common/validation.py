from datetime import datetime
import re
from typing import Annotated, Literal
from pydantic import (
    AwareDatetime, BaseModel, BeforeValidator, ConfigDict,
    Field, StrictBool, StrictStr, StringConstraints,
)


class APIModel(BaseModel):
    model_config = ConfigDict(extra="ignore", allow_inf_nan=False)


NonEmptyText = Annotated[
    StrictStr, StringConstraints(min_length=1, pattern=r"\S")
]


def json_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("Expected a JSON number")
    return value


Number = Annotated[float, BeforeValidator(json_number)]
Probability = Annotated[Number, Field(ge=0, le=1)]


def json_datetime(value):
    if not isinstance(value, (str, datetime)):
        raise ValueError("Expected a date-time string")
    if isinstance(value, str) and not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:[Zz]|[+-]\d{2}:\d{2})", value
    ):
        raise ValueError("Expected RFC3339 date-time with timezone")
    return value


Timestamp = Annotated[AwareDatetime, BeforeValidator(json_datetime)]
Category = Annotated[int, Field(strict=True, ge=0, le=6)]


class Error(APIModel):
    detail: StrictStr


class ValidationError(APIModel):
    loc: list[str | int]
    msg: StrictStr
    type: StrictStr


class HTTPValidationError(APIModel):
    detail: list[ValidationError]


class HealthResponse(APIModel):
    status: Literal["ok"]
