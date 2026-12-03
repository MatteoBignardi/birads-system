from typing import Annotated, Literal
from pydantic import Field, StrictBool, StrictStr, field_validator, model_validator
from birads_common.validation import (APIModel, Category, NonEmptyText, Number, Probability, Timestamp)


class ClassificationRequest(APIModel):
    report: NonEmptyText


class ClassificationResponse(APIModel):
    category: Category
    reasoning: NonEmptyText
    warnings: list[StrictStr]
