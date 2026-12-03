from typing import Annotated, Literal
from pydantic import Field, StrictBool, StrictStr, field_validator, model_validator
from birads_common.validation import (APIModel, Category, NonEmptyText, Number, Probability, Timestamp)


class AnswerRequest(APIModel):
    question: NonEmptyText


class AnswerResponse(APIModel):
    answer: NonEmptyText
    warnings: list[StrictStr]
